"""Cockpit screen textures (dark UI, amber / teal monochrome)."""
import math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = "~/Movies/NAIWA_BEYOND/tex/ui"
F = "/System/Library/Fonts/Hiragino Sans GB.ttc"
MONO = "/System/Library/Fonts/Menlo.ttc"
random.seed(4)
W, H = 1280, 800
AMB = (255, 176, 74); TEAL = (90, 225, 210); DIM = (60, 80, 82); RED = (255, 90, 70)


def base():
    im = Image.new("RGB", (W, H), (4, 7, 9)); d = ImageDraw.Draw(im)
    for x in range(0, W, 64):
        d.line([(x, 0), (x, H)], fill=(10, 18, 20))
    for y in range(0, H, 64):
        d.line([(0, y), (W, y)], fill=(10, 18, 20))
    return im, d


def font(sz, mono=True):
    return ImageFont.truetype(MONO if mono else F, sz)


def finish(im, name):
    glow = im.filter(ImageFilter.GaussianBlur(6))
    im = Image.blend(im, Image.eval(glow, lambda v: min(255, v * 2)), 0.25)
    im.save(f"{OUT}/{name}.png")


# 1 trajectory: gas giant, rings, path to the anomaly
im, d = base()
cx, cy = 430, 430
d.ellipse((cx - 150, cy - 150, cx + 150, cy + 150), outline=AMB, width=3)
d.ellipse((cx - 290, cy - 60, cx + 290, cy + 60), outline=(150, 100, 40), width=2)
pts = [(cx + 330 * math.cos(t) * (1 + 0.6 * t), cy - 200 * math.sin(t) * (1 + 0.2 * t)) for t in [i / 60 for i in range(0, 95)]]
d.line(pts, fill=TEAL, width=3)
ax, ay = pts[-1]
for r in (18, 34, 52):
    d.ellipse((ax - r, ay - r, ax + r, ay + r), outline=TEAL, width=2)
d.text((ax + 60, ay - 20), "ANOMALY", font=font(30), fill=TEAL)
d.text((40, 30), "TRAJECTORY  /  轨道", font=font(34, False), fill=AMB)
for i, (k, v) in enumerate((("DELTA-V", "1.82 km/s"), ("T-ENCOUNTER", "00:04:12"), ("RANGE", "41,560 km"), ("HDG", "074.3"))):
    d.text((900, 120 + i * 70), k, font=font(24), fill=DIM); d.text((900, 148 + i * 70), v, font=font(34), fill=AMB)
finish(im, "ui_traj")

# 2 status: mission day, life support, seed vault
im, d = base()
d.text((40, 30), "MISSION DAY", font=font(30), fill=DIM)
d.text((40, 70), "1,204", font=font(120), fill=AMB)
d.text((40, 230), "第 1204 天", font=font(44, False), fill=(200, 140, 60))
for i, (k, val) in enumerate((("O2", 0.92), ("H2O", 0.64), ("POWER", 0.38), ("HULL", 0.97))):
    y = 340 + i * 90
    d.text((40, y), k, font=font(30), fill=TEAL)
    d.rectangle((200, y + 6, 1000, y + 36), outline=DIM, width=2)
    d.rectangle((204, y + 10, 204 + int(792 * val), y + 32), fill=TEAL if val > 0.5 else AMB)
    d.text((1030, y), f"{int(val * 100)}%", font=font(30), fill=TEAL)
d.text((640, 40), "SEED VAULT", font=font(30), fill=DIM)
d.text((640, 80), "1 / 1  LOTUS", font=font(44), fill=(255, 130, 120))
d.text((640, 140), "种子舱  正常", font=font(34, False), fill=(255, 130, 120))
finish(im, "ui_status")

# 3 signal: gravitational waveform
im, d = base()
d.text((40, 30), "GRAV SIGNAL  /  引力信号", font=font(34, False), fill=TEAL)
for row, (amp, f, col) in enumerate(((120, 0.020, TEAL), (60, 0.055, AMB), (35, 0.11, DIM))):
    y0 = 250 + row * 200
    pts = [(x, y0 + amp * math.sin(x * f) * math.exp(-((x - 900) / 500) ** 2) + random.gauss(0, 3)) for x in range(40, W - 40, 3)]
    d.line(pts, fill=col, width=3)
d.text((40, 720), "SOURCE  RA 18h36m  DEC +38 47'", font=font(26), fill=DIM)
finish(im, "ui_signal")

# 4 small panels: numeric readouts (for side screens)
for k in range(3):
    im, d = base()
    for i in range(9):
        d.text((40, 40 + i * 82), f"{random.choice(['ATT', 'RCS', 'GYR', 'THR', 'TMP', 'PRS', 'RAD', 'COM', 'NAV'])}-{random.randint(10, 99)}",
               font=font(36), fill=DIM)
        d.text((360, 40 + i * 82), f"{random.uniform(-999, 999):9.2f}", font=font(36), fill=random.choice([TEAL, TEAL, AMB]))
    for i in range(6):
        x = 820 + (i % 2) * 210; y = 80 + (i // 2) * 220
        d.ellipse((x, y, x + 170, y + 170), outline=DIM, width=4)
        a = random.uniform(0, 2 * math.pi)
        d.line([(x + 85, y + 85), (x + 85 + 70 * math.cos(a), y + 85 + 70 * math.sin(a))], fill=AMB, width=5)
    finish(im, f"ui_num{k}")

# clock face (chronometer) with no hands (hands are geometry)
im = Image.new("RGB", (1024, 1024), (10, 10, 11)); d = ImageDraw.Draw(im)
d.ellipse((40, 40, 984, 984), fill=(18, 18, 20), outline=(120, 110, 95), width=10)
for i in range(60):
    a = math.radians(i * 6 - 90); r0 = 430 if i % 5 else 380
    d.line([(512 + r0 * math.cos(a), 512 + r0 * math.sin(a)), (512 + 460 * math.cos(a), 512 + 460 * math.sin(a))],
           fill=(220, 205, 170), width=10 if i % 5 == 0 else 4)
for i, num in enumerate(range(12)):
    a = math.radians(num * 30 - 90)
    t = str(12 if num == 0 else num)
    d.text((512 + 320 * math.cos(a) - 20 * len(t), 512 + 320 * math.sin(a) - 30), t, font=font(70), fill=(220, 205, 170))
d.text((430, 650), "CHRONO", font=font(40), fill=(150, 135, 110))
im.save(f"{OUT}/clock_face.png")
print("ui ok")
