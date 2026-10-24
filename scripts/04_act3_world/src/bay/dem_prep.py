"""Prepare the real terrain for 彼岸谷 (Act 3) from the ArcticDEM 2 m window of Saksun, Faroe Islands.
- heights are WGS84-ellipsoidal: the lagoon surface (lowest flat water) is taken as sea level 0
- buildings / walls / single trees (surface model) removed: sharp positive residuals over an 18 m median are flattened
- water bodies: flat + low cells; bathymetry synthesised from distance to shore (sandy shallows, deeper middle)
- flow accumulation (D8 on the cleaned surface, after pit filling) -> rivers / wet zones / waterfalls
Writes assets/dem/saksun_prep.npz: z (m, 2 m grid), water mask, depth, flow acc, slope; and work/bay/saksun_map.png.
Run with tools_venv/cv/bin/python."""
import numpy as np, cv2, json, heapq
R = "~/Movies/NAIWA_BEYOND"
a = np.load(f"{R}/assets/dem/saksun_2m.npy").astype(np.float32); info = json.load(open(f"{R}/assets/dem/saksun_2m.json"))
CELL = 2.0
# water level: the lagoon is the lowest large flat area
lo = np.percentile(a, 1.0)
gy, gx = np.gradient(a, CELL); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
flat_low = (a < lo + 1.0) & (slope < 2.0)
water_level = float(np.median(a[flat_low]))
z = a - water_level
print("water level %.2f (ellipsoid); z range %.1f..%.1f" % (water_level, z.min(), z.max()))
# remove buildings etc.: positive residual over a 9x9 (18 m) median, on gentle ground, small blobs
med = cv2.medianBlur(np.ascontiguousarray(z), 5)
med = cv2.medianBlur(med, 5)
res = z - med
bump = (res > 1.8) & (slope < 45)
n, lab, stats, _ = cv2.connectedComponentsWithStats(bump.astype(np.uint8), 8)
kill = np.zeros_like(bump)
for k in range(1, n):
    if stats[k, cv2.CC_STAT_AREA] < 400:                              # < 1600 m^2: houses, barns, walls
        kill |= lab == k
z = np.where(kill, med, z)
print("flattened", int(kill.sum()), "cells of buildings / small objects")
z = cv2.GaussianBlur(z, (3, 3), 0.6)                                 # soften road cuts and DSM speckle a little
# water bodies: low and flat
gy, gx = np.gradient(z, CELL); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
water = ((z < 0.6) & (slope < 4.0)).astype(np.uint8)
water = cv2.morphologyEx(water, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
n, lab, stats, _ = cv2.connectedComponentsWithStats(water, 8)
keep = np.zeros_like(water)
for k in range(1, n):
    if stats[k, cv2.CC_STAT_AREA] > 2000:
        keep[lab == k] = 1
# the DSM over water is striped by stereo-matching noise: grow the water bodies into connected low ground (< 2.5 m,
# not steep), close the gaps and fill the holes, so no noisy ridges stick out of the lagoon
low = ((z < 2.5) & (slope < 18)).astype(np.uint8)
grow = keep.copy()
for _ in range(25):
    grow = (cv2.dilate(grow, np.ones((3, 3), np.uint8)) & low) | keep
grow = cv2.morphologyEx(grow, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
ff = grow.copy(); hh, ww = ff.shape; mask = np.zeros((hh + 2, ww + 2), np.uint8)
cv2.floodFill(ff, mask, (0, 0), 2)
grow = np.where(ff == 0, 1, grow).astype(np.uint8)                   # holes inside the water bodies
water = grow.astype(bool) & (z < 2.5)
dist = cv2.distanceTransform(water.astype(np.uint8), cv2.DIST_L2, 5) * CELL          # metres to the shore
depth = np.where(water, 0.15 + 2.6 * (1 - np.exp(-dist / 35.0)) + 0.25 * np.sin(dist / 7.0), 0.0)
zb = np.where(water, -depth, np.maximum(z, 0.15))
print("water area %.0f m^2, max depth %.1f m" % (water.sum() * CELL * CELL, depth.max()))
# pit filling (priority flood) + D8 flow accumulation at 4 m
zs = cv2.resize(zb, (zb.shape[1] // 2, zb.shape[0] // 2), interpolation=cv2.INTER_AREA).astype(np.float64)
H, W = zs.shape; filled = zs.copy(); seen = np.zeros((H, W), bool); pq = []
for r in range(H):
    for c in (0, W - 1):
        heapq.heappush(pq, (filled[r, c], r, c)); seen[r, c] = True
for c in range(W):
    for r in (0, H - 1):
        if not seen[r, c]:
            heapq.heappush(pq, (filled[r, c], r, c)); seen[r, c] = True
NB = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
while pq:
    h, r, c = heapq.heappop(pq)
    for dr, dc in NB:
        rr, cc = r + dr, c + dc
        if 0 <= rr < H and 0 <= cc < W and not seen[rr, cc]:
            seen[rr, cc] = True
            filled[rr, cc] = max(filled[rr, cc], h + 1e-4)
            heapq.heappush(pq, (filled[rr, cc], rr, cc))
order = np.argsort(filled, axis=None)[::-1]; fl = filled.ravel(); acc = np.ones(H * W)
for idx in order:
    r, c = divmod(idx, W); h = fl[idx]; best = -1; bd = 0.0
    for dr, dc in NB:
        rr, cc = r + dr, c + dc
        if 0 <= rr < H and 0 <= cc < W:
            d = (h - fl[rr * W + cc]) / (1.4142 if dr and dc else 1.0)
            if d > bd:
                bd, best = d, rr * W + cc
    if best >= 0:
        acc[best] += acc[idx]
acc = cv2.resize(acc.reshape(H, W).astype(np.float32), (zb.shape[1], zb.shape[0]), interpolation=cv2.INTER_NEAREST) * 4.0   # in 4 m cells -> m^2/16..
gy, gx = np.gradient(zb, CELL); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
np.savez_compressed(f"{R}/assets/dem/saksun_prep.npz", z=zb.astype(np.float32), water=water, depth=depth.astype(np.float32),
                    acc=acc.astype(np.float32), slope=slope.astype(np.float32), cell=CELL, water_level=water_level)
# map
zs = cv2.resize(zb, (1000, 1000), interpolation=cv2.INTER_AREA); sl = cv2.resize(slope, (1000, 1000), interpolation=cv2.INTER_AREA)
ac = cv2.resize(cv2.dilate(acc, np.ones((3, 3), np.uint8)), (1000, 1000), interpolation=cv2.INTER_NEAREST)
gy, gx = np.gradient(zs, 4.0); L = np.array([-1.0, -1.0, 1.4]); L /= np.linalg.norm(L)
nrm = np.dstack([-gx, gy, np.ones_like(zs)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
sh = np.clip((nrm * L).sum(2), 0, 1); t = np.clip(zs / 500.0, 0, 1)[..., None]
col = ((1 - t) * np.array([0.25, 0.50, 0.30]) + t * np.array([0.55, 0.55, 0.52])) * (0.3 + 0.7 * sh[..., None])
col[sl > 38] = col[sl > 38] * 0.55 + np.array([0.12, 0.12, 0.40]) * 0.45
wm = cv2.resize(water.astype(np.uint8), (1000, 1000), interpolation=cv2.INTER_NEAREST).astype(bool)
col[wm] = np.array([0.50, 0.32, 0.08])
img = (np.clip(col, 0, 1) * 255).astype(np.uint8)
img[(np.log10(ac + 1) > 4.2) & ~wm] = (255, 230, 80)
for g in range(0, 1000, 125):
    cv2.line(img, (g, 0), (g, 999), (30, 30, 30), 1); cv2.line(img, (0, g), (999, g), (30, 30, 30), 1)
    cv2.putText(img, str(g * 4), (g + 2, 12), 0, 0.35, (255, 255, 255), 1); cv2.putText(img, str(g * 4), (2, g + 12), 0, 0.35, (255, 255, 255), 1)
cv2.imwrite(f"{R}/work/bay/saksun_map.png", img)
print("saved")
