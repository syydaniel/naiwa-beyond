"""《留灯》: a NEW backing, composed on the take's own harmony and form (it need not copy the take's backing, but it must fit
the melody and the lyrics exactly).
1. the grid: the take's beats (beats_t20.npy, ~73.8 BPM), bars of 4, a chord every half bar;
2. the harmony: each half bar scored against D-major chord templates by the take's own backing chroma AND the sung melody's pitch classes
   (pyin on the take's separated, dry vocal), diatonic chords preferred, borrowed ones (bVII, iv, II) penalised; lone flips smoothed;
3. the form from the lyric lines (align7/432df34a): intro, verse 1, pre-chorus, chorus 1, verse 2, pre 2, chorus 2, interlude, bridge, verse 3,
   final chorus, outro; each gets an energy level;
4. the parts: piano (Salamander grand: rolled chords / broken-chord left hand / octave bass + block chords, pedal per chord, human timing and
   velocity), strings pad (Sonatina all strings), a cello counter-line in verse 2 and the bridge, violins high in chorus 2 and the final chorus,
   basses under the choruses; no voice doubles the melody's register at the same time;
5. a check: the share of the sung time that sits on chord tones.
  tools_venv/audio/bin/python music/v8/song3/arrange.py  ->  arr/{piano.wav, strings.wav, piano.mid, plan.json}"""
import os, sys, json, math, subprocess, random
import numpy as np, soundfile as sf, librosa, pretty_midi
R = "~/Movies/NAIWA_BEYOND"; S = f"{R}/music/v8/song3"; A = os.environ.get("ARR", f"{S}/arr"); os.makedirs(A, exist_ok=True); sys.path.insert(0, f"{R}/music/v8")
from sso import Inst
SR = 48000; rng = random.Random(1018)
TAKE = f"{R}/music/v8/lyric/takes21_orig_turbo20/a212c421-3e7d-1c1d-a0b7-4ffd110fa098.wav"
VOC = os.environ.get("VOCSRC", f"{S}/sep/revive2_dereverb_noreverb.wav")          # the take's own sung melody (a Seed-VC conversion drifts in pitch)
dur = sf.info(TAKE).duration
beats = np.load(f"{S}/beats_t20.npy"); ib = float(np.median(np.diff(beats)))
k = np.arange(len(beats)); p = np.polyfit(k, beats, 1); fit = np.polyval(p, k); beats = np.where(np.abs(beats - fit) > 0.12, fit, beats)   # tracker slips -> the fitted grid
beats = np.concatenate([beats, beats[-1] + ib * np.arange(1, 9)])
# downbeat phase: the lyric line starts sit nearest to bar starts
lines = (lambda d: d.get("lines") or d)(json.load(open(f"{R}/music/v8/lyric/align7/432df34a.json")))
ls = [l["start"] for l in lines if l.get("start")]
ph = min(range(4), key=lambda q: np.mean([np.min(np.abs(beats[q::4] - s)) for s in ls])); bars = beats[ph::4]
if ph: bars = np.concatenate([[bars[0] - 4 * ib], bars])
half = np.sort(np.concatenate([bars, bars + 2 * ib])); half = half[half < dur + 4 * ib]
print("grid: %.1f BPM, downbeat phase %d, %d bars" % (60 / ib, ph, len(bars)), flush=True)
# ---- melody (pyin on the vocal) and backing chroma
yv, srv = librosa.load(VOC, sr=22050, mono=True); f0, vf, _ = librosa.pyin(yv, fmin=70, fmax=600, sr=srv, frame_length=2048, hop_length=256)
tv = np.arange(len(f0)) * 256 / srv; midi = np.where(vf & np.isfinite(f0), librosa.hz_to_midi(np.nan_to_num(f0, nan=1.0)), np.nan)
yb, srb = librosa.load(f"{S}/sep/revive2_other.wav", sr=22050, mono=True); C = librosa.feature.chroma_cqt(y=yb, sr=srb, hop_length=512, bins_per_octave=36)
tb = librosa.frames_to_time(np.arange(C.shape[1]), sr=srb, hop_length=512)
KEY = 2                                                                                  # D major
WM = float(os.environ.get("WM", "1.1"))                                                 # weight of the melody against the backing chroma
NOTES_ = []                                                                              # the sung notes: runs of frames within 60 cents
i_ = 0; fin = np.isfinite(midi)
while i_ < len(midi):
    if not fin[i_]: i_ += 1; continue
    j_ = i_
    while j_ + 1 < len(midi) and fin[j_ + 1] and abs(midi[j_ + 1] - midi[j_]) < 0.6: j_ += 1
    if j_ - i_ >= 3: NOTES_.append((tv[i_], tv[j_] + 256 / 22050, int(round(float(np.median(midi[i_:j_ + 1])))) % 12))
    i_ = j_ + 1
DIA = {"I": (0, ""), "ii": (2, "m"), "iii": (4, "m"), "IV": (5, ""), "V": (7, ""), "vi": (9, "m"), "V7": (7, "7"), "Isus": (0, "sus4"), "IVmaj7": (5, "maj7"), "vi7": (9, "m7"), "ii7": (2, "m7")}
BOR = {"bVII": (10, ""), "iv": (5, "m"), "II": (2, ""), "III": (4, "")}
QU = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "sus4": (0, 5, 7), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10)}
TEMPL = [(nm, (KEY + r) % 12, q, 0.0) for nm, (r, q) in DIA.items()] + [(nm, (KEY + r) % 12, q, 0.12) for nm, (r, q) in BOR.items()]
def tvec(root, q):
    v = np.zeros(12); v[[(root + i) % 12 for i in QU[q]]] = 1.0; v[root] += 0.6; return v / np.linalg.norm(v)
seq = []
for a, b in zip(half[:-1], half[1:]):
    m = (tb >= a) & (tb < b); c = C[:, m].mean(1) if m.any() else np.zeros(12); c = c / (np.linalg.norm(c) + 1e-9)
    h = np.zeros(12)                                                    # the melody: held notes weigh more than passing ones
    for na, nb, pc in NOTES_:
        ov = min(b, nb) - max(a, na)
        if ov > 0: h[pc] += ov * min(1.0, (nb - na) / 0.4) ** 1.5
    h = h / (np.linalg.norm(h) + 1e-9)
    sc = sorted(((float(tvec(r, q) @ c) + WM * float(tvec(r, q) @ h) - pen - (0.03 if q in ("7", "maj7", "m7", "sus4") else 0), nm, r, q) for nm, r, q, pen in TEMPL), reverse=True)
    seq.append([float(a), float(b)] + list(sc[0][1:]) + [sc[0][0]])
for i in range(1, len(seq) - 1):
    if seq[i - 1][2] == seq[i + 1][2] and seq[i][2] != seq[i - 1][2] and seq[i][5] < 1.1: seq[i][2:5] = seq[i - 1][2:5]
# ---- form and energy
st = [l.get("start") for l in lines]; en = [l.get("end") for l in lines]
def S_(i, d): return st[i] if i < len(st) and st[i] else d
FORM = [("intro", 0.0, 0), ("verse1", S_(0, 6) - 0.4, 1), ("pre1", S_(4, 26) - 0.4, 2), ("chorus1", S_(6, 33) - 0.4, 3), ("verse2", S_(10, 52) - 1.5, 1),
        ("pre2", S_(14, 65) - 0.4, 2), ("chorus2", S_(16, 72) - 0.4, 3), ("interlude", (en[19] or 85) + 0.8, 2), ("bridge", S_(20, 93) - 0.4, 2),
        ("verse3", S_(24, 106) - 0.4, 2), ("final", S_(26, 112) - 0.4, 4), ("outro", (en[29] or 125) + 0.8, 0), ("end", dur, 0)]
def sec(t):
    for (nm, a, e), (_, b, _) in zip(FORM, FORM[1:]):
        if a <= t < b: return nm, e
    return "outro", 0
# ---- parts
P_PIANO, P_PAD, P_CELLO, P_VLN, P_BASS = [], [], [], [], []
def chord_pcs(r, q): return [(r + i) % 12 for i in QU[q]]
def near(pc, ref): return min((o * 12 + pc for o in range(2, 8)), key=lambda x: abs(x - ref))
mel_at = lambda t: (lambda m: float(np.nanmedian(m)) if np.isfinite(m).any() else None)(midi[(tv >= t - 0.25) & (tv < t + 0.25)])
prev_pad = [57, 62, 66]; pedal = []
for i, (a, b, nm, r, q, s) in enumerate(seq):
    name, e = sec(a); pcs = chord_pcs(r, q); d = b - a; beat = d / 2
    bass = 36 + ((r - 0) % 12) if 36 + (r % 12) <= 43 else 24 + (r % 12)
    hum = lambda: rng.uniform(-0.008, 0.008); vel = lambda base: int(max(18, min(110, base + rng.uniform(-6, 6))))
    pedal.append((a + 0.02, b - 0.03))
    top = [near(pc, 67) for pc in pcs]
    if e == 0:                                                           # rolled chord, soft
        notes = sorted([bass + 12] + [near(pc, 60) for pc in pcs] + [near(pcs[0], 72)])
        last = i == len(seq) - 1 or (name == "outro" and seq[i + 1][0] > dur - 0.6)
        for j, p_ in enumerate(notes): P_PIANO.append((a + 0.035 * j + hum(), (8.0 if last else d * 1.9), p_, vel(38 if name == "intro" else 44)))
        if name == "outro" and i % 2 == 1 and not last:                  # the outro breathes: a high answer between the chords
            P_PIANO.append((a + beat + hum(), beat * 1.6, near(pcs[1 % len(pcs)], 79), vel(34)))
    elif e in (1, 2):                                                    # broken-chord left hand in eighths, a held top voice on the bar
        pat = [bass, bass + 7, bass + 12 + ((pcs[1] - pcs[0]) % 12), bass + 7] * 2
        for j, p_ in enumerate(pat[:4]): P_PIANO.append((a + j * beat / 2 + hum(), beat * 0.9, p_, vel(44 + 6 * (e - 1) + (6 if j == 0 else 0))))
        if e == 2 or i % 2 == 0: P_PIANO.append((a + hum(), d * 0.95, near(pcs[-1], 74), vel(40 + 4 * e)))
    else:                                                                # octave bass + block chords on the beats (the choruses)
        P_PIANO.append((a + hum(), d * 0.95, bass, vel(58 + 6 * (e - 3)))); P_PIANO.append((a + hum(), d * 0.95, bass + 12, vel(52 + 6 * (e - 3))))
        for j in range(2):
            for p_ in sorted(near(pc, 64) for pc in pcs): P_PIANO.append((a + j * beat + 0.012 + hum(), beat * 0.95, p_, vel(50 + 6 * (e - 3) - 4 * j)))
        if e == 4:
            for p_ in (near(pcs[0], 76), near(pcs[2 % len(pcs)], 79)): P_PIANO.append((a + beat + hum(), beat * 0.9, p_, vel(46)))
    # strings pad from the pre-chorus on, voice-led
    if e >= 2 or name in ("verse2", "outro"):
        voice = [min((o * 12 + pc for o in range(4, 6) for pc in pcs), key=lambda x: abs(x - v0)) for v0 in prev_pad]; prev_pad = voice
        dyn = {1: 28, 2: 38, 3: 52, 4: 72}[max(1, e)] if name != "outro" else int(max(10, 34 - 18 * (a - FORM[-2][1]) / max(1.0, dur - FORM[-2][1])))
        for p_ in set(voice): P_PAD.append((a, d + 0.3, int(p_), dyn))
        P_PAD.append((a, d + 0.3, bass + 12, dyn - 6))
    # a cello line: a chord tone near the last one, under the voice (verse 2, bridge)
    if name in ("verse2", "bridge", "interlude"):
        tgt = near(pcs[1 % len(pcs)], 50 if not P_CELLO else P_CELLO[-1][2]); P_CELLO.append((a, d + 0.2, tgt, 46 if name != "interlude" else 56))
    # violins high, away from the melody (chorus 2, final, interlude)
    if name in ("chorus2", "final", "interlude"):
        mv_ = mel_at(a + beat); hi = [x for x in (near(pc, 81) for pc in pcs) if mv_ is None or abs(x - mv_) > 4]
        if hi: P_VLN.append((a, d + 0.25, max(hi), 52 if name == "chorus2" else 66))
    if e >= 3: P_BASS.append((a, d + 0.1, bass + 12 if bass + 12 <= 52 else bass, 60 if e == 3 else 74))
# ---- render
pm = pretty_midi.PrettyMIDI(initial_tempo=60 / ib); ins = pretty_midi.Instrument(program=0, name="piano")
for t, d_, p_, v_ in P_PIANO: ins.notes.append(pretty_midi.Note(velocity=v_, pitch=int(p_), start=max(0.0, t), end=max(0.0, t) + d_))
for a, b in pedal: ins.control_changes += [pretty_midi.ControlChange(64, 127, a), pretty_midi.ControlChange(64, 0, b)]
pm.instruments.append(ins); pm.write(f"{A}/piano.mid")
SF2 = f"{R}/music/sf/SalamanderGrandPiano-SF2-V3+20200602/SalamanderGrandPiano-V3+20200602.sf2"
subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.8", "-r", "48000", "-o", "synth.reverb.active=0", "-o", "synth.chorus.active=0", "-o", "synth.polyphony=512", "-T", "wav", "-O", "s24", "-F", f"{A}/piano.wav", SF2, f"{A}/piano.mid"], check=True)
N = int(dur * SR) + SR
def part(sfz, notes, att, rel, gain):
    if not notes: return np.zeros((N, 2), np.float32)
    y = Inst(sfz, attack=att, release=rel).render(notes, dur + 1.0)[:N]; y = np.pad(y, ((0, max(0, N - len(y))), (0, 0)))[:N]; return y * 10 ** (gain / 20)
strings = (part("Strings - Performance/All Strings Sustain.sfz", P_PAD, 0.5, 1.6, 0.0) + part("Strings - Performance/Cello Solo Sustain.sfz" if os.path.exists(f"{R}/music/sf/sso-master/Sonatina Symphonic Orchestra/Strings - Performance/Cello Solo Sustain.sfz") else "Strings - Performance/Celli Sustain.sfz", P_CELLO, 0.25, 1.0, -2.0)
           + part("Strings - Performance/1st Violins Sustain.sfz", P_VLN, 0.35, 1.2, -4.0) + part("Strings - Performance/Basses Sustain.sfz", P_BASS, 0.3, 1.0, -3.0))
sf.write(f"{A}/strings.wav", strings.astype(np.float32), SR, subtype="FLOAT")
# ---- check: the sung time on chord tones
on = tot = 0.0; held_bad = []
for na, nb, pc in NOTES_:                                                # by sung note (held notes are what an ear hears against the chord)
    for a, b, nm, r, q, s in seq:
        ov = min(b, nb) - max(a, na)
        if ov <= 0: continue
        tot += ov; ok = pc in chord_pcs(r, q); on += ov if ok else 0
        if not ok and ov > 0.45: held_bad.append((round(max(a, na), 2), round(ov, 2), pc, nm))
json.dump(dict(bpm=60 / ib, form=FORM, chords=[(round(a, 2), nm) for a, b, nm, r, q, s in seq], notes=dict(piano=len(P_PIANO), pad=len(P_PAD), cello=len(P_CELLO), violins=len(P_VLN), basses=len(P_BASS)),
               sung_on_chord_tones=round(on / max(tot, 1e-9), 3)), open(f"{A}/plan.json", "w"), ensure_ascii=False, indent=1)
print("held notes off the chord (> 0.45 s):", len(held_bad), held_bad[:12]); print("parts:", dict(piano=len(P_PIANO), pad=len(P_PAD), cello=len(P_CELLO), violins=len(P_VLN), basses=len(P_BASS)), "| sung time on chord tones %.0f %%" % (100 * on / max(tot, 1e-9)))
print("chords:", " ".join(nm for a, b, nm, r, q, s in seq[:40]))
