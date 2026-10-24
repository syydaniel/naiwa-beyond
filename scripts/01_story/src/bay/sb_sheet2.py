"""Compose the Act 3 storyboard pages from the valley stills (shots_v2.py, work/bay/sb2): per shot one row = start frame | end frame (if the camera moves) | caption.
Non-bay shots (space / home / insert) get a dark card. -> previews/第三幕_分镜v2_第N页.jpg (8 shots per page).
Run with the system python3 (Pillow) after b30_storyboard.py."""
import os, math
from PIL import Image, ImageDraw, ImageFont
R = "~/Movies/NAIWA_BEYOND"; SB = f"{R}/work/bay/sb2"
exec(open(f"{R}/src/bay/shots_v2.py").read())
PF = "/System/Library/AssetsV2/com_apple_MobileAsset_Font8/86ba2c91f017a3749571a82f2c6d890ac7ffb2fb.asset/AssetData/PingFang.ttc"


def font(size, bold=False):
    for idx in range(40):
        try:
            f = ImageFont.truetype(PF, size, index=idx)
        except Exception:
            break
        nm = " ".join(f.getname())
        if "PingFang SC" in nm and (("Semibold" in nm) if bold else ("Regular" in nm)):
            return f
    return ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", size)


FW, FH = 640, 268; CAPW = 760; PAD = 14; ROWH = FH + 2 * PAD
F1, F2, F3 = font(30, True), font(24), font(21)
SEQ = {"A": "抵达", "B": "寻找淡水", "C": "种下", "D": "多日", "E": "首花与等待", "F": "信号回家", "G": "多年后重逢"}


def wrap(d, text, f, width):
    lines, cur = [], ""
    for ch in text:
        if d.textlength(cur + ch, font=f) > width:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def tod_str(h):
    if h is None:
        return ""
    h = h % 24; return "%02d:%02d" % (int(h), int(round((h % 1) * 60)) % 60)


def card(text):
    im = Image.new("RGB", (FW, FH), (18, 20, 26)); d = ImageDraw.Draw(im)
    y = FH // 2 - 40
    for ln in wrap(d, text, F2, FW - 60)[:4]:
        d.text((30, y), ln, font=F2, fill=(200, 205, 215)); y += 34
    return im


rows = []
for s in SHOTS:
    a, b = f"{SB}/SB_{s['id']}_a.png", f"{SB}/SB_{s['id']}_b.png"
    fa = Image.open(a).convert("RGB").resize((FW, FH)) if os.path.exists(a) else card(s["desc"])
    fb = Image.open(b).convert("RGB").resize((FW, FH)) if os.path.exists(b) else None
    row = Image.new("RGB", (PAD * 3 + FW * 2 + CAPW, ROWH), (10, 10, 12)); d = ImageDraw.Draw(row)
    row.paste(fa, (PAD, PAD))
    if fb:
        row.paste(fb, (PAD * 2 + FW, PAD)); d.text((PAD * 2 + FW + 10, PAD + 6), "结束帧", font=F3, fill=(255, 255, 255))
    d.text((PAD + 10, PAD + 6), "起始帧" if fb else "", font=F3, fill=(255, 255, 255))
    x0 = PAD * 3 + FW * 2; y = PAD
    hdr = f"{s['id']}  {SEQ[s['id'][0]]}  {s['dur']} 秒" + (f"  第 {s['day']} 天" if s.get("day") else "")
    t = tod_str(s.get("tod")); t2 = tod_str(s.get("tod2"))
    if t:
        hdr += f"  {t}" + (f" 到 {t2}" if t2 else "")
    d.text((x0, y), hdr, font=F1, fill=(240, 196, 120)); y += 44
    for ln in wrap(d, s["desc"], F2, CAPW - 20):
        d.text((x0, y), ln, font=F2, fill=(235, 235, 235)); y += 32
    y += 6
    if s.get("look"):
        for ln in wrap(d, "光：" + s["look"], F3, CAPW - 20):
            d.text((x0, y), ln, font=F3, fill=(235, 200, 140)); y += 28
    lens = s.get("cam", {}).get("lens")
    mv = ("镜头：" + s.get("move", "")) + (f"（{lens} 毫米）" if lens else "")
    for ln in wrap(d, mv, F3, CAPW - 20):
        d.text((x0, y), ln, font=F3, fill=(150, 200, 235)); y += 28
    rows.append(row)
PER = 8; os.makedirs(f"{R}/previews", exist_ok=True)
pages = math.ceil(len(rows) / PER)
for p in range(pages):
    grp = rows[p * PER:(p + 1) * PER]
    W = grp[0].width; H = sum(r.height for r in grp) + 70
    page = Image.new("RGB", (W, H), (10, 10, 12)); d = ImageDraw.Draw(page)
    d.text((PAD, 16), f"《奶蛙 · 彼岸》第三幕 分镜 v2（真实山谷：构图、地理、光的意图；人物还是静止站姿，动作在动态分镜阶段做）  第 {p + 1}/{pages} 页", font=F2, fill=(200, 200, 200))
    y = 60
    for r in grp:
        page.paste(r, (0, y)); y += r.height
    out = f"{R}/previews/第三幕_分镜v2_第{p + 1}页.jpg"; page.save(out, quality=86); print("wrote", out)
