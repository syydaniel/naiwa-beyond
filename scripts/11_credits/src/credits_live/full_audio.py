"""Sound of the complete end credits. The song is 《留灯》 mix 6 (the take's backing + counter-strings, the Smule voice, the film's voices
and the story layer); under it, quietly: a shutter as each print on the first line reaches the middle, an old film projector while the strips run.
After the song: the tag. The meme laugh (assets/meme_laugh_dl, Bilibili BV1J4pz6qEov) when the print drops in, a sweep under
the pull-back, the laugh again when the big Naiwa laughs, the crew catching it. -> work/credits_live/full/audio.wav (+ stems/)
  ~/venvs/audio/bin/python src/credits_live/full_audio.py   (a Python with numpy and soundfile; ffmpeg on the PATH)"""
import json, math, os, subprocess, numpy as np, soundfile as sf
R = "~/Movies/NAIWA_BEYOND"; SR = 48000; FX = "/Library/Audio/Apple Loops/Apple/Final Cut Pro Sound Effects"; LG = f"{R}/assets/meme_laugh_dl"
CFG = json.load(open(f"{R}/src/credits_live/full_cfg.json")); SEG = CFG["seg"]
T_TAG, T_MOS = 151.0, 155.6; MOS_LEN = len(os.listdir(f"{R}/work/credits_live/mosaic/frames")) / 24; T = T_MOS + MOS_LEN; N = int(T * SR)
db = lambda v: 10 ** (v / 20)
def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
def fades(x, fi, fo):
    w = np.ones(len(x), np.float32); a, b = int(fi * SR), int(fo * SR)
    if a: w[:a] = np.linspace(0, 1, a)
    if b: w[-b:] = np.linspace(1, 0, b)
    return x * w[:, None]
ST = {k: np.zeros((N, 2), np.float32) for k in ("song", "sfx", "laugh")}
def put(stem, x, t, g):
    i = int(t * SR); m = min(len(x), N - i)
    if m > 0: ST[stem][i:i + m] += x[:m] * db(g)
put("song", load(f"{R}/music/v8/song3/mix6/stereo/song.wav"), 0.0, 0.0)
# shutters on the first line (the page's camera: x0 -> x1 over seg.line, items every 1.32)
ease = lambda x: (lambda y: y * y * (3 - 2 * y))(min(1, max(0, x)))
SP, n = 1.32, len(CFG["line"]); x0 = CFG.get("x0", 0.25); x1 = (n - 1) * SP - 0.25; a0, a1 = SEG["line"]
def STEP(p, d=0.55):
    k = math.floor(p); f = p - k; return k + (0 if f < d else ease((f - d) / (1 - d)))
cam = lambda t: x0 + (x1 - x0) * STEP(min(1, max(0, (t - a0) / (a1 - a0))) * (n - 1)) / (n - 1) + 0.25 - 0.25   # stop-and-go: the click when a print settles
shut = [load(f"{FX}/Mech:Tech/Camera {k}.caf") for k in (1, 2, 3)]; done = set(); clicks = []
for f in range(int(a1 * 24) + 24):
    t = f / 24
    for k in range(n):
        if t >= 0.6 and k not in done and cam(t) >= x0 + (x1 - x0) * k / (n - 1) - 0.01 and "img" in CFG["line"][k]:
            done.add(k); clicks.append(round(t, 2)); put("sfx", shut[k % 3][: int(0.9 * SR)], t, -23.0)
pj = load(f"{FX}/Mech:Tech/Movie Projector.caf"); pa, pb = SEG["strip"][0] - 0.6, SEG["lineB"][0] + 0.5
pj = np.tile(pj, (int(math.ceil((pb - pa) * SR / len(pj))) + 1, 1))[: int((pb - pa) * SR)]; put("sfx", fades(pj, 1.5, 2.0), pa, -29.0)
# the tag
put("sfx", shut[1][: int(0.9 * SR)], T_TAG + 0.25, -14.0)                                   # the print is taken
put("laugh", load(f"{LG}/laugh_tag1.wav"), T_TAG + 0.45, -2.0)                            # it laughs
sw = load(f"{FX}/Motions & Transitions/Title Sweep Phase 02.caf")[: int(6.0 * SR)]; put("sfx", fades(sw, 2.5, 1.0), T_MOS + 0.1, -24.0)
put("laugh", load(f"{LG}/laugh_tag2.wav"), T_MOS + 6.2, -1.0)                              # the big Naiwa laughs (the tiles flip on these bursts)
cr = load(f"{FX}/People/Crowd Laughter 1.caf")[: int(7.0 * SR)]; put("laugh", fades(cr, 1.2, 2.0), T_MOS + 6.8, -11.0)   # the crew catches it
mix = ST["song"] + ST["sfx"] + ST["laugh"]; tt = np.arange(N) / SR; mix *= np.interp(tt, [0, T - 1.0, T], [1, 1, 0]).astype(np.float32)[:, None]
pk = np.abs(mix).max(); g = min(1.0, db(-1.0) / pk); mix *= g
os.makedirs(f"{R}/work/credits_live/full/stems", exist_ok=True); sf.write(f"{R}/work/credits_live/full/audio.wav", mix, SR, subtype="PCM_24")
for k, x in ST.items(): sf.write(f"{R}/work/credits_live/full/stems/{k}.wav", x * g, SR, subtype="FLOAT")
print("%.2f s; %d shutters; peak gain %.1f dB" % (T, len(clicks), 20 * math.log10(g)))
