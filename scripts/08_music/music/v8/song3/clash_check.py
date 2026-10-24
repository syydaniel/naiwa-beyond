"""the sung notes against a music bed: per sung frame, the bed's chroma a semitone off the sung pitch class vs on it (lower = cleaner):
  python clash_check.py bed.wav ..."""
import sys, numpy as np, librosa
S = "~/Movies/NAIWA_BEYOND/music/v8/song3"
tv, hz = np.load(f"{S}/vocal_f0.npy"); vm = librosa.hz_to_midi(np.nan_to_num(hz, nan=1.0)); ok = np.isfinite(hz)
yv, _ = librosa.load(f"{S}/sep/revive2_dereverb_noreverb.wav", sr=22050, mono=True); rv = librosa.feature.rms(y=yv, frame_length=2048, hop_length=256)[0]
ok &= np.pad(20 * np.log10(rv + 1e-9), (0, max(0, len(ok) - len(rv))), constant_values=-120)[:len(ok)] > np.percentile(20 * np.log10(rv + 1e-9), 90) - 22
for f in sys.argv[1:]:
    y, sr = librosa.load(f, sr=22050, mono=True); C = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=512); tc = librosa.frames_to_time(np.arange(C.shape[1]), sr=sr, hop_length=512)
    C = C / (C.max(0, keepdims=True) + 1e-9); idx = np.clip(np.searchsorted(tc, tv[ok]), 0, C.shape[1] - 1); pc = np.round(vm[ok]).astype(int) % 12
    on = C[pc, idx]; off = np.maximum(C[(pc + 1) % 12, idx], C[(pc - 1) % 12, idx])
    bad = np.mean((off > 0.7) & (off > on + 0.2))
    print("%-48s on-pitch support %.2f | semitone clash %.2f | frames clashing %.1f %%" % (f[-48:], on.mean(), off.mean(), 100 * bad))
