"""《留灯》: a DESIGNED 8D mix of the ending song (a voice that turns round the head is sometimes hard to follow, so the voice stays
put and the movement is designed). From immersive-music practice (Atmos mixers: the lead voice, bass and main melody stay on the FRONT WALL; movement goes to
sounds that are static by nature, pads / repeating figures / ambience; delays, not reverb, carry the voice's space, ducked under the singing):
- the VOICE stays in front, close (1.0 m), a small sway (+-10 deg) from phrase to phrase, centre in the final chorus; two quiet doubles open the
  final chorus to +-40 deg; its 8D life is its SHADOW: echo throws at the ends of sections spiral away from it (front -> side -> behind -> above),
  and its hall tail blooms behind / above, ducked while it sings;
- the music moves by the arrangement: strings come round from behind in pre-chorus 1; the pad wraps the head in the choruses and closes the
  circle in the final chorus; the descant drifts across the front in chorus 1, circles overhead in chorus 2 and the final chorus; harp runs sweep
  left -> right; each pizzicato note of the bridge lands somewhere else; cello answers come from behind right to the front; the timpani roll from
  behind; the celesta's four notes ring round above (the lamp);
- the mix: the music gives way to the voice in 1.8-5 kHz (-2 dB while it sings); the voice 2.5 LU over the music; -14 LUFS / -1 dBTP.
  tools_venv/audio/bin/python music/v8/song3/master_mix4.py  ->  mix4/bin/song.wav (+ mix4/plan.json)"""
import os, sys, json, math
import numpy as np, soundfile as sf
R = "~/Movies/NAIWA_BEYOND"; S = f"{R}/music/v8/song3"; A3 = f"{S}/arr3"; OUT = f"{S}/mix4"; os.makedirs(f"{OUT}/bin", exist_ok=True)
src = open(f"{S}/master_mix3.py").read(); G = {"__name__": "mm3_part"}
exec(compile(src[: src.index("# ---- the music")], "master_mix3.py", "exec"), G)       # the Smule voice and its chain from master_mix3.py -> v (dry), voc (with its sends)
load, L, hp, lp, board, send, db, limiter, pb, SR, fit = (G[k] for k in ("load", "L", "hp", "lp", "board", "send", "db", "limiter", "pb", "SR", "fit")); bp = G["G"]["bp"]
v = G["v"]; n = len(v); T = n / SR
sys.path.insert(0, f"{R}/audio/v8"); sys.path.insert(0, f"{R}/music/v8"); from eng import Mix; from sso import Inst
FORM = json.load(open(f"{S}/arr/plan.json"))["form"]; SEC = {nm: (a, b) for (nm, a, e), (_, b, _) in zip(FORM, FORM[1:])}
NOTES = json.load(open(f"{A3}/notes.json")); beat = 60.0 / 73.8
# ---------------------------------------------------------------------------------------------- the voice's envelope (ducking) and phrases
h = int(0.01 * SR); e = np.sqrt(np.convolve(v.astype(np.float64) ** 2, np.ones(h * 3) / (h * 3), "same")); edb = 20 * np.log10(e + 1e-9)
sing = np.clip((edb - (np.percentile(edb[edb > -90], 90) - 30)) / 12.0, 0, 1)
a_, r_ = math.exp(-1 / (0.03 * SR)), math.exp(-1 / (0.30 * SR)); env = np.empty(n, np.float32); s_ = 0.0
for i in range(0, n, 48):                                                  # attack 30 ms / release 300 ms, at 1 ms resolution
    x = sing[i]; c = a_ ** 48 if x > s_ else r_ ** 48; s_ = c * s_ + (1 - c) * x; env[i:i + 48] = s_
DIPS = [(18.62, .51), (24.94, .46), (31.38, 1.59), (46.34, .26), (51.42, 1.75), (58.96, .43), (62.3, .22), (65.46, .55), (78.56, .29), (89.12, 4.08),
        (98.56, .8), (105.5, 1.34), (109.28, .53), (125.62, .46), (126.97, .31), (130.67, 1.82), (133.97, 1.97), (136.07, 13.9)]   # breaths >= 0.22 s
def duck(x, depth=-2.0, lo=1800.0, hi=5000.0):                            # the music gives way to the voice in its presence band
    g = (db(depth) - 1.0) * env[: len(x)]; b = bp(x, lo, hi); return (x + b * (g[:, None] if x.ndim == 2 else g)).astype(np.float32)
def seg(x, a, b, fi=1.5, fo=1.5):                                          # a section of a stem, with fades, as its own object
    i0, i1 = max(0, int((a - fi) * SR)), min(len(x), int((b + fo) * SR)); y = x[i0:i1].copy(); m = len(y); w = np.ones(m, np.float32)
    k0, k1 = int(fi * SR), int(fo * SR)
    if k0: w[:min(k0, m)] = np.sin(np.linspace(0, np.pi / 2, k0))[:m] ** 2
    if k1: w[max(0, m - k1):] = np.cos(np.linspace(0, np.pi / 2, k1))[-min(k1, m):] ** 2
    return y * (w[:, None] if y.ndim == 2 else w), i0 / SR
def arc(t0, t1, az0, az1, d0, d1, e0, e1, step=0.1):                       # a path (relative to the object's start) easing from one place to another
    tt = np.arange(0.0, t1 - t0 + step, step); u = 0.5 - 0.5 * np.cos(np.pi * np.clip(tt / max(1e-6, t1 - t0), 0, 1))
    return [(float(t), float(az0 + (az1 - az0) * k), float(d0 + (d1 - d0) * k), float(e0 + (e1 - e0) * k)) for t, k in zip(tt, u)]
def circle(dur, az0, period, sense, dist, el, step=0.1, ramp=3.0):         # a slow turn that eases in and out
    tt = np.arange(0.0, dur + step, step); w = (360.0 / period) * np.sin(np.pi / 2 * np.clip(np.minimum(tt, dur - tt) / ramp, 0, 1)) ** 2
    az = az0 + sense * np.concatenate([[0.0], np.cumsum((w[1:] + w[:-1]) / 2 * step)])
    return [(float(t), float(a), dist, el) for t, a in zip(tt, az)]
M = Mix(T + 4.0); M.room("hall", -1.0, T + 4, "Opulent Ballroom", wet=-13.0, hp=140.0, pre=0.02, lp=7500.0)
PLAN = []
def put(x, t, stem, az, name, **kw):
    M.add(x, t, stem=stem, az=az, name=name, **kw); PLAN.append(dict(name=name, t=round(t, 2), dur=round(len(x) / SR, 2), az=(az if isinstance(az, (int, float)) else [round(az[0][1]), round(az[-1][1])])))
# ---------------------------------------------------------------------------------------------- levels (as in master_mix3.py: music -18 LUFS, the voice over it)
VOICE_LU = float(os.environ.get("VOICE_LU", "3.8"))           # 3.8 here = ~2.5 LU after the binaural render (rooms and wraps add to the music)
ORCH = {"pad": -27.0, "low": -29.0, "cello": -26.0, "descant": -26.0, "harp": -30.0, "pizz": -28.0, "timp": -33.0, "celesta": -31.0}
stems = {k: fit(load(f"{A3}/{k}.wav")) for k in ORCH}; stems = {k: hp(x, 40 if k in ("low", "timp") else 90) for k, x in stems.items()}
gain = {k: db(lv - L(stems[k])) for k, lv in ORCH.items()}
bk = fit(load(f"{S}/sep/revive2_other.wav")); gain["base"] = db(-18.0 - L(bk))
mus_ref = bk * gain["base"] + sum(stems[k] * gain[k] for k in ORCH); gm_ = db(-18.0 - L(mus_ref))                  # the music bus to -18 LUFS
gain = {k: g * gm_ for k, g in gain.items()}
vg = db(-18.0 + VOICE_LU - L(np.stack([v, v], 1)))
# ---------------------------------------------------------------------------------------------- the voice
sw = []; sgn = 1.0; t_prev = 0.0                                           # sway: phrase to phrase, moving only inside the breaths
for t0, d in DIPS:
    sw.append((t0, t0 + min(d, 0.6), sgn * 10.0)); sgn = -sgn
keys = [(0.0, 0.0, 1.0, 2.0)]; cur = 0.0
for t0, t1, az in sw:
    if SEC["final"][0] - 0.5 <= t0 < SEC["outro"][0]: az = 0.0
    keys += [(t0, cur, 1.0, 2.0), (t1, az, 1.0, 2.0)]; cur = az
put(v * vg, 0.0, "DX", keys, "voice", dist=1.0, el=2.0, rv=-24.0, room="hall")
a, b = SEC["final"]                                                        # two quiet doubles open the final chorus
for k, (dl, az, lpf_) in enumerate(((0.014, -40.0, 9000.0), (0.021, 40.0, 8500.0))):
    x = np.concatenate([np.zeros(int(dl * SR), np.float32), v])[:n]; x = lp(hp(x, 180), lpf_) * vg * db(-11.0); y, t = seg(x, a, b - 0.5, 2.0, 2.5)
    put(y, t, "DX", az, f"double{k}", dist=1.6, el=4.0, rv=-16.0, room="hall")
THROWS = [(51.42, 1.0, 0.8), (89.12, -1.0, 0.9), (98.56, 1.0, 0.55), (105.5, -1.0, 0.8), (130.67, 1.0, 0.9), (136.07, -1.0, 1.0)]   # (phrase end, sense, tail s)
for te, sense, tail in THROWS:                                             # the last word, again and again, spiralling away
    i0, i1 = int((te - tail) * SR), int((te + 0.15) * SR); w_ = v[i0:i1].copy(); m = len(w_); f_ = np.ones(m, np.float32)
    f_[: int(0.05 * SR)] = np.linspace(0, 1, int(0.05 * SR)); f_[-int(0.12 * SR):] = np.linspace(1, 0, int(0.12 * SR)); w_ *= f_
    for k, (lv, az, el, lpf_) in enumerate(((-9.0, 55.0, 6.0, 7000.0), (-13.0, 115.0, 14.0, 5500.0), (-17.0, 170.0, 24.0, 4500.0), (-21.0, 225.0, 34.0, 3600.0))):
        t = te - tail + (k + 1) * beat; y = lp(hp(w_, 300), lpf_) * vg * db(lv)
        dk = env[int(t * SR): int(t * SR) + len(y)]; y = y[: len(dk)] * (1.0 - 0.75 * dk)                         # ducked under the singing
        put(y, t, "FX", sense * az, f"throw{te:.0f}_{k}", dist=1.6 + 0.5 * k, el=el, rv=-10.0, room="hall")
hall = send(v, "2.8s_Nice Vocal Hall", 60, 0.0, lo=250, hi=7000) * vg * db(-17.0)                    # the voice's tail: behind and above, ducked
hall = hall * (1.0 - 0.7 * env[:, None]); put(hall, 0.0, "FX", 180.0, "voice_tail", width=80.0, el=25.0, rv=None)
# ---------------------------------------------------------------------------------------------- the music
put(duck(bk * gain["base"]), 0.0, "MX", 0.0, "piano_front", width=35.0, el=-3.0, rv=-22.0, room="hall", lfe=-10.0)
low = stems["low"] * gain["low"]; put(low.mean(1) * math.sqrt(2), 0.0, "MX", 35.0, "celli_basses", dist=2.6, el=-8.0, rv=-15.0, room="hall", lfe=-8.0)
pad = duck(stems["pad"] * gain["pad"])                                     # the pad, section by section
for nm, a, b, path, wd, el in (("pre1", *SEC["pre1"], "behind", 50.0, 25.0), ("chorus1", SEC["chorus1"][0], SEC["chorus1"][1], 0.0, 100.0, 8.0),
                               ("pre2", SEC["pre2"][0], SEC["interlude"][1], 0.0, 100.0, 8.0), ("bridge", *SEC["bridge"], 0.0, 70.0, 16.0),
                               ("verse3", *SEC["verse3"], 0.0, 90.0, 10.0), ("final", *SEC["final"], 0.0, 70.0, 6.0), ("outro", SEC["outro"][0], T, "turn", 80.0, 14.0)):
    y, t = seg(pad, a, b)
    az = arc(0, b - a + 3, 180.0, 0.0, 2.5, 2.5, 30.0, 10.0) if path == "behind" else circle(len(y) / SR, 0.0, 120.0, -1.0, 2.5, el) if path == "turn" else path
    put(y, t, "MX", az, f"pad_{nm}", width=wd, el=el, rv=-12.0, room="hall")
    if nm == "final":                                                      # the circle closes: the pad also behind (swapped sides, 23 ms later)
        yr = np.concatenate([np.zeros((int(0.023 * SR), 2), np.float32), y[:, ::-1]])[: len(y)] * db(-3.0); put(yr, t, "MX", 180.0, "pad_final_rear", width=60.0, el=20.0, rv=-10.0, room="hall")
dsc = duck(stems["descant"] * gain["descant"]).mean(1) * math.sqrt(2)     # the descant
for nm, mode in (("chorus1", "drift"), ("chorus2", "over"), ("final", "over_fast")):
    a, b = SEC[nm]; y, t = seg(dsc, a, b + 1.5, 1.0, 2.0); du = len(y) / SR
    az = arc(0, du, -60.0, -15.0, 2.4, 2.2, 16.0, 22.0) if mode == "drift" else circle(du, -30.0, 22.0 if mode == "over" else 14.0, 1.0, 2.2, 35.0 if mode == "over" else 30.0)
    put(y, t, "FX", az, f"descant_{nm}", dist=2.2, el=20.0, rv=-11.0, room="hall")
SFZ = {"cello": ("Strings - Performance/Cello Solo Legato.sfz", 0.12, 0.9), "harp": ("Concert Harp.sfz", None, 2.0), "pizz_lo": ("Strings - Performance/Celli Pizzicato.sfz", None, 0.5),
       "pizz_hi": ("Strings - Performance/1st Violins Pizzicato.sfz", None, 0.5), "celesta": ("Percussion/Celeste.sfz", None, 2.5)}
INST = {k: Inst(f, attack=att, release=rel) for k, (f, att, rel) in SFZ.items()}
def note_clip(k, notes, g):                                                # notes rendered on their own, at the stem's level
    t0 = min(x[0] for x in notes); y = INST[k].render([(t - t0, d, p, vv) for t, d, p, vv in notes], max(t + d for t, d, p, vv in notes) - t0 + 3.0)
    OFF = {"cello": 0.0, "harp": -2.0, "pizz_lo": 0.0, "pizz_hi": -3.0, "celesta": -6.0}                 # arrange3's per-instrument gains
    return hp(y.mean(1) * math.sqrt(2) * g * db(OFF[k]), 90), t0
phr = []                                                                   # cello answers: one phrase at a time, from behind right to the front
for nt in NOTES["cello"]:
    if phr and nt[0] - (phr[-1][-1][0] + phr[-1][-1][1]) < 0.5: phr[-1].append(nt)
    else: phr.append([nt])
for j, p in enumerate(phr):
    y, t0 = note_clip("cello", p, gain["cello"]); du = len(y) / SR; put(y, t0, "MX", arc(0, du, 130.0, 40.0, 2.2, 1.8, 0.0, 4.0), f"cello_{j}", dist=1.8, el=2.0, rv=-15.0, room="hall")
runs = []                                                                  # harp: each run sweeps left -> right; the last rolled chord left-front
for nt in NOTES["harp"]:
    if runs and nt[0] - runs[-1][-1][0] < 0.3: runs[-1].append(nt)
    else: runs.append([nt])
for j, rn in enumerate(runs):
    for k, nt in enumerate(rn):
        y, t0 = note_clip("harp", [nt], gain["harp"]); az = -80.0 + 160.0 * k / max(1, len(rn) - 1) if len(rn) > 3 else -30.0
        put(y, t0, "FX", az, f"harp_{j}_{k}", dist=2.0, el=8.0, rv=-12.0, room="hall")
SPOTS_LO = [-50.0, 50.0]; SPOTS_HI = [110.0, -150.0, 150.0, -110.0, 70.0, -70.0]   # the pizzicato bridge: every note somewhere else
for k_, spots, el in (("pizz_lo", SPOTS_LO, -4.0), ("pizz_hi", SPOTS_HI, 12.0)):
    for j, nt in enumerate(NOTES[k_]):
        y, t0 = note_clip(k_, [nt], gain["pizz"]); put(y, t0, "FX", spots[j % len(spots)], f"{k_}_{j}", dist=2.0, el=el, rv=-13.0, room="hall")
tm = stems["timp"] * gain["timp"]; y, t = seg(tm, SEC["final"][0] - 3.0, SEC["final"][0] + 3.0, 0.2, 1.5)
put(y.mean(1) * math.sqrt(2), t, "FX", arc(0, len(y) / SR, 180.0, 150.0, 3.5, 3.0, -5.0, -5.0), "timpani", dist=3.5, el=-5.0, rv=-10.0, room="hall")
for j, (nt, az) in enumerate(zip(NOTES["celesta"], (60.0, 150.0, -120.0, -30.0))):
    y, t0 = note_clip("celesta", [nt], gain["celesta"]); put(y, t0, "FX", az, f"celesta_{j}", dist=2.0, el=45.0, rv=-9.0, room="hall")
# ---------------------------------------------------------------------------------------------- render, master
print("objects:", len(M.objs), flush=True)
o = M.render("bin", stems=("DX", "MX", "FX")); yb = sum(o.values())[:n]
print("voice over music %+.1f LU (binaural)" % (L(o["DX"][:n]) - L(o["MX"][:n] + o["FX"][:n])), flush=True)
gb = -14.0 - L(yb)
for _ in range(3): y2, _g = limiter(yb * db(gb), -1.0); gb += -14.0 - L(y2)
sf.write(f"{OUT}/bin/song.wav", y2, SR, subtype="PCM_24")
for k in o: sf.write(f"{OUT}/bin/stem_{k}.wav", o[k][:n] * db(gb), SR, subtype="FLOAT")
json.dump(PLAN, open(f"{OUT}/plan.json", "w"), ensure_ascii=False, indent=0)
print("8D v4: %.2f LUFS, peak %.2f dBFS" % (L(y2), 20 * np.log10(np.abs(y2).max())), flush=True)
