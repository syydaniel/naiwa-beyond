"""Schwarzschild black hole renderer (Gargantua homage, a real null-geodesic trace, numpy).

Every light ray from the camera is traced backwards through curved spacetime (Binet equation u'' = -u + 3Mu^2, M = 1)
in its own orbital plane. One 2D table u(alpha, phi) covers every ray (spherical symmetry), so a frame is a lookup:
primary disk image, the image of the far side of the disk bent over the top and under the bottom, the photon ring,
the shadow, and the lensed star field all come out of the geometry. The thin disk emits a Novikov-Thorne-like
temperature profile, rotates differentially (Keplerian, animated with T), with Doppler beaming and gravitational
redshift (softened by BEAM, as Interstellar did for readability).

env: MODE=persp|equi  W H (output px)  SS (supersample)  FOV (deg, persp horizontal)  R (observer radius, M)
     ELEV (deg above disk)  AZ (deg)  YAW PITCH ROLL (deg, view offset from looking at the hole)  T (time, M units)
     OUT (.npy, linear HDR rgb, rows top-down)  STARS (equirect .npy)  BEAM (0..1)  DISK_IN DISK_OUT (M)  GAIN
"""
import os, sys, math, numpy as np
from scipy import ndimage

E = os.environ.get
MODE = E("MODE", "persp"); W = int(E("W", "1920")); H = int(E("H", "804")); SS = int(E("SS", "2"))
FOV = math.radians(float(E("FOV", "40"))); R = float(E("R", "30")); ELEV = math.radians(float(E("ELEV", "6")))
AZ = math.radians(float(E("AZ", "0"))); YAW = math.radians(float(E("YAW", "0"))); PITCH = math.radians(float(E("PITCH", "0")))
ROLL = math.radians(float(E("ROLL", "0"))); T = float(E("T", "0")); BEAM = float(E("BEAM", "0.45")); GAIN = float(E("GAIN", "1.0"))
RIN, ROUT = float(E("DISK_IN", "3.0")), float(E("DISK_OUT", "16.0")); TPEAK = float(E("TPEAK", "4600"))
OUT = E("OUT", "/tmp/bh.npy"); STARS = E("STARS", "~/Movies/NAIWA_BEYOND/tex/sky_far.npy")
TAB = E("TAB", f"/tmp/bh_tab_R{R:.3f}.npz")

# ---------------------------------------------------------------- the geodesic table u(alpha, phi) for this observer radius
NA, NPHI, PHIMAX = 3000, 4000, 5.0 * math.pi
u0 = 1.0 / R
corr = math.sqrt(1 - 2 * u0)                                   # static observer: b = R sin(alpha) / sqrt(1 - 2M/R)
a_crit = math.asin(min(1.0, 3 * math.sqrt(3) * corr / R))


def alpha_grid():
    s = np.linspace(-1, 1, NA)                                    # dense around the critical angle (photon ring)
    left = a_crit * (1 - (1 - (s[s < 0] + 1)) ** 3)               # 0 .. a_crit, refined toward a_crit
    right = a_crit + (math.pi - a_crit) * (s[s >= 0]) ** 3        # a_crit .. pi, refined toward a_crit
    return np.concatenate([left, right])


if os.path.exists(TAB):
    z = np.load(TAB); AL, UT, PEND, CAP = z["AL"], z["UT"], z["PEND"], z["CAP"]
else:
    AL = alpha_grid(); AL[0] = 1e-6
    b = R * np.sin(AL) / corr
    up = np.sqrt(np.maximum(0.0, 1 / b ** 2 - u0 ** 2 * (1 - 2 * u0)))
    up = np.where(AL < math.pi / 2, up, -up)                       # outgoing rays: r grows at first
    dphi = PHIMAX / (NPHI - 1)
    UT = np.full((NA, NPHI), np.nan, np.float32); u = np.full(NA, u0); v = up.copy()
    alive = np.ones(NA, bool); PEND = np.full(NA, PHIMAX); CAP = np.zeros(NA, bool)
    f = lambda u_: -u_ + 3 * u_ * u_
    UT[:, 0] = u0
    for k in range(1, NPHI):
        k1u, k1v = v, f(u)
        k2u, k2v = v + 0.5 * dphi * k1v, f(u + 0.5 * dphi * k1u)
        k3u, k3v = v + 0.5 * dphi * k2v, f(u + 0.5 * dphi * k2u)
        k4u, k4v = v + dphi * k3v, f(u + dphi * k3u)
        un = u + dphi / 6 * (k1u + 2 * k2u + 2 * k3u + k4u); vn = v + dphi / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
        esc = alive & (un <= 0); cap = alive & (un >= 0.5)
        PEND[esc] = (k - 1 + u[esc] / np.maximum(u[esc] - un[esc], 1e-12)) * dphi       # where u crossed 0: r -> inf
        PEND[cap] = k * dphi; CAP[cap] = True
        alive &= ~(esc | cap)
        u, v = np.where(alive, un, u), np.where(alive, vn, v)
        UT[alive, k] = u[alive]
        if not alive.any():
            break
    np.savez(TAB, AL=AL, UT=UT, PEND=PEND, CAP=CAP)
DPHI = PHIMAX / (NPHI - 1)


def lookup_u(ai, phi):
    """bilinear u(alpha-index (float), phi)"""
    i0 = np.clip(np.floor(ai).astype(int), 0, NA - 2); fa = ai - i0
    pj = phi / DPHI; j0 = np.clip(np.floor(pj).astype(int), 0, NPHI - 2); fp = pj - j0
    q = lambda i, j: UT[i, j]
    return ((q(i0, j0) * (1 - fp) + q(i0, j0 + 1) * fp) * (1 - fa) + (q(i0 + 1, j0) * (1 - fp) + q(i0 + 1, j0 + 1) * fp) * fa)


# ---------------------------------------------------------------- camera rays
O = R * np.array([math.cos(ELEV) * math.sin(AZ), -math.cos(ELEV) * math.cos(AZ), math.sin(ELEV)])
fwd0 = -O / R
right0 = np.cross(fwd0, [0, 0, 1.0]); right0 /= np.linalg.norm(right0); up0 = np.cross(right0, fwd0)
def rot(axis, ang):
    axis = axis / np.linalg.norm(axis); c, s = math.cos(ang), math.sin(ang); x, y, z = axis
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
Rm = rot(up0, -YAW); fwd = Rm @ fwd0; right = Rm @ right0; up = Rm @ up0
Rm = rot(right, PITCH); fwd = Rm @ fwd; up = Rm @ up
Rm = rot(fwd, ROLL); right = Rm @ right; up = Rm @ up
w, h = W * SS, H * SS
if MODE == "persp":
    tx = math.tan(FOV / 2); ty = tx * h / w
    xs = (np.arange(w) + 0.5) / w * 2 - 1; ys = 1 - (np.arange(h) + 0.5) / h * 2
    X, Y = np.meshgrid(xs * tx, ys * ty)
    D = fwd[None, None] + X[..., None] * right[None, None] + Y[..., None] * up[None, None]
else:                                                                # world-aligned equirect (Blender convention, +Z up)
    lon = (np.arange(w) + 0.5) / w * 2 * np.pi - np.pi; lat = np.pi / 2 - (np.arange(h) + 0.5) / h * np.pi
    LON, LAT = np.meshgrid(lon, lat)
    D = np.dstack([-np.cos(LAT) * np.cos(LON), np.cos(LAT) * np.sin(LON), np.sin(LAT)])   # atan2(d.y, -d.x) = lon
D = D / np.linalg.norm(D, axis=-1, keepdims=True)
Oh = O / R
cosA = np.clip(-(D @ Oh), -1, 1); A = np.arccos(cosA)                 # angle to the direction of the hole
e1 = Oh
perp = D - (D @ Oh)[..., None] * Oh[None, None]; pn = np.linalg.norm(perp, axis=-1, keepdims=True)
e2 = np.where(pn > 1e-9, perp / np.maximum(pn, 1e-12), np.array([0, 0, 1.0]))
# alpha index (nonuniform grid)
AI = np.interp(A, AL, np.arange(NA, dtype=np.float64))
i_near = np.clip(np.round(AI).astype(int), 0, NA - 1)
pend = np.interp(AI, np.arange(NA), PEND); cap = CAP[i_near]

# ---------------------------------------------------------------- disk crossings (z = 0 plane): phi_k = phi0 + pi/2 + k pi
ez1 = e1[2] * np.ones(A.shape); ez2 = e2[..., 2]
phi0 = np.arctan2(ez2, ez1)
first = np.mod(phi0 + np.pi / 2, np.pi); first = np.where(first < 1e-4, first + np.pi, first)
col = np.zeros(A.shape + (3,)); trans = np.ones(A.shape)
yy = np.linspace(0, 1, 512); xx = np.linspace(0, 1, 2048)
rng = np.random.default_rng(3)
# disk texture: streaky turbulence in (log r, angle) - long along the orbit, fine across it
# periodic by construction (FFT-filtered noise): no seam where the orbit angle wraps
fy = np.fft.fftfreq(512)[:, None] * 512; fx = np.fft.fftfreq(2048)[None, :] * 2048
kk_ = np.sqrt((fy / 0.55) ** 2 + (fx / 14.0) ** 2) + 1.0               # anisotropic: long streaks along the orbit, softer across it (no moire when lensing squeezes it)
spec = (rng.standard_normal((512, 2048)) + 1j * rng.standard_normal((512, 2048))) / kk_ ** 2.1
tex = np.real(np.fft.ifft2(spec))
tex = (tex - tex.mean()) / tex.std()


def blackbody(Tk):
    """approximate sRGB-linear colour of a blackbody (normalised to green), Tk in K"""
    t = np.clip(Tk, 1000, 40000) / 100.0
    r = np.where(t <= 66, 1.0, np.clip(1.292936 * (t - 60) ** -0.1332, 0, 1))
    g = np.where(t <= 66, np.clip(0.390082 * np.log(t) - 0.631841, 0, 1), np.clip(1.129891 * (t - 60) ** -0.0755, 0, 1))
    bl = np.where(t >= 66, 1.0, np.where(t <= 19, 0.0, np.clip(0.543207 * np.log(t - 10) - 1.196254, 0, 1)))
    return np.stack([r, g, bl], -1) ** 2.2


for kk in range(4):                                                    # direct image + higher-order (lensed) images
    ph = first + kk * np.pi
    ok = (ph < pend) & (trans > 1e-3)
    if not ok.any():
        break
    uu = lookup_u(AI, np.where(ok, ph, 0.0)); r = 1.0 / np.maximum(uu, 1e-9)
    hit = ok & np.isfinite(uu) & (r >= RIN) & (r <= ROUT)
    if not hit.any():
        continue
    r = np.where(hit, r, RIN + 1.0); uu = np.where(hit, uu, 1.0 / (RIN + 1.0))      # keep the misses finite
    P = r[..., None] * (np.cos(ph)[..., None] * e1[None, None] + np.sin(ph)[..., None] * e2)
    psi = np.arctan2(P[..., 1], P[..., 0])
    # photon travel direction (d position / d phi), for Doppler
    du = np.nan_to_num((lookup_u(AI, np.where(hit, ph + 1e-3, 0.0)) - uu) / 1e-3)
    dr = -du / np.maximum(uu, 1e-9) ** 2
    tdir = dr[..., None] * (np.cos(ph)[..., None] * e1 + np.sin(ph)[..., None] * e2) + \
        r[..., None] * (-np.sin(ph)[..., None] * e1 + np.cos(ph)[..., None] * e2)
    tdir /= np.maximum(np.linalg.norm(tdir, axis=-1, keepdims=True), 1e-9)
    vdir = np.stack([-np.sin(psi), np.cos(psi), np.zeros_like(psi)], -1)       # prograde orbit (counter-clockwise from +z)
    beta = np.clip(np.sqrt(1.0 / np.maximum(r - 2.0, 1e-3)), 0, 0.99); gam = 1 / np.sqrt(1 - beta ** 2)
    dop = 1.0 / (gam * (1 + beta * np.sum(tdir * vdir, -1)))
    g = dop * np.sqrt(np.maximum(1 - 2 / r, 1e-4)) / math.sqrt(1 - 2 / R)
    # temperature profile (inner edge at the ISCO-ish RIN), streaky texture rotating at the Kepler rate
    x = np.clip(RIN / r, 0, 1); Tem = TPEAK * (r / RIN) ** -0.75 * np.maximum(1 - np.sqrt(x), 0) ** 0.25 / 0.488
    om = r ** -1.5
    lr = (np.log(r / RIN) / math.log(ROUT / RIN)); ang = np.mod((psi - om * T) / (2 * np.pi), 1.0)
    fi = np.clip(lr * 511, 0, 510.999); fj = ang * 2048                 # bilinear, wrapping in angle
    i0 = fi.astype(int); j0 = fj.astype(int) % 2048; j1 = (j0 + 1) % 2048; a_ = fi - i0; b_ = fj - np.floor(fj)
    tv = (tex[i0, j0] * (1 - b_) + tex[i0, j1] * b_) * (1 - a_) + (tex[i0 + 1, j0] * (1 - b_) + tex[i0 + 1, j1] * b_) * a_
    streak = np.exp(0.33 * tv)
    edge = np.clip((r - RIN) / 0.6, 0, 1) * np.clip((ROUT - r) / 5.0, 0, 1) ** 1.5
    gb = g ** (BEAM * 1.0); Tobs = Tem * g ** (0.6 * BEAM + 0.15)
    inten = (gb ** 3) * (Tem / TPEAK) ** 4 * streak * edge * GAIN * (0.6 if kk == 0 else 0.9)
    em = blackbody(Tobs) * inten[..., None] * 6.0
    alpha = np.where(hit, np.clip(0.85 * edge * (0.6 + 0.4 * np.clip(streak, 0, 2) / 2), 0, 0.95), 0.0)
    col += np.where(hit[..., None], (trans * alpha)[..., None] * em, 0.0)
    trans *= (1 - alpha)

# ---------------------------------------------------------------- escaped rays: the lensed sky
esc = ~cap
pe = np.where(esc, pend, 0.0)
Dsky = np.cos(pe)[..., None] * e1[None, None] + np.sin(pe)[..., None] * e2
st = np.load(STARS, mmap_mode='r'); SH_, SW_ = st.shape[:2]
lon = np.arctan2(Dsky[..., 1], -Dsky[..., 0]); lat = np.arcsin(np.clip(Dsky[..., 2], -1, 1))
sx = ((lon + np.pi) / (2 * np.pi) * SW_).astype(int) % SW_; sy = np.clip(((np.pi / 2 - lat) / np.pi * SH_).astype(int), 0, SH_ - 1)
sky = np.asarray(st[sy, sx])[..., :3].astype(np.float32)
img = col + (trans * esc)[..., None] * sky
if SS > 1:
    img = img.reshape(H, SS, W, SS, 3).mean(axis=(1, 3))
np.save(OUT, img.astype(np.float32))
print("bh frame", OUT, img.shape, "max", float(img.max()), "R", R, "T", T)
