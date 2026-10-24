"""Skin weights for Naiwa, fixed-length rig (no stretch).

usage: python3 weights.py mesh_export.npz rig_geo.json out_weights.npz

Torso / legs / hands use a procedural split (height bands, position along the limb paths, SDF part fields).
At the shoulder a harmonic "armness" field A (0 = torso, 1 = arm) is solved on the mesh graph between
fixed torso and fixed arm regions, so the blend follows the surface instead of a straight
cut. A is split into torso / shoulder_deform (half rotation helper) / upper_arm so the
skin between body and arm turns on an arc (with DQS) instead of collapsing on a chord.
"""
import sys, json
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

src, geo_path, out_path = sys.argv[1:4]
d = np.load(src)
p, edges = d["co"], d["edges"]
dT, dA, dL = (d[k].astype(float) for k in ("dT", "dA", "dL"))
G = json.load(open(geo_path))
nv = len(p)
bh = {n: h for n, h in zip(d["bnames"], d["bh"])}
bt = {n: t for n, t in zip(d["bnames"], d["bt"])}


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def seg_param(pts, P0):
    best_d = np.full(len(pts), np.inf); best_s = np.zeros(len(pts))
    for i in range(len(P0) - 1):
        a, b = np.array(P0[i]), np.array(P0[i + 1])
        ab = b - a
        t = np.clip(((pts - a) @ ab) / (ab @ ab), 0, 1)
        dd = np.linalg.norm(pts - (a + t[:, None] * ab), axis=1)
        m = dd < best_d
        best_d[m], best_s[m] = dd[m], i + t[m]
    return best_s, best_d


# ------------------------------------------------------------------ graph Laplacian (uniform)
i, j = edges[:, 0], edges[:, 1]
Adj = sp.coo_matrix((np.ones(len(i) * 2), (np.r_[i, j], np.r_[j, i])), shape=(nv, nv)).tocsr()
deg = np.asarray(Adj.sum(1)).ravel()
Lap = sp.diags(deg) - Adj


def harmonic(fixed_mask, fixed_val):
    free = ~fixed_mask
    x = np.zeros(nv); x[fixed_mask] = fixed_val[fixed_mask]
    Lff = Lap[free][:, free]
    rhs = -Lap[free][:, fixed_mask] @ x[fixed_mask]
    x[free] = spla.spsolve(Lff.tocsc(), rhs)
    return np.clip(x, 0, 1)


def smooth(x, n=3):
    for _ in range(n):
        x = 0.5 * x + 0.5 * (Adj @ x) / np.maximum(deg, 1)
    return x


# ------------------------------------------------------------------ family membership
eA = np.exp(np.clip(-(dA - dT) / 1.0, -50, 50))
eL = np.exp(np.clip(-(dL - dT) / 2.5, -50, 50))
mA = eA / (1 + eA + eL)          # arm-ness of the surface itself (sharp)
mL = eL / (1 + eA + eL)

W = {}


def put(name, w):
    W[name] = W.get(name, 0) + w


z = p[:, 2]
J0 = bh["upper_arm.L"]            # shoulder joint (left)
E0 = bh["forearm.L"]              # elbow
a_up = (E0 - J0) / np.linalg.norm(E0 - J0)
# "up-out" direction perpendicular to the upper arm in the frontal plane: +1 on top of the shoulder, -1 in the armpit
n_top = np.array([-a_up[2], 0.0, a_up[0]]); n_top /= np.linalg.norm(n_top)

A_fix = np.zeros(nv, bool); A_val = np.zeros(nv)
arm_split = {}
for s, sg in (("L", 1), ("R", -1)):
    side = (p[:, 0] * sg) > 0
    q = p * np.array([sg, 1, 1])
    rel = q - J0
    t_ax = rel @ a_up                                   # mm along the upper arm from the joint
    radial = rel - np.outer(t_ax, a_up)
    rn = np.linalg.norm(radial, axis=1) + 1e-9
    c = (radial @ n_top) / rn                           # +1 top, -1 armpit
    dist_J = np.linalg.norm(rel, axis=1)
    path = G["arm"]
    spar, _ = seg_param(q, path)
    # fixed arm: real arm surface 9 mm or more past the joint (mid upper arm and beyond)
    up = sstep(-0.6, 0.6, c)                            # 1 on top of the shoulder, 0 in the armpit
    arm_core = side & (mA > 0.5) & (t_ax > 9.0 + 5.0 * (1 - up))
    # fixed torso: torso surface away from the arm (wide margin on the top of the shoulder, tight in the armpit)
    margin = 6.0 + 6.0 * sstep(-0.5, 0.6, c)
    torso_far = side & (mA < 0.5) & ((dA - dT) > margin)
    torso_far |= side & (dist_J > 34.0)
    torso_far |= side & (mL > 0.5)
    torso_far |= side & (z > 152)
    A_fix |= arm_core | torso_far
    A_val[arm_core] = 1.0
    A_val[torso_far & ~arm_core] = 0.0
    # split inside the arm (shares sum to 1): upper arm / forearm / hand / fingers
    wrist, u = np.array(path[-1]), np.array(G["u"])
    beyond = (q - wrist) @ u
    w_hand = sstep(-2.5, 2.0, beyond)
    w_fa = sstep(1.72, 2.28, spar) * sstep(14.0, 18.0, t_ax) * (1 - w_hand)   # armpit sits under the elbow: no forearm there
    fing = np.zeros((len(G["digits"]), nv)); fd = np.full((len(G["digits"]), nv), np.inf)
    for k, (nm, a, b, r) in enumerate(G["digits"]):
        a, b = np.array(a), np.array(b)
        ab = b - a
        tt = ((q - a) @ ab) / (ab @ ab)
        fd[k] = np.linalg.norm(q - (a + np.clip(tt, 0, 1)[:, None] * ab), axis=1)
        fing[k] = sstep(-0.05, 0.3, tt)
    nearest = np.argmin(fd, 0)
    rmin = np.array([g[3] for g in G["digits"]])[nearest]
    close = sstep(rmin + 3.0, rmin + 1.0, fd.min(0))
    fw = np.zeros_like(fing)
    fw[nearest, np.arange(nv)] = fing[nearest, np.arange(nv)] * close
    fsum = fw.sum(0)
    arm_split[s] = dict(side=side, ua=(1 - w_fa - w_hand).clip(0, 1), fa=w_fa, hand=w_hand * (1 - fsum),
                        fingers=[(G["digits"][k][0], w_hand * fw[k]) for k in range(len(G["digits"]))],
                        dist_J=dist_J, q=q)
# everything that is not near either shoulder and not arm is torso (A = 0)
near_any = np.zeros(nv, bool)
for s in arm_split:
    near_any |= arm_split[s]["side"] & ((arm_split[s]["dist_J"] < 34) | (mA > 0.5))
A_fix |= ~near_any
A = harmonic(A_fix, A_val)
A = np.where(A_fix, A_val, smooth(A, 2))

# rotation share: torso 0, helper 0.5, upper arm 1  ->  effective rotation fraction == A
w_arm = np.clip(2 * A - 1, 0, 1)
w_help = 1 - np.abs(2 * A - 1)
w_tor = np.clip(1 - 2 * A, 0, 1)
w_help[A < 1e-4] = 0
w_tor[A < 1e-4] = 1

# torso bones: head / spine / hips by height; the clavicle (shoulder.X) owns the torso share around the joint
w_head = sstep(122, 142, z)
w_hips = 1 - sstep(64, 92, z)
w_spine = np.clip(1 - w_head - w_hips, 0, 1)
torso_share = w_tor * (1 - mL)
for s, sg in (("L", 1), ("R", -1)):
    S = arm_split[s]
    side = S["side"]
    clav = side * (1 - sstep(16.0, 30.0, S["dist_J"])) * (z > 100) * 0.6
    put(f"shoulder.{s}", torso_share * clav)
    put(f"shoulder_deform.{s}", w_help * side)
    put(f"upper_arm.{s}", w_arm * side * S["ua"])
    put(f"forearm.{s}", w_arm * side * S["fa"])
    put(f"hand.{s}", w_arm * side * S["hand"])
    for nm, w in S["fingers"]:
        put(f"f_{nm}.{s}", w_arm * side * w)
    S["clav"] = clav
clav_all = sum(arm_split[s]["clav"] for s in arm_split)
rest_t = torso_share * (1 - clav_all)
put("head", rest_t * w_head); put("spine", rest_t * w_spine); put("hips", rest_t * w_hips)

# legs: thigh | shin | foot | toe ; top of the thigh shares with the hips
for s, sg in (("L", 1), ("R", -1)):
    side = (p[:, 0] * sg) > 0
    q = p * np.array([sg, 1, 1])
    wl = w_tor * mL * side
    hip, knee, ank, ball, fwd = (np.array(G[k]) for k in ("hip", "knee", "ankle", "ball", "fwd"))
    w_foot_zone = 1 - sstep(12.0, 17.0, z)
    w_toe = sstep(-3.0, 3.0, (q - ball) @ fwd) * w_foot_zone
    w_foot = w_foot_zone - w_toe
    w_shin = (1 - w_foot_zone) * (1 - sstep(24.0, 31.0, z))
    w_thigh_all = (1 - w_foot_zone) * sstep(24.0, 31.0, z)
    w_hipshare = sstep(38.0, 50.0, z)
    put(f"toe.{s}", wl * w_toe); put(f"foot.{s}", wl * w_foot); put(f"shin.{s}", wl * w_shin)
    put(f"thigh.{s}", wl * w_thigh_all * (1 - w_hipshare)); put("hips", wl * w_thigh_all * w_hipshare)

# ------------------------------------------------------------------ normalise, smooth the shoulder zone, clean, limit 4
names = sorted(W)
M = np.stack([np.asarray(W[n], float) for n in names])
M /= np.maximum(M.sum(0), 1e-9)
zone = np.zeros(nv, bool)
for s_ in arm_split:
    zone |= arm_split[s_]["side"] & (arm_split[s_]["dist_J"] < 30) & (mL < 0.5)
for _ in range(6):
    avg = (Adj @ M.T).T / np.maximum(deg, 1)
    M[:, zone] = 0.5 * M[:, zone] + 0.5 * avg[:, zone]
M /= np.maximum(M.sum(0), 1e-9)
M[M < 0.01] = 0
order = np.argsort(-M, 0)
keep = np.zeros_like(M, bool)
for k in range(4):
    keep[order[k], np.arange(nv)] = True
M *= keep
M /= np.maximum(M.sum(0), 1e-9)
nz = (M > 0).sum(0)
print("groups", len(names), "| influences/vertex max", nz.max(), "mean", round(nz.mean(), 2), "| sum min", M.sum(0).min().round(4))
ua = M[names.index("upper_arm.L")]
chest = (np.abs(p[:, 0]) < 22) & (z < 118)
print("upper_arm.L on chest/belly (|x|<22, z<118): max", ua[chest].max().round(4))
neck = (np.abs(p[:, 0]) < 15) & (z > 125)
print("upper_arm.L on neck/head centre: max", ua[neck].max().round(4))
for nm in ("shoulder.L", "shoulder_deform.L", "upper_arm.L"):
    w = M[names.index(nm)]
    print(f"{nm:18s} verts>0.01: {(w > 0).sum():5d}")
# profile along the shoulder root (top line, left side): torso vs upper arm share
S = arm_split["L"]
for tt in (-6, -3, 0, 3, 6, 9, 12):
    m = S["side"] & (np.abs(((S["q"] - J0) @ a_up) - tt) < 1.0) & (((S["q"] - J0) - np.outer((S["q"] - J0) @ a_up, a_up)) @ n_top > 4)
    if m.sum():
        tor = sum(M[names.index(n)][m] for n in ("spine", "head", "hips", "shoulder.L")).mean()
        print(f"  top line t={tt:+3d}mm  torso {tor:.2f}  helper {M[names.index('shoulder_deform.L')][m].mean():.2f}  upper_arm {M[names.index('upper_arm.L')][m].mean():.2f}")
np.savez(out_path, names=np.array(names), M=M.astype(np.float32), A=A.astype(np.float32))
print("wrote", out_path)
