"""Naiwa (yellow mascot) signed-distance model.

All units mm. X = character's left (+), Y = back (+) / front (-), Z = up, ground z=0.
Torso comes from measured front/side profiles of the model sheet (occupancy -> EDT),
limbs and details are analytic SDF primitives blended with smooth-min.
"""
import json
import numpy as np
from scipy import ndimage
from scipy.interpolate import PchipInterpolator

import os
PRESET = os.environ.get("NAIWA_PRESET", "A")   # A = sheet tables (110/120), B = slimmer, embedded eyes, C = B + slim lower body
VOX = 0.5
# depth stretch: side view drawing reads ~101 mm deep, sheet tables say 120 mm
SY = {"A": 1.20, "B": 1.07, "C": 0.72}[PRESET]
LO = np.array([-98.0, -66.0, -3.0])
HI = np.array([98.0, 66.0, 183.0])
# rest pose of the arms for meshing: raise (deg) about the shoulder joint so the inner arm surface and the armpit
# exist as real geometry (the rig lowers them back to the design pose by default)
ARM_RAISE = float(os.environ.get("NAIWA_ARM_RAISE", "0"))
SMOOTH_Z = os.environ.get("NAIWA_SMOOTH_Z") == "1"
if ARM_RAISE:
    LO[0], HI[0] = -110.0, 110.0


def _raise(v, origin=None):
    """rotate a left-side point (or direction if origin is None) about -Y by ARM_RAISE"""
    a = np.radians(ARM_RAISE); c, s = np.cos(a), np.sin(a)
    o = np.zeros(3) if origin is None else np.asarray(origin, float)
    x, y, z = np.asarray(v, float) - o
    return o + np.array([x * c - z * s, y, x * s + z * c])

# ---------------------------------------------------------------- torso profile
# z, half-width a, front y (neg), back y   (image mm, y scaled by SY below)
PROFILE = np.array([
    [180.0, 0.0, -8.5, -8.5],
    [179.6, 4.8, -12.6, -4.0],
    [179.0, 7.0, -15.0, -2.0],
    [178.0, 9.5, -18.0, 0.5],
    [176.0, 13.0, -21.5, 5.0],
    [174.0, 15.8, -24.5, 8.6],
    [172.0, 18.0, -27.0, 11.0],
    [170.0, 19.8, -28.8, 12.8],
    [167.0, 21.5, -30.3, 14.8],
    [164.0, 22.8, -32.4, 16.8],
    [160.0, 23.8, -32.9, 18.6],
    [156.0, 24.6, -32.6, 20.4],
    [152.0, 25.3, -31.8, 22.2],
    [148.0, 26.2, -30.3, 24.2],
    [144.0, 27.2, -28.0, 26.0],
    [140.0, 28.5, -26.8, 28.0],
    [135.0, 30.3, -26.0, 30.4],
    [130.0, 32.3, -25.2, 32.7],
    [125.0, 34.5, -26.6, 35.0],
    [120.0, 36.8, -29.0, 37.3],
    [115.0, 38.8, -31.2, 39.3],
    [110.0, 40.8, -34.2, 41.3],
    [105.0, 42.5, -38.5, 43.2],
    [100.0, 44.0, -41.5, 45.0],
    [95.0, 45.2, -44.0, 46.8],
    [90.0, 46.2, -46.0, 48.2],
    [85.0, 46.8, -47.5, 49.3],
    [80.0, 47.2, -47.8, 50.8],
    [75.0, 47.3, -48.0, 51.2],
    [70.0, 47.1, -47.8, 51.0],
    [65.0, 46.8, -47.0, 50.3],
    [60.0, 46.3, -45.6, 48.8],
    [55.0, 45.3, -43.5, 46.0],
    [50.0, 43.4, -40.5, 42.0],
    [45.0, 40.3, -36.0, 36.5],
    [41.0, 36.5, -30.5, 30.0],
    [38.0, 32.5, -25.5, 24.0],
    [35.0, 27.0, -19.5, 15.5],
    [32.5, 20.0, -13.0, 9.0],
    [31.0, 12.0, -8.0, 4.0],
    [30.2, 0.0, -2.0, -2.0],
])

P = dict(
    # front-half superellipse exponent: pointy head (top view is a teardrop), round belly
    pF_head=1.5, pF_body=2.0, pF_z=(112.0, 138.0), pB=2.05,
    snout=dict(c=(0.0, -30.0 * SY / 1.1, 156.0), r=(11.5, 11.0, 7.5), k=6.0),
    lip=dict(c=(0.0, -38.3 * SY / 1.1, 155.4), r=(8.5, 4.2, 2.5), k=2.6),
    # eye: target (x, z) on head surface, gaze dir, eyeball radius, protrusion above base surface
    eye=dict(T=(11.4, 163.0), g=(0.32, -0.87, 0.40), R=8.0, h=3.2, lid_off=3.2, lid_R=10.45,
             lid_k=3.2, sock_k=0.35, sock_gap=0.06),
    # A-pose arm (model sheet, zoomed view): thick straight tube whose upper edge continues the head/body outline
    # (sloped shoulder), ~39 deg from vertical, clear armpit gap. (x, y, z, radius) root->shoulder->elbow->wrist
    arm=dict(pts=[(20.0, 3.0, 133.0, 11.5), (36.0, 3.0, 122.0, 10.6), (51.0, 0.0, 103.0, 9.2),
                  (65.0, -6.0, 85.0, 7.8)]),
    arm_k=(9.0, 1.2), arm_k_d=(6.0, 18.0),
    # relaxed hand: palm faces the body, thumb forward, fingers gently curled inward
    hand=dict(off=6.5, palm=(7.5, 11.5, 5.6),
              fingers=[(10.5, 8.0, 3.2, 8.0), (3.5, 9.0, 3.4, 2.5), (-3.5, 8.6, 3.4, -2.5),
                       (-10.5, 7.2, 3.1, -8.0)],
              thumb=(0.75, -1.0, 7.5, 3.6, 50.0), curl=3.6, k_f=1.3, k_w=3.2),
    leg=dict(a=(22.5, 8.0, 38.0), ra=15.5, b=(23.2, 6.0, 12.5), rb=7.6, k=5.0, depth=1.18),
    foot=dict(c=(23.5, -3.0, 3.8), r=(20.0, 10.8, 7.5), yaw=12.0, k=3.0,
              toes=[(-6.2, -10, 12.0, 4.6), (0.0, 0, 13.0, 4.8), (6.2, 10, 12.0, 4.6)],
              toe_base=15.0, toe_z=(4.6, 4.2), k_t=1.4),
    floor_k=0.8,
)


def pchip(zs, vs):
    order = np.argsort(zs)
    return PchipInterpolator(zs[order], vs[order], extrapolate=True)


SX = dict(body=1.16, head=1.03, z=(112.0, 150.0))  # width: A-pose sheets give body width 110 mm
SYZ = dict(body=1.0, head=1.0, z=(125.0, 150.0))  # extra depth factor for the head region

LOOK = dict(mouth=dict(ZM=155.2, HALF=9.0, droop=1.8, rc=1.0, sink=0.55, smile=4.2),
            eye_stops=[(0.0, "EFE8D6"), (0.50, "EFE8D6"), (0.585, "3E6B30"), (0.655, "3E6B30"), (0.672, "7CC264"),
                       (0.84, "8FCC78"), (0.856, "1F2B1F"), (1.0, "1F2B1F")],
            belly=dict(cz=83.0, az=36.0, phi_bot=44.0, phi_top=37.0, asym=0.0, wobble=0.0),
            skin=dict(coat=0.12, spec=0.4))

if PRESET in ("B", "C"):
    # presets B / C: body 94-98 wide / 103-108 deep, head 43-46, no neck, longer tapered legs
    SX.update(body=1.015, head=1.07)        # head ~51 mm wide at eye level (sheet 74 x 0.73)
    SYZ.update(head=0.90)                   # head ~50 mm deep at eye level (sheet 68 x 0.73) -> round dome
    P.update(pF_head=1.9)                   # top view of the head is round, beak sticks out in front
    zz = PROFILE[:, 0]
    _t = np.clip((zz - 30.0) / 70.0, 0, 1)
    PROFILE[:, 0] = zz + 14.0 * (1 - _t * _t * (3 - 2 * _t))   # underside 30 -> 44 mm, C1-smooth (no crease)
    for zk, yf in ((144.0, -29.2), (140.0, -28.6), (135.0, -28.4), (130.0, -28.8), (125.0, -29.8), (120.0, -31.0)):
        PROFILE[PROFILE[:, 0] == zk, 2] = yf       # fill the throat so head-front flows into the chest
    if SMOOTH_Z:
        PROFILE[PROFILE[:, 0] == 115.0, 2] = -31.8  # with only the 120 fill, 115->120 is flat: a concave crease (chest band)
    P["snout"] = dict(c=(0.0, -27.0, 155.5), r=(11.0, 9.0, 7.0), k=6.0)
    if PRESET == "C":
        # lower-body sheet: slim droplet ~76 wide x ~72 deep, legs ~29 % of height, head kept as in B
        SX.update(body=0.80)
        SYZ.update(head=0.963 / SY)
        _t2 = np.clip((PROFILE[:, 0] - 44.0) / 56.0, 0, 1)
        PROFILE[:, 0] = PROFILE[:, 0] + 6.0 * (1 - _t2 * _t2 * (3 - 2 * _t2)) * (PROFILE[:, 0] < 100)
    P["lip"] = dict(c=(0.0, -32.8, 154.0), r=(8.5, 4.0, 2.4), k=2.4)      # wedge beak, fuller lower lip
    # eyes: 10.8 mm ball, 2.1 mm proud, turned ~15 deg outward, no lid bump
    # eye (sheet: ball 14, visible 12, protrude 2.5, embed 4.5, outward 15 deg, spacing 38) x 0.73
    P["eye"] = dict(T=(17.0, 162.0), g=(0.26, -0.93, 0.26), R=5.4, h=2.1, lid_off=4.0, lid_R=1.0,
                    lid_k=0.5, sock_k=0.8, sock_gap=0.05)
    # arms: shoulder root 20, elbow 16, wrist 11.5 mm; ~37 deg abduction, ~12 deg elbow bend
    P["arm"] = dict(pts=[(18.0, 3.0, 131.0, 11.0), (33.0, 3.0, 121.0, 10.0), (46.0, 0.5, 103.5, 8.0),
                         (57.5, -8.0, 86.5, 5.9)])
    # hand: short thumb + 3 plump fingers (13/14/12 long, ~6 dia), palm ~23 wide, hand ~27 long
    P["hand"] = dict(off=5.5, palm=(7.0, 10.0, 6.0),
                     fingers=[(7.0, 13.0, 3.0, 9.0), (0.0, 14.0, 3.1, 0.0), (-7.0, 12.0, 3.0, -9.0)],
                     thumb=(0.85, -1.5, 10.5, 3.2, 55.0), curl=3.0, k_f=1.4, k_w=3.0)
    P["leg"] = dict(a=(20.5, 7.0, 51.0), ra=12.5, b=(21.0, 4.5, 11.0), rb=6.0, k=5.0, depth=1.12)
    # foot ~42 x 26 x 10 mm, three blunt toes grown out of a flat sole (middle toe longest)
    P["foot"] = dict(c=(21.5, -4.0, 3.6), r=(14.5, 11.0, 5.4), yaw=12.0, k=3.0,
                     toes=[(-5.6, -9, 10.0, 4.0), (0.0, 0, 11.8, 4.3), (5.6, 9, 10.0, 4.0)],
                     toe_base=10.5, toe_z=(4.2, 3.8), k_t=2.2)
    LOOK = dict(mouth=dict(ZM=154.4, HALF=8.8, droop=0.9, rc=1.05, sink=0.55, smile=3.0),
                eye_stops=[(0.0, "3B6A2C"), (0.46, "3B6A2C"), (0.54, "86C568"), (0.83, "9CD27F"),
                           (0.862, "1A1A1A"), (1.0, "1A1A1A")],
                palette=dict(yellow="F4B400", iris="86C568", pupil="1A1A1A", mouth="8A8B59"),
                rough=0.6,
                belly=dict(cz=88.0, az=37.5, phi_bot=42.0, phi_top=30.0, asym=0.04, wobble=0.035),
                skin=dict(coat=0.04, spec=0.35))
    if PRESET == "C":
        LOOK["palette"]["beige"] = "E8C98F"   # lower-body sheet swatch


def sx_of(z):
    z0, z1 = SX["z"]
    t = np.clip((np.asarray(z, float) - z0) / (z1 - z0), 0, 1)
    t = t * t * (3 - 2 * t)
    return SX["body"] + (SX["head"] - SX["body"]) * t




def syz_of(z):
    z0, z1 = SYZ["z"]
    t = np.clip((np.asarray(z, float) - z0) / (z1 - z0), 0, 1)
    t = t * t * (3 - 2 * t)
    return SYZ["body"] + (SYZ["head"] - SYZ["body"]) * t


def torso_funcs_raw():
    z = PROFILE[:, 0]
    fa_raw = pchip(z, PROFILE[:, 1])
    fa = lambda zz: fa_raw(zz) * sx_of(zz)
    fF_raw = pchip(z, PROFILE[:, 2] * SY)
    fB_raw = pchip(z, PROFILE[:, 3] * SY)
    fF = lambda zz: fF_raw(zz) * syz_of(zz)
    fB = lambda zz: fB_raw(zz) * syz_of(zz)
    return fa, fF, fB


# PCHIP keyframes (every 5 mm) and the linear / smoothstep blends are only C0/C1 in z: the curvature jumps at
# each knot and shows up as horizontal bands in the shading. NAIWA_SMOOTH_Z=1 replaces the width / front / back
# tables with a quintic smoothing spline (within ~0.2-0.25 mm of the raw profile) and Gaussian-smooths the front
# exponent (sigma 4 mm); the smoothing fades out near the bottom and top tips.
_ZF = None


def _smooth_tables():
    global _ZF
    if _ZF is None:
        from scipy.ndimage import gaussian_filter1d
        zt, zb = PROFILE[:, 0].max(), PROFILE[:, 0].min()
        zz = np.arange(zb - 2.0, zt + 2.0, 0.05)
        fa, fF, fB = torso_funcs_raw()
        w = np.clip((zz - 44.0) / 8.0, 0, 1); w = w * w * (3 - 2 * w)
        w2 = np.clip((zz - 164.0) / 6.0, 0, 1); w = w * (1 - w2 * w2 * (3 - 2 * w2))
        from scipy.interpolate import UnivariateSpline
        tabs = []
        wsp = np.ones_like(zz); wsp[(zz < 46) | (zz > 168)] = 20.0          # tips stay exact
        for f, tol in ((fa, 0.2), (fF, 0.25), (fB, 0.2)):
            raw = np.asarray(f(zz), float)
            sm = UnivariateSpline(zz, raw, w=wsp, k=5, s=len(zz) * tol ** 2)(zz)   # C2+ fit within ~tol mm
            tabs.append(raw * (1 - w) + sm * w)
        pr = np.asarray(_pF_lin(zz), float)
        tabs.append(gaussian_filter1d(pr, 4.0 / 0.05, mode="nearest"))
        _ZF = (zz, tabs)
    return _ZF


def torso_funcs():
    if not SMOOTH_Z:
        return torso_funcs_raw()
    zz, (ta, tF, tB, _) = _smooth_tables()
    return (lambda z: np.interp(z, zz, ta), lambda z: np.interp(z, zz, tF), lambda z: np.interp(z, zz, tB))


def _pF_lin(z):
    z0, z1 = P["pF_z"]
    t = np.clip((np.asarray(z, float) - z0) / (z1 - z0), 0, 1)
    return P["pF_body"] + (P["pF_head"] - P["pF_body"]) * t


def pF_of(z):
    if not SMOOTH_Z:
        return _pF_lin(z)
    zz, tabs = _smooth_tables()
    return np.interp(z, zz, tabs[3])


def torso_surface_point(theta_deg, z, off=0.0):
    """Point on torso surface in direction theta (0=+x, 90=front -y) at height z, pushed by off."""
    fa, fF, fB = torso_funcs()
    a, yF, yB = float(fa(z)), float(fF(z)), float(fB(z))
    ym = 0.5 * (yF + yB)
    th = np.radians(theta_deg)
    c, s = np.cos(th), np.sin(th)
    if s >= 0:  # front half
        sd, p = ym - yF, pF_of(z)
    else:
        sd, p = yB - ym, P["pB"]
    rho = 1.0 / ((abs(c) / a) ** p + (abs(s) / sd) ** p) ** (1.0 / p)
    return np.array([(rho + off) * c, ym - (rho + off) * s, z])


# ---------------------------------------------------------------- SDF primitives
def smin(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def sd_sphere(X, Y, Z, c, r):
    return np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) - r


def sd_ellipsoid(X, Y, Z, c, r, R=None):
    px, py, pz = X - c[0], Y - c[1], Z - c[2]
    if R is not None:  # R columns = local axes in world
        px, py, pz = (px * R[0, 0] + py * R[1, 0] + pz * R[2, 0],
                      px * R[0, 1] + py * R[1, 1] + pz * R[2, 1],
                      px * R[0, 2] + py * R[1, 2] + pz * R[2, 2])
    k0 = np.sqrt((px / r[0]) ** 2 + (py / r[1]) ** 2 + (pz / r[2]) ** 2)
    k1 = np.sqrt((px / r[0] ** 2) ** 2 + (py / r[1] ** 2) ** 2 + (pz / r[2] ** 2) ** 2)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def sd_round_cone(X, Y, Z, a, b, r1, r2):
    a = np.asarray(a, float); b = np.asarray(b, float)
    ba = b - a
    l2 = ba @ ba
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pax, pay, paz = X - a[0], Y - a[1], Z - a[2]
    y = pax * ba[0] + pay * ba[1] + paz * ba[2]
    z = y - l2
    qx, qy, qz = pax * l2 - ba[0] * y, pay * l2 - ba[1] * y, paz * l2 - ba[2] * y
    x2 = qx * qx + qy * qy + qz * qz
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    d3 = (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - r1
    d1 = np.sqrt(x2 + z2) * il2 - r2
    d2 = np.sqrt(x2 + y2) * il2 - r1
    return np.where(np.sign(z) * a2 * z2 > k, d1, np.where(np.sign(y) * a2 * y2 < k, d2, d3))


def normalize(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def mirror(p):
    return np.array([-p[0], p[1], p[2]])


# ---------------------------------------------------------------- grid helpers
class Grid:
    def __init__(self, lo=LO, hi=HI, vox=VOX):
        self.lo, self.vox = np.asarray(lo, float), vox
        self.n = np.round((np.asarray(hi) - lo) / vox).astype(int) + 1
        self.axes = [self.lo[i] + np.arange(self.n[i]) * vox for i in range(3)]

    def box(self, bmin, bmax):
        sl, co = [], []
        for i in range(3):
            i0 = max(int(np.floor((bmin[i] - self.lo[i]) / self.vox)), 0)
            i1 = min(int(np.ceil((bmax[i] - self.lo[i]) / self.vox)) + 1, self.n[i])
            sl.append(slice(i0, i1))
            co.append(self.axes[i][i0:i1])
        X, Y, Z = np.meshgrid(*co, indexing="ij", sparse=True)
        return tuple(sl), X, Y, Z


def torso_field(g):
    """Continuous implicit F (<0 inside) from the superellipse profile, +inf outside the z-range."""
    fa, fF, fB = torso_funcs()
    F = np.full(g.n, np.inf, np.float32)
    X, Y = np.meshgrid(g.axes[0], g.axes[1], indexing="ij")
    ztop, zbot = PROFILE[:, 0].max(), PROFILE[:, 0].min()
    for k, z in enumerate(g.axes[2]):
        if z <= zbot or z >= ztop:
            continue
        a, yF, yB = max(float(fa(z)), 1e-3), float(fF(z)), float(fB(z))
        ym = 0.5 * (yF + yB)
        sF, sB = max(ym - yF, 1e-3), max(yB - ym, 1e-3)
        pf, pb = pF_of(z), P["pB"]
        front = Y < ym
        p = np.where(front, pf, pb)
        r = np.where(front, (np.abs(X) / a) ** pf + (np.abs(Y - ym) / sF) ** pf,
                     (np.abs(X) / a) ** pb + (np.abs(Y - ym) / sB) ** pb)
        F[:, :, k] = r ** (1.0 / p) - 1.0
    return F


def torso_sdf(g):
    """Exact far field from EDT, sub-voxel accurate near field from F/|grad F| (no terracing)."""
    F = torso_field(g)
    occ = F < 0
    edt = occ_to_sdf(occ, g.vox, sigma=0)
    Fc = np.where(np.isfinite(F), F, 10.0).astype(np.float32)
    gx, gy, gz = np.gradient(Fc, g.vox)
    gm = np.sqrt(gx * gx + gy * gy + gz * gz)
    del gx, gy, gz
    near = (Fc / np.maximum(gm, 1e-6)).astype(np.float32)
    use = (np.abs(edt) < 1.25) & np.isfinite(F) & (gm > 1e-4)
    sdf = np.where(use, near, edt).astype(np.float32)
    return ndimage.gaussian_filter(sdf, 0.5).astype(np.float32)


def torso_occupancy(g):
    fa, fF, fB = torso_funcs()
    occ = np.zeros(g.n, bool)
    X, Y = np.meshgrid(g.axes[0], g.axes[1], indexing="ij")
    ztop, zbot = PROFILE[:, 0].max(), PROFILE[:, 0].min()
    for k, z in enumerate(g.axes[2]):
        if z <= zbot or z >= ztop:
            continue
        a, yF, yB = max(float(fa(z)), 1e-3), float(fF(z)), float(fB(z))
        ym = 0.5 * (yF + yB)
        sF, sB = max(ym - yF, 1e-3), max(yB - ym, 1e-3)
        pf = pF_of(z)
        front = Y < ym
        r = np.where(front,
                     (np.abs(X) / a) ** pf + (np.abs(Y - ym) / sF) ** pf,
                     (np.abs(X) / a) ** P["pB"] + (np.abs(Y - ym) / sB) ** P["pB"])
        occ[:, :, k] = r < 1.0
    return occ


def occ_to_sdf(occ, vox, sigma=0.9):
    d_out = ndimage.distance_transform_edt(~occ)
    d_in = ndimage.distance_transform_edt(occ)
    sdf = np.where(occ, -(d_in - 0.5), d_out - 0.5).astype(np.float32) * vox
    if sigma:
        sdf = ndimage.gaussian_filter(sdf, sigma).astype(np.float32)
    return sdf


# ---------------------------------------------------------------- part construction
EYE = {}


def place_eyes(g, S):
    """Find head surface point at target (x,z) and seat the eyeball so it protrudes by h."""
    e = P["eye"]
    x, z = e["T"]
    ys = np.arange(-60.0, 0.0, 0.05)
    idx = np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)])
    idx = (idx - g.lo[:, None]) / g.vox
    vals = ndimage.map_coordinates(S, idx, order=1)
    y0 = ys[np.argmax(vals < 0)]
    Q = np.array([x, y0, z])
    gd = normalize(e["g"])
    E = Q + (e["h"] - e["R"]) * gd
    EYE["E"], EYE["g"] = E, gd
    return E, gd


def eye_frame(side=1):
    E, g = EYE["E"].copy(), EYE["g"].copy()
    if side < 0:
        E, g = mirror(E), mirror(g)
    return E, g


def arm_path(side=1):
    """[(point, radius)] for root (inside torso), shoulder, elbow, wrist."""
    out = []
    fa_raw = pchip(PROFILE[:, 0], PROFILE[:, 1])
    dx = float(fa_raw(122.0) * (sx_of(122.0) - 1.0))   # follow the widened shoulders
    if os.environ.get("NAIWA_ARM_DX"):
        dx = float(os.environ["NAIWA_ARM_DX"])           # fixed arm x offset (e.g. keeps the preset B arm placement)
    for k, (x, y, z, r) in enumerate(P["arm"]["pts"]):
        q = np.array([x + dx, y, z], float)
        if ARM_RAISE and k >= 2:
            q = _raise(q, out[1][0] if side > 0 else mirror(out[1][0]))
        out.append((mirror(q) if side < 0 else q, r))
    return out


def hand_frame(side=1):
    """palm centre, palm normal n (faces the body), finger direction u, thumb-side lateral w (forward)."""
    h = P["hand"]
    pts = arm_path(1)
    E, W = pts[-2][0], pts[-1][0]
    u = normalize(W - E)
    n0 = _raise(np.array([-1.0, 0.0, 0.0])) if ARM_RAISE else np.array([-1.0, 0.0, 0.0])
    n = normalize(n0 - (n0 @ u) * u)
    w = normalize(np.cross(n, u))
    c = W + u * h["off"]
    if side < 0:
        c, n, u, w = mirror(c), mirror(n), mirror(u), mirror(w)
    return c, n, u, w


def hand_digits(side=1):
    """[(name, base, tip, radius)] for thumb + fingers (4 in preset A, 3 in B / C; base/tip are round-cone end centres)."""
    h = P["hand"]
    hc, n, u, w = hand_frame(1)
    pr = h["palm"]
    out = []
    names = ["index", "middle", "ring", "pinky"]
    for nm, (lat, L, rf, spread) in zip(names, h["fingers"]):
        s_ = np.radians(spread)
        d = normalize(np.cos(s_) * u + np.sin(s_) * w)
        p0 = hc + u * (pr[0] * 0.6) + w * lat * 0.95
        out.append((nm, p0, p0 + d * L + n * h["curl"], rf))
    tf, tb, tl, tr, ta = h["thumb"]
    a_ = np.radians(ta)
    p0 = hc + w * (pr[1] * tf) + u * tb
    d = normalize(np.cos(a_) * u + np.sin(a_) * w + 0.35 * n)
    out.insert(0, ("thumb", p0, p0 + d * tl, tr))
    if side < 0:
        out = [(nm, mirror(a), mirror(b), r) for nm, a, b, r in out]
    return out


def foot_frame(side=1):
    f = P["foot"]
    yaw = np.radians(f["yaw"])
    fwd = np.array([np.sin(yaw), -np.cos(yaw), 0.0])     # toes forward & out
    lat = np.array([np.cos(yaw), np.sin(yaw), 0.0])
    c = np.array(f["c"], float)
    if side < 0:
        c, fwd, lat = mirror(c), mirror(fwd), mirror(lat)
    return c, fwd, lat


def bbox_pts(pts, pad):
    pts = np.asarray(pts, float)
    return pts.min(0) - pad, pts.max(0) + pad


def build(g, torso=None, verbose=True):
    """Returns final sdf grid and dict of raw part grids (for colour masks)."""
    if torso is None:
        occ = torso_occupancy(g)
        torso = occ_to_sdf(occ, g.vox)
    S = torso.copy()
    PAD = 10.0

    def apply(bmin, bmax, fn, op="smin", k=1.0, target=None):
        T = S if target is None else target
        sl, X, Y, Z = g.box(bmin, bmax)
        d = fn(X, Y, Z)
        kk = k(X, Y, Z) if callable(k) else k
        if op == "smin":
            T[sl] = smin(T[sl], d, kk)
        elif op == "min":
            T[sl] = np.minimum(T[sl], d)
        elif op == "sub":
            T[sl] = smax(T[sl], -d, kk)
        return d

    # --- snout
    sn = P["snout"]
    c, r = np.array(sn["c"]), np.array(sn["r"])
    apply(c - r - PAD, c + r + PAD, lambda X, Y, Z: sd_ellipsoid(X, Y, Z, c, r), k=sn["k"])

    lp = P["lip"]
    c2, r2 = np.array(lp["c"]), np.array(lp["r"])
    apply(c2 - r2 - PAD, c2 + r2 + PAD, lambda X, Y, Z: sd_ellipsoid(X, Y, Z, c2, r2), k=lp["k"])

    # --- eyelids (bumps), sockets carved after everything else
    e = P["eye"]
    place_eyes(g, S)
    for side in (1, -1):
        E, gdir = eye_frame(side)
        L = E - e["lid_off"] * gdir
        apply(L - e["lid_R"] - PAD, L + e["lid_R"] + PAD,
              lambda X, Y, Z, L=L: sd_sphere(X, Y, Z, L, e["lid_R"]), k=e["lid_k"])
    torso_part = S.copy()

    # --- arms + hands (limb field built separately, then blended with variable k)
    big = np.float32(1e3)
    limb = np.full(g.n, big, np.float32)
    h = P["hand"]
    for side in (1, -1):
        pts = arm_path(side)
        for (a, ra), (b, rb) in zip(pts[:-1], pts[1:]):
            apply(np.minimum(a, b) - max(ra, rb) - PAD, np.maximum(a, b) + max(ra, rb) + PAD,
                  lambda X, Y, Z, a=a, b=b, ra=ra, rb=rb: sd_round_cone(X, Y, Z, a, b, ra, rb),
                  op="min", target=limb)
        hc, n, u, w = hand_frame(side)
        R = np.stack([u, w, n], axis=1)  # columns: local x=u (fingers), y=w (thumb side), z=n (palm)
        pr = h["palm"]
        hand = np.full(g.n, big, np.float32)
        apply(hc - 25, hc + 25, lambda X, Y, Z: sd_ellipsoid(X, Y, Z, hc, pr, R), op="min", target=hand)
        digits = [(p0, p1, rf) for _, p0, p1, rf in hand_digits(side)]
        for p0, p1, rf in digits:
            apply(np.minimum(p0, p1) - rf - PAD, np.maximum(p0, p1) + rf + PAD,
                  lambda X, Y, Z, p0=p0, p1=p1, rf=rf: sd_round_cone(X, Y, Z, p0, p1, rf, rf * 0.9),
                  k=h["k_f"], target=hand)
        # wrist blend
        sl, X, Y, Z = g.box(hc - 30, hc + 30)
        limb[sl] = smin(limb[sl], hand[sl], h["k_w"])
        del hand

    k0, k1 = P["arm_k"]; d0, d1 = P["arm_k_d"]
    shoulders = [arm_path(1)[1][0], arm_path(-1)[1][0]]

    def kvar(X, Y, Z):
        dmin = np.minimum(*(np.sqrt((X - s[0]) ** 2 + (Y - s[1]) ** 2 + (Z - s[2]) ** 2) for s in shoulders))
        t = np.clip((dmin - d0) / (d1 - d0), 0, 1)
        return k0 + (k1 - k0) * t

    m = limb < 50
    idx = np.argwhere(m)
    bmin = g.lo + idx.min(0) * g.vox - PAD; bmax = g.lo + idx.max(0) * g.vox + PAD
    sl, X, Y, Z = g.box(bmin, bmax)
    S[sl] = smin(S[sl], limb[sl], kvar(X, Y, Z))

    # --- legs + feet
    lg, ft = P["leg"], P["foot"]
    legs = np.full(g.n, big, np.float32)
    for side in (1, -1):
        a = np.array(lg["a"]); b = np.array(lg["b"])
        a[1] *= SY; b[1] *= SY
        if side < 0:
            a, b = mirror(a), mirror(b)
        yc = 0.5 * (a[1] + b[1])
        apply(np.minimum(a, b) - lg["ra"] * lg["depth"] - PAD, np.maximum(a, b) + lg["ra"] * lg["depth"] + PAD,
              lambda X, Y, Z, a=a, b=b, yc=yc: sd_round_cone(X, yc + (Y - yc) / lg["depth"], Z, a, b, lg["ra"], lg["rb"]),
              op="min", target=legs)
        c, fwd, lat = foot_frame(side)
        R = np.stack([fwd, lat, np.array([0, 0, 1.0])], axis=1)
        fr = ft["r"]
        foot = np.full(g.n, big, np.float32)
        apply(c - 40, c + 40, lambda X, Y, Z: sd_ellipsoid(X, Y, Z, c, fr, R), op="min", target=foot)
        for lo, ang, L, rt in ft["toes"]:
            a_ = np.radians(ang)
            d = np.cos(a_) * fwd + np.sin(a_) * lat
            p0 = c + fwd * ft["toe_base"] + lat * lo
            p0[2] = ft["toe_z"][0]
            p1 = p0 + d * L
            p1[2] = ft["toe_z"][1]
            apply(np.minimum(p0, p1) - rt - PAD, np.maximum(p0, p1) + rt + PAD,
                  lambda X, Y, Z, p0=p0, p1=p1, rt=rt: sd_round_cone(X, Y, Z, p0, p1, rt, rt * 0.9),
                  k=ft["k_t"], target=foot)
        sl, X, Y, Z = g.box(c - 45, c + 45)
        legs[sl] = smin(legs[sl], foot[sl], ft["k"])
        del foot
    S = smin(S, legs, lg["k"])

    # --- eye sockets
    for side in (1, -1):
        E, gdir = eye_frame(side)
        apply(E - e["R"] - PAD, E + e["R"] + PAD,
              lambda X, Y, Z, E=E: sd_sphere(X, Y, Z, E, e["R"] + e["sock_gap"]), op="sub", k=e["sock_k"])

    # --- flat soles
    sl, X, Y, Z = g.box(g.lo, np.array([HI[0], HI[1], 12.0]))
    S[sl] = smax(S[sl], -Z + 0.0 * X, P["floor_k"])

    # --- topology hygiene: one solid, no cavities (QuadriFlow needs a single clean manifold)
    lab, n = ndimage.label(S < 0)
    if n > 1:
        sizes = ndimage.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
        keep = 1 + int(np.argmax(sizes))
        S[(S < 0) & (lab != keep)] = g.vox * 0.5
    lab, n = ndimage.label(S >= 0)
    if n > 1:
        border = set(np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(),
                                               lab[:, -1].ravel(), lab[:, :, 0].ravel(), lab[:, :, -1].ravel()])))
        for i in range(1, n + 1):
            if i not in border:
                S[lab == i] = -g.vox * 0.5
    parts = dict(torso=torso_part, limb=limb, legs=legs)
    return S.astype(np.float32), parts


def meta(g):
    fa, fF, fB = torso_funcs()
    zz = np.arange(0.0, 181.0, 1.0)
    arms = []
    for side in (1, -1):
        pts = arm_path(side)
        hc, n, u, w = hand_frame(side)
        W = pts[-1][0]
        arms.append(dict(W=W.tolist(), dW=normalize(hc - W).tolist(), hand=hc.tolist(),
                         shoulder=pts[1][0].tolist(), elbow=pts[2][0].tolist()))
    legs = []
    for side in (1, -1):
        a = np.array(P["leg"]["a"]); b = np.array(P["leg"]["b"]); a[1] *= SY; b[1] *= SY
        c, fwd, lat = foot_frame(side)
        if side < 0:
            a, b = mirror(a), mirror(b)
        legs.append(dict(hip=a.tolist(), ankle=b.tolist(), foot=c.tolist(), fwd=fwd.tolist()))
    return dict(vox=g.vox, lo=g.lo.tolist(), n=g.n.tolist(), SY=SY, preset=PRESET, look=LOOK,
                eye=dict(E=EYE["E"].tolist(), g=EYE["g"].tolist(), R=P["eye"]["R"]),
                arms=arms, legs=legs, snout=list(P["snout"]["c"]),
                prof=dict(z=zz.tolist(), a=fa(zz).tolist(), ym=(0.5 * (fF(zz) + fB(zz))).tolist(),
                          yF=fF(zz).tolist()))


if __name__ == "__main__":
    import sys, time, os
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    t0 = time.time()
    g = Grid()
    print("grid", g.n, np.prod(g.n) / 1e6, "M")
    cache = os.path.join(out, "torso_cache.npy")
    torso = None
    if os.path.exists(cache) and os.environ.get("REUSE_TORSO"):
        torso = np.load(cache)
    else:
        torso = torso_sdf(g); np.save(cache, torso); print("torso", time.time() - t0)
    S, parts = build(g, torso)
    print("build", time.time() - t0)
    np.save(os.path.join(out, "sdf.npy"), S)
    for k, v in parts.items():
        np.save(os.path.join(out, f"part_{k}.npy"), v.astype(np.float16))
    json.dump(meta(g), open(os.path.join(out, "sdf_meta.json"), "w"))
    print("saved", time.time() - t0)
