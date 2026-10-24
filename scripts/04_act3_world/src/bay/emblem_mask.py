"""LOTUS emblem mask (lotus_emblem_v2.png): a clean flat mark (no painted light or shadow), drawn from smooth petal curves.
Sacred lotus (Nelumbo): broad boat-shaped petals with a soft point, seven in a fan (a tall central petal, two pairs of
side petals, one low pair), thin gaps between them. R = sharp mask, G = blurred mask (edge proximity, for paint wear).
-> tex/emblem/lotus_emblem_v2.png (2048 px) and a preview. Run with python3 (Pillow + numpy)."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
R = "~/Movies/NAIWA_BEYOND"; OUT = f"{R}/tex/emblem"; os.makedirs(OUT, exist_ok=True)
N = 2048; SS = 2                                                    # supersample for clean anti-aliasing
W = N * SS
img = Image.new("L", (W, W), 0); d = ImageDraw.Draw(img)
base = (W * 0.5, W * 0.80)                                          # where the petals spring from


def petal(angle_deg, length, width, bend=0.0, steps=90):
    """closed polygon of one petal: a pointed oval swept along a gently bent axis"""
    a = math.radians(angle_deg); ax, ay = math.sin(a), -math.cos(a)  # 0 deg = straight up
    px, py = -ay, ax
    left, right = [], []
    for k in range(steps + 1):
        t = k / steps
        # half-width profile: full and round low down, tapering to a soft point (lotus petal)
        w = width * (math.sin(math.pi * t) ** 0.8) * (1.0 - t ** 3) ** 0.6     # widest ~40 %, an ogee-pointed tip
        w = max(0.0, w)
        off = bend * length * (t * t) * 0.25                         # the tip leans outward a little
        cx = base[0] + ax * length * t + px * off; cy = base[1] + ay * length * t + py * off
        left.append((cx + px * w, cy + py * w)); right.append((cx - px * w, cy - py * w))
    return left + right[::-1]


L = W * 0.62
specs = [(0, 1.00, 0.170, 0.0), (-27, 0.84, 0.160, 0.0), (27, 0.84, 0.160, 0.0),
         (-55, 0.64, 0.140, 0.0), (55, 0.64, 0.140, 0.0), (-83, 0.44, 0.115, 0.0), (83, 0.44, 0.115, 0.0)]
order = [5, 6, 3, 4, 1, 2, 0]                                       # back petals first
gap = W * 0.0065
for i in order:
    ang, ln, wd, bd = specs[i]
    poly = petal(ang, L * ln, L * wd, bd)
    # a thin dark gap around each petal drawn over the ones behind it keeps them readable
    d.polygon(poly, fill=255)
    d.line(poly + [poly[0]], fill=0, width=int(gap))
d.ellipse([base[0] - W * 0.035, base[1] - W * 0.03, base[0] + W * 0.035, base[1] + W * 0.035], fill=255)
img = img.resize((N, N), Image.LANCZOS)
m = np.asarray(img).astype(np.float32) / 255.0
soft = np.asarray(img.filter(ImageFilter.GaussianBlur(N * 0.012))).astype(np.float32) / 255.0
rgb = np.dstack([m, soft, np.zeros_like(m)])
Image.fromarray((rgb * 255).astype(np.uint8)).save(f"{OUT}/lotus_emblem_v2.png")
prev = np.ones((N, N, 3), np.float32) * np.array([0.86, 0.87, 0.88])
prev = prev * (1 - m[..., None]) + np.array([0.62, 0.16, 0.12]) * m[..., None]
Image.fromarray((prev * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(f"{OUT}/lotus_emblem_v2_preview.png")
print("wrote", f"{OUT}/lotus_emblem_v2.png")
