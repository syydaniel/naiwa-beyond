"""《留灯》: the film's own voices inside the song, as memories under it (Grandpa's and Naiwa's lines at background level,
supporting the song). Only where the singer breathes, never over a lyric:
  4.5 s (intro)        Naiwa    我们的池塘，一个接一个，干了。          (the dry world the first verse sings of)
  89.25 s (interlude)  Grandpa  莲子能睡一千年。找到水，它就会醒。      (just before "一千年像一次呼吸")
  136.6 s (outro)      Grandpa  莲花亮了，我们就来找你。               (the promise ...
  141.0 s              Naiwa    爷爷，莲花开了。它在发光。              ... kept)
  145.4 s              Naiwa    爷爷，我们的池塘回来了。                (the last words)
A memory: band-limited (180 Hz - 6.5 kHz), a little softer in the highs, a long hall behind it, ducked if the singing comes back; 8 dB under the
music. Writes voices/voices_stereo.wav (dry + hall) and voices/voices_bin.wav (8D: above and a little behind, like the film's memory lines), then
adds them to the chosen mixes: mix3_orig_counter (stereo) -> mix5/stereo/song.wav, mix4 (8D) -> mix5/bin/song.wav. Stems kept for Resolve.
  tools_venv/audio/bin/python music/v8/song3/voices_song.py"""
import os, sys, json, math
import numpy as np, soundfile as sf
R = "~/Movies/NAIWA_BEYOND"; S = f"{R}/music/v8/song3"; OUT = f"{S}/mix5"
src = open(f"{S}/master_mix.py").read(); G = {"__name__": "mm1_helpers"}
exec(compile(src[: src.index("# ---------------------------------------------------------------------------------------------- the stems")], "master_mix.py", "exec"), G)
load, L, hp, lp, board, send, db, limiter, pb, SR = (G[k] for k in ("load", "L", "hp", "lp", "board", "send", "db", "limiter", "pb", "SR"))
CH = json.load(open(f"{R}/vo/choice.json"))
PLACE = [("L01", 4.5), ("L02", 89.25), ("L03", 136.6), ("L14", 141.0), ("L09", 145.4)]
ref = load(f"{S}/mix4/bin/song.wav"); n = len(ref)
v = load(f"{S}/vocal_smule.wav", mono=True)[:n, 0]                          # the singing, for the ducking
h = int(0.02 * SR); e = np.sqrt(np.convolve(v.astype(np.float64) ** 2, np.ones(h) / h, "same")); edb = 20 * np.log10(e + 1e-9)
sing = np.clip((edb - (np.percentile(edb[edb > -90], 90) - 28)) / 10.0, 0, 1)
sing = np.convolve(sing, np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
dry = np.zeros(n, np.float32); plan = []
for k, t in PLACE:
    x = load(CH[k]["file"], mono=True)[:, 0]; x = x * db(-23.0 - L(x))
    i = int(t * SR); m = min(len(x), n - i); dry[i:i + m] += x[:m]; plan.append(dict(line=k, speaker=CH[k]["speaker"], text=CH[k]["text"], t=t, end=round(t + len(x) / SR, 2)))
dry = board(dry[:, None], pb.HighpassFilter(180), pb.LowpassFilter(6500), pb.HighShelfFilter(4000, -2.5, 0.7), pb.Compressor(threshold_db=-28, ratio=2.5, attack_ms=10, release_ms=150))[:, 0]
dry = dry * (1.0 - 0.6 * sing[:n]).astype(np.float32)                      # under the singing if it comes back
wet = send(dry, "03.6s Grand Hall Three", 30, -7.0, lo=200, hi=6000) + send(dry, "2.3s_Nice Plate", 15, -12.0, lo=250, hi=7000)
st = np.stack([dry, dry], 1) * db(-1.5) + wet
os.makedirs(f"{S}/voices", exist_ok=True); sf.write(f"{S}/voices/voices_stereo.wav", st, SR, subtype="FLOAT")
json.dump(plan, open(f"{S}/voices/plan.json", "w"), ensure_ascii=False, indent=1)
# ---- 8D: above, a little behind (the film's memories), the hall around
sys.path.insert(0, f"{R}/audio/v8"); from eng import Mix
M = Mix(n / SR + 4.0); M.room("hall", -1.0, n / SR + 4, "Opulent Ballroom", wet=-9.0, hp=160.0, pre=0.03, lp=6500.0)
M.add(dry, 0.0, stem="DX", az=0.0, dist=1.6, el=18.0, rv=-6.0, room="hall", name="memories")
vb = M.render("bin", stems=("DX",))["DX"][:n]; sf.write(f"{S}/voices/voices_bin.wav", vb, SR, subtype="FLOAT")
# ---- into the mixes: 8 dB under the music (measured over the lines only)
def into(mix_f, voc, out_f):
    y = load(mix_f)[:n]; mask = np.zeros(n, bool)
    for p in plan: mask[int(p["t"] * SR): int(p["end"] * SR)] = True
    mus = y[mask]; g = db((L(mus) - 8.0) - L(voc[mask])); z = y + voc * g
    gb = -14.0 - L(z)
    for _ in range(3): z2, _g = limiter(z * db(gb), -1.0); gb += -14.0 - L(z2)
    os.makedirs(os.path.dirname(out_f), exist_ok=True); sf.write(out_f, z2, SR, subtype="PCM_24"); print(out_f.split("song3/")[1], "%.2f LUFS, voices %+.1f dB" % (L(z2), 20 * math.log10(g)), flush=True)
into(f"{S}/mix3_orig_counter/stereo/song.wav", st, f"{OUT}/stereo/song.wav")
into(f"{S}/mix4/bin/song.wav", vb, f"{OUT}/bin/song.wav")
print(json.dumps(plan, ensure_ascii=False))
