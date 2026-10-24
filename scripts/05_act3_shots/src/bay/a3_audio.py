"""Act 3 rough-cut sound (system python3: numpy + scipy). Timeline = shots_v2.py in order (every shot, its dur).
Layers, all procedural except voices and score:
  ambience per shot  wind + grass (gusts), creek / pond babble, waterfall roar (by distance), lagoon lapping, rain + drops +
                     thunder (storm), night: soft wind + an alien insect chorus (FM chirps) + a low gliding call
  effects            lander engines (approach / hover / touchdown thump), hatch hiss + clunk, footsteps on walking shots
                     (pace from the walk speed), splashes (scoop / running through shallows), mothership rumble, recorder
                     chimes, space drone (orbit), re-entry roar, home sandstorm + receiver chime
  voices             vo/choice.json takes (Qwen3-TTS clones), placed per shot, Grandpa's memory line with a soft reverb
  music              music/v5_symphonic/guide.wav, the Act 3 part (132.46-424.5 s) time-warped piecewise onto the Act 3
                     sections so the closing climax lands on the reunion; ducked -9 dB under voices
-> audio/act3_rough_mix.wav (48 kHz stereo) + audio/act3_rough_stems/*.wav"""
import json, math, os, subprocess
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, resample_poly, fftconvolve
R = "~/Movies/NAIWA_BEYOND"; SR = 48000
exec(open(f"{R}/src/bay/shots_v2.py").read())
rng = np.random.default_rng(7)
starts = {}; t = 0.0
for s in SHOTS:
    starts[s["id"]] = (t, float(s["dur"])); t += s["dur"]
TOTAL = t; N = int(TOTAL * SR) + SR
os.makedirs(f"{R}/audio/act3_rough_stems", exist_ok=True)
print("Act 3 timeline %.1f s, %d shots" % (TOTAL, len(SHOTS)))


def bp(x, lo, hi, order=2):
    sos = butter(order, [lo / (SR / 2), hi / (SR / 2)], btype='band', output='sos'); return sosfilt(sos, x, axis=0)


def lp(x, hi, order=2):
    sos = butter(order, hi / (SR / 2), btype='low', output='sos'); return sosfilt(sos, x, axis=0)


def hp(x, lo, order=2):
    sos = butter(order, lo / (SR / 2), btype='high', output='sos'); return sosfilt(sos, x, axis=0)


def pink(n, ch=2):
    w = rng.standard_normal((n, ch)); f = np.fft.rfft(w, axis=0); k = np.arange(f.shape[0]); k[0] = 1
    return np.fft.irfft(f / np.sqrt(k)[:, None], n=n, axis=0)


def norm(x, rms):
    r = np.sqrt(np.mean(x ** 2)) + 1e-9; return x * (rms / r)


def env(n, attack=0.6, release=0.8):
    e = np.ones(n); a = min(int(attack * SR), n // 2); r_ = min(int(release * SR), n // 2)
    e[:a] = np.linspace(0, 1, a); e[n - r_:] = np.minimum(e[n - r_:], np.linspace(1, 0, r_)); return e[:, None]


def gusts(n, rate=0.12, depth=0.6):
    k = max(4, int(n / SR * rate * 4)); pts = rng.uniform(1 - depth, 1, k)
    return np.interp(np.arange(n), np.linspace(0, n, k), pts)[:, None]


def place(bus, x, t0):
    i = int(t0 * SR)
    if i < 0:
        x = x[-i:]; i = 0
    j = min(len(bus), i + len(x))
    if j > i:
        bus[i:j] += x[: j - i]


amb = np.zeros((N, 2)); fx = np.zeros((N, 2)); vox = np.zeros((N, 2))
AMB = {  # shot -> list of (kind, level dBFS rms)
}
for s in SHOTS:
    sid = s["id"]; k = []
    night = s.get("tod") is not None and (s["tod"] >= 18.4 or s["tod"] < 5.5)
    if s["kind"] == "space":
        k = [("space", -32)]
    elif s["kind"] == "insert" and sid == "A2":
        k = [("reentry", -22)]
    elif sid == "C2":                                                    # under the pool surface: muffled, bubbles
        k = [("underwater", -30)]
    elif s["kind"] == "insert":
        k = [("room", -40)]
    elif s["kind"] == "home":
        k = [("sandstorm", -26)]
    else:
        k.append(("wind", -36 if not night else -42))
        if sid.startswith("B7") or sid.startswith("B8"):
            k.append(("waterfall", -22))
        elif sid in ("B9",):
            k.append(("waterfall", -30)); k.append(("creek", -32))
        elif sid in ("B6", "B5", "B4"):
            k.append(("creek", -36)); k.append(("lagoon", -34 if sid == "B4" else -40)); k.append(("waterfall", -46))
        elif sid[0] in "CDEFG" or sid in ("B10",):
            k.append(("creek", -38))
        if s.get("rain"):
            k.append(("rain", -24 if sid != "D3" else -28))
        if night:
            k.append(("insects", -38))
        if sid[0] in "BDG" and not night:
            k.append(("grass", -40))
    AMB[sid] = k
for s in SHOTS:
    sid = s["id"]; t0, d = starts[sid]; n = int((d + 1.0) * SR)
    for kind, lvl in AMB[sid]:
        a = 10 ** (lvl / 20)
        if kind == "wind":
            x = lp(pink(n), 900) * gusts(n, 0.15, 0.7)
        elif kind == "grass":
            x = bp(rng.standard_normal((n, 2)), 2500, 9000) * gusts(n, 0.5, 0.9) ** 3
        elif kind == "creek":
            x = bp(pink(n), 350, 4200) * (0.7 + 0.3 * np.abs(lp(rng.standard_normal((n, 1)), 9)) * 6)
        elif kind == "waterfall":
            x = lp(pink(n), 2500) * 0.8 + bp(rng.standard_normal((n, 2)), 1500, 7000) * 0.2
        elif kind == "lagoon":
            sw = (0.5 + 0.5 * np.sin(2 * np.pi * np.arange(n) / SR / 5.5 + rng.uniform(0, 6)))[:, None] ** 2
            x = bp(pink(n), 200, 1800) * sw
        elif kind == "rain":
            x = hp(rng.standard_normal((n, 2)), 1800) * 0.7
            drops = np.zeros((n, 2)); idx = rng.integers(0, n - 400, int(d * 60))
            for ii in idx:
                drops[ii:ii + 300, rng.integers(0, 2)] += np.exp(-np.arange(300) / 40.0) * rng.uniform(0.3, 1.0) * np.sin(np.arange(300) * rng.uniform(0.3, 0.9))
            x = x + drops * 2.0
            if sid == "D3":
                th = lp(rng.standard_normal((int(4 * SR), 2)), 120) * np.exp(-np.linspace(0, 5, int(4 * SR)))[:, None]
                x[int(1.5 * SR): int(1.5 * SR) + len(th)] += norm(th, 0.5)[: max(0, n - int(1.5 * SR))] if n > int(1.5 * SR) else 0
        elif kind == "insects":
            x = np.zeros((n, 2))
            for _ in range(int(d * 5)):
                f0 = rng.uniform(2800, 6200); L = int(rng.uniform(0.03, 0.12) * SR); tt = np.arange(L) / SR
                ch = np.sin(2 * np.pi * f0 * tt + 3.0 * np.sin(2 * np.pi * rng.uniform(40, 120) * tt)) * np.hanning(L)
                for rep in range(rng.integers(2, 6)):
                    i0 = rng.integers(0, max(1, n - L)); x[i0:i0 + L, rng.integers(0, 2)] += ch * rng.uniform(0.3, 1.0)
            if rng.random() < 0.8:                                          # a low gliding alien call
                L = int(2.5 * SR); tt = np.arange(L) / SR; f = 180 + 120 * np.sin(np.pi * tt / 2.5)
                call = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.hanning(L) * 0.6
                i0 = rng.integers(0, max(1, n - L)); x[i0:i0 + L] += np.stack([call, call * 0.7], 1)
        elif kind == "space":
            tt = np.arange(n) / SR; x = np.stack([np.sin(2 * np.pi * 41 * tt), np.sin(2 * np.pi * 41.3 * tt)], 1) * 0.5 + lp(pink(n), 200) * 0.5
        elif kind == "reentry":
            x = lp(pink(n), 1500) * gusts(n, 2.0, 0.6) + bp(rng.standard_normal((n, 2)), 300, 900) * 0.3
        elif kind == "sandstorm":
            x = bp(pink(n), 300, 5000) * gusts(n, 0.4, 0.8)
        elif kind == "room":
            x = lp(pink(n), 300)
        elif kind == "underwater":
            x = lp(pink(n), 240) * (0.8 + 0.2 * gusts(n, 0.3, 0.5))
            for _ in range(int(d * 3)):                                    # small rising bubbles: short upward chirps
                L = int(rng.uniform(0.02, 0.05) * SR); tt = np.arange(L) / SR; f = rng.uniform(500, 1100) * (1 + 3 * tt / tt[-1])
                b = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 70)
                i0 = rng.integers(0, max(1, n - L)); x[i0:i0 + L, rng.integers(0, 2)] += b * rng.uniform(0.2, 0.6) * np.abs(x).max()
        else:
            continue
        place(amb, norm(x, a) * env(n, 0.5, 1.0), t0 - 0.5)


def fx_ship(t0, d, approach=True):
    n = int(d * SR); tt = np.arange(n) / SR
    hum = sum(np.sin(2 * np.pi * f * tt) / (i + 1) for i, f in enumerate((55, 110, 165, 220)))
    jet = lp(pink(n)[:, 0], 3000)
    x = np.stack([hum * 0.4 + jet, hum * 0.4 + jet * 0.9], 1)
    ramp = np.linspace(0.3, 1.0, n)[:, None] if approach else np.ones((n, 1))
    place(fx, norm(x, 0.06) * ramp * env(n, 0.8, 1.2), t0)


def fx_thump(t0, lvl=0.35):
    n = int(1.2 * SR); x = lp(rng.standard_normal(n), 90) * np.exp(-np.linspace(0, 8, n))
    place(fx, np.stack([x, x], 1) * lvl / (np.abs(x).max() + 1e-9), t0)


def fx_hiss(t0):
    n = int(1.6 * SR); x = hp(rng.standard_normal(n), 3000) * np.exp(-np.linspace(0, 3, n))
    place(fx, np.stack([x, x], 1) * 0.08 / (np.abs(x).max() + 1e-9), t0); fx_thump(t0 + 1.4, 0.18)


def fx_steps(t0, d, interval, lvl=0.05, wet=False):
    tt = t0 + 0.2
    while tt < t0 + d - 0.2:
        n = int(0.12 * SR); x = (bp(rng.standard_normal(n), 120, 1800) if not wet else bp(rng.standard_normal(n), 600, 6000)) * np.exp(-np.linspace(0, 6, n))
        place(fx, np.stack([x, x], 1) * lvl * rng.uniform(0.7, 1.0) / (np.abs(x).max() + 1e-9), tt); tt += interval * rng.uniform(0.92, 1.08)


def fx_splash(t0, lvl=0.12):
    n = int(0.8 * SR); x = bp(rng.standard_normal(n), 800, 9000) * np.exp(-np.linspace(0, 5, n))
    place(fx, np.stack([x, x * 0.9], 1) * lvl / (np.abs(x).max() + 1e-9), t0)


def fx_chime(t0, notes=(1318.5, 1760.0), lvl=0.06):
    for i, f in enumerate(notes):
        n = int(0.6 * SR); tt = np.arange(n) / SR; x = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 6)
        place(fx, np.stack([x, x], 1) * lvl, t0 + 0.14 * i)


for s in SHOTS:
    sid = s["id"]; t0, d = starts[sid]
    if sid in ("A3", "A4"):
        fx_ship(t0, d, approach=True)
    if sid == "A5":
        fx_ship(t0, d - 0.5, approach=False); fx_thump(t0 + d - 1.0)
    if sid == "B1":
        fx_hiss(t0 + 0.3)
    wk = s.get("walk")
    if wk:
        fx_steps(t0, d, 0.3 if wk.get("run") else 0.62, 0.07 if wk.get("run") else 0.045, wet=(sid == "G7"))
        if sid == "G7":
            for k in range(4):
                fx_splash(t0 + 1.0 + k * 0.6, 0.10)
    if sid in ("B4", "B8"):
        fx_splash(t0 + 2.0, 0.07)
    if sid == "C2":
        fx_splash(t0 + 0.4, 0.05)
    if sid == "G2":
        n = int(d * SR); x = lp(pink(n), 80); place(fx, norm(x, 0.12) * env(n, 2.0, 1.0), t0)
    if sid in ("G3", "G4"):
        fx_ship(t0, d, approach=(sid == "G3"))
        if sid == "G4":
            fx_thump(t0 + d - 1.5)
    if sid == "E4b":                                                     # the hand in the water: rings of light
        fx_chime(t0 + 1.4, (1318.5, 1760.0, 2637.0), 0.04); fx_splash(t0 + 1.35, 0.03)
    if sid == "F1":
        fx_chime(t0 + 0.3); fx_chime(t0 + d - 1.2, (1760.0, 2093.0))
    if sid == "F2":
        fx_chime(t0 + d - 1.5, (2093.0, 2637.0), 0.05)
    if sid == "F4":
        fx_chime(t0 + 1.8, (880.0, 1318.5, 1760.0), 0.07)

# voices
CH = json.load(open(f"{R}/vo/choice.json"))
VO = [("B1", "L13", 0.25, 1.0), ("B4", "L11", 4.6, 1.0), ("B8", "L06", 3.2, 0.9), ("C2", "L12", 4.3, 0.75), ("C3", "L02", 1.5, 0.8),
      ("F1", "L14", 0.8, 1.0), ("F2", "L10", 2.2, 0.9), ("F4", "L03", 2.6, 1.0), ("G8", "L07", 1.6, 1.0)]
duck = np.ones(N)
for sid, key, off, gain in VO:
    if key not in CH or sid not in starts:
        print("skip VO", sid, key); continue
    sr, a = wavfile.read(CH[key]["file"]); a = a.astype(np.float32)
    if a.dtype.kind == 'i' or np.abs(a).max() > 2:
        a = a / 32768.0
    if a.ndim > 1:
        a = a.mean(1)
    if sr != SR:
        a = resample_poly(a, SR, sr)
    a = a / (np.abs(a).max() + 1e-9) * 0.55 * gain
    if key == "L02":                                                     # memory: soft room reverb, a touch darker
        ir = rng.standard_normal(int(1.2 * SR)) * np.exp(-np.linspace(0, 7, int(1.2 * SR)))
        dry = np.concatenate([lp(a[:, None], 5000)[:, 0], np.zeros(int(1.2 * SR))])
        wet = fftconvolve(a, ir)[: len(dry)]; wet = wet / (np.abs(wet).max() + 1e-9) * 0.25
        a = dry[: len(wet)] + wet
    t0 = starts[sid][0] + off
    place(vox, np.stack([a, a], 1), t0)
    i, j = int((t0 - 0.3) * SR), int((t0 + len(a) / SR + 0.4) * SR)
    duck[max(0, i):min(N, j)] = 10 ** (-9 / 20)
from scipy.ndimage import uniform_filter1d
duck = uniform_filter1d(duck, size=int(0.25 * SR), mode='nearest')                  # smooth ducking ramps

# music: piecewise warp of the guide track's Act 3 part onto the Act 3 sections
SEC_NEW = [("A1", "B1"), ("B1", "C1"), ("C1", "E1"), ("E1", None)]          # arrival / search / planting + days / bloom..reunion
OLD = [132.458, 168.458, 234.458, 303.458, 424.5]
sr_m, m = wavfile.read(f"{R}/music/v5_symphonic/guide.wav"); m = m.astype(np.float32) / 32768.0
if sr_m != SR:
    m = resample_poly(m, SR, sr_m, axis=0)
mus = np.zeros((N, 2))
for k, (a_id, b_id) in enumerate(SEC_NEW):
    n0 = starts[a_id][0]; n1 = starts[b_id][0] if b_id else TOTAL
    seg = m[int(OLD[k] * SR): int(OLD[k + 1] * SR)]
    tgt = int((n1 - n0) * SR)
    if len(seg) < 10 or tgt < 10:
        continue
    tmp_in, tmp_out = f"{R}/audio/act3_rough_stems/_seg_in.wav", f"{R}/audio/act3_rough_stems/_seg_out.wav"
    wavfile.write(tmp_in, SR, (seg * 32767).astype(np.int16))
    ratio = len(seg) / tgt                                               # > 1: speed up
    chain = []
    r_ = ratio
    while r_ > 2.0:
        chain.append("atempo=2.0"); r_ /= 2.0
    while r_ < 0.5:
        chain.append("atempo=0.5"); r_ /= 0.5
    chain.append(f"atempo={r_:.6f}")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp_in, "-filter:a", ",".join(chain), "-ar", str(SR), "-ac", "2", tmp_out], check=True)
    _, w = wavfile.read(tmp_out); w = w.astype(np.float32) / 32768.0
    print("music section", a_id, "->", b_id, "src %.1f s -> %.1f s, got %.1f s" % (len(seg) / SR, tgt / SR, len(w) / SR))
    w = w[:tgt]; f = min(int(1.5 * SR), len(w) // 4)
    w[:f] *= np.linspace(0, 1, f)[:, None]; w[-f:] *= np.linspace(1, 0, f)[:, None]
    place(mus, w, n0)
mus = norm(mus, 10 ** (-24 / 20)) * duck[:, None]
mix = amb * 1.0 + fx * 1.0 + vox * 1.0 + mus
peak = np.abs(mix).max()
if peak > 0.95:
    mix *= 0.95 / peak
for name, x in (("ambience", amb), ("fx", fx), ("voice", vox), ("music", mus)):
    wavfile.write(f"{R}/audio/act3_rough_stems/{name}.wav", SR, (np.clip(x, -1, 1) * 32767).astype(np.int16))
wavfile.write(f"{R}/audio/act3_rough_mix.wav", SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
json.dump({k: v for k, v in starts.items()}, open(f"{R}/audio/act3_rough_timeline.json", "w"), indent=1)
print("wrote audio/act3_rough_mix.wav %.1f s, peak %.2f" % (TOTAL, np.abs(mix).max()))
