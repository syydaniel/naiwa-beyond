"""The strips run smoothly: frames 47.5-104.5 s of the page rendered at 72 fps, three sub-frames (t - 1/72, t, t + 1/72) averaged into each
24 fps frame = a camera shutter of ~1/36 s, so the continuous scroll does not judder. Overwrites work/credits_live/full/main/<f>.png in that range."""
import os, numpy as np
from PIL import Image
F = "~/Movies/NAIWA_BEYOND/work/credits_live/full"; A, B = 47.5, 104.5
n = int(round((B - A) * 24))
for j in range(n):
    f = int(round(A * 24)) + j; ims = [np.asarray(Image.open(f"{F}/main_sub/{3 * j + k:04d}.png").convert("RGB"), np.float32) for k in (0, 1, 2)]
    Image.fromarray(((ims[0] + 2 * ims[1] + ims[2]) / 4).round().astype(np.uint8)).save(f"{F}/main/{f:04d}.png")
print("blended", n, "frames")
