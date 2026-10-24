"""NAIWA BEYOND - the film score, composed in Python (score v13): the original tune, its harmony and orchestration, a tempo
map pinned to the cuts and a bed of soft fifths -> one MIDI file per part + notes.json + score.json.

  THE TUNE is ONE sentence of sixteen bars: four phrases that run into each other on upbeats (P1 asks, P2 answers, P3 climbs,
      P4 returns and is the only one that closes; see the table below). The film hears P1 and P2 early and P3 with the
      promise; P4 is kept back (cut dead at the launch and at the stop, turned aside at the pond) and closes when the two
      meet. Two more forms: BR, a bridge in shorter, dotted values that climbs by sequence (first heard when the seed is
      planted), and CL, the long closing line that reaches the top note and comes home (only in the last shot).
  KEYS: D minor at home; A minor alone in space; B flat, then F major on arrival; D major from the waterfall on; F major
      only for the mothership; D major for the two of them (details in the III-VI block).
  THE PIANO PLAYS WITH TWO HANDS: broken chords and inner voices in the left, the tune in the right with thirds /
      sixths / octaves at the peaks, a pedal per harmony, rubato at the ends of phrases, rolled chords.
  SIX MOVEMENTS, each one unbroken (III-VI, the new world, are written as ONE piece): an accompaniment that never stops
      inside a movement, held notes and dominant chords across the cuts; silence only where the film wants it (the cut
      to space, the stop, the two day cards, the breath before the last shot). In S5 (the flower -> home) three whole
      phrases follow each other across the cuts: P1 (tutti at the opening, its second half carried on softly by piano and
      violin into the glow), P3 (the far horn through the aurora, its last bar taken by the cello into the waiting), P2
      (the piano through the message, under the voices, finished at home by Grandpa's cello). The bed (drone) stays on,
      softly, through the two day cards (BLK2, BLK3).
  NO celesta, harp runs or other mallet tones and no timpani rolls anywhere; Act 3 has no staccato pulses, no timpani and
      no crashes either (they read as mallets; its climaxes grow by crescendo and cymbal swells). The cabin's A7 resolves
      deceptively to B flat for the new world; the sprout figure at 2:22 is a legato violin line. Strings change chords by
      the nearest voices (no jumps), every sustained note swells.
Written in BEATS on a tempo map that is pinned to the picture (anchors from audio/v8/cut.py; run with CUT_V3=1, or
recut_v3.json "active", so that cut.py gives the Act 3 recut). Writes <SCORE_OUT>/{<part>.mid, notes.json, score.json}.
  SCORE_OUT=music/v8/score_v13 python3 music/v8/compose_v13.py"""
import sys, os, json, struct, random, math
R = "~/Movies/NAIWA_BEYOND"; sys.path.insert(0, f"{R}/audio/v8")
import cut as C
H, E, a1, a2, at = C.H, C.E, C.a1, C.a2, C.at
OUT = os.environ.get("SCORE_OUT", f"{R}/music/v8/score_v13"); os.makedirs(OUT, exist_ok=True); rng = random.Random(909)
PARTS = dict(drone=48, piano=0, cello=42, strings=48, violins=48, basses=43, horns=60, brass=57, trumpets=56, harp=46, timp=47, stacc=45, trem=44, choir=52, choirmel=53, guide=40, bd=None, cym=None)
NOTES = {p: [] for p in PARTS}; CCS = {p: [] for p in PARTS}; RAMPS = {p: [] for p in PARTS}; MARK = []; TEMPI = []
PC = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'maj7': (0, 4, 7, 11), 'sus': (0, 5, 7), 'add9': (0, 2, 4, 7), 'madd9': (0, 2, 3, 7), '6': (0, 4, 7, 9), 'dim': (0, 3, 6)}
# the tune, in semitones from the tonic (which sits in octave 4), beats
Q = [(-5, 2), (-3, 1), (0, 1), (4, 3), (0, 1), (-3, 2), (-5, 1), (-8, 1), (-5, 4)]
A = [(0, 2), (4, 1), (7, 1), (9, 3), (7, 1), (4, 1), (0, 1), (-3, 2), (0, 4)]
BR = [(2, 1.5), (4, .5), (5, 2), (4, 1.5), (5, .5), (7, 2), (5, 1), (7, 1), (9, 1), (12, 1), (11, 3), (7, 1)]
CL = [(12, 2), (16, 1), (19, 1), (21, 2), (19, 1), (16, 1), (14, 1.5), (12, .5), (9, 1), (11, 1), (12, 4)]
Qm = [(-5, 2), (-2, 1), (0, 1), (3, 3), (0, 1), (-2, 2), (-5, 1), (-7, 1), (-5, 4)]              # the minor (pentatonic) forms
Am = [(0, 2), (3, 1), (5, 1), (7, 3), (5, 1), (3, 1), (0, 1), (-2, 2), (0, 4)]
HQ, HA, HBR, HCL = ['I', 'vi7', 'IVmaj7', 'Vsus V'], ['I', 'IV', 'vi IV', 'I'], ['ii7', 'I/3', 'IV vi', 'V'], ['I', 'IV', 'ii7 V7', 'I']
# the tune is ONE sentence of sixteen bars; its four phrases run into each other on upbeats (none stops on a four-beat note):
#   P1 asks (the question Q, with passing notes)          I  vi  IV-I6  V     ends on the fifth, an upbeat leads on
#   P2 answers (the answer A)                             I  IV  I6-ii  I     ends on the THIRD: not finished
#   P3 the climb: one cell in sequence up to the top      IV V   vi     V     ends on the dominant
#   P4 the return and the cadence                         I  IV  I64-V7 I     the only phrase that closes
# The film keeps P4's last bar back: cut dead at the launch and at the stop in the passage, turned aside at the pond; it closes when the two meet.
P1 = [(-5, 2), (-3, 1), (0, 1), (4, 2.5), (2, .5), (0, 1), (-3, 1.5), (0, .5), (-5, 1), (-8, 1), (-5, 3), (-3, .5), (-1, .5)]
P2 = [(0, 2), (4, 1), (7, 1), (9, 2.5), (7, .5), (5, 1), (7, 1.5), (4, .5), (0, 1), (2, 1), (4, 3), (7, 1)]
P3 = [(9, 1.5), (7, .5), (9, 1), (12, 1), (14, 2.5), (12, .5), (9, 1), (12, 1.5), (9, .5), (7, 1), (4, 1), (7, 3), (9, .5), (14, .5)]
P4 = [(16, 2), (14, 1), (12, 1), (9, 2.5), (12, .5), (7, 1), (4, 1), (7, 1), (2, 1.5), (0, .5), (0, 4)]
P1m = [(-5, 2), (-2, 1), (0, 1), (3, 3), (0, 1), (-2, 1.5), (0, .5), (-5, 1), (-7, 1), (-5, 3), (-3, .5), (-1, .5)]      # (the upbeat climbs by the melodic minor: B, C sharp)
P2m = [(0, 2), (3, 1), (5, 1), (7, 2.5), (5, .5), (3, 1), (3, 1), (0, 1), (-2, 2), (0, 3), (7, 1)]
P3m = [(7, 1.5), (5, .5), (7, 1), (10, 1), (12, 2.5), (10, .5), (8, 1), (10, 1.5), (8, .5), (7, 1), (5, 1), (7, 3), (9, .5), (14, .5)]
P4m = [(15, 2), (14, 1), (12, 1), (8, 2.5), (12, .5), (5, 1), (3, 1), (7, 1), (2, 1.5), (0, .5), (0, 4)]
for _p in (P1, P2, P3, P4, P1m, P2m, P3m, P4m): assert abs(sum(n for _, n in _p) - 16) < 1e-9
HP1, HP2, HP3, HP4 = ['I', 'vi', 'IV I/3', 'Vsus V'], ['I', 'IV', 'I/3 ii', 'I'], ['IV', 'V', 'vi', 'Vsus V'], ['I', 'IV', 'I/5 V7', 'I']
HP1m, HP2m, HP3m, HP4m = ['i', 'VI', 'III', 'Vsus V'], ['i', 'III', 'VI VII', 'i'], ['i', 'VI', 'VII', 'Vsus V'], ['i', 'iv', 'i/5 V7', 'i']
HQm, HAm = ['i', 'VI', 'III', 'Vsus V'], ['i', 'III', 'VI VII', 'i']
ROM = {'I': (0, ''), 'ii7': (2, 'm7'), 'IV': (5, ''), 'IVmaj7': (5, 'maj7'), 'V': (7, ''), 'V7': (7, '7'), 'Vsus': (7, 'sus'), 'vi': (9, 'm'), 'vi7': (9, 'm7'), 'I/3': (0, ''),
       'i': (0, 'm'), 'VI': (8, ''), 'III': (3, ''), 'VII': (10, ''), 'iv': (5, 'm'), 'ii': (2, 'm'), 'I/5': (0, ''), 'i/5': (0, 'm')}


def chord(sym, key):
    """roman numeral in a key (pitch class of the tonic) -> (root pc, tones as pcs, bass pc)"""
    off, q = ROM[sym]; root = (key + off) % 12; tones = [(root + t) % 12 for t in QUAL[q]]; return root, tones, ((root + 4) % 12 if sym == 'I/3' else ((root + 7) % 12 if sym.endswith('/5') else root))


class Cue:
    """beats -> seconds through anchors [(beat, film time), ...], with a little breathing at the ends of phrases"""
    def __init__(self, anchors, phrase=16, rub=0.045):
        self.b = [a[0] for a in anchors]; self.t = [a[1] for a in anchors]; self.ph = phrase; self.rub = rub
        TEMPI.append(["%d-%d: %.0f" % (self.b[i], self.b[i + 1], 60.0 * (self.b[i + 1] - self.b[i]) / (self.t[i + 1] - self.t[i])) for i in range(len(self.b) - 1)])
    def T(self, beat):
        i = max(0, min(len(self.b) - 2, next((k for k in range(len(self.b) - 1) if beat < self.b[k + 1]), len(self.b) - 2)))
        t = self.t[i] + (beat - self.b[i]) * (self.t[i + 1] - self.t[i]) / (self.b[i + 1] - self.b[i])
        x = (beat % self.ph) / self.ph; u = min(x, 1.0 - x)             # distance to the nearest phrase boundary: slow into it, the downbeat a touch late, back in time after
        return t + (self.rub * math.cos(math.pi * u / 0.36) ** 2 if u < 0.18 else 0.0)


def note(part, p, t, d, v, human=0.010):
    if d <= 0.02 or t is None: return
    if part == 'piano': v = 50 + (v - 30) * 0.72
    NOTES[part].append((max(0.0, t + rng.uniform(-human, human)), d, int(p), int(max(1, min(127, round(v + rng.uniform(-2.5, 2.5)))))))


def cc(part, t0, t1, v0, v1, num=11):
    if t1 > t0 + 0.01: RAMPS[part].append((t0, t1, v0, v1))


def swell(part, t0, t1, lo=62, hi=104, peak=0.6):
    """a hairpin on a sustained phrase: up to the peak, down again"""
    tm = t0 + (t1 - t0) * peak; cc(part, t0, tm, lo, hi); cc(part, tm, t1, hi, lo + 6)


def ped(t0, t1): CCS['piano'].append((t0 + 0.03, 64, 127)); CCS['piano'].append((t1 - 0.06, 64, 0))


def mel(part, cue, b0, theme, key, vel, octave=0, arch=10, legato=1.04, upto=None, harm=None, mark=None, scale=1.0):
    """the tune on one instrument from beat b0 (scale = beats per written beat). harm (piano): add the third / sixth below
    on the long notes and the octave above at the top of the phrase."""
    b = b0; total = sum(x[1] for x in theme); acc = 0.0; tonic = 60 + key
    top = max(x[0] for x in theme)
    for off, n in theme:
        if upto is not None and acc >= upto - 1e-6: break
        x = acc / total; sh = arch * math.sin(math.pi * min(1.0, x * 1.2)) + (4 if n >= 3 else 0); t = cue.T(b); t1 = cue.T(b + n * scale); p = tonic + off + 12 * octave
        note(part, p, t, (t1 - t) * (legato if n < 3 else 1.0), vel + sh)
        if harm and n >= 2:                                             # the note a third or a sixth under it, from the chord of the moment
            below = sorted({(p - tone) % 12 for tone in harm(b)} & {3, 4, 8, 9, 5, 7}, key=lambda iv: (3, 4, 8, 9, 5, 7).index(iv))
            if below: note(part, p - below[0], t + 0.012, (t1 - t) * 0.98, vel + sh - 12)
        if harm and off == top and vel >= 52: note(part, p + 12, t + 0.006, (t1 - t), vel + sh - 7)
        b += n * scale; acc += n
    if mark: MARK.append(dict(t=round(cue.T(b0), 2), end=round(cue.T(b), 2), part=part, what=mark))
    return b


def prog(cue, b0, syms, key, beats_per_bar=4):
    """[(beat0, beat1, root pc, tones, bass pc), ...] for a list of bars ('IV vi' = two chords in the bar)"""
    out = []; b = b0
    for bar in syms:
        cs = bar.split(); d = beats_per_bar / len(cs)
        for s in cs:
            r, tn, bs = chord(s, key); out.append((b, b + d, r, tn, bs)); b += d
    return out


def harm_at(P):
    def f(b):
        for b0, b1, r, tn, bs in P:
            if b0 - 1e-6 <= b < b1: return [48 + x for x in tn] + [60 + x for x in tn]
        return []
    return f


def lh(cue, P, vel, style="broken", octave=2, v1=None):
    """the piano's left hand over a progression: broken chords in eighths (root, fifth, tenth ...), or held"""
    n = len(P)
    for k, (b0, b1, r, tn, bs) in enumerate(P):
        v = vel + ((v1 - vel) * k / max(1, n - 1) if v1 is not None else 0); base = 12 * (octave + 1) + bs
        if base < 36: base += 12
        ups = sorted((x - bs) % 12 for x in tn if (x - bs) % 12); third = base + ups[0] + 12; fifth = base + (7 if 7 in ups else ups[min(1, len(ups) - 1)]); top = base + 12
        ped(cue.T(b0), cue.T(b1))
        if style == "held":
            note('piano', base, cue.T(b0), cue.T(b1) - cue.T(b0), v); note('piano', fifth, cue.T(b0) + 0.02, cue.T(b1) - cue.T(b0), v - 6); note('piano', third, cue.T(b0) + 0.04, cue.T(b1) - cue.T(b0), v - 4)
        else:
            pat = [base, fifth, third, fifth, top, fifth, third, fifth] if style == "broken" else [base, fifth, top, third, fifth, top, third + 12, top]
            step = 0.5 if style != "sixteenth" else 0.25; i = 0; b = b0
            while b < b1 - 1e-6:
                note('piano', pat[i % len(pat)], cue.T(b), (cue.T(b + step) - cue.T(b)) * 1.7, v + (6 if i % 8 == 0 else (2 if i % 4 == 0 else -3)), human=0.007); b += step; i += 1


_last = {}
def voiced(part, tones, lo, hi, n=4):
    """n notes of the chord between lo and hi, as close as possible to what the part played last (smooth voice leading)"""
    cand = [p for p in range(lo, hi + 1) if p % 12 in tones]; prev = _last.get(part)
    if not prev: step = max(1, len(cand) // n); out = cand[::step][:n]
    else:
        out = []
        for q in prev:
            best = min(cand, key=lambda p: (abs(p - q), p in out)); out.append(best)
        out = sorted(set(out))
        while len(out) < n:
            rest = [p for p in cand if p not in out]
            if not rest: break
            out.append(min(rest, key=lambda p: min(abs(p - q) for q in out))); out.sort()
    _last[part] = out; return out


def pad(part, cue, P, vel, lo=52, hi=76, n=4, bass=True, hair=True, v1=None, bvel=None, deep=False):
    m = len(P)
    for k, (b0, b1, r, tn, bs) in enumerate(P):
        v = vel + ((v1 - vel) * k / max(1, m - 1) if v1 is not None else 0); t0, t1 = cue.T(b0), cue.T(b1)
        for p in voiced(part, tn[:3], lo, hi, n): note(part, p, t0, t1 - t0 + 0.12, v)
        if bass:
            note('basses', 36 + bs, t0, t1 - t0 + 0.05, (bvel or v) + 2)
            if deep and 24 + bs >= 28: note('basses', 24 + bs, t0, t1 - t0 + 0.05, (bvel or v) + 2)
    if hair and P: swell(part, cue.T(P[0][0]), cue.T(P[-1][1]), 58, 100)


def harp_up(t, tones, lo=38, hi=88, dur=0.5, vel=62):
    ps = [p for p in range(lo, hi + 1) if p % 12 in tones]
    for k, p in enumerate(ps): note('harp', p, t - dur + dur * k / len(ps), 1.8, vel + 14 * k / len(ps), human=0)


def roll(t0, t1, p=38, v0=25, v1=90, rate=11.0):
    n = max(2, int((t1 - t0) * rate))
    for i in range(n): note('timp', p, t0 + (t1 - t0) * i / n, 0.16, v0 + (v1 - v0) * (i / (n - 1)) ** 1.6, human=0.004)


def cym(t, v=90, drum=True):
    NOTES['cym'].append((t, 4.0, 49, v))
    if drum: NOTES['bd'].append((t, 2.0, 48, min(127, v + 6)))
def cymroll(t0, t1, v=80): NOTES['cym'].append((t0, t1 - t0, 55, v))
def tam(t, v=100): NOTES['cym'].append((t, 8.0, 57, v))
def clip(t_cut, t_from):
    """everything that began after t_from stops at t_cut (the dead stops)"""
    for part in NOTES: NOTES[part] = [(t, min(d, t_cut - t), p, v) if t_from <= t < t_cut and t + d > t_cut else (t, d, p, v) for t, d, p, v in NOTES[part]]
def tutti(cue, P, vel, parts=('strings', 'brass', 'choir'), timp=True):
    for part in parts: pad(part, cue, P, vel - (8 if part != 'strings' else 0), lo=(48 if part == 'brass' else 52), hi=(69 if part == 'brass' else 79), n=4, bass=(part == 'strings'), hair=False, bvel=vel + 4, deep=True)
    if timp:
        for b0, b1, r, tn, bs in P: note('timp', 36 + bs if bs >= 2 else 48 + bs, cue.T(b0), 0.6, vel)


D, F, G, Am_, Bb = 2, 5, 7, 9, 10
# =============================================================================================== I. HOME (0 - 73 s): the opening text, the dry world, the promise, the launch
c = Cue([(0, 0.0), (16, 12.0), (32, a1(15.6)), (48, a1(32.0)), (64, a1(46.2)), (68, a1(49.75)), (74, a1(54.333)), (75, a1(55.125)), (83, a1(61.0))])
note('basses', 26, 1.2, 10.8, 30); cc('basses', 1.2, 6.0, 10, 72)                                           # a floor, from nothing
for k, (off, bb, d) in enumerate(((-5, 4, 2), (-2, 6, 2), (0, 8, 2), (3, 10, 5.6))): note('piano', 62 + off, c.T(bb), c.T(bb + d) - c.T(bb), 40 + 4 * k, human=0)
ped(c.T(4), c.T(15.8)); MARK.append(dict(t=3.0, end=12.0, part="piano", what="opening text: the tune's first four notes, alone"))
P = prog(c, 16, HP1m + HP2m, D)                                                                              # the dry world: P1 and P2 in minor, slow, the left hand barely there
lh(c, P, 34, "held"); pad('strings', c, P, 26, lo=50, hi=69, n=3, bvel=28)
mel('piano', c, 16, P1m, D, 46, octave=1, arch=8, harm=harm_at(P), mark="I. the dry world: the tune's first two phrases, minor, slow (piano)")
mel('piano', c, 32, P2m, D, 44, octave=1, arch=6, harm=harm_at(P))
P = prog(c, 48, HP3m, D); lh(c, P, 40, "broken"); pad('strings', c, P, 36, lo=52, hi=72, n=4)                # the promise: THE CLIMB (P3), the cello's, over the flowing piano
mel('cello', c, 48, P3m, D, 58, octave=-1, arch=9, mark="I. the promise: the third phrase, the climb: cello (the grandfather)"); swell('cello', c.T(48), c.T(64), 70, 112)
Pc = prog(c, 64, ['i', 'Vsus'], D, 2)                                                                          # ... and the child begins the answer: D F G, up to A, and it stays open
lh(c, Pc, 44, "held"); mel('piano', c, 64, P4m, D, 56, octave=0, arch=4, upto=4, mark="I. the child begins the last phrase; the launch takes it away")
t0, t1 = c.T(68), c.T(74)                                                                                    # the dominant swells; ignition; the breath; the wave
for p in (45, 52, 57, 61, 64): note('trem', p, t0, t1 - t0, 46)
cc('trem', t0, t1, 28, 120); note('basses', 33, t0, t1 - t0, 52); cc('basses', t0, t1, 50, 122); cymroll(t1 - 2.0, t1 + 0.02, 84)
note('timp', 38, t1, 0.5, 118); NOTES['bd'].append((t1, 2.0, 48, 120))
for p in (38, 45, 50, 53, 57): note('brass', p, t1, 0.36, 106)
tw, te = c.T(75), c.T(83); cym(tw, 120); P = prog(c, 75, ['iv', 'i/5 V7'], D)                               # the wave: the last phrase goes on, in everything, and is CUT before its last note
tutti(c, P, 104, parts=('strings', 'brass')); cc('strings', tw, te, 112, 127); cc('brass', tw, te, 108, 127)
for b0, b1, r, tn, bs in P:
    for p in voiced('trem', tn[:3], 50, 67, 4): note('trem', p, c.T(b0), c.T(b1) - c.T(b0), 92)
_w = P4m[3:10]; mel('horns', c, 75, _w, D, 108, octave=-1, arch=5, mark="I. launch: the last phrase in the whole orchestra, cut dead before its close"); mel('brass', c, 75, _w, D, 104, arch=5); mel('violins', c, 75, _w, D, 104, octave=1, arch=5); mel('trumpets', c, 75, _w, D, 100, arch=5)
clip(te, tw - 1.0)
# =============================================================================================== II. THE CROSSING (74.5 - 147.6 s)
ts, tp, tr, tx = a2(62.0), a2(82.333), a2(90.667), a2(111.917)
c = Cue([(0, ts), (24, tp), (36, tr), (66, tx)], rub=0.05)                                              # A minor: the same tune, a fourth lower, alone
P = prog(c, 0, HP1m + ['i', 'III'], Am_)
lh(c, P, 32, "held", octave=2); pad('strings', c, P, 20, lo=57, hi=76, n=3, bass=False)
mel('piano', c, 0, P1m, Am_, 48, octave=1, arch=8, harm=harm_at(P), mark="II. alone in space: the tune in A minor, piano"); mel('piano', c, 16, P2m, Am_, 50, octave=1, arch=6, harm=harm_at(P), upto=8)
# the approach: the last note becomes a pulse (eighths on A), the basses take D: the tune's first notes underneath, low
for i in range(24): note('stacc', (57, 52, 57, 60)[i % 4], c.T(24 + i * 0.5), 0.2, 40 + i * 1.6, human=0.006)
note('basses', 26, tp, tr - tp, 46); cc('basses', tp, tr, 40, 104); mel('horns', c, 25, Qm[:4], D, 54, octave=-1, arch=4, mark="II. the approach: the motif, low horns"); cymroll(tr - 1.8, tr + 0.02, 80); cymroll(tr - 2.0, tr + 0.02, 90)
cym(tr, 112); note('timp', 38, tr, 0.6, 120)                                                                 # the passage: 84 BPM, sixteenths; the tune twice as slow in the brass; it only grows
for i in range(120):
    bb = 36 + i * 0.25
    if c.T(bb) >= tx - 0.05: break
    note('stacc', (50, 45, 53, 45, 50, 45, 55, 45)[i % 8], c.T(bb), 0.11, 84 + i * 0.28 + (7 if i % 4 == 0 else 0), human=0.005)
    if i % 2 == 0: note('stacc', (62, 57, 65, 57)[(i // 2) % 4], c.T(bb), 0.16, 76 + i * 0.26, human=0.005)
P = prog(c, 36, HP3m, D) + [(52, 56.67) + chord('i', D), (56.67, 61.33) + chord('iv', D), (61.33, 63.67) + chord('i/5', D), (63.67, 66.0) + chord('V7', D)]      # the climb, then the last phrase, broader, to the stop
for k, (b0, b1, r, tn, bs) in enumerate(P):
    if c.T(b0) >= tx - 0.05: break
    e_ = min(c.T(b1), tx)
    for p in voiced('trem', tn[:3], 52, 76, 4): note('trem', p, c.T(b0), e_ - c.T(b0), 74 + min(44, k * 5))
    note('basses', 36 + bs, c.T(b0), e_ - c.T(b0), 98); note('timp', 36 + bs if bs >= 2 else 48 + bs, c.T(b0), 0.35, 86 + min(36, 4 * k))
mel('brass', c, 36, P3m, D, 102, arch=6, mark="II. the passage: the climb in the brass over the engine, then the last phrase, cut at the stop"); mel('horns', c, 36, P3m, D, 100, octave=-1, arch=6); mel('trumpets', c, 36, P3m, D, 96, arch=6)
_w = P4m[:10]; mel('brass', c, 52, _w, D, 110, arch=6, scale=14 / 12.0); mel('horns', c, 52, _w, D, 108, octave=-1, arch=6, scale=14 / 12.0); mel('trumpets', c, 52, _w, D, 104, arch=6, scale=14 / 12.0)
cymroll(tx - 2.0, tx + 0.02, 112)
for part in ('trem', 'brass', 'horns', 'trumpets', 'stacc', 'basses'): cc(part, tr, tx, 92, 127)
clip(tx, tr - 3.0)
# (the stop: four seconds of nothing) then single piano notes with the drops, the black hole, the sprout, and out
for k, (tt, p) in enumerate(((a2(116.4), 81), (a2(117.3), 86), (a2(118.5), 84), (a2(119.5), 81))): note('piano', p, tt, 1.8, 40 - 2 * k, human=0)
ped(a2(116.4), a2(120.3))
th = a2(120.417)
for p in (26, 38): note('basses', p, th, 5.1, 60)
for p in (50, 57, 62, 65): note('strings', p, th + 0.2, 2.6, 52)
for p in (50, 58, 62, 65): note('strings', p, th + 2.75, 2.4, 58)
for p in (38, 45, 50): note('horns', p, th + 0.5, 2.3, 50)
for p in (34, 46, 53): note('horns', p, th + 2.75, 2.2, 56)
for part in ('strings', 'horns', 'basses'): cc(part, th, th + 2.75, 20, 110); cc(part, th + 2.75, th + 5.1, 110, 22)
for p in (57, 69): note('strings', p, th + 4.95, a2(128.95) + 0.9 - th - 4.95, 44)
tq = a2(128.95)                                                                                              # the sprout: A B D .. F sharp: the first major third
# the four rising notes are one slow legato violin line over the strings, and the strings alone swell into the arrival (plucked
# notes a beat apart, on piano or harp, read as a marimba here)
for k, p in enumerate((69, 71, 74, 78)): note('violins', p, tq + 0.42 * k, a2(130.708) - tq - 0.42 * k + 0.1, 50 + 4 * k, human=0)
MARK.append(dict(t=round(tq, 2), end=round(tq + 3.2, 2), part="violins", what="II. the sprout: the motif turns major for the first time (violins, legato)"))
swell('violins', tq, a2(130.708), 50, 84, peak=0.7)
for p in (50, 57, 62, 66): note('strings', p, tq + 0.9, a2(130.7) - tq - 0.9, 34)
swell('strings', tq + 0.9, a2(130.7), 40, 84)
tg = a2(130.708)
for p in (45, 52, 57, 61, 67): note('strings', p, tg, H['A1'] - tg + 0.25, 44)        # (sustained, not tremolo: nothing repeats in 2:22-2:28 of the film)
cc('strings', tg, H['A1'] - 0.3, 30, 104); note('basses', 33, tg, H['A1'] - tg + 0.2, 60); cymroll(a2(131.25), H['A1'] + 0.02, 70)
# =============================================================================================== III-VI. THE NEW WORLD, as ONE piece (147.6 - 348.5 s)
# Act 3 is ONE piece with smooth transitions and no abrupt turn unless the story needs one:
#   - eight long paragraphs (S1-S8), not a change at every cut; inside a paragraph the accompaniment never stops; the music crosses the cuts
#   - one tempo family (72-80 BPM), steps between paragraphs of a few BPM only
#   - keys change only at story turns and always by a common tone or a dominant: A7 -> B flat (deceptive, the new world), B flat -> F
#     (IV -> I), F -> D through D minor -> G (the waterfall), D major for the rest; F major only for the mothership, entered from its own
#     dominant (the day-1311 pedal on C) and left through A (the dominant of D) into the reunion
#   - climaxes grow (crescendo, cymbal SWELLS); no crashes, no timpani, no rolls, no harp, no staccato in this act
#   - before a black the music fades out; after it, it comes back from pianissimo
Bb = 10
def held(part, ps, t0, t1, v, lo_cc=None, hi_cc=None):
    """a held chord / note on a part, with an optional hairpin"""
    for p in ps: note(part, p, t0, t1 - t0, v)
    if lo_cc is not None: swell(part, t0, t1, lo_cc, hi_cc)


# ---- S1  arrival and the first hour (A1 - B4): B flat -> F; the tune P1 + P2 over the lagoon, the hatch, the first look; the sigh at the salt
t0 = H["A1"]; T_SALT = at("B4", 1.55) or (H["B4"] + 0.8)
c = Cue([(0, t0 - 0.10), (12, H["A4"]), (40, T_SALT), (46, H["B7"])], rub=0.03)
P = prog(c, 0, ['I', 'vi7', 'V'], Bb)[:2] + prog(c, 8, ['V'], F)                                              # B flat, G minor 7 (= ii7 of F), C
pad('strings', c, P, 36, lo=50, hi=74, n=4, v1=60, bvel=34, hair=False); cc('strings', c.T(0), c.T(4), 30, 96); cc('strings', c.T(4), c.T(12), 96, 70)
lh(c, P[:2], 34, "held"); held('horns', (46, 53), c.T(0), c.T(4), 40, 40, 86)
mel('horns', c, 0.5, [(-5, 2), (-3, 1), (0, 1), (4, 4)], Bb, 74, arch=4, mark="III. the new world: the motif opens in B flat (the A7 of the cabin resolves deceptively)")
for p in (48, 55, 60, 64): note('violins', p + 12, c.T(8), c.T(12) - c.T(8) + 0.2, 40)                        # re-entry: the violins hold C high (the dominant
cymroll(c.T(12) - 1.6, c.T(12) + 0.02, 58)                                                                    # of F), sustained
P = prog(c, 12, HP1 + HP2[:3], F)                                                                             # A4 .. B4: THE TUNE IN F MAJOR, P1 + three bars of P2
lh(c, P, 38, "broken", v1=44); pad('strings', c, P, 32, lo=53, hi=74, n=4, v1=38)
mel('violins', c, 12, P1, F, 64, octave=1, arch=10, mark="III. the lagoon, the hatch, the first look: the tune in F major, one breath (violins)")
mel('violins', c, 28, P2, F, 62, octave=1, arch=9, upto=12); swell('violins', c.T(12), c.T(40), 72, 104, peak=0.7)
P = prog(c, 40, ['vi', 'vi'], F, 3)                                                                           # the salt: the line falls in D minor (vi of F = i of D)
pad('strings', c, P, 30, lo=50, hi=72, n=3, bvel=30); lh(c, P, 30, "held")
mel('cello', c, 40, [(4, 2), (2, 1), (0, 1), (-3, 2)], F, 52, octave=-1, arch=3, mark="III. salt: the cello sighs, D minor")
# ---- S2  the waterfall and the first sip (B7 - B10): D minor -> G (IV of D): the climb (P3) in D major; P4 begins and turns aside
t0 = H["B7"]; c = Cue([(0, t0), (20, H["C2"])], rub=0.03)                                                   # 20 beats in 16 s: 75 BPM
P = prog(c, 0, HP3, D)
pad('strings', c, P, 40, lo=54, hi=78, n=4, bvel=40, hair=False); lh(c, P, 40, "broken", v1=52)
cc('strings', c.T(0), c.T(6), 50, 112); cc('strings', c.T(8), c.T(16), 112, 64)
held('horns', (43, 50, 55), c.T(0), c.T(4), 50, 40, 96); held('horns', (45, 52, 57), c.T(4), c.T(8), 46)
mel('horns', c, 0, P3, D, 80, octave=-1, arch=8, upto=10, mark="III. the waterfall to the first sip: the climb (P3) in D major")
mel('violins', c, 0, P3, D, 78, arch=10); mel('violins', c, 0, P3, D, 64, octave=1, arch=10, upto=8)
cymroll(c.T(5) - 1.4, c.T(5) + 0.02, 60)                                                                      # the top of the climb, on the fall
P = prog(c, 16, ['I'], D)                                                                                     # B10: fresh water: the last phrase begins on the piano
lh(c, P, 32, "broken"); pad('strings', c, P, 24, lo=54, hi=74, n=3, bass=False)
mel('piano', c, 16, P4, D, 50, arch=5, harm=harm_at(P), upto=4, mark="III. the pool: the last phrase begins (piano), turned aside into the bridge")
# ---- S3  planting and the first night (C1 - C3): the bridge (BR), then D minor under Grandpa's voice; the cello's promise leads into day 5
# beats counted for the trimmed shots (recut_v3 keeps D1 3 s, C3 6 s, E1 6 s, D8 4 s, E4 4 s, G5 5 s) so that the tempi stay 75-80 BPM
t0 = H["C2"]; c = Cue([(0, t0), (8, H["C3"]), (16, H["D1"])], rub=0.03)                                     # 76, then 75 BPM
P = prog(c, 0, HBR[:2], D)
lh(c, P, 32, "broken"); pad('strings', c, P, 22, lo=54, hi=74, n=3, bass=False)
mel('piano', c, 0, BR, D, 48, octave=1, arch=6, harm=harm_at(P), upto=8, mark="IV. under the water: the seed sinks and settles; the bridge of the tune (piano); \"醒过来吧\" over its held last note")
P = prog(c, 8, ['i', 'VI'], D, 2) + prog(c, 12, ['VII', 'VII'], D, 2)                                        # night: D minor, B flat, C (C rises to D at day 5)
pad('strings', c, P, 22, lo=50, hi=70, n=3, bvel=22); lh(c, P[:2], 22, "held")
mel('cello', c, 12.5, [(-5, 1.5), (-2, 1.5), (0, 1)], D, 44, octave=-1, arch=4, mark="IV. the first night: after Grandpa's voice, the cello's promise")
# ---- S4  the days (D1 - D8): the answer (P2) in one line, the rain colours it (vi), dusk on the step: the tune's first notes, left open, fade
t0 = H["D1"]; c = Cue([(0, t0), (14, H["D8"]), (19, E("D8") - 0.15)], rub=0.03)                              # 75, 80 BPM
P = prog(c, 0, ['I', 'IV', 'vi', 'I'], D, 3.5)
lh(c, P, 34, "broken"); pad('strings', c, P, 26, lo=54, hi=74, n=3)
mel('violins', c, 0, P2, D, 56, octave=1, arch=8, scale=0.875, mark="IV. day 5 to the rain: the answer (P2), one line")
P = prog(c, 14, ['IV', 'Vsus'], D, 2.5)
lh(c, P, 28, "held"); pad('strings', c, P, 22, lo=54, hi=74, n=3, bass=False, hair=False)
mel('piano', c, 14, [(-5, 2), (-3, 1), (0, 1), (4, 4)], D, 44, octave=1, arch=3, scale=0.625, harm=harm_at(P), mark="IV. dusk on the step: the tune's first notes, open")
cc('strings', c.T(16.5), E("D8") + 0.2, 70, 0); cc('piano', c.T(17), E("D8") + 0.1, 100, 30)                    # out before the black
# (BLK2 "day 315": silence)
# ---- S5  the flower (E1 - F4): from pianissimo, three bars that only grow; it opens (P1, everyone, reached by a crescendo); the glow at
# night (P2, piano); the aurora (P3 high and far, still D major); waiting (the cello begins the tune); the message; home (Grandpa's cello)
t0 = H["E1"]; c = Cue([(0, t0 + 0.15), (8, H["E2"]), (16, H["E4"]), (21, H["E4c"]), (33, H["E6"]), (39, H["F1"]), (51, H["F4"]), (59, E("F4") - 0.2)], rub=0.03)
P = prog(c, 0, ['I', 'IV', 'ii7 V7'], D, 8 / 3)
lh(c, P, 26, "broken", v1=60); pad('strings', c, P, 26, lo=54, hi=78, n=4, v1=72, bvel=24, hair=False); cc('strings', c.T(0), c.T(8), 24, 118)
mel('cello', c, 0, [(-5, 4), (-3, 4), (0, 2), (2, 2)], D, 52, arch=6, scale=2 / 3, mark="V. days 315-318: three bars that only grow, from pianissimo"); swell('cello', c.T(0), c.T(8), 50, 116, peak=0.95)
cymroll(c.T(8) - 2.6, c.T(8) + 0.02, 74)
P = prog(c, 8, HP1[:2], D)                                                                                    # E2: it opens: P1's first half, everyone
for part in ('strings', 'brass', 'choir'): pad(part, c, P, 82 - (8 if part != 'strings' else 0), lo=(48 if part == 'brass' else 52), hi=(69 if part == 'brass' else 79), n=4, bass=(part == 'strings'), hair=False, bvel=84)
lh(c, P, 58, "broken", octave=3)
mel('violins', c, 8, P1, D, 96, octave=1, arch=12, upto=8, mark="V. THE FLOWER OPENS: the tune, orchestra and chorus (grown into, no crash)")
mel('violins', c, 8, P1, D, 88, octave=2, arch=12, upto=8); mel('horns', c, 8, P1, D, 88, arch=12, upto=8)
for part in ('brass', 'choir'): cc(part, c.T(8), c.T(9), 70, 116); cc(part, c.T(13), c.T(17), 116, 28)
cc('strings', c.T(8), c.T(13), 118, 116); cc('strings', c.T(13), c.T(17), 116, 44)
P = prog(c, 16, ['IV I/3', 'Vsus V'], D, 2.5); lh(c, P, 30, "held"); pad('strings', c, P, 24, lo=57, hi=78, n=3, bass=False, hair=False)   # E4: the glow at night
mel('piano', c, 16, P1[6:], D, 48, octave=1, arch=5, harm=harm_at(P), scale=0.625, mark="V. the glow at night: the tune's second half, softly (piano and a violin): the sentence goes on")
mel('violins', c, 16, P1[6:], D, 38, octave=1, arch=4, scale=0.625)                                         # P1 is finished; its upbeat leads into the climb
P = prog(c, 21, HP3[:3], D)                                                                                   # E4c / E5: the aurora: the climb, high and far,
pad('strings', c, P, 34, lo=60, hi=84, n=4, bvel=28); lh(c, P, 26, "held")                                     # D major still (no turn)
for b0, b1, r, tn, bs in P:
    for p in voiced('trem', tn[:3], 66, 86, 3): note('trem', p, c.T(b0), c.T(b1) - c.T(b0), 30)
cc('trem', c.T(21), c.T(27), 20, 60); cc('trem', c.T(27), c.T(33), 60, 24)
mel('horns', c, 21, P3, D, 56, octave=-1, arch=6, mark="V. the aurora: the climb, whole, a far horn over shimmering high strings; it ends on the waiting")
mel('violins', c, 21, [(14, 6), (16, 3), (14, 3), (12, 4)], D, 36, octave=1, arch=3)
held('strings', (45, 57, 62, 64, 69), c.T(33), c.T(39), 26, 30, 64)                                              # E6: waiting (A sus): the cello begins the tune
mel('cello', c, 33, [(7, 3), (9, .5), (14, .5), (12, 2)], D, 46, octave=-1, arch=3, mark="V. waiting: the cello takes the climb's last bar and holds the D the answer starts on")
Pm = prog(c, 39, HP2, D)                                                                                      # F1 / F2: the message: the answer (P2), one line
P = [x for x in Pm if x[0] < 51 - 1e-6]                                                                       # on the piano, light, under the voices
lh(c, P[:1], 22, "held"); lh(c, P[1:], 26, "broken", v1=40); pad('strings', c, P, 24, lo=54, hi=76, n=3, v1=38, hair=False); cc('strings', c.T(43), c.T(51), 36, 80)   # the left hand eases in
mel('piano', c, 39, P2, D, 42, octave=1, arch=6, harm=harm_at(Pm), upto=12, mark="V. the message: the answer (P2), one line on the piano under the voices")
P = [x for x in Pm if x[0] >= 51 - 1e-6] + prog(c, 55, ['Vsus V'], D)                                      # F4: home: Grandpa's cello finishes the child's answer
pad('strings', c, P, 34, lo=54, hi=78, n=4, hair=False); cc('strings', c.T(51), c.T(52), 36, 66); cc('strings', c.T(56), E("F4") + 0.1, 66, 0)   # (a soft entry, no step at the cut)
mel('cello', c, 51, [(4, 3), (7, 5)], D, 50, arch=4, mark="V. home: the grandfather's cello finishes the answer; it stays open on A into the black")
lh(c, P[:2], 30, "broken", v1=18)                                                                             # (the message's left hand runs on, fading, into home)
cc('cello', c.T(56), E("F4") + 0.1, 100, 20)
# (BLK3: a breath)
# ---- S6  years, day 1311, the mothership (G1 - G4): the climb grows from pianissimo; one bar on C from nothing; F major, all the brass
# and the chorus; its last bar turns to A, the door of D major
t0 = H["G1"]; c = Cue([(0, t0 + 0.12), (13, H["BLK4"]), (17, H["G2"]), (33, H["G5"])], rub=0.03)            # 78, 80, 80 BPM
P = prog(c, 0, HP3[:3], D) + prog(c, 12, ['Vsus'], D, 1.0); lh(c, P, 30, "broken", v1=62)
pad('strings', c, P, 30, lo=54, hi=78, n=4, v1=72, hair=False); cc('strings', c.T(0), c.T(13), 30, 112)
mel('violins', c, 0, P3, D, 64, octave=1, arch=10, upto=13, mark="VI. year after year: the climb, growing from pianissimo"); mel('cello', c, 0, P3, D, 58, octave=-1, arch=8, upto=13)
tb = H["BLK4"]                                                                                                # day 1311: one bar on C (V of F), from nothing
for p in (36, 43, 48, 55): note('trem', p, tb + 0.1, H["G2"] - tb + 0.3, 40)
note('basses', 24, tb + 0.1, H["G2"] - tb + 0.25, 56); cc('basses', tb + 0.1, H["G2"], 12, 124); cc('trem', tb + 0.1, H["G2"], 12, 124); cymroll(H["G2"] - 2.4, H["G2"] + 0.02, 92)
tb = H["G2"]; tam(tb, 104)                                                                                    # THE MOTHERSHIP (the low gong under it, no crash)
P = prog(c, 17, HP1[:3], F) + prog(c, 29, ['Vsus V'], D)                                                      # F major; the last bar: A (sus, then major)
for part in ('strings', 'brass', 'choir'): pad(part, c, P, 100 - (8 if part != 'strings' else 0), lo=(48 if part == 'brass' else 52), hi=(69 if part == 'brass' else 79), n=4, bass=(part == 'strings'), hair=False, bvel=102, deep=True)
for b0, b1, r, tn, bs in P:
    for p in voiced('trem', tn[:3], 55, 79, 4): note('trem', p, c.T(b0), c.T(b1) - c.T(b0), 84)
lh(c, P, 66, "broken", octave=3)
mel('brass', c, 17, P1, F, 112, arch=8, upto=12, mark="VI. THE MOTHERSHIP: the tune in F major, all the brass and the chorus; it turns to A")
mel('horns', c, 17, P1, F, 110, arch=8, upto=12); mel('trumpets', c, 17, P1, F, 104, octave=1, arch=8, upto=12); mel('violins', c, 17, P1, F, 100, octave=1, arch=8, upto=12)
for part in ('strings', 'brass', 'choir', 'trem', 'horns', 'trumpets', 'violins'): cc(part, tb, c.T(29), 118, 112); cc(part, c.T(29), c.T(33) - 0.05, 112, 50)
# ---- S7  the reunion, one breath from the hatch to the touch: the climb (cello), then the last phrase (piano and cello) closes on the touch
t0 = H["G5"]; c = Cue([(0, t0), (28, H["G9"] + 4.74)], rub=0.03)                                            # 28 beats: 79 BPM
P = prog(c, 0, ['I', 'V', 'vi'], D) + prog(c, 12, HP4, D)
lh(c, P[:3], 30, "broken", v1=46); lh(c, P[3:], 42, "broken", v1=34)
pad('strings', c, P, 30, lo=54, hi=76, n=3, hair=False)
cc('strings', c.T(0), c.T(12), 56, 106); cc('strings', c.T(12), c.T(16), 106, 78); cc('strings', c.T(16), c.T(26), 78, 70); cc('strings', c.T(26), c.T(28), 70, 0)
mel('cello', c, 0, P3, D, 56, octave=-1, arch=8, upto=12, mark="VI. the grandfather in the hatch, the run: the climb (cello), one line through the cuts")
cc('cello', c.T(0), c.T(12), 80, 116)
mel('piano', c, 12, P4, D, 52, arch=7, harm=harm_at(P), mark="VI. face to face, the touch: the last phrase, piano and cello together; it closes")
mel('cello', c, 12, P4, D, 50, octave=-1, arch=6); cc('cello', c.T(12), c.T(14), 116, 84); cc('cello', c.T(14), c.T(26), 84, 78); cc('cello', c.T(26), c.T(28), 78, 20)
ped(c.T(20), c.T(25))
# (the noses touch: a second of nothing)
# ---- S8  THE LAST SHOT: the closing line of the tune, first and only time, everyone; it opens from mezzo-forte (a swell, not a crash)
t0 = H["G10"]; c = Cue([(0, t0), (16, t0 + 12.0), (23, t0 + 17.4)], rub=0.03)
cymroll(t0 - 0.8, t0 + 0.02, 62)
P = prog(c, 0, HCL, D)
for part in ('strings', 'brass', 'choir'): pad(part, c, P, 94 - (8 if part != 'strings' else 0), lo=(48 if part == 'brass' else 52), hi=(69 if part == 'brass' else 79), n=4, bass=(part == 'strings'), hair=False, bvel=96, deep=True)
lh(c, P, 66, "broken", octave=3)
mel('violins', c, 0, CL, D, 104, octave=0, arch=12, mark="VI. THE LAST SHOT: the closing line, first and only time, everyone")
mel('violins', c, 0, CL, D, 96, octave=1, arch=12); mel('horns', c, 0, CL, D, 100, octave=-1, arch=12); mel('trumpets', c, 0, CL, D, 88, arch=10)
cc('strings', t0, c.T(4), 84, 124); cc('violins', t0, c.T(4), 84, 124)                                   # it opens from mezzo-forte:
for part in ('brass', 'choir', 'horns', 'trumpets'): cc(part, t0, c.T(4), 36, 124)                               # brass and chorus grow in over a bar
t1 = c.T(16); cymroll(t1 - 1.2, t1 + 0.02, 86)
for part, ps, v in (('strings', (50, 57, 62, 66, 69, 74, 78), 94), ('brass', (38, 50, 54, 57, 62), 92), ('horns', (50, 57, 62), 90), ('choir', (57, 62, 66, 69, 74), 94), ('basses', (26,), 100), ('piano', (26, 38, 50, 57, 62, 66), 84)):
    for p in ps: note(part, p, t1, 5.2, v)
ped(t1, t1 + 5.3)
for part in ('strings', 'brass', 'horns', 'violins', 'choir', 'trumpets'): cc(part, c.T(4), t1, 124, 127); cc(part, t1 + 0.3, t1 + 5.3, 127, 0)

# ---- THE BED (a film-scoring device: a pedal under every paragraph glues the cuts together, as in Johannsson / Richter): long
# soft fifths on a far string section; one pedal per paragraph, crossfading (the part's own slow attack and
# release), out before each black (a tail out) and back after it from nothing (a sneak in)
# the fifth of the KEY's dominant (it sits in or beside every chord of the key: D major -> A E, F -> C G, B flat -> F C); the tonic fifth only
# where the music is in the minor (the salt, the first night) and for the very last chord. No low pedal: the bass line is the harmony's.
BED = [(H["A1"] + 0.25, H["A2"], (53, 60), 0.55), (H["A2"], T_SALT, (60, 67), 0.55), (T_SALT, H["B7"], (50, 57), 0.55), (H["B7"], H["C3"], (57, 64), -0.6),
       (H["C3"], H["D1"], (50, 62), 0.55), (H["D1"], H["G1"] - 0.7, (57, 64), 0.55),                                    # ONE fifth from day 5 through both day cards to the years (it ends where the G1 one starts: no same-pitch overlap)
       (H["G1"] + 0.12, H["BLK4"], (57, 64), 0.55), (H["BLK4"], H["G2"] + 9.0, (60, 67), -0.4), (H["G2"] + 9.25, H["G10"] + 12.0, (57, 64), 0.55),
       (H["G10"] + 12.0, H["G10"] + 17.4, (50, 57), 0.55)]                    # (the last: how far a span reaches into the next; < 0: it leaves
for t0_, t1_, fifth, ov in BED:                                                # before a change of key, its long release fading under the new)
    for p_ in fifth: note('drone', p_, t0_ - 0.25, t1_ - t0_ + 0.25 + ov, 40, human=0)
for a_, b_ in ((E("D8") - 2.6, E("D8") - 0.2), (E("F4") - 2.6, E("F4") - 0.2)): cc('drone', a_, b_, 100, 40)          # down to a thread,
for a_, b_ in ((H["E1"] + 0.15, H["E1"] + 3.0), (H["G1"] + 0.12, H["G1"] + 3.0)): cc('drone', a_, b_, 40, 100)        # held through the day card, back up
for t_, parts_ in ((H["E1"], ('piano', 'violins', 'basses')), (H["G1"], ('piano', 'cello', 'violins', 'basses'))):   # after the blacks the parts
    for part in parts_: cc(part, t_ - 0.05, t_ + 1.6, 30, 100)                                              # that have no crescendo of their own
    #                                                                                                        come in from 30 % (overlapping ramps would fight)
cc('piano', H["F1"] - 0.25, H["F1"] + 1.4, 36, 100)                                                         # F1: the left hand eases in
# =============================================================================================== CREDITS: the ending song (laid in from H["BLK5"] by lay_song.py, mixed by mix_score.py)


# =============================================================================================== write the files
def vlq(n):
    n = max(0, int(n)); a = [n & 127]; n >>= 7
    while n:
        a.append((n & 127) | 128); n >>= 7
    return bytes(reversed(a))


def expression(part):
    rs = sorted(RAMPS[part]); pts = []; ns = sorted(NOTES[part])
    for i, (t0, t1, v0, v1) in enumerate(rs):
        if pts and t0 < pts[-1][0]: t0 = pts[-1][0] + 0.001                                    # overlapping ramps: the later one takes over
        if t1 <= t0: continue
        if pts and t0 - pts[-1][0] > 0.02: pts.append((t0 - 0.02, pts[-1][1]))
        pts += [(t0, v0), (t1, v1)]
        nxt = rs[i + 1][0] if i + 1 < len(rs) else 1e9
        ring = max([t + d for t, d, p, v in ns if t < t1 + 0.05 and t + d > t1 - 0.05] + [t1]) + 1.3      # the notes under the ramp, and their release
        if nxt > ring + 0.6: pts += [(ring, v1), (ring + 0.5, 100)]
    return pts


for part in PARTS:
    pts = expression(part)
    for (ta, va), (tb, vb) in zip(pts, pts[1:]):
        n = max(1, int((tb - ta) * 12))
        for i in range(n): CCS[part].append((ta + (tb - ta) * i / n, 11, int(round(max(0, min(127, va + (vb - va) * i / n))))))
    if pts: CCS[part].append((pts[-1][0], 11, int(pts[-1][1])))
TPQ = 480; TEMPO = 500000; TPS = TPQ / 0.5; END = C.END + 6.0; info = {}
for part, prg in PARTS.items():
    ev = []
    for t, d, p, v in NOTES[part]: ev.append((t, 1, 'on', p, v)); ev.append((t + d, 0, 'off', p, 0))
    for t, num, val in CCS[part]: ev.append((t, 2 if num != 64 or val == 0 else 0.5, 'cc', num, val))
    ev.sort(key=lambda e: (e[0], e[1])); ch = 9 if prg is None else 0; data = bytearray(b'\x00\xff\x51\x03' + TEMPO.to_bytes(3, 'big'))
    if prg is not None: data += b'\x00' + bytes([0xC0 | ch, prg])
    data += b'\x00' + bytes([0xB0 | ch, 7, 110]) + b'\x00' + bytes([0xB0 | ch, 11, 100]) + b'\x00' + bytes([0xB0 | ch, 91, 0]) + b'\x00' + bytes([0xB0 | ch, 93, 0]); last = 0
    for t, _, kind, a, b in ev:
        tick = int(round(t * TPS)); data += vlq(tick - last); last = tick; data += bytes([{'on': 0x90, 'off': 0x80, 'cc': 0xB0}[kind] | ch, a & 127, b & 127])
    data += vlq(max(0, int(round(END * TPS)) - last)) + b'\xff\x2f\x00'
    open(f"{OUT}/{part}.mid", "wb").write(b'MThd' + struct.pack('>IHHH', 6, 1, 1, TPQ) + b'MTrk' + struct.pack('>I', len(data)) + bytes(data))
    info[part] = dict(notes=len(NOTES[part]))
MARK.sort(key=lambda m: m["t"])
json.dump(dict(notes={k: [(round(t, 4), round(d, 4), p, v) for t, d, p, v in sorted(n)] for k, n in NOTES.items()}, cc={k: [(round(t, 4), num, val) for t, num, val in sorted(x)] for k, x in CCS.items()}), open(f"{OUT}/notes.json", "w"))
json.dump(dict(end=C.END, film=C.FILM, parts=info, programs=PARTS, statements=MARK, cym=[(round(t, 3), round(d, 3), p, v) for t, d, p, v in NOTES['cym']]), open(f"{OUT}/score.json", "w"), ensure_ascii=False, indent=1)
print("score v12:", {k: v["notes"] for k, v in info.items()})
for m in MARK: print("  %7.2f - %7.2f  %-8s %s" % (m["t"], m["end"], m["part"], m["what"]))

# checks by counting: the silences (only the intended ones should be listed), the tempi, quiet entries
import numpy as np
g = np.zeros(int(C.END * 10) + 80, int); ex = {}
for part in PARTS:
    cs = sorted((t, v) for t, num, v in CCS[part] if num == 11); ex[part] = cs
    for t, d, p, v in NOTES[part]: g[int(t * 10): int((t + d) * 10) + 1] += 1
sil = []; i = 0
while i < int(C.END * 10):
    if g[i] == 0:
        j = i
        while j < len(g) and g[j] == 0: j += 1
        if j - i >= 8: sil.append((i / 10, j / 10))
        i = j
    else: i += 1
print("silences (no note sounding) of 0.8 s and more:", ", ".join("%.1f-%.1f" % x for x in sil))
print("tempi (BPM between anchors):")
for t in TEMPI: print("   ", "  ".join(t))
low = []
for part in PARTS:
    cs = ex[part]
    if not cs: continue
    tt = [c_[0] for c_ in cs]; vv = [c_[1] for c_ in cs]
    for t, d, p, v in NOTES[part]:
        a = np.interp(t, tt, vv, left=100); b = np.interp(t + min(d, 1.0), tt, vv, left=100)
        if max(a, b) < 30 and d > 0.3: low.append("%s %.1f (cc %d)" % (part, t, a))
print("notes entering under expression 30 with no rise:", ", ".join(low[:40]) or "none")
