"""dense lapse calibration -> work/bay/look3/lapse_curve.json {sid: {key, h: [story hours], off: [EV offsets]}}: per frame the offset
that brings the display mean to its target (day 0.40 .. night 0.115 by bay_night), interpolated in the -2 .. +6 EV saves, then a
light smoothing (3-point) so the ramp has no kinks from probe noise"""
import glob, os, math, json, re, numpy as np
from PIL import Image
R = "~/Movies/NAIWA_BEYOND"; g = {}; exec(open(f"{R}/src/bay/shots_v2.py").read(), g); SH = {s["id"]: s for s in g["SHOTS"]}
src = open(f"{R}/src/bay/look_v3.py").read(); L = {}
for name in ("MODES3", "NIGHT_COL3", "LOOK3_VIEW", "SKYCAM3", "MOON_COL3"):          # the same key as look_v3._lapse_key3
    m = re.search(rf"^{name} = (.*?)(?=\n[A-Z_0-9]+ = |\n#|\nLOOK3 = |\ndef )", src, re.S | re.M); L[name] = eval(m.group(1).split("  #")[0] if name != "MODES3" else m.group(1))
import hashlib
KEY = hashlib.md5(json.dumps([L["MODES3"]["lapse"], L["NIGHT_COL3"], L["LOOK3_VIEW"], L["SKYCAM3"], L["MOON_COL3"]], sort_keys=True).encode()).hexdigest()[:10]
LAT, DEC = 35.0, -8.0
def el_of(h):
    phi, dl, H = math.radians(LAT), math.radians(DEC), math.radians(15.0 * (h - 12.0))
    return math.degrees(math.asin(math.sin(phi) * math.sin(dl) + math.cos(phi) * math.cos(dl) * math.cos(H)))
def mean(p):
    a = np.asarray(Image.open(p).convert("RGB")).astype(np.float32) / 255; return float((0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]).mean())
DAYT, NIGHTT = 0.40, 0.115; out = {}
for sid in ("G1", "E1", "C3"):
    s = SH[sid]; n = int(round(s["dur"] * 24)); H, O = [], []
    for p in sorted(glob.glob(f"{R}/work/bay/look3/cal2/{sid}/f????.png")):
        f = int(os.path.basename(p)[1:5]); h = s["tod"] + (s["tod2"] - s["tod"]) * (f - 1) / max(n - 1, 1)
        el = el_of(h % 24.0); night = max(0.0, min(1.0, (2.0 - el) / 10.0)); tgt = DAYT * (1 - night) + NIGHTT * night
        pts = [(0.0, mean(p))] + [(float(o), mean(p.replace(".png", f"_Punchy{o}.png"))) for o in (-2, -1, 1, 2, 3, 4, 5, 6) if os.path.exists(p.replace(".png", f"_Punchy{o}.png"))]
        pts.sort(); xs = [a for a, b in pts]; ys = list(np.maximum.accumulate([b for a, b in pts]))
        off = float(np.interp(tgt, ys, xs)); H.append(h); O.append(off)
        print(sid, "f", f, "h %.2f el %.1f night %.2f mean@0 %.3f target %.3f -> %.2f" % (h % 24, el, night, pts[xs.index(0.0)][1], tgt, off))
    O = np.array(O); Os = O.copy(); Os[1:-1] = 0.25 * O[:-2] + 0.5 * O[1:-1] + 0.25 * O[2:]
    out[sid] = dict(key=KEY, h=[round(x, 4) for x in H], off=[round(float(x), 3) for x in Os], raw=[round(float(x), 3) for x in O])
    d = np.abs(np.diff(Os)); print(sid, "points", len(H), "offset range", round(float(Os.min()), 2), round(float(Os.max()), 2), "largest step between samples", round(float(d.max()), 2))
json.dump(out, open(f"{R}/work/bay/look3/lapse_curve.json", "w"), indent=1); print("key", KEY)
