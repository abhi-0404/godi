"""Generate per-scene Polly voiceover from vo_script.json and write timings.json.

Usage: python gen_vo.py [--rate 95]   (run from demo/video/audio)
Needs the AWS CLI via uvx and the 'godi' profile.
"""
import json, re, subprocess, sys
from xml.sax.saxutils import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
rate = 95
if "--rate" in sys.argv:
    rate = int(sys.argv[sys.argv.index("--rate") + 1])

def ssml(text: str) -> str:
    t = escape(text)
    t = t.replace("ASHA", "@@ASHA@@").replace("Godi", "@@GODI@@").replace("Bahraich", "@@BAH@@")
    t = t.replace("ANM", "@@ANM@@").replace("WHO", "@@WHO@@")
    t = t.replace("@@ASHA@@", '<sub alias="aasha">ASHA</sub>')
    t = t.replace("@@GODI@@", '<sub alias="godee">Godi</sub>')
    t = t.replace("@@BAH@@", '<sub alias="beh-raich">Bahraich</sub>')
    t = t.replace("@@ANM@@", '<say-as interpret-as="characters">ANM</say-as>')
    t = t.replace("@@WHO@@", '<say-as interpret-as="characters">WHO</say-as>')
    # short pauses after sentence ends and colons
    t = re.sub(r"([.:]) ", r'\1<break time="250ms"/> ', t)
    return f'<speak><prosody rate="{rate}%">{t}</prosody></speak>'

def probe(p: Path) -> float:
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", str(p)], text=True)
    return round(float(out.strip()), 3)

script = json.loads((HERE / "vo_script.json").read_text(encoding="utf-8"))
(HERE / "vo").mkdir(exist_ok=True)
timings = []
for item in script:
    out = HERE / "vo" / f"{item['scene']}.mp3"
    subprocess.run(["uvx", "--offline", "--from", "awscli", "aws", "--profile", "godi", "--region", "ap-south-1",
                    "polly", "synthesize-speech", "--engine", "neural", "--voice-id", "Kajal",
                    "--language-code", "en-IN", "--output-format", "mp3", "--sample-rate", "24000",
                    "--text-type", "ssml", "--text", ssml(item["text"]), str(out)],
                   check=True, stdout=subprocess.DEVNULL)
    d = probe(out)
    timings.append({"scene": item["scene"], "file": f"vo/{item['scene']}.mp3", "duration_s": d})
    print(item["scene"], d)
(HERE / "timings.json").write_text(json.dumps(timings, indent=2), encoding="utf-8")
print("total", round(sum(t["duration_s"] for t in timings), 2))
