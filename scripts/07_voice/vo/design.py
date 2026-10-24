"""Design the three voices with Qwen3-TTS VoiceDesign -> voices/<name>.wav + .txt"""
import os, sys, numpy as np, soundfile as sf
from mlx_audio.tts.utils import load_model
VOICES = {
    "naiwa": ("我叫奶蛙。我住在池塘边，每天看着莲花开，听着雨落在荷叶上。",
              "一个十二岁左右的中国小男孩，声音清澈、柔软、干净，带一点稚气，普通话标准，语速偏慢，语气安静又真诚，像在心里轻声自言自语，带着一点孤独和坚定。"),
    "grandpa": ("孩子，过来。爷爷给你讲一个很久很久以前的故事。那时候，池塘里的水，是满的。",
                "一位七十多岁的中国老爷爷，声音苍老、低沉、有一点沙哑，但非常温暖慈祥，普通话，语速很慢，句子之间有停顿，带着不舍、疼爱和期望。"),
    "lian": ("系统自检完成。航线已确认。所有参数正常。",
             "一个三十岁左右的女性人工智能语音，普通话标准，吐字非常清晰，音色冷静、平稳、柔和，几乎没有情绪起伏，像宇宙飞船上可靠的智能系统在播报。"),
}
m = load_model("mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16")
for name, (ref, ins) in VOICES.items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]:
        continue
    for take in range(2):
        res = list(m.generate_voice_design(text=ref, language="Chinese", instruct=ins))
        audio = np.concatenate([np.array(r.audio) for r in res]); sr = res[0].sample_rate
        sf.write(f"voices/{name}_{take}.wav", audio, sr); open(f"voices/{name}_{take}.txt", "w").write(ref)
        print(name, take, round(len(audio) / sr, 2), "s", flush=True)
