"""how well a backing agrees with the take's own backing, half bar by half bar (chroma cosine): python harm_check.py a.wav [b.wav ...]"""
import sys, numpy as np, librosa
S = "~/Movies/NAIWA_BEYOND/music/v8/song3"
beats = np.load(f"{S}/beats_t20.npy"); ib = float(np.median(np.diff(beats))); 
def chroma(f):
    y, sr = librosa.load(f, sr=22050, mono=True); c = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=512); return c, librosa.frames_to_time(np.arange(c.shape[1]), sr=sr, hop_length=512), len(y) / sr
cb, tt, dur = chroma(f"{S}/sep/revive2_other.wav"); half = np.arange(beats[0] % (2 * ib), dur, 2 * ib)
for f in sys.argv[1:]:
    ca, ta, _ = chroma(f); cs = []
    for a, b in zip(half[:-1], half[1:]):
        m = (tt >= a) & (tt < b); m2 = (ta >= a) & (ta < b)
        if m.sum() < 3 or m2.sum() < 3: continue
        u, w = cb[:, m].mean(1), ca[:, m2].mean(1)
        if np.linalg.norm(w) < 1e-3: continue
        cs.append(float(u @ w / (np.linalg.norm(u) * np.linalg.norm(w) + 1e-9)))
    cs = np.array(cs); print("%-60s median %.2f | >=0.80 %3.0f %% | <0.60 %3.0f %% (%d half bars)" % (f[-60:], np.median(cs), 100 * np.mean(cs >= 0.8), 100 * np.mean(cs < 0.6), len(cs)))
