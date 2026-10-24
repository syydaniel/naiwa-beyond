"""NAIWA BEYOND - the sound design of the film (stereo and 5.1 pre-mixes), on the cut of audio/v8/cut.py with the Act 3 recut
(audio/v8/recut_v3.json: Act 3 3:23, 12 shots left out, the rest trimmed; run with CUT_V3=1 or recut "active"). Events of the
shots the recut leaves out are left out or moved to a neighbouring shot (the engines down -> the end of A4, the seed into the water
-> C2 in C1's place, the storm thunder -> D4); events outside the range a trimmed shot keeps drop out (T() is None).

The idea of the sound: a DRY, dead world (one low wind, small brittle sounds) -> the roar of leaving -> the SILENCE of
space -> the passage (the loudest thing in the film) -> silence again -> a world that is ALIVE: water in every scene
(lagoon, creek, waterfall, pond, rain), insects, leaves; the night sings; birds only come once the pond has grown ->
the mothership shakes the valley -> two small voices in a quiet morning.
Every sound is an object with a place (eng.Mix): on screen it sits where the thing is, off screen it comes from where
the thing would be (the waterfall behind the camera, the lander overhead), far things are dull and reverberant, close
things are dry. Rooms are real impulse responses. Big events carry real sub-bass (LFE in 5.1).
The glow of the lotus has ONE sound (a soft bell chord D-A-F#, in the key of the score) wherever anything glows.

Writes <PRE_OUT>/<layout>/{DX,FX,AMB}.wav (stereo and 5.1) and <PRE_OUT>/cues.json (default PRE_OUT: audio/v8/pre_v9).
Usage: PRE_OUT=audio/v8/pre_v9t ~/venvs/audio/bin/python audio/v8/design_v9.py [stereo|5.1 ...]"""
import sys, os, json, math
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng import *
from snd import *
from cut import H, DUR, IN, at, E, a1, a2, FILM, END, ACT1, ACT2, ACT3, FPS, ORDER, SRC, R
from scipy.signal import resample_poly

PRE = os.environ.get("PRE_OUT", f"{os.path.dirname(os.path.abspath(__file__))}/pre_v9")   # default output: audio/v8/pre_v9 (separate from audio/v8/pre)
M = Mix(END + 1.0); CUES = []; SX = 32.0                              # SX: azimuth of the screen edge
def cue(t, bus, src, note, **kw): CUES.append(dict(t=round(float(t), 3), bus=bus, src=src, note=note, **kw))


def one(name, t, a=0.0, b=None, peak=None, act=None, sp=1.0, lp=None, hp=None, x=0.0, az=None, dist=2.0, rv=-14.0, sync="onset", fi=0.003, fo=0.05,
        note="", stem="FX", lfe=None, room="auto", clip=None, doppler=False, tilt=None):
    """one sound from the library (or a prepared clip), its attack on film time t, at screen position x (-1 .. 1) or
    azimuth az (may be a path [(seconds from the clip start, az, dist), ...])"""
    if t is None:
        return None
    c = clip if clip is not None else S(name, a, b)
    c = speed(c, sp)
    if hp: c = hpf(c, hp)
    if lp: c = lpf(c, lp)
    if tilt: c = shelf_hi(c, 2500, tilt)
    c = fade(c, fi, fo)
    if peak is not None: c = to_peak(c, peak)
    elif act is not None: c = to_act(c, act)
    off = onset(c) if sync == "onset" else (float(sync) if sync else 0.0)
    M.add(c, t - off, stem=stem, az=(az if az is not None else x * SX), dist=dist, rv=rv, lfe=lfe, room=room, name=name or note, note=note, doppler=doppler)
    if note is not None: cue(t, stem, name or "synth", note)
    return c


def film_time(x, t):
    """continuity across the cuts: the recording is read at the film's clock, so the next shot of the same place goes on where this
    one stopped: one continuous air under the cuts, only its level and colour change"""
    return np.roll(x, -(int(max(0.0, t) * SR) % len(x)), axis=0) if len(x) > SR else x


def bed(name, t0, t1, level=None, a=0.0, lp=None, hp=None, fi=0.5, fo=0.5, pre=0.25, post=0.25, pts=None, width=None, az=0.0, rear=-4.0, stem="AMB", surround=True,
        rv=None, room="auto", clip=None, note=None):
    """a bed between two film times from a library recording (stereo, or 5.1 when the file is). level = dB of its
    active level; pts = [(film time, dB), ...] an absolute level curve instead. Stereo recordings get a second,
    different stretch of themselves behind the listener in 5.1 (rear dB, None = no)."""
    n = int((t1 - t0 + pre + post) * SR)
    if n <= 0: return
    x = clip if clip is not None else film_time(S(name, a, None, mono=False, surround=surround), t0 - pre)
    x = loop_to(x, n)
    if hp: x = hpf(x, hp)
    if lp: x = lpf(x, lp)
    ref = lev(x)
    g = db((level if level is not None else 0.0) - ref)
    x = x * g
    if pts: x = x * env(t0 - pre, n, pts)[:, None]
    x = tame(x, (max(p[1] for p in pts) if pts else level) + 13.0)
    x = fade(x, fi, fo)
    M.add(x, t0 - pre, stem=stem, az=az, width=width, rv=rv, room=room, name=name)
    if rear is not None and x.shape[1] == 2 and clip is None:
        y = S(name, 0.0, None, mono=False, surround=False); k = len(y) // 2; y = loop_to(film_time(np.concatenate([y[k:], y[:k]])[:, ::-1], t0 - pre), n)
        if hp: y = hpf(y, hp)
        y = lpf(y, min(lp or 6000, 6000)) * g * db(rear)
        if pts: y = y * env(t0 - pre, n, pts)[:, None]
        M.add(fade(tame(y, (max(p[1] for p in pts) if pts else level) + 13.0 + rear), fi, fo), t0 - pre, stem=stem, az=180.0, width=70.0, rv=None, name=name + " (rear)", only="5.1")
    if note: cue(t0, stem, name, note)


def steps(name, t0, t1, rate, peak, x0=0.0, x1=None, d0=3.0, d1=None, sp=1.0, lp=None, hp=None, jit=0.03, k0=0, rv=-14.0, times=None, note="footsteps", thr=-32.0):
    """footsteps from the takes inside a library file; times = explicit contact times instead of a rate"""
    if t0 is None: return
    sg = segs(name, thr=thr, maxlen=0.6, minlen=0.06); assert sg, name
    x1 = x0 if x1 is None else x1; d1 = d0 if d1 is None else d1; tt = []
    if times is None:
        t = t0; k = k0
        while t < t1:
            tt.append(t); t += (1.0 / rate) * (1 + jit * (((k * 53) % 11) / 5 - 1)); k += 1
    else:
        tt = list(times)
    for k, t in enumerate(tt):
        u = (t - t0) / max(1e-6, t1 - t0); a, b = sg[((k + k0) * 5 + 1) % len(sg)]
        one(name, t, a=a, b=b, peak=peak - (0 if k % 2 == 0 else 1.5), sp=sp * (0.97 + 0.06 * ((k * 37) % 10) / 10), lp=lp, hp=hp, x=x0 + (x1 - x0) * u + 0.03 * (1 if k % 2 else -1),
            dist=d0 + (d1 - d0) * u, rv=rv, fo=0.04, note=None)
    cue(tt[0], "FX", name, f"{note}: {len(tt)} steps to {tt[-1]:.2f}")


NOTE = dict(As5=932.33, F6=1396.91, As6=1864.66, D5=587.33, E5=659.26, Fs5=739.99, G5=783.99, A5=880.0, B5=987.77, Cs6=1108.73, D6=1174.66, E6=1318.51, Fs6=1479.98, G6=1567.98, A6=1760.0, B6=1975.53, D7=2349.32, Gs5=830.61)


def bell(f, dur=2.4, bright=0.5, attack=0.012):
    """a breath of light, not a struck note (struck bars sound like a marimba): the note and its octave, each doubled a few cents apart so that
    it shimmers slowly, a little air round it; it swells in (never faster than 0.2 s) and dies away"""
    n = int(dur * SR); t = np.arange(n) / SR; att = max(0.20, attack, 0.16 * dur); x = np.zeros(n)
    for m, am in ((1.0, 1.0), (2.0, 0.10 + 0.28 * bright), (3.0, 0.08 * bright)):
        for det in (-1.0, 1.0): x += 0.5 * am * np.sin(2 * np.pi * f * m * (1 + det * 0.0017) * t + rng.uniform(0, 6.283))
    air = bpf(rng.standard_normal(n).astype(np.float32), f * 1.9, min(f * 2.4, 16000.0)); x += air / (np.abs(air).max() + 1e-9) * 0.08 * bright
    e = np.sin(np.minimum(1.0, t / att) * np.pi / 2) ** 2 * np.exp(-np.maximum(0.0, t - att) * 5.0 / dur)
    return fade((x * e).astype(np.float32), 0.0, 0.4)


def beep(f, dur):
    """an interface tone that is plainly a small loudspeaker and not a mallet: an even body (no struck decay), soft edges"""
    n = int(max(dur, 0.045) * SR); t = np.arange(n) / SR; x = np.sin(2 * np.pi * f * t) + 0.10 * np.sin(4 * np.pi * f * t)
    na = int(0.012 * SR); nr = int(min(0.05, 0.4 * n / SR) * SR); e = np.ones(n); e[:na] = np.sin(np.linspace(0, np.pi / 2, na)) ** 2; e[-nr:] = np.cos(np.linspace(0, np.pi / 2, nr)) ** 2
    return (x * e).astype(np.float32)


def glow(t, notes=("D5", "A5", "Fs6"), gap=0.07, dur=2.6, peak=-29.0, x=0.0, dist=2.0, rv=-5.0, bright=0.5, lp=None, note="the glow", room="auto", attack=0.012, az=None):
    """the lotus glow: a little rising bell chord in the key of the score"""
    if t is None: return
    n = int((dur + gap * len(notes)) * SR); c = np.zeros(n, np.float32)
    for k, nn in enumerate(notes):
        b = bell(NOTE[nn], dur, bright, attack) * (0.9 ** k); i = int(k * gap * SR); c[i:i + len(b)] += b[: n - i]
    one("", t, clip=c, peak=peak, x=x, az=az, dist=dist, rv=rv, lp=lp, sync=None, fo=0.3, note=note, room=room)


def ui(t, notes, peak=-28.0, x=0.0, dur=0.11, gap=0.12, note="interface tone", lp=None, rv=-18.0, room="auto"):
    """interface tones (clean, short, in key): notes = names, played one after another"""
    if t is None: return
    for k, nn in enumerate(notes):
        one("", t + k * gap, clip=beep(NOTE[nn] / 2.0, dur if k < len(notes) - 1 else dur * 1.5), peak=peak - 2.0, x=x, rv=rv, sync=None, lp=lp, note=(note if k == 0 else None), room=room, dist=1.0)


def riser(t_end, dur=2.6, peak=-16.0, f0=250.0, f1=7000.0, sub=True, note="riser"):
    """a rise into a cut: noise through a climbing band-pass, a sub tone gliding up, swelling to the cut and stopping
    30 ms before it (the breath before the blow)"""
    n = int(dur * SR); u = np.linspace(0, 1, n); x = rng.standard_normal(n).astype(np.float32); out = np.zeros(n, np.float32); fs = np.geomspace(f0, f1, 9)
    for k, f in enumerate(fs):
        w = np.clip(1 - np.abs(u * (len(fs) - 1) - k), 0, 1).astype(np.float32); out += bpf(x, f * 0.7, min(f * 1.4, 20000)) * w
    g = (u ** 2.2).astype(np.float32); out = out / (np.abs(out).max() + 1e-9) * g
    if sub:
        ph = 2 * np.pi * np.cumsum(38.0 + 34.0 * u ** 2) / SR; out += 0.9 * np.sin(ph).astype(np.float32) * g
    a = out[::-1].copy(); st = np.stack([out, 0.6 * out + 0.4 * np.roll(out, 211)], 1)                # a little width
    M.add(fade(to_peak(st, peak), 0.05, 0.012), t_end - 0.03 - dur, stem="FX", width=75.0, rv=-10.0, lfe=-8.0, name=note); cue(t_end - dur, "FX", "synth", note)


def hit(t, peak=-6.0, tail=True, bright=False, note="hit"):
    """a blow on a cut: real sub (LFE Hit Impact 06), a reverberant impact, optionally the crack of an explosion"""
    one("LFE Hit Impact 06", t, peak=peak, lp=150, rv=None, lfe=0.0, dist=8.0, note=note)
    if tail: one("Impact Hit Reverb 01", t, peak=peak - 6.0, dist=8.0, rv=-8.0, lfe=-8.0, note=None)
    if bright: one("Explosion 3", t, peak=peak - 5.0, lp=2500, dist=10.0, rv=-8.0, note=None)


def mono2(name, a=0.0):
    """a mono recording as a decorrelated stereo bed: the right channel plays another stretch of it"""
    x = S(name, a); k = len(x) // 2; return np.stack([x, np.concatenate([x[k:], x[:k]])], 1)


def sweep_lp(x, t_open, f0=500.0, f1=14000.0):
    """a bed that 'opens': the low-pass corner climbs from f0 to f1 over t_open seconds (cross-faded bands)"""
    n = len(x); u = np.clip(np.arange(n) / (t_open * SR), 0, 1); out = np.zeros_like(x); fs = np.geomspace(f0, f1, 7)
    for k, f in enumerate(fs):
        w = np.clip(1 - np.abs(u * (len(fs) - 1) - k), 0, 1).astype(np.float32); out += (lpf(x, f) if f < 13000 else x) * (w[:, None] if x.ndim == 2 else w)
    return out


# ============================================================================ ROOMS (real impulse responses)
A2SEG = [("ext", 61.0, 67.0), ("int", 67.0, 82.333), ("ext", 82.333, 90.667), ("ext", 90.667, 93.167), ("ext", 93.167, 94.625), ("int", 94.625, 98.875), ("ext", 98.875, 101.0),
         ("int", 101.0, 107.875), ("ext", 107.875, 110.417), ("int", 110.417, 120.417), ("ext", 120.417, 125.458), ("int", 125.458, 133.25), ("ext", 133.25, 134.083)]
M.room("dry", a1(0.0), a1(61.0), "On the Field Natural", wet=-12.0, lp=4500)                 # the dry lake bed: a little open-air slap
for k, (kind, t0, t1) in enumerate(A2SEG):
    if kind == "int": M.room(f"cab{k}", a2(t0), a2(t1), "Car Interior", wet=-7.0)           # the cockpit: small, hard, close
    else: M.room(f"void{k}", a2(t0), a2(t1), "Hangar One", wet=-13.0, lp=3500)               # outside: a huge dark space for the big sounds
M.room("void3", H["A1"], E("A1"), "Hangar One", wet=-13.0, lp=3500)
M.room("cab3", H["A2"], E("A2"), "Car Interior", wet=-7.0)
M.room("shore", H["A4"], E("A4"), "Seashore", wet=-12.0)
M.room("cabB1", H["B1"], H["B1"] + 2.2, "Car Interior", wet=-7.0)
M.room("forest1", H["B1"] + 2.2, E("B3"), "Old Forest Long", wet=-11.0)
M.room("shore2", H["B4"], E("B4"), "Seashore", wet=-12.0)
M.room("gorge", H["B7"], E("B8"), "Deep Canon", wet=-8.0)
M.room("glade", H["B10"], E("B10"), "Valley Forest", wet=-11.0)
M.room("under", H["C2"], E("C2"), "Big Cave One", wet=-5.0, lp=2500)
M.room("night1", H["C3"], E("C3"), "Old Forest Long", wet=-9.0)
M.room("glade2", H["D1"], E("D4"), "Valley Forest", wet=-11.0)
M.room("belly", H["D5"], E("D5"), "Tight Garage", wet=-9.0)
M.room("glade3", H["D8"], E("E2"), "Valley Forest", wet=-11.0)
M.room("night2", H["E4"], E("F2"), "Old Forest Long", wet=-9.0)
M.room("home", H["F4"], E("F4"), "House Room", wet=-9.0)
M.room("morning", H["BLK3"], END, "Valley Forest", wet=-11.0)
M.room("mem", -2.0, -1.0, "Michaelis Chapel", wet=-4.0, lp=4200, pre=0.045)                  # Grandpa remembered (used only by name: room="mem")

_glow0, _ui0, _steps0 = glow, ui, steps
def glow(t, *a, **k):                                                   # the glow chord does not rise note by note
    if t is None: return None                                           # like struck bars (they sound like a marimba):
    k["gap"] = min(k.get("gap", 0.07), 0.015); k["attack"] = max(k.get("attack", 0.012), 0.30)    # all its notes together,
    k["bright"] = min(k.get("bright", 0.5), 0.35); return _glow0(t, *a, **k)                       # swelling in, softer
def ui(t, *a, **k): return None if t is None else _ui0(t, *a, **k)
def steps(name, t0, t1, *a, **k):
    if t0 is None or t1 is None or t1 <= t0 + 0.2: return None
    return _steps0(name, t0, t1, *a, **k)
def TT(i, off):                                                          # the moment `off` into shot i, clamped into what the cut keeps
    return H[i] + min(max(off - IN[i], 0.0), DUR[i])


# ============================================================================ ACT 1 : the dry world
T_IGN, T_WAVE, T_SKY = a1(54.333), a1(55.125), a1(56.833)
# one wind for the whole act (a low, dry wind: nothing in it that could be water), its level follows the shots
# it is heard before it is seen: it creeps in under the last words of the opening (the dust in the air is already there), 5 s before the picture
bed("Wind 4", a1(-5.0), a1(61.0), hp=70, lp=2600, fi=3.0, fo=0.02, pre=0.0, post=0.0, note="the dry wind",
    pts=[(a1(-5.0), -60), (a1(-1.5), -45), (a1(0), -38), (a1(3), -33), (a1(9.0), -33), (a1(9.05), -31), (a1(16.0), -31), (a1(16.05), -35.5), (a1(23.3), -35.5), (a1(23.38), -37), (a1(25.3), -37), (a1(25.38), -32),
         (a1(28.67), -32), (a1(28.7), -30.5), (a1(30.33), -30.5), (a1(30.4), -29.5), (a1(32.0), -29.5), (a1(32.06), -35), (a1(49.7), -34.5), (a1(49.8), -31), (a1(53.75), -29.5),
         (a1(54.33), -29), (a1(54.62), -29), (a1(54.67), -52), (a1(55.08), -52), (a1(55.13), -25), (a1(56.83), -27), (a1(56.9), -33), (a1(60.6), -36), (a1(61.0), -70)])
bed("LFE Rumble 03", a1(23.333), a1(54.4), lp=140, fi=3.0, fo=0.25, note="the storm wall, felt more than heard",                                # it is coming
    pts=[(a1(23.3), -46), (a1(30.3), -38), (a1(32.0), -36), (a1(32.1), -42), (a1(49.7), -40), (a1(53.7), -33), (a1(54.4), -33)])
# the stranded boat (9 - 16): dry planks, a rope
_cr = segs("Wooden Cage Creaks Moving.M", maxlen=1.6, minlen=0.25)
for k, t in enumerate((9.9, 12.3, 14.6)):
    a, b = _cr[(3 * k + 1) % len(_cr)]; one("Wooden Cage Creaks Moving.M", a1(t), a=a, b=b, peak=-27 - k, lp=3800, x=0.25, dist=6.0, rv=-9.0, fo=0.15, note="boat plank creak")
_rp = segs("Rope Creaks Leather.M", maxlen=1.2, minlen=0.2)
if _rp:
    a, b = _rp[1 % len(_rp)]; one("Rope Creaks Leather.M", a1(11.2), a=a, b=b, peak=-31, lp=4500, x=-0.25, dist=6.0, rv=-9.0, note="a dry rope")
# the house (16 - 23.33): cloth strips, a small hanging charm
_fl = segs("Flag", gap=0.25, maxlen=2.4)
for k, t in enumerate((16.3, 19.1, 22.2)):
    a, b = _fl[k % len(_fl)]; one("Flag", a1(t), a=a, b=b, peak=-28, lp=6500, x=0.72, dist=5.0, rv=-11.0, fo=0.2, note="cloth flaps")
_ej = segs("Earring Jingling.M", gap=0.08, maxlen=0.9, minlen=0.08)
for k, t in enumerate((16.54, 18.79, 20.33, 21.63, 22.79)):
    a, b = _ej[(2 * k + 1) % len(_ej)]; one("Earring Jingling.M", a1(t), a=a, b=b, peak=-31 - (k % 2), hp=1500, x=-0.35, dist=5.0, rv=-7.0, fo=0.3, note="the charm by the door")
# the gust over the cracked mud (28.67 - 30.33): it crosses the frame, with grit
_g = bpf(S("Wind 4", 20.0, 22.4), 220, 1900); _g *= np.sin(np.linspace(0, np.pi, len(_g))) ** 1.5
one("", a1(28.85), clip=_g, peak=-21, az=[(0.0, -70.0, 4.0), (1.2, 0.0, 2.0), (2.4, 75.0, 4.0)], rv=-12.0, sync=None, fi=0.3, fo=0.6, note="a gust crosses the mud")
_d = hpf(S("Debris Dirt and Dust 03", 0.3, 2.5), 1500); one("", a1(29.05), clip=_d, peak=-29, az=[(0.0, -55.0, 3.0), (1.1, 5.0, 1.5), (2.2, 70.0, 3.0)], rv=-14.0, sync=None, fi=0.3, fo=0.8, note=None)
# Grandpa and the seed (32 - 49.75): small, close, brittle sounds; the wind holds back for the voices
_hy = segs("Grass Hay.M", maxlen=0.6, minlen=0.15)
a, b = _hy[0]; one("Grass Hay.M", a1(35.55), a=a, b=b, peak=-31, lp=6000, x=-0.1, dist=1.5, rv=-18.0, note="the dry pod, handled")
for k, t in enumerate((39.4, 39.72, 40.05)):
    one("Impact Knock", a1(t), b=0.25, peak=-30 + k, sp=2.5, hp=500, lp=5000, x=-0.05, dist=1.2, rv=-18.0, fo=0.04, note="the last seed knocks in the pod")
one("Glass Clink Toast.M", a1(41.05), b=0.35, peak=-25, hp=1800, sp=1.25, x=-0.15, dist=1.2, rv=-10.0, note="the seed lands in the glass globe")
_wd = segs("Water Drip", maxlen=0.9, minlen=0.05)
a, b = _wd[2 % len(_wd)]; one("Water Drip", a1(41.14), a=a, b=b, peak=-27, sp=1.2, x=-0.15, dist=1.2, rv=-10.0, note="plip")
glow(a1(41.45), x=-0.15, peak=-30, note="the seed glows")
one("Drop Object 2", a1(44.0), peak=-25, lp=2600, x=-0.3, dist=2.0, note="the empty pod falls"); one("Drop Object 2", a1(44.14), peak=-33, lp=2200, sp=1.2, x=-0.36, dist=2.0, note=None)
# he walks to the rocket (from behind: the steps go away from us)
steps("Boots On Sand Footsteps.M", a1(50.25), a1(52.2), 3.6, -29, x0=0.32, x1=0.27, d0=3.0, d1=7.0, lp=4500, note="he walks to the rocket")
steps("Boots On Sand Footsteps.M", a1(53.29), a1(53.72), 3.6, -34, x0=0.26, d0=9.0, lp=3500, k0=4, note="the last steps")
# ignition (54.333), the breath that is sucked out (54.67 - 55.08), the pressure wave (55.125), the climb
one("Explosion 6", T_IGN, a=0.1, b=1.5, peak=-8, x=0.15, dist=30.0, rv=-10.0, lfe=-3.0, fo=0.4, note="ignition")
one("Air Pressure Blast 1", T_IGN + 0.02, peak=-13, x=0.15, dist=30.0, rv=-10.0, fo=0.3, note=None)
_ar = S("Air Reverse Burst 1"); _ar = speed(_ar, 0.55); one("", T_WAVE - len(_ar) / SR, clip=_ar, peak=-15, sync=None, rv=None, fo=0.004, note="the air is sucked back")
one("Explosion 5", T_WAVE, peak=-5, x=-0.2, dist=20.0, rv=-8.0, lfe=0.0, fo=1.5, note="the pressure wave")
one("LFE Hit Impact 06", T_WAVE, peak=-7, lp=140, dist=20.0, rv=None, lfe=0.0, note=None)
_dd = hpf(S("Debris Dirt and Dust 01", 0.2, 3.6), 500)
one("", T_WAVE + 0.12, clip=_dd, peak=-17, az=[(0.0, -20.0, 10.0), (0.5, -60.0, 3.0), (3.0, -110.0, 6.0)], sync=None, rv=-12.0, fo=1.5, note="dust and grit thrown past us")
one("", T_WAVE + 0.12, clip=_dd[::-1].copy(), peak=-19, az=[(0.0, 20.0, 10.0), (0.5, 60.0, 3.0), (3.0, 110.0, 6.0)], sync=None, rv=-12.0, fi=0.2, fo=1.5, note=None)
n = int((a1(61.0) - T_IGN) * SR)
_ro = loop_to(S("LFE Rumble 02", 2.0, None, mono=False, surround=True), n); _ro = _ro * db(-17.0 - lev(_ro))
_fm = hpf(loop_to(S("Flame Thrower", 1.0, 13.0, mono=False), n), 450); _fm = _fm * db(-23.0 - act_db(_fm))
_jt = lpf(loop_to(S("Airplane Jet Take-off", 12.0, 40.0, mono=False), n), 7000); _jt = _jt * db(-20.0 - act_db(_jt))
_e = env(T_IGN, n, [(T_IGN, -30), (T_IGN + 0.18, -3), (a1(54.60), -3), (a1(54.66), -26), (a1(55.08), -24), (T_WAVE, 3), (T_SKY, 2), (T_SKY + 0.08, -4), (a1(59.5), -9), (a1(60.75), -16), (a1(61.0), -22)])
_far = np.clip((T_IGN + np.arange(n) / SR - T_SKY) / 0.2, 0, 1).astype(np.float32)[:, None]                 # after the cut to the sky: far away, dull
for _x in (_fm, _jt):
    _x[:] = _x * (1 - _far) + lpf(_x, 900) * _far
M.add(fade(_ro * _e[:, None], 0.01, 0.012), T_IGN, stem="FX", name="LFE Rumble 02 (rocket)"); M.add(fade(_fm * _e[:, None], 0.01, 0.012), T_IGN, stem="FX", width=50.0, name="Flame Thrower (rocket)", rv=-14.0, room="dry")
M.add(fade(_jt * _e[:, None], 0.01, 0.012), T_IGN, stem="FX", width=70.0, name="Jet Take-off (rocket)"); cue(T_IGN, "FX", "LFE Rumble 02 + Flame Thrower + Jet Take-off", "the rocket roar, cut dead by the black")

# ============================================================================ ACT 2 : the crossing
# BLK1 + 61 - 67: black, nothing; then space, nothing but the score. (No drone: the silence is the sound of space.)
# 67 - 82.33: the cockpit: a small steady hum, everything close and dry
bed("Space Ship Interior", a2(67.0), a2(82.333), level=-39, lp=3500, fi=0.25, fo=0.25, pre=0.1, post=0.1, note="cockpit hum")
_pp = segs("Paper Handle.M", maxlen=0.9, minlen=0.15)
a, b = _pp[1 % len(_pp)]; one("Paper Handle.M", a2(70.05), a=a, b=b, peak=-30, x=0.1, dist=0.8, rv=-16.0, note="fingers on the photograph")
ui(a2(73.25), ("A5",), peak=-31, note="nav screen: route"); one("Dit Hit 1", a2(73.98), peak=-31, dist=1.0, rv=-16.0, note="nav screen: anomaly"); ui(a2(74.58), ("D6", "A6"), peak=-31, note="nav screen: target")
glow(a2(76.0), notes=("A5", "E6"), peak=-33, dur=2.0, note="the globe glows", rv=-9.0)
one("Hand to Metal or Brass.M", a2(80.95), peak=-29, x=-0.2, dist=0.8, rv=-14.0, note="hand on the lever")
one("Latch 2", a2(81.72), peak=-18, x=-0.2, dist=0.8, rv=-10.0, note="the lever goes over"); one("Thud", a2(81.72), peak=-22, lp=300, dist=0.8, rv=None, lfe=-8.0, note=None); one("Switch 3", a2(81.80), peak=-26, x=-0.2, dist=0.8, note=None)
# 82.33 - 90.67: toward the ring: the ship passes us, then something vast gathers
_jp = lpf(speed(S("Jet Pack Pass 3"), 0.6), 2400); one("", a2(82.25), clip=_jp, peak=-17, az=[(0.0, -35.0, 12.0), (1.6, 10.0, 3.0), (4.5, 95.0, 14.0)], doppler=True, sync=None, rv=-9.0, fo=1.5, lfe=-10.0, note="the ship passes")
bed("LFE Rumble 04", a2(82.333), a2(90.667), lp=160, fi=0.6, fo=0.02, post=0.0, pts=[(a2(82.3), -40), (a2(87.5), -31), (a2(90.5), -24), (a2(90.667), -22)], stem="FX", note="the ring pulls")
bed("Wind 6", a2(84.0), a2(90.667), lp=1000, hp=120, fi=2.0, fo=0.02, post=0.0, pts=[(a2(84.0), -46), (a2(88.5), -36), (a2(90.667), -27)], stem="FX", rear=-2.0)
_ar2 = speed(S("Air Reverse Burst 2"), 0.45); one("", a2(90.667) - len(_ar2) / SR, clip=_ar2, peak=-13, sync=None, rv=None, fo=0.004, note="sucked in")
# 90.67 - 111.92: the passage. Outside: everything. Inside: the same, heard through the hull, and the cabin shaking.
T_ROAR, T_STOP = a2(90.667), a2(111.917)
one("LFE Hit Impact 07", T_ROAR, peak=-7, lp=160, rv=None, lfe=0.0, dist=10.0, note="into the passage"); one("Explosion 3", T_ROAR, peak=-10, lp=1800, dist=10.0, rv=-9.0, lfe=-4.0, note=None)
n = int((T_STOP - T_ROAR) * SR); tt = T_ROAR + np.arange(n) / SR
_out = np.zeros(n, np.float32); _rat = np.zeros(n, np.float32)
PSEG = [("ext", 90.667, 93.167), ("ext", 93.167, 94.625), ("int", 94.625, 96.75), ("int", 96.75, 98.875), ("ext", 98.875, 101.0), ("rattle", 101.0, 102.292), ("rattle", 102.292, 103.583),
        ("int", 103.583, 104.875), ("int", 104.875, 106.583), ("rattle", 106.583, 107.875), ("ext", 107.875, 110.417), ("int", 110.417, 111.917)]
for kind, t0, t1 in PSEG:
    s = (tt >= a2(t0)) & (tt < a2(t1)); _out[s] = 1.0 if kind == "ext" else 0.0; _rat[s] = {"ext": 0.0, "int": 0.55, "rattle": 1.0}[kind]
k = int(0.012 * SR); w = np.hanning(2 * k + 1); w /= w.sum(); _out = np.convolve(_out, w, "same").astype(np.float32); _rat = np.convolve(_rat, w, "same").astype(np.float32)
_grow = db(np.interp(tt, [T_ROAR, a2(100.0), a2(108.0), T_STOP - 0.03, T_STOP], [-4, -1.5, 1.5, 2.5, 2.5])).astype(np.float32)      # it keeps getting bigger until it stops
def _passage(x, lvl, in_lp, in_drop):
    x = loop_to(x, n); x = x * db(lvl - lev(x)); y = lpf(x, in_lp) * db(in_drop)
    return fade((x * _out[:, None] + y * (1 - _out)[:, None]) * _grow[:, None], 0.004, 0.006)
M.add(_passage(S("LFE Rumble 02", 8.0, None, mono=False, surround=True), -15.0, 220, -2.0), T_ROAR, stem="FX", name="LFE Rumble 02 (passage)")
M.add(_passage(hpf(S("Wind 6", 3.0, None, mono=False), 250), -19.0, 500, -7.0), T_ROAR, stem="FX", width=85.0, name="Wind 6 (passage rush)")
M.add(_passage(hpf(S("Wind 6", 30.0, None, mono=False)[:, ::-1], 250), -22.0, 500, -7.0), T_ROAR, stem="FX", az=180.0, width=70.0, name="Wind 6 (passage rush, rear)", only="5.1")
M.add(_passage(lpf(S("Airplane Jet Fighter In Flight 2", 2.0, None, mono=False), 5000), -21.0, 600, -6.0), T_ROAR, stem="FX", width=60.0, name="Jet In Flight 2 (passage)")
for nm, lvl, az in (("Metal Cage Rattling Movement.M", -24.0, -50.0), ("Jeep Metal Rattle Suspension.M", -26.0, 55.0), ("Gun Metal Rattle Shake.M", -29.0, 130.0)):
    r = loop_to(hpf(S(nm), 250), n); r = tame(to_act(r, lvl), lvl + 13.0) * _rat * _grow; M.add(fade(r, 0.004, 0.006), T_ROAR, stem="FX", az=az, dist=1.0, rv=-9.0, name=nm + " (cabin shaking)")
cue(T_ROAR, "FX", "LFE Rumble 02 + Wind 6 + Jet + cabin rattles", "the passage: outside / through the hull, cut with the picture")
one("Impact Metal Hit Reverb 04", a2(93.35), peak=-11, x=-0.45, dist=4.0, rv=-10.0, lfe=-6.0, note="debris on the hull")
_mh = segs("Metal Hits And Bumps.M", maxlen=1.0, minlen=0.1)
for k, (t, xx) in enumerate(((93.78, 0.35), (94.20, -0.1))):
    a, b = _mh[(k + 1) % len(_mh)]; one("Metal Hits And Bumps.M", a2(t), a=a, b=b, peak=-15 - 2 * k, x=xx, dist=3.0, rv=-10.0, note="debris on the hull")
# 111.92: out. One blow, then NOTHING (the score stops too). The cabin comes back as a breath.
one("LFE Hit Impact 05", T_STOP, peak=-6, lp=150, rv=None, lfe=0.0, note="out of the passage"); one("Impact Hit Reverb 02", T_STOP, peak=-13, dist=8.0, rv=-8.0, note=None)
bed("Space Ship Interior", a2(112.6), a2(133.25), lp=2500, fi=3.0, fo=0.4, pts=[(a2(112.6), -52), (a2(116.0), -43), (a2(133.25), -43)], note="the cabin, very still")
one("Impact Bump", a2(113.47), peak=-15, dist=1.0, rv=-10.0, lfe=-8.0, note="the jolt")
a, b = _mh[0]; one("Metal Hits And Bumps.M", a2(113.50), a=a, b=b, peak=-21, x=0.3, dist=1.0, rv=-10.0, note=None)
_sb = segs("Seat Belt Noisy Click.M", maxlen=0.5, minlen=0.04); a, b = _sb[0]; one("Seat Belt Noisy Click.M", a2(113.52), a=a, b=b, peak=-27, x=-0.2, dist=0.6, rv=-12.0, note="harness")
one("Glass Scrape Cut.M", a2(114.20), peak=-23, hp=800, x=0.1, dist=0.6, rv=-10.0, note="the globe cracks"); one("Glass Break 2.M", a2(114.24), b=0.5, peak=-18, sp=1.3, hp=600, x=0.1, dist=0.6, rv=-9.0, note=None)
one("Glass Debris.M", a2(114.50), peak=-26, hp=1000, x=0.12, dist=0.6, rv=-10.0, note=None)
one("Liquid Drops FX 01", a2(115.10), peak=-26, x=0.05, dist=0.6, rv=-8.0, note="the water escapes")
_wd2 = segs("Water Drips Drops.M", maxlen=0.8, minlen=0.04)
for k, (t, xx) in enumerate(((115.70, -0.3), (116.30, 0.4), (117.03, -0.1), (117.89, 0.25), (118.88, -0.45), (119.48, 0.1))):   # floating drops, darker and
    nm, sg = (("Water Drip", _wd) if k % 2 == 0 else ("Water Drips Drops.M", _wd2)); a, b = sg[(3 * k + 1) % len(sg)]               # softer, not sped up (sped-up
    one(nm, a2(t), a=a, b=b, peak=-35 - (k % 3), sp=1.0, lp=3000, x=xx, dist=0.8, rv=-7.0, note="floating droplets" if k == 0 else None)   # drips "plink" like struck bars)
# 120.42 - 125.46: the black hole. A weight more than a sound.
_bh = lpf(S("LFE Rumble 01", 0.3, 9.5), 75); _bh *= np.sin(np.linspace(0, np.pi, len(_bh))) ** 0.8
one("", a2(120.45), clip=_bh, peak=-20, sync=None, rv=None, lfe=-2.0, fi=1.5, fo=2.0, note="the black hole: a weight")
glow(a2(128.95), notes=("D5", "A5", "D6", "Fs6"), peak=-28, bright=0.7, note="the seed has sprouted", rv=-7.0)
_hr = segs("Hands On Metal Rail.M", maxlen=0.7, minlen=0.1); a, b = _hr[0]; one("Hands On Metal Rail.M", a2(130.95), a=a, b=b, peak=-29, x=-0.2, dist=0.8, rv=-12.0, note="hand on the lever")
_tb = S("Turbine", 2.0, 5.2); _tb = hpf(_tb, 150) * np.linspace(0.05, 1.0, len(_tb)).astype(np.float32) ** 2
one("", a2(131.30), clip=_tb, peak=-15, sync=None, rv=-10.0, fo=0.05, lfe=-10.0, note="engines up")
# into the white: an unpitched rush of air rising under the score's A7 swell (a rising run of struck, pitched notes sounds like a marimba here)
riser(a2(133.25), dur=1.9, peak=-19.0, f0=300.0, f1=6000.0, sub=False, note="into the white (air, no pitch)")
_wh = hpf(S("Wind 6", 10.0, 11.0), 800) * np.linspace(0.0, 1.0, SR).astype(np.float32) ** 3; one("", a2(133.25), clip=_wh, peak=-12, sync=None, rv=None, fi=0.01, fo=0.004, note="white")

# ============================================================================ ACT 3 : the living moon
T = at
one("LFE Hit Impact 07", H["A1"] + 0.02, peak=-10, lp=150, rv=None, lfe=0.0, note="out of the white, over the giant")
_jp2 = lpf(speed(S("Jet Pack Pass 3"), 0.5), 1800); one("", T("A1", 1.30), clip=_jp2, peak=-27, az=[(0.0, -15.0, 20.0), (3.0, 20.0, 12.0), (6.0, 40.0, 30.0)], sync=None, rv=-8.0, fo=2.0, note="the ship, a point of light")
# A2 re-entry: fire outside, the cabin beaten, the water in the globe
n = int(DUR["A2"] * SR)
for nm, lvl, hp_, lp_, wd in (("Fire 1", -23.0, 250, 6000, 80.0), ("LFE Rumble 03", -21.0, None, 200, None)):
    x = S(nm, 3.0, None, mono=False, surround=True); x = loop_to(x, n)
    if hp_: x = hpf(x, hp_)
    x = lpf(x, lp_); x = tame(x * db(lvl - lev(x)), lvl + 13.0); M.add(fade(x, 0.01, 0.01), H["A2"], stem="FX", width=wd, name=nm + " (re-entry)")
for nm, lvl, az in (("Metal Cage Rattling Movement.M", -25.0, -50.0), ("Jeep Metal Rattle Suspension.M", -27.0, 55.0)):
    r = tame(to_act(loop_to(hpf(S(nm, 1.0), 250), n), lvl), lvl + 13.0); M.add(fade(r, 0.01, 0.01), H["A2"], stem="FX", az=az, dist=1.0, rv=-9.0, name=nm + " (re-entry)")
cue(H["A2"], "FX", "Fire 1 + LFE Rumble 03 + rattles", "re-entry")
for t in (2.35, 3.0):
    one("Liquid Sloshing In Bottle.M", T("A2", t), peak=-20, x=0.1, dist=0.6, rv=-10.0, note="the water in the globe")
# A3 - A5: the lagoon. The first sound of this world is water.
bed("Water Lake 1", H["A4"], E("A4"), a=4.0, fi=0.05, fo=0.6, pre=0.0, pts=[(H["A4"], -36), (E("A4"), -38)], note="the lagoon")
n = int((DUR["A4"] + 0.2) * SR)                                        # A4: the camera flies with it, low over the water
_j = lpf(loop_to(S("Airplane Jet Fighter In Flight 2", 4.0, None, mono=False), n), 5500); M.add(fade(_j * db(-26.0 - act_db(_j)), 0.03, 0.05), H["A4"], stem="FX", az=-5.0, width=35.0, rv=-12.0, name="Jet In Flight 2 (low flight)")
_tu = loop_to(S("Turbine", 6.0, None, mono=False), n); M.add(fade(_tu * db(-30.0 - act_db(_tu)), 0.03, 0.05), H["A4"], stem="FX", az=-5.0, width=20.0, rv=-12.0, name="Turbine (low flight)", lfe=None)
_sp = hpf(loop_to(S("Water Fountain", 2.0, None, mono=False), n), 900); M.add(fade(_sp * db(-33.0 - act_db(_sp)), 0.03, 0.05), H["A4"], stem="FX", az=-5.0, width=45.0, rv=-12.0, name="Water Fountain (downwash spray)")
cue(H["A4"], "FX", "Jet In Flight 2 + Turbine + spray", "low over the lagoon")
T_TD = E("A4") - 0.35                                                   # (no A5 in the cut) the landing is off screen: the engines wind down over
one("Thud", T_TD, peak=-16, lp=1200, rv=-9.0, lfe=-4.0, note="touchdown, off screen")   # the cut into the hatch
one("Jet Pack Power Down", T_TD - 0.1, peak=-18, rv=-10.0, fo=1.5, note="engines down")
# B1: the hatch. The world outside arrives as the door comes down: first through a crack, then all of it.
one("Air Valve Blast", T("B1", 0.02), peak=-15, rv=-10.0, note="the hatch: pressure"); one("Steam FX 01", T("B1", 0.05), b=2.6, peak=-23, rv=-10.0, fo=1.4, note=None)
_mg = segs("Metal Door Creaks and Groans.M", maxlen=1.4, minlen=0.3); a, b = _mg[0]; one("Metal Door Creaks and Groans.M", T("B1", 0.06), a=a, b=b, peak=-25, lp=3000, rv=-10.0, note="the legs take the weight")
one("Latch 3", T("B1", 0.50), b=0.6, peak=-21, rv=-10.0, note="the step locks")
DAY = [("Marsh 01", -43.0, None), ("Leaves Bush Rustling.M", -40.0, 5.0)]     # day one: insects and leaves; no birds yet


def daybed(t0, t1, gain=0.0, pts=None, fi=0.4, fo=0.4, leaves=0.0, insects=0.0, lp=None, opening=None, pre=0.25, post=0.25):
    for nm, lvl, a in DAY:
        g = gain + (leaves if "Leaves" in nm else insects); n = int((t1 - t0 + pre + post) * SR)
        x = film_time(mono2(nm, a) if a is not None else S(nm, 2.0, None, mono=False, surround=True), t0 - pre); x = loop_to(x, n)
        if opening: x = sweep_lp(x, opening)
        bed(nm, t0, t1, level=lvl + g, clip=x, lp=lp, fi=fi, fo=fo, pts=None, pre=pre, post=post, width=(80.0 if a is not None else None))
daybed(H["B1"] + 0.3, E("B1"), gain=-1.0, fi=1.2, opening=2.6, pre=0.0)
daybed(H["B2"], E("B2"), gain=2.0, leaves=1.0)                         # his view: the canopy, the giant in the day sky
daybed(H["B3"], E("B3"), gain=0.0)
steps("FS Sm Gravel Grass Dirt.M", TT("B3", 0.15), TT("B3", 5.8), 2.5, -31, x0=-0.1, x1=0.1, d0=12.0, d1=10.0, lp=5000, note="down through the trees")
# B4: the lagoon shore: salt. B5: he hears water upstream (off screen, to the right and behind).
bed("Water Lake 1", H["B4"], E("B4"), a=20.0, level=-30, fi=0.3, fo=0.4, note="the lagoon, close")
bed("Marsh 01", H["B4"], E("B4"), level=-47, fi=0.3, fo=0.4)
for t in (0.45, 1.25):
    one("Drink 2", T("B4", t), peak=-23, x=0.0, dist=1.0, rv=-16.0, note="he sips through the straw")
ui(T("B4", 1.80), ("A5", "Gs5"), peak=-26, gap=0.18, dur=0.14, note="the straw turns red: salt")
a, b = _wd[1 % len(_wd)]; one("Water Drip", T("B4", 2.35), a=a, b=b, peak=-30, x=0.0, dist=1.2, note="the float bobs")
_wf = lpf(loop_to(S("Water River 1", 5.0, None, mono=False), int(2.6 * SR)), 1300)     # (no B5 in the cut) the far water upstream
bed("Water River 1", E("B4") - 2.2, E("B4"), clip=_wf, pts=[(E("B4") - 2.2, -52), (E("B4"), -40)], az=95.0, width=30.0, rv=-6.0, rear=None, fi=0.6, fo=0.3, note="water, upstream: he hears it")
# B7 / B7b / B8: the waterfall. B7 wide and growing as the camera tilts; B7b under it; B8 it is BEHIND us.
def fall(t0, t1, lvl, az=0.0, width=85.0, lp=None, sub=-10.0, mist=-9.0, fi=0.05, fo=0.05, pts=None, rear=-3.0):
    n = int((t1 - t0 + 0.2) * SR); e = env(t0 - 0.1, n, pts)[:, None] if pts else 1.0
    x = loop_to(S("Water River 1", 8.0, None, mono=False), n); x = (lpf(x, lp) if lp else x); M.add(fade(x * db(lvl - act_db(x)) * e, fi, fo), t0 - 0.1, stem="AMB", az=az, width=width, name="Water River 1 (waterfall)")
    if rear is not None and az == 0.0:
        y = loop_to(S("Water River 1", 35.0, None, mono=False)[:, ::-1], n); y = lpf(y, 5000); M.add(fade(y * db(lvl + rear - act_db(y)) * e, fi, fo), t0 - 0.1, stem="AMB", az=180.0, width=70.0, name="waterfall (rear)", only="5.1")
    s = lpf(loop_to(S("LFE Rumble 03", 2.0, None, mono=False, surround=True), n), 95); M.add(fade(s * db(lvl + sub - lev(s)) * e, fi, fo), t0 - 0.1, stem="AMB", name="waterfall weight")
    m = hpf(loop_to(S("Water Fountain", 3.0, None, mono=False), n), 1800); m = (lpf(m, lp) if lp else m); M.add(fade(m * db(lvl + mist - act_db(m)) * e, fi, fo), t0 - 0.1, stem="AMB", az=az, width=60.0, name="waterfall mist")
fall(H["B7"], E("B7"), -26.0, pts=[(H["B7"], -3), (H["B7"] + 2.5, -2), (E("B7"), 1.5)]); cue(H["B7"], "AMB", "Water River 1 + sub + mist", "the waterfall")
fall(H["B8"], E("B8"), -30.5, az=180.0, width=75.0, lp=5500, sub=-12.0, mist=-12.0)                                   # behind the camera
bed("Water Lake 3", H["B8"], E("B8"), a=10.0, level=-33, fi=0.05, fo=0.05, rear=None, width=50.0, note="the pool at his feet")
for t in (0.40, 1.10):
    one("Drink 2", T("B8", t), peak=-22, x=0.0, dist=1.0, rv=-14.0, note="he drinks")
ui(T("B8", 1.72), ("D6", "A6"), peak=-25, gap=0.16, dur=0.14, note="the straw turns green: fresh")
# B10, C1, C1b: the quiet pond at the bend, springs; the fall is far behind now
bed("Water Stream River 01", H["B10"], E("B10"), pts=[(H["B10"], -39), (E("B10"), -39)], fi=0.4, fo=0.5, note="the creek")
bed("Water Bubbles", H["B10"], E("B10"), level=-41, hp=500, fi=0.4, fo=0.4, note="the springs")
_ff = lpf(loop_to(S("Water River 1", 20.0, None, mono=False), int((E("B10") - H["B10"] + 0.5) * SR)), 600); bed("Water River 1", H["B10"], E("B10"), clip=_ff, level=-46, az=150.0, width=40.0, rear=None)
daybed(H["B10"], E("B10"), gain=-2.0)
# C2 (in C1's place in the cut): under the water. Everything above is gone. "醒过来吧" is said
# over the sinking seed (2.7 s); it settles in the mud and wakes.
_wl = segs("Water Light Splashing.M", maxlen=1.0, minlen=0.15)
bed("Underwater", H["C2"], E("C2"), level=-29, lp=450, fi=0.25, fo=0.25, pre=0.0, post=0.0, note="under water")
a, b = _wl[2 % len(_wl)]; one("Water Light Splashing.M", T("C2", 0.65), a=a, b=b, peak=-24, lp=600, sp=0.8, x=0.0, dist=2.0, rv=-6.0, note="it breaks the surface, heard from below")
_bb = lpf(S("Water Bubbles", 5.0, 7.2), 1600) * np.linspace(1.0, 0.0, int(2.2 * SR)).astype(np.float32) ** 1.5; one("", T("C2", 0.70), clip=_bb, peak=-29, sync=None, rv=-6.0, x=0.0, note="bubbles")
one("Thud", T("C2", 3.92), peak=-24, lp=220, sp=0.8, rv=-5.0, lfe=-8.0, note="it settles in the mud")
glow(T("C2", 4.05), notes=("D5", "A5", "D6", "Fs6"), peak=-30, lp=2600, dur=3.2, rv=-2.0, bright=0.3, note="it wakes (the glow chord, soft)")
# C3: he waits. Day into night; the night has a voice; the first lights answer around him.
NIGHT = "Night Frogs and Crickets"
daybed(H["C3"], H["C3"] + 5.5, gain=-4.0, fo=4.5, post=0.0)
bed(NIGHT, H["C3"] + 1.5, E("C3"), pts=[(H["C3"] + 1.5, -58), (H["C3"] + 7.0, -40), (E("C3"), -38)], fi=0.5, fo=0.6, note="the night begins to sing")
bed("Water Lake 3", H["C3"], E("C3"), a=40.0, level=-43, rear=None, width=55.0)
for k, (dt, az, nn) in enumerate(((4.60, -40.0, "A5"), (5.35, 55.0, "D6"), (6.05, -95.0, "Fs6"), (6.6, 20.0, "A6"), (7.3, 120.0, "D6"), (7.9, -15.0, "Fs6"), (8.6, 80.0, "A5"), (9.2, -130.0, "D6"))):
    glow(T("C3", dt), notes=(nn,), peak=-34 - (k % 3), dur=1.8, az=az, dist=5.0, rv=-4.0, bright=0.6, note="the first lights in the grass, all around" if k == 0 else None)
# D1: day 5, dawn: dew. D3: the storm comes up the valley. D4: rain on the first leaf. D5: under the ship.
daybed(H["D1"], E("D1"), gain=-4.0); bed("Water Lake 3", H["D1"], E("D1"), a=5.0, level=-43, rear=None, width=55.0)
_gh = segs("Grasshopper FX 01", maxlen=1.2, minlen=0.15)
for k, (t, xx) in enumerate(((0.7, -0.6), (3.6, 0.7), (5.2, -0.2))):
    a, b = _gh[(k + 1) % len(_gh)]; one("Grasshopper FX 01", T("D1", t), a=a, b=b, peak=-33, x=xx, dist=6.0, rv=-10.0, note="an insect in the reeds" if k == 0 else None)
for k, t in enumerate((1.1, 2.9, 4.4)):
    a, b = _wd[(2 * k + 1) % len(_wd)]; one("Water Drip", T("D1", t), a=a, b=b, peak=-28, sp=1.1, x=0.05, dist=0.8, rv=-9.0, note="dew" if k == 0 else None)
one("Thunder and Lightning 3", H["D4"] - 0.25, b=7.0, peak=-14, lp=3000, az=-45.0, dist=80.0, rv=-6.0, lfe=-6.0, fo=3.0, note="thunder down the valley (D3 dropped)")
bed("Rain 4", H["D4"], E("D5"), pts=[(H["D4"], -29), (E("D4"), -28), (H["D5"] + 0.05, -31), (E("D5"), -31)], fi=0.3, fo=0.5, note="rain")
bed("Rain 1", H["D4"], E("D4"), a=3.0, level=-34, hp=600, fi=0.3, fo=0.2, rear=None, width=45.0)
for k, t in enumerate((0.45, 1.15, 1.80, 2.75, 3.50, 4.30)):
    a, b = _wd2[(2 * k + 1) % len(_wd2)]; one("Water Drips Drops.M", T("D4", t), a=a, b=b, peak=-23 - (k % 2), lp=6000, x=0.05 * (k % 3 - 1), dist=0.7, rv=-12.0, note="rain on the first leaf" if k == 0 else None)
bed("Rain 2", H["D5"], E("D5"), level=-31, hp=1500, fi=0.05, fo=0.3, rear=None, width=60.0, rv=-4.0, note="rain on the hull above him")
one("Thunder and Lightning 1", T("D5", 1.30), peak=-10, az=35.0, dist=40.0, rv=-6.0, lfe=-4.0, note="thunder")
for k, t in enumerate((2.5, 3.2, 3.9)):
    a, b = _wd2[(k + 2) % len(_wd2)]; one("Water Drips Drops.M", T("D5", t), a=a, b=b, peak=-28, x=0.25, dist=0.8, rv=-10.0, note="rain in his hand" if k == 0 else None)
# D8: dusk on the steps.
daybed(H["D8"], E("D8"), gain=-4.0, fo=1.5); bed(NIGHT, H["D8"] + 2.0, E("D8"), pts=[(H["D8"] + 2.0, -58), (E("D8"), -46)], fi=0.5, fo=1.2, post=0.6)
# BLK2 "day 315": black. E1: three nights and four days in twelve seconds: the night sings three times.
n1 = [(1.9, 3.6), (5.9, 7.6), (9.9, 11.6)]; pd = []; pn = []           # the nights in SOURCE seconds; the cut keeps IN .. IN + DUR
for a_, b_ in n1:
    for (u, dv, nv) in ((a_ - 0.5, -44, -60), (a_, -50, -42), (b_, -50, -42), (b_ + 0.5, -44, -60)):
        tt_ = H["E1"] + (u - IN["E1"]); pd.append((tt_, dv)); pn.append((tt_, nv))
pd = sorted([(H["E1"] - 1.0, pd[0][1] if pd else -44)] + pd); pn = sorted([(H["E1"] - 1.0, -42 if IN["E1"] > 1.9 else -60)] + pn)
bed("Marsh 01", H["E1"], E("E1"), pts=pd, fi=0.6, fo=0.3); bed(NIGHT, H["E1"], E("E1"), pts=pn, fi=0.6, fo=0.3, note="three nights")
bed("Water Lake 3", H["E1"], E("E1"), a=30.0, level=-44, rear=None, width=55.0)
# E2 / E3: the morning it opens. From here on there are birds: the pond has made a place for them.
LIFE = ("Forest 01", -44.0)
def morning(t0, t1, gain=0.0, birds=0.0, fi=0.4, fo=0.4, pts=None):
    daybed(t0, t1, gain=gain - 1.0, fi=fi, fo=fo)
    bed(LIFE[0], t0, t1, level=LIFE[1] + gain + birds, a=3.0, fi=fi, fo=fo)
    bed("Water Lake 3", t0, t1, a=35.0, level=-44 + gain, rear=None, width=55.0, fi=fi, fo=fo)
morning(H["E2"], E("E2"), gain=0.0, fi=1.0)
_cm = segs("Cloth Movement.M", maxlen=1.0, minlen=0.2)
for k, t in enumerate((0.7, 2.0, 3.3, 4.5, 5.6)):
    a, b = _cm[k % len(_cm)]; one("Cloth Movement.M", T("E2", t), a=a, b=b, peak=-31 + 0.5 * k, lp=5500, x=0.0, dist=0.6, rv=-12.0, fi=0.05, fo=0.2, note="a ring of petals lets go" if k == 0 else None)
# E4 - E6: that night. The flower is lit from inside; the sky answers. The night holds its breath for the aurora.
bed(NIGHT, H["E4"], E("E6"), fi=0.5, fo=0.8, pts=[(H["E4"], -41), (E("E4"), -41), (H["E4c"] + 0.4, -47), (E("E4c"), -47), (H["E5"] + 0.3, -45), (E("E5"), -44), (H["E6"] + 0.3, -41), (E("E6"), -41)], note="the night")
bed("Water Lake 3", H["E4"], E("E4"), a=45.0, level=-44, rear=None, width=55.0)
for k, dt in enumerate((0.6, 3.4, 6.0)):
    glow(T("E4", dt), notes=("D5", "A5", "Fs6", "D6")[: 3 + (k % 2)], peak=-30, dur=3.6, gap=0.11, x=0.0, dist=1.5, rv=-3.0, bright=0.35, attack=0.05, note="the flower glows" if k == 0 else None)
for k, (i, dt, az) in enumerate((("E4c", 0.8, -60.0), ("E4c", 3.2, 40.0), ("E4c", 4.6, -20.0), ("E5", 0.7, 70.0), ("E5", 2.2, 0.0))):
    glow(T(i, dt), notes=(("As5", "D6"), ("F6", "As6"), ("D6", "F6"), ("As5", "F6"), ("D5", "As5"))[k], peak=-36, dur=4.2, gap=0.5, az=az, dist=30.0, rv=-1.0, bright=0.2, attack=0.4, note="the aurora (very far, very soft)" if k == 0 else None)
# F1: the recorder. F2: the relay crosses the sky. F3: the probe turns. F4: home, in the storm: the picture arrives.
bed(NIGHT, H["F1"], E("F2"), level=-42, a=20.0, fi=0.3, fo=0.5)
ui(T("F1", 0.30), ("A5",), peak=-30, note="recorder: focus"); ui(T("F1", 0.80), ("D6",), peak=-30, note=None)
one("Camera 2", T("F1", 1.30), peak=-23, x=0.0, dist=0.8, rv=-14.0, note="the picture is taken")
for k, dt in enumerate((1.55, 2.05, 2.55, 3.0)):
    one("Dit Hit 1", T("F1", dt), peak=-32, x=0.3, dist=0.8, rv=-16.0, note="field log lines" if k == 0 else None)
ui(T("F1", 3.50), ("D6", "Fs6"), peak=-29, note="queued for the relay")
ui(T("F2", 5.20), ("A6", "D7"), peak=-28, note="sent")
T_FACE = T("F4", 3.0)
bed("Wind 4", H["F4"], E("F4"), a=40.0, hp=80, pts=[(H["F4"], -33), (T_FACE - 0.03, -33), (T_FACE + 0.03, -29), (E("F4"), -28)], lp=2800, fi=0.05, fo=0.05, pre=0.0, post=0.0, note="home: the storm outside, then all around him")
one("Radio Tuning FX 02", T("F4", 0.42), b=1.0, peak=-25, x=0.1, dist=1.0, rv=-12.0, note="the receiver finds it")
ui(T("F4", 1.00), ("D6", "Fs6", "A6"), peak=-27, gap=0.13, note="the receiver lights up")
glow(T("F4", 1.45), notes=("D5", "A5", "D6", "Fs6"), peak=-27, dur=3.4, x=0.1, rv=-6.0, bright=0.5, note="the lotus on his screen")
# G1: year after year. G2: the mothership. G3 / G4: the lander. G5 - G10: a quiet morning.
morning(H["G1"], E("G1"), gain=-2.0, fi=1.0, fo=1.0)
n = int((DUR["G2"] + 3.0) * SR); t0 = H["G2"]                          # (no G3 in the cut) the rumble dies away under G4
_ms = lpf(loop_to(S("LFE Rumble 02", 20.0, None, mono=False, surround=True), n), 260); _e = env(t0, n, [(t0, -22), (t0 + 2.5, -8), (t0 + 5.5, 0), (E("G2"), 0), (E("G2") + 1.5, -8), (E("G2") + 3.0, -30)])
M.add(fade(_ms * db(-14.0 - lev(_ms)) * _e[:, None], 0.5, 0.5), t0, stem="FX", name="LFE Rumble 02 (mothership)")
_mt = lpf(loop_to(speed(S("Turbine", 5.0, 30.0, mono=False), 0.5), n), 900); M.add(fade(_mt * db(-25.0 - act_db(_mt)) * _e[:, None], 0.5, 0.5), t0, stem="FX", width=90.0, rv=-8.0, name="Turbine at half speed (mothership)")
_mw = lpf(loop_to(S("Wind 6", 15.0, None, mono=False), n), 700); M.add(fade(_mw * db(-27.0 - act_db(_mw)) * _e[:, None], 0.5, 0.5), t0, stem="FX", az=180.0, width=80.0, name="displaced air (mothership)")
cue(t0, "FX", "LFE Rumble 02 + Turbine 0.5x + air", "the mothership comes down through the cloud")
morning(H["G2"], E("G2"), gain=-1.0, pts=None, fo=2.0)                 # (the birds stop under the shadow: see the level curve in the mix)
one("Clank 1", E("G2") - 1.2, peak=-24, lp=1800, az=10.0, dist=120.0, rv=-5.0, note="the lander lets go, far above (G3 dropped)")
T_TD2 = T("G4", 5.93); n = int((DUR["G4"] + 0.1) * SR); _e = env(H["G4"], n, [(H["G4"], -3), (H["G4"] + 4.5, 0), (T_TD2, -2), (T_TD2 + 0.1, -30)])
_tu = loop_to(S("Turbine", 14.0, None, mono=False), n); M.add(fade(_tu * db(-25.0 - act_db(_tu)) * _e[:, None], 0.03, 0.02), H["G4"], stem="FX", az=0.6 * SX, width=20.0, rv=-11.0, name="Turbine (second lander)")
_j = lpf(loop_to(S("Airplane Jet Fighter In Flight 2", 9.0, None, mono=False), n), 4500); M.add(fade(_j * db(-29.0 - act_db(_j)) * _e[:, None], 0.03, 0.02), H["G4"], stem="FX", az=0.6 * SX, width=30.0, rv=-11.0, name="Jet (second lander)")
cue(H["G4"], "FX", "Turbine + Jet", "the second lander comes down beside the old ship")
one("Thud", T_TD2, peak=-13, lp=1500, x=0.6, dist=12.0, rv=-9.0, lfe=-3.0, note="touchdown"); one("LFE Hit Impact 02", T_TD2, peak=-13, lp=160, rv=None, lfe=0.0, note=None)
one("Jet Pack Power Down", T_TD2, peak=-19, x=0.6, dist=12.0, rv=-10.0, fo=1.5, note="engines down")
morning(H["G4"], E("G4"), gain=-3.0)
one("Steam FX 01", T("G5", 0.10), b=2.0, peak=-29, x=0.0, dist=10.0, rv=-9.0, fo=1.2, note="the hull breathes out")
morning(H["G5"], E("G5"), gain=-1.0, birds=1.0)
# G7: he runs (source frames 62 - 144): contacts read off the frames
G7_CONTACTS = []; _t = 1.90; _k = 0                                    # 4.6 steps a second from source 1.90 s, in phase with the feet in the picture
while _t < 5.9:
    G7_CONTACTS.append(_t); _t += (1.0 / 4.6) * (1 + 0.03 * (((_k * 53) % 11) / 5 - 1)); _k += 1
_g7 = [T("G7", c) for c in G7_CONTACTS if T("G7", c) is not None and T("G7", c) < E("G7") - 0.05]
steps("FS thick running grass.M", _g7[0], _g7[-1], 4.6, -24, x0=-0.25, x1=0.45, d0=4.0, d1=3.0, lp=6000, times=_g7, note="he runs to him")
_sw = hpf(S("Grass Kicking.M", 1.0, 1.0 + DUR["G7"]), 600); one("", H["G7"], clip=_sw, act=-33, az=[(0.0, -8.0, 4.0), (DUR["G7"], 14.0, 3.0)], sync=None, rv=-12.0, fi=0.1, fo=0.2, note=None)
morning(H["G7"], E("G7"), gain=-2.0)
morning(H["G8"], E("G8"), gain=-3.0); morning(H["G9"], E("G9"), gain=-6.0)                                              # the world steps back for them
morning(H["G10"], E("G10") + 7.0, gain=1.0, birds=2.0, fi=1.5, fo=6.5)                                                 # ... and opens out; it fades under the credits

# ============================================================================ THE TURNS OF THE STORY (risers into cuts, blows on them)
hit(a2(62.1), peak=-16.0, tail=True, note="the title, in the silence of space")
riser(H["B2"], dur=1.6, peak=-24.0, sub=False, note="the hatch opens on a world"); hit(H["B2"], peak=-17.0, note="a new world")
riser(H["E2"], dur=2.2, peak=-22.0, f0=400.0, f1=9000.0, sub=False, note="the bud is ready"); hit(H["E2"], peak=-18.0, note="it opens")
glow(H["E2"] + 0.05, notes=("D5", "A5", "D6", "Fs6", "A6"), gap=0.09, peak=-27.0, dur=4.0, rv=-4.0, bright=0.6, note="it opens (the glow chord)")
riser(H["G2"], dur=2.7, peak=-12.0, note="day 1311: something is coming"); hit(H["G2"], peak=-4.0, bright=True, note="the mothership breaks the cloud")
hit(H["G10"], peak=-14.0, note="the last shot opens out")

# ============================================================================ DIALOGUE
CH = json.load(open(f"{R}/vo/choice.json"))
def vo_raw(key, cut=None):
    x, sr = sf.read(CH[key]["file"], dtype="float32"); x = x if x.ndim == 1 else x.mean(1)
    if cut:
        i, j = int(cut[0] * sr), int(cut[1] * sr); k = int(0.012 * sr); w = np.linspace(0, 1, k, dtype=np.float32)
        x = np.concatenate([x[: i - k], x[i - k: i] * (1 - w) + x[j - k: j] * w, x[j:]])
    x = resample_poly(x, SR, sr).astype(np.float32); return fade(hpf(x, 80), 0.004, 0.03)
def v_clean(x, lvl=-21.0): return to_act(comp(to_act(x, lvl), thr=lvl, ratio=2.5), lvl)
def v_naiwa(x): return v_clean(x), dict(rv=-17.0)
def v_grandpa(x): return v_clean(lpf(x, 9500)), dict(rv=-17.0)
def v_lian(x):                                                          # the ship: one small speaker, the same everywhere
    y = bpf(v_clean(x), 320, 4200, 3); y = np.tanh(y * 2.5) / 2.5; return to_act(y, -21.5), dict(rv=-13.0)
def v_memory(x): return to_act(lpf(v_clean(x), 4200), -23.5), dict(rv=-5.0, room="mem")     # -23.5 dB: at 1.5 dB less, Whisper hears "谁" for "水" under the full score
def say(key, t, proc, note="", cut=None, post=0.45, x=0.0):
    if t is None: return
    raw_ = vo_raw(key, cut); y, kw = proc(raw_)
    M.add(y, t, stem="DX", az=x * SX, dist=1.5, centre=1.0, name=key, **kw)
    cue(t, "DX", key, CH[key]["text"] + ((" | " + note) if note else ""), dur=round(len(raw_) / SR, 2), post=post)
    if proc is v_lian:
        for k, (f, d) in enumerate(((1760.0, 0.045), (2349.3, 0.06))):
            M.add(to_peak(tone(f, d, 45.0), -33.0), t - 0.19 + 0.07 * k, stem="DX", az=x * SX, centre=1.0, rv=-14.0, name="comm open")
VO = [("L01", a1(3.40), v_naiwa, "narration over the dried ponds"), ("L02", a1(33.00), v_grandpa, ""), ("L03", a1(45.71), v_grandpa, ""),
      ("L04", a1(53.05), v_lian, "the word 'launch' ends just before the ignition", dict(cut=(0.62, 0.99), post=0.03)), ("L05", a2(72.05), v_lian, ""),
      ("L13", T("B1", 0.25), v_lian, "she reports once the ship is down"), ("L11", T("B4", 4.6), v_naiwa, ""), ("L06", T("B8", 3.2), v_lian, ""), ("L12", T("C2", 4.3), v_naiwa, "after the seed settles"),
      ("L02", T("C3", 1.5), v_memory, "memory"), ("L14", T("F1", 0.8), v_naiwa, "to the recorder"), ("L10", T("F2", 2.2), v_lian, ""), ("L03", T("F4", 2.6), v_memory, "memory"),
      ("L07", T("G8", 1.6), v_naiwa, "")]
for v in VO:
    say(v[0], v[1], v[2], v[3], **(v[4] if len(v) > 4 else {}))

# ============================================================================ RENDER
if __name__ == "__main__":
    layouts = [a for a in sys.argv[1:] if a in LAYOUTS] or ["stereo", "5.1"]
    for lay in layouts:
        d = f"{PRE}/{lay.replace('.', '')}"; os.makedirs(d, exist_ok=True); o = M.render(lay, stems=("DX", "FX", "AMB"), verbose=(lay == layouts[0]))
        for s, x in o.items():
            x = x[: int(END * SR)]; sf.write(f"{d}/{s}.wav", x, SR, subtype="FLOAT")
            print(lay, s, "peak %.1f dBFS" % peak_db(x), "rms %.1f" % (20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)), flush=True)
    CUES.sort(key=lambda c: c["t"])
    json.dump(dict(film=FILM, end=END, shots=H, vo=[(v[0], round(float(v[1]), 3)) for v in VO if v[1] is not None], cues=CUES), open(f"{PRE}/cues.json", "w"), ensure_ascii=False, indent=1)
    print("objects", len(M.objs), "cues", len(CUES), "film %.3f end %.3f" % (FILM, END))
