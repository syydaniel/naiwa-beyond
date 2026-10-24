"""2D stand-ins for the Act 3 insert shots (system python3 + numpy + PIL + ffmpeg), so the rough cut tells the story
instead of showing caption cards. Every frame at 24 fps, 1280x536 -> work/bay/anim/<id>/f####.png.
  A2  re-entry: Act 2 cockpit footage (Naiwa hugging the globe, then his wide-eyed face) with violent shake, motion blur
      and flickering orange plasma light through the window; ends on a white flash into A3's sky.
  F1  the wrist recorder (Act 2 UI style: navy screen, amber + teal lines, mono type): viewfinder on the glowing flower,
      shutter, DAY 318 / FIRST BLOOM / FRESH WATER COORDS ATTACHED / QUEUED FOR HOME RELAY.
  F4  home: grandpa's receiver lights up in the sandstorm with the same photo, then his face (Act 1 close-up, cropped,
      slowed) lit warm from below by the screen.
The flower photo = the brightest-centre frame of the E4 animatic if rendered, else E2, else the lotus WIP still.
A2 is skipped and F4 uses the real close-up when those renders exist. Usage: python3 inserts.py [A2,F1,F4]"""
import glob, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
R = "~/Movies/NAIWA_BEYOND"; A = f"{R}/" + os.environ.get("ANIMDIR", "work/bay/anim"); W, H = 1280, 536; FPS = 24
OW, OH = (1920, 804) if os.environ.get("PC") == "1" else (W, H)   # computer cut: saved at 1920x804 like Acts 1/2
TMP = f"{R}/work/space/ins_tmp"; os.makedirs(TMP, exist_ok=True)
ACT1 = f"{R}/previews/奶蛙彼岸_第一幕_预览v8_手机.mp4"; ACT2 = f"{R}/previews/奶蛙彼岸_第二幕_粗剪_手机.mp4"
MONO = "/System/Library/Fonts/Menlo.ttc"; CJK = "/System/Library/Fonts/Hiragino Sans GB.ttc"
rng = np.random.default_rng(7)


def font(sz, f=MONO):
    return ImageFont.truetype(f, sz)


def clip(src, t0, dur, tag):
    """decode a piece of a preview into numpy frames (H, W, 3) float 0..1"""
    d = f"{TMP}/{tag}"; os.makedirs(d, exist_ok=True)
    for f in glob.glob(f"{d}/*.png"):
        os.remove(f)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0}", "-i", src, "-t", f"{dur}", "-vf", f"scale={W}:{H}", f"{d}/%04d.png"], check=True)
    return [np.asarray(Image.open(f).convert("RGB")).astype(np.float32) / 255 for f in sorted(glob.glob(f"{d}/*.png"))]


def smooth_noise(t, seed, freqs=(2.7, 4.3, 7.9, 11.3)):
    r = np.random.default_rng(seed); ph = r.uniform(0, 2 * math.pi, len(freqs)); am = r.uniform(0.6, 1.0, len(freqs))
    return sum(a * math.sin(2 * math.pi * f * t + p) for f, a, p in zip(freqs, am, ph)) / sum(am)


def transform(img, dx, dy, rot, sc):
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    im = im.rotate(rot, resample=Image.BICUBIC, center=(W / 2, H / 2), translate=(dx, dy))
    if sc != 1.0:
        w2, h2 = int(W * sc), int(H * sc); im = im.resize((w2, h2), Image.BICUBIC)
        l, t = (w2 - W) // 2, (h2 - H) // 2; im = im.crop((l, t, l + W, t + H))
    return np.asarray(im).astype(np.float32) / 255


def save(arr, path):
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
    if im.size != (OW, OH):                                  # the UI is drawn at 1280x536, saved at the cut's size
        im = im.resize((OW, OH), Image.LANCZOS)
    im.save(path)


def outdir(sid):
    d = f"{A}/{sid}"; os.makedirs(d, exist_ok=True)
    for f in glob.glob(f"{d}/f*.png"):
        os.remove(f)
    return d


def flower_photo():
    """the recorder's photo of the first flower that night (F1 follows E4-E6): a crop of E4 around its glowing flower
    (the brightest blob in the lower two thirds); else the open flower at the end of E2; else the lotus WIP still"""
    fs = sorted(glob.glob(f"{A}/E4/f*.png"))
    if len(fs) >= 3:
        im = Image.open(fs[len(fs) // 2]).convert("RGB"); w, h = im.size
        a = np.asarray(im.convert("L")).astype(np.float32)                 # E4: an 85 mm close-up of the glowing
        from PIL import ImageFilter as _F                                    # flower: crop the full height around it
        blur = np.asarray(Image.fromarray(a.astype(np.uint8)).filter(_F.GaussianBlur(12))).astype(np.float32)
        y, x = np.unravel_index(np.argmax(blur), blur.shape); cw, ch = int(h * 1.8), h    # the UI photo box is 1.8:1 (cropped to it, never stretched)
        x0 = int(min(max(0, x - cw // 2), w - cw)); y0 = 0
        return im.crop((x0, y0, x0 + cw, y0 + ch)), "E4 crop"
    fs = sorted(glob.glob(f"{A}/E2/f*.png"))
    if len(fs) >= 3:
        im = Image.open(fs[-1]).convert("RGB"); w, h = im.size
        return im.crop((int(w * 0.18), int(h * 0.04), int(w * 0.82), int(h * 0.96))), "E2"
    wip = Image.open(f"{R}/previews/m1/第三幕_进展_外星生态天空莲花_WIP.jpg").convert("RGB")
    w, h = wip.size; q = wip.crop((0, h // 2 + 18, w // 2, h))                 # lower-left quadrant = the lotus test
    return q.crop((int(q.width * 0.05), 0, int(q.width * 0.75), q.height)), "WIP"


# ---------------------------------------------------------------- A2 re-entry
def a2():
    """three beats: Naiwa hugging the globe (MS) / the globe close, water sloshing / his wide-eyed face -> white-out"""
    if os.path.exists(f"{A}/A2/.real"):                       # the real re-entry (src/a12/render_a2_reentry.py) is there
        print("A2: real render present, stand-in skipped"); return
    d = outdir("A2"); n = 5 * FPS
    parts = [(clip(ACT2, 66.0, 2.25, "a2c1"), 46), (clip(ACT2, 68.35, 1.3, "a2c3"), 29), (clip(ACT2, 50.15, 1.25, "a2c2"), 45)]
    seq = []
    for frames, cnt in parts:                                   # each beat stretched / trimmed to its slot
        seq += [frames[min(int(j * len(frames) / cnt), len(frames) - 1)] for j in range(cnt)]
    cuts = {46, 75}
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for i in range(n):
        t = i / FPS; src = seq[i]
        amp = 7 + 16 * min(1.0, t / 4.0); acc = np.zeros_like(src)
        for k, sub in enumerate((-1, 0, 1)):                                   # 3 sub-frames = shutter blur of the shake
            ts = t + sub / (FPS * 3)
            acc += transform(src, amp * smooth_noise(ts, 1), amp * 0.7 * smooth_noise(ts, 2), 0.7 * smooth_noise(ts, 3) * (0.4 + t / 5), 1.10)
        img = acc / 3
        # plasma glow through the window (left), flicker 10 to 16 Hz, rising; diagonal streaks racing upward
        fl = 0.55 + 0.45 * smooth_noise(t, 4, (9.7, 13.1, 16.3)); rise = min(1.0, 0.25 + t / 4.0)
        side = np.clip(1.0 - xx / (W * 0.75), 0, 1) ** 1.6
        streak = 0.5 + 0.5 * np.sin((xx * 0.012 + yy * 0.03) + t * 38.0 + 3 * np.sin(yy * 0.004 + t * 5))
        glow = (side * (0.55 + 0.45 * streak ** 6) * fl * rise)[..., None] * np.array([1.0, 0.42, 0.12], np.float32) * 0.85
        img = 1 - (1 - img * np.array([1.06, 0.97, 0.88], np.float32)) * (1 - glow)       # screen blend, warm cabin
        if i in cuts:                                                                      # a jolt-flash on each cut
            img = img * 0.5 + 0.5
        if t > 4.35:                                                                      # white-out into A3's sky
            k = min(1.0, (t - 4.35) / 0.6) ** 2; img = img * (1 - k) + k * np.array([1.0, 0.96, 0.9], np.float32)
        save(img, f"{d}/f{i + 1:04d}.png")
    print("A2", n, "frames")


# ---------------------------------------------------------------- recorder UI (shared by F1 and F4)
NAVY = (9, 16, 28); TEAL = (88, 214, 205); AMBER = (255, 178, 84); DIM = (70, 96, 120)


def ui_screen(w, h, photo, t, mode):
    """mode 'f1': viewfinder -> shutter at 1.2 s -> log lines; mode 'f4': boot -> signal received -> photo + lines"""
    im = Image.new("RGB", (w, h), NAVY); d = ImageDraw.Draw(im)
    for x in range(0, w, 24):                                                           # faint grid
        d.line((x, 0, x, h), fill=(14, 26, 42))
    for y in range(0, h, 24):
        d.line((0, y, w, y), fill=(14, 26, 42))
    d.text((18, 12), "LOTUS-3 · FIELD LOG" if mode == "f1" else "HOME RELAY RX · CH 7", font=font(17), fill=TEAL)
    d.text((w - 120, 12), "DAY 318", font=font(17), fill=AMBER)
    d.line((14, 40, w - 14, 40), fill=DIM, width=1)
    pw, ph = int(w * 0.52), int(h * 0.62); px, py = 22, 58
    if mode == "f1":
        shot = t >= 1.2; live = not shot
        if live:                                                                       # live viewfinder, slight drift
            ox = int(6 * math.sin(t * 2.1)); oy = int(4 * math.sin(t * 1.7 + 1))
            src = photo.resize((int(pw * 1.15), int(ph * 1.15))); im.paste(src.crop((20 + ox, 14 + oy, 20 + ox + pw, 14 + oy + ph)), (px, py))
            L = 18
            for (cx, cy, sx, sy) in ((px, py, 1, 1), (px + pw, py, -1, 1), (px, py + ph, 1, -1), (px + pw, py + ph, -1, -1)):
                d.line((cx, cy, cx + sx * L, cy), fill=AMBER, width=2); d.line((cx, cy, cx, cy + sy * L), fill=AMBER, width=2)
            if int(t * 3) % 2 == 0:
                d.ellipse((px + 10, py + ph - 26, px + 22, py + ph - 14), fill=(255, 70, 60))
            d.text((px + 28, py + ph - 30), "REC", font=font(15), fill=(255, 120, 110))
        else:
            im.paste(photo.resize((pw, ph)), (px, py)); d.rectangle((px - 2, py - 2, px + pw + 1, py + ph + 1), outline=(230, 236, 240), width=2)
            if t < 1.45:                                                               # shutter flash
                fl = Image.new("RGB", (pw, ph), (255, 255, 255)); im.paste(Image.blend(photo.resize((pw, ph)), fl, 1 - (t - 1.2) / 0.25), (px, py))
        lines = [(1.5, "FIRST BLOOM", AMBER, 24), (1.95, "BIOLUMINESCENT  0.4 lx", TEAL, 16), (2.35, "FRESH WATER  ✓", TEAL, 16),
                 (2.7, "COORDS ATTACHED  P1 · 213.4 / 61.9", TEAL, 15), (3.2, "QUEUED ▸ HOME RELAY", AMBER, 17)]
    else:
        if t < 0.35:
            return Image.new("RGB", (w, h), (2, 3, 5))
        if t < 0.9:                                                                    # boot noise
            arr = (rng.random((h // 4, w // 4)) * 60).astype(np.uint8); im = Image.fromarray(arr).resize((w, h)).convert("RGB")
            ImageDraw.Draw(im).text((w // 2 - 120, h // 2 - 12), "SIGNAL ▸ RECEIVED", font=font(22), fill=TEAL); return im
        k = min(1.0, (t - 0.9) / 0.5); im.paste(Image.blend(Image.new("RGB", (pw, ph), NAVY), photo.resize((pw, ph)), k), (px, py))
        d.rectangle((px - 2, py - 2, px + pw + 1, py + ph + 1), outline=(230, 236, 240), width=2)
        lines = [(1.2, "FIRST BLOOM", AMBER, 24), (1.5, "FROM: LOTUS-3 · NAIWA", TEAL, 16), (1.8, "FRESH WATER FOUND", TEAL, 16),
                 (2.1, "DAY 318", AMBER, 17)]
    y = 64
    for (t0, txt, col, sz) in lines:
        if t >= t0:
            n = int((t - t0) * 40) + 1; d.text((px + pw + 22, y), txt[:n], font=font(sz), fill=col)
        y += sz + 18
    if mode == "f1" and t > 3.6:
        p = (t - 3.6) / 1.4; bx = px + pw + 22; by = h - 46
        d.text((bx, by - 24), "WAITING FOR RELAY WINDOW", font=font(13), fill=DIM)
        d.rectangle((bx, by, bx + 230, by + 8), outline=DIM); d.rectangle((bx + 1, by + 1, bx + 1 + int(228 * min(1, p) * 0.35), by + 7), fill=AMBER)
    arr = np.asarray(im).astype(np.float32) / 255                                       # scanlines + edge falloff
    arr *= (0.93 + 0.07 * (np.arange(h) % 3 == 0))[:, None, None]
    yy, xx = np.mgrid[0:h, 0:w]; vg = 1 - 0.35 * (((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) ** 1.5
    return Image.fromarray((np.clip(arr * vg[..., None], 0, 1) * 255).astype(np.uint8))


def device_frame(screen, t, bg, glow_col, dust=False):
    """put the screen in a dark bezel on a background; bloom-free (raw), with the screen's light spilling around"""
    canvas = bg.copy(); sw, sh = screen.size; x0, y0 = (W - sw) // 2, (H - sh) // 2 - 6
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((x0 - 26, y0 - 22, x0 + sw + 26, y0 + sh + 22), radius=26, fill=(26, 27, 30), outline=(58, 60, 64), width=3)
    for sx in (x0 - 14, x0 + sw + 8):
        d.ellipse((sx, y0 + sh // 2 - 4, sx + 6, y0 + sh // 2 + 2), fill=(70, 72, 76))
    canvas.paste(screen, (x0, y0))
    lum = np.asarray(screen.convert("L").resize((8, 4))).mean() / 255
    arr = np.asarray(canvas).astype(np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); cx, cy = W / 2, H / 2
    r = np.sqrt(((xx - cx) / (sw * 0.9)) ** 2 + ((yy - cy) / (sh * 0.9)) ** 2)
    spill = np.clip(1.2 - r, 0, 1) ** 2 * lum * 0.35
    arr = 1 - (1 - arr) * (1 - spill[..., None] * np.array(glow_col, np.float32))
    if dust:
        arr = sand(arr, t)
    return arr


def sand(arr, t, n=260, seed=5, strength=0.55):
    """wind-blown sand streaks racing left->right (Act 1 storm), drawn as short blurred strokes"""
    r = np.random.default_rng(seed); lay = Image.new("L", (W, H), 0); d = ImageDraw.Draw(lay)
    x0 = r.uniform(-200, W, n); y0 = r.uniform(0, H, n); v = r.uniform(900, 2200, n); ln = r.uniform(10, 46, n); a = r.uniform(40, 160, n)
    for k in range(n):
        x = (x0[k] + v[k] * t) % (W + 240) - 120; y = y0[k] + 12 * math.sin(t * 3 + k)
        d.line((x, y, x + ln[k], y + ln[k] * 0.08), fill=int(a[k]), width=1 + (k % 3 == 0))
    m = np.asarray(lay.filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)[..., None] / 255 * strength
    return arr * (1 - m) + m * np.array([0.86, 0.68, 0.48], np.float32)


def f1():
    d = outdir("F1"); photo, src = flower_photo(); n = 5 * FPS
    ph = photo.crop((int(photo.width * 0.04), int(photo.height * 0.04), int(photo.width * 0.96), int(photo.height * 0.96)))   # keeps 1.8:1: no stretch
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    bg = np.zeros((H, W, 3), np.float32) + np.array([0.012, 0.018, 0.035], np.float32)
    rr = np.random.default_rng(3)
    for k in range(9):                                                                # night bokeh: the pond's glow
        cx, cy, rad = rr.uniform(0, W), rr.uniform(H * 0.5, H), rr.uniform(18, 60)
        bg += (np.clip(1 - np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / rad, 0, 1) ** 0.6)[..., None] * np.array([0.10, 0.26, 0.30]) * rr.uniform(0.2, 0.6)
    bgi = Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8))
    for i in range(n):
        t = i / FPS; scr = ui_screen(860, 400, ph, t, "f1")
        arr = device_frame(scr, t, bgi, (0.35, 0.75, 0.85))
        sc = 1.0 + 0.04 * t / 5.0                                                     # slow push
        arr = transform(arr, 2 * math.sin(t * 1.3), 1.5 * math.sin(t * 1.1 + 1), 0.3 * math.sin(t * 0.7), sc)
        save(arr, f"{d}/f{i + 1:04d}.png")
    print("F1", n, "frames, photo from", src)


def f4():
    d = outdir("F4"); photo, src = flower_photo(); n = 7 * FPS; n1 = int(2.6 * FPS)
    ph = photo.crop((int(photo.width * 0.04), int(photo.height * 0.04), int(photo.width * 0.96), int(photo.height * 0.96)))   # keeps 1.8:1: no stretch
    # part 1: the receiver in the hut, dust in the air, warm storm light
    bg = np.zeros((H, W, 3), np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    bg += np.array([0.20, 0.13, 0.07], np.float32) * (0.6 + 0.4 * (1 - yy / H))[..., None]
    noise = np.random.default_rng(2).random((H // 2, W // 2)).astype(np.float32)
    bg *= (0.85 + 0.15 * np.asarray(Image.fromarray((noise * 255).astype(np.uint8)).resize((W, H)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32)[..., None] / 255)
    bgi = Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8))
    for i in range(n1):
        t = i / FPS; scr = ui_screen(760, 360, ph, t, "f4")
        arr = device_frame(scr, t, bgi, (1.0, 0.72, 0.45), dust=True)
        arr = transform(arr, 0, 0, 0, 1.0 + 0.03 * t / 2.6); save(arr, f"{d}/f{i + 1:04d}.png")
    # part 2: grandpa's face. The real close-up (src/a12/render_f4_face.py: he reads, smiles, looks up to the sky) when it
    # is rendered, else the stand-in (his Act 1 close-up, slowed, lit from below)
    real = sorted(glob.glob(f"{R}/work/bay/full/F4_face/f*.png")); m = n - n1
    if len(real) >= m:
        for j in range(m):
            img = Image.open(real[j]).convert("RGB")
            if (OW, OH) == img.size:                         # computer cut: the 1920x804 render as it is
                img.save(f"{d}/f{n1 + j + 1:04d}.png"); continue
            img = img.resize((W, H), Image.LANCZOS)
            arr = sand(np.asarray(img).astype(np.float32) / 255, (n1 + j) / FPS, n=90, strength=0.25)
            save(arr, f"{d}/f{n1 + j + 1:04d}.png")
        print("F4", n, "frames (real close-up), photo from", src); return
    g = clip(ACT1, 44.0, 3.0, "f4g")
    for j in range(m):
        u = j / max(1, m - 1); fpos = u * (len(g) - 1); a0 = int(fpos); fr = fpos - a0
        img = g[a0] * (1 - fr) + g[min(a0 + 1, len(g) - 1)] * fr
        img = Image.fromarray((img * 255).astype(np.uint8)).crop((0, 0, 1000, 419)).resize((W, H), Image.LANCZOS)
        arr = np.asarray(img).astype(np.float32) / 255
        k = min(1.0, 0.35 + u * 1.2)
        under = np.clip(1.15 - (H - yy) / (H * 0.9), 0, 1) ** 1.5 * np.clip(1 - np.abs(xx - W * 0.46) / (W * 0.6), 0, 1)
        arr = 1 - (1 - arr) * (1 - (under * 0.45 * k)[..., None] * np.array([1.0, 0.70, 0.40], np.float32))
        arr = sand(arr, (n1 + j) / FPS, n=140, strength=0.35)
        arr = transform(arr, 0, 0, 0, 1.0 + 0.06 * u)
        save(arr, f"{d}/f{n1 + j + 1:04d}.png")
    print("F4", n, "frames, photo from", src)


todo = sys.argv[1].split(",") if len(sys.argv) > 1 else ["A2", "F1", "F4"]
for sid in todo:
    {"A2": a2, "F1": f1, "F4": f4}[sid]()
