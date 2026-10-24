"""《留灯》: a story layer of sounds under the song (besides the voices of voices_song.py). The film's own library sounds, quiet,
following the words:
  verse 1 (12.8-25.6)   dry wind through the grass (Wind 4), two gusts on "风把干草吹得很响"; no water, no frog ("夜里听不见蛙唱")
  66.6                  one drop, close, on "直到一滴雨落在脸上"; then a light rain comes in (Rain 4) and goes before chorus 2
  71.4                  the seed into the pond on "我把种子放进池塘" (a slowed drip + a little lap of water)
  79.6                  a soft glow under "看水底慢慢发亮": a chord of the song's own harmony there, high and slow (synthesized)
  121.2                 a match and a small flame on "以后换我为你点亮"
  112 -> end            crickets come back from the final chorus; frogs from 122 s, fullest under "灯还亮着 在池塘旁" and the outro
Stems: story/story_stereo.wav, story/story_bin.wav; mixes: mix5 (+ voices) + story -> mix6/{stereo,bin}/song.wav.
  tools_venv/audio/bin/python music/v8/song3/story_layer.py"""
import os, sys, json, math
import numpy as np, soundfile as sf
R = "~/Movies/NAIWA_BEYOND"; S = f"{R}/music/v8/song3"; OUT = f"{S}/mix6"
sys.path.insert(0, f"{R}/audio/v8"); import snd; from eng import Mix, lpf, hpf
SR = 48000; db = lambda v: 10 ** (v / 20); rng = np.random.default_rng(1018)
ref = sf.read(f"{S}/mix5/bin/song.wav", dtype="float32")[0]; n = len(ref); T = n / SR
def env(n_, pts):                                                         # piecewise-linear gain in dB over [(t, dB)]
    t = np.arange(n_) / SR; a = np.array(pts, float); return db(np.interp(t, a[:, 0], a[:, 1])).astype(np.float32)
def fit(x, n_): x = np.asarray(x, np.float32); return np.pad(x, [(0, max(0, n_ - len(x)))] + [(0, 0)] * (x.ndim - 1))[:n_]
def loop(name, dur, a=0.0, mono=False):
    x = snd.S(name, mono=mono); k = int(dur * SR); x = np.concatenate([x] * (k // len(x) + 2))[int(a * SR): int(a * SR) + k]; return x
def speed(x, f):
    i = np.arange(0, len(x) - 1, f); j = i.astype(int); fr = (i - j).astype(np.float32); return (x[j] * (1 - fr) + x[j + 1] * fr).astype(np.float32)
def rmsn(x):                                                              # to RMS 0 dBFS (env values are then the target RMS in dBFS)
    r = np.sqrt(np.mean(np.asarray(x, np.float64) ** 2)) + 1e-12; return (x / r).astype(np.float32)
def hit(name, pre=0.05, post=0.6, k=0):                                  # the k-th strongest transient of a file, cut round it, peak 1
    x = snd.S(name); e = np.convolve(np.abs(x), np.ones(240) / 240, "same"); idx = []
    e2 = e.copy()
    for _ in range(k + 1):
        i = int(np.argmax(e2)); idx.append(i); e2[max(0, i - int(0.8 * SR)): i + int(0.8 * SR)] = 0
    i = idx[-1]; c = x[max(0, i - int(pre * SR)): i + int(post * SR)].copy(); c *= np.hanning(len(c) * 2)[len(c):] ** 0.5 if post > 0.3 else 1.0
    return (c / (np.abs(c).max() + 1e-9)).astype(np.float32)
EV = []
M = Mix(T + 4.0); M.room("air", -1.0, T + 4, "Opulent Ballroom", wet=-14.0, hp=150.0, pre=0.02, lp=7000.0)
ST = np.zeros((n, 2), np.float32)
def both(x, t, stereo_pan, name, **kw):                                   # 8D object + a plain stereo copy
    global ST
    M.add(x, t, name=name, **kw); i = int(t * SR); m = min(len(x), n - i)
    if m <= 0: return
    if x.ndim == 2: ST[i:i + m] += x[:m]
    else:
        a = (stereo_pan + 1) * math.pi / 4; ST[i:i + m, 0] += x[:m] * math.cos(a) * math.sqrt(2); ST[i:i + m, 1] += x[:m] * math.sin(a) * math.sqrt(2)
    EV.append(dict(name=name, t=round(t, 2), dur=round(len(x) / SR, 2)))
# ---- verse 1: dry wind
w = loop("Wind 4", 14.0, 3.0, mono=False); w = rmsn(lpf(hpf(w, 200.0), 6000.0))
w = w * env(len(w), [(0, -90), (1.5, -38), (5.5, -37), (7.0, -31), (8.4, -36), (9.6, -30), (10.8, -36), (12.8, -40), (14.0, -90)])[:, None]
both(w, 12.0, 0.0, "dry wind", stem="FX", az=[(0.0, -40.0, 3.0, 0.0), (7.0, 40.0, 2.5, 5.0), (14.0, 110.0, 3.5, 0.0)], width=50.0, el=0.0, rv=-12.0, room="air")
# ---- 66.6 one drop, then a light rain
dr = hit("Water Drips Drops.M", 0.02, 0.5) * db(-11)
both(dr, 66.6, 0.15, "one drop", stem="FX", az=10.0, dist=0.6, el=30.0, rv=-10.0, room="air")
rn = loop("Rain 4", 8.0, 10.0, mono=False); rn = rmsn(lpf(hpf(rn, 300.0), 9000.0))
rn = rn * env(len(rn), [(0, -90), (2.5, -38), (4.5, -33), (6.5, -35), (8.0, -90)])[:, None]
both(rn, 67.0, 0.0, "light rain", stem="FX", az=0.0, width=90.0, el=25.0, rv=-14.0, room="air")
for k in range(9):                                                        # a few single drops round the head as it starts
    t = 67.2 + float(rng.uniform(0, 4.5)); d = hit("Water Drips Drops.M", 0.02, 0.45, k % 4) * db(float(rng.uniform(-25, -19)))
    both(speed(d, float(rng.uniform(0.85, 1.2))), t, float(rng.uniform(-0.8, 0.8)), f"drop {k}", stem="FX", az=float(rng.uniform(-170, 170)), dist=float(rng.uniform(1.2, 3.0)), el=float(rng.uniform(-20, 40)), rv=-12.0, room="air")
# ---- 71.4 the seed into the pond
pl = speed(hit("Water Drip", 0.03, 0.9), 0.62); pl = lpf(pl, 4500.0); pl = pl / (np.abs(pl).max() + 1e-9) * db(-14)
both(pl, 71.4, 0.0, "seed plop", stem="FX", az=0.0, dist=1.0, el=-25.0, rv=-9.0, room="air")
lap = rmsn(lpf(hpf(loop("Marsh Day", 3.0, 20.0, mono=True), 200), 2500)) * env(int(3.0 * SR), [(0, -90), (0.3, -35), (1.5, -38), (3.0, -90)])
both(lap, 71.6, 0.0, "ripple", stem="FX", az=0.0, dist=1.5, el=-25.0, rv=-12.0, room="air")
# ---- 79.6 the glow: the song's own chord there, high, slow, a breath of shimmer
plan = json.load(open(f"{S}/arr3/plan.json")); NM = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
ch = [c for c in plan["chords"] if c[0] <= 79.6][-1][1]; root = next(i for i in range(12) if ch.startswith(NM[i]) and (len(NM[i]) == 2 or not ch[1:2] in ("#", "b")))
q = ch[len(NM[root]):].split("/")[0]; iv = {"": (0, 4, 7), "m": (0, 3, 7), "sus2": (0, 2, 7), "sus4": (0, 5, 7), "add9": (0, 2, 4, 7), "6": (0, 4, 7, 9), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "7": (0, 4, 7, 10)}.get(q, (0, 4, 7))
gd = 4.5; tt = np.arange(int(gd * SR)) / SR; gl = np.zeros_like(tt)
for k, i in enumerate(iv):
    f0 = 440.0 * 2 ** ((84 + (root + i) % 12 - 69) / 12.0)
    gl += np.sin(2 * np.pi * f0 * tt + k) * (0.6 + 0.4 * np.sin(2 * np.pi * (0.7 + 0.2 * k) * tt)) + 0.3 * np.sin(2 * np.pi * 2 * f0 * tt)
gl *= np.sin(np.pi * np.clip(tt / gd, 0, 1)) ** 2; gl = (gl / np.abs(gl).max() * db(-21)).astype(np.float32)
both(gl, 79.4, 0.0, f"glow ({ch})", stem="FX", az=0.0, dist=1.4, el=-20.0, rv=-6.0, room="air")
# ---- 121.2 a match and a small flame
mt = hit("Match", 0.15, 1.8) * db(-13)
both(mt, 120.9, -0.2, "match", stem="FX", az=-20.0, dist=0.8, el=-5.0, rv=-12.0, room="air")
# ---- the night comes back: crickets from the final chorus, frogs from 122 s
cr = loop("Crickets FX 01", T - 112.0 + 1.0, 5.0, mono=False); cr = rmsn(hpf(cr, 1500.0))
cr = cr * env(len(cr), [(0, -90), (4.0, -43), (14.0, -38), (24.0, -35), (T - 112.0 - 4.0, -36), (T - 112.0, -90)])[:, None]
both(cr, 112.0, 0.0, "crickets", stem="AMB", az=0.0, width=120.0, el=10.0, rv=-16.0, room="air")
fr = loop("Night Frogs and Crickets", T - 122.0 + 1.0, 8.0, mono=False); fr = rmsn(hpf(fr, 120.0))
fr = fr * env(len(fr), [(0, -90), (5.0, -46), (8.0, -39), (T - 122.0 - 5.0, -37), (T - 122.0, -90)])[:, None]
both(fr, 122.0, 0.0, "frogs", stem="AMB", az=180.0, width=110.0, el=-5.0, rv=-14.0, room="air")
fg = snd.S("Frog", mono=True)
for k, (t, az) in enumerate(((126.4, 60.0), (131.3, -75.0), (137.8, 120.0), (143.6, -130.0))):            # a few frogs close by, in the breaths
    c = hit("Frog", 0.1, 1.2, k) * db(-20)
    both(c, t, float(np.sin(np.radians(az))), f"frog {k}", stem="FX", az=az, dist=2.2, el=-10.0, rv=-12.0, room="air")
# ---- render, write, add to mix 5
os.makedirs(f"{S}/story", exist_ok=True)
o = M.render("bin", stems=("FX", "AMB")); sb = sum(o.values())[:n]
sf.write(f"{S}/story/story_bin.wav", sb, SR, subtype="FLOAT"); sf.write(f"{S}/story/story_stereo.wav", ST, SR, subtype="FLOAT")
json.dump(EV, open(f"{S}/story/plan.json", "w"), ensure_ascii=False, indent=0)
import pyloudnorm as pyln
mt_ = pyln.Meter(SR)
def L(x): return mt_.integrated_loudness(np.asarray(x, np.float64))
for lay, src, layer in (("stereo", f"{S}/mix5/stereo/song.wav", ST), ("bin", f"{S}/mix5/bin/song.wav", sb)):
    y = sf.read(src, dtype="float32")[0][:n]; z = y + layer[:n]                                              # the layer's levels are absolute (dBFS above)
    gb = -14.0 - L(z)
    for _ in range(3): z2, _g = snd.limiter(z * db(gb), -1.0); gb += -14.0 - L(z2)
    os.makedirs(f"{OUT}/{lay}", exist_ok=True); sf.write(f"{OUT}/{lay}/song.wav", z2, SR, subtype="PCM_24"); print(lay, "%.2f LUFS" % L(z2), flush=True)
print(len(EV), "events;", ", ".join(e["name"] for e in EV if not e["name"].startswith("drop")))
