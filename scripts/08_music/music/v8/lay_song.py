"""The ending song 《留灯》 with a sung voice, laid into the score. A take of ACE-Step 1.5 (text2music, voice and solo piano,
72 bpm, D major; e.g. music/v8/lyric/jobs12.json -> takes12/) goes into the score as ONE stereo part, "song", from the black
after the last shot (H["BLK5"]); the parts of an instrumental version of the song (songpiano, vocal), if present, are moved
to dry/_song11/.
  ~/venvs/audio/bin/python music/v8/lay_song.py <take.wav>"""
import os, shutil, sys
import numpy as np, soundfile as sf
R = "~/Movies/NAIWA_BEYOND"; sys.path.insert(0, f"{R}/audio/v8")
import cut as C
SR = 48000; DRY = os.environ.get("SCORE_DIR", f"{R}/music/v8/score") + "/dry"; T0 = C.H["BLK5"]; DUR = C.END + 6.0
x, sr = sf.read(sys.argv[1], dtype="float32", always_2d=True); assert sr == SR, sr
n = int(0.004 * SR); x[:n] *= np.linspace(0, 1, n, dtype=np.float32)[:, None]                 # no click at its first sample
y = np.zeros((int(DUR * SR), 2), np.float32); i = int(round(T0 * SR)); m = min(len(x), len(y) - i); y[i:i + m] = x[:m, :2]
os.makedirs(f"{DRY}/_song11", exist_ok=True)
for p in ("songpiano", "vocal"):
    if os.path.exists(f"{DRY}/{p}.wav"): shutil.move(f"{DRY}/{p}.wav", f"{DRY}/_song11/{p}.wav")
sf.write(f"{DRY}/song.wav", y, SR, subtype="FLOAT")
open(f"{DRY}/song_take.txt", "w").write(os.path.abspath(sys.argv[1]) + "\n")
print("song.wav: take", os.path.basename(sys.argv[1]), "at %.3f s, %.1f s long, ends %.3f s (END %.3f)" % (T0, len(x) / SR, T0 + len(x) / SR, C.END))
