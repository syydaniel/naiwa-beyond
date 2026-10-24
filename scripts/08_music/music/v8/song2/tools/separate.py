"""《留灯》: stems of an ACE-Step take of the ending song with audio-separator (Roformers, MPS).
  BS-Roformer-SW.ckpt                       6 stems (vocals, piano, other, bass, drums, guitar): the piano to transcribe
  bs_roformer_vocals_revive_v2_unwa.ckpt    the vocal with the least bleed (input of the re-synthesis)
  dereverb_mel_band_roformer_anvuew_sdr_19.1729.ckpt   on that vocal: dry vocal + its reverb
usage: tools_venv/audio/bin/python music/v8/song2/tools/separate.py <take.wav> <out_dir>"""
import os, sys, shutil, glob
os.environ.setdefault("AUDIO_SEPARATOR_MODEL_DIR", "~/Movies/NAIWA_BEYOND/tools_venv/sep_models")
from audio_separator.separator import Separator
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
def run(model, inp, tag):
    s = Separator(output_dir=out, output_format="WAV", model_file_dir=os.environ["AUDIO_SEPARATOR_MODEL_DIR"], sample_rate=48000)
    s.load_model(model_filename=model); files = s.separate(inp)
    res = []
    for f in files:
        f = f if os.path.isabs(f) else os.path.join(out, f); stem = f.rsplit("(", 1)[-1].split(")")[0].lower() if "(" in f else os.path.basename(f)
        dst = os.path.join(out, f"{tag}_{stem}.wav"); shutil.move(f, dst); res.append(dst); print(tag, "->", dst, flush=True)
    return res
sw = run("BS-Roformer-SW.ckpt", src, "sw")
rv = run("bs_roformer_vocals_revive_v2_unwa.ckpt", src, "revive2")
voc = next(f for f in rv if "vocal" in os.path.basename(f).lower())
run("dereverb_mel_band_roformer_anvuew_sdr_19.1729.ckpt", voc, "revive2_dereverb")
print("ALL DONE")
