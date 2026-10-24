"""A one-page overview of the Act 3 animatic: one representative frame per shot (the middle
frame; the brightest for time-lapses), labelled, 6 per row -> previews/第三幕_动态分镜v1_总览.jpg (system python3)."""
import glob, os
from PIL import Image, ImageDraw, ImageFont, ImageStat
R = "~/Movies/NAIWA_BEYOND"; A = f"{R}/work/bay/anim"
exec(open(f"{R}/src/bay/shots_v2.py").read())
F = ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", 15)
TW, TH, COLS = 320, 134, 6
cells = []
for s in SHOTS:
    fs = sorted(glob.glob(f"{A}/{s['id']}/f*.png"))
    if not fs:
        im = Image.new("RGB", (TW, TH), (24, 26, 30)); ImageDraw.Draw(im).text((10, 56), "（补渲中）", font=F, fill=(150, 150, 150))
    else:
        pick = fs[len(fs) // 2]
        if s.get("tod2") and abs((s.get("tod2") or 0) - s["tod"]) > 6:                 # time-lapse: the brightest frame
            pick = max(fs, key=lambda f: ImageStat.Stat(Image.open(f).convert("L").resize((32, 14))).mean[0])
        im = Image.open(pick).convert("RGB").resize((TW, TH), Image.LANCZOS)
        m = ImageStat.Stat(im.convert("L")).mean[0]
        if m < 30 and s["kind"] == "bay":                                              # same preview lift as the cut
            im = im.point(lambda v: int(255 * (v / 255) ** (1 / (1.75 if m < 14 else 1.45))))
    d = ImageDraw.Draw(im); d.rectangle((0, 0, 40, 20), fill=(0, 0, 0)); d.text((4, 1), s["id"], font=F, fill=(255, 214, 120))
    cells.append(im)
rows = (len(cells) + COLS - 1) // COLS
sheet = Image.new("RGB", (TW * COLS + 4 * (COLS - 1), TH * rows + 4 * (rows - 1)), (10, 10, 12))
for i, im in enumerate(cells):
    sheet.paste(im, ((i % COLS) * (TW + 4), (i // COLS) * (TH + 4)))
out = f"{R}/previews/第三幕_动态分镜v1_总览.jpg"; sheet.save(out, quality=86); print("wrote", out, sheet.size)
