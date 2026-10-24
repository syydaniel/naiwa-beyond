"""Compare model silhouettes (front / side / back) against the reference sheet."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
import naiwa_sdf as N

D = sys.argv[1] if len(sys.argv) > 1 else "."
S = np.load(f"{D}/sdf.npy")
m = json.load(open(f"{D}/sdf_meta.json"))
N.EYE["E"] = np.array(m["eye"]["E"]); N.EYE["g"] = np.array(m["eye"]["g"])
lo, vox, SY = np.array(m["lo"]), m["vox"], m["SY"]
occ = S < 0
# eyeballs
g = N.Grid()
for side in (1, -1):
    E, gd = N.eye_frame(side)
    sl, X, Y, Z = g.box(E - 9, E + 9)
    occ[sl] |= N.sd_sphere(X, Y, Z, E, N.P["eye"]["R"]) < 0

front = occ.any(axis=1)  # (x, z)
side = occ.any(axis=0)   # (y, z)

ref = np.asarray(Image.open(f"{D}/crop_prop.png").convert("HSV")).astype(float)
fig = (ref[..., 1] / 255 > 0.28) & (ref[..., 2] / 255 > 0.2)
fig = ndimage.binary_fill_holes(ndimage.binary_closing(fig, iterations=2))

PX = 4  # px per mm in output


def ref_mask(x0, x1, cx, bot, s, ysc):
    """reference mask resampled to model grid coords (horizontal axis, z)."""
    hs = lo[0] + np.arange(S.shape[0]) * vox
    zs = lo[2] + np.arange(S.shape[2]) * vox
    Hh, Zz = np.meshgrid(hs, zs, indexing="ij")
    px = cx + Hh / ysc * s
    py = bot - Zz * s
    ok = (px >= x0) & (px < x1) & (py >= 0) & (py < fig.shape[0])
    out = np.zeros_like(ok)
    out[ok] = fig[py[ok].astype(int), px[ok].astype(int)]
    return out


rf = ref_mask(240, 690, 453, 643, 3.472, 1.0)
rs = ref_mask(700, 1100, 898, 648, 3.483, SY)


def panel(model, refm, title):
    iou = (model & refm).sum() / (model | refm).sum()
    img = np.full(model.shape + (3,), 255, np.uint8)
    img[model & refm] = (120, 170, 235)
    img[model & ~refm] = (40, 90, 220)     # model only: dark blue
    img[~model & refm] = (240, 120, 110)   # ref only: red
    img = np.transpose(img, (1, 0, 2))[::-1]  # z up
    im = Image.fromarray(img).resize((img.shape[1] * PX // 2, img.shape[0] * PX // 2), Image.NEAREST)
    d = ImageDraw.Draw(im)
    for zmm in range(0, 181, 10):
        y = im.height - int((zmm - lo[2]) / vox * PX / 2)
        d.line([(0, y), (12, y)], fill=(0, 0, 0))
        d.text((14, y - 6), str(zmm), fill=(0, 0, 0))
    d.text((20, 10), f"{title} IoU={iou:.3f}", fill=(0, 0, 0))
    return im, iou


a, i1 = panel(front, rf, "FRONT")
b, i2 = panel(side, rs, "SIDE (front=left)")
c = Image.new("RGB", (a.width + b.width, a.height), "white")
c.paste(a, (0, 0)); c.paste(b, (a.width, 0))
c.save(f"{D}/sil.png")
print(f"IoU front {i1:.3f} side {i2:.3f}")
