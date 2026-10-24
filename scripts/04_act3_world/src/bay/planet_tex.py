"""The giant of 《奶蛙·彼岸》: a fictional gas giant built from REAL cloud turbulence (Solar System Scope Jupiter map,
CC BY 4.0, assets/planet_tex/SOURCE.txt) so the detail is physically right, but with its own band layout and chemistry:
  - latitudes remapped (a wide teal equatorial zone, belts moved and re-weighted), each band shifted in longitude
    (differential rotation) so no Jupiter feature sits where it was;
  - recoloured by latitude: the luminance of the real clouds indexes a dark->light colour pair per band (teal equator,
    violet / indigo belts, amber and cream zones, dusky rose, indigo poles), south differs from north;
  - a superstorm (a swirl remap of the local turbulence, lifted to white-lilac with a dark collar) + a string of pearls;
  - ring strip: the real ring brightness profile, re-gapped (more, sharper gaps) and recoloured icy blue-white with a
    dusty rose inner ring.
Run with tools_venv/cv/bin/python. -> assets/planet_tex/giant_albedo_v1.png (4096x2048), giant_ring_v1.png (4096x8 RGBA)"""
import numpy as np, cv2
R = "~/Movies/NAIWA_BEYOND/assets/planet_tex"
src = cv2.cvtColor(cv2.imread(f"{R}/8k_jupiter.jpg"), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
H, W = src.shape[:2]
lum = (0.30 * src[..., 0] + 0.59 * src[..., 1] + 0.11 * src[..., 2])

# ---------------------------------------------------------------- latitude remap + differential longitude shift
out_lat = np.linspace(90, -90, H)                                  # row 0 = north pole
ctrl_o = np.array([0, 14, 30, 50, 70, 90.0])                       # output |lat| -> source |lat|
ctrl_s = np.array([0, 7, 22, 40, 60, 90.0])
src_lat = np.sign(out_lat) * np.interp(np.abs(out_lat), ctrl_o, ctrl_s)
src_lat = -src_lat                                                  # flip N/S: Jupiter's southern features go north
src_row = (90 - src_lat) / 180 * (H - 1)
shift = (0.13 * np.sin(np.radians(out_lat) * 3) + 0.07 * np.sin(np.radians(out_lat) * 7 + 1.0)) * W
mx = (np.arange(W)[None, :] + shift[:, None]) % W
my = np.repeat(src_row[:, None], W, 1)
lumr = cv2.remap(lum, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)

# ---------------------------------------------------------------- band-normalised detail
rowm = cv2.GaussianBlur(lumr.mean(1, keepdims=True).repeat(8, 1), (0, 0), sigmaX=0.1, sigmaY=6)[:, :1]
rows = np.sqrt(cv2.GaussianBlur(((lumr - rowm) ** 2).mean(1, keepdims=True).repeat(8, 1), (0, 0), sigmaX=0.1, sigmaY=6)[:, :1]) + 1e-3
local = (lumr - rowm) / rows * 0.17 + 0.5                         # turbulence, every band at the same contrast
glob = (lumr - lumr.mean()) / lumr.std() * 0.16 + 0.5               # keeps the belt / zone brightness rhythm
t = np.clip(0.6 * local + 0.4 * glob, 0, 1)

# ---------------------------------------------------------------- palette by latitude: (lat, dark rgb, light rgb)
# warm body (pops against the blue sky: complementary), cool accents: a teal equatorial jet, violet polar hoods
north = [(0, (0.46, 0.36, 0.26), (0.98, 0.92, 0.80)), (4, (0.05, 0.30, 0.32), (0.45, 0.92, 0.86)),
         (8, (0.40, 0.30, 0.22), (0.97, 0.88, 0.72)), (17, (0.30, 0.13, 0.06), (0.86, 0.50, 0.26)),
         (25, (0.48, 0.40, 0.30), (0.99, 0.95, 0.86)), (34, (0.22, 0.10, 0.06), (0.74, 0.42, 0.26)),
         (44, (0.44, 0.38, 0.28), (0.95, 0.90, 0.78)), (56, (0.24, 0.14, 0.12), (0.72, 0.52, 0.46)),
         (68, (0.14, 0.10, 0.18), (0.52, 0.44, 0.62)), (90, (0.08, 0.07, 0.14), (0.38, 0.34, 0.52))]
south = [(0, (0.46, 0.36, 0.26), (0.98, 0.92, 0.80)), (4, (0.05, 0.28, 0.32), (0.42, 0.90, 0.88)),
         (8, (0.40, 0.30, 0.22), (0.96, 0.88, 0.74)), (17, (0.26, 0.11, 0.06), (0.80, 0.46, 0.24)),
         (26, (0.50, 0.42, 0.32), (0.99, 0.96, 0.88)), (35, (0.28, 0.16, 0.10), (0.82, 0.56, 0.38)),
         (46, (0.42, 0.36, 0.28), (0.93, 0.88, 0.78)), (58, (0.18, 0.12, 0.16), (0.62, 0.48, 0.58)),
         (70, (0.12, 0.09, 0.17), (0.48, 0.42, 0.60)), (90, (0.08, 0.07, 0.14), (0.38, 0.34, 0.52))]
def pal(table, lat):
    la = np.array([p[0] for p in table], float)
    d = np.stack([np.interp(lat, la, [p[1][c] for p in table]) for c in range(3)], -1)
    l = np.stack([np.interp(lat, la, [p[2][c] for p in table]) for c in range(3)], -1)
    return d, l
dN, lN = pal(north, np.abs(out_lat)); dS, lS = pal(south, np.abs(out_lat))
wN = np.clip(out_lat / 4 + 0.5, 0, 1)[:, None]                     # blend across the equator
dark = dN * wN + dS * (1 - wN); light = lN * wN + lS * (1 - wN)
img = dark[:, None, :] + (light - dark)[:, None, :] * (t[..., None] ** 0.9)
# keep a little of the real colour variation (chromophore patches), recoloured toward the band hue
srcr = cv2.remap(src, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)
chroma = srcr - srcr.mean(-1, keepdims=True)
img = np.clip(img + 0.15 * chroma[..., ::-1], 0, 1)


# ---------------------------------------------------------------- storms: swirl remaps of the local turbulence
def swirl(img, lat, lon, rad_deg, turns, lift, collar, tint):
    cy = (90 - lat) / 180 * (H - 1); cx = lon * W; r = rad_deg / 180 * H
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - cx + W / 2) % W - W / 2; dy = yy - cy
    ex = dx / 1.7                                                  # storms are wider than tall
    d = np.sqrt(ex ** 2 + dy ** 2) / r
    ang = turns * 2 * np.pi * np.clip(1 - d, 0, 1) ** 2
    ca, sa = np.cos(ang), np.sin(ang)
    sx = cx + (ex * ca - dy * sa) * 1.7; sy = cy + ex * sa + dy * ca
    out = cv2.remap(img.astype(np.float32), (sx % W).astype(np.float32), np.clip(sy, 0, H - 1).astype(np.float32), cv2.INTER_CUBIC)
    core = np.clip(1 - d, 0, 1) ** 0.7
    ring = np.exp(-((d - 1.0) / 0.12) ** 2)
    out = out * (1 - lift * core[..., None]) + np.array(tint)[None, None, :] * (lift * core[..., None]) * (0.75 + 0.5 * out.mean(-1, keepdims=True))
    out = out * (1 - collar * ring[..., None])
    m = (d < 1.35)[..., None]
    return np.where(m, out, img)


def magnify(img, lat, lon, rad_deg, k, aspect, lift, tint):
    """enlarge a real storm k times inside an ellipse (smooth hand-over to the surroundings) and lift its colours"""
    cy = (90 - lat) / 180 * (H - 1); cx = lon * W; r = rad_deg / 180 * H
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - cx + W / 2) % W - W / 2; dy = yy - cy
    d = np.sqrt((dx / aspect) ** 2 + dy ** 2) / r
    sm = np.clip((d - 0.55) / 0.45, 0, 1); sm = sm * sm * (3 - 2 * sm)
    f = 1 / k + (1 - 1 / k) * sm
    out = cv2.remap(img.astype(np.float32), ((cx + dx * f) % W).astype(np.float32), np.clip(cy + dy * f, 0, H - 1).astype(np.float32), cv2.INTER_CUBIC)
    core = np.clip(1 - d / 0.8, 0, 1) ** 0.8
    lum_ = out.mean(-1, keepdims=True)
    out = out * (1 - lift * core[..., None]) + np.array(tint)[None, None, :] * (0.55 + 0.8 * lum_) * (lift * core[..., None])
    return np.where((d < 1.0)[..., None], out, img)


# the superstorm: the real great storm (flipped to 27.4 N, lon 0.301 by the remap above), 1.9x larger, white-lilac core
img = magnify(img, 27.4, 0.301, 3.6, 1.9, 1.75, 0.6, (0.92, 0.86, 1.0))
for k in range(6):                                                             # string of pearls
    img = swirl(img, -41.0, 0.18 + 0.045 * k, 1.3, 1.2, 0.45, 0.25, (0.95, 0.95, 0.92))
# poles: slightly darker and hazier (seen at grazing angles anyway)
pol = np.clip((np.abs(out_lat) - 62) / 25, 0, 1)[:, None, None]
img = img * (1 - 0.35 * pol) + np.array([0.20, 0.22, 0.40])[None, None, :] * 0.35 * pol
cv2.imwrite(f"{R}/giant_albedo_v1.png", cv2.cvtColor((np.clip(img, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR))

# ---------------------------------------------------------------- rings
ring = cv2.imread(f"{R}/8k_saturn_ring_alpha.png", cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0   # BGRA
prof_a = ring[:, :, 3].mean(0); prof_c = ring[:, :, :3][:, :, ::-1].mean(0)
n = 4096; u = np.linspace(0, 1, n)
su = u ** 0.92                                                     # stretch the inner part a little
a = np.interp(su, np.linspace(0, 1, len(prof_a)), prof_a)
lum_r = np.interp(su, np.linspace(0, 1, len(prof_a)), prof_c.mean(1))
for g, w, dpt in ((0.18, 0.004, 0.9), (0.33, 0.006, 0.8), (0.47, 0.003, 0.95), (0.71, 0.0025, 0.9), (0.80, 0.008, 0.85), (0.93, 0.003, 0.9)):
    a *= 1 - dpt * np.exp(-((u - g) / w) ** 2)                     # extra sharp gaps (shepherd moonlets)
fine = np.cumsum(np.random.default_rng(3).normal(0, 1, n)); fine = (fine - np.convolve(fine, np.ones(64) / 64, 'same'))
a *= np.clip(1 + 0.12 * fine / (np.abs(fine).max() + 1e-6), 0.7, 1.2)  # ringlet structure
a = np.clip(a * 0.72, 0, 1) ** 1.15
icy = np.array([0.80, 0.88, 0.98]); dust = np.array([0.80, 0.58, 0.55])
mixw = np.clip((u - 0.05) / 0.25, 0, 1)[:, None]
col = (dust * (1 - mixw) + icy * mixw) * (0.65 + 0.5 * (lum_r / (lum_r.max() + 1e-6)))[:, None]
strip = np.concatenate([np.clip(col, 0, 1), a[:, None]], 1)
strip = np.repeat(strip[None, :, :], 8, 0)
cv2.imwrite(f"{R}/giant_ring_v1.png", (np.clip(strip[..., [2, 1, 0, 3]], 0, 1) * 255).astype(np.uint8))
print("giant_albedo_v1.png", img.shape, "giant_ring_v1.png", strip.shape)
