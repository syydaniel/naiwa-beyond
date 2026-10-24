"""Act 2 shot 7d (Naiwa's eye, 1361-1400): after fix_act2_7d.py the blink snaps open -> closed (1386-1388) -> open
(1389) with no lid in between, a pop in an extreme close-up. The render's own half-lid frames (1385, 1388) are among the
bad frames (the eye at a drifting second position / size), so they cannot be re-used. Here the in-between frames are
built as a lid wipe: the closed lid (a good closed frame) above a curved lid line, the open eye (a good open frame)
below it, with a soft lid shadow on the eyeball. Closing 1385 (lid ~55 % down), opening 1388 (lid ~65 % down: the
eye opens a little slower than it closes). -> frames/v5/A2/1361_CAM_7d_fix2 (a copy of _fix with these frames)."""
import os, shutil
import numpy as np
from PIL import Image, ImageFilter
R = "~/Movies/NAIWA_BEYOND"; SRC = f"{R}/frames/v5/A2/1361_CAM_7d_fix"; OUT = f"{R}/frames/v5/A2/1361_CAM_7d_fix2"
os.makedirs(OUT, exist_ok=True)
for f in range(1361, 1401):
    shutil.copy(f"{SRC}/f_{f:04d}.png", f"{OUT}/f_{f:04d}.png")
RAW = f"{R}/frames/v4/A2/1361_CAM_7d"
img = lambda d, f: np.asarray(Image.open(f"{d}/f_{f:04d}.png").convert("RGB"), dtype=np.float32)
# the eye opening in the good frames (iris box, measured): x 832-1376, y 94-738 -> centre and radii
CX, CY, RX, RY = 1104.0, 416.0, 290.0, 345.0
H, W = 804, 1920
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def wipe(closed, opened, frac):
    """lid edge = the arc that the lid's rim follows across the eye, frac of the way down the opening"""
    u = np.clip((xx - CX) / RX, -1.0, 1.0)
    edge = CY - RY + 2.0 * RY * frac + 0.22 * RY * (1.0 - u * u)          # sags a little in the middle
    diff = np.abs(closed - opened).max(axis=2) > 10.0                        # only where the eye / lid actually differ
    diff = np.asarray(Image.fromarray((diff * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3)), dtype=np.float32) / 255.0
    lid = (yy < edge).astype(np.float32)
    m = np.asarray(Image.fromarray((lid * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)), dtype=np.float32) / 255.0
    m = (m * diff)[..., None]
    out = closed * m + opened * (1.0 - m)
    o = opened
    eyeball = ((o[..., 1] > o[..., 0] + 8) | (o.mean(axis=2) < 40)).astype(np.float32)   # iris / pupil under the lid
    eyeball = np.asarray(Image.fromarray((eyeball * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), dtype=np.float32) / 255.0
    band = np.clip(1.0 - np.abs(yy - (edge + 14.0)) / 22.0, 0.0, 1.0) * (yy > edge) * eyeball   # the lid's shadow
    out *= (1.0 - 0.45 * band)[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


wipe(img(RAW, 1386), img(RAW, 1384), 0.55).save(f"{OUT}/f_1385.png")
wipe(img(RAW, 1387), img(RAW, 1389), 0.65).save(f"{OUT}/f_1388.png")
print("7d blink in-betweens written:", OUT)
