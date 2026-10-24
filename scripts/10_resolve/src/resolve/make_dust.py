"""Dust in the air for the opening of the film: slow motes in a pool of light, on black, to be laid over the opening
text and the first seconds of Act 1 in Resolve (track V3, composite mode Screen). Not Fusion's particle system: on a
timeline clip it does not pre-roll when a frame is asked for out of order, so stills and renders disagree.
Deterministic: every mote is a function of time (drift + a slow wobble + a slow twinkle), so any frame can be rendered alone.
  small motes   in focus: 1.2 - 3 px gaussians
  far / near    out of focus: soft discs of 12 - 44 px, very faint, moving faster (parallax)
  the light     motes are bright near the middle of the frame and die toward the edges; the whole layer breathes in over the first
                seconds, brightens on the fourth piano note (7.5 s), stays over the first shot and is gone at 18 s
python3 src/resolve/make_dust.py  ->  resolve/fx_v1/dust_plate_v1.mov (3840x1608, 24 fps, 432 frames, ProRes 422 HQ)"""
import subprocess, sys, numpy as np
R = "~/Movies/NAIWA_BEYOND"; W, H, FPS, N = 3840, 1608, 24, 432
OUT = f"{R}/resolve/fx_v1/dust_plate_v1.mov"; rng = np.random.default_rng(1311)
COL = np.array([1.0, 0.90, 0.74], np.float32)


def sstep(x): x = np.clip(x, 0.0, 1.0); return x * x * (3 - 2 * x)
def env(t): return 0.55 * sstep((t - 0.4) / 2.6) + 0.45 * sstep((t - 7.5) / 3.0) - 1.0 * sstep((t - 13.5) / 4.5)


M = 420; MARG = 120
kind = rng.random(M) < 0.14                                             # True = out of focus
x0 = rng.uniform(-MARG, W + MARG, M); y0 = rng.uniform(-MARG, H + MARG, M)
depth = np.where(kind, rng.uniform(1.6, 3.2, M), rng.uniform(0.5, 1.3, M))
vx = -rng.uniform(5.0, 16.0, M) * depth; vy = rng.normal(0.0, 3.0, M) * depth
wa = rng.uniform(4.0, 18.0, M) * depth; wf = rng.uniform(0.08, 0.22, M); wp = rng.uniform(0, 6.283, M); wp2 = rng.uniform(0, 6.283, M)
size = np.where(kind, rng.uniform(12.0, 44.0, M), rng.uniform(1.2, 3.0, M))
peak = np.where(kind, rng.uniform(0.035, 0.10, M), rng.uniform(0.18, 0.85, M) ** 1.5)
tf = rng.uniform(0.10, 0.30, M); tp = rng.uniform(0, 6.283, M)            # twinkle


def frame(i):
    t = i / FPS; img = np.zeros((H, W), np.float32); e = float(env(t))
    if e <= 0.002: return img
    span_x, span_y = W + 2 * MARG, H + 2 * MARG
    x = (x0 + vx * t + wa * np.sin(2 * np.pi * wf * t + wp) + MARG) % span_x - MARG
    y = (y0 + vy * t + 0.6 * wa * np.sin(2 * np.pi * wf * 0.8 * t + wp2) + MARG) % span_y - MARG
    tw = 0.55 + 0.45 * np.sin(2 * np.pi * tf * t + tp)
    lit = np.exp(-(((x - W * 0.5) / (W * 0.36)) ** 2 + ((y - H * 0.56) / (H * 0.42)) ** 2))       # the pool of light
    a = peak * tw * (0.25 + 0.75 * lit) * e
    for k in range(M):
        if a[k] < 0.004: continue
        s = size[k]; r = int(s * (1.25 if kind[k] else 3.5)) + 2; cx, cy = x[k], y[k]
        xa, xb, ya, yb = int(cx) - r, int(cx) + r + 1, int(cy) - r, int(cy) + r + 1
        if xb <= 0 or yb <= 0 or xa >= W or ya >= H: continue
        gx = np.arange(max(0, xa), min(W, xb)) - cx; gy = np.arange(max(0, ya), min(H, yb)) - cy; d2 = gy[:, None] ** 2 + gx[None, :] ** 2
        if kind[k]:
            d = np.sqrt(d2); p = np.clip((s - d) / (0.22 * s), 0.0, 1.0); p = p * p * (3 - 2 * p) * (0.8 + 0.2 * np.clip(d / s, 0, 1) ** 2)     # a disc, a touch brighter at its rim
        else:
            p = np.exp(-d2 / (2 * s * s))
        img[max(0, ya):min(H, yb), max(0, xa):min(W, xb)] += (a[k] * p).astype(np.float32)
    return img


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        from PIL import Image
        for i in (48, 200, 300):
            g = np.clip(frame(i), 0, 1); Image.fromarray((g[:, :, None] * COL * 255).astype(np.uint8)).save(f"{R}/resolve/opening_v2/_dbg/dust_{i:03d}.png")
        raise SystemExit
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "prores_ks", "-profile:v", "3",
                          "-pix_fmt", "yuv422p10le", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", OUT], stdin=subprocess.PIPE)
    for i in range(N):
        g = np.clip(frame(i), 0, 1); p.stdin.write((g[:, :, None] * COL * 65535).astype("<u2").tobytes())
        if i % 60 == 0: print(i, flush=True)
    p.stdin.close(); p.wait(); print("written", OUT)
