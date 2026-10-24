"""Smule Renaissance Small (vocal restoration, MIT) on CPU, files via soundfile (torchaudio.load needs torchcodec here).
  tools_venv/seedvc/bin/python music/v8/song3/smule_run.py in.wav out.wav   (mono 48 kHz in / out; chunks of 30 s with 1 s overlap)"""
import sys, numpy as np, soundfile as sf, torch
sys.path.insert(0, "~/Movies/NAIWA_BEYOND/tools_venv/ext/smule")
from model import Renaissance
from spectral_ops import STFT, iSTFT
from scipy.signal import resample_poly, butter, sosfilt
x, sr = sf.read(sys.argv[1], dtype="float32", always_2d=True); x = x.mean(1)
if sr != 48000:
    from math import gcd
    g = gcd(48000, sr); x = resample_poly(x, 48000 // g, sr // g).astype(np.float32)
x = sosfilt(butter(2, 60, "high", fs=48000, output="sos"), x).astype(np.float32)
m = Renaissance().eval(); m.load_state_dict(torch.load("~/Movies/NAIWA_BEYOND/tools_venv/ext/smule/smule-renaissance-small.pt", map_location="cpu"))
st, ist = STFT(4096, 2048, 4096), iSTFT(4096, 2048, 4096)
C, O = 30 * 48000, 48000; out = np.zeros(len(x) + C, np.float32); wsum = np.zeros_like(out); i = 0
while i < len(x):
    seg = x[i: i + C]; pk = np.abs(seg).max() + 1e-9
    with torch.no_grad():
        y = ist(m(st(torch.from_numpy(seg / pk)[None]))).numpy()[0] * pk
    y = y[: len(seg)]; w = np.ones(len(y), np.float32)
    if i > 0: w[:O] = np.linspace(0, 1, O)
    if i + C < len(x): w[-O:] = np.linspace(1, 0, O)
    out[i: i + len(y)] += y * w; wsum[i: i + len(y)] += w; i += C - O
out = out[: len(x)] / np.maximum(wsum[: len(x)], 1e-6); sf.write(sys.argv[2], out, 48000, subtype="FLOAT"); print("restored", len(x) / 48000, "s ->", sys.argv[2])
