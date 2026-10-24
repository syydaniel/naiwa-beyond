"""Traces the real watercourses of the hero zone from assets/dem/valley_fields.npz (run with tools_venv/cv/bin/python):
  river: from the strongest inflow on the east edge, downstream along steepest descent (ties -> larger flow) to the lagoon;
  creek: upstream from the pond bend (254,156) along the largest-flow uphill neighbour until flow < 2.6, then
         downstream from there to the river (passes the pond terrace and falls ~20 m off the terrace edge).
Polylines are smoothed and resampled every 1 m with bed z, flow, local slope -> work/bay/streams.json"""
import numpy as np, json, math
R = "~/Movies/NAIWA_BEYOND"
F = np.load(f"{R}/assets/dem/valley_fields.npz")
hx, hy, Z, FL, W = F["hx"], F["hy"], F["h_z"], F["h_flow"], F["h_water"] > 0.5
H, Wd = Z.shape
def rc(x, y): return int(round((y - hy[0]) / (hy[1] - hy[0]))), int(round((x - hx[0]) / (hx[1] - hx[0])))
def xy(r, c): return float(hx[c]), float(hy[r])
NB = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def down(r, c, maxn=4000):
    """follow the D8 network: the next cell downstream is the neighbour with the largest accumulation above ours"""
    path = [(r, c)]; seen = {(r, c)}
    for _ in range(maxn):
        if W[r, c]:
            break
        cands = [(FL[r + dr, c + dc], r + dr, c + dc) for dr, dc in NB
                 if 0 <= r + dr < H and 0 <= c + dc < Wd and (r + dr, c + dc) not in seen and FL[r + dr, c + dc] >= FL[r, c] - 1e-4]
        if not cands:
            break
        f, r, c = max(cands); path.append((r, c)); seen.add((r, c))
    return path


def up(r, c, fmin=2.6, maxn=2000):
    path = [(r, c)]; seen = {(r, c)}
    for _ in range(maxn):
        cands = [(FL[r + dr, c + dc], r + dr, c + dc) for dr, dc in NB
                 if 0 <= r + dr < H and 0 <= c + dc < Wd and (r + dr, c + dc) not in seen and Z[r + dr, c + dc] >= Z[r, c] - 0.05 and FL[r + dr, c + dc] <= FL[r, c] + 1e-3]
        if not cands:
            break
        f, r, c = max(cands)
        if f < fmin:
            break
        path.append((r, c)); seen.add((r, c))
    return path[::-1]


def finish(cells, name, wmin, wmax):
    pts = np.array([xy(r, c) for r, c in cells]); zz = np.array([Z[r, c] for r, c in cells]); ff = np.array([FL[r, c] for r, c in cells])
    k = 5; ker = np.ones(k) / k                                         # smooth the 8-connected zigzag
    if len(pts) > k:
        pts = np.stack([np.convolve(np.pad(pts[:, i], k // 2, mode='edge'), ker, 'valid') for i in (0, 1)], 1)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    s = np.arange(0, d[-1], 1.0)
    X = np.interp(s, d, pts[:, 0]); Y = np.interp(s, d, pts[:, 1]); ZB = np.interp(s, d, zz); FF = np.interp(s, d, ff)
    ZB = np.minimum.accumulate(ZB)                                       # water never flows uphill
    slope = np.degrees(np.arctan(np.maximum(0, -np.gradient(ZB, s))))
    wid = np.clip(wmin + (wmax - wmin) * (FF - FF.min()) / max(FF.max() - FF.min(), 1e-6), wmin, wmax)
    return dict(name=name, x=X.round(2).tolist(), y=Y.round(2).tolist(), zbed=ZB.round(3).tolist(), flow=FF.round(2).tolist(),
                slope=slope.round(1).tolist(), width=wid.round(2).tolist(), length=float(s[-1]))


# river: strongest inflow along the east edge
col = Wd - 3; r_in = int(np.argmax(FL[:, col])); river = down(r_in, col)
# creek: from the pond bend up to its source, then down to the river
r0, c0 = rc(254, 156); src = up(r0, c0); creek = src + down(r0, c0)[1:]
out = [finish(river, "river", 3.0, 7.0), finish(creek, "creek", 0.7, 1.6)]
for s in out:
    i_fall = int(np.argmax(s["slope"])) if s["slope"] else 0
    print(s["name"], "length %.0f m" % s["length"], "start", (s["x"][0], s["y"][0], s["zbed"][0]), "end", (s["x"][-1], s["y"][-1], s["zbed"][-1]),
          "steepest %.0f deg at" % max(s["slope"]), (s["x"][i_fall], s["y"][i_fall], s["zbed"][i_fall]))
json.dump(out, open(f"{R}/work/bay/streams.json", "w"))
