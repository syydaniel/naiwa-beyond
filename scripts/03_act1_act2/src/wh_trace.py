"""Ellis wormhole renderer (Interstellar's wormhole, James et al. 2015 style), real null geodesics, numpy.

Metric ds^2 = -dt^2 + dl^2 + (rho^2 + l^2) dOmega^2. A ray from the camera (at l = LC > 0, "our" side) with impact
parameter b either passes the throat (b < rho) and reaches the far universe, or turns at r = b and returns. The total
swept angle phi(b) is a 1D integral, tabulated once; each pixel then looks up its b, its own orbital plane and the
sky it ends on: SKY_NEAR (our side: the ringed-planet system) or SKY_FAR (the far side: Gargantua's galaxy).
Units: rho = 1.

env: MODE=persp|equi W H SS FOV(deg) LC (camera distance, in throat radii) YAW PITCH ROLL AZ ELEV
     SKY_NEAR SKY_FAR (equirect .npy, rows top-down, Blender convention) OUT (.npy) FAR_GAIN
"""
import os, math, numpy as np

E = os.environ.get
MODE = E("MODE", "persp"); W = int(E("W", "1920")); H = int(E("H", "804")); SS = int(E("SS", "2"))
FOV = math.radians(float(E("FOV", "40"))); LC = float(E("LC", "8")); AZ = math.radians(float(E("AZ", "0")))
ELEV = math.radians(float(E("ELEV", "0"))); YAW = math.radians(float(E("YAW", "0"))); PITCH = math.radians(float(E("PITCH", "0")))
ROLL = math.radians(float(E("ROLL", "0"))); FAR_GAIN = float(E("FAR_GAIN", "1.0"))
R_ = "~/Movies/NAIWA_BEYOND"
SKY_NEAR = E("SKY_NEAR", f"{R_}/tex/sky_home.npy"); SKY_FAR = E("SKY_FAR", f"{R_}/tex/sky_far.npy")
OUT = E("OUT", "/tmp/wh.npy")
if E("CAM"):                                             # camera given directly (see below): its distance sets the table
    LC = float(np.linalg.norm([float(v) for v in E("CAM").split(",")]))
rc = math.sqrt(1 + LC * LC)


def swept(b):
    """total azimuth swept by a ray leaving the camera inward with impact parameter b (vectorised over b)"""
    b = np.atleast_1d(b).astype(np.float64); out = np.zeros_like(b); through = b < 1.0
    # substitution l = sinh(s) for the through rays (r^2 = cosh^2 s), integrate from l = LC down to -inf
    s = np.linspace(-12.0, math.asinh(LC), 6000); ds = s[1] - s[0]
    for idx in np.where(through)[0]:
        bb = b[idx]; r2 = np.cosh(s) ** 2
        f = bb / r2 / np.sqrt(np.maximum(1 - bb * bb / r2, 1e-12)) * np.cosh(s)   # dphi/dl * dl/ds
        out[idx] = np.trapezoid(f, dx=ds)
    # turning rays: r_turn = b, l_turn = sqrt(b^2 - 1); phi = 2 * int_{l_turn}^{inf} - int_{LC}^{inf}
    for idx in np.where(~through)[0]:
        bb = b[idx]; lt = math.sqrt(max(bb * bb - 1, 0.0))
        def I(l0):                                       # int_{l0}^{inf} b / (r^2 sqrt(1 - b^2/r^2)) dl, with l = lt + u^2
            u = np.linspace(1e-5, 30.0, 12000); l = lt + u * u; r2 = 1 + l * l
            f = bb / r2 / np.sqrt(np.maximum(1 - bb * bb / r2, 1e-14)) * 2 * u
            if l0 > lt:
                m = l >= l0; return np.trapezoid(f[m], u[m]) if m.sum() > 2 else 0.0
            return np.trapezoid(f, u)
        if bb > rc:                                      # never reaches the camera's radius (outgoing): straight line
            out[idx] = 0.0
        else:
            out[idx] = 2 * I(lt) - I(LC)
    return out, through


# table over the angle alpha between the ray and the direction to the throat centre
NA = 4000
a_crit = math.asin(1.0 / rc)
s_ = np.linspace(-1, 1, NA)
AL = np.concatenate([a_crit * (1 - (1 - (s_[s_ < 0] + 1)) ** 3), a_crit + (math.pi - a_crit) * (s_[s_ >= 0]) ** 3])
AL[0] = 1e-6
Bt = rc * np.sin(AL)
PHI, THR = swept(Bt)
PHI = np.where(AL > math.pi / 2, 0.0, PHI)               # rays pointing away from the hole are undeflected (to first order)

# camera
O = LC * np.array([math.cos(ELEV) * math.sin(AZ), -math.cos(ELEV) * math.cos(AZ), math.sin(ELEV)])
fwd0 = -O / np.linalg.norm(O); right0 = np.cross(fwd0, [0, 0, 1.0]); right0 /= np.linalg.norm(right0); up0 = np.cross(right0, fwd0)
def rot(axis, ang):
    axis = axis / np.linalg.norm(axis); c, s = math.cos(ang), math.sin(ang); x, y, z = axis
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
Rm = rot(up0, -YAW); fwd = Rm @ fwd0; right = Rm @ right0; up = Rm @ up0
Rm = rot(right, PITCH); fwd = Rm @ fwd; up = Rm @ up
Rm = rot(fwd, ROLL); right = Rm @ right; up = Rm @ up
if E("CAM"):                      # a Blender camera given directly: CAM = position (throat radii, hole at the origin),
    O = np.array([float(v) for v in E("CAM").split(",")])          # ROT = its 3x3 world matrix, row-major (looks down -Z, +Y up)
    R3 = np.array([float(v) for v in E("ROT").split(",")]).reshape(3, 3)
    right, up, fwd = R3[:, 0], R3[:, 1], -R3[:, 2]
w, h = W * SS, H * SS
if MODE == "persp":
    tx = math.tan(FOV / 2); ty = tx * h / w
    X, Y = np.meshgrid((np.arange(w) + 0.5) / w * 2 - 1, 1 - (np.arange(h) + 0.5) / h * 2)
    D = fwd[None, None] + (X * tx)[..., None] * right[None, None] + (Y * ty)[..., None] * up[None, None]
else:
    lon = (np.arange(w) + 0.5) / w * 2 * np.pi - np.pi; lat = np.pi / 2 - (np.arange(h) + 0.5) / h * np.pi
    LON, LAT = np.meshgrid(lon, lat)
    D = np.dstack([-np.cos(LAT) * np.cos(LON), np.cos(LAT) * np.sin(LON), np.sin(LAT)])
D = D / np.linalg.norm(D, axis=-1, keepdims=True)
Oh = O / np.linalg.norm(O)
A = np.arccos(np.clip(-(D @ Oh), -1, 1))
perp = D - (D @ Oh)[..., None] * Oh[None, None]; pn = np.linalg.norm(perp, axis=-1, keepdims=True)
e2 = np.where(pn > 1e-9, perp / np.maximum(pn, 1e-12), np.array([0, 0, 1.0]))
ai = np.interp(A, AL, np.arange(NA, dtype=np.float64))
phi = np.interp(ai, np.arange(NA), PHI); thr = THR[np.clip(np.round(ai).astype(int), 0, NA - 1)] & (A < math.pi / 2)
# final travel direction: the ray leaves along the radial direction at azimuth phi (measured from the camera side)
Dsky = np.cos(phi)[..., None] * Oh[None, None] + np.sin(phi)[..., None] * e2
# undeflected rays pointing away keep their own direction
Dsky = np.where((A >= math.pi / 2)[..., None], D, Dsky)


def sample(path, Dd):
    st = np.load(path, mmap_mode='r'); SH_, SW_ = st.shape[:2]
    lon = np.arctan2(Dd[..., 1], -Dd[..., 0]); lat = np.arcsin(np.clip(Dd[..., 2], -1, 1))
    sx = ((lon + np.pi) / (2 * np.pi) * SW_).astype(int) % SW_; sy = np.clip(((np.pi / 2 - lat) / np.pi * SH_).astype(int), 0, SH_ - 1)
    return np.asarray(st[sy, sx])[..., :3].astype(np.float32)


# rays that turned around come back out on our side heading along -radial at phi... their sky is in direction Dsky
near = sample(SKY_NEAR, Dsky); far = sample(SKY_FAR, Dsky) * FAR_GAIN
img = np.where(thr[..., None], far, near)
if SS > 1:
    img = img.reshape(H, SS, W, SS, 3).mean(axis=(1, 3))
np.save(OUT, img.astype(np.float32))
print("wh frame", OUT, img.shape, "LC", LC, "through-frac", float(thr.mean()))
