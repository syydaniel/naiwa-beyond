"""Paint the rocket body and the flame core out of plate 22 (keeps clouds, sun and the lower smoke trail).
-> tex/gpt3/22_sky_trailonly.png ; prints the painted nozzle pixel and trail axis for the S05b camera solve."""
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
src = np.asarray(Image.open("tex/gpt3/22_dust_sky_rocket_trail.png").convert("RGB")).astype(np.float32) / 255
H, W, _ = src.shape
lum = src @ np.array([0.2126, 0.7152, 0.0722], np.float32)
# rocket body: dark thin shape above the flame (box search)
bx0, bx1, by0, by1 = 880, 950, 150, 240
sub = lum[by0:by1, bx0:bx1]
body = np.zeros_like(lum, bool)
loc_bg = ndimage.median_filter(lum, size=25)
dark = (loc_bg - lum) > 0.10
body[by0:by1, bx0:bx1] = dark[by0:by1, bx0:bx1]
body = ndimage.binary_dilation(body, iterations=6)
ys, xs = np.nonzero(body)
print("body px", body.sum(), "bbox", xs.min(), xs.max(), ys.min(), ys.max())
# flame core: brightest connected blob starting right below the body
core = np.zeros_like(lum, bool)
cy0 = ys.max() - 6
win = lum[cy0:cy0 + 150, 840:960]
thr = np.percentile(lum[cy0:cy0 + 150, 840:960], 90)
core[cy0:cy0 + 150, 840:960] = win > max(thr, 0.80)
core = ndimage.binary_closing(core, iterations=3)
lab, n = ndimage.label(core)
if n:
    # keep the blob touching the nozzle
    nz = (int(np.median(xs[ys > ys.max() - 4])), ys.max())
    keep = lab[min(H - 1, nz[1] + 3), nz[0]] or np.bincount(lab.ravel())[1:].argmax() + 1
    core = lab == keep
core = ndimage.binary_dilation(core, iterations=6)
cys, cxs = np.nonzero(core)
print("core px", core.sum(), "bbox", cxs.min(), cxs.max(), cys.min(), cys.max())
nozzle = (float(np.median(xs[ys > ys.max() - 6])), float(ys.max() - 4))
tip = (float(np.median(xs[ys < ys.min() + 6])), float(ys.min() + 3))
print("NOZZLE", nozzle, "TIP", tip)
out = src.copy()
# flame core -> recoloured as sunlit smoke (keeps the shape and detail, loses the glow); colour from the trail just below
ring = np.zeros_like(core); ring[cys.max() + 5:cys.max() + 70, cxs.min() - 25:cxs.max() + 25] = True
ring &= ~core
tc = np.median(src[ring], axis=0)
hp = lum - ndimage.gaussian_filter(lum, 5)
smoke = tc[None, None, :] * (0.92 + 1.6 * hp[..., None])
# taper: the very top of the old column thins out into the sky (the rocket has left it)
yy = np.arange(H)[:, None].astype(np.float32)
thin = np.clip((yy - cys.min()) / 45.0, 0, 1)[..., None]
sky = ndimage.gaussian_filter(src, (25, 25, 0))
smoke = sky * (1 - thin) + smoke * thin
soft = ndimage.gaussian_filter(core.astype(np.float32), 4)[..., None]
out = out * (1 - soft) + smoke * soft
# body -> diffusion fill from the surroundings + matching grain
m = body.copy()
fill = out.copy()
for _ in range(900):
    blur = ndimage.uniform_filter(fill, size=(3, 3, 1))
    fill[m] = blur[m]
rng = np.random.default_rng(3)
grain = ndimage.gaussian_filter(rng.normal(0, 0.012, out.shape[:2]), 0.7)[..., None]
sb = ndimage.gaussian_filter(body.astype(np.float32), 1.5)[..., None]
out = out * (1 - sb) + (fill + grain) * sb
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save("tex/gpt3/22_sky_trailonly.png")
Image.fromarray((np.clip(np.concatenate([src[120:420, 780:1040], out[120:420, 780:1040]], 1), 0, 1) * 255).astype(np.uint8)).resize((1040, 600)).save("previews/plate22_clean_check.png")
