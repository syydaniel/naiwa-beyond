"""《留灯》: the stereo mix of the ending song with the Smule-restored voice (VOCAL=smule, with its own chain and space) over the
music chosen by BED:
  orig_counter  the take's own backing + arrange3's strings over the whole song (pad from pre-chorus 1, cello answers, descant, harp, pizzicato
                bridge, timpani, celesta)
  new_orch      no original backing: arrange3's new Salamander piano + the same strings
  ace:<name>    the instrumental of an ACE-Step re-arrangement (rearr/<name>_inst.wav) of the same song
Balance: the voice 2 LU over the music; stereo seating of the orchestra (violins left, celli right, harp left, celesta right).
BIN=1 also writes an 8D version (every part at its own place, the voice orbiting).
  BED=orig_counter tools_venv/audio/bin/python music/v8/song3/master_mix3.py  ->  mix3_<BED>/stereo/song.wav (+ stems)"""
import os, sys, json, math
import numpy as np, soundfile as sf, librosa
R = "~/Movies/NAIWA_BEYOND"; S = f"{R}/music/v8/song3"
src = open(f"{S}/master_mix.py").read(); G = {"__name__": "mm1_helpers"}
exec(compile(src[: src.index("# ---------------------------------------------------------------------------------------------- the stems")], "master_mix.py", "exec"), G)
load, L, hp, lp, board, send, db, limiter, pb, SR = (G[k] for k in ("load", "L", "hp", "lp", "board", "send", "db", "limiter", "pb", "SR"))
BED = os.environ.get("BED", "orig_counter"); VOC = os.environ.get("VOCAL", "smule"); A3 = f"{S}/arr3"
OUT = f"{S}/mix3_{BED.replace(':', '_')}"; os.makedirs(f"{OUT}/stereo", exist_ok=True)
v = load({"smule": f"{S}/vocal_smule.wav", "raw": f"{S}/sep/revive2_dereverb_noreverb.wav"}[VOC], mono=True)[:, 0]; n = len(v)
def fit(x): x = np.asarray(x, np.float32); x = x if x.ndim == 2 else np.stack([x, x], 1); return np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]
def pan(x, p, w=0.0):                                              # a mono-ish stem to a place (-1 left .. +1 right), w keeps some of its own width
    m = x.mean(1); a = (p + 1) * math.pi / 4; y = np.stack([m * math.cos(a), m * math.sin(a)], 1) * math.sqrt(2)
    return (y * (1 - w) + x * w).astype(np.float32)
# ---- the voice: high-pass, light EQ, split-band de-esser, gentle compression, room + hall + plate sends
from scipy.signal import butter, sosfilt
v = hp(v, 80.0, 2); v = v * db(-20.0 - L(v)); v = board(v[:, None], pb.PeakFilter(320, -1.5, 1.0), pb.PeakFilter(1700, -1.0, 3.0))[:, 0]
hb = sosfilt(butter(4, 5500, "high", fs=SR, output="sos"), v).astype(np.float32); lb = v - hb
e = np.sqrt(np.convolve(hb.astype(np.float64) ** 2, np.ones(240) / 240, "same")) + 1e-9; thr = np.percentile(e[e > 1e-5], 97) * db(-5)
gr = np.where(e > thr, (thr / e) ** 0.75, 1.0); a_, r_ = math.exp(-1 / 72.0), math.exp(-1 / 2400.0); g = np.empty_like(gr); s_ = 1.0
for i in range(len(gr)): c_ = a_ if gr[i] < s_ else r_; s_ = c_ * s_ + (1 - c_) * gr[i]; g[i] = s_
v = (lb + hb * g).astype(np.float32)
v = board(v[:, None], pb.Compressor(threshold_db=-24, ratio=3, attack_ms=8, release_ms=120), pb.PeakFilter(3000, 1.0, 0.9), pb.HighShelfFilter(10000, 1.0, 0.7))[:, 0]
voc = np.stack([v, v], 1) + send(v, "0.3s_Vocal Stage", 3, -20.0, lo=200, hi=9000) + send(v, "2.8s_Nice Vocal Hall", 40, -23.0, hi=7500) + send(v, "2.3s_Nice Plate", 22, -17.0)
# ---- the music
ORCH = {  # stem: (level LUFS before the bus, stereo place, own width kept, hall send dB)
    "pad": (-27.0, 0.0, 1.0, -9.0), "low": (-29.0, 0.35, 0.3, -10.0), "cello": (-26.0, 0.25, 0.2, -11.0), "descant": (-26.0, -0.35, 0.3, -9.0),
    "harp": (-30.0, -0.45, 0.4, -11.0), "pizz": (-28.0, 0.0, 0.8, -12.0), "timp": (-33.0, 0.0, 0.5, -10.0), "celesta": (-31.0, 0.4, 0.3, -9.0)}
parts = {}; dry = {}                                              # dry: the unpanned, unreverbed stems at the same level (for the 8D)
if BED in ("orig_counter", "new_orch"):
    lift = 0.0 if BED == "orig_counter" else 3.0                   # with no original piano the strings carry more
    for k, (lv, p, w, hs) in ORCH.items():
        x = fit(load(f"{A3}/{k}.wav"))
        if np.abs(x).max() < 1e-6: continue
        x = hp(x, 40 if k in ("low", "timp") else 90); x0 = x * db(lv + lift - L(x)); x = pan(x, p, w); x = x * db(lv + lift - L(x)); parts[k] = x + send(x, "03.6s Grand Hall Three", 25, hs, lo=180, hi=7000); dry[k] = x0
    if BED == "orig_counter": base = fit(load(f"{S}/sep/revive2_other.wav")); base = base * db(-18.0 - L(base))
    else:
        base = fit(load(f"{A3}/piano.wav")); base = board(base, pb.HighpassFilter(45), pb.PeakFilter(250, -1.5, 0.9), pb.HighShelfFilter(9000, 1.0, 0.7))
        base = base * db(-19.0 - L(base)); dry["base"] = base; base = base + send(base, "2.3s_Nice Plate", 12, -16.0, lo=200, hi=8000) + send(base, "03.6s Grand Hall Three", 20, -14.0, lo=200, hi=7000)
else:
    nm = BED.split(":", 1)[1]; base = fit(load(f"{S}/rearr/{nm}_inst.wav")); base = base * db(-18.0 - L(base))
parts["base"] = base; dry.setdefault("base", base)
mus = sum(parts.values()); g_ = -18.0 - L(mus); mus = mus * db(g_); parts = {k: x * db(g_) for k, x in parts.items()}; dry = {k: x * db(g_) for k, x in dry.items()}; voc = voc * db(-16.0 - L(voc)); print("music %.1f LUFS, voice over music %+.1f LU" % (L(mus), L(voc) - L(mus)), flush=True)
mix = board(voc + mus, pb.Compressor(threshold_db=-16, ratio=1.6, attack_ms=40, release_ms=300))
gm = -14.0 - L(mix)
for _ in range(3): y, grd = limiter(mix * db(gm), -1.0); gm += -14.0 - L(y)
y, grd = limiter(mix * db(gm), -1.0)
sf.write(f"{OUT}/stereo/song.wav", y, SR, subtype="PCM_24")
sf.write(f"{OUT}/stereo/stem_vocal.wav", voc * db(gm), SR, subtype="FLOAT")
for k, x in parts.items(): sf.write(f"{OUT}/stereo/stem_{k}.wav", x * db(gm), SR, subtype="FLOAT")
print("%s: %.2f LUFS, peak %.2f dBFS" % (BED, L(y), 20 * np.log10(np.abs(y).max())), flush=True)
if os.environ.get("BIN", "0") == "1":                                # 8D: every part at its own place, the voice orbiting (orbit_path.vocal_path)
    sys.path.insert(0, f"{R}/audio/v8"); from eng import Mix; from orbit_path import vocal_path
    FORM = json.load(open(f"{S}/arr/plan.json"))["form"]; vpath, turns = vocal_path(FORM, n / SR)
    M = Mix(n / SR + 2.0); M.room("hall", -1.0, n / SR + 2, "Opulent Ballroom", wet=-11.0, hp=120.0, pre=0.02, lp=8000.0)
    M.add(v * db(gm + (-16.0 - L(voc))), 0.0, stem="DX", az=vpath, dist=1.2, el=3.0, rv=-18.0, room="hall", name="vocal")
    PLACE = {"base": ("bed", 0.0, 40.0, -4.0, -20.0), "pad": ("bed", 0.0, 80.0, 8.0, -12.0), "pizz": ("bed", 0.0, 60.0, 2.0, -14.0),
             "low": ("pt", 50.0, 2.6, -6.0, -14.0), "cello": ("pt", 35.0, 1.8, 0.0, -15.0), "descant": ("pt", -45.0, 2.4, 14.0, -11.0),
             "harp": ("pt", -100.0, 2.2, 5.0, -13.0), "timp": ("pt", 180.0, 3.5, -5.0, -12.0), "celesta": ("pt", 70.0, 2.0, 40.0, -10.0)}
    for k, x in dry.items():
        kind, az_, wd, el_, rv_ = PLACE[k]; x = x * db(gm)
        if kind == "bed": M.add(x, 0.0, stem="MX", az=az_, width=wd, el=el_, rv=rv_, room="hall", name=k)
        else: M.add(x.mean(1) * math.sqrt(2), 0.0, stem="FX" if k in ("descant", "harp", "celesta", "timp") else "MX", az=az_, dist=wd, el=el_, rv=rv_, room="hall", name=k)
    o = M.render("bin", stems=("DX", "MX", "FX")); yb = sum(o.values())[:n]; gb = -14.0 - L(yb)
    for _ in range(3): yb2, _g = limiter(yb * db(gb), -1.0); gb += -14.0 - L(yb2)
    os.makedirs(f"{OUT}/bin", exist_ok=True); sf.write(f"{OUT}/bin/song.wav", yb2, SR, subtype="PCM_24"); print("8D %s: %.2f LUFS, voice %.1f turns" % (BED, L(yb2), turns), flush=True)
