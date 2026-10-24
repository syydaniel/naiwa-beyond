"""The credits finale animation: from one snap (the laughing take, bts13) the camera pulls back until thousands of snaps and film
frames make one big Naiwa laughing (mosaic.py); then the laugh: on each burst of it the tiles flip in a wave from its mouth outwards to the next
stop-motion pose (f1 -> f2 -> f3 -> f4 -> f1 ...), so the big Naiwa laughs. Close up the tiles are the photos as they are; the further away, the more
each one takes its cell's colour (mosaic.alpha_map). 1920 x 804, 24 fps -> work/credits_live/mosaic/frames/%04d.png, onsets in anim.json.
  ~/venvs/audio/bin/python src/credits_live/mosaic_anim.py  [LAUGH=path.wav  T_LAUGH=6.2  DUR=12]   (a Python with numpy, librosa and Pillow)"""
import os, sys, json, math
import numpy as np, librosa
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mosaic as MZ
R = MZ.R; M = MZ.M; C, RW = MZ.C, MZ.RW; W, H, FPS = 1920, 804, 24
DUR = float(os.environ.get("DUR", "12")); T_LAUGH = float(os.environ.get("T_LAUGH", "6.2")); LAUGH = os.environ.get("LAUGH", f"{R}/../NAIWA/vo/laughs/cre_a_2.wav")
POSES = ["f1", "f2", "f3", "f4"]; START = 12                                  # the tile of bts13 (lib index)
A = [np.load(f"{M}/assign_{p}.npy") for p in POSES]; CC = [MZ.cellcol(p) for p in POSES]; AM = [MZ.alpha_map(p) for p in POSES]
CH = 1 / 1.5                                                                   # a cell: 1 wide, 2/3 high (world units)
for p in range(1, len(POSES)):                                                 # only the figure changes: where a pose's colour is the same as the
    same = np.abs(CC[p] - CC[0]).max(2) < 0.06                                 # first pose's, keep the first pose's tile (a calm background)
    A[p][same] = A[0][same]
# the start cell: in the belly, near the middle of the picture; bts13 is put there in every pose
r0, c0 = RW // 2 + 3, C // 2
for a in A: a[r0, c0] = START
# the laugh: its bursts
y, sr = librosa.load(LAUGH, sr=22050, mono=True)
on = librosa.onset.onset_detect(y=y, sr=sr, units="time", backtrack=False, delta=0.08)
flips = []
for t in on:
    if not flips or t - flips[-1] >= 0.24: flips.append(float(t))
flips = [T_LAUGH + t for t in flips if T_LAUGH + t < DUR - 0.8]
mouth = (RW * 0.22, C * 0.53)                                                  # the wave starts at the mouth (about)
dist = np.hypot(np.arange(RW)[:, None] - mouth[0], (np.arange(C)[None, :] - mouth[1]) * 1.0)
WAVE, FLIP = 0.0045, 0.13                                                      # s per cell of distance, s for one flip
JIT = np.random.default_rng(3).uniform(0, 0.06, (RW, C))                     # each cell a little off the wave
def state(t):                                                                  # per cell: pose index before / after, flip phase 0..1 (or -1)
    k = np.zeros((RW, C), int); ph = -np.ones((RW, C))
    for j, tf in enumerate(flips):
        tc = tf + dist * WAVE + JIT                                            # when this cell flips for burst j
        done = t >= tc + FLIP; k = np.where(done, j + 1, k)
        mid = (t >= tc) & (t < tc + FLIP); ph = np.where(mid, (t - tc) / FLIP, ph)
    return k, ph
HI = {}
def hires(k):
    if k not in HI: HI[k] = np.asarray(MZ.crop32(Image.open(str(np.load(f"{M}/lib.npz")["src"][k])).convert("RGB")), np.float32) / 255
    return HI[k]
BASE = {}                                                                      # the stored tiles, in memory
def base(k):
    if k not in BASE: BASE[k] = Image.open(f"{M}/tiles/{k:04d}.jpg").convert("RGB"); BASE[k].load()
    return BASE[k]
CACHE = {}
def tile_img(k, w, h):
    key = (k, w, h)
    if key in CACHE: return CACHE[key]
    if len(CACHE) > 20000: CACHE.clear()
    if w > 200: src_ = str(np.load(f"{M}/lib.npz")["src"][k]); x = hires(k) if "film" not in src_ else None
    if w > 200 and x is not None: x = np.asarray(Image.fromarray((x * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), np.float32) / 255
    elif w > 200: x = np.asarray(base(k).resize((w, h), Image.LANCZOS), np.float32) / 255
    else: x = np.asarray(base(k).resize((w, h), Image.BILINEAR if w < 60 else Image.LANCZOS), np.float32) / 255
    CACHE[key] = x; return x
ease = lambda x: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, x)))
VW0 = CH / float(os.environ.get('START_H', '0.58')) * (W / H); VW1 = C * 1.0; MW, MH = C * 1.0, RW * CH; SY0 = float(os.environ.get('START_Y', '0.41'))   # the tag print's picture: 58 % of the height, its centre at 41 %
def view(t):                                                                   # centre + width of the view (world units)
    e = ease((t - 0.5) / 5.5); vw = math.exp(math.log(VW0) + (math.log(VW1) - math.log(VW0)) * e)
    k = (vw - VW0) / (VW1 - VW0); cx = (c0 + 0.5) + (MW / 2 - (c0 + 0.5)) * k; cy0 = (r0 + 0.5) * CH + (0.5 - SY0) * VW0 * H / W; cy = cy0 + (MH / 2 - cy0) * k
    if t > T_LAUGH:                                                            # a little breathing push while it laughs
        vw *= 1.0 - 0.025 * math.sin(math.pi * min(1.0, (t - T_LAUGH) / (DUR - T_LAUGH)))
    return cx, cy, vw
def tint_amount(vw): return min(1.0, max(0.0, (math.log(vw) - math.log(3.0)) / (math.log(45.0) - math.log(3.0))))
os.makedirs(f"{M}/frames", exist_ok=True); BG = np.array([0.04, 0.032, 0.027], np.float32)
N = int(DUR * FPS)
for f in range(N):
    t = f / FPS; cx, cy, vw = view(t); s = W / vw; out = np.empty((H, W, 3), np.float32); out[:] = BG
    k, ph = state(t); ta = tint_amount(vw)
    c_a = max(0, int(math.floor(cx - vw / 2)) - 1); c_b = min(C, int(math.ceil(cx + vw / 2)) + 1)
    vh = vw * H / W; r_a = max(0, int(math.floor((cy - vh / 2) / CH)) - 1); r_b = min(RW, int(math.ceil((cy + vh / 2) / CH)) + 1)
    gap = max(0, int(round(s * 0.012)))                                        # a hairline between prints when close
    for r in range(r_a, r_b):
        y0 = int(round((r * CH - cy) * s + H / 2)); y1 = int(round(((r + 1) * CH - cy) * s + H / 2))
        for c in range(c_a, c_b):
            x0 = int(round((c - cx) * s + W / 2)); x1 = int(round((c + 1 - cx) * s + W / 2))
            p = ph[r, c]; j = k[r, c]; pa = j % len(POSES); kk = int(A[pa][r, c])
            w_, h_ = x1 - x0 - gap, y1 - y0 - gap
            if w_ < 1 or h_ < 1: continue
            ww, xi = w_, x0
            def look(pi_, kk_):
                im_ = tile_img(kk_, w_, h_); a_ = AM[pi_][r, c] * ta
                if a_ > 0.01: m_ = im_.reshape(-1, 3).mean(0); im_ = im_ * (1 - a_) + np.clip(im_ - m_ + CC[pi_][r, c], 0, 1) * a_
                return im_
            im = look(pa, kk)
            if p >= 0:                                                         # a quick dissolve to the next pose's tile, with a glint (no squash: no stripes)
                pb_ = (j + 1) % len(POSES); kb = int(A[pb_][r, c])
                if kb != kk or np.abs(CC[pb_][r, c] - CC[pa][r, c]).max() > 0.02:
                    u = p * p * (3 - 2 * p); im = (im * (1 - u) + look(pb_, kb) * u) * (1.0 + 0.10 * math.sin(math.pi * p))
            ya, yb, xa, xb = max(0, y0), min(H, y0 + h_), max(0, xi), min(W, xi + ww)
            if ya >= yb or xa >= xb: continue
            out[ya:yb, xa:xb] = im[ya - y0: yb - y0, xa - xi: xb - xi]
    yy, xx = np.mgrid[0:H, 0:W]; vig = 1.0 - 0.28 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) ** 1.4   # a soft vignette
    out = out * vig[..., None]
    if t > DUR - 0.9: out *= max(0.0, (DUR - t) / 0.9)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(f"{M}/frames/{f:04d}.png")
    if f % 24 == 0: print("frame", f, "vw %.1f" % vw, flush=True)
json.dump(dict(flips=flips, t_laugh=T_LAUGH, laugh=LAUGH, start_cell=[r0, c0]), open(f"{M}/anim.json", "w"))
print("DONE", N, "frames;", len(flips), "flips")
