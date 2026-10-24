"""The credits finale: a photo mosaic of Naiwa laughing, made of many prints matched by colour.
Tiles = the behind-the-scenes snaps (codex/out/bts*.png, cast_*.png, usr*.png) + frames of the film (work/credits_live/mosaic/film, one every
1.5 s of the s25 preview; black / title frames and near repeats skipped), all cut to 3:2. Targets = codex/out/mosaic_laugh_f1..f4 (one portrait, four stop-motion poses),
widened to 2.39:1 with their own background. Each cell gets the tile closest in Lab over a 2 x 2 sub-grid (shape, not only colour), never the same
tile within 5 cells; the tile is then pulled towards its cell's colour by ALPHA (more when seen from far).
  python mosaic.py lib            -> work/credits_live/mosaic/lib.npz (+ tiles/*.jpg)
  python mosaic.py solve f1 [f2 ..] -> work/credits_live/mosaic/assign_<f>.npy
  python mosaic.py still f1       -> work/credits_live/mosaic/still_<f>.jpg (the full mosaic, 3840 px wide)"""
import os, sys, glob, json, math
import numpy as np
from PIL import Image, ImageFilter
R = "~/Movies/NAIWA_BEYOND"; M = f"{R}/work/credits_live/mosaic"; os.makedirs(f"{M}/tiles", exist_ok=True)
C, RW = 105, 66                                         # cells: 105 x 66 of 3:2 -> 2.386:1
TW, TH = 240, 160                                       # stored tile size
ALPHA = float(os.environ.get("ALPHA", "0.55"))


def lab(rgb):                                           # sRGB 0..1 -> CIE Lab
    a = np.where(rgb > 0.04045, ((rgb + 0.055) / 1.055) ** 2.4, rgb / 12.92)
    X = a @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    X = X / np.array([0.9505, 1.0, 1.089]); f = np.where(X > 0.008856, np.cbrt(X), 7.787 * X + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def crop32(im):
    w, h = im.size; r = 1.5
    if w / h > r: nw = int(h * r); return im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    nh = int(w / r); return im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))


def feat(arr):                                          # 2 x 2 sub-grid Lab means (12) of a float image
    h, w = arr.shape[:2]; L = lab(arr); return np.concatenate([L[i * h // 2:(i + 1) * h // 2, j * w // 2:(j + 1) * w // 2].reshape(-1, 3).mean(0) for i in range(2) for j in range(2)])


def build_lib():
    src = sorted(glob.glob(f"{R}/codex/out/bts*.png")) + sorted(glob.glob(f"{R}/codex/out/cast_*.png")) + sorted(glob.glob(f"{R}/codex/out/usr*.png")) * 3 + sorted(glob.glob(f"{M}/film/*.jpg"))
    keep, F, last = [], [], None
    for p in src:
        im0 = Image.open(p).convert("RGB")
        if "film" in p: im0 = im0.crop((0, 0, im0.width, int(im0.height * 0.78)))     # the preview has subtitles burnt in at the foot
        im = crop32(im0).resize((TW, TH), Image.LANCZOS); a = np.asarray(im, np.float32) / 255
        if "film" in p:
            if a.mean() < 0.07 or a.std() < 0.05: continue      # black, fades, plain titles
            f = feat(a)
            if last is not None and np.abs(f - last).mean() < 1.6: continue   # the same moment again
            last = f
        else: f = feat(a)
        k = len(keep); im.save(f"{M}/tiles/{k:04d}.jpg", quality=92); keep.append(p); F.append(f)
    np.savez(f"{M}/lib.npz", feat=np.array(F, np.float32), src=np.array(keep))
    print("tiles:", len(keep), "(%d snaps, %d film frames)" % (sum("bts" in p for p in keep), sum("film" in p for p in keep)))


def target(name):                                       # the portrait widened to 2.389:1 with its own background, as floats
    im = Image.open(f"{R}/codex/out/mosaic_laugh_{name}.png").convert("RGB"); w, h = im.size; W = int(round(h * C * 1.5 / RW))
    q = np.asarray(im, np.float32) / 255; yel = (q[..., 0] > 0.55) & (q[..., 1] > 0.40) & (q[..., 2] < 0.38) & (q[..., 0] - q[..., 2] > 0.3)   # its yellow body
    dx = int(round(w / 2 - np.nonzero(yel)[1].mean())) if yel.sum() > 1000 else 0       # the four poses aligned on the body: no jumping
    if dx:
        bgc = tuple(int(v) for v in np.asarray(im)[:, :6].reshape(-1, 3).mean(0)) if dx > 0 else tuple(int(v) for v in np.asarray(im)[:, -6:].reshape(-1, 3).mean(0))
        sh = Image.new("RGB", (w, h), bgc); sh.paste(im, (dx, 0)); edge = im.crop((0, 0, 4, h) if dx > 0 else (w - 4, 0, w, h)).resize((abs(dx), h))
        sh.paste(edge, (0, 0) if dx > 0 else (w + dx, 0)); im = sh
    bg = im.resize((W, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(60)); out = bg.copy()
    # the sides: the background's own colours, blurred outwards from the picture's edges
    left = im.crop((0, 0, 8, h)).resize(((W - w) // 2, h)).filter(ImageFilter.GaussianBlur(40)); right = im.crop((w - 8, 0, w, h)).resize((W - w - (W - w) // 2, h)).filter(ImageFilter.GaussianBlur(40))
    out.paste(left, (0, 0)); out.paste(right, ((W - w) // 2 + w, 0)); out.paste(im, ((W - w) // 2, 0))
    return np.asarray(out.resize((C * 8, RW * 8), Image.LANCZOS), np.float32) / 255


def solve(name, force=None):
    d = np.load(f"{M}/lib.npz"); F = d["feat"]; n = len(F); t = target(name)
    cells = np.array([[feat(t[r * 8:(r + 1) * 8, c * 8:(c + 1) * 8]) for c in range(C)] for r in range(RW)])
    W = np.tile(np.array([1.6, 1.0, 1.0]), 4)                        # lightness counts more
    A = -np.ones((RW, C), int); rng = np.random.default_rng(7); order = rng.permutation(RW * C)
    if force: A[force[0], force[1]] = force[2]
    for k in order:
        r, c = divmod(int(k), C)
        if A[r, c] >= 0: continue
        dd = (((F - cells[r, c]) * W) ** 2).sum(1)
        near = A[max(0, r - 5):r + 6, max(0, c - 5):c + 6].ravel(); near = near[near >= 0]
        dd[near] = 1e12; A[r, c] = int(np.argmin(dd))
    np.save(f"{M}/assign_{name}.npy", A); cm = cells[..., :3].reshape(RW, C, 3)
    print(name, "solved: %d distinct tiles used of %d" % (len(np.unique(A)), n)); return A


TILE = {}
def tile(k, w, h):
    key = (k, w, h)
    if key not in TILE:
        if len(TILE) > 6000: TILE.clear()
        TILE[key] = np.asarray(Image.open(f"{M}/tiles/{k:04d}.jpg").resize((max(1, w), max(1, h)), Image.BILINEAR), np.float32) / 255
    return TILE[key]


def cellcol(name):
    t = target(name); return t.reshape(RW, 8, C, 8, 3).mean((1, 3))


def detail(name):                                        # 0..1 per cell: local contrast of the target (face, hands, edges)
    t = target(name); g = t.mean(2); cs = g.reshape(RW, 8, C, 8).std((1, 3)); cm = g.reshape(RW, 8, C, 8).mean((1, 3))
    nb = np.zeros_like(cm); p = np.pad(cm, 1, mode="edge")
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1): nb = np.maximum(nb, np.abs(p[1 + dr:1 + dr + RW, 1 + dc:1 + dc + C] - cm))
    return np.clip((cs * 6 + nb * 3), 0, 1)


def alpha_map(name, base=ALPHA):
    return np.clip(base - 0.12 + 0.35 * detail(name), 0.3, 0.88)


def still(name, width=3840, alpha=ALPHA):
    A = np.load(f"{M}/assign_{name}.npy"); cc = cellcol(name); tw = width // C; th = int(round(tw / 1.5)); out = np.zeros((RW * th, C * tw, 3), np.float32); am = alpha_map(name, alpha)
    for r in range(RW):
        for c in range(C):
            x = tile(int(A[r, c]), tw, th); m = x.reshape(-1, 3).mean(0); a_ = am[r, c]; y = x * (1 - a_) + np.clip(x - m + cc[r, c], 0, 1) * a_
            out[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = y
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(f"{M}/still_{name}.jpg", quality=90); print("still", out.shape)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "lib": build_lib()
    elif cmd == "solve": [solve(nm) for nm in sys.argv[2:]]
    elif cmd == "still": still(sys.argv[2])
