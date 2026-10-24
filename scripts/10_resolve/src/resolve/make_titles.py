"""Titles for the DaVinci fine cut, rendered at the 4K timeline size 3840x1608 as ProRes 4444 clips with
PREMULTIPLIED alpha (one clip per event, so each can still be moved or trimmed in Resolve):
  subtitles   bilingual (Chinese over English) for the 14 spoken lines, times from audio/v7/pre/cues.json; Lian (ship AI)
              pale cyan, Grandpa's remembered lines dim and warm, English in italics for both
  captions    the day counts of the story (DAY 5 / 23 / 315 / 318 / 1311), lower left
  title       奶蛙 · 彼岸 / NAIWA · BEYOND over the end of the last shot (it outlives the fade to black)
  credits     four cards on black (28 s), opaque
Also writes resolve/titles_v1/{zh,en,bilingual}.srt and manifest.json (file, start second, frames, kind).
Usage: python3 src/resolve/make_titles.py [kinds ...]   kinds: sub cap title open credits (default all)"""
import json, os, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = "~/Movies/NAIWA_BEYOND"; OUT = f"{R}/resolve/titles_v1"; TMP = f"{R}/resolve/_tmp_titles"; FPS = 24; W, H = 3840, 1608
VER = int(os.environ.get("VER", "1"))
PF = "/System/Library/AssetsV2/com_apple_MobileAsset_Font8/86ba2c91f017a3749571a82f2c6d890ac7ffb2fb.asset/AssetData/PingFang.ttc"
ST = "/System/Library/Fonts/Supplemental/Songti.ttc"; AV = "/System/Library/Fonts/Avenir Next.ttc"
def F(path, idx, size): return ImageFont.truetype(path, size, index=idx)
PF_M, PF_R, PF_L = (lambda s: F(PF, 7, s)), (lambda s: F(PF, 3, s)), (lambda s: F(PF, 15, s))
SO_R, SO_B, SO_L = (lambda s: F(ST, 6, s)), (lambda s: F(ST, 1, s)), (lambda s: F(ST, 3, s))
AV_R, AV_M, AV_I, AV_MI, AV_D = (lambda s: F(AV, 7, s)), (lambda s: F(AV, 5, s)), (lambda s: F(AV, 4, s)), (lambda s: F(AV, 6, s)), (lambda s: F(AV, 2, s))
# The film's typography (chosen from a six-way comparison sheet,
# resolve/titles_v1/_fonts/compare*.jpg): the living characters speak in Songti SC Bold + Baskerville (the type of the
# title), the ship's intelligence in Lantinghei SC Demibold + Avenir Next (a machine's clean sans), pale cyan.
_A = "/System/Library/AssetsV2/com_apple_MobileAsset_Font8"
LTH = f"{_A}/f14049099a04e570b893c01d9a4cd71f87c9e8d8.asset/AssetData/Lantinghei.ttc"; BK = "/System/Library/Fonts/Supplemental/Baskerville.ttc"
LT_D = (lambda s: F(LTH, 0, s)); BK_R, BK_I, BK_S, BK_SI = (lambda s: F(BK, 0, s)), (lambda s: F(BK, 2, s)), (lambda s: F(BK, 4, s)), (lambda s: F(BK, 5, s))
C = json.load(open(f"{R}/audio/v7/pre/cues.json")); FILM, END, HS = C["film"], C["end"], C["shots"]
CH = json.load(open(f"{R}/vo/choice.json"))
EN = {"L01": "Our ponds dried up, one after another.", "L02": "A lotus seed can sleep a thousand years. Find water, and it will wake.",
      "L03": "When the lotus glows, we will come and find you.", "L04": "Lotus, liftoff.", "L05": "Wormhole ahead. On the other side, there is water.",
      "L13": "Touchdown. The air outside is breathable.", "L11": "Salty.", "L06": "Liquid water detected.", "L12": "Wake up.",
      "L14": "Grandpa, the lotus has bloomed. It is glowing.", "L10": "Coordinates confirmed. Transmitting home.", "L07": "Grandpa, I found us a new pond."}
COL = {"naiwa": (247, 242, 230), "grandpa": (247, 242, 230), "lian": (160, 229, 237), "memory": (224, 213, 192)}


def tw(d, text, font, track=0.0):
    return sum(d.textlength(ch, font=font) for ch in text) + track * max(0, len(text) - 1) if track else d.textlength(text, font=font)


def put(d, xy, text, font, fill, track=0.0, anchor="l"):
    """text with letter spacing; anchor l / m / r on the x of xy"""
    x, y = xy; w = tw(d, text, font, track)
    x = x - w / 2 if anchor == "m" else (x - w if anchor == "r" else x)
    if not track:
        d.text((x, y), text, font=font, fill=fill); return w
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill); x += d.textlength(ch, font=font) + track
    return w


def layer():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)


def shadowed(draw_fn, blur=7, alpha=215, off=(0, 3), outline=2):
    """text drawn by draw_fn(d, fill_override) over its own soft shadow and a thin dark edge"""
    sh, ds = layer(); draw_fn(ds, (0, 0, 0, 255))
    a = np.asarray(sh)[:, :, 3]
    edge = Image.fromarray(a).filter(ImageFilter.MaxFilter(2 * outline + 1)).filter(ImageFilter.GaussianBlur(1.2))
    soft = Image.fromarray(a).filter(ImageFilter.GaussianBlur(blur))
    soft = Image.fromarray(np.roll(np.asarray(soft), off[1], 0))
    al = np.maximum(np.asarray(edge, np.float32) * 0.62, np.asarray(soft, np.float32) * (alpha / 255.0))
    base = Image.merge("RGBA", [Image.new("L", (W, H), 0)] * 3 + [Image.fromarray(np.clip(al, 0, 255).astype(np.uint8))])
    top, dt = layer(); draw_fn(dt, None); return Image.alpha_composite(base, top)


def encode(name, frames_fn, n, alpha=True):
    """frames_fn(i) -> RGBA PIL image (straight alpha); written premultiplied"""
    out = f"{OUT}/{name}_v{VER}.mov"
    if os.environ.get("PREVIEW"):                                        # look at it over the picture first: no encode
        im, _ = frames_fn(n // 2); t = PREVIEW_T.get(name)
        if name == "open_title":
            bg = Image.open(f"{R}/work/a12/act2_seq/s_00060.png").convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
        elif name == "open_credit":
            bg = Image.open(f"{R}/frames/v5/PRO/00_CAM_P1/f_0050.png").convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
        elif t is not None and t >= C["shots"]["A1"]:
            ids = list(HS); sid = [k for k in ids if HS[k] <= t][-1]; f = int((t - HS[sid]) * FPS) + 1
            bg = Image.open(f"{R}/work/bay/full100/{sid}/f{f:04d}.png").convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
        else:
            bg = Image.new("RGBA", (W, H), (150, 120, 80, 255) if alpha else (0, 0, 0, 255))
        os.makedirs(f"{OUT}/_preview", exist_ok=True); Image.alpha_composite(bg, im.convert("RGBA")).convert("RGB").save(f"{OUT}/_preview/{name}.jpg", quality=90)
        return out
    if os.path.exists(out):
        return out
    d = f"{TMP}/{name}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); last = None; lastp = None
    for i in range(n):
        im, key = frames_fn(i)
        if key is not None and key == last:
            os.symlink(lastp, f"{d}/{i:05d}.png"); continue
        a = np.asarray(im.convert("RGBA"), np.float32); a[:, :, :3] *= a[:, :, 3:4] / 255.0
        p = f"{d}/{i:05d}.png"; (Image.fromarray(a.astype(np.uint8), "RGBA") if alpha else Image.fromarray(a[:, :, :3].astype(np.uint8), "RGB")).save(p, compress_level=1)
        last, lastp = key, p
    pf = ["-pix_fmt", "yuva444p10le"] if alpha else ["-pix_fmt", "yuv444p10le"]
    subprocess.run(["nice", "-n", "10", "ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{d}/%05d.png", "-vf", "scale=out_color_matrix=bt709:out_range=limited",
                    "-c:v", "prores_ks", "-profile:v", "4444", "-vendor", "apl0", "-qscale:v", "4", *pf, "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                    "-threads", "6", out + ".tmp.mov"], check=True)
    os.rename(out + ".tmp.mov", out); shutil.rmtree(d, ignore_errors=True); return out


def fader(im, n, fi, fo):
    """static image with a fade in over fi frames and out over fo frames"""
    a0 = np.asarray(im, np.uint8)
    def fn(i):
        k = min(1.0, (i + 1) / max(1, fi)) * min(1.0, (n - i) / max(1, fo)); k = k * k * (3 - 2 * k)
        if k >= 0.999:
            return im, "full"
        b = a0.copy(); b[:, :, 3] = (b[:, :, 3].astype(np.float32) * k).astype(np.uint8); return Image.fromarray(b, "RGBA"), None
    return fn


def srt_t(t):
    ms = int(round(t * 1000)); return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


PREVIEW_T = {}
os.makedirs(OUT, exist_ok=True); want = sys.argv[1:] or ["sub", "cap", "title", "open", "credits"]; MAN = []
# ------------------------------------------------------------------ subtitles
if "sub" in want:
    srt = {"zh": [], "en": [], "bilingual": []}
    for n_, (key, t) in enumerate(C["vo"]):
        cue = next(c for c in C["cues"] if c["bus"] == "DX" and c["src"] == key and abs(c["t"] - t) < 0.01); mem = "memory" in cue["note"]
        who = "memory" if mem else CH[key]["speaker"]; zh = CH[key]["text"]; en = EN[key]; col = COL[who]; ital = who in ("lian", "memory")
        if who == "lian":
            fz, fe, trz, tre, yz, ye = LT_D(70), AV_M(42), 5, 1.0, H - 262, H - 166
        else:
            fz, fe, trz, tre, yz, ye = SO_B(76), (BK_SI if mem else BK_S)(50), 4, 0.8, H - 268, H - 168
        def draw(d, fill, zh=zh, en=en, fz=fz, fe=fe, col=col, trz=trz, tre=tre, yz=yz, ye=ye):
            put(d, (W / 2, yz), zh, fz, fill or col + (255,), track=trz, anchor="m")
            put(d, (W / 2, ye), en, fe, fill or tuple(int(c * 0.93) for c in col) + (255,), track=tre, anchor="m")
        im = shadowed(draw); f0 = int(round((t - 0.04) * FPS)); f1 = int(round((t + cue["dur"] + 0.42) * FPS)); n = f1 - f0
        name = f"sub{n_ + 1:02d}_{key}"; PREVIEW_T[name] = t + 0.8; MAN.append(dict(kind="sub", file=encode(name, fader(im, n, 4, 7), n), start_frame=f0, frames=n, text=zh, en=en))
        for k_, txt in (("zh", zh), ("en", en), ("bilingual", zh + "\n" + en)):
            srt[k_].append(f"{n_ + 1}\n{srt_t(f0 / FPS)} --> {srt_t(f1 / FPS)}\n{txt}\n")
        print("sub", key, round(f0 / FPS, 2), n, flush=True)
    for k_, v in srt.items():
        open(f"{OUT}/{k_}.srt", "w").write("\n".join(v))
# ------------------------------------------------------------------ day captions
if "cap" in want:
    for sid, zh, en in (("D1", "第 5 天", "DAY 5"), ("D7", "第 23 天", "DAY 23"), ("E1", "第 315 天", "DAY 315"), ("E2", "第 318 天", "DAY 318"), ("G2", "第 1311 天", "DAY 1311")):
        def draw(d, fill, zh=zh, en=en):
            w = put(d, (236, H - 340), zh, SO_R(72), fill or (244, 238, 224, 255), track=10)
            put(d, (240, H - 238), en, BK_S(40), fill or (226, 220, 206, 255), track=14)
        im = shadowed(draw, blur=8, alpha=170); n = int(3.4 * FPS); f0 = int(round((HS[sid] + 0.45) * FPS))
        PREVIEW_T[f"cap_{sid}"] = HS[sid] + 1.5
        MAN.append(dict(kind="cap", file=encode(f"cap_{sid}", fader(im, n, 14, 18), n), start_frame=f0, frames=n, text=zh)); print("cap", sid, flush=True)
# ------------------------------------------------------------------ the title
if "title" in want:
    def draw(d, fill):
        put(d, (W / 2, H * 0.545), "奶蛙 · 彼岸", SO_R(150), fill or (247, 241, 226, 255), track=26, anchor="m")
        put(d, (W / 2, H * 0.545 + 214), "NAIWA · BEYOND", BK_S(54), fill or (232, 226, 212, 255), track=34, anchor="m")
    im = shadowed(draw, blur=14, alpha=150, outline=1); t0 = FILM - 6.0; n = int(round(7.3 * FPS))               # until 1.3 s after the picture is gone
    PREVIEW_T["title"] = FILM - 3.0
    MAN.append(dict(kind="title", file=encode("title", fader(im, n, 36, 24), n), start_frame=int(round(t0 * FPS)), frames=n, text="奶蛙 · 彼岸")); print("title", flush=True)
# ------------------------------------------------------------------ opening: the credit over the first shot, the title in the
# black of space after the launch (the ship is a point of light top left, the home world bottom left: the title sits right)
if "open" in want:
    def draw(d, fill):
        put(d, (W / 2, H * 0.445), "syydaniel 作品", SO_R(70), fill or (244, 238, 224, 255), track=18, anchor="m")
        put(d, (W / 2, H * 0.445 + 112), "A FILM BY SYYDANIEL", BK_S(36), fill or (226, 220, 206, 255), track=20, anchor="m")
    im = shadowed(draw, blur=10, alpha=170, outline=1); n = int(round(2.5 * FPS)); PREVIEW_T["open_credit"] = None
    MAN.append(dict(kind="open", file=encode("open_credit", fader(im, n, 22, 18), n), start_frame=int(round(0.85 * FPS)), frames=n, text="syydaniel 作品"))
    def draw(d, fill):
        put(d, (W * 0.705, H * 0.36), "奶蛙 · 彼岸", SO_R(150), fill or (247, 241, 226, 255), track=26, anchor="m")
        put(d, (W * 0.705, H * 0.36 + 214), "NAIWA · BEYOND", BK_S(54), fill or (232, 226, 212, 255), track=34, anchor="m")
    im = shadowed(draw, blur=14, alpha=120, outline=1); n = int(round(4.5 * FPS)); PREVIEW_T["open_title"] = None
    MAN.append(dict(kind="open", file=encode("open_title", fader(im, n, 34, 24), n), start_frame=int(round(62.1 * FPS)), frames=n, text="奶蛙 · 彼岸")); print("open", flush=True)
# ------------------------------------------------------------------ credits
if "credits" in want:
    HEAD, BODY, DIM = (236, 230, 216, 255), (222, 216, 203, 255), (150, 146, 138, 255)
    def card(lines, y0=None):
        """lines: (kind, zh, en) with kind h (heading) / r (role row: zh left of centre, en right) / c (centred) / s (small centred) / gap"""
        im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
        hgt = sum({"h": 200, "r": 128, "c": 128, "s": 96, "big": 240, "gap": 60}[l[0]] for l in lines); y = (H - hgt) / 2 if y0 is None else y0
        for kind, zh, en in lines:
            if kind == "h":
                put(d, (W / 2, y), zh, SO_R(66), DIM, track=22, anchor="m"); put(d, (W / 2, y + 98), en, BK_S(38), DIM, track=16, anchor="m"); y += 200
            elif kind == "r":
                put(d, (W / 2 - 60, y), zh, SO_R(62), BODY, track=5, anchor="r"); put(d, (W / 2 + 60, y + 2), en, BK_R(62), BODY, track=1.5); y += 128
            elif kind == "c":
                w1 = tw(d, zh, PF_L(60), 4); w2 = tw(d, en, AV_R(54), 2); x = W / 2 - (w1 + 80 + w2) / 2
                put(d, (x, y), zh, PF_L(60), BODY, track=4); put(d, (x + w1 + 80, y + 6), en, AV_R(54), DIM, track=2); y += 128
            elif kind == "s":
                put(d, (W / 2, y), zh if not en else zh + "    " + en, SO_R(48) if zh and not en else BK_R(48), (176, 171, 161, 255), track=2.5, anchor="m"); y += 96
            elif kind == "big":
                put(d, (W / 2, y), zh, BK_R(150), HEAD, track=16, anchor="m"); y += 240
            else:
                y += 60
        return im
    CARDS = [
        (1.7, 7.3, [("h", "导演 · 故事 · 制作", "DIRECTED, WRITTEN AND PRODUCED BY"), ("gap", "", ""), ("big", "syydaniel", "")]),
        (7.7, 13.9, [("h", "角色与配音", "CAST AND VOICES"), ("gap", "", ""), ("r", "奶蛙", "Naiwa"), ("r", "爷爷", "Grandpa"), ("r", "莲 · 飞船智能", "Lian, the ship"),
                     ("gap", "", ""), ("s", "三个角色的声音均由 Qwen3-TTS 合成", ""), ("s", "", "All three voices were synthesised with Qwen3-TTS")]),
        (14.3, 20.5, [("h", "人工智能协作", "MADE WITH"), ("gap", "", ""),
                      ("r", "场景 · 动画 · 渲染 · 声音 · 剪辑", "Claude Code · Claude Opus (Anthropic)"), ("r", "前期搭建", "Codex (OpenAI)"),
                      ("r", "配乐", "ACE-Step 1.5"), ("r", "配音与挑选", "Qwen3-TTS · Whisper large-v3-turbo"), ("r", "贴图与参考图", "GPT Image (OpenAI)")]),
        (20.9, 27.4, [("h", "软件与素材", "SOFTWARE AND ASSETS"), ("gap", "", ""),
                      ("s", "", "Blender 5.2 (Cycles, EEVEE)  ·  DaVinci Resolve Studio 21  ·  FFmpeg  ·  FluidSynth  ·  Python"),
                      ("s", "", "polygoniq botaniq and aquatiq  ·  KitBash3D  ·  Cloudscapes V2  ·  Space Opera Textures (Fraser FX)  ·  Poly Haven (CC0)"),
                      ("s", "", "Terrain: ArcticDEM, Polar Geospatial Center  ·  Milky Way panorama: ESO / S. Brunier (CC BY 4.0)"),
                      ("s", "", "Planet textures: Solar System Scope (CC BY 4.0)  ·  Sound effects: Final Cut Pro and Fairlight sound libraries"),
                      ("gap", "", ""), ("gap", "", ""), ("s", "", "© 2026 syydaniel")]),
    ]
    imgs = [(a, b, np.asarray(card(l), np.float32)) for a, b, l in CARDS]; n = int(round((END - FILM) * FPS)); black = np.zeros((H, W, 4), np.float32); black[:, :, 3] = 255
    def fn(i):
        t = i / FPS
        for a, b, arr in imgs:
            if a <= t < b:
                k = min(1.0, (t - a) / 0.6) * min(1.0, (b - t) / 0.6); k = k * k * (3 - 2 * k)
                if k >= 0.999:
                    return Image.fromarray(arr.astype(np.uint8), "RGBA"), f"card{a}"
                o = arr.copy(); o[:, :, :3] *= k; return Image.fromarray(o.astype(np.uint8), "RGBA"), None
        return Image.fromarray(black.astype(np.uint8), "RGBA"), "black"
    MAN.append(dict(kind="credits", file=encode("credits", fn, n, alpha=False), start_frame=int(round(FILM * FPS)), frames=n, text="credits")); print("credits", flush=True)
    for k_, (a, b, l) in enumerate(CARDS):
        card(l).convert("RGB").resize((1920, 804), Image.LANCZOS).save(f"{OUT}/_card{k_ + 1}.jpg", quality=90)
if os.environ.get("PREVIEW"):
    raise SystemExit("preview only")
mp = f"{OUT}/manifest.json"; old = json.load(open(mp)) if os.path.exists(mp) else []
kinds = {x["kind"] for x in MAN}; keep = [m for m in old if m["kind"] not in kinds]          # a re-rendered kind replaces its entries in the manifest
json.dump(sorted(keep + MAN, key=lambda m: m["start_frame"]), open(mp, "w"), ensure_ascii=False, indent=1)
print("manifest", len(keep + MAN))
