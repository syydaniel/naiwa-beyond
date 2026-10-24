"""Add a galaxy band to the star skies (so the distant sky carries texture). Source: the ESO Milky Way
panorama (assets/sky/eso0932a.tif, ESO/S. Brunier, CC BY 4.0: credit in the end titles). The point stars are removed
(median filter) so only the diffuse glow and the dust lanes remain; our own sharp star field stays on top.
Near side (home, tex/sky_home_mw.npy): the band crosses behind the wormhole (dead ahead, 3 deg down in the tracer frame)
tilted 30 deg, the bulge 35 deg up-left along it, so the throat lenses the band into arcs.
Far side (Gargantua's galaxy, tex/sky_far_mw.npy): a different cut of the band, tilted the other way and colder
(teal/violet), crossing behind the black hole (also dead ahead in its frame).
Tracer equirect convention: D = (-cos lat cos lon, cos lat sin lon, sin lat), rows top-down."""
import math, numpy as np
from PIL import Image
from scipy import ndimage
R_ = "~/Movies/NAIWA_BEYOND"
Image.MAX_IMAGE_PIXELS = None
pan = np.asarray(Image.open(f"{R_}/assets/sky/eso0932a.tif").convert("RGB")).astype(np.float32) / 255.0
pan = np.where(pan <= 0.04045, pan / 12.92, ((pan + 0.055) / 1.055) ** 2.4)                     # sRGB -> linear
pan = 0.45 * pan + 0.55 * np.stack([ndimage.grey_opening(pan[..., c], size=(3, 3)) for c in range(3)], -1)   # point stars damped, structure kept
PH, PW = pan.shape[:2]
print("panorama", pan.shape, "max", pan.max(), "mean", pan.mean())


def frame(d_centre_band, tilt_deg, core_along_deg):
    e1 = np.array(d_centre_band, float); e1 /= np.linalg.norm(e1)
    left, up = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
    t = math.cos(math.radians(tilt_deg)) * left + math.sin(math.radians(tilt_deg)) * up
    t -= e1 * (t @ e1); t /= np.linalg.norm(t)
    n = np.cross(e1, t); n /= np.linalg.norm(n)
    c = math.cos(math.radians(core_along_deg)) * e1 + math.sin(math.radians(core_along_deg)) * t
    gy = np.cross(n, c)
    return np.stack([c, gy, n])                    # rows: galactic x (core), y, z (pole)


# only the band (our own sharp star field covers the rest of the sky)
_lat = (0.5 - (np.arange(PH) + 0.5) / PH) * 180.0
pan *= np.exp(-(np.abs(_lat) / 22.0) ** 3)[:, None, None]


def sample(G):
    lon = np.arctan2(G[..., 1], G[..., 0]); lat = np.arcsin(np.clip(G[..., 2], -1, 1))
    x = (0.5 - lon / (2 * np.pi)) * PW - 0.5; y = (0.5 - lat / np.pi) * PH - 0.5
    x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64); fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    x0 %= PW; x1 = (x0 + 1) % PW; y0c = np.clip(y0, 0, PH - 1); y1c = np.clip(y0 + 1, 0, PH - 1)
    return (pan[y0c, x0] * (1 - fx) + pan[y0c, x1] * fx) * (1 - fy) + (pan[y1c, x0] * (1 - fx) + pan[y1c, x1] * fx) * fy


def build(base, out, Rg, gain, tint, desat=0.0):
    src = np.load(f"{R_}/tex/{base}", mmap_mode='r'); H, W = src.shape[:2]
    dst = np.lib.format.open_memmap(f"{R_}/tex/{out}", mode='w+', dtype=np.float16, shape=(H, W, 3))
    lon = (np.arange(W) + 0.5) / W * 2 * np.pi - np.pi
    for r0 in range(0, H, 512):
        lat = np.pi / 2 - (np.arange(r0, min(H, r0 + 512)) + 0.5) / H * np.pi
        LON, LAT = np.meshgrid(lon, lat)
        D = np.dstack([-np.cos(LAT) * np.cos(LON), np.cos(LAT) * np.sin(LON), np.sin(LAT)])
        g = sample(D @ Rg.T)
        if desat:
            lum = g.mean(-1, keepdims=True); g = g * (1 - desat) + lum * desat
        dst[r0:r0 + len(lat)] = (np.asarray(src[r0:r0 + len(lat)]).astype(np.float32) + g * gain * np.array(tint)).astype(np.float16)
    dst.flush(); print("wrote", out)


WH = (0.0, -math.cos(math.radians(3)), -math.sin(math.radians(3)))
build("sky_home.npy", "sky_home_mw.npy", frame(WH, 30.0, 35.0), 0.07, (1.0, 0.97, 0.92))
BH = (0.0, -math.cos(math.radians(6)), -math.sin(math.radians(6)))
build("sky_far.npy", "sky_far_mw.npy", frame(BH, -38.0, 140.0), 0.09, (0.70, 0.92, 1.30), desat=0.25)
