"""Can every line be understood in the finished mix? Two measurements per spoken line:
 1. Whisper large-v3-turbo transcribes the MASTER around the line; the text is compared with the script (characters).
 2. speech-band (300 - 3400 Hz) level of the dialogue stem against everything else under it.
  HF_HUB_DISABLE_XET=1 ~/ACE-Step-1.5/.venv/bin/python audio/v8/intelligibility.py <out dir with master.wav + DX.wav>"""
import sys, os, json, re, difflib, numpy as np, soundfile as sf, torch
from scipy.signal import resample_poly, butter, sosfilt
V8 = os.path.dirname(os.path.abspath(__file__)); d = sys.argv[1]
C = json.load(open(f"{V8}/pre/cues.json")); CH = json.load(open("~/Movies/NAIWA_BEYOND/vo/choice.json"))
m, sr = sf.read(f"{d}/master.wav", dtype="float32", always_2d=True); dx, _ = sf.read(f"{d}/DX.wav", dtype="float32", always_2d=True)
mono = m[:, :2].mean(1) if m.shape[1] == 2 else (m[:, 0] + m[:, 1]) * 0.5 + m[:, 2] * 0.707; dxm = dx[:, :2].mean(1) if dx.shape[1] == 2 else (dx[:, 0] + dx[:, 1]) * 0.5 + dx[:, 2] * 0.707
from transformers import pipeline
asr = pipeline("automatic-speech-recognition", model="openai/whisper-large-v3-turbo", dtype=(torch.float16 if os.environ.get("ASR_F16") else torch.float32), device=os.environ.get("ASR_DEV", "mps"))
sos = butter(4, [300, 3400], "band", fs=sr, output="sos"); norm = lambda s: re.sub(r"[\W_]+", "", s)
bad = 0
for key, t in C["vo"]:
    cue = next(c for c in C["cues"] if c["bus"] == "DX" and c["src"] == key and abs(c["t"] - t) < 0.01); a, b = int((t - 0.35) * sr), int((t + cue["dur"] + 0.6) * sr)
    seg = resample_poly(mono[a:b], 16000, sr).astype(np.float32); txt = asr({"raw": seg, "sampling_rate": 16000}, generate_kwargs={"language": "zh", "task": "transcribe"})["text"]
    ref = norm(CH[key]["text"]); hyp = norm(txt); r = difflib.SequenceMatcher(None, ref, hyp).ratio()
    s1 = sosfilt(sos, dxm[a:b]); s2 = sosfilt(sos, (mono - dxm)[a:b]); act = np.abs(s1) > 0.1 * np.abs(s1).max()
    snr = 10 * np.log10((s1[act] ** 2).mean() / ((s2[act] ** 2).mean() + 1e-12))
    flag = "" if (r >= 0.8 and snr >= 6) else "  <-- CHECK"; bad += bool(flag)
    print(f"{key} at {t:7.2f}  match {r:.2f}  speech-band margin {snr:5.1f} dB  heard: {txt.strip()}{flag}", flush=True)
print("lines to check:", bad)
