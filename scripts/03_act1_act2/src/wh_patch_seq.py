"""The cockpit wormhole, alive: per frame, re-trace a 1400 x 1400 px window of the 16k cockpit sky (tex/sky_cockpit_wh,
same pixel grid) around the throat. The ship closes in (LC 9.6 -> 8.6 throat radii over 1189-1452: it grows ~10 %), the
far side (tex/far_seq, Gargantua's disk turning) flows, and the far image swirls slowly about the throat axis.
2x2 supersampled, bilinear lookups (no shimmer on the moving texture). The world/eye shaders overlay this window on the
static sky with a feathered edge (cockpit_space.py, eye_wormhole.py).
-> tex/wh_patch/p_####.npy (then src/npy2exr_batch.py -> p_####.exr). env F0 F1 STEP_SKIP."""
import os, math, numpy as np
R_ = "~/Movies/NAIWA_BEYOND"
E = os.environ.get
F0, F1 = int(E("F0", "1189")), int(E("F1", "1452"))
WF, HF = 16384, 8192
P = 1400; X0, Y0 = 4096 - P // 2, 4232 - P // 2           # the window (pixel grid of the full equirect)
SS = 2
AZ, ELEV = math.radians(180.0), math.radians(3.0)
FAR_GAIN = 16.0                                  # brighter far side: the galaxy and the disk ring glow through the throat
OUTD = f"{R_}/tex/wh_patch"; os.makedirs(OUTD, exist_ok=True)
near_sky = np.load(f"{R_}/tex/sky_home_mw.npy", mmap_mode="r")          # stars + the galaxy band (sky_milkyway.py)


def swept_table(LC):
    rc = math.sqrt(1 + LC * LC); NA = 4000
    a_crit = math.asin(1.0 / rc); s_ = np.linspace(-1, 1, NA)
    AL = np.concatenate([a_crit * (1 - (1 - (s_[s_ < 0] + 1)) ** 3), a_crit + (math.pi - a_crit) * (s_[s_ >= 0]) ** 3]); AL[0] = 1e-6
    B = rc * np.sin(AL); out = np.zeros_like(B); thr = B < 1.0
    s = np.linspace(-12.0, math.asinh(LC), 6000); ds = s[1] - s[0]; r2 = np.cosh(s) ** 2; ch = np.cosh(s)
    for i in np.where(thr)[0]:
        bb = B[i]; f = bb / r2 / np.sqrt(np.maximum(1 - bb * bb / r2, 1e-12)) * ch; out[i] = np.trapezoid(f, dx=ds)
    u = np.linspace(1e-5, 30.0, 12000)
    for i in np.where(~thr)[0]:
        bb = B[i]
        if bb > rc:
            continue
        lt = math.sqrt(max(bb * bb - 1, 0.0)); l = lt + u * u; r2_ = 1 + l * l
        f = bb / r2_ / np.sqrt(np.maximum(1 - bb * bb / r2_, 1e-14)) * 2 * u
        m = l >= LC
        out[i] = 2 * np.trapezoid(f, u) - (np.trapezoid(f[m], u[m]) if m.sum() > 2 else 0.0)
    out = np.where(AL > math.pi / 2, 0.0, out)
    return AL, out, thr


def bilinear(img, Dd, gain=1.0):
    SH_, SW_ = img.shape[:2]
    lon = np.arctan2(Dd[..., 1], -Dd[..., 0]); lat = np.arcsin(np.clip(Dd[..., 2], -1, 1))
    x = (lon + np.pi) / (2 * np.pi) * SW_ - 0.5; y = (np.pi / 2 - lat) / np.pi * SH_ - 0.5
    x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64); fx = (x - x0)[..., None]; fy = (y - y0)[..., None]
    x0 %= SW_; x1 = (x0 + 1) % SW_; y0c = np.clip(y0, 0, SH_ - 1); y1c = np.clip(y0 + 1, 0, SH_ - 1)
    # gather only the rows we need from a memory-mapped image
    ys = np.unique(np.concatenate([y0c.ravel(), y1c.ravel()]))
    rows = np.asarray(img[ys]).astype(np.float32)[..., :3]; idx = np.searchsorted(ys, y0c); idx1 = np.searchsorted(ys, y1c)
    a = rows[idx, x0]; b = rows[idx, x1]; c = rows[idx1, x0]; d = rows[idx1, x1]
    return ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy) * gain


# the window's rays (identical pixel centres to the full equirect, then 2x2 sub-samples)
xs = X0 + (np.arange(P * SS) + 0.5) / SS; ys_ = Y0 + (np.arange(P * SS) + 0.5) / SS
LON = xs / WF * 2 * np.pi - np.pi; LAT = np.pi / 2 - ys_ / HF * np.pi
LON, LAT = np.meshgrid(LON, LAT)
D = np.dstack([-np.cos(LAT) * np.cos(LON), np.cos(LAT) * np.sin(LON), np.sin(LAT)])
Oh = np.array([math.cos(ELEV) * math.sin(AZ), -math.cos(ELEV) * math.cos(AZ), math.sin(ELEV)])
A = np.arccos(np.clip(-(D @ Oh), -1, 1))
perp = D - (D @ Oh)[..., None] * Oh[None, None]; pn = np.linalg.norm(perp, axis=-1, keepdims=True)
e2 = np.where(pn > 1e-9, perp / np.maximum(pn, 1e-12), np.array([0, 0, 1.0]))


def rot_about(v, k, ang):                         # Rodrigues, k unit
    c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(k, v) * s + k * (v @ k)[..., None] * (1 - c)


for f in range(F0, F1 + 1):
    out = f"{OUTD}/p_{f:04d}.npy"; farp = f"{R_}/tex/far_seq/fbh_{f:04d}.npy"
    if os.path.exists(out) or not os.path.exists(farp):
        continue
    t = (f - F0) / max(1, F1 - F0); LC = 9.6 - 1.0 * t
    AL, PHI, THR = swept_table(LC); NA = len(AL)
    ai = np.interp(A, AL, np.arange(NA, dtype=np.float64))
    phi = np.interp(ai, np.arange(NA), PHI); thr = THR[np.clip(np.round(ai).astype(int), 0, NA - 1)] & (A < math.pi / 2)
    Dsky = np.cos(phi)[..., None] * Oh[None, None] + np.sin(phi)[..., None] * e2
    Dsky = np.where((A >= math.pi / 2)[..., None], D, Dsky)
    Dfar = rot_about(Dsky, Oh, math.radians(0.12 * (f - 1201)))     # the far image swirls slowly about the throat axis
    img = np.where(thr[..., None], bilinear(np.load(farp, mmap_mode='r'), Dfar, FAR_GAIN), bilinear(near_sky, Dsky))
    img = img.reshape(P, SS, P, SS, 3).mean(axis=(1, 3))
    np.save(out, img.astype(np.float16))
    print("patch", f, "LC", round(LC, 3), "through", round(float(thr.mean()), 4), flush=True)
print("wh_patch_seq done")
