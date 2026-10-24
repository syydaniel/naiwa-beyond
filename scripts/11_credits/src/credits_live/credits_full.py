"""The complete end credits, as long as the song (150 s) plus the tag:
  0 - 131.5      the bts page (full_cfg.json): the line (start, costume, act 1, act 2), the crane, the strips (act 3 + the rest),
                 the second line with the credit cards (bts3.html lineB), fade to black
  131.5 - 151    black: thanks (132.5 - 146)
  151 - 155.6    the tag (tag_cfg.json): the laughing print drops in, the meme laugh, its stop-motion poses; the last 0.3 s
                 dissolve into the mosaic
  155.6 - end    the photo mosaic (mosaic_anim.py with the meme laugh): pull back, the big Naiwa laughs, the crew catches it
Text drawn here (PIL): the lyrics centred at the foot all through the song, the thanks (CARDS is empty: the cards are in the scene).
WORDS=0 -> the textless version. Frames -> work/credits_live/full/seq{,_textless}/%05d.png
  python3 credits_full.py"""
import os, sys, json, math, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = "~/Movies/NAIWA_BEYOND"; F = f"{R}/work/credits_live/full"; FPS, W, H = 24, 1920, 804
WORDS = os.environ.get("WORDS", "1") == "1"; OUT = f"{F}/seq" + ("" if WORDS else "_textless")
SONGTI, BASK = "/System/Library/Fonts/Supplemental/Songti.ttc", "/System/Library/Fonts/Supplemental/Baskerville.ttc"
def font(p, size, i): return ImageFont.truetype(p, size, index=i)
ZH = font(SONGTI, 34, 6); EN = font(BASK, 19, 0); TZH = font(SONGTI, 40, 6); TEN = font(BASK, 17, 4); BZH = font(SONGTI, 27, 6); BEN = font(BASK, 21, 0)
T_MAIN, T_TAG, T_MOS = 131.5, 151.0, 155.6                   # the credit cards are part of the scene (bts3.html lineB)
sys.path.insert(0, f"{R}/src/resolve")
# ---- the lyrics (zh, en) and their times on the take (align7 of the take 432df34a; the first line starts with the voice at 12.9 s)
src = open(f"{R}/src/resolve/credits_wall.py").read(); LYR = eval(src[src.index("LYR = [") + 6: src.index("]\n\n\nSTORY_ZH") + 1])
al = json.load(open(f"{R}/music/v8/lyric/align7/432df34a.json")); L = al.get("lines") or al
st = [l["start"] for l in L]; en = [l["end"] for l in L]; st[0] = 12.9
LT = []
for i, (zh, e_) in enumerate(LYR):
    a = st[i] - 0.25; b = (min(en[i] + 0.9, st[i + 1] - 0.15) if i + 1 < len(st) else en[i] + 1.5); LT.append((zh, e_, a, max(b, a + 1.2)))
CARDS = [
    "主创\nCREDITS\n\n导演 · 故事 · 制作  syydaniel\n\n奶蛙  Naiwa\n爷爷  Grandpa\n莲 · 飞船智能  Lian, the ship\n三个角色的声音由 Qwen3-TTS 合成",
    "人工智能协作\nMADE WITH\n\nClaude Code · Claude Opus (Anthropic)\n场景  动画  渲染  剪辑  配乐  声音  歌词  片尾\n\nCodex (OpenAI)  前期搭建 · 片尾幕后照片\nGPT Image (OpenAI)  贴图与参考图\nWhisper  对白与歌词检查",
    "音乐\nMUSIC\n\n片尾曲《留灯》  演唱与钢琴由 ACE-Step 1.5 生成\nACE Studio · StepFun\n人声修复 Smule Renaissance · 分离 BS-Roformer (audio-separator)\n\n配乐  Sonatina Symphonic Orchestra\nMattias Westlund · CC Sampling Plus 1.0\nSalamander Grand Piano · Alexander Holm · CC BY 3.0\nFluidSynth",
    "软件与素材\nSOFTWARE AND ASSETS\n\nBlender · DaVinci Resolve · FFmpeg · Python · three.js\nbotaniq · aquatiq · KitBash3D\nCloudscapes · Space Opera Textures · Poly Haven\nArcticDEM · ESO / S. Brunier · Solar System Scope\nApple IR · Apple HRTF · LAION CLAP\nFinal Cut Pro / Fairlight sound libraries\n奶蛙大笑  网络梗原声 · 哔哩哔哩 @沐逍芸雪 纯享版",
]
CARDS = []; CARD_T = []; THANKS = (132.5, 146.0)
def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def fadein_out(t, a, b, fi=0.5, fo=0.6): return min(ease((t - a) / fi), 1 - ease((t - (b - fo)) / fo))
def shadow_text(img, xy, text, fnt, fill, alpha, anchor="ma", blur=3):
    if alpha <= 0.003: return
    sh = Image.new("L", img.size, 0); ImageDraw.Draw(sh).text((xy[0] + 1, xy[1] + 2), text, font=fnt, fill=int(200 * alpha), anchor=anchor)
    sh = sh.filter(ImageFilter.GaussianBlur(blur)); img.paste((0, 0, 0), (0, 0), sh)
    tx = Image.new("L", img.size, 0); ImageDraw.Draw(tx).text(xy, text, font=fnt, fill=int(255 * alpha), anchor=anchor); img.paste(fill, (0, 0), tx)
def card(img, text, alpha):
    ln = text.split("\n"); title, sub, body = ln[0], ln[1], ln[3:]
    y = int(H * 0.17); shadow_text(img, (W // 2, y), title, TZH, (242, 235, 221), alpha); y += 56
    shadow_text(img, (W // 2, y), sub, TEN, (214, 170, 92), alpha); y += 46
    for s in body:
        if not s: y += 18; continue
        lat = sum(c.isascii() for c in s) > 0.6 * len(s); shadow_text(img, (W // 2, y), s, BEN if lat else BZH, (232, 226, 214), alpha); y += 36
def words(img, t):
    for zh, e_, a, b in LT:                                                   # the lyrics, centred at the foot
        al_ = fadein_out(t, a, b, 0.25, 0.3)
        if al_ > 0: shadow_text(img, (W // 2, 706), zh, ZH, (246, 240, 228), al_); shadow_text(img, (W // 2, 752), e_, EN, (220, 210, 190), al_ * 0.85)
    for (a, b), c in zip(CARD_T, CARDS):
        al_ = fadein_out(t, a, b, 0.6, 0.6)
        if al_ > 0: card(img, c, al_)
    al_ = fadein_out(t, *THANKS, 0.8, 0.8)
    if al_ > 0:
        shadow_text(img, (W // 2, int(H * 0.40)), "谢谢观看", font(SONGTI, 52, 6), (242, 235, 221), al_)
        shadow_text(img, (W // 2, int(H * 0.40) + 82), "THANK YOU FOR WATCHING", font(BASK, 20, 4), (214, 170, 92), al_)
        shadow_text(img, (W // 2, int(H * 0.40) + 124), "© 2026 syydaniel", font(BASK, 17, 0), (200, 190, 175), al_)
        shadow_text(img, (W // 2, int(H * 0.40) + 178), "片尾幕后照片均为 AI 生成的玩笑，并非真实拍摄", font(SONGTI, 20, 6), (170, 160, 145), al_ * 0.9)
def fit(im): return im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)   # the page is rendered at 2x
def frame_at(t):
    if t < T_MAIN:
        p = f"{F}/main/{int(round(t * FPS)):04d}.png"; return fit(Image.open(p).convert("RGB")) if os.path.exists(p) else Image.new("RGB", (W, H))
    if t < T_TAG: return Image.new("RGB", (W, H), (0, 0, 0))
    if t < T_MOS:
        i = int(round((t - T_TAG) * FPS)); p = f"{F}/tag/{min(i, len(os.listdir(f'{F}/tag')) - 1):04d}.png"; im = fit(Image.open(p).convert("RGB"))
        k = (t - (T_MOS - 0.3)) / 0.3                                         # the last 0.3 s: a dissolve into the mosaic's first frame
        if k > 0: im = Image.blend(im, Image.open(f"{R}/work/credits_live/mosaic/frames/0000.png").convert("RGB"), min(1.0, k))
        return im
    i = int(round((t - T_MOS) * FPS)); n = len(os.listdir(f"{R}/work/credits_live/mosaic/frames"))
    return Image.open(f"{R}/work/credits_live/mosaic/frames/{min(i, n - 1):04d}.png").convert("RGB")
if __name__ == "__main__":
    END = T_MOS + len(os.listdir(f"{R}/work/credits_live/mosaic/frames")) / FPS
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    N = int(END * FPS)
    for f in range(N):
        t = f / FPS; im = frame_at(t)
        if WORDS: words(im, t)
        im.save(f"{OUT}/{f:05d}.png", compress_level=1)
        if f % 480 == 0: print("frame", f, "%.1f s" % t, flush=True)
    json.dump(dict(end=END, frames=N, lyrics=[(z, round(a, 2), round(b, 2)) for z, e_, a, b in LT]), open(f"{F}/seq_plan.json", "w"), ensure_ascii=False, indent=0)
    print("DONE", N, "frames, %.2f s" % END)
