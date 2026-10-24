"""Derive PBR helper maps from a (seamless) GPT albedo: height (high-passed luminance, wrap-aware), tangent-space normal
(Sobel on the wrapped height), roughness. usage: python3 src/tex_derive.py in.png out_prefix [strength] [blur_px]"""
import sys, numpy as np
from PIL import Image, ImageFilter
src, pre = sys.argv[1], sys.argv[2]; S = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0; B = float(sys.argv[4]) if len(sys.argv) > 4 else 1.2
im = Image.open(src).convert("RGB"); a = np.asarray(im).astype(np.float32) / 255.0
lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
def blur(x, r):                                         # FFT gaussian: wraps around, as a seamless tile should
    h, w = x.shape; fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    g = np.exp(-2 * (np.pi * r) ** 2 * (fx ** 2 + fy ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(x) * g)).astype(np.float32)
hgt = lum - blur(lum, 48) * 0.85                       # remove the slow albedo drift, keep the relief
hgt = blur(hgt, B); hgt = (hgt - hgt.min()) / (np.ptp(hgt) + 1e-6)
dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 0.5; dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 0.5
n = np.dstack([-dx * S, dy * S, np.ones_like(hgt)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(pre + "_nrm.png")
Image.fromarray((hgt * 255).astype(np.uint8)).save(pre + "_hgt.png")
rough = np.clip(0.78 + (0.5 - hgt) * 0.25, 0, 1)
Image.fromarray((rough * 255).astype(np.uint8)).save(pre + "_rgh.png")
print("wrote", pre + "_{nrm,hgt,rgh}.png")
