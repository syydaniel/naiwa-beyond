"""Animatic QC (system python3): per shot, mean-luminance curve over the rendered frames; a frame that jumps away from
both neighbours while they agree with each other is a render glitch (e.g. a frame 1.6 EV darker than its neighbours). FIX=1 deletes such
frames (the runner resumes and re-renders only the missing ones) and appends the shot ids to _redo.txt. Also writes a
4-frame contact strip per shot to work/bay/anim/_qc/<id>.jpg. Usage: python3 anim_qc.py [ID,ID,...]"""
import glob, os, sys
from PIL import Image, ImageStat
A = "~/Movies/NAIWA_BEYOND/work/bay/anim"; Q = f"{A}/_qc"; os.makedirs(Q, exist_ok=True)
ids = sys.argv[1].split(",") if len(sys.argv) > 1 else sorted(os.path.basename(d) for d in glob.glob(f"{A}/[A-G]*") if os.path.isdir(d))
bad_shots = []
for sid in ids:
    fs = sorted(glob.glob(f"{A}/{sid}/f*.png"))
    if len(fs) < 3:
        continue
    lum = [ImageStat.Stat(Image.open(f).convert("L").resize((96, 40))).mean[0] for f in fs]
    bad = []
    for i in range(1, len(fs) - 1):
        a, b, c = lum[i - 1], lum[i], lum[i + 1]; ref = (a + c) / 2
        if ref > 1 and abs(a - c) / ref < 0.04 and abs(b - ref) / ref > 0.12:
            bad.append(fs[i])
    if len(fs) >= 2:                                                   # last frame: compare with the two before
        a, b, c = lum[-3], lum[-2], lum[-1]
        if b > 1 and abs(a - b) / b < 0.04 and abs(c - b) / b > 0.15:
            bad.append(fs[-1])
    pick = [fs[int(k * (len(fs) - 1) / 3)] for k in range(4)]
    ims = [Image.open(f).convert("RGB") for f in pick]; w, h = ims[0].size
    strip = Image.new("RGB", (w * 4, h))
    for k, im in enumerate(ims):
        strip.paste(im, (k * w, 0))
    strip.thumbnail((1600, 400)); strip.save(f"{Q}/{sid}.jpg", quality=85)
    print(f"{sid:4s} {len(fs):3d} frames  lum {min(lum):5.1f}..{max(lum):5.1f}  glitches {[os.path.basename(b) for b in bad]}")
    if bad and os.environ.get("FIX"):
        for b in bad:
            os.remove(b)
        bad_shots.append(sid)
if bad_shots:
    p = f"{A}/_redo.txt"; cur = [x for x in open(p).read().strip().split(",") if x] if os.path.exists(p) else []
    open(p, "w").write(",".join(cur + [s for s in bad_shots if s not in cur]))
    print("redo now:", open(p).read())
