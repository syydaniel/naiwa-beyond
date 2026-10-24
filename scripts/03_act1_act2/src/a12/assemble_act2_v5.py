"""Act 2 rough cut from the raw renders (the film look is applied later in DaVinci): 6a leaving home -> 7 cockpit +
empty shots -> 8a smallness -> 9 passage (exterior, cockpit, inserts) -> 9f hard stop -> 9g/9h crack -> 10b Gargantua
-> 10c-e -> a white flash (the light of the disc edge) that Act 3 opens out of. Clip choices:
 - 6a leaving home runs 6 s (its last seconds are only a fading dot); the photo close-up 7b runs 2.2 s, long enough
   to register (the photo comes back in Act 3 F1/F4);
 - right after Lian's line, the 2 s nav-screen insert (frames/v5/A2/ui_traj from src/a12/insert_traj.py: route ->
   anomaly -> TARGET moon, H2O signal);
 - 7x5 (seed insert) uses its smooth first camera state 1326-1348 (it jumps to a second state at 1349);
 - 7d (the eye) comes from 1361_CAM_7d_fix2: rebuilt from its good frames (src/a12/fix_act2_7d.py), with half-lid
   in-betweens for the blink (src/a12/fix_act2_7d_blink.py);
 - 9d starts at 1743 (1741-1742 are two violent shake frames right after the cut that read as a glitch).
Clips whose frames are missing are skipped (printed). Sound: score from story time, Lian L05, cabin hum, passage roar
and impacts, the stop's silence, glass crack, droplets, the silence of scene 10 (only a low tone). Lian's line is
burned in as a subtitle. Computer version only. -> ACT2_OUT (default previews/奶蛙彼岸_第二幕_粗剪v5.mp4)."""
import os, json, subprocess, shutil
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly, butter, sosfilt, fftconvolve
R = "~/Movies/NAIWA_BEYOND"; A2 = f"{R}/frames/v4/A2"; FIN = f"{R}/frames/v4/FIN"
FPS, SR = 24, 48000
EDL = [  # (folder, first frame, last frame, sound tag)
    ("961_CAM_6a_leave", 961, 1104, "leave"),
    ("1201_CAM_7a", 1201, 1256, "cabin"), ("1257_CAM_7b", 1257, 1308, "cabin"), ("1297_CAM_7c", 1297, 1334, "lian"),
    ("../../v5/A2/ui_traj", 1, 48, "cabin"), ("1288_CAM_7x1_pov", 1330, 1352, "cabin"), ("1326_CAM_7x5_seed", 1326, 1348, "seed"),
    ("../../v5/A2/1361_CAM_7d_fix2", 1361, 1400, "cabin"), ("1318_CAM_7x3_ice", 1360, 1382, "cabin"), ("1330_CAM_7x4_brass", 1372, 1396, "cabin"),
    ("1401_CAM_7e", 1401, 1440, "click"),
    ("1441_AP_Cam", 1441, 1640, "space"),
    ("tunnel2/CAM_9a3", 1601, 1660, "roar"), ("tunnel2/CAM_9b", 1606, 1640, "impact"), ("1736_CAM_9d", 1743, 1793, "roar_in"),
    ("1736_CAM_9c", 1760, 1810, "roar_in"), ("tunnel2/CAM_9a1", 1690, 1740, "roar"), ("1744_CAM_9i1", 1750, 1780, "rattle"),
    ("1750_CAM_9i3", 1770, 1800, "rattle"), ("1736_CAM_9d", 1800, 1830, "roar_in"), ("1760_CAM_9e", 1790, 1830, "roar_in"),
    ("1780_CAM_9i2", 1800, 1830, "rattle"), ("tunnel2/CAM_9a2", 1730, 1790, "roar"), ("1736_CAM_9c", 1830, 1865, "roar_in"),
    ("1721_CAM_9f", 1724, 1760, "stop"),
    ("1852_CAM_9g1", 1858, 1872, "jolt"), ("1868_CAM_9g2", 1870, 1890, "crack"), ("1898_CAM_9g3", 1904, 1938, "drops"),
    ("1912_CAM_9h1", 1916, 1960, "drops"), ("1952_CAM_9h2", 1960, 2010, "drops"),
    ("1833_CAM_10b", 1840, 1960, "silence"),
    ("2026_CAM_10c", 2026, 2100, "silence"), ("2096_CAM_10d", 2100, 2150, "silence"), ("2150_CAM_10e", 2160, 2220, "silence"),
    ("../../v5/A2/flash", 1, 20, "flash"),          # = 10e 2221-2240 burning out (the action runs on)
]
from PIL import Image                                               # the flash: the last 10e frames burn out to white
_FL = f"{R}/frames/v5/A2/flash"; os.makedirs(_FL, exist_ok=True)
for _i in range(20):
    _src = Image.open(f"{A2}/2150_CAM_10e/f_{2221 + _i:04d}.png").convert("RGB")
    _k = min(1.0, ((_i + 1) / 12.0) ** 1.6)
    Image.blend(_src, Image.new("RGB", _src.size, (255, 251, 244)), _k).save(f"{_FL}/f_{_i + 1:04d}.png")
tmp = os.environ.get('ACT2_EDIT_DIR', f'{R}/work/a12/act2_seq'); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
k = 0; segs = []
for d, a, b, tag in EDL:
    src_d = f"{A2}/{d}"                                            # raw renders (not the film-finished copies in frames/v4/FIN)
    fr = [f"{src_d}/f_{f:04d}.png" for f in range(a, b + 1)]
    fr = [p for p in fr if os.path.exists(p) and os.path.getsize(p) > 0]
    if len(fr) < (b - a + 1) * 0.9:
        print("skip", d, len(fr), "of", b - a + 1); continue
    segs.append((k, len(fr), tag))
    for p in fr:
        os.symlink(p, f"{tmp}/s_{k:05d}.png"); k += 1
NF = k; T = NF / FPS; N = int(T * SR) + SR
print("frames", NF, "seconds", round(T, 1))
rng = np.random.default_rng(12)
bp = lambda x, lo, hi, o=4: sosfilt(butter(o, [lo, hi], btype='band', fs=SR, output='sos'), x).astype(np.float32)
lp = lambda x, hi, o=4: sosfilt(butter(o, hi, btype='low', fs=SR, output='sos'), x).astype(np.float32)
t = np.arange(N) / SR
sr_m, sc = wavfile.read(f"{R}/music/score_v1.wav"); sc = sc.astype(np.float32)   # the score file is FLOAT32: divide by 32768
sc = sc / 32768 if np.abs(sc).max() > 2 else sc        # only for integer PCM (a float file divided again sits at -90 dB)
s0 = int(961 / FPS * SR); mus = sc[s0:s0 + N]
if len(mus) < N: mus = np.pad(mus, ((0, N - len(mus)), (0, 0)))
gain = np.ones(N, np.float32); fx = np.zeros(N, np.float32)
def put(x, i, g):
    fx[i:i + len(x)] += x[:N - i] * g
for (k0, n, tag) in segs:
    i0, i1 = int(k0 / FPS * SR), int((k0 + n) / FPS * SR); L_ = i1 - i0
    if tag in ("cabin", "lian", "seed", "click"):
        tt = np.arange(L_) / SR
        fx[i0:i1] += (np.sin(2 * np.pi * 46 * tt) * 0.012 + lp(rng.standard_normal(L_).astype(np.float32), 140) * 0.25).astype(np.float32)
    if tag in ("roar", "roar_in", "impact", "rattle"):
        ro = lp(rng.standard_normal(L_).astype(np.float32), 75) * (2.2 if tag == "roar" else 1.4) + bp(rng.standard_normal(L_).astype(np.float32), 150, 900) * 0.25
        if tag == "roar_in": ro = lp(ro, 400)
        fx[i0:i1] += ro
        if tag in ("impact", "roar"):
            for ts in np.sort(rng.uniform(0, L_ / SR, int(L_ / SR * 4))):
                j = i0 + int(ts * SR); m = int(0.1 * SR)
                put(bp(rng.standard_normal(m).astype(np.float32), 1800, 8000) * np.exp(-np.arange(m) / SR * 45), j, rng.uniform(0.2, 0.5))
        if tag == "rattle":
            r_ = bp(rng.standard_normal(L_).astype(np.float32), 2500, 7000) * (rng.random(L_) < 0.02) * 6.0
            fx[i0:i1] += fftconvolve(r_, np.exp(-np.arange(int(0.01 * SR)) / SR * 400))[:L_].astype(np.float32) * 0.3
    if tag == "stop":
        m = int(0.6 * SR); put(lp(rng.standard_normal(m).astype(np.float32), 80) * np.exp(-np.arange(m) / SR * 5) * 2.5, i0 + int(0.6 * SR), 1.0)
        gain[i0 + int(0.62 * SR):i1] *= 0.15                          # the music drops away: silence after the stop
    if tag == "jolt":
        m = int(0.4 * SR); put(lp(rng.standard_normal(m).astype(np.float32), 120) * np.exp(-np.arange(m) / SR * 8) * 1.5, i0, 1.0)
    if tag == "crack":
        m = int(0.5 * SR); put(bp(rng.standard_normal(m).astype(np.float32), 2500, 11000) * np.exp(-np.arange(m) / SR * 12), i0 + int(0.15 * SR), 0.6)
    if tag == "drops":
        for ts in rng.uniform(0, L_ / SR, int(L_ / SR * 2)):
            m = int(0.3 * SR); tt = np.arange(m) / SR
            put((np.sin(2 * np.pi * rng.uniform(1800, 3200) * tt) * np.exp(-tt * 18)).astype(np.float32), i0 + int(ts * SR), 0.015)
    if tag == "silence":
        gain[i0:i1] *= 0.35
        tt = np.arange(L_) / SR; fx[i0:i1] += (np.sin(2 * np.pi * 38 * tt) * 0.02).astype(np.float32)
    if tag == "click":
        m = int(0.03 * SR); put(bp(rng.standard_normal(m).astype(np.float32), 2000, 9000) * np.exp(-np.arange(m) / SR * 250), i0 + int(1.05 * SR), 0.3)
    if tag == "flash":                                             # a rising air swell into the white, then nothing
        sw = bp(rng.standard_normal(L_).astype(np.float32), 400, 6000) * (np.arange(L_) / L_) ** 2 * 0.5
        fx[i0:i1] += sw; gain[i0:i1] *= np.linspace(0.35, 0.05, L_).astype(np.float32)
    if tag == "leave":
        fx[i0:i1] += lp(rng.standard_normal(L_).astype(np.float32), 120) * np.clip(1 - np.arange(L_) / SR / 4, 0, 1) ** 2 * 0.4
gain = np.convolve(gain, np.ones(4800) / 4800, mode='same').astype(np.float32)
C = json.load(open(f"{R}/vo/choice.json"))
sr_v, v = wavfile.read(C["L05"]["file"]); v = v.astype(np.float32); v = v / (np.abs(v).max() + 1e-9)
if v.ndim > 1: v = v.mean(1)
v = resample_poly(v, SR, sr_v).astype(np.float32); v = bp(v, 250, 5500); v = v / (np.sqrt(np.mean(v ** 2)) + 1e-9) * 0.085
vo = np.zeros(N, np.float32)
for (k0, n, tag) in segs:
    if tag == "lian":
        i = int((k0 / FPS + 0.55) * SR); vo[i:i + len(v)] += v[:N - i]; break
from scipy.ndimage import uniform_filter1d
duck = 1 - 0.5 * np.clip(uniform_filter1d(np.abs(vo), int(0.3 * SR)) / 0.03, 0, 1)    # the score ducks under Lian (as Act 1)
mix = mus * 0.55 * (gain * duck)[:, None] + (fx + vo)[:, None] * 0.6
mix = mix[:int(T * SR)]; mix = mix / (np.abs(mix).max() + 1e-9) * 0.89
mix_path=os.environ.get('ACT2_MIX', f'{R}/work/a12/act2_mix_v5.wav');os.makedirs(os.path.dirname(mix_path),exist_ok=True)
wavfile.write(mix_path, SR, (mix * 32767).astype(np.int16))
_mn = mix_path.replace(".wav", "_ln.wav")                                # loudness like Act 1's mix (-16 LUFS): peak-normalised alone,
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mix_path, "-af", "loudnorm=I=-16:TP=-1.5:LRA=14", "-ar", "48000", _mn], check=True)
mix_path = _mn                                                           # the passage roar sets the peak and the rest sits ~9 dB low
out = os.environ.get('ACT2_OUT', f"{R}/previews/奶蛙彼岸_第二幕_粗剪v5.mp4")
# Lian's line burned in like her lines in Act 3 (full_cut.py: Hiragino 30, cyan, dark outline).
# Composited into the PNG frames themselves: an ffmpeg overlay loses its timing at every clip boundary here (the clips
# come from different render pipelines, the filter graph re-initialises) and duplicates / drops frames.
from PIL import ImageDraw, ImageFont
t_l = None
for (k0, n, tag) in segs:
    if tag == "lian":
        t_l = k0 / FPS + 0.55; break
if t_l is not None:
    FS = ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", 30); txt = C["L05"]["text"]
    sub = Image.new("RGBA", (1920, 804), (0, 0, 0, 0)); dr = ImageDraw.Draw(sub)
    x = (1920 - dr.textlength(txt, font=FS)) / 2; y = 804 - 84
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)):
        dr.text((x + dx, y + dy), txt, font=FS, fill=(0, 0, 0, 170))
    dr.text((x, y), txt, font=FS, fill=(150, 225, 232, 255))
    t1 = t_l + len(v) / SR + 0.7; nsub = 0
    for idx in range(int(t_l * FPS), int(t1 * FPS) + 1):
        fp = f"{tmp}/s_{idx:05d}.png"
        if not os.path.lexists(fp):
            continue
        im = Image.open(fp).convert("RGBA"); im = Image.alpha_composite(im.resize((1920, 804)) if im.size != (1920, 804) else im, sub).convert("RGB")
        os.unlink(fp); im.save(fp); nsub += 1                    # the symlink is replaced by a new file (sources untouched)
    print("L05 subtitle", round(t_l, 2), "-", round(t1, 2), nsub, "frames")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/s_%05d.png", "-i", mix_path,
                "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", out], check=True)
print(out, round(T, 1), "s", round(os.path.getsize(out) / 1e6, 1), "MB")
