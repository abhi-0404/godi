# Assemble the Godi v2 demo: concat clips, place VO on each page's vo.<id> events, add SFX on events,
# lay the music bed ducked under the voice, normalise to -14 LUFS, mux.
#   uv run --offline --no-project --with numpy python assemble.py [--vo vo] [--out out/godi-demo-v2.mp4]
import json, os, subprocess, sys, argparse
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
ap = argparse.ArgumentParser(); ap.add_argument('--vo', default='vo'); ap.add_argument('--out', default='out/godi-demo-v2.mp4'); A = ap.parse_args()
P = lambda *a: os.path.join(HERE, *a)
SFXDIR = os.path.join(HERE, '..', 'video', 'audio', 'sfx'); MUSIC = os.path.join(HERE, '..', 'video', 'audio', 'music.wav')

def dur(f): return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)
def load(f):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)

SHOTS = [('s01', 'blender/shot01.mp4')] + [(f's{i:02d}', f'clips/s{i:02d}.mp4') for i in range(2, 12)]
FIXED = {'s01': [{'name': 'vo.s01', 't': 0.8}, {'name': 'sfx.buzz', 't': 5.0}, {'name': 'sfx.buzz', 't': 5.6}],
         's11': [{'name': 'vo.s11', 't': 0.6}]}
starts, t = {}, 0.0
for sid, f in SHOTS:
    if not os.path.exists(P(f)): sys.exit(f'missing {f}')
    starts[sid] = t; t += dur(P(f))
TOTAL = t; print(f'total {TOTAL:.2f}s')

# video: concat (re-encode for safe joins)
lst = P('out', 'concat.txt'); os.makedirs(P('out'), exist_ok=True)
open(lst, 'w').write(''.join(f"file '{P(f).replace(os.sep, '/')}'\n" for _, f in SHOTS))
if os.environ.get('SKIP_VIDEO') != '1': subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-vf', 'scale=1920:1080,fps=25,format=yuv420p',
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', P('out', 'video.mp4')], check=True)

N = int((TOTAL + 1) * SR); voice = np.zeros((N, 2)); sfx = np.zeros((N, 2))
def put(buf, x, at, db):
    s = int(at * SR); n = min(len(x), N - s)
    if n > 0: buf[s:s + n] += x[:n] * 10 ** (db / 20)
SFXMAP = {'whoosh': ('whoosh.wav', -20), 'pop': ('pop.wav', -22), 'tap': ('click.wav', -22), 'alert': ('alert.wav', -18),
          'count': ('tick.wav', -24), 'chime': ('chime.wav', -20), 'buzz': ('buzz.wav', -14)}
cache = {}
placed = 0
for sid, _ in SHOTS:
    evs = FIXED.get(sid) or json.load(open(P('events', sid + '.json')))
    for e in evs:
        n, at = e['name'], starts[sid] + e['t']
        if n.startswith('vo.'):
            w = P(A.vo, n[3:] + '.wav')
            if os.path.exists(w): put(voice, load(w), at, 0); placed += 1
            else: print('no VO file', w)
        elif n.startswith('morph.'): key = 'whoosh'
        elif n.startswith('sfx.'): key = n.split('.')[1]
        else: continue
        if not n.startswith('vo.'):
            if key in SFXMAP:
                fn, db = SFXMAP[key]
                if fn not in cache: cache[fn] = load(os.path.join(SFXDIR, fn))
                put(sfx, cache[fn], at, db)
print('VO lines placed', placed)

# music bed: loop to length, duck under voice (envelope follower), fade in/out
m = load(MUSIC); reps = int(np.ceil(N / len(m))) + 1; m = np.concatenate([m] * reps)[:N]
env = np.abs(voice).max(1); w = int(0.25 * SR); c = np.concatenate([[0], np.cumsum(env)]); i = np.arange(N); lo = np.clip(i - w // 2, 0, N); hi = np.clip(i + w // 2, 0, N); env = (c[hi] - c[lo]) / w
duck = 1 - 0.6 * np.clip(env / (env.max() * 0.15 + 1e-9), 0, 1)
g = np.full(N, 10 ** (-16 / 20)) * duck
fi, fo = int(1.5 * SR), int(3 * SR); g[:fi] *= np.linspace(0, 1, fi); end = int(TOTAL * SR); g[end - fo:end] *= np.linspace(1, 0, fo); g[end:] = 0
mix = voice + sfx + m * g[:, None]
mix = mix[:int(TOTAL * SR)]; mix /= max(1.0, np.abs(mix).max() / 0.95)
raw = P('out', 'mix_raw.wav')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', raw], input=mix.astype(np.float32).tobytes(), check=True)
subprocess.run(['uv', 'run', '--offline', '--no-project', 'python', r'D:\Claude\media-studio\audio\loudnorm.py', raw, P('out', 'mix.wav'), '--lufs', '-14'], check=True)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', P('out', 'video.mp4'), '-i', P('out', 'mix.wav'), '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', P(A.out)], check=True)
print('WROTE', A.out, f'{TOTAL:.1f}s')
