"""Fields for 彼岸谷 from assets/dem/saksun_prep.npz (run with tools_venv/cv/bin/python):
- origin = river mouth (shore cell with the largest flow accumulation)
- channels: flow area above a threshold; the main river bed is carved 0.3-0.7 m below its banks (the 2 m surface model
  smooths small channels away), tributaries 0.15-0.35 m
- curv: multi-scale curvature (hollow > 0, ridge < 0), wet: soaked ground near water and channels (0..1), flowlog
- hero arrays at 2 m (x -700..700, y -500..900 m) and far arrays at 8 m over the whole window
-> assets/dem/valley_fields.npz, work/bay/valley.json"""
import numpy as np, cv2, json
R = "~/Movies/NAIWA_BEYOND"
d = np.load(f"{R}/assets/dem/saksun_prep.npz")
Z, WAT, ACC = d["z"].astype(np.float32), d["water"], d["acc"].astype(np.float32); CELL = float(d["cell"])
H, W = Z.shape
edge = (~WAT) & cv2.dilate(WAT.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
near = np.zeros_like(edge); near[994 - 70:994 + 70, 824 - 70:824 + 70] = True     # the main river into the upper lagoon
r0, c0 = np.unravel_index(np.argmax(np.where(edge & near, ACC, 0)), ACC.shape)
print("origin (river mouth) row %d col %d flow %.0f" % (r0, c0, ACC[r0, c0]))
flowlog = np.log10(ACC + 1.0).astype(np.float32)
# channels: main river (big flow) and tributaries
main = (flowlog > 4.3) & ~WAT
trib = (flowlog > 3.4) & ~WAT
def blur(m, k):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), k)
carve = 0.55 * np.clip(blur(main, 1.2) * 2.5, 0, 1) + 0.22 * np.clip(blur(trib & ~main, 0.9) * 2.5, 0, 1)
Zc = Z - carve
# curvature at 3 scales (smoothed Laplacian)
curv = np.zeros_like(Z)
for s, w in ((1.0, 0.5), (3.0, 0.3), (8.0, 0.2)):
    zs = cv2.GaussianBlur(Zc, (0, 0), s)
    lap = cv2.Laplacian(zs, cv2.CV_32F) / (CELL * CELL) * s * s
    curv += w * lap
wet = np.clip(blur(WAT | trib, 6.0) * 1.6 + blur(main, 2.0) * 1.2, 0, 1)
gy, gx = np.gradient(Zc, CELL); slope = np.degrees(np.arctan(np.hypot(gx, gy))).astype(np.float32)
depth = np.where(WAT, -Zc, 0.0).astype(np.float32)
# talus: scree aprons directly BELOW real rock faces (> 44 deg), on ground at or under the angle of repose (~38 deg)
Crk = (slope > 44.0) & ~WAT
Cb = blur(Crk, 9.0)                                                   # ~18 m reach
Zcl = blur(Crk * Zc, 9.0) / np.maximum(Cb, 1e-4)                     # mean height of the nearby rock
talus = (np.clip(Cb * 4.0, 0, 1) * np.clip((Zcl - Zc - 2.0) / 6.0, 0, 1) * np.clip((40.0 - slope) / 6.0, 0, 1)
         * np.clip((slope - 14.0) / 8.0, 0, 1)).astype(np.float32)


def window(x0, x1, y0, y1, step):
    """sub-grid in world metres -> arrays sampled every `step` cells (area-averaged)"""
    c_lo, c_hi = int(c0 + x0 / CELL), int(c0 + x1 / CELL); r_lo, r_hi = int(r0 - y1 / CELL), int(r0 - y0 / CELL)
    c_lo, r_lo = max(0, c_lo), max(0, r_lo); c_hi, r_hi = min(W, c_hi), min(H, r_hi)
    out = {}
    for k, a in (("z", Zc), ("slope", slope), ("flow", flowlog), ("curv", curv), ("wet", wet), ("depth", depth), ("water", WAT.astype(np.float32)), ("talus", talus)):
        sub = a[r_lo:r_hi, c_lo:c_hi]
        if step > 1:
            hh, ww = sub.shape[0] // step, sub.shape[1] // step
            sub = sub[:hh * step, :ww * step].reshape(hh, step, ww, step).mean((1, 3)) if k != "z" else cv2.resize(sub, (ww, hh), interpolation=cv2.INTER_AREA)
        out[k] = sub.astype(np.float32)
    xs = (np.arange(out["z"].shape[1]) * step + c_lo - c0) * CELL + (step - 1) * CELL / 2
    ys = (r0 - (np.arange(out["z"].shape[0]) * step + r_lo)) * CELL - (step - 1) * CELL / 2
    return out, xs.astype(np.float32), ys.astype(np.float32)


hero, hx, hy = window(-700, 700, -500, 900, 1)
far, fx, fy = window(-1e9, 1e9, -1e9, 1e9, 4)
np.savez_compressed(f"{R}/assets/dem/valley_fields.npz", **{f"h_{k}": v for k, v in hero.items()}, hx=hx, hy=hy,
                    **{f"f_{k}": v for k, v in far.items()}, fx=fx, fy=fy)
json.dump(dict(origin_rc=[int(r0), int(c0)], cell=CELL, hero=[-700, 700, -500, 900], water_level_ellipsoid=float(d["water_level"]),
               hero_shape=list(hero["z"].shape), far_shape=list(far["z"].shape)), open(f"{R}/work/bay/valley.json", "w"), indent=1)
print("talus > 0.3: %.1f%% of the hero zone" % (100 * float((hero["talus"] > 0.3).mean())))
print("hero", hero["z"].shape, "far", far["z"].shape, "z hero %.1f..%.1f" % (hero["z"].min(), hero["z"].max()))
