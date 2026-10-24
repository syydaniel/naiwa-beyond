"""In the Prologue P1 frames the main dust devil's column changes brightness in a single frame at 51, 77 and 80 (a
vertical band, deterministic: fresh single-frame renders are identical). The cause is an EEVEE volume-lighting step,
not the box walls, the swirl seam, cloud shadows, volumetric shadows or the volume slice count (all tested in
work/space/dry7/pro_*). Fix in 2D: each step D = F[k] - F[k-1], masked to where it is large (the band, not the slow
swirl), is faded in over N frames: F'[f] = F[f] - D * M * (1 - w_f). Originals are kept in work/a12/p1_pop_orig/.
env POPS (frames, default 51,77,80), NFADE (N, default 10). Run with python3; then rebuild Act 1 (assemble_act1_v4.py)
and the full cut."""
import os, shutil
import numpy as np
from PIL import Image, ImageFilter
R = "~/Movies/NAIWA_BEYOND"; D_ = f"{R}/frames/v5/PRO/00_CAM_P1"; BK = f"{R}/work/a12/p1_pop_orig"
POPS = [int(x) for x in os.environ.get("POPS", "51,77,80").split(",")]; N = int(os.environ.get("NFADE", "10"))
BOX = (560, 0, 1180, 520)                                                # the devil's region (x0, y0, x1, y1)
os.makedirs(BK, exist_ok=True)


def path(f):
    return f"{D_}/f_{f:04d}.png"


def load(f):
    src = f"{BK}/f_{f:04d}.png" if os.path.exists(f"{BK}/f_{f:04d}.png") else path(f)   # always from the originals
    return np.asarray(Image.open(src).convert("RGB"), dtype=np.float32)


touched = sorted({f for k in POPS for f in range(k, k + N)})
for f in touched:
    if not os.path.exists(f"{BK}/f_{f:04d}.png"):
        shutil.copy2(path(f), f"{BK}/f_{f:04d}.png")
out = {f: load(f) for f in touched}
for k in POPS:
    d = load(k) - load(k - 1)
    lum = np.abs(d).mean(axis=2)
    m = np.clip((lum - 1.5) / 3.0, 0.0, 1.0)
    box = np.zeros_like(m); x0, y0, x1, y1 = BOX; box[y0:y1, x0:x1] = 1.0; m *= box
    mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(8))
    m = np.asarray(mi, dtype=np.float32)[..., None] / 255.0
    for f in range(k, k + N):
        w = (f - k + 1) / (N + 1.0)
        out[f] = out[f] - d * m * (1.0 - w)
    print("pop", k, "band px", int((m[..., 0] > 0.5).sum()), "mean |step| in band", round(float(lum[m[..., 0] > 0.5].mean()) if (m[..., 0] > 0.5).any() else 0.0, 2))
mode = Image.open(f"{BK}/f_{touched[0]:04d}.png").mode
for f, a in out.items():
    im = Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), "RGB")
    if mode == "RGBA":
        im = im.convert("RGBA")
    im.save(path(f))
print("faded", len(touched), "frames:", touched[0], "..", touched[-1])
