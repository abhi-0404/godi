"""Build the final mixed audio track (out/mix.wav) for the Godi video.

Usage (from demo/video/audio, paths are relative to this folder unless absolute):

    python mix.py --timeline timeline.json --cues cues.json [--timings timings.json]
                  [--music music.wav] [--sfx-dir sfx] [--out ../out/mix.wav]
                  [--duration SECONDS] [--vo-offset 0.4]

timeline.json : [{"scene": "s01_cold_open", "start_s": 0.0}, ...]   (VO file = vo/<scene>.mp3)
cues.json     : [{"t": 1.2, "sfx": "buzz", "gain_db": -14}, ...]     (t is seconds on the final timeline)
timings.json  : output of gen_vo.py, used to find each VO file and its duration.

Mix rules: VO at 0 dB placed at scene start + 0.4 s. Music bed -24 dB under VO and -16 dB elsewhere,
300 ms ramps. SFX files peak at -6 dBFS, so a cue gain_db of about -12 to -16 lands at -18 to -22 dB.
Final loudness: ffmpeg two-pass loudnorm, I=-14 LUFS, TP=-1.5 dBTP, 48 kHz stereo 16-bit WAV.
"""
import argparse
import json
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000
HERE = Path(__file__).resolve().parent


def p(path: str) -> Path:
    q = Path(path)
    return q if q.is_absolute() else HERE / q


def read_wav(path: Path) -> np.ndarray:
    """Return float32 array (n, 2) from a 16-bit 48 kHz wav (mono is duplicated to stereo)."""
    with wave.open(str(path), "rb") as w:
        assert w.getframerate() == SR and w.getsampwidth() == 2, f"{path}: need 48 kHz 16-bit"
        ch = w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
    x = x.reshape(-1, ch)
    return np.repeat(x, 2, axis=1) if ch == 1 else x[:, :2]


def decode_audio(path: Path) -> np.ndarray:
    """Decode any audio file with ffmpeg to float32 48 kHz stereo."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                         check=True, stdout=subprocess.PIPE).stdout
    return np.frombuffer(raw, dtype="<f4").reshape(-1, 2)


def add_at(buf: np.ndarray, y: np.ndarray, t_s: float) -> None:
    i = int(round(t_s * SR))
    if i < 0:
        y = y[-i:]
        i = 0
    if i >= len(buf) or len(y) == 0:
        return
    m = min(len(y), len(buf) - i)
    buf[i:i + m] += y[:m]


def smooth(x: np.ndarray, win: int) -> np.ndarray:
    """Boxcar moving average (turns hard steps into linear ramps of `win` samples)."""
    pad = np.pad(x, (win // 2, win - win // 2), mode="edge")
    c = np.cumsum(np.insert(pad, 0, 0.0))
    return ((c[win:] - c[:-win]) / win)[: len(x)]


def write_wav(path: Path, x: np.ndarray) -> None:
    pcm = (np.clip(x, -1, 1) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def loudnorm(src: Path, dst: Path, i=-14.0, tp=-1.5, lra=11.0) -> dict:
    """Two-pass loudnorm (linear) so the result lands on target."""
    flt = f"loudnorm=I={i}:TP={tp}:LRA={lra}"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af", flt + ":print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True, check=True)
    txt = r.stderr[r.stderr.rindex("{"):]
    m = json.loads(txt[: txt.index("}") + 1])
    flt2 = (f"{flt}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
            f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-af", flt2,
                    "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(dst)], check=True)
    return m


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--cues", required=True)
    ap.add_argument("--timings", default="timings.json")
    ap.add_argument("--music", default="music.wav")
    ap.add_argument("--sfx-dir", default="sfx")
    ap.add_argument("--out", default="../out/mix.wav")
    ap.add_argument("--duration", type=float, default=None, help="total seconds; default = end of last VO or cue + 2 s")
    ap.add_argument("--vo-offset", type=float, default=0.4)
    ap.add_argument("--music-under-vo-db", type=float, default=-24.0)
    ap.add_argument("--music-open-db", type=float, default=-16.0)
    a = ap.parse_args()

    timeline = json.loads(p(a.timeline).read_text(encoding="utf-8"))
    cues = json.loads(p(a.cues).read_text(encoding="utf-8"))
    timings = {t["scene"]: t for t in json.loads(p(a.timings).read_text(encoding="utf-8"))}

    # 1. VO clips and their placement
    vo_clips = []   # (start_s, samples)
    for item in timeline:
        t = timings[item["scene"]]
        y = decode_audio(HERE / t["file"])
        vo_clips.append((item["start_s"] + a.vo_offset, y))
    vo_end = max(s + len(y) / SR for s, y in vo_clips)
    cue_end = max([c["t"] for c in cues] + [0.0]) + 1.5
    total = a.duration if a.duration else max(vo_end, cue_end) + 2.0
    n = int(round(total * SR))

    vo = np.zeros((n, 2), dtype=np.float32)
    active = np.zeros(n, dtype=np.float32)
    for s, y in vo_clips:
        add_at(vo, y, s)
        i0 = max(0, int(round((s - 0.15) * SR)))               # duck slightly before the voice starts
        i1 = min(n, int(round((s + len(y) / SR + 0.10) * SR)))  # and release just after it ends
        active[i0:i1] = 1.0

    # 2. music bed with volume automation (300 ms ramps) and a closing fade
    music = read_wav(p(a.music))
    if len(music) < n:                                          # loop if the video is longer than the bed
        music = np.tile(music, (int(np.ceil(n / len(music))), 1))
    music = music[:n].copy()
    g_db = np.where(active > 0, a.music_under_vo_db, a.music_open_db).astype(np.float32)
    g = smooth(10 ** (g_db / 20.0), int(0.300 * SR)).astype(np.float32)
    music *= g[:, None]
    fo = min(int(3.0 * SR), n)                                  # 3 s fade at the very end of the video
    music[-fo:] *= (0.5 + 0.5 * np.cos(np.pi * np.arange(fo) / fo))[:, None]

    # 3. SFX
    sfx = np.zeros((n, 2), dtype=np.float32)
    cache = {}
    for c in cues:
        name = c["sfx"]
        if name not in cache:
            cache[name] = read_wav(p(a.sfx_dir) / f"{name}.wav")
        add_at(sfx, cache[name] * 10 ** (c.get("gain_db", -14.0) / 20.0), c["t"])

    # 4. sum, keep headroom, write intermediate, normalize loudness
    mix = vo + music + sfx
    pk = float(np.max(np.abs(mix)))
    if pk > 0.9:
        mix *= 0.9 / pk
    out = p(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pre = out.with_name("mix_pre.wav")
    write_wav(pre, mix)
    m = loudnorm(pre, out)
    pre.unlink()
    print(f"wrote {out}  duration {n / SR:.2f}s  (pre-norm {m['input_i']} LUFS, tp {m['input_tp']} dBTP)")


if __name__ == "__main__":
    main()
