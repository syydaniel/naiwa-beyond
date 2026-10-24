"""LOTUS emblem mask with rounded petals (lotus_emblem_v3.png). Ogee-pointed petal tips make the dark red 7-petal fan
read as a spiky leaf up close, so the petals here are drawn like the film's lotus (lotus_exact.petal2): spoon-shaped,
narrow at the claw, widest at ~60 %, broad ROUNDED tips, the outer pairs flaring and curling up a little, neighbours
overlapping (drawn back to front with a thin gap line), a small seed-pod crown between the inner petals. The frame is
the same as in emblem_mask.py (2048 px square, same base point, same overall width / height), so the small far-away
emblems look the same. R = sharp mask, G = blurred mask (edge proximity, for paint wear).
-> tex/emblem/lotus_emblem_v3.png + _preview. Run with python3 (Pillow + numpy)."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
R = "~/Movies/NAIWA_BEYOND"; OUT = f"{R}/tex/emblem"; os.makedirs(OUT, exist_ok=True)
N = 2048; SS = 2
W = N * SS
img = Image.new("L", (W, W), 0); d = ImageDraw.Draw(img)
base = (W * 0.5, W * 0.80)


def petal(angle_deg, length, width, curl=0.0, steps=120):
    """one petal: an almond / obovate outline (convex sides all the way, widest at ~55 %, a soft blunt point, never a
    concave ogee tip) along an axis that bends by `curl` (rad; + = the tip turns back up toward vertical)"""
    a0 = math.radians(angle_deg); left, right = [], []
    x, y = base; ang = a0; ds = length / steps
    for k in range(steps + 1):
        t = k / steps
        w = width * max(0.0, math.sin(math.pi * t ** 1.15)) ** 0.8
        ax, ay = math.sin(ang), -math.cos(ang); px, py = -ay, ax
        left.append((x + px * w, y + py * w)); right.append((x - px * w, y - py * w))
        x += ax * ds; y += ay * ds
        if a0 != 0:
            ang -= curl * math.copysign(1.0, a0) * (1.0 / steps) * (0.2 + 1.6 * t)
    return left + right[::-1]


L = W * 0.62
#        angle, length, width, curl (outer pairs turn their tips back up)
specs = [(0, 1.00, 0.150, 0.0), (-29, 0.86, 0.140, 0.10), (29, 0.86, 0.140, 0.10),
         (-60, 0.68, 0.124, 0.28), (60, 0.68, 0.124, 0.28), (-98, 0.50, 0.100, 0.62), (98, 0.50, 0.100, 0.62)]
order = [5, 6, 3, 4, 1, 2, 0]
gap = W * 0.0075
for i in order:
    ang, ln, wd, cu = specs[i]
    poly = petal(ang, L * ln, L * wd, cu)
    d.polygon(poly, fill=255)
    d.line(poly + [poly[0]], fill=0, width=int(gap))
d.ellipse([base[0] - W * 0.04, base[1] - W * 0.03, base[0] + W * 0.04, base[1] + W * 0.04], fill=255)
img = img.resize((N, N), Image.LANCZOS)
m = np.asarray(img).astype(np.float32) / 255.0
soft = np.asarray(img.filter(ImageFilter.GaussianBlur(N * 0.012))).astype(np.float32) / 255.0
rgb = np.dstack([m, soft, np.zeros_like(m)])
Image.fromarray((rgb * 255).astype(np.uint8)).save(f"{OUT}/lotus_emblem_v3.png")
prev = np.ones((N, N, 3), np.float32) * np.array([0.86, 0.87, 0.88])
prev = prev * (1 - m[..., None]) + np.array([0.62, 0.16, 0.12]) * m[..., None]
Image.fromarray((prev * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(f"{OUT}/lotus_emblem_v3_preview.png")
print("wrote", f"{OUT}/lotus_emblem_v3.png")
