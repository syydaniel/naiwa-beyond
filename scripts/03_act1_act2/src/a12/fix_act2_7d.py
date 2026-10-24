"""Act 2 shot 7d (Naiwa's eye, 1361-1400): in the source render (frames/v4/A2/1361_CAM_7d) every third frame
((f - 1361) % 3 == 0) jumps to another camera state while the others move smoothly, so the eye strobes between two
places for 1.7 s. CAM_7d in the work copy is aimed at the hand + globe, so the shot cannot be re-rendered from it:
each bad frame becomes the 50/50 blend of its two good neighbours (the eye drifts < 2 px a frame).
-> frames/v5/A2/1361_CAM_7d_fix/f_1361..1400.png (system python)."""
import os
from PIL import Image, ImageChops, ImageStat
R = "~/Movies/NAIWA_BEYOND"; SRC = f"{R}/frames/v4/A2/1361_CAM_7d"; OUT = f"{R}/frames/v5/A2/1361_CAM_7d_fix"
os.makedirs(OUT, exist_ok=True)
F0, F1 = 1361, 1400
bad = lambda f: (f - F0) % 3 == 0
HOLD = {1385: 1384, 1388: 1387}                       # blink: open 1384, closed 1386-1388, open 1389
img = lambda f: Image.open(f"{SRC}/f_{f:04d}.png").convert("RGB")
for f in range(F0, F1 + 1):
    if not bad(f):
        img(f).save(f"{OUT}/f_{f:04d}.png"); continue
    if f in HOLD:                                    # around the blink (1386-87 closed) a blend gives a see-through
        img(HOLD[f]).save(f"{OUT}/f_{f:04d}.png"); continue      # lid: hold a neighbour instead
    a = f - 1 if f - 1 >= F0 else f + 1
    b = f + 1 if f + 1 <= F1 else f - 1
    Image.blend(img(a), img(b), 0.5).save(f"{OUT}/f_{f:04d}.png")
prev = None; diffs = []
for f in range(F0, F1 + 1):
    im = Image.open(f"{OUT}/f_{f:04d}.png").convert("L").resize((160, 67))
    if prev:
        diffs.append(round(ImageStat.Stat(ImageChops.difference(im, prev)).mean[0], 1))
    prev = im
print("7d fixed; frame diffs now max", max(diffs), "median", sorted(diffs)[len(diffs) // 2])
