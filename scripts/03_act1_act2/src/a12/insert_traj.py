"""Act 2 insert: the nav screen fills the frame right after Lian's "另一边，有水". 2 s, 1920x804, 24 fps:
the route draws from HOME to the ANOMALY, a dashed leg runs on to a ringed giant, its small blue moon lights up,
TARGET / 目的地 and a blinking H2O SIGNAL. Slow push-in, faint scanlines and glow (a screen, not a title card).
-> frames/v5/A2/ui_traj/f_0001..0048.png"""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = "~/Movies/NAIWA_BEYOND/frames/v5/A2/ui_traj"; os.makedirs(OUT, exist_ok=True)
MONO = "/System/Library/Fonts/Menlo.ttc"; CJK = "/System/Library/Fonts/Hiragino Sans GB.ttc"
SW, SH = 1280, 800                                   # the screen's own pixels
AMB = (255, 176, 74); TEAL = (90, 225, 210); DIM = (60, 80, 82); BLUE = (120, 190, 255)
N = 48


def font(sz, cjk=False):
    return ImageFont.truetype(CJK if cjk else MONO, sz)


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


cx, cy = 230, 520
route = [(cx + 120 + 300 * t, cy - 40 - 260 * math.sin(t * 1.9) * (1 - 0.25 * t)) for t in [i / 80 for i in range(0, 81)]]
ax, ay = route[-1]; tx, ty = 860, 330
mx, my = tx + 190 * math.cos(math.radians(-35)), ty + 120 * math.sin(math.radians(-35))


def screen(u):
    im = Image.new("RGB", (SW, SH), (4, 7, 9)); d = ImageDraw.Draw(im)
    for x in range(0, SW, 64):
        d.line([(x, 0), (x, SH)], fill=(10, 18, 20))
    for y in range(0, SH, 64):
        d.line([(0, y), (SW, y)], fill=(10, 18, 20))
    d.text((40, 30), "TRAJECTORY  /  轨道", font=font(34, True), fill=AMB)
    d.ellipse((cx - 110, cy - 110, cx + 110, cy + 110), outline=AMB, width=3)
    d.ellipse((cx - 210, cy - 44, cx + 210, cy + 44), outline=(150, 100, 40), width=2)
    d.text((cx - 40, cy + 130), "HOME", font=font(24), fill=DIM)
    a = ease(u / 0.3); k = max(2, int(len(route) * a))                         # 0.0-0.6 s: the route draws
    d.line(route[:k], fill=TEAL, width=3)
    if a > 0.95:
        for r in (16, 30, 46):
            d.ellipse((ax - r, ay - r, ax + r, ay + r), outline=TEAL, width=2)
        d.text((ax - 70, ay - 92), "ANOMALY", font=font(26), fill=TEAL)
    b = ease((u - 0.3) / 0.3); n = 22                                            # 0.6-1.2 s: the dashed leg
    for i in range(int(n * b)):
        if i % 2:
            continue
        p0 = (ax + (tx - ax) * i / n, ay + (ty - ay) * i / n - 60 * math.sin(math.pi * i / n))
        p1 = (ax + (tx - ax) * (i + 1) / n, ay + (ty - ay) * (i + 1) / n - 60 * math.sin(math.pi * (i + 1) / n))
        d.line([p0, p1], fill=AMB, width=3)
    if b > 0.3:
        d.text(((ax + tx) / 2 - 30, (ay + ty) / 2 - 110), "?", font=font(40), fill=AMB)
    c = ease((u - 0.5) / 0.2)                                                    # the target system fades in
    if c > 0:
        col = tuple(int(v * c) for v in AMB); dimc = tuple(int(v * c) for v in DIM); rc = tuple(int(v * c) for v in (150, 100, 40))
        d.ellipse((tx - 70, ty - 70, tx + 70, ty + 70), outline=col, width=3)
        d.ellipse((tx - 140, ty - 30, tx + 140, ty + 30), outline=rc, width=2)
        d.ellipse((tx - 190, ty - 120, tx + 190, ty + 120), outline=dimc, width=1)
    m = ease((u - 0.62) / 0.12)                                                  # 1.2 s on: the moon lights, labels, blink
    if m > 0:
        pulse = 0.75 + 0.25 * math.sin(2 * math.pi * 3.0 * u)
        bc = tuple(int(v * m * pulse) for v in BLUE)
        d.ellipse((mx - 16, my - 16, mx + 16, my + 16), fill=bc, outline=(200, 235, 255), width=2)
        for r in (26 + 14 * ((u * 3) % 1), 40 + 14 * ((u * 3) % 1)):
            d.ellipse((mx - r, my - r, mx + r, my + r), outline=tuple(int(v * m) for v in BLUE), width=1)
        d.text((mx + 40, my - 30), "TARGET", font=font(30), fill=tuple(int(v * m) for v in BLUE))
        d.text((mx + 40, my + 6), "目的地", font=font(30, True), fill=tuple(int(v * m) for v in BLUE))
        if int(u * 48) % 12 < 8:                                                 # blinking signal
            d.text((mx + 40, my + 48), "H2O  SIGNAL", font=font(22), fill=TEAL)
    for i, (k_, v_) in enumerate((("DELTA-V", "1.82 km/s"), ("T-ENCOUNTER", "00:04:12"), ("RANGE", "41,560 km"))):
        d.text((760, 560 + i * 62), k_, font=font(22), fill=DIM); d.text((980, 556 + i * 62), v_, font=font(30), fill=AMB)
    glow = im.filter(ImageFilter.GaussianBlur(6))
    return Image.blend(im, Image.eval(glow, lambda v: min(255, v * 2)), 0.25)


W, H = 1920, 804
for f in range(N):
    u = f / (N - 1); scr = screen(u)
    s = 1.0 + 0.06 * ease(u)                                                     # slow push-in on the screen
    w_, h_ = int(W * s), int(W * s * SH / SW)
    big = scr.resize((w_, h_), Image.LANCZOS)
    ox, oy = int((w_ - W) * 0.2), max(0, (h_ - H) // 2 - int(170 * s))
    fr = big.crop((ox, oy, ox + W, oy + H))
    sl = Image.new("L", (W, H), 0); sd = ImageDraw.Draw(sl)                      # faint scanlines + vignette
    for y in range(0, H, 3):
        sd.line([(0, y), (W, y)], fill=22)
    fr = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), fr, sl)
    vg = Image.radial_gradient("L").resize((W, H)); fr = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), fr, vg.point(lambda v: int(v * 0.55)))
    fr.save(f"{OUT}/f_{f + 1:04d}.png")
print("insert frames", N, OUT)
