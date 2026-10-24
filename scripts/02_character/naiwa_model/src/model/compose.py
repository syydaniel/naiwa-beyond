"""Compose the turnaround/model sheet from the Blender renders."""
from PIL import Image, ImageDraw, ImageFont

V = "~/Desktop/奶蛙3D模型/renders/views/"
OUT = "~/Desktop/奶蛙3D模型/renders/奶蛙_3D转面设定图.png"
FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"


def font(size, bold=False):
    return ImageFont.truetype(FONT, size, index=1 if bold else 0)


W, H = 3300, 2560
BG, INK, SUB, GRID, GRID2, ACC = (255, 255, 255), (30, 30, 30), (110, 110, 110), (228, 228, 228), (205, 205, 205), (200, 150, 20)
sheet = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(sheet)

d.text((50, 34), "奶蛙 3D 角色模型 · 多角度转面设定图", font=font(62, True), fill=INK)
d.text((52, 112), "NAIWA 3D CHARACTER TURNAROUND SHEET  ·  Blender 5.2  ·  同一比例 · 同一相机距离 · 同一光照 · 同一地面",
       font=font(28), fill=SUB)
d.text((W - 560, 50), "单位 / UNIT: mm", font=font(30), fill=SUB)
d.text((W - 560, 92), "网格 / GRID: 50 mm", font=font(30), fill=SUB)
d.line([(50, 160), (W - 50, 160)], fill=GRID2, width=3)

PX_MM = 520 / 205.0  # renders: ortho 205 mm across 1000 px, panels are 520 px


def panel(img_path, size=520, ground=True, label=None):
    pn = Image.new("RGB", (size, size), (249, 249, 249))
    g = ImageDraw.Draw(pn)
    s = size / 520.0
    step = 50 * PX_MM * s
    cx = size / 2
    gy = size / 2 + 90 * PX_MM * s if ground else size / 2
    k = -6
    while k <= 6:
        x = cx + k * step
        if 0 <= x < size:
            g.line([(x, 0), (x, size)], fill=GRID, width=1)
        y = gy - k * step
        if 0 <= y < size:
            g.line([(0, y), (size, y)], fill=GRID, width=1)
        k += 1
    if ground:
        g.line([(0, gy), (size, gy)], fill=GRID2, width=2)
    im = Image.open(img_path).convert("RGBA").resize((size, size), Image.LANCZOS)
    pn = pn.convert("RGBA"); pn.alpha_composite(im)
    return pn.convert("RGB")


def section(y, text):
    d.text((50, y), text, font=font(34, True), fill=INK)


section(185, "1. 主要多角度视图 (统一比例与尺寸)  /  MAIN TURNAROUND VIEWS")
VIEWS = [("01_front", "01 正面 / FRONT"), ("02_front34_left", "02 左前 3/4 / FRONT 3/4 L"),
         ("03_left45", "03 左 45° / LEFT 45°"), ("04_left_side", "04 左侧面 / LEFT SIDE"),
         ("05_rear34_left", "05 左后 3/4 / REAR 3/4 L"), ("06_back", "06 背面 / BACK"),
         ("07_rear34_right", "07 右后 3/4 / REAR 3/4 R"), ("08_right_side", "08 右侧面 / RIGHT SIDE"),
         ("09_right45", "09 右 45° / RIGHT 45°"), ("10_front34_right", "10 右前 3/4 / FRONT 3/4 R"),
         ("11_top", "11 顶视 / TOP"), ("12_bottom", "12 底视 / BOTTOM")]
x0, y0, pw, gap = 50, 245, 520, 16
for i, (fn, lab) in enumerate(VIEWS):
    r, c = divmod(i, 6)
    x, y = x0 + c * (pw + gap), y0 + r * (pw + 72)
    sheet.paste(panel(V + fn + ".png", ground=not fn.startswith(("11", "12"))), (x, y))
    tw = d.textlength(lab, font=font(26))
    d.rounded_rectangle([x + pw / 2 - tw / 2 - 18, y + pw + 12, x + pw / 2 + tw / 2 + 18, y + pw + 56], 10, fill=(244, 244, 244))
    d.text((x + pw / 2 - tw / 2, y + pw + 17), lab, font=font(26), fill=INK)
# dimension marks on the front panel
fx, fy = x0, y0
top, gnd = fy + 260 - 90 * PX_MM, fy + 260 + 90 * PX_MM
d.line([(fx + 22, top), (fx + 22, gnd)], fill=ACC, width=3)
for yy in (top, gnd):
    d.line([(fx + 12, yy), (fx + 32, yy)], fill=ACC, width=3)
d.text((fx + 30, top - 34), "H 180", font=font(24, True), fill=ACC)
bw = 96 * PX_MM / 2
d.line([(fx + 260 - bw, gnd + 8), (fx + 260 + bw, gnd + 8)], fill=ACC, width=3)
d.text((fx + 232, gnd - 30), "W 96", font=font(22, True), fill=ACC)
sx, sy = x0 + 3 * (pw + gap), y0
d.line([(sx + 260 - 53 * PX_MM, gnd + 8), (sx + 260 + 53 * PX_MM, gnd + 8)], fill=ACC, width=3)
d.text((sx + 234, gnd - 30), "D 106", font=font(22, True), fill=ACC)

# ---- row 2: face, expressions, topology, rubber pose
Y2 = y0 + 2 * (pw + 72) + 20
section(Y2, "2. 面部 · 表情 · 拓扑 · 绑定演示  /  FACE · EXPRESSIONS · TOPOLOGY · RIG DEMO")
Y2 += 60


def fit(path, w, h, bg=(249, 249, 249)):
    im = Image.open(path).convert("RGBA")
    sc = min(w / im.width, h / im.height)
    im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
    cv = Image.new("RGBA", (w, h), bg + (255,))
    cv.alpha_composite(im, ((w - im.width) // 2, (h - im.height) // 2))
    return cv.convert("RGB")


def caption(x, y, w, text):
    tw = d.textlength(text, font=font(24))
    d.text((x + w / 2 - tw / 2, y), text, font=font(24), fill=SUB)


x = 50
face = Image.open(V + "13_face_closeup.png").convert("RGBA").crop((200, 70, 1000, 670))
fc = Image.new("RGBA", face.size, (249, 249, 249, 255)); fc.alpha_composite(face)
fc = fc.convert("RGB").resize((667, 500), Image.LANCZOS)
sheet.paste(fc, (x, Y2)); caption(x, Y2 + 510, 667, "面部特写 / FACE CLOSE-UP")
x += 667 + 24
EX = [("ex_default", "默认 Default"), ("ex_blink", "眨眼 Blink"), ("ex_happy", "开心 Happy"),
      ("ex_surprised", "惊讶 Surprised"), ("ex_lookleft", "看左 Look L"), ("ex_lookup", "看上 Look Up")]
cw, chh = 292, 225
for i, (fn, lab) in enumerate(EX):
    r, c = divmod(i, 3)
    im = Image.open(V + fn + ".png").convert("RGBA").crop((90, 60, 560, 420))
    bgc = Image.new("RGBA", im.size, (249, 249, 249, 255)); bgc.alpha_composite(im)
    cx, cy = x + c * (cw + 8), Y2 + r * (chh + 38)
    sheet.paste(bgc.convert("RGB").resize((cw, chh), Image.LANCZOS), (cx, cy))
    caption(cx, cy + chh + 4, cw, lab)
x += 3 * (cw + 8) + 16
for fn, lab in (("14_topology_front", "拓扑 正面 / QUAD TOPO"), ("16_topology_34", "拓扑 3/4 / QUAD TOPO")):
    sheet.paste(fit(V + fn + ".png", 440, 500), (x, Y2)); caption(x, Y2 + 510, 440, lab)
    x += 440 + 16
sheet.paste(fit(V + "17_rubber_pose_demo.png", W - 50 - x, 500), (x, Y2))
caption(x, Y2 + 510, W - 50 - x, "橡胶伸缩演示 / RUBBER STRETCH RIG")

# ---- row 3: specs
Y3 = Y2 + 580
section(Y3, "3. 规格参数  /  SPECIFICATIONS")
Y3 += 62
cols = [
    ("尺寸 (实测) / DIMENSIONS", ["总高 Height            180 mm", "躯干宽 × 深 Body       96 × 106 mm",
                                 "头宽 × 深 (眼高处)      51 × 52 mm", "A 姿势臂展 Span       141 mm",
                                 "肚皮贴片 Belly patch   66 × 75 mm", "脚 Foot 3 趾         40 × 26 mm",
                                 "眼 Φ10.8, 可见约 9, 外露 2.1, 外转 15°", "嘴宽 Mouth 18 mm, 楔形小喙"]),
    ("网格与材质 / MESH & MATERIAL", ["四边面 Quads: 28,838 (基础网格, X 对称)", "细分 Subdiv: 视图 1 级 / 渲染 2 级",
                                    "主体黄 #F4B400  R0.60  SSS 0.15", "肚皮米 #E8C98F  R0.60  SSS 0.20",
                                    "手脚橄榄 #6B5E2E  R0.55  SSS 0.10", "虹膜 #86C568 · 瞳孔 #1A1A1A · 嘴 #8A8B59",
                                    "软橡胶质感: 次表面散射 + 柔光, 非金属", "1 BU = 1 m, 真实尺寸 0.18 m"]),
    ("绑定 / RIG  (Naiwa_Rig)", ["root · body_ctrl · hips · spine · head", "shoulder / upper_arm / forearm / hand .L.R",
                               "4 指骨 f_thumb · f_index · f_middle · f_ring", "thigh / shin / foot / toe .L.R",
                               "IK/FK 切换: ik_arm.L/R · ik_leg.L/R", "橡胶伸缩: 拉 hand_ik / leg_ik 超出臂长即拉长",
                               "眨眼 blink.L/R · 注视 eyes_look", "嘴形态键: smile · frown · open · oh"]),
]
cx = 50
cwid = (W - 100) // 3
for title, lines in cols:
    d.rounded_rectangle([cx, Y3, cx + cwid - 24, Y3 + 420], 14, fill=(248, 248, 248), outline=GRID2)
    d.text((cx + 24, Y3 + 18), title, font=font(30, True), fill=INK)
    for j, ln in enumerate(lines):
        d.text((cx + 24, Y3 + 72 + j * 42), ln, font=font(25), fill=(60, 60, 60))
    cx += cwid
sheet.save(OUT, optimize=True)
sheet.resize((W // 2, H // 2), Image.LANCZOS).save("~/naiwa_model_work/renders/sheet_preview.png")
print("saved", OUT)
