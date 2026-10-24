"""NAIWA BEYOND - sound design v10: design_v9.py with a 3D layer for headphones (layout "bin", audio/v8/eng.py: every object
through Apple's HRTF at its own place, with height; rooms decoded round and above): sound from every direction, a strong "8D"
effect, placed with the picture.
The 3D layer only sets bin-only fields (el, bin_az, bin_width) and adds bin-only objects, so design_v9's stereo / 5.1 stay unchanged.
How the places are chosen: what is seen sits where it is on the screen (and below / above it: the lever and the globe are below
the eye, the hull is all round, the lagoon is under the low flight); what is not seen comes from where it would be (the engines
behind, the touchdown behind and below); in zero gravity the drops float all round the head; at the turns of the story the air
itself goes round (the pull of the ring, the passage, the black hole).
Usage: PRE_OUT=audio/v8/pre_v10 ~/venvs/audio/bin/python audio/v8/design_v10.py [bin]"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
_src = open(f"{HERE}/design_v9.py").read(); _i = _src.index("# ============================================================================ RENDER")
exec(compile(_src[:_i], f"{HERE}/design_v9.py", "exec"))
from eng import orbit, _decor
PRE = os.environ.get("PRE_OUT", f"{HERE}/pre_v10")


def pick(sub, t0, t1, stem=None):
    return [o for o in M.objs if sub in str(o["name"]) and t0 <= o["t"] <= t1 and (stem is None or o["stem"] == stem)]


def place(sub, t0, t1, n=None, **kw):
    """3D fields for the objects named like `sub` starting between t0 and t1 (film s): el, bin_az, bin_width"""
    L = pick(sub, t0, t1); assert L and (n is None or len(L) == n), (sub, t0, t1, len(L))
    for o in L: o.update(kw)
    return L


def spin(dur, az0=0.0, w0=30.0, w1=150.0, sense=1.0, el=0.0, dist=2.5, step=0.1):
    """a turn that keeps speeding up (w0 -> w1 degrees a second over `dur`): the pull of the ring"""
    T = np.arange(0.0, dur + step, step); w = w0 + (w1 - w0) * (T / dur) ** 2
    az = az0 + sense * np.concatenate([[0.0], np.cumsum((w[1:] + w[:-1]) / 2 * step)])
    return [(float(t), float(a), dist, el) for t, a in zip(T, az)]


def drift(dur, az, el, dist, daz=15.0, del_=8.0):
    return [(0.0, az, dist, el), (dur, az + daz, dist, el + del_)]


# ============================================================================ 3D: ACT 1 (the dry world), all round
for o in pick("Wind 4", 6.5, 7.5):                                                  # the one low wind goes slowly round all act long (the rear the other way)
    d = len(o["clip"]) / SR; rear = "rear" in str(o["name"])
    o.update(bin_az=[(t, (180.0 if rear else 0.0) + (-1.0 if rear else 1.0) * 360.0 * t / (60.0 if rear else 45.0), 2.5, (-5.0 if rear else 5.0)) for t in np.arange(0.0, d + 0.5, 0.5)])
for o in pick("Wooden Cage Creaks", 21.0, 27.0): o.update(bin_az=25.0, el=15.0)       # the wooden frames by the dry boat
place("Rope Creaks", 22.8, 23.3, n=1, bin_az=-30.0, el=20.0)
for o in pick("Flag", 28.0, 34.5): o.update(bin_az=35.0, el=25.0)                    # the cloth on its pole, right of the house
for o in pick("Earring Jingling", 28.0, 35.0): o.update(bin_az=-10.0, el=20.0)       # the chimes at the door
_g = sorted([o for o in M.objs if 40.5 <= o["t"] <= 41.2 and o["stem"] == "FX"], key=lambda o: o["t"])   # a gust crosses the mud: from behind, past, away in front
for k, o in enumerate(_g): o.update(bin_az=[(0.0, -150.0 + 20 * k, 4.0, -10.0), (1.2, -60.0 + 20 * k, 2.5, 0.0), (2.4, 40.0 + 20 * k, 5.0, 5.0)])
place("Grass Hay", 47.3, 47.7, n=1, el=-25.0)
for nm in ("Impact Knock", "Glass Clink", "Water Drip", "the seed glows"): place(nm, 51.0, 53.6, el=-15.0)
for o in pick("Drop Object 2", 55.8, 56.2): o.update(el=-35.0)
for o in pick("Boots On Sand", 62.0, 65.7): o.update(el=-18.0)                        # their steps on the dry ground, walking away
place("the air is sucked back", 65.9, 66.1, n=1, bin_az=[(0.0, 180.0, 3.0, 0.0), (1.1, 0.0, 20.0, 5.0)])
_dg = sorted([o for o in M.objs if 67.2 <= o["t"] <= 67.3 and o["stem"] == "FX" and isinstance(o["az"], (list, tuple))], key=lambda o: str(o["name"]))
for k, o in enumerate(_dg):                                                         # dust and grit thrown past us, on both sides, to behind
    sg = 1.0 if k == 0 else -1.0
    o.update(bin_az=[(0.0, 10.0 * sg, 15.0, 10.0), (1.5, 90.0 * sg, 2.0, 15.0 if sg > 0 else -10.0), (3.4, 170.0 * sg, 10.0, 5.0)])
for nm in ("Flame Thrower (rocket)", "Jet Take-off (rocket)"):                      # the rocket climbs: up and to the right, as on the screen
    for o in pick(nm, 66.2, 66.5): o.update(bin_az=[(0.0, 5.0, 3.0, 0.0), (2.0, 10.0, 3.0, 12.0), (6.67, 25.0, 3.0, 45.0)])

# ============================================================================ 3D: ACT 2 (the crossing)
place("Paper Handle.M", 83.0, 84.0, el=-35.0)                                      # the photograph on the panel, below the eye
for nm in ("nav screen", "Dit Hit 1"): place(nm, 86.5, 88.5, el=-12.0)             # the screen on the dashboard
place("None", 88.0, 88.5, el=-12.0)
place("the globe glows", 89.0, 90.0, el=-20.0, bin_az=8.0)
for nm in ("Hand to Metal", "Latch 2", "Thud", "Switch 3"): place(nm, 94.0, 95.5, el=-30.0)   # the lever, down at his hand
# the ship passes the camera: from behind and above, over the head, away to the front right, toward the ring
place("the ship passes", 95.5, 96.0, n=1, bin_az=[(0.0, -160.0, 14.0, 25.0), (1.0, -120.0, 6.0, 45.0), (1.8, -40.0, 2.8, 70.0), (2.6, 10.0, 5.0, 25.0),
                                                   (4.5, 22.0, 16.0, 0.0), (8.4, 28.0, 40.0, -8.0)])
# the ring pulls: the air starts to go round, faster and faster, until it is sucked in
for o in pick("Wind 6", 97.0, 97.5):
    d = len(o["clip"]) / SR
    o.update(bin_az=spin(d, az0=(180.0 if "rear" in o["name"] else 0.0), w0=25.0, w1=170.0, sense=(-1.0 if "rear" in o["name"] else 1.0), el=(-5.0 if "rear" in o["name"] else 10.0)),
             bin_width=55.0)
place("sucked in", 102.5, 103.0, n=1, bin_az=[(0.0, 180.0, 2.0, 10.0), (1.37, 0.0, 10.0, 0.0)])
# the passage: the rush goes round the head (outside and behind the other way), the hull rattles all round, debris hits above
_d = 21.25
place("Wind 6 (passage rush)", 104.0, 104.3, n=1, bin_az=orbit(0.3, _d - 0.3, az0=0.0, period=3.5, sense=1.0, el=15.0, dist=2.5, ramp=1.2), bin_width=70.0)
place("Wind 6 (passage rush, rear)", 104.0, 104.3, n=1, bin_az=orbit(0.3, _d - 0.3, az0=180.0, period=5.0, sense=-1.0, el=-10.0, dist=2.5, ramp=1.2))
place("Jet In Flight 2 (passage)", 104.0, 104.3, n=1, el=-5.0)
_pr = pick("Wind 6 (passage rush)", 104.0, 104.3)[0]; _c = _pr["clip"]                 # full envelopment: a third layer of the rush, above, turning its own way
_up = (0.5 * (_decor(_c[:, 0], 11) + _decor(_c[:, 1], 12)) * db(-4.0)).astype(np.float32)
M.add(_up, _pr["t"], stem="FX", az=orbit(0.3, _d - 0.3, az0=90.0, period=4.7, sense=-1.0, el=45.0, dist=2.5, ramp=1.2), rv=None, name="passage rush above (bin)", only="bin")
place("Metal Cage Rattling", 104.0, 104.3, n=1, el=30.0)
place("Jeep Metal Rattle", 104.0, 104.3, n=1, el=-25.0)
place("Gun Metal Rattle", 104.0, 104.3, n=1, el=15.0)
place("Impact Metal Hit Reverb 04", 106.0, 106.5, n=1, bin_az=-70.0, el=40.0)       # debris on the hull: up left,
_mh = pick("Metal Hits And Bumps.M", 107.0, 107.8); assert len(_mh) == 2
_mh[0].update(bin_az=80.0, el=10.0); _mh[1].update(bin_az=-20.0, el=75.0)          # right, overhead
# out: the cabin, very still; the jolt from the seat, the belt at the hip, the globe in front and below
place("Impact Bump", 126.5, 127.0, n=1, el=-40.0)
place("Metal Hits And Bumps.M", 126.9, 127.0, n=1, bin_az=35.0, el=-15.0)
place("Seat Belt", 126.9, 127.1, n=1, bin_az=-20.0, el=-45.0, dist=0.5)
for nm in ("Glass Scrape", "Glass Break", "Glass Debris"): place(nm, 127.3, 128.0, bin_az=10.0, el=-25.0)
place("Liquid Drops FX 01", 128.3, 128.6, n=1, bin_az=[(0.0, 10.0, 0.6, -25.0), (2.3, 0.0, 0.7, 30.0)])   # the water leaves the globe, upward
# zero gravity: the drops float all round the head
_fl = sorted([o for o in M.objs if str(o["name"]) in ("Water Drip", "Water Drips Drops.M") and 129.0 <= o["t"] <= 133.0], key=lambda o: o["t"]); assert len(_fl) == 6, len(_fl)
for o, (a, e, d) in zip(_fl, ((-75.0, 35.0, 0.6), (115.0, 10.0, 0.6), (25.0, 60.0, 0.5), (-150.0, -15.0, 0.7), (70.0, -35.0, 0.6), (-30.0, 20.0, 0.5))):
    o.update(bin_az=drift(len(o["clip"]) / SR, a, e, d))
# the black hole: under the weight, a slow breath of air going round (bin only)
_bh = S("magic, drone, tension, spellbound, evanescence-002", 10.0, 18.0); _bh = bpf(_bh, 300.0, 4000.0)
_bh = fade(to_act(_bh, -41.0) * (np.sin(np.linspace(0, np.pi, len(_bh))) ** 1.2).astype(np.float32), 1.8, 2.2)
M.add(_bh, H["ACT2"] + 59.2, stem="FX", az=orbit(0.0, len(_bh) / SR, az0=-40.0, period=5.0, sense=1.0, el=0.0, dist=3.0, ramp=2.0), rv=-10.0, name="black hole: the air goes round (bin)", only="bin")
cue(H["ACT2"] + 59.2, "FX", "magic, drone, tension, spellbound, evanescence-002 (Sonniss)", "bin only: round the head under the black hole")
place("the seed has sprouted", 142.0, 142.6, n=1, bin_az=8.0, el=-20.0)
place("Hands On Metal Rail", 144.0, 144.6, n=1, el=-30.0)
place("engines up", 144.6, 145.0, n=1, bin_az=180.0, el=-20.0, dist=3.0)          # the engines are behind him
place("into the white", 144.6, 145.0, n=1, bin_az=[(0.0, 180.0, 2.5, -10.0), (1.9, 0.0, 2.5, 40.0)], el=10.0)   # the rush rises from behind into the white ahead

# ============================================================================ 3D: ACT 3 arrival (A1 - B2)
place("the ship, a point of light", 147.5, 148.2, n=1, bin_az=[(0.0, -15.0, 20.0, 25.0), (3.0, 20.0, 12.0, 20.0), (6.0, 40.0, 30.0, 12.0), (10.0, 45.0, 40.0, 8.0)])
place("Fire 1 (re-entry)", 153.4, 153.8, n=1, bin_az=[(t, 25.0 * math.sin(2 * math.pi * t / 1.7), 2.5, 10.0) for t in np.arange(0.0, 4.05, 0.05)])   # the ship shakes
place("Metal Cage Rattling", 153.4, 153.8, n=1, el=35.0)
place("Jeep Metal Rattle", 153.4, 153.8, n=1, el=-20.0)
place("Liquid Sloshing", 155.0, 156.5, n=2, el=-30.0)
place("Water Lake 1", 157.4, 157.8, n=2, el=-40.0, bin_width=70.0)                # the lagoon is under the low flight
place("Jet In Flight 2 (low flight)", 157.4, 157.8, n=1, el=5.0)
place("Turbine (low flight)", 157.4, 157.8, n=1, el=5.0)
place("Water Fountain (downwash spray)", 157.4, 157.8, n=1, el=-45.0, bin_width=80.0)
place("Thud", 163.0, 163.3, n=1, bin_az=160.0, el=-25.0, dist=6.0)               # the touchdown, off screen: behind, below
place("Jet Pack Power Down", 163.0, 163.2, n=1, bin_az=170.0, el=-10.0, dist=6.0)
place("Latch 3", 163.7, 163.9, n=1, el=-20.0)
for t0 in (163.7, 168.2): place("Leaves Bush Rustling", t0, t0 + 0.4, n=1, el=25.0, bin_width=100.0)   # the canopy round and above
place("the hatch opens on a world", 166.8, 167.1, n=1, bin_az=[(0.0, 0.0, 2.5, 0.0), (1.6, 0.0, 2.5, 35.0)])

# ============================================================================ 3D: ACT 3 from B3 (the living moon)
for o in pick("Leaves Bush Rustling", 168.6, 340.0): o.update(el=20.0, bin_width=100.0)   # the canopy round and above
for o in pick("FS Sm Gravel Grass Dirt", 173.0, 178.5): o.update(el=-15.0)
for nm in ("Drink 2", "the straw turns", "Water Drip"): place(nm, 178.5, 180.5, el=-12.0)
place("Water River 1 (waterfall)", 184.3, 184.7, n=1, el=20.0)                        # the falls come down in front of us
place("waterfall mist", 184.3, 184.7, n=1, el=40.0)
place("waterfall (rear)", 184.3, 184.7, n=1, el=10.0)
place("Water River 1 (waterfall)", 190.3, 190.7, n=1, el=20.0)                        # (B8: the falls behind the camera)
place("waterfall mist", 190.3, 190.7, n=1, el=40.0)
place("Drink 2", 190.6, 190.9, n=1, el=-12.0)
place("Water Light Splashing", 200.3, 200.6, n=1, el=45.0)                            # the seed breaks the surface above us
place("bubbles", 201.1, 201.5, n=1, bin_az=[(0.0, 0.0, 1.5, -30.0), (2.2, 0.0, 1.5, 50.0)])   # bubbles rise past us
place("Thud", 204.2, 204.6, n=1, el=-45.0)                                            # it settles on the bottom
place("it wakes", 204.5, 204.8, n=1, el=-30.0)
_lg = sorted(pick("the first lights", 210.0, 210.3) + [o for o in M.objs if 210.8 <= o["t"] <= 212.3 and o["stem"] == "FX" and str(o["name"]) == "None"], key=lambda o: o["t"])
for o, (a, e) in zip(_lg, ((-40.0, -10.0), (55.0, -15.0), (-120.0, -10.0), (160.0, -5.0))): o.update(bin_az=a, el=e)   # the first lights, all round us in the grass
place("Grasshopper FX 01", 212.5, 212.9, n=1, el=-10.0)
for o in pick("Water Drip", 213.0, 215.1): o.update(el=-15.0)
place("Thunder and Lightning 3", 215.0, 215.4, n=1, el=35.0)                          # thunder in the sky
for o in pick("Water Drips Drops.M", 215.6, 219.5): o.update(el=-20.0)
place("Thunder and Lightning 1", 220.2, 220.5, n=1, el=40.0)
for o in pick("Water Drips Drops.M", 221.5, 223.1): o.update(el=40.0)                 # drops from the hull above him
for o in pick("Cloth Movement", 237.4, 241.3): o.update(el=-10.0)
place("None", 244.9, 245.1, n=1, el=-10.0)                                            # the glow at night (the glow chord)
_au = sorted(pick("the aurora", 246.7, 247.0) + [o for o in M.objs if 249.0 <= o["t"] <= 253.4 and str(o["name"]) == "None" and o["dist"] == 30.0], key=lambda o: o["t"])
for o in _au:                                                                       # the aurora is overhead: each shimmer high, drifting
    a0 = float(o["az"]); d = len(o["clip"]) / SR; o.update(bin_az=[(0.0, a0, 30.0, 60.0), (d, a0 + 25.0, 30.0, 70.0)])
for nm in ("Camera 2", "Dit Hit 1"): place(nm, 261.3, 263.3, el=-12.0)              # the recorder in his hands
for o in pick("Wind 4", 269.4, 269.7):                                              # home: the dry wind again, turning
    d = len(o["clip"]) / SR; rear = "rear" in str(o["name"])
    o.update(bin_az=[(t, (180.0 if rear else 0.0) + (-1.0 if rear else 1.0) * 360.0 * t / 30.0, 2.5, 0.0) for t in np.arange(0.0, d + 0.5, 0.5)])
place("the lotus on his screen", 270.4, 270.7, n=1, el=-10.0)
place("day 1311", 287.2, 287.5, n=1, bin_az=[(0.0, 180.0, 2.5, 10.0), (2.7, 0.0, 2.5, 50.0)])   # something is coming: from behind, up
place("Turbine at half speed (mothership)", 289.9, 290.2, n=1, bin_az=[(0.0, 0.0, 3.0, 70.0), (10.0, 0.0, 3.0, 35.0)])   # the mothership comes down from above
place("displaced air (mothership)", 289.9, 290.2, n=1, bin_az=orbit(0.5, 9.5, az0=180.0, period=8.0, sense=1.0, el=35.0, dist=3.0, ramp=2.0))   # its air turns round above us
place("Clank 1", 295.7, 296.0, n=1, el=25.0)
for nm in ("Turbine (second lander)", "Jet (second lander)"):
    place(nm, 296.9, 297.2, n=1, bin_az=[(0.0, 19.0, 3.0, 45.0), (5.1, 19.0, 3.0, 8.0)])   # the second lander comes down
place("Thud", 301.8, 302.0, n=1, el=-10.0)
for o in pick("FS thick running grass", 307.0, 310.4): o.update(el=-18.0)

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
