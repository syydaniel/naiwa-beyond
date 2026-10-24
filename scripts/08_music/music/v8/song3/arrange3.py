"""《留灯》: string parts over the take's own backing, written from string-arranging practice
(Sound on Sound "Arranging Strings" part 4; Rabson / Berklee "Writing String Pads"):
- the HARMONY is the take's own, read half bar by half bar from its backing (chord templates scored on the backing's chroma above C3, a little
  on the sung notes; the bass from the backing's low register so inversions stay);
- the VOICE (B2..F#4, median G3) keeps the middle: the pad is voiced close above it, celli / basses under it, the descant far above;
- a pad tells most when it enters and leaves: verse 1 without strings; a staggered entry in pre-chorus 1 (celli, then violas, then violins);
  out for verse 2; back in pre-chorus 2; fullest in the final chorus;
- a solo cello answers the voice only in its breaths (gaps >= 0.9 s): chord tones on the beats, scale steps between;
- a DESCANT over the choruses: few notes, slow, chord tones by step, held across chords where it still fits; chorus 1 on 2nd violins, chorus 2
  on 1st violins, the final chorus in octaves (1st + 2nd violins), celli doubling the bass, basses under;
- motion: harp runs into the choruses, a pizzicato bridge, a soft timpani roll into the final chorus, celesta on the last line;
- hairpins: each phrase swells into its next downbeat.
Stems in $ARR3 (default arr3/): pad, low, cello, descant, harp, pizz, timp, celesta, piano (a new Salamander piano on the same chords; used
only by the all-new version, BED=new_orch in master_mix3.py). notes.json has every note (for the 8D mix), plan.json the chords and a check
of the sung notes against them.
  tools_venv/audio/bin/python music/v8/song3/arrange3.py"""
import os, sys, json, subprocess, random
import numpy as np, soundfile as sf, librosa, pretty_midi
R = "~/Movies/NAIWA_BEYOND"; S = f"{R}/music/v8/song3"; A = os.environ.get("ARR3", f"{S}/arr3"); os.makedirs(A, exist_ok=True)
sys.path.insert(0, f"{R}/music/v8"); from sso import Inst
SR = 48000; rng = random.Random(1018); GAP = float(os.environ.get("GAP", "0.55"))
BK = f"{S}/sep/revive2_other.wav"; dur = sf.info(BK).duration; N = int(dur * SR)
plan = json.load(open(f"{S}/arr/plan.json")); FORM = [tuple(x) for x in plan["form"]]
def sec(t):
    for (nm, a, e), (_, b, _) in zip(FORM, FORM[1:]):
        if a <= t < b: return nm
    return "outro"
SEC = {nm: (a, b) for (nm, a, e), (_, b, _) in zip(FORM, FORM[1:])}
# ---------------------------------------------------------------------------------------------- the grid (as arrange.py)
beats = np.load(f"{S}/beats_t20.npy"); ib = float(np.median(np.diff(beats)))
k = np.arange(len(beats)); fit = np.polyval(np.polyfit(k, beats, 1), k); beats = np.where(np.abs(beats - fit) > 0.12, fit, beats)
beats = np.concatenate([beats, beats[-1] + ib * np.arange(1, 9)]); bars = beats[0::4]
half = np.sort(np.concatenate([bars, bars + 2 * ib])); half = half[half < dur + 4 * ib]
# ---------------------------------------------------------------------------------------------- the take's harmony
y, sr = librosa.load(BK, sr=22050, mono=True); hop = 512
Cu = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop, fmin=librosa.midi_to_hz(48), n_octaves=4, bins_per_octave=36)
Q = np.abs(librosa.cqt(y, sr=sr, hop_length=hop, fmin=librosa.midi_to_hz(28), n_bins=26, bins_per_octave=12))   # E1..F3
tt = librosa.frames_to_time(np.arange(Cu.shape[1]), sr=sr, hop_length=hop)
f0 = np.load(f"{S}/vocal_f0.npy"); tv, hz = f0; vm = librosa.hz_to_midi(np.nan_to_num(hz, nan=1.0)); vm[~np.isfinite(hz)] = np.nan
KEY = 2; DIAT = {(KEY + i) % 12 for i in (0, 2, 4, 5, 7, 9, 11)}
QU = {"": (0, 4, 7), "m": (0, 3, 7), "sus2": (0, 2, 7), "sus4": (0, 5, 7), "add9": (0, 2, 4, 7), "6": (0, 4, 7, 9), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "7": (0, 4, 7, 10)}
EXT = {"": 0, "m": 0, "sus2": .05, "sus4": .05, "add9": .04, "6": .05, "maj7": .04, "m7": .03, "7": .06}
def tvec(r, q):
    v = np.zeros(12); v[[(r + i) % 12 for i in QU[q]]] = 1.0; v[r] += 0.5; return v / np.linalg.norm(v)
TPL = [(r, q, tvec(r, q), (0 if all((r + i) % 12 in DIAT for i in QU[q]) else .12) + EXT[q]) for r in range(12) for q in QU]
CH = []                                                                                     # (a, b, root, quality, bass pc, pcs, score)
for a, b in zip(half[:-1], half[1:]):
    m = (tt >= a) & (tt < b); c = Cu[:, m].mean(1) if m.any() else np.zeros(12); c = c / (np.linalg.norm(c) + 1e-9)
    mv = vm[(tv >= a) & (tv < b)]; mv = mv[np.isfinite(mv)]; h = np.bincount(np.round(mv).astype(int) % 12, minlength=12).astype(float) if len(mv) else np.zeros(12)
    h = h / (np.linalg.norm(h) + 1e-9)
    sc = max(((float(v @ c) + 0.35 * float(v @ h) - pen, r, q) for r, q, v, pen in TPL)); s, r, q = sc
    lo = Q[:, m].mean(1) if m.any() else np.zeros(26); pcs = [(r + i) % 12 for i in QU[q]]
    lb = np.zeros(12)
    for i, e in enumerate(lo): lb[(28 + i) % 12] += e * (1.0 if i < 14 else 0.6)
    bpc = int(np.argmax(lb * np.isin(np.arange(12), pcs))) if lb.max() > 0 else r       # the lowest sounding chord tone: inversions kept
    if lb[bpc] < 0.6 * lb[r]: bpc = r
    CH.append([float(a), float(b), r, q, bpc, pcs, s])
for i in range(1, len(CH) - 1):                                                             # a lone flip between equal neighbours: smoothed
    if CH[i - 1][2:4] == CH[i + 1][2:4] and CH[i][2:4] != CH[i - 1][2:4] and CH[i][6] < 1.05: CH[i][2:6] = CH[i - 1][2:6]
def chord_at(t):
    for c in CH:
        if c[0] <= t < c[1]: return c
    return CH[-1] if t >= CH[-1][0] else CH[0]
def near(pc, ref, lo=0, hi=127):
    c = [o * 12 + pc for o in range(1, 9) if lo <= o * 12 + pc <= hi]; return min(c, key=lambda x: abs(x - ref)) if c else None
def vocal_at(a, b):
    x = vm[(tv >= a) & (tv < b)]; x = x[np.isfinite(x)]; return (float(x.min()), float(x.max())) if len(x) else None
SCALE = sorted(o * 12 + pc for o in range(1, 9) for pc in DIAT)
# ---------------------------------------------------------------------------------------------- the voice's breaths
yv_, _ = librosa.load(f"{S}/sep/revive2_dereverb_noreverb.wav", sr=22050, mono=True)              # breaths from the dry voice's level (pyin hears bleed)
rv_ = 20 * np.log10(librosa.feature.rms(y=yv_, frame_length=2048, hop_length=256)[0] + 1e-9); tr_ = np.arange(len(rv_)) * 256 / 22050
act = np.convolve((rv_ > np.percentile(rv_, 90) - 26).astype(float), np.ones(5) / 5, "same") > 0.3; gaps = []; i = 0
while i < len(act):
    if act[i]: i += 1; continue
    j = i
    while j < len(act) and not act[j]: j += 1
    g0, g1 = tr_[i], tr_[min(j, len(tr_) - 1)]
    if g1 - g0 >= GAP and g0 > 12.0: gaps.append((float(g0), float(g1)))
    i = j
# ---------------------------------------------------------------------------------------------- the parts
P = {k: [] for k in ("pad", "violas", "celli", "basses", "cello", "vln1", "vln2", "harp", "pizz_lo", "pizz_hi", "timp", "celesta")}
PAD_DYN = {"pre1": 34, "chorus1": 46, "pre2": 38, "chorus2": 56, "interlude": 40, "bridge": 30, "verse3": 30, "final": 74, "outro": 30}
prev = [64, 69, 73]
for a, b, r, q, bpc, pcs, s in CH:
    nm = sec(a); d = b - a
    if nm not in PAD_DYN: continue
    dyn = PAD_DYN[nm]
    if nm == "outro": dyn = int(max(12, 30 - 18 * (a - SEC["outro"][0]) / 16.0))
    if nm == "pre1": dyn = int(22 + 14 * (a - SEC["pre1"][0]) / (SEC["pre1"][1] - SEC["pre1"][0]))          # a crescendo into chorus 1
    up = [near(pc, p0, 61, 78) for p0, pc in zip(prev, sorted(pcs, key=lambda x: (x - bpc) % 12)[-3:] if len(pcs) >= 3 else pcs * 2)]
    up = sorted(set(u for u in up if u))
    if len(up) < 3:                                                                          # fill to three voices from the chord
        for pc in pcs:
            if len(up) >= 3: break
            x = near(pc, 68, 61, 78)
            if x and x not in up: up = sorted(up + [x])
    prev = (up + up)[:3]
    st = {"pre1": (0.0, 2 * ib, 3 * ib)}.get(nm, (0, 0, 0)) if a - SEC.get(nm, (a, 0))[0] < 0.1 else (0, 0, 0)   # the staggered entry
    vl = vocal_at(a, b)
    for j, p in enumerate(up):
        if vl and abs(p - vl[1]) <= 1: continue                                              # not on top of the sung note
        P["pad"].append((a + (st[2] if j == len(up) - 1 else st[1] if j == 1 else 0), d + 0.3, p, dyn))
    P["violas"].append((a + st[1], d + 0.3, near(bpc, 55, 50, 62) if nm != "final" else near(pcs[1 % len(pcs)], 57, 52, 64), dyn - 4))
    P["celli"].append((a, d + 0.25, near(bpc, 45, 38, 52), dyn - 2))
    if nm in ("chorus1", "chorus2", "final"): P["basses"].append((a, d + 0.2, near(bpc, 33, 28, 40), dyn - (8 if nm != "final" else 0)))
# the cello answers (in the voice's breaths; not in verse 1)
up_ = True
for g0, g1 in gaps:
    nm = sec(g0)
    if nm in ("intro", "verse1") or g0 > SEC["outro"][0] + 6: continue
    bt = [t for t in beats if g0 + 0.05 <= t <= g1 - 0.25] or ([g0 + 0.08] if g1 - g0 >= 0.55 else [])
    if len(bt) < 1: continue
    long_ = g1 - g0 > 3.0; step = 2 if long_ else 1; bt = bt[::step][:6 if long_ else 3]
    c0 = chord_at(bt[0]); p = near(c0[5][1 % len(c0[5])] if up_ else c0[5][0], 55 if up_ else 59, 48, 64); line = [p]
    for t in bt[1:]:
        c = chord_at(t); strong = any(abs(t - h) < 0.05 for h in half)
        if strong: cand = [near(pc, line[-1], 48, 67) for pc in c[5]]
        else: cand = [x for x in SCALE if 48 <= x <= 67 and 1 <= abs(x - line[-1]) <= 2]
        cand = [x for x in cand if x] or [line[-1]]
        want = line[-1] + (2 if up_ else -2); line.append(min(cand, key=lambda x: (abs(x - want), abs(x - line[-1]))))
    for j, (t, p) in enumerate(zip(bt, line)):
        last = j == len(bt) - 1; dd = (g1 - t + 0.4) if last else (bt[j + 1] - t + 0.06)
        P["cello"].append((t, dd, int(p), 50 + (8 if long_ else 0) + (6 if nm in ("bridge", "verse3") else 0)))
    up_ = not up_
# the descant: few notes, slow, chord tones by step, held while they fit
for nm, lo, hi, v1, oct2 in (("chorus1", 69, 79, 40, False), ("chorus2", 74, 86, 54, False), ("final", 78, 90, 70, True)):
    a0, b0 = SEC[nm]; cur = None; t0 = None; held = 0
    seg = [c for c in CH if a0 <= c[0] < b0]
    for c in seg:
        a, b, r, q, bpc, pcs, s = c; vl = vocal_at(a, b); floor = max(lo, (vl[1] + 4) if vl else lo)
        ok = cur is not None and cur % 12 in pcs and cur >= floor and held < 4
        if ok: held += 1; continue
        cand = [x for x in (near(pc, cur or (lo + hi) / 2, floor, hi) for pc in pcs) if x]
        if not cand: continue
        if cur is not None: P["vln1"].append((t0, a - t0 + 0.25, cur, v1))
        pref = lambda x: (abs(x - (cur or (lo + hi) / 2)) + (0.6 if x % 12 == r else 0) + (3 if cur is not None and x == cur else 0))
        cur = min(cand, key=pref); t0 = a; held = 1
    if cur is not None: P["vln1"].append((t0, b0 - t0 + 0.6, cur, v1))
    if oct2: P["vln2"] += [(t, d, p - 12, v - 6) for t, d, p, v in P["vln1"] if a0 <= t < b0]
# harp runs into the choruses (16ths over the last two beats), a rolled chord at the end
for nm in ("chorus1", "chorus2", "final"):
    a0 = SEC[nm][0]; t1 = a0 - 2 * ib; c = chord_at(t1 + 0.05); seq = sorted(x for o in range(3, 8) for x in [o * 12 + pc for pc in c[5]] if 50 <= x <= 86)
    n_ = 8; picks = [seq[int(i * (len(seq) - 1) / (n_ - 1))] for i in range(n_)]
    for i, p in enumerate(picks): P["harp"].append((t1 + i * (2 * ib) / n_, 2.5, p, 44 + 3 * i))
last = CH[-1]; tl = SEC["outro"][0] + 12.0
for i, p in enumerate(sorted(near(pc, 62, 50, 74) for pc in chord_at(tl)[5])): P["harp"].append((tl + 0.06 * i, 6.0, p, 46))
# a pizzicato bridge: the bass on 1 and 3, chord tones on 2 and 4
a0, b0 = SEC["bridge"]
for t in beats:
    if not (a0 <= t < b0 - 0.2): continue
    c = chord_at(t); bi = int(np.argmin(np.abs(beats - t))) % 4
    if bi in (0, 2): P["pizz_lo"].append((t, 0.6, near(c[4], 43, 36, 50), 52 if bi == 0 else 44))
    else:
        for pc in c[5][1:3]: P["pizz_hi"].append((t + rng.uniform(0, 0.012), 0.5, near(pc, 67, 62, 74), 40))
# a soft timpani roll into the final chorus (strokes ~11 per second, growing)
a0 = SEC["final"][0]; tp = near(chord_at(a0 + 0.05)[4], 40, 36, 45); t = a0 - 2.6
while t < a0 - 0.05:
    P["timp"].append((t, 0.5, tp, int(18 + 52 * (t - (a0 - 2.6)) / 2.6))); t += 1 / 11.0
P["timp"].append((a0, 3.0, tp, 72))
# celesta: the lamp is still on (the last line and after)
tc = 128.36
for i, pc in enumerate([2, 9, 6, 2]): P["celesta"].append((tc + 1.4 + 0.72 * i, 2.5, near(pc, 86, 81, 93), 40 - 3 * i))
# ---------------------------------------------------------------------------------------------- hairpins and render
def swell(notes):                                                           # each note a touch louder towards the next downbeat
    out = []
    for t, d, p, v in notes:
        ph = ((t - bars[0]) % (8 * ib)) / (8 * ib); out.append((t, d, p, int(max(8, min(120, v * (0.9 + 0.2 * ph))))))
    return out
SFZ = {"pad": ("Strings - Performance/All Strings Sustain.sfz", 0.55, 1.6, 0.0), "violas": ("Strings - Performance/Violas Sustain.sfz", 0.5, 1.4, -3.0),
       "celli": ("Strings - Performance/Celli Sustain.sfz", 0.45, 1.4, -2.0), "basses": ("Strings - Performance/Basses Sustain.sfz", 0.4, 1.2, -3.0),
       "cello": ("Strings - Performance/Cello Solo Legato.sfz", 0.12, 0.9, 0.0), "vln1": ("Strings - Performance/1st Violins Legato.sfz", 0.35, 1.3, -2.0),
       "vln2": ("Strings - Performance/2nd Violins Legato.sfz", 0.35, 1.3, -4.0), "harp": ("Concert Harp.sfz", 0.0, 2.0, -2.0),
       "pizz_lo": ("Strings - Performance/Celli Pizzicato.sfz", 0.0, 0.5, 0.0), "pizz_hi": ("Strings - Performance/1st Violins Pizzicato.sfz", 0.0, 0.5, -3.0),
       "timp": ("Percussion/Timpani.sfz", 0.0, 2.0, -4.0), "celesta": ("Percussion/Celeste.sfz", 0.0, 2.5, -6.0)}
def render(key):
    notes = swell([n for n in P[key] if n[2] is not None])
    if not notes: return np.zeros((N, 2), np.float32)
    f, att, rel, g = SFZ[key]; y_ = Inst(f, attack=att or None, release=rel).render(notes, dur + 4.0)
    y_ = np.pad(y_, ((0, max(0, N - len(y_))), (0, 0)))[:N]; return (y_ * 10 ** (g / 20)).astype(np.float32)
STEM = {"pad": ("pad", "violas"), "low": ("celli", "basses"), "cello": ("cello",), "descant": ("vln1", "vln2"), "harp": ("harp",), "pizz": ("pizz_lo", "pizz_hi"),
        "timp": ("timp",), "celesta": ("celesta",)}
for st_, ks in STEM.items():
    sf.write(f"{A}/{st_}.wav", sum(render(k_) for k_ in ks), SR, subtype="FLOAT"); print(st_, sum(len(P[k_]) for k_ in ks), "notes", flush=True)
# ---------------------------------------------------------------------------------------------- the new piano (for the all-new version)
PN = []; hum = lambda: rng.uniform(-0.008, 0.008); vel = lambda x: int(max(18, min(110, x + rng.uniform(-6, 6)))); pedal = []
EN = {"intro": 0, "verse1": 1, "pre1": 2, "chorus1": 3, "verse2": 1, "pre2": 2, "chorus2": 3, "interlude": 2, "bridge": 2, "verse3": 2, "final": 4, "outro": 0}
for i, (a, b, r, q, bpc, pcs, s) in enumerate(CH):
    nm = sec(a); e = EN.get(nm, 0); d = b - a; bt = d / 2; bass = near(bpc, 40, 33, 45); pedal.append((a + 0.02, b - 0.03))
    vl = vocal_at(a, b); top_lim = 84
    if e == 0:
        ns = sorted([bass + 12] + [near(pc, 62, 55, 70) for pc in pcs] + [near(r, 74, 69, 81)])
        for j, p in enumerate(ns): PN.append((a + 0.035 * j + hum(), d * 1.9 if i < len(CH) - 1 else 8.0, p, vel(40)))
        if nm == "outro" and i % 2: PN.append((a + bt + hum(), bt * 1.6, near(pcs[1 % len(pcs)], 79, 74, 86), vel(34)))
    elif e in (1, 2):
        third = near(pcs[1 % len(pcs)], bass + 15, bass + 12, bass + 19); fifth = near(pcs[2 % len(pcs)], bass + 7, bass + 3, bass + 10) or bass + 7
        for j, p in enumerate([bass, fifth, third, fifth]): PN.append((a + j * bt / 2 + hum(), bt * 0.9, p, vel(42 + 6 * (e - 1) + (6 if j == 0 else 0))))
        if e == 2 or i % 2 == 0:
            tp = near(pcs[-1], 72, 67, 79)
            if not vl or tp - vl[1] >= 3: PN.append((a + hum(), d * 0.95, tp, vel(38 + 4 * e)))
    else:
        PN += [(a + hum(), d * 0.95, bass, vel(58 + 6 * (e - 3))), (a + hum(), d * 0.95, bass + 12, vel(50 + 6 * (e - 3)))]
        for j in range(2):
            for pc in pcs:
                p = near(pc, 66, 60, 72)
                if vl and abs(p - vl[1]) <= 1: p += 12
                PN.append((a + j * bt + 0.012 + hum(), bt * 0.95, p, vel(48 + 6 * (e - 3) - 4 * j)))
        if e == 4: PN += [(a + bt + hum(), bt * 0.9, near(r, 78, 74, 86), vel(44))]
pm = pretty_midi.PrettyMIDI(initial_tempo=60 / ib); ins = pretty_midi.Instrument(program=0, name="piano")
PN = [x for x in PN if x[2] is not None]
for t, d_, p_, v_ in PN: ins.notes.append(pretty_midi.Note(velocity=v_, pitch=int(p_), start=max(0.0, t), end=max(0.0, t) + d_))
for a, b in pedal: ins.control_changes += [pretty_midi.ControlChange(64, 127, a), pretty_midi.ControlChange(64, 0, b)]
pm.instruments.append(ins); pm.write(f"{A}/piano.mid")
SF2 = f"{R}/music/sf/SalamanderGrandPiano-SF2-V3+20200602/SalamanderGrandPiano-V3+20200602.sf2"
subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.8", "-r", "48000", "-o", "synth.reverb.active=0", "-o", "synth.chorus.active=0", "-o", "synth.polyphony=512",
                "-T", "wav", "-O", "s24", "-F", f"{A}/piano.wav", SF2, f"{A}/piano.mid"], check=True)
# ---------------------------------------------------------------------------------------------- the check
on = tot = 0.0; bad = []
for t, mm in zip(tv, vm):
    if not np.isfinite(mm): continue
    c = chord_at(t); tot += 1; ok = int(round(mm)) % 12 in c[5]; on += ok
names = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
json.dump({k_: [[float(t), float(d), int(p), int(v)] for t, d, p, v in swell([n_ for n_ in P[k_] if n_[2] is not None])] for k_ in P}, open(f"{A}/notes.json", "w"))   # per-note placement in the 8D mix (master_mix4.py)
json.dump(dict(chords=[(round(a, 2), names[r] + q + ("" if bp == r else "/" + names[bp])) for a, b, r, q, bp, pcs, s in CH], gaps=gaps,
               notes={k_: len(v_) for k_, v_ in P.items()}, piano=len(PN), sung_frames_on_chord_tones=round(on / max(tot, 1), 3)), open(f"{A}/plan.json", "w"), ensure_ascii=False, indent=1)
print("gaps:", len(gaps), "| sung frames on chord tones %.0f %%" % (100 * on / max(tot, 1)))
print("chords:", " ".join(names[r] + q + ("" if bp == r else "/" + names[bp]) for a, b, r, q, bp, pcs, s in CH[:48]))
