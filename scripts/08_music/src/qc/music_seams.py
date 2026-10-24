"""music_seams.py <score_dir or mix stem wav> : how the music changes across every cut of the film (it should cross the cuts
smoothly, with no abrupt turn unless the story needs one). For each segment boundary of audio/v8/cut.json: loudness 0.6 s before vs after (dB), the
harmony (chroma cosine, 1 = the same notes), the brightness (spectral centroid ratio). Flags a jump > 6 dB, a harmony change with chroma
< 0.55, or a brightness ratio > 1.8 that is not at an intended turn (INTENDED)."""
import sys, json, numpy as np, soundfile as sf
R = "~/Movies/NAIWA_BEYOND"; P = sys.argv[1]
f = P if P.endswith(".wav") else f"{P}/mx_stereo.wav"
x, sr = sf.read(f, dtype="float32", always_2d=True); m = x.mean(1)
cut = json.load(open(f"{R}/audio/v8/cut.json")); H = cut["H"]
INTENDED = {"ACT1", "BLK1", "ACT2", "A1", "BLK2", "E1", "E2", "BLK3", "G1", "BLK4", "G2", "G10", "BLK5", "CREDITS"}   # story turns / blacks
def seg(t0, t1):
    a = m[int(max(0, t0) * sr): int(t1 * sr)]
    if len(a) < 1024: return None
    L = 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9)
    w = np.hanning(8192); S = np.zeros(4097)
    for i in range(0, len(a) - 8192, 2048): S += np.abs(np.fft.rfft(a[i:i + 8192] * w))
    fr = np.fft.rfftfreq(8192, 1 / sr); ok = (fr > 60) & (fr < 5000)
    pc = np.zeros(12); midi = 69 + 12 * np.log2(fr[ok] / 440.0)
    for p, s in zip(midi, S[ok]): pc[int(round(p)) % 12] += s
    cen = float((fr * S).sum() / (S.sum() + 1e-9)); return L, pc / (np.linalg.norm(pc) + 1e-9), cen
rows = []
for k, tb in sorted(H.items(), key=lambda kv: kv[1]):
    if tb < 1.0 or tb > cut["film"] + 1.0: continue
    a, b = seg(tb - 0.65, tb - 0.05), seg(tb + 0.05, tb + 0.65)
    if not a or not b: continue
    dL = b[0] - a[0]; ch = float(a[1] @ b[1]) if a[0] > -60 and b[0] > -60 else 1.0; cr = max(b[2], a[2]) / max(min(b[2], a[2]), 1.0)
    bad = (abs(dL) > 6.0 and min(a[0], b[0]) > -60) or ch < 0.55 or cr > 1.8
    rows.append((k, tb, a[0], b[0], dL, ch, cr, bad and k not in INTENDED))
for r in rows:
    print("%-7s %7.2f  %6.1f -> %6.1f dB (%+5.1f)  chroma %.2f  bright x%.2f %s" % (r[0], r[1], r[2], r[3], r[4], r[5], r[6], "  <-- ROUGH" if r[7] else ("  (intended turn)" if r[0] in INTENDED else "")))
print("rough seams:", sum(1 for r in rows if r[7]), "of", len(rows))
