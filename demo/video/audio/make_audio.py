"""Synthesize the original music bed and SFX for the Godi video (python + numpy + stdlib only).

Usage (from demo/video/audio):  python make_audio.py
Writes music.wav (48 kHz stereo, 16-bit) and sfx/*.wav (48 kHz mono, 16-bit).
Everything is built from sines with smooth envelopes and one-pole low-pass filters.
No square waves, no samples, no third-party material.
"""
import wave
from pathlib import Path

import numpy as np

SR = 48000
HERE = Path(__file__).resolve().parent
RNG = np.random.default_rng(20261220)


# ---------------------------------------------------------------- helpers
def write_wav(path: Path, x: np.ndarray) -> None:
    """x: float array shaped (n,) mono or (n, 2) stereo, range about -1..1."""
    x = np.clip(x, -1.0, 1.0)
    pcm = (x * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1 if x.ndim == 1 else x.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def fft_conv(x: np.ndarray, h: np.ndarray, block: int = 1 << 18) -> np.ndarray:
    """Overlap-add convolution, output same length as x (memory friendly for long signals)."""
    n = len(x)
    nfft = 1
    while nfft < block + len(h):
        nfft <<= 1
    H = np.fft.rfft(h, nfft)
    out = np.zeros(n + len(h), dtype=np.float64)
    for s in range(0, n, block):
        seg = x[s:s + block]
        y = np.fft.irfft(np.fft.rfft(seg, nfft) * H, nfft)[: len(seg) + len(h) - 1]
        out[s:s + len(y)] += y
    return out[:n]


def lowpass(x: np.ndarray, fc: float) -> np.ndarray:
    """One-pole low-pass (exponential impulse response), applied by FFT convolution."""
    a = np.exp(-2.0 * np.pi * fc / SR)
    m = int(min(SR, 8.0 / (1.0 - a)))
    h = (1.0 - a) * a ** np.arange(m)
    return fft_conv(x, h)


def highpass(x: np.ndarray, fc: float) -> np.ndarray:
    return x - lowpass(x, fc)


def fade_edges(x: np.ndarray, fin_ms: float = 3.0, fout_ms: float = 8.0) -> np.ndarray:
    """Raised-cosine fade at both ends so no sample ever starts or stops with a click."""
    x = x.copy()
    ni, no = int(SR * fin_ms / 1000), int(SR * fout_ms / 1000)
    if ni:
        x[:ni] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(ni) / ni)
    if no:
        x[-no:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(no) / no)
    return x


def normalize(x: np.ndarray, peak_db: float) -> np.ndarray:
    p = np.max(np.abs(x))
    return x * (10 ** (peak_db / 20.0) / p) if p > 0 else x


def peak_db(x: np.ndarray) -> float:
    return 20 * np.log10(max(np.max(np.abs(x)), 1e-12))


def midi(n: float) -> float:
    return 440.0 * 2 ** ((n - 69) / 12.0)


def t_axis(dur: float) -> np.ndarray:
    return np.arange(int(SR * dur)) / SR


# ---------------------------------------------------------------- music
def epiano_note(freq: float, dur: float, cents: float = 0.0) -> np.ndarray:
    """Soft electric-piano-like tone: sine + decaying 2nd/3rd harmonics, exponential decay."""
    t = t_axis(dur)
    f = freq * 2 ** (cents / 1200.0)
    attack = 1.0 - np.exp(-t / 0.006)                  # about 6 ms, smooth
    body = np.exp(-t / 1.1)
    y = np.sin(2 * np.pi * f * t) * body
    y += 0.30 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.45)
    y += 0.10 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.20)
    # tiny "tine" bell that dies in 150 ms gives the electric-piano feel
    y += 0.05 * np.sin(2 * np.pi * 7 * f * t) * np.exp(-t / 0.05)
    rel = np.minimum(1.0, (dur - t) / 0.12)            # 120 ms release
    return y * attack * np.clip(rel, 0, 1)


def pad_chord(freqs, dur: float, cents: float) -> np.ndarray:
    t = t_axis(dur)
    y = np.zeros_like(t)
    for f in freqs:
        for det in (-cents, cents):
            ff = f * 2 ** (det / 1200.0)
            y += np.sin(2 * np.pi * ff * t)
            y += 0.15 * np.sin(2 * np.pi * 2 * ff * t)
    a = int(SR * 0.9)
    env = np.ones_like(t)
    env[:a] = 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    env[-a:] = 0.5 + 0.5 * np.cos(np.pi * np.arange(a) / a)
    return y * env


def make_music(total_s: float = 185.0) -> np.ndarray:
    bpm = 80.0
    beat = 60.0 / bpm
    bar = 4 * beat
    # D major progression, MIDI note numbers: (bass, triad low, triad voicing for arpeggio)
    chords = [
        ("D",  38, [62, 66, 69, 74]),   # D4 F#4 A4 D5
        ("Bm", 35, [59, 62, 66, 71]),   # B3 D4 F#4 B4
        ("G",  43, [59, 62, 67, 71]),   # B3 D4 G4 B4
        ("A",  45, [61, 64, 69, 73]),   # C#4 E4 A4 C#5
    ]
    n = int(SR * (total_s + 3))
    L = np.zeros(n)
    R = np.zeros(n)
    pad = np.zeros(n)
    patterns = [[0, 2, 1, 3], [0, 1, 2, 1], [0, 2, 3, 2], [0, 1, 3, 2]]

    def add(buf, y, start_s):
        i = int(start_s * SR)
        if i < 0:
            y = y[-i:]
            i = 0
        if i < n:
            m = min(len(y), n - i)
            buf[i:i + m] += y[:m]

    k = 0
    bar_idx = 0
    while k * bar < total_s + bar:
        name, bass, voicing = chords[k % 4]
        t0 = k * bar
        pat = patterns[(k // 4) % len(patterns)]
        # soft bass note on beat 1 and a light echo on beat 3
        for bt, vel in ((0, 0.55), (2, 0.28)):
            nf = midi(bass)
            add(L, vel * epiano_note(nf, 2.2, +3), t0 + bt * beat)
            add(R, vel * epiano_note(nf, 2.2, -3), t0 + bt * beat)
        # arpeggio, one note per beat, slightly different velocity per beat
        for b in range(4):
            note = voicing[pat[b]]
            vel = (0.50, 0.34, 0.42, 0.30)[b]
            add(L, vel * epiano_note(midi(note), 2.4, +4), t0 + b * beat)
            add(R, vel * epiano_note(midi(note), 2.4, -4), t0 + b * beat + 0.004)
        # pad: triad one to two octaves below the voicing, overlapping into the next bar
        tri = [midi(bass + 12), midi(voicing[0] - 12), midi(voicing[1] - 12), midi(voicing[2] - 12)]
        add(pad, 0.10 * pad_chord(tri, bar + 1.8, 4.0), t0 - 0.9)
        k += 1

    # filter: piano warmth at 3.2 kHz, pad at 900 Hz
    L = lowpass(L, 3200)
    R = lowpass(R, 3200)
    pad = lowpass(pad, 900)

    # light synthetic reverb: decaying noise impulse response, independent per channel
    def reverb_ir(seed):
        r = np.random.default_rng(seed)
        m = int(SR * 1.8)
        h = r.standard_normal(m) * np.exp(-np.arange(m) / (SR * 0.45))
        h = lowpass(h, 2500)
        h[: int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))
        return h / np.sqrt(np.sum(h ** 2))

    wetL = fft_conv(L, reverb_ir(1) * 0.12)
    wetR = fft_conv(R, reverb_ir(2) * 0.12)
    outL = L + 0.9 * wetL + pad
    outR = R + 0.9 * wetR + pad
    out = np.stack([outL, outR], axis=1)[: int(SR * total_s)]

    # fades: in 2 s, out 4 s (raised cosine)
    fi, fo = int(2 * SR), int(4 * SR)
    out[:fi] *= (0.5 - 0.5 * np.cos(np.pi * np.arange(fi) / fi))[:, None]
    out[-fo:] *= (0.5 + 0.5 * np.cos(np.pi * np.arange(fo) / fo))[:, None]
    return normalize(out, -6.0)


# ---------------------------------------------------------------- sfx
def sfx_whoosh() -> np.ndarray:
    dur = 0.30
    t = t_axis(dur)
    noise = RNG.standard_normal(len(t))
    bands = [lowpass(noise, 250), lowpass(noise, 1100) - lowpass(noise, 250), lowpass(noise, 4500) - lowpass(noise, 1100)]
    centers = [0.25, 0.5, 0.75]            # the sweep moves from dark to bright
    y = np.zeros_like(t)
    for b, c in zip(bands, centers):
        w = np.exp(-((t / dur - c) ** 2) / (2 * 0.16 ** 2))
        y += b / (np.std(b) + 1e-9) * w
    env = np.sin(np.pi * t / dur) ** 2     # smooth in, smooth out
    y = highpass(y, 120) * env
    return normalize(fade_edges(y), -6.0)


def sfx_click() -> np.ndarray:
    t = t_axis(0.040)
    y = np.sin(2 * np.pi * 1800 * t) * np.exp(-t / 0.008)
    y += 0.5 * highpass(lowpass(RNG.standard_normal(len(t)), 7000), 1500) * np.exp(-t / 0.004)
    y *= 1.0 - np.exp(-t / 0.0006)
    return normalize(fade_edges(y, 1.0, 10.0), -6.0)


def sfx_pop() -> np.ndarray:
    t = t_axis(0.080)
    f = 280 + 320 * (1 - np.exp(-t / 0.012))          # quick glide up, like a bubble
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-t / 0.022) + 0.2 * np.sin(2 * ph) * np.exp(-t / 0.012)
    y *= 1.0 - np.exp(-t / 0.001)
    return normalize(fade_edges(y, 1.5, 15.0), -6.0)


def sfx_buzz() -> np.ndarray:
    pulse = 0.400
    gap = 0.150
    n_pulse = int(SR * pulse)
    tp = np.arange(n_pulse) / SR
    am = 0.75 + 0.25 * np.sin(2 * np.pi * 28 * tp)    # motor wobble
    y = np.sin(2 * np.pi * 170 * tp) + 0.35 * np.sin(2 * np.pi * 340 * tp) + 0.12 * np.sin(2 * np.pi * 510 * tp)
    y += 0.10 * lowpass(RNG.standard_normal(n_pulse), 600) * 4
    env = np.minimum(1.0, tp / 0.020) * np.minimum(1.0, (pulse - tp) / 0.040)
    p = y * am * np.clip(env, 0, 1)
    out = np.concatenate([p, np.zeros(int(SR * gap)), p])
    return normalize(fade_edges(out, 5.0, 20.0), -6.0)


def sfx_chime() -> np.ndarray:
    dur = 1.4
    t = t_axis(dur)
    out = np.zeros_like(t)
    for start, f, g in ((0.0, midi(74), 1.0), (0.14, midi(81), 0.85)):   # D5 then A5
        i = int(start * SR)
        tt = t[: len(t) - i]
        n = (np.sin(2 * np.pi * f * tt) + 0.18 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt / 0.2)) * np.exp(-tt / 0.32)
        n *= 1.0 - np.exp(-tt / 0.004)
        out[i:] += g * n
    return normalize(fade_edges(out, 2.0, 60.0), -6.0)


def sfx_alert() -> np.ndarray:
    seg = 0.34
    t = t_axis(seg)
    parts = []
    for f in (midi(57), midi(52)):                      # A3 then E3, falling
        y = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 3 * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t)
        env = np.minimum(1.0, t / 0.025) * np.minimum(1.0, (seg - t) / 0.12) * (0.6 + 0.4 * np.exp(-t / 0.2))
        parts.append(y * np.clip(env, 0, 1))
    out = np.concatenate([parts[0], parts[1], np.zeros(int(SR * 0.05))])
    return normalize(fade_edges(out, 4.0, 25.0), -6.0)


def sfx_tick() -> np.ndarray:
    t = t_axis(0.018)
    y = np.sin(2 * np.pi * 2600 * t) * np.exp(-t / 0.003)
    y *= 1.0 - np.exp(-t / 0.0004)
    return normalize(fade_edges(y, 0.5, 4.0), -6.0)


SFX = {
    "whoosh": sfx_whoosh, "click": sfx_click, "pop": sfx_pop, "buzz": sfx_buzz,
    "chime": sfx_chime, "alert": sfx_alert, "tick": sfx_tick,
}


def main() -> None:
    (HERE / "sfx").mkdir(exist_ok=True)
    music = make_music(185.0)
    write_wav(HERE / "music.wav", music)
    print(f"music.wav  {len(music) / SR:.2f}s  peak {peak_db(music):.1f} dBFS")
    for name, fn in SFX.items():
        y = fn()
        write_wav(HERE / "sfx" / f"{name}.wav", y)
        print(f"sfx/{name}.wav  {len(y) / SR * 1000:.0f} ms  peak {peak_db(y):.1f} dBFS  "
              f"edges {abs(y[0]):.4f}/{abs(y[-1]):.4f}")


if __name__ == "__main__":
    main()
