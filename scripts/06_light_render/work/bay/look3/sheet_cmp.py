"""the film source (OLD) vs the look_v3 lookdev render (NEW) for every rendered lookdev frame: pairs side by side, 2 pairs
per row"""
import json, subprocess, sys, glob, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
R = "~/Movies/NAIWA_BEYOND"; HANDLE = 30; TAG = sys.argv[1]; OUT = sys.argv[2]; ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 else None
src = open(f"{R}/src/resolve/build_timeline_v2.py").read(); SO = eval(src[src.index("SRC_OVERRIDE = ") + 15: src.index("\n", src.index("SRC_OVERRIDE = "))])
font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 20); W, H = 640, 268
def lum(im):
    a = np.asarray(im).astype(np.float32) / 255; return float((0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]).mean())
pairs = []
ORDER = "A4 B1 B2 B3 B4 B7 B8 B10 C1 C3 D1 D4 D5 D8 E1 E2 E4 E4c E5 E6 F2 G1 G2 G4 G5 G7 G8 G9 G10".split()
for sid in ORDER:
    if ONLY and sid not in ONLY:
        continue
    for p in sorted(glob.glob(f"{R}/work/bay/look3/{TAG}/{sid}/f*.png")):
        f = int(os.path.basename(p)[1:5]); v = SO.get(sid, 2); m = f"{R}/resolve/src_v1/{sid}_v{v}.mov"
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{(HANDLE + f - 1 + 0.5) / 24:.5f}", "-i", m, "-frames:v", "1", "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        old = Image.frombytes("RGB", (W, H), b) if len(b) == W * H * 3 else Image.new("RGB", (W, H))
        new = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
        for im, t in ((old, f"{sid} f{f} OLD  L {lum(old):.2f}"), (new, f"{sid} f{f} NEW  L {lum(new):.2f}")):
            d = ImageDraw.Draw(im); d.rectangle((0, 0, W, 26), fill=(0, 0, 0)); d.text((6, 3), t, fill=(255, 220, 0), font=font)
        pairs.append((old, new))
cols = 2; rows = (len(pairs) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (2 * W + 8) - 8, rows * (H + 6)), (15, 15, 15))
for i, (a, b) in enumerate(pairs):
    x = (i % cols) * (2 * W + 8); y = (i // cols) * (H + 6); sheet.paste(a, (x, y)); sheet.paste(b, (x + W, y))
sheet.save(OUT, quality=86); print(OUT, len(pairs), "pairs")
