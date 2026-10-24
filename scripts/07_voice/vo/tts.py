"""Clone the designed voices for each line: 4 takes, pick by Whisper accuracy (then natural length)."""
import sys, os, json, difflib
import numpy as np, soundfile as sf, mlx_whisper
from mlx_audio.tts.utils import load_model
sys.path.insert(0, os.path.dirname(__file__))
from lines import LINES
R = os.path.dirname(os.path.abspath(__file__))
os.makedirs(f"{R}/takes", exist_ok=True)
KEYS = sys.argv[1:] or list(LINES)
m = load_model("mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16")
norm = lambda s: "".join(ch for ch in s if ch.isalnum())
choice = json.load(open(f"{R}/choice.json")) if os.path.exists(f"{R}/choice.json") else {}
for k in KEYS:
    spk, text = LINES[k]
    ref, ref_txt = f"{R}/voices/{spk}.wav", open(f"{R}/voices/{spk}.txt").read()
    best = None
    for take in range(int(os.environ.get('TAKES', '4'))):
        res = list(m.generate(text=text, ref_audio=ref, ref_text=ref_txt, language="Chinese"))
        a = np.concatenate([np.array(r.audio) for r in res]); sr = res[0].sample_rate
        idx = np.where(np.abs(a) > 0.01)[0]
        a = a[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.15 * sr)] if len(idx) else a
        p = f"{R}/takes/{k}_{take}.wav"; sf.write(p, a, sr)
        asr = mlx_whisper.transcribe(p, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="zh",
                                     initial_prompt="以下是普通话的句子。")["text"]
        acc = difflib.SequenceMatcher(None, norm(text), norm(asr)).ratio()
        dur = len(a) / sr
        print(k, spk, take, f"acc {acc:.2f} dur {dur:.2f}", asr, flush=True)
        score = acc - 0.02 * take + (0.5 if ('虫洞' in text and '虫洞' in asr) else 0.0)
        if best is None or score > best[0]:
            best = (score, p, dur, acc, asr)
    choice[k] = dict(speaker=spk, text=text, file=best[1], dur=round(best[2], 3), acc=round(best[3], 3), asr=best[4])
    json.dump(choice, open(f"{R}/choice.json", "w"), ensure_ascii=False, indent=1)
print("DONE")
