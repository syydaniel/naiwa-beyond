"""mix s26, the stems of the finished film for Resolve: s25 for the film (0 - 336.54 s, frame 8077 at 24 fps = the end of G10),
then the end credits (work/credits_live/full: 171.1 s; the song is 《留灯》 mix 6 with the film's voices and the story layer, plus the
credits' shutters / projector / meme laugh / crew). The song part of s25 (MX_vocal + the song piano in MX_piano) stops at frame 8077; the
score and ambience tails fade over 0.6 / 2 s. The credits audio is matched to the loudness of s25 after frame 8077. Same stems as s25
(tracks 1-10 + bin master)."""
import numpy as np, soundfile as sf, pyloudnorm as pyln
R = "~/Movies/NAIWA_BEYOND"; S25 = f"{R}/audio/v8/out/s25"; O = f"{R}/audio/v8/out/s26"; SR = 48000
T0 = 8077 / 24; CR = f"{R}/work/credits_live/full/stems"; N = int(round((8077 + 4106) / 24 * SR)); i0 = int(round(T0 * SR))
m = pyln.Meter(SR); L = lambda x: m.integrated_loudness(x.astype(np.float64))
old = sf.read(f"{S25}/stereo/master.wav", dtype="float32")[0][i0:]; song = sf.read(f"{CR}/song.wav", dtype="float32")[0]
g = 10 ** ((L(old[: len(song)]) - L(song[: len(old)])) / 20); print("credits gain %.1f dB" % (20 * np.log10(g)))
def fit(x): return np.pad(x, ((0, max(0, N - len(x))), (0, 0)))[:N]
def cut(x, fade):
    x = fit(x).copy(); k = int(fade * SR); w = np.cos(np.linspace(0, np.pi / 2, k)) ** 2 if k else np.zeros(0); x[i0:i0 + k] *= w[:, None]; x[i0 + k:] = 0; return x
def add(x, y): y = y * g; x[i0:i0 + len(y)] += y[: N - i0]; return x
CRED = {"MX_vocal": [f"{CR}/song.wav"], "FX": [f"{CR}/sfx.wav", f"{CR}/laugh.wav"]}
for st in ("DX", "MX_piano", "MX_strings", "MX_brass", "MX_choir", "MX_vocal", "MX_colour", "MX_percussion", "FX", "AMB"):
    x = sf.read(f"{S25}/stereo/{st}.wav", dtype="float32")[0]
    x = cut(x, 0.0 if st in ("MX_vocal",) else 0.25 if st == "MX_piano" else 2.0 if st == "AMB" else 0.6)
    for p in CRED.get(st, []): x = add(x, sf.read(p, dtype="float32")[0])
    sf.write(f"{O}/stereo/{st}.wav", x, SR, subtype="FLOAT")
mst = sum(sf.read(f"{O}/stereo/{s}.wav", dtype="float32")[0] for s in ("DX", "MX_piano", "MX_strings", "MX_brass", "MX_choir", "MX_vocal", "MX_colour", "MX_percussion", "FX", "AMB"))
sf.write(f"{O}/stereo/master.wav", mst, SR, subtype="FLOAT")
b = cut(sf.read(f"{S25}/bin/master.wav", dtype="float32")[0], 0.6)
for p in (f"{CR}/song.wav", f"{CR}/sfx.wav", f"{CR}/laugh.wav"): b = add(b, sf.read(p, dtype="float32")[0])
sf.write(f"{O}/bin/master.wav", b, SR, subtype="FLOAT"); print("s26 %.2f s, peak %.2f dBFS" % (N / SR, 20 * np.log10(np.abs(mst).max())))
