"""《留灯》: the master mix of the ending song, in stereo and as an 8D headphone version; the functions before "the stems" are
also used by master_mix3.py and voices_song.py (they execute that part of this file).
Inputs (music/v8/song3): a vocal stem (VOCAL env: svc / smule / raw), sep/revive2_other.wav (the take's own backing, its piano),
optional midi/piano_sw.mid (re-played on the Salamander grand where it matches the take bar by bar), and a strings pad laid on the
take's own chords (Sonatina strings, chords from the backing's chroma on its beat grid).
Mix (stereo): vocal: HP 85 -> subtractive EQ -> split-band de-esser -> fast comp (4:1, 3 dB) -> slow comp (2:1, 2 dB) -> soft tape saturation ->
presence / air -> phrase rider (+-2 dB toward a constant level) -> sends: plate 2.3 s (25 ms), vocal hall 2.8 s (45 ms), quarter-note echo;
piano: low-mid cut, gentle comp, hall; strings: HP, hall, ducked 2 dB in 1-4 kHz while the voice sings; bus: glue 2:1 slow, tilt, look-ahead
limiter -1 dBTP, -14 LUFS.  8D (bin): the same stems as objects round the head through eng.py (Apple HRTF): voice in front, close; piano a wide
pair in front, a little low; strings a pair round the sides and above with a rear copy; the halls decoded to twelve directions; in the last
chorus the strings turn slowly round the head once.
  tools_venv/audio/bin/python music/v8/song3/master_mix.py  ->  music/v8/song3/out/{stereo,bin}/song.wav + stems"""
import os, sys, subprocess, json, math
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
import pedalboard as pb, pyloudnorm as pyln
R = "~/Movies/NAIWA_BEYOND"; S = f"{R}/music/v8/song3"; SR = 48000; IRDIR = "/Library/Audio/Impulse Responses/Apple"
sys.path.insert(0, f"{R}/audio/v8"); sys.path.insert(0, f"{R}/music/v8")
from snd import limiter
mt = pyln.Meter(SR); db = lambda v: 10 ** (v / 20.0)
VOC = os.environ.get("VOCAL", "svc"); OUT = os.environ.get("OUT", f"{S}/out_{VOC}")


def load(f, mono=False):
    x, sr = sf.read(f, dtype="float32", always_2d=True)
    if sr != SR:
        g = math.gcd(SR, sr); x = resample_poly(x, SR // g, sr // g, axis=0).astype(np.float32)
    return x.mean(1, keepdims=True) if mono else (np.repeat(x, 2, 1) if x.shape[1] == 1 else x[:, :2])


def L(x): x = np.asarray(x, np.float64); return mt.integrated_loudness(x if x.ndim == 2 and x.shape[1] == 2 else np.repeat(x.reshape(-1, 1), 2, 1))
def hp(x, f, o=2): return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x, axis=0).astype(np.float32)
def lp(x, f, o=2): return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x, axis=0).astype(np.float32)
def bp(x, a, b, o=2): return sosfilt(butter(o, [a, b], "band", fs=SR, output="sos"), x, axis=0).astype(np.float32)
def board(x, *fx): return pb.Pedalboard(list(fx))(np.ascontiguousarray(x.T), SR).T.astype(np.float32)


def ir(name):
    hit = next(os.path.join(dp, f) for dp, dn, fn in os.walk(IRDIR) for f in fn if f.endswith(".SDIR") and name.lower() in f.lower())
    ch = int(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=channels", "-of", "csv=p=0", hit], capture_output=True, text=True).stdout.strip())
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", hit, "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, ch).copy()
    x = np.stack([x[:, 0] + 0.7 * x[:, 2], x[:, 0] - 0.7 * x[:, 2]], 1) if ch == 4 else (np.repeat(x, 2, 1) if ch == 1 else x[:, :2])
    i0 = max(0, int(np.argmax(np.abs(x).max(1) > 0.05 * np.abs(x).max())) - 24); x = x[i0:]; return x / (np.sqrt((x ** 2).sum() / 2) + 1e-9)


def send(x, name, pre_ms, g, lo=150.0, hi=9000.0):
    h = ir(name); m = x.mean(1) if x.ndim == 2 else x; y = np.stack([fftconvolve(m, h[:, k])[: len(m)] for k in (0, 1)], 1).astype(np.float32)
    d = int(pre_ms / 1000 * SR); y = np.concatenate([np.zeros((d, 2), np.float32), y[:-d]]) if d else y; return bp(y, lo, hi) * db(g)


def envf(x, win):
    e = np.sqrt(np.convolve(x.astype(np.float64) ** 2, np.ones(win) / win, "same")) + 1e-9; return e


# ---------------------------------------------------------------------------------------------- the stems
VF = {"svc": f"{S}/svc/" + (sorted(os.listdir(f"{S}/svc")) + [""])[0] if os.path.isdir(f"{S}/svc") else "", "smule": f"{S}/vocal_smule.wav",
      "raw": f"{S}/sep/revive2_dereverb_noreverb.wav", "svc_smule": f"{S}/vocal_svc_smule.wav"}[VOC]
v = load(VF, mono=True)[:, 0]; bk = load(f"{S}/sep/revive2_other.wav"); n = min(len(v), len(bk)); v, bk = v[:n], bk[:n]
print("vocal", VOC, os.path.basename(VF), "%.1f s" % (n / SR), flush=True)
piano = bk.copy()
if os.environ.get("BACKING") == "arr":                                       # the new arrangement (arrange.py): Salamander piano + Sonatina strings
    piano = load(f"{S}/arr/piano.wav")[:n]; piano = np.pad(piano, ((0, max(0, n - len(piano))), (0, 0))); print("backing: the new arrangement", flush=True)
elif os.path.exists(f"{S}/piano_layer.wav"):                                     # (made by piano_layer.py: Salamander where it matches the take)
    pl = load(f"{S}/piano_layer.wav")[:n]; piano = pl; print("piano: re-played layer", flush=True)
strings = (load(f"{S}/arr/strings.wav")[:n] if os.environ.get("BACKING") == "arr" else (load(f"{S}/strings_pad.wav")[:n] if os.path.exists(f"{S}/strings_pad.wav") else np.zeros((n, 2), np.float32)))
strings = np.pad(strings, ((0, max(0, n - len(strings))), (0, 0)))[:n]
lyr = json.load(open(f"{R}/music/v8/lyric/align7/432df34a.json")); lines = lyr.get("lines") or lyr

# ---------------------------------------------------------------------------------------------- the voice
def deartefact(x):
    """the remaining "electronic" grain of an AI voice: (1) 4.5-11 kHz: the frame-to-frame jitter of the
    spectrum (the warble / metallic shimmer) is smoothed over 3 frames (half strength); (2) the top above 11 kHz (codec fizz) is replaced
    by fresh air made from the voice's own 3-7 kHz harmonics through a soft exciter"""
    from scipy.signal import stft, istft
    from scipy.ndimage import uniform_filter1d
    f, t, Z = stft(x, SR, nperseg=2048, noverlap=1536); M = np.abs(Z); P = np.angle(Z)
    band = (f >= 4500) & (f < 11000); Ms = uniform_filter1d(M[band], size=3, axis=1); M[band] = 0.5 * M[band] + 0.5 * Ms
    _, y = istft(M * np.exp(1j * P), SR, nperseg=2048, noverlap=1536); y = y[: len(x)].astype(np.float32)
    if len(y) < len(x): y = np.concatenate([y, np.zeros(len(x) - len(y), np.float32)])
    body = lp(y, 11000.0, 4); ex = bp(y, 3000.0, 7000.0); ex = np.tanh(ex * 6.0) / 6.0; air = hp(ex, 9500.0, 4) * db(-6.0)
    return (body + air).astype(np.float32)


def adt(x, cents=6.0, ms=18.0):
    """a second, slightly moving copy (automatic double tracking): -> (left, right) to add at -14 dB"""
    t = np.arange(len(x)) / SR; out = []
    for ph, sg in ((0.0, 1.0), (1.7, -1.0)):
        d = (ms / 1000.0 + 0.0015 * np.sin(2 * np.pi * 0.21 * t + ph)) * SR; d += sg * cents / 1200.0 * np.log(2) * 0   # (the pitch wobble comes from the moving delay)
        pos = np.arange(len(x)) - d; pos = np.clip(pos, 0, len(x) - 2); j = pos.astype(np.int64); fr = (pos - j).astype(np.float32)
        out.append((x[j] * (1 - fr) + x[j + 1] * fr).astype(np.float32))
    return out


v = hp(v, 85.0, 2); v = deartefact(v) if os.environ.get("DEART", "1") == "1" else v; v = v * db(-20.0 - L(v))
v = board(v[:, None], pb.PeakFilter(300, -2.5, 0.9), pb.PeakFilter(560, -1.5, 1.4), pb.PeakFilter(1650, -1.5, 4.0))[:, 0]
hb = sosfilt(butter(4, 5200, "high", fs=SR, output="sos"), v).astype(np.float32); lb = v - hb; e = envf(hb, int(0.005 * SR)); thr = np.percentile(e[e > 1e-5], 97) * db(-6)
gr = np.where(e > thr, (thr / e) ** (1 - 1 / 5.0), 1.0); a, r = math.exp(-1 / (0.0015 * SR)), math.exp(-1 / (0.05 * SR)); g = np.empty_like(gr); s = 1.0
for i in range(len(gr)): c = a if gr[i] < s else r; s = c * s + (1 - c) * gr[i]; g[i] = s
v = (lb + hb * g).astype(np.float32)
v = board(v[:, None], pb.Compressor(threshold_db=-22, ratio=4, attack_ms=3, release_ms=60), pb.Compressor(threshold_db=-26, ratio=2, attack_ms=25, release_ms=300))[:, 0]
v = (np.tanh(v * 2.2) / 2.2 * 0.18 + v * 0.82).astype(np.float32)               # a little tape: odd harmonics on the peaks only
v = board(v[:, None], pb.PeakFilter(2900, 1.8, 0.9), pb.HighShelfFilter(11000, 1.5, 0.7))[:, 0]
# phrase rider: each sung line toward the same short-term level (+-2 dB), smoothed so it never pumps
ride = np.ones(n, np.float32); act = []
for ln in lines:
    if ln.get("start") is None: continue
    a0, a1 = int(ln["start"] * SR), int((ln["end"] or ln["start"] + 2) * SR); seg = v[a0:a1]
    if len(seg) > SR // 4: act.append((a0, a1, 20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9)))
if act:
    ref = np.median([x[2] for x in act])
    for a0, a1, lv in act: ride[a0:a1] = db(float(np.clip(ref - lv, -2, 2)))
    k = int(0.4 * SR); ride = np.convolve(ride, np.ones(k) / k, "same").astype(np.float32)
v = v * ride
vplate = send(v, "2.3s_Nice Plate", 25, -12.5); vhall = send(v, "2.8s_Nice Vocal Hall", 45, -18.0, hi=7500)
bpm = float(os.environ.get("BPM", "72")); q = int(60 / bpm * SR); e1 = bp(v, 400, 4500); echo = np.zeros((n, 2), np.float32)
for k, (gd, sd) in enumerate(((-24, (1, .55)), (-30, (.55, 1)))):
    d = q * (k + 1); echo[d:, 0] += e1[:-d] * db(gd) * sd[0]; echo[d:, 1] += e1[:-d] * db(gd) * sd[1]
voc_dry = np.stack([v, v], 1); dl, dr = adt(v); dbl = np.stack([dl * 0.9 + dr * 0.1, dr * 0.9 + dl * 0.1], 1) * db(-14.0)
room = send(v, "0.3s_Vocal Stage", 3, -17.0, lo=200, hi=9000)              # the small room around the microphone
voc = voc_dry + dbl + room + vplate + vhall + echo
# the night pond under the intro and the outro (the film's own ambience: crickets, water), very low
amb = np.zeros((n, 2), np.float32)
try:
    import snd; a_ = snd.S("Night Frogs and Crickets", 0.0, None, mono=False); a_ = np.tile(a_, (int(np.ceil(n / len(a_))) + 1, 1))[:n]; AF = True
except Exception as e_:
    print("ambience skipped:", e_); AF = None
if AF:
    w = np.zeros(n, np.float32); t_ = np.arange(n) / SR; v0 = next((ln["start"] for ln in lines if ln.get("start")), 6.0); v1 = (lines[-1].get("end") or n / SR - 10)
    w = np.clip(1 - (t_ - (v0 - 1.0)) / 2.0, 0, 1) + np.clip((t_ - v1) / 3.0, 0, 1); amb[: len(a_)] = a_ * w[: len(a_), None]

# ---------------------------------------------------------------------------------------------- piano, strings
piano = board(piano, pb.HighpassFilter(35), pb.PeakFilter(260, -2.0, 1.0), pb.PeakFilter(3500, -1.0, 1.2), pb.Compressor(threshold_db=-20, ratio=1.8, attack_ms=20, release_ms=200))
phall = send(piano, "03.6s Grand Hall Three", 20, -16.0, lo=180, hi=8000)
st = hp(strings, 110); shall = send(st, "03.6s Grand Hall Three", 30, -9.0, lo=200, hi=7000)
venv = np.convolve(np.abs(v), np.ones(int(0.05 * SR)) / int(0.05 * SR), "same"); duck = db(-2.0 * np.clip(venv / (np.percentile(venv, 90) + 1e-9), 0, 1)).astype(np.float32)
mid = bp(st, 1000, 4000); st = st - mid + mid * duck[:, None]

# ---------------------------------------------------------------------------------------------- balance, bus, master
voc *= db(-16.0 - L(voc)); pia = (piano + phall); pia *= db(-20.0 - L(pia)); strn = st + shall
strn *= db(((-23.5 if os.environ.get("BACKING") == "arr" else -27.0) - L(strn)) if np.abs(strn).max() > 1e-6 else 0)
ambm = amb * db((-34.0 - L(amb)) if np.abs(amb).max() > 1e-6 else 0)
mix = voc + pia + strn + ambm
mix = board(mix, pb.Compressor(threshold_db=-18, ratio=2, attack_ms=30, release_ms=250), pb.LowShelfFilter(120, 0.8, 0.7), pb.HighShelfFilter(9000, 0.6, 0.7))
gm = -14.0 - L(mix)
for _ in range(3):
    y, grd = limiter(mix * db(gm), -1.0); gm += -14.0 - L(y)
y, grd = limiter(mix * db(gm), -1.0)
os.makedirs(f"{OUT}/stereo", exist_ok=True); sf.write(f"{OUT}/stereo/song.wav", y, SR, subtype="PCM_24")
for k_, s_ in (("vocal", voc), ("piano", pia), ("strings", strn)): sf.write(f"{OUT}/stereo/stem_{k_}.wav", s_ * db(gm), SR, subtype="FLOAT")
print("stereo: %.2f LUFS, peak %.2f dBFS, limiter %.1f dB" % (L(y), 20 * np.log10(np.abs(y).max()), grd), flush=True)

# ---------------------------------------------------------------------------------------------- 8D (binaural, eng.py layout "bin")
if os.environ.get("BIN", "1") == "1":
    import eng
    from eng import Mix, orbit
    M = Mix(n / SR + 2.0); M.room("hall", -1.0, n / SR + 2, "Opulent Ballroom", wet=-6.5, hp=110.0, pre=0.02, lp=8500.0)
    M.add(v * db(gm), 0.0, stem="DX", az=0.0, dist=1.2, el=2.0, rv=-11.0, room="hall", name="vocal")
    M.add(piano * db(gm), 0.0, stem="MX", az=0.0, width=32.0, el=-6.0, rv=-14.0, room="hall", name="piano")
    fc = next((ln["start"] for ln in reversed(lines) if ln.get("start")), None)
    if np.abs(strings).max() > 1e-6:
        M.add(st * db(gm), 0.0, stem="FX", az=(orbit(fc - 2.0, n / SR - 4.0, az0=0.0, period=24.0, sense=1.0, el=18.0, dist=2.5, ramp=4.0) if fc else 0.0), width=75.0, el=18.0, rv=-8.0, room="hall", name="strings")
        M.add(np.ascontiguousarray(st[:, ::-1]) * db(gm - 4.0), 0.0, stem="FX", az=180.0, width=70.0, el=10.0, rv=None, name="strings (rear)")
    o = M.render("bin", stems=("DX", "MX", "FX")); yb = sum(o.values())[:n]
    yb = yb * db(-14.0 - L(yb)); yb2, grb = limiter(yb, -1.0); gb = 0
    for _ in range(2): yb2, grb = limiter(yb * db(gb), -1.0); gb += -14.0 - L(yb2)
    os.makedirs(f"{OUT}/bin", exist_ok=True); sf.write(f"{OUT}/bin/song.wav", yb2, SR, subtype="PCM_24")
    print("8D: %.2f LUFS, peak %.2f dBFS" % (L(yb2), 20 * np.log10(np.abs(yb2).max())), flush=True)
