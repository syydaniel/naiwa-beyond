import json, os
from PIL import Image, ImageDraw, ImageFont
OUT=os.path.expanduser("~/Desktop/奶蛙3D模型/renders/rig_test")
F="/System/Library/Fonts/Hiragino Sans GB.ttc"
f1=ImageFont.truetype(F,30,index=1); f2=ImageFont.truetype(F,22,index=0); f3=ImageFont.truetype(F,19,index=0)
S=430; top=70; left=150
rows=[("default","双臂自然下垂","（默认设计姿势）"),("abduct_90","双臂水平张开","90°"),("abduct_150","双臂举过头顶","150°")]
cols=[("front","Front 正面"),("side","Side 侧面"),("q34","3/4")]
W=Image.new("RGB",(left+S*3+20, top+S*3+640),"white"); d=ImageDraw.Draw(W)
d.text((20,18),"奶蛙 Rig 修复测试：固定骨长 + 肩部 helper + DQS（Preserve Volume）",font=f1,fill=(30,30,30))
for c,(v,lab) in enumerate(cols): d.text((left+c*S+S//2-40,top-4),lab,font=f2,fill=(60,60,60))
for r,(p,l1,l2) in enumerate(rows):
    for c,(v,_) in enumerate(cols):
        W.paste(Image.open(f"{OUT}/{p}_{v}.png").convert("RGB").resize((S,S)),(left+c*S,top+24+r*S))
    y=top+24+r*S+S//2-40
    d.text((12,y),l1,font=f2,fill=(30,30,30)); d.text((12,y+30),l2,font=f3,fill=(80,80,80))
R={r["pose"]:r for r in json.load(open(f"{OUT}/rig_tests.json"))}
y0=top+24+3*S+20
lines=[
 "测试结果（左右手同时测，长度 = 姿势长度 / 静止长度）",
 "上臂/前臂长度：所有角度 = 1.000 / 1.000；IK 目标超出臂长时手停在最大伸展处；Rubber_Stretch = 1 时上限 1.100",
 f"胸腹部跟随手臂移动：最大 {max(r['chest_belly_max_move_mm'] for r in R.values()):.2f} mm（不动）；手与前臂断开：0 mm",
 "肩部最大面拉伸（旧网格 → 新网格）：90° 9.7 → 1.9 倍，135° 16.9 → 4.6 倍，170° 22.3 → 6.7 倍；身体横向条纹已消除",
 "穿插：60°–135° 抬手 0 处，肘 0°/45° 0 处；150° 肩顶褶皱 ≤0.8 mm；170°–180° 手臂会碰到头（头宽 58 mm 大于两肩关节距 55 mm）",
 "默认下垂姿势：前臂内侧贴着肚子 ≤2 mm（原设计手臂就贴在肚子上）；上臂抬到 60° 以上为 0",
 "肘 90°/120°：肘窝内侧褶皱 ≤1.4 / 2.0 mm；120° 时手已碰到胸口（手臂短，属姿势接触）",
]
for k,t in enumerate(lines): d.text((20,y0+k*34),t,font=f2 if k==0 else f3,fill=(30,30,30) if k==0 else (70,70,70))
y1=y0+len(lines)*34+16
for i,a in enumerate((0,45,90,120)):
    W.paste(Image.open(f"{OUT}/elbow_{a}_q34.png").convert("RGB").resize((260,260)),(20+i*270,y1))
    d.text((20+i*270+95,y1+234),f"肘 {a}°",font=f3,fill=(255,255,255))
W=W.crop((0,0,W.width,y1+270)); W.save(f"{OUT}/奶蛙_Rig测试.png"); print(W.size)
