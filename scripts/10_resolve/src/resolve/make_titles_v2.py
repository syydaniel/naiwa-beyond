"""Titles for the cut of audio/v8/cut.py. Same typography and clip format as make_titles.py (its helpers are reused), plus:
  pro       THE OPENING: text on black over the first notes of the score: the credit, then the film's
            epigraph, each line arriving out of a soft blur
  card      the black holds with a day count: 第 316 天 (before the bud time-lapse), 第 1311 天 (before the mothership)
  cap       the day counts that stay over the picture (DAY 5 / 23 / 318)
  credits   every entry arrives on a BEAT of the score (80 BPM: 0.75 s), popping out of a small blur with a flash;
            sections leave together
  sub / title / open (the title in space) as in make_titles.py, timed from this cut.
Times come from audio/v8/pre/cues.json (the spoken lines) and audio/v8/cut.py (the cut).
Writes resolve/titles_v2/*.mov, {zh,en,bilingual}.srt and manifest.json.
Usage: python3 src/resolve/make_titles_v2.py [kinds ...]   (PREVIEW=1: stills in resolve/titles_v2/_preview only)"""
import os, sys
R = "~/Movies/NAIWA_BEYOND"
_src = open(f"{R}/src/resolve/make_titles.py").read().split("PREVIEW_T = {}")[0]
_src = _src.replace('OUT = f"{R}/resolve/titles_v1"', 'OUT = f"{R}/resolve/titles_v2"').replace("audio/v7/pre/cues.json", "audio/v8/pre/cues.json").replace("_tmp_titles", "_tmp_titles_v2")
exec(_src)
sys.path.insert(0, f"{R}/audio/v8"); import cut as CUT
BEAT = 60.0 / CUT.BPM; PREVIEW_T = {}
os.makedirs(OUT, exist_ok=True); want = [a for a in sys.argv[1:]] or ["sub", "cap", "card", "pro", "title", "open", "credits"]; MAN = []
INK, INK2, DIMC = (247, 241, 226), (232, 226, 212), (150, 146, 138)


def sstep(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


class Sprite:
    """one line of text as its own little image (cropped), with where it sits in the frame"""
    def __init__(self, draw_fn, pad=40):
        im, d = layer(); draw_fn(d); a = np.asarray(im); ys, xs = np.where(a[:, :, 3] > 0)
        self.x0, self.y0 = max(0, xs.min() - pad), max(0, ys.min() - pad); self.x1, self.y1 = min(W, xs.max() + pad), min(H, ys.max() + pad)
        self.im = im.crop((self.x0, self.y0, self.x1, self.y1))

    def draw(self, canvas, alpha=1.0, blur=0.0, scale=1.0, dy=0.0, gain=1.0):
        """composite onto a float RGBA canvas (premultiplied by alpha here)"""
        if alpha <= 0.002: return
        im = self.im
        if blur > 0.3: im = im.filter(ImageFilter.GaussianBlur(blur))
        w, h = im.size
        if abs(scale - 1) > 1e-3:
            im = im.resize((max(2, int(round(w * scale))), max(2, int(round(h * scale)))), Image.LANCZOS)
        cx, cy = (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2 + dy; x = int(round(cx - im.size[0] / 2)); y = int(round(cy - im.size[1] / 2))
        a = np.asarray(im, np.float32); xa, ya = max(0, x), max(0, y); xb, yb = min(W, x + im.size[0]), min(H, y + im.size[1])
        if xb <= xa or yb <= ya: return
        s = a[ya - y: yb - y, xa - x: xb - x]; al = s[:, :, 3:4] / 255.0 * alpha
        dst = canvas[ya:yb, xa:xb]; dst[:, :, :3] = dst[:, :, :3] * (1 - al) + np.minimum(255.0, s[:, :, :3] * gain) * al; dst[:, :, 3:4] = np.maximum(dst[:, :, 3:4], al * 255.0)


def line(text, y, font, col, track=0.0, x=None, anchor="m"):
    return Sprite(lambda d: put(d, (W / 2 if x is None else x, y), text, font, col + (255,), track=track, anchor=anchor))


def reveal(sp, t, t_in, t_out, d_in=0.9, d_out=0.8, blur=10.0, rise=14.0, canvas=None):
    """a line that comes out of a soft blur, a little from below, and leaves the same way"""
    k = sstep((t - t_in) / d_in) * sstep((t_out - t) / d_out)
    if k > 0: sp.draw(canvas, alpha=k, blur=blur * (1 - sstep((t - t_in) / d_in)), dy=rise * (1 - sstep((t - t_in) / d_in)) - 6.0 * (1 - sstep((t_out - t) / d_out)))
    return k


def canvas0(opaque):
    c = np.zeros((H, W, 4), np.float32)
    if opaque: c[:, :, 3] = 255.0
    return c


def to_img(c): return Image.fromarray(np.clip(c, 0, 255).astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ subtitles (as in make_titles.py)
if "sub" in want:
    srt = {"zh": [], "en": [], "bilingual": []}
    for n_, (key, t) in enumerate(C["vo"]):
        cue = next(c for c in C["cues"] if c["bus"] == "DX" and c["src"] == key and abs(c["t"] - t) < 0.01); mem = "memory" in cue["note"]
        who = "memory" if mem else CH[key]["speaker"]; zh = CH[key]["text"]; en = EN[key]; col = COL[who]
        if who == "lian":
            fz, fe, trz, tre, yz, ye = LT_D(70), AV_M(42), 5, 1.0, H - 262, H - 166
        else:
            fz, fe, trz, tre, yz, ye = SO_B(76), (BK_SI if mem else BK_S)(50), 4, 0.8, H - 268, H - 168
        def draw(d, fill, zh=zh, en=en, fz=fz, fe=fe, col=col, trz=trz, tre=tre, yz=yz, ye=ye):
            put(d, (W / 2, yz), zh, fz, fill or col + (255,), track=trz, anchor="m")
            put(d, (W / 2, ye), en, fe, fill or tuple(int(c * 0.93) for c in col) + (255,), track=tre, anchor="m")
        im = shadowed(draw); f0 = int(round((t - 0.04) * FPS)); f1 = int(round((t + cue["dur"] + 0.42) * FPS)); n = f1 - f0
        name = f"sub{n_ + 1:02d}_{key}"; MAN.append(dict(kind="sub", file=encode(name, fader(im, n, 4, 7), n), start_frame=f0, frames=n, text=zh, en=en))
        for k_, txt in (("zh", zh), ("en", en), ("bilingual", zh + "\n" + en)):
            srt[k_].append(f"{n_ + 1}\n{srt_t(f0 / FPS)} --> {srt_t(f1 / FPS)}\n{txt}\n")
        print("sub", key, round(f0 / FPS, 2), n, flush=True)
    for k_, v in srt.items():
        open(f"{OUT}/{k_}.srt", "w").write("\n".join(v))
# ------------------------------------------------------------------ day counts over the picture
if "cap" in want:
    for sid, zh, en in (("D1", "第 5 天", "DAY 5"), ("D7", "第 23 天", "DAY 23"), ("E2", "第 318 天", "DAY 318")):
        def draw(d, fill, zh=zh, en=en):
            put(d, (236, H - 340), zh, SO_R(72), fill or (244, 238, 224, 255), track=10); put(d, (240, H - 238), en, BK_S(40), fill or (226, 220, 206, 255), track=14)
        im = shadowed(draw, blur=8, alpha=170); n = int(3.4 * FPS); f0 = int(round((HS[sid] + 0.45) * FPS))
        MAN.append(dict(kind="cap", file=encode(f"cap_{sid}", fader(im, n, 14, 18), n), start_frame=f0, frames=n, text=zh)); print("cap", sid, flush=True)
# ------------------------------------------------------------------ day counts on black
if "card" in want:
    for sid, zh, en in (("BLK2", "第 316 天", "DAY 316"), ("BLK4", "第 1311 天", "DAY 1311")):
        a = line(zh, H * 0.5 - 118, SO_R(124), INK, track=30); b = line(en, H * 0.5 + 74, BK_S(48), INK2, track=30)
        dur = CUT.DUR[sid]; n = int(round(dur * FPS))
        def fn(i, a=a, b=b, dur=dur):
            t = i / FPS; c = canvas0(False); reveal(a, t, 0.30, dur - 0.20, 0.55, 0.45, 8.0, 10.0, c); reveal(b, t, 0.55, dur - 0.20, 0.55, 0.45, 6.0, 8.0, c); return to_img(c), None
        MAN.append(dict(kind="card", file=encode(f"card_{sid}", fn, n), start_frame=int(round(CUT.H[sid] * FPS)), frames=n, text=zh)); print("card", sid, flush=True)
# ------------------------------------------------------------------ the opening: text on black
if "pro" in want:
    dur = CUT.DUR["PRO"]; n = int(round(dur * FPS)); u = dur / 12.0                         # laid out for 12 s (4 bars), scaled with the hold
    c1 = line("syydaniel 作品", H * 0.5 - 70, SO_R(74), INK, track=18); c2 = line("A FILM BY SYYDANIEL", H * 0.5 + 46, BK_S(38), INK2, track=20)
    e1 = line("莲子能睡一千年。", H * 0.5 - 196, SO_R(104), INK, track=22); e2 = line("找到水，它就会醒。", H * 0.5 - 40, SO_R(104), INK, track=22)
    e3 = line("A lotus seed can sleep a thousand years.", H * 0.5 + 132, BK_SI(46), INK2, track=3); e4 = line("Find water, and it will wake.", H * 0.5 + 200, BK_SI(46), INK2, track=3)
    def fn(i):
        t = i / FPS / u; c = canvas0(False)
        reveal(c1, t, 0.55, 2.60, 0.8, 0.6, 9.0, 12.0, c); reveal(c2, t, 0.80, 2.60, 0.8, 0.6, 7.0, 10.0, c)
        reveal(e1, t, 2.95, 11.0, 1.1, 0.9, 12.0, 16.0, c); reveal(e3, t, 4.45, 11.0, 1.0, 0.9, 8.0, 10.0, c)
        reveal(e2, t, 5.95, 11.0, 1.1, 0.9, 12.0, 16.0, c); reveal(e4, t, 7.45, 11.0, 1.0, 0.9, 8.0, 10.0, c)
        return to_img(c), None
    PREVIEW_T["pro"] = None
    MAN.append(dict(kind="pro", file=encode("pro", fn, n), start_frame=0, frames=n, text="莲子能睡一千年。找到水，它就会醒。")); print("pro", flush=True)
    if os.environ.get("PREVIEW"):
        for k_, i in (("a", int(2.4 * FPS * u)), ("b", int(6.0 * FPS * u)), ("c", int(9.0 * FPS * u))):
            fn(i)[0].convert("RGB").resize((1920, 804), Image.LANCZOS).save(f"{OUT}/_preview/pro_{k_}.jpg", quality=90)
# ------------------------------------------------------------------ the title over the end of the last shot
if "title" in want:
    def draw(d, fill):
        put(d, (W / 2, H * 0.545), "奶蛙 · 彼岸", SO_R(150), fill or INK + (255,), track=26, anchor="m"); put(d, (W / 2, H * 0.545 + 214), "NAIWA · BEYOND", BK_S(54), fill or INK2 + (255,), track=34, anchor="m")
    im = shadowed(draw, blur=14, alpha=150, outline=1); t0 = CUT.E("G10") - 6.0; n = int(round(7.3 * FPS))
    MAN.append(dict(kind="title", file=encode("title", fader(im, n, 36, 24), n), start_frame=int(round(t0 * FPS)), frames=n, text="奶蛙 · 彼岸")); print("title", flush=True)
# ------------------------------------------------------------------ the title in space, after the launch
if "open" in want:
    def draw(d, fill):
        put(d, (W * 0.705, H * 0.36), "奶蛙 · 彼岸", SO_R(150), fill or INK + (255,), track=26, anchor="m"); put(d, (W * 0.705, H * 0.36 + 214), "NAIWA · BEYOND", BK_S(54), fill or INK2 + (255,), track=34, anchor="m")
    im = shadowed(draw, blur=14, alpha=120, outline=1); n = int(round(4.5 * FPS))
    MAN.append(dict(kind="open", file=encode("open_title", fader(im, n, 34, 24), n), start_frame=int(round(CUT.a2(62.1) * FPS)), frames=n, text="奶蛙 · 彼岸")); print("open", flush=True)
# ------------------------------------------------------------------ credits on the beat
if "credits" in want:
    HEAD, BODY = (236, 230, 216), (222, 216, 203); CY = H / 2
    def head(zh, en, y): return [("h", line(zh, y, SO_R(66), DIMC, track=22)), ("h", line(en, y + 98, BK_S(38), DIMC, track=16))]
    def row(zh, en, y):
        return Sprite(lambda d: (put(d, (W / 2 - 60, y), zh, SO_R(62), BODY + (255,), track=5, anchor="r"), put(d, (W / 2 + 60, y + 2), en, BK_R(62), BODY + (255,), track=1.5)))
    def small(txt, y, zh=False): return line(txt, y, (SO_R(48) if zh else BK_R(48)), (176, 171, 161), track=2.5)
    EV = []                                                             # (beat in, beat out, sprite, kind)
    def sec(b0, b1, heads, items):
        for k, (_, sp) in enumerate(heads): EV.append((b0 + 0.0, b1, sp, "head"))
        for b, sp, kind in items: EV.append((b0 + b, b1, sp, kind))
    # the ending song 《留灯》 (compose_v10.py), 80 BPM: intro 0-8, verse 8-40 (a man, a woman), chorus 40-72, interlude 72-80, last chorus in E 80-112,
    # outro 112-124, the last chord rings to 128 (the credits are 96 s). One section of credits to each part; the sung words at the foot of the frame.
    sec(2, 14.4, head("导演 · 故事 · 制作", "DIRECTED, WRITTEN AND PRODUCED BY", CY - 250), [(2, line("syydaniel", CY - 10, BK_R(170), HEAD, track=16), "big")])
    sec(16, 30.4, head("角色与配音", "CAST AND VOICES", CY - 420), [(2, row("奶蛙", "Naiwa", CY - 170), "row"), (3, row("爷爷", "Grandpa", CY - 42), "row"), (4, row("莲 · 飞船智能", "Lian, the ship", CY + 86), "row"),
        (5, small("三个角色的声音均由 Qwen3-TTS 合成", CY + 270, True), "small"), (5.5, small("All three voices were synthesised with Qwen3-TTS", CY + 366), "small")])
    sec(32, 50.4, head("人工智能协作", "MADE WITH", CY - 470), [(2, row("场景 · 动画 · 渲染 · 剪辑", "Claude Code · Claude Opus (Anthropic)", CY - 220), "row"), (4, row("作曲 · 配器 · 声音设计 · 混音", "Claude Code · Claude Opus (Anthropic)", CY - 92), "row"),
        (6, row("前期搭建", "Codex (OpenAI)", CY + 36), "row"), (8, row("配音与挑选", "Qwen3-TTS · Whisper large-v3-turbo", CY + 164), "row"), (10, row("贴图与参考图", "GPT Image (OpenAI)", CY + 292), "row")])
    sec(52, 70.4, head("片尾曲《留灯》", "END SONG  “KEEPING THE LIGHT”", CY - 470), [(2, row("作词 · 作曲 · 编曲", "Claude Opus (Anthropic)", CY - 230), "row"),
        (3, row("演唱（AI 人声）", "ACE-Step 1.5", CY - 102), "row"), (5, row("钢琴", "Salamander Grand Piano", CY + 40), "row"), (5.5, small("Yamaha C5, recorded by Alexander Holm  ·  CC BY 3.0", CY + 136), "small"),
        (7, row("管弦乐与合唱", "Sonatina Symphonic Orchestra", CY + 252), "row"), (7.5, small("Mattias Westlund  ·  CC Sampling Plus 1.0  ·  played with FluidSynth and a sampler written for this film", CY + 348), "small")])
    sec(74, 100.4, head("软件与素材", "SOFTWARE AND ASSETS", CY - 470), [
        (2, small("Blender 5.2 (Cycles, EEVEE)  ·  DaVinci Resolve Studio 21  ·  FFmpeg  ·  Python", CY - 210), "small"),
        (5, small("polygoniq botaniq and aquatiq  ·  KitBash3D  ·  Cloudscapes V2  ·  Space Opera Textures (Fraser FX)  ·  Poly Haven (CC0)", CY - 114), "small"),
        (8, small("Terrain: ArcticDEM, Polar Geospatial Center  ·  Milky Way panorama: ESO / S. Brunier (CC BY 4.0)", CY - 18), "small"),
        (11, small("Planet textures: Solar System Scope (CC BY 4.0)  ·  Sound effects: Final Cut Pro and Fairlight sound libraries", CY + 78), "small"),
        (14, small("Impulse responses: Apple  ·  Spatial audio: Apple HRTF  ·  Sound search: LAION CLAP", CY + 174), "small")])
    sec(104, 127.6, [], [(0, line("谢谢观看", CY - 120, SO_R(96), HEAD, track=30), "big"), (2, line("THANK YOU FOR WATCHING", CY + 40, BK_S(44), DIMC, track=24), "row"), (4, line("© 2026 syydaniel", CY + 150, BK_R(44), DIMC, track=6), "small")])
    LYR = [(8.3, 22.6, "沉睡的种子，从不问路；", "A sleeping seed never asks the way;"), (23.0, 39.6, "只要还记得水声，就不怕等。", "while it remembers the sound of water, it is not afraid to wait."),
           (39.0, 55.6, "走得再远，也是为了归途；", "however far we go, it is to find the way home;"), (55.0, 71.6, "所谓彼岸，是有人为你留灯。", "the far shore is where someone keeps a light for you."),
           (79.0, 95.6, "等到花开，我就成了归途；", "when the flower opens, I become the way home;"), (95.0, 113.5, "所谓彼岸，是我为你留的灯。", "the far shore is the light I keep for you.")]
    for b0, b1, zh, en in LYR:                                          # the words of the song, small, at the foot of the frame
        EV.append((b0, b1, Sprite(lambda d, zh=zh, en=en: (put(d, (W / 2, H - 196), zh, SO_R(50), (214, 208, 196, 255), track=6, anchor="m"), put(d, (W / 2, H - 128), en, BK_SI(34), (170, 165, 156, 255), track=1, anchor="m"))), "row"))
    POP = dict(head=(0.30, 5.0, 1.0, 1.0), row=(0.26, 7.0, 1.035, 1.35), small=(0.26, 5.0, 1.02, 1.25), big=(0.34, 12.0, 1.10, 1.6))      # (seconds, blur px, start scale, flash)
    n = int(round(CUT.CREDITS * FPS))
    def fn(i):
        t = i / FPS; c = canvas0(True); busy = False
        for b0, b1, sp, kind in EV:
            ti, to = b0 * BEAT, b1 * BEAT
            if t < ti or t >= to: continue
            d, bl, sc, fl = POP[kind]; k = sstep((t - ti) / d); ko = sstep((to - t) / 0.45)
            if k < 1.0 or ko < 1.0: busy = True
            sp.draw(c, alpha=k * ko, blur=bl * (1 - k), scale=sc + (1.0 - sc) * k, dy=-10.0 * (1 - ko), gain=1.0 + (fl - 1.0) * max(0.0, 1.0 - (t - ti) / (d * 1.8)))
            if (t - ti) < d * 1.8: busy = True
        return to_img(c), (None if busy else "hold%d" % sum(1 for b0, b1, sp, kind in EV if b0 * BEAT <= t < b1 * BEAT))
    MAN.append(dict(kind="credits", file=encode("credits_%ds" % round(CUT.CREDITS), fn, n, alpha=False), start_frame=int(round(CUT.FILM * FPS)), frames=n, text="credits")); print("credits", flush=True)
    if os.environ.get("PREVIEW") or os.environ.get("STILLS"):
        os.makedirs(f"{OUT}/_preview", exist_ok=True)
        for k_, bt in enumerate((6.0, 22.0, 30.0, 45.0, 60.0, 66.0, 90.0, 100.0, 118.0)):
            fn(int(bt * BEAT * FPS))[0].convert("RGB").resize((1920, 804), Image.LANCZOS).save(f"{OUT}/_preview/credits_{k_}.jpg", quality=90)
if os.environ.get("PREVIEW"):
    raise SystemExit("preview only")
mp = f"{OUT}/manifest.json"; old = json.load(open(mp)) if os.path.exists(mp) else []
kinds = {x["kind"] for x in MAN}; keep = [m for m in old if m["kind"] not in kinds]
json.dump(sorted(keep + MAN, key=lambda m: m["start_frame"]), open(mp, "w"), ensure_ascii=False, indent=1)
print("manifest", len(keep + MAN))
