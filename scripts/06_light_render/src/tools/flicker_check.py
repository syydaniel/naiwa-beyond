"""Motion-compensated flicker measure for a frame sequence (run with tools_venv/cv/bin/python).
usage: flicker_check.py <glob of frames> [heatmap.png]
For each frame t: dense optical flow t-1 -> t and t+1 -> t (Farneback), warp both neighbours onto t, and measure the
residual |I_t - (W(I_t-1) + W(I_t+1)) / 2| where the two warped neighbours agree with each other (real motion is
explained by the flow; what remains and flips frame to frame is flicker). Prints the mean and writes a heatmap."""
import sys, glob
import numpy as np, cv2
fs = sorted(glob.glob(sys.argv[1])); out = sys.argv[2] if len(sys.argv) > 2 else None
W = 640
fr = []
for f in fs:
    im = cv2.imread(f, cv2.IMREAD_GRAYSCALE); h = int(im.shape[0] * W / im.shape[1]); fr.append(cv2.resize(im, (W, h), interpolation=cv2.INTER_AREA).astype(np.float32))
H = fr[0].shape[0]; gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
def warp(src, ref):
    flow = cv2.calcOpticalFlowFarneback(ref.astype(np.uint8), src.astype(np.uint8), None, 0.5, 4, 21, 5, 7, 1.5, 0)
    return cv2.remap(src, gx + flow[..., 0], gy + flow[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
acc = np.zeros((H, W), np.float32); n = 0
for t in range(1, len(fr) - 1):
    a = warp(fr[t - 1], fr[t]); b = warp(fr[t + 1], fr[t])
    agree = np.abs(a - b) < 6.0                                   # occlusions / flow failures excluded
    res = np.abs(fr[t] - 0.5 * (a + b)) * agree
    acc += res; n += 1
acc /= max(1, n)
print("flicker", round(float(acc.mean()), 3), "p99", round(float(np.percentile(acc, 99)), 2))
if out:
    base = fr[len(fr) // 2] / 255.0; hm = np.clip(acc / 8.0, 0, 1)
    rgb = np.dstack([base * 0.6, base * 0.6, np.clip(base * 0.6 + hm, 0, 1)])
    cv2.imwrite(out, (rgb * 255).astype(np.uint8))
