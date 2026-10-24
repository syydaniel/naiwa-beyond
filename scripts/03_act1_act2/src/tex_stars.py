"""HDR equirectangular star maps (static image: stars can never flicker).

usage: python3 tex_stars.py <seed> <out.npy> [W]
Milky-Way-like band with dust lanes and a bright core, coloured stars with a power-law brightness,
faint nebulae. Values are linear radiance; the brightest stars go to ~40 so bloom picks them up.
"""
import sys
import numpy as np
from scipy import ndimage

seed = int(sys.argv[1]); out = sys.argv[2]
W = int(sys.argv[3]) if len(sys.argv) > 3 else 8192
H = W // 2
rng = np.random.default_rng(seed)

# pixel directions (Blender equirect: u -> longitude, v -> latitude, +Z up)
lon = (np.arange(W) + 0.5) / W * 2 * np.pi - np.pi
lat = np.pi / 2 - (np.arange(H) + 0.5) / H * np.pi


def dirs(lon, lat):
    cl = np.cos(lat)
    return np.stack([cl * np.cos(lon), cl * np.sin(lon), np.sin(lat)], -1)


# ------------------------------------------------------------------ seamless 3D fbm sampled on the sphere
def fbm_sphere(D, octaves, base, gain=0.55, res=96, seed_off=0):
    r = np.random.default_rng(seed * 100 + seed_off)
    out = np.zeros(D.shape[:-1], np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        g = ndimage.gaussian_filter(r.standard_normal((res, res, res)).astype(np.float32), 1.2, mode="wrap")
        g /= g.std() + 1e-9
        f = base * 2 ** o
        P = (D * f * 0.5 + 0.5 * res) % res
        out += amp * ndimage.map_coordinates(g, [P[..., 0].ravel(), P[..., 1].ravel(), P[..., 2].ravel()],
                                             order=1, mode="grid-wrap").reshape(out.shape)
        tot += amp; amp *= gain
    return out / tot


# work at half resolution for the diffuse band / nebula, upsample later
h2, w2 = H // 2, W // 2
lon2 = (np.arange(w2) + 0.5) / w2 * 2 * np.pi - np.pi
lat2 = np.pi / 2 - (np.arange(h2) + 0.5) / h2 * np.pi
L2, B2 = np.meshgrid(lon2, lat2)
D2 = dirs(L2, B2).astype(np.float32)

# galactic frame: tilted great circle, core direction on it
ng = np.array([0.35, -0.42, 0.84]) if seed % 2 else np.array([-0.55, 0.20, 0.81])
ng /= np.linalg.norm(ng)
core = np.cross(ng, [0.0, 0.0, 1.0]); core /= np.linalg.norm(core)
gb = np.arcsin(np.clip(D2 @ ng, -1, 1))                 # galactic latitude
gc = np.arccos(np.clip(D2 @ core, -1, 1))               # angle to the core
clump = fbm_sphere(D2, 7, 6.0, gain=0.6, seed_off=1)
dust = fbm_sphere(D2, 7, 7.0, gain=0.62, seed_off=2)
neb = fbm_sphere(D2, 5, 1.6, seed_off=3)
neb2 = fbm_sphere(D2, 5, 2.2, seed_off=4)

width = np.radians(9.0) * (1 + 0.35 * clump)
band = np.exp(-(gb / width) ** 2)
bulge = np.exp(-(gc / np.radians(28)) ** 2) * np.exp(-(gb / np.radians(14)) ** 2)
glow = (0.010 * band + 0.030 * bulge) * np.clip(0.55 + 1.1 * clump, 0.03, 3.0) ** 1.5
lanes = np.clip((dust + 0.05) * 3.0, 0, 1) ** 1.5 * np.exp(-(gb / np.radians(5.0)) ** 2) * (0.5 + 0.5 * bulge / (bulge.max() + 1e-9))
absorb = np.exp(-3.2 * lanes)
glow *= absorb
warm = np.array([1.0, 0.86, 0.68]); cool = np.array([0.72, 0.80, 1.0])
mix = np.clip(bulge / (bulge.max() + 1e-9) * 1.4, 0, 1)[..., None]
img2 = glow[..., None] * (warm * mix + cool * (1 - mix))
# faint emission nebulae (red H-alpha / blue reflection), mostly near the band
nmask = np.clip(neb - 0.35, 0, None) ** 2 * (0.3 + band)
img2 += 0.008 * nmask[..., None] * np.array([1.0, 0.25, 0.3])
img2 += 0.005 * np.clip(neb2 - 0.4, 0, None)[..., None] ** 2 * (0.3 + band)[..., None] * np.array([0.3, 0.5, 1.0])
img2 += 0.0002                                                      # sky floor
img = np.stack([ndimage.zoom(img2[..., c], 2, order=1) for c in range(3)], -1).astype(np.float32)
img = img[:H, :W]
density = ndimage.zoom((0.25 + 1.6 * band + 2.5 * bulge) * absorb, 2, order=1)[:H, :W]
del D2, L2, B2

# ------------------------------------------------------------------ stars
N = 420000
u = rng.random(N); v = rng.random(N)
s_lon = u * 2 * np.pi - np.pi
s_lat = np.arcsin(2 * v - 1)
px = ((s_lon + np.pi) / (2 * np.pi) * W).astype(int) % W
py = np.clip(((np.pi / 2 - s_lat) / np.pi * H).astype(int), 0, H - 1)
keep = rng.random(N) < density[py, px] / density.max()
extra = rng.random(N) < 0.35                                        # uniform field stars as well
keep |= extra
s_lon, s_lat = s_lon[keep], s_lat[keep]
n = len(s_lon)
mag = 6.5 * rng.random(n) ** 0.45                                   # many faint, few bright
flux = 10 ** (-0.4 * (mag - 0.0)) * 2.2
flux[rng.random(n) < 0.0006] *= 25                                  # a handful of very bright stars
T = np.clip(rng.normal(6200, 2600, n), 2800, 16000)                 # colour temperature


def bb_rgb(T):
    t = T / 100.0
    r = np.where(t <= 66, 255, 329.7 * (t - 60) ** -0.1332)
    g = np.where(t <= 66, 99.47 * np.log(t) - 161.1, 288.1 * (t - 60) ** -0.0755)
    b = np.where(t >= 66, 255, np.where(t <= 19, 0, 138.5 * np.log(t - 10) - 305.0))
    c = np.clip(np.stack([r, g, b], -1), 0, 255) / 255.0
    c = c ** 2.2
    return c / c.max(-1, keepdims=True)


col = bb_rgb(T) * 0.55 + 0.45                                       # keep colours subtle
fx = (s_lon + np.pi) / (2 * np.pi) * W - 0.5
fy = (np.pi / 2 - s_lat) / np.pi * H - 0.5
sig_y = 0.55 + 0.35 * np.clip(np.log10(flux * 10 + 1), 0, 3)       # bright stars a touch larger
sig_x = sig_y / np.maximum(np.cos(s_lat), 0.08)
R = 4
for dy in range(-R, R + 1):
    for dx in range(-3 * R, 3 * R + 1):
        ix = np.floor(fx).astype(int) + dx
        iy = np.floor(fy).astype(int) + dy
        wx = np.exp(-0.5 * ((ix + 0.5 - fx - 0.5) / sig_x) ** 2)
        wy = np.exp(-0.5 * ((iy + 0.5 - fy - 0.5) / sig_y) ** 2)
        w = wx * wy / (2 * np.pi * sig_x * sig_y)
        ok = (iy >= 0) & (iy < H) & (w > 1e-5)
        for c in range(3):
            np.add.at(img[..., c], (iy[ok], ix[ok] % W), (flux * w * col[:, c])[ok])
# unresolved star clouds: sparse single-pixel grain following the band density
dn = density / density.max()
grain = rng.random((H, W), dtype=np.float32)
hit = grain < dn * 0.006
val = (rng.random(int(hit.sum()), dtype=np.float32) ** 3) * 0.12 + 0.01
gl = np.zeros((H, W), np.float32); gl[hit] = val
gl = ndimage.gaussian_filter(gl, 0.45)
img += gl[..., None] * np.array([1.0, 0.95, 0.88], np.float32)
del grain, gl
print("stars", n, "max", float(img.max()), "mean", float(img.mean()))
np.save(out, img.astype(np.float16))
