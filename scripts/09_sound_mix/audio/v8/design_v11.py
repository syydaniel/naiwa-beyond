"""NAIWA BEYOND - sound design v11: design_v10.py (the 3D headphone layer) + weather and voices in 3D: thunder, rain and wind
from every direction, and each voice where its speaker is on the screen.
Only bin-only fields and bin-only objects (stereo / 5.1 stay unchanged):
  THUNDER  the crack where the flash is, then the roll travels across the sky over the head, and the valley walls answer from the sides
           and behind (late, darker, decorrelated echoes).
  RAIN     the hull rain over his head, the rain beds wider, and single drops all round the head (leaves, ground, the hull above).
  WIND     gusts that pass round the head from different sides through the whole dry act, in the storm, and at home in F4 (where the
           storm wind also turns faster once it is all around him).
  VOICES   each line where its speaker is on the screen (Grandpa on the left of the wide two-shot, Naiwa on the right in G8), Lian from
           the device or ship she speaks through, the memories a little above, the narration close. Screen edge = +-40 deg here.
Usage: PRE_OUT=audio/v8/pre_v11 ~/venvs/audio/bin/python audio/v8/design_v11.py bin"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
_s10 = open(f"{HERE}/design_v10.py").read(); _j = _s10.rindex("# ============================================================================ RENDER")
exec(compile(_s10[:_j], f"{HERE}/design_v10.py", "exec"))
PRE = os.environ.get("PRE_OUT", f"{HERE}/pre_v11")
RNG = np.random.default_rng(1017)


def obj(name, t, tol=0.5, stem=None):
    L = [o for o in M.objs if str(o["name"]) == name and abs(o["t"] - t) <= tol and (stem is None or o["stem"] == stem)]
    assert len(L) == 1, (name, t, len(L)); return L[0]


def swell(n, p=1.5):
    return (np.sin(np.linspace(0, np.pi, n)) ** p).astype(np.float32)


# ============================================================================ THUNDER: the roll crosses the sky, the valley answers
def thunder(name, t, roll, echoes):
    o = obj(name, t); x = o["clip"]
    o.update(bin_az=roll)
    for k, (dt, az, el, lp, g) in enumerate(echoes):
        y = (_decor(lpf(x, lp, 4), 30 + k) * db(g)).astype(np.float32)
        M.add(fade(y, 0.05, 1.0), o["t"] + dt, stem="FX", az=az, dist=60.0, rv=None, name=f"{name} echo {k + 1} (bin)", only="bin", el=el)
    cue(o["t"], "FX", name, "bin: the roll crosses the sky, %d valley echoes" % len(echoes))

# D4 (215.2): the flash down the valley on the left; the roll goes over us to the right and behind; the walls answer right, left, behind
thunder("Thunder and Lightning 3", 215.24, [(0.0, -45.0, 80.0, 35.0), (1.2, -20.0, 80.0, 52.0), (3.0, 30.0, 80.0, 58.0), (5.0, 85.0, 80.0, 35.0), (7.0, 120.0, 80.0, 18.0)],
        [(0.45, 115.0, 12.0, 1800.0, -8.0), (0.95, -125.0, 8.0, 1300.0, -10.0), (1.70, 175.0, 22.0, 1000.0, -12.0)])
# D5 (220.3): over the hull, front right; it rolls on behind him; echoes from the left, behind left, right
thunder("Thunder and Lightning 1", 220.30, [(0.0, 35.0, 40.0, 40.0), (1.5, 70.0, 40.0, 56.0), (3.0, 130.0, 40.0, 42.0), (4.86, 165.0, 40.0, 25.0)],
        [(0.35, -60.0, 15.0, 1800.0, -9.0), (0.80, -150.0, 10.0, 1300.0, -11.0), (1.40, 100.0, 25.0, 1000.0, -13.0)])

# ============================================================================ RAIN: over the head, wider, and drops all round
obj("Rain 2", 219.33).update(el=55.0, bin_width=85.0)                                # D5: the rain drums on the hull right above him
obj("Rain 1", 215.33).update(el=10.0, bin_width=100.0)                               # D4: the hiss along both sides, not only in front
obj("Rain 4", 215.33).update(el=5.0, bin_width=75.0)
_wd = [(a, b) for a, b in _wd2 if b - a <= 0.9]


def drops(t0, t1, n, where, peak=(-40.0, -33.0)):
    T = np.sort(RNG.uniform(t0, t1, n))
    for k, t in enumerate(T):
        a, b = _wd[int(RNG.integers(len(_wd)))]; c = S("Water Drips Drops.M", a, b)
        c = speed(c, float(RNG.uniform(0.85, 1.25))); c = lpf(c, float(RNG.uniform(4000.0, 9000.0)))
        c = to_peak(fade(c, 0.002, 0.04), float(RNG.uniform(*peak)))
        az, el, d = where(k)
        M.add(c, float(t), stem="FX", az=az, dist=d, rv=-14.0, name="rain drop (bin)", only="bin", el=el)
    cue(t0, "FX", "Water Drips Drops.M", "bin: %d single drops all round the head" % n)


def _round(k):                                                                      # leaves and ground all round, not the leaf in front (its own drips)
    az = float(RNG.uniform(25.0, 335.0)); return ((az + 180.0) % 360.0) - 180.0, float(RNG.uniform(-35.0, 25.0)), float(RNG.uniform(1.2, 4.0))


def _hull(k):                                                                       # half on the hull above, half dripping off its edge round him
    if k % 2 == 0: return float(RNG.uniform(-180.0, 180.0)), float(RNG.uniform(45.0, 70.0)), float(RNG.uniform(0.8, 1.6))
    s = 1.0 if RNG.random() < 0.5 else -1.0; return s * float(RNG.uniform(40.0, 170.0)), float(RNG.uniform(-30.0, 0.0)), float(RNG.uniform(1.0, 2.5))


drops(H["D4"] + 0.15, E("D4") - 0.1, 30, _round)
drops(H["D5"] + 0.1, E("D5") - 0.1, 26, _hull, peak=(-39.0, -32.0))

# ============================================================================ WIND: gusts that pass round the head
_w4 = S("Wind 4")


def gust(t, dur, peak, path, off, note=None, rv=-12.0):
    i = int((off % (len(_w4) / SR - dur - 1.0)) * SR); c = _w4[i: i + int(dur * SR)]
    c = lpf(hpf(c, 180.0), 7000.0) * swell(len(c)); c = to_peak(fade(c, 0.2, 0.4), peak)
    M.add(c, t, stem="FX", az=path, dist=3.0, rv=rv, name="gust (bin)", only="bin")
    if note: cue(t, "FX", "Wind 4", "bin: " + note)


def via(dur, a, b, c):                                                              # start -> close by -> away: [(t, az, dist, el)]
    return [(0.0, a[0], 5.0, a[1]), (dur * 0.5, b[0], 2.2, b[1]), (dur, c[0], 5.0, c[1])]

# Act 1, the dry world (the voices at 15.4, 45.0-49.9, 57.7-61.4, 65.1 are left free; 40.85 has the gust of design_v9.py)
for t, d, pk, a, b, c, off in ((20.0, 2.8, -23.0, (150.0, 0.0), (80.0, 10.0), (-30.0, 5.0), 31.0),
                               (25.6, 3.0, -22.0, (-100.0, 5.0), (-10.0, 60.0), (120.0, 10.0), 37.0),
                               (31.0, 3.2, -24.0, (10.0, 0.0), (-90.0, 5.0), (-170.0, 0.0), 44.0),
                               (36.4, 2.8, -22.0, (180.0, 20.0), (0.0, 70.0), (40.0, 10.0), 52.0),
                               (50.6, 3.0, -25.0, (90.0, 0.0), (0.0, -5.0), (-90.0, 0.0), 60.0),
                               (54.0, 2.8, -24.0, (-140.0, 10.0), (-70.0, 15.0), (-20.0, 5.0), 68.0),
                               (62.0, 2.6, -22.0, (30.0, 0.0), (100.0, 10.0), (170.0, 5.0), 76.0)):
    gust(t, d, pk, via(d, a, b, c), off, note="a gust passes round the head" if t == 20.0 else None)
# the storm in the valley (D4) and outside the hull (D5)
gust(H["D4"] + 0.8, 2.8, -28.0, via(2.8, (140.0, 5.0), (70.0, 15.0), (-40.0, 10.0)), 90.0, note="storm gusts")
gust(H["D5"] + 1.6, 2.6, -31.0, via(2.6, (-80.0, 10.0), (-170.0, 20.0), (100.0, 10.0)), 98.0)
# F4 home: the storm outside turns slowly, then all round him from the moment of the face (T_FACE), faster
for o in pick("Wind 4", 269.4, 269.7):
    d = len(o["clip"]) / SR; rear = "rear" in str(o["name"]); a0 = 180.0 if rear else 0.0; sg = -1.0 if rear else 1.0
    tf = T_FACE - o["t"]; T = np.arange(0.0, d + 0.25, 0.25); w = np.where(T < tf, 360.0 / 16.0, 360.0 / 6.0)
    az = a0 + sg * np.concatenate([[0.0], np.cumsum((w[1:] + w[:-1]) / 2 * 0.25)])
    o.update(bin_az=[(float(t), float(a), 2.5, 5.0 if rear else 10.0) for t, a in zip(T, az)])
gust(H["F4"] + 0.1, 2.4, -25.0, via(2.4, (-150.0, 10.0), (-60.0, 50.0), (40.0, 10.0)), 104.0, note="home: a gust round the house", rv=-8.0)

# ============================================================================ VOICES: where the speaker is (screen edge +-40 deg)
VOB = {("L01", 15.40): dict(bin_az=0.0, el=0.0, dist=1.0),                          # narration: close, in front
       ("L02", 45.00): dict(bin_az=[(0.0, -10.0, 1.4, 4.0), (0.75, -10.0, 1.4, 4.0), (0.9, -6.0, 1.3, 6.0), (2.35, -6.0, 1.3, 6.0), (2.5, -12.0, 1.5, 4.0),
                                    (4.4, -12.0, 1.5, 4.0), (4.55, -10.0, 1.4, 4.0)]),    # the two-shot: Grandpa left; his close-up left of centre; the pod insert and Naiwa's close-up: off screen left; the two-shot again
       ("L03", 57.71): dict(bin_az=[(0.0, 0.0, 1.0, 5.0), (2.35, 0.0, 1.0, 5.0), (2.5, -12.0, 1.4, 4.0)]),     # his close-up, then Naiwa's (he looks left at him)
       ("L04", 65.05): dict(bin_az=0.0, el=10.0, dist=4.0),                         # Lian from the ship out on the pad
       ("L05", 85.55): dict(bin_az=0.0, el=10.0, dist=1.2),                         # the cockpit console in front of him
       ("L13", 163.63): dict(bin_az=-6.0, el=8.0, dist=2.5),                        # from inside the hatch, left of him
       ("L11", 182.43): dict(bin_az=-2.0, el=-8.0, dist=1.2),                       # Naiwa bent over the water, a little left
       ("L06", 193.28): dict(bin_az=-2.0, el=-20.0, dist=0.8),                      # Lian from the straw in his hand
       ("L12", 204.88): dict(bin_az=0.0, el=40.0, dist=2.0),                        # Naiwa above the water, we are under it
       ("L02", 207.08): dict(bin_az=0.0, el=15.0, dist=1.0),                        # the memory: a little above
       ("L14", 260.98): dict(bin_az=0.0, el=-5.0, dist=0.6),                        # Naiwa's own voice into the recorder
       ("L10", 266.28): dict(bin_az=0.0, el=-20.0, dist=0.8),                       # Lian from the recorder in his hands
       ("L03", 271.68): dict(bin_az=0.0, el=15.0, dist=1.0),                        # the memory
       ("L07", 312.14): dict(bin_az=3.0, el=0.0, dist=1.3)}                         # Naiwa just right of centre (frames checked with the 30-frame handle)
for (key, t), kw in VOB.items():
    o = obj(key, t, tol=0.05, stem="DX"); o.update(kw)
    for c in [c for c in M.objs if c["name"] == "comm open" and 0.0 < t - c["t"] < 0.3]:   # Lian's comm tones from the same place
        c.update({k: v for k, v in kw.items()})
    cue(t, "DX", key, "bin: %s" % kw)

# ============================================================================ RENDER
if __name__ == "__main__":
    layouts = [a for a in sys.argv[1:] if a in LAYOUTS] or ["bin"]
    for lay in layouts:
        d = f"{PRE}/{lay.replace('.', '')}"; os.makedirs(d, exist_ok=True); o = M.render(lay, stems=("DX", "FX", "AMB"), verbose=(lay == layouts[0]))
        for s, x in o.items():
            x = x[: int(END * SR)]; sf.write(f"{d}/{s}.wav", x, SR, subtype="FLOAT")
            print(lay, s, "peak %.1f dBFS" % peak_db(x), "rms %.1f" % (20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)), flush=True)
    CUES.sort(key=lambda c: c["t"])
    json.dump(dict(film=FILM, end=END, shots=H, vo=[(v[0], round(float(v[1]), 3)) for v in VO if v[1] is not None], cues=CUES), open(f"{PRE}/cues.json", "w"), ensure_ascii=False, indent=1)
    print("objects", len(M.objs), "cues", len(CUES), "film %.3f end %.3f" % (FILM, END))
