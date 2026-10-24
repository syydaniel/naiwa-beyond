"""Level table of the pre-mix stems per film segment (to balance the design by numbers): for DX / FX / AMB (and MX when
given) the RMS and peak in dBFS, plus L/R correlation of the sum.  python levels.py [layout dir] [music.wav]"""
import sys, os, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cut import H, DUR, ORDER, FILM, END
V8 = os.path.dirname(os.path.abspath(__file__)); d = sys.argv[1] if len(sys.argv) > 1 else f"{V8}/pre/stereo"
st = {s: sf.read(f"{d}/{s}.wav", dtype="float32")[0] for s in ("DX", "FX", "AMB")}
if len(sys.argv) > 2: st["MX"] = sf.read(sys.argv[2], dtype="float32")[0]
SR = 48000
def r(x): return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
def p(x): return 20 * np.log10(np.abs(x).max() + 1e-9)
segs = []
for k in ORDER:
    if k in ("ACT1", "ACT2"):
        cuts = ([0, 9, 16, 23.33, 32, 41.4, 49.75, 53.75, 56.83, 61] if k == "ACT1" else [0, 6, 21.33, 29.67, 50.92, 59.42, 73.08]); segs += [(f"{k}+{a:g}", H[k] + a, H[k] + b) for a, b in zip(cuts, cuts[1:])]
    else: segs.append((k, H[k], H[k] + DUR[k]))
segs.append(("CREDITS", FILM, END))
print("%-10s %7s %6s | " % ("segment", "start", "len") + " | ".join("%-13s" % (s + " rms/peak") for s in st) + " | sum rms  corr")
for n, a, b in segs:
    i, j = int(a * SR), int(b * SR); row = []; tot = 0
    for s, x in st.items():
        y = x[i:j]; row.append("%6.1f %6.1f" % (r(y), p(y)) if np.abs(y).max() > 1e-6 else "     -      -"); tot = tot + y[: j - i]
    L, R_ = tot[:, 0], tot[:, 1]; c = float((L * R_).sum() / (np.sqrt((L ** 2).sum() * (R_ ** 2).sum()) + 1e-12))
    print("%-10s %7.2f %6.2f | " % (n, a, b - a) + " | ".join(row) + " | %6.1f  %5.2f" % (r(tot), c))
