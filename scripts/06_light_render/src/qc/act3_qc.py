"""Act 3 render QC: dark specks, sampling noise and flicker. Luma = Rec.709 weights on the 8-bit display values (0..1).
  specks: dark specks = a pixel < 0.10 whose 7x7 median > 0.30 (8-spp renders show 27-30 of them per frame),
          soft specks = a pixel more than 0.12 AND 40 % below its 7x7 median, in clusters of <= 6 px
  python3 src/qc/act3_qc.py frames <dir>                 every frame: specks, soft specks, mean luma, temporal jitter (how much each
                                                         frame departs from the average of its neighbours: flicker / boiling)
  python3 src/qc/act3_qc.py seed <a.png> <b.png>         same frame, two sampling seeds: residual noise sigma, specks that are in one
                                                         image and not in the other (= sampling noise, must be 0)
  python3 src/qc/act3_qc.py pair <with.png> <without.png>  particles on / off: dark specks the particles add (must be 0)"""
import sys, glob, json, numpy as np
from PIL import Image
from scipy import ndimage as ndi


def luma(p):
    a = np.asarray(Image.open(p).convert("RGB")).astype(np.float32) / 255.0
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def specks(L):
    med = ndi.median_filter(L, size=7)
    hard = (L < 0.10) & (med > 0.30)
    soft = (med - L > 0.12) & (L < 0.6 * med)
    lab, n = ndi.label(soft); sz = ndi.sum(np.ones_like(L), lab, range(1, n + 1)) if n else np.array([])
    small = np.isin(lab, 1 + np.nonzero(sz <= 6)[0]) if n else np.zeros_like(soft)
    return hard, small


def n_blobs(m):
    return int(ndi.label(m)[1])


if sys.argv[1] == "frames":
    fs = sorted(glob.glob(sys.argv[2] + "/f*.png")); Ls = []; rows = []
    for p in fs:
        L = luma(p); h, s = specks(L); rows.append([p.split("/")[-1], n_blobs(h), n_blobs(s), round(float(L.mean()), 4)]); Ls.append(L[::2, ::2])
    for i in range(len(rows)):
        if 0 < i < len(rows) - 1:
            rows[i].append(round(float(np.median(np.abs(Ls[i] - 0.5 * (Ls[i - 1] + Ls[i + 1])))) * 255, 3))
        else:
            rows[i].append(None)
    for r in rows:
        print(*r)
    H = [r[1] for r in rows]; S = [r[2] for r in rows]; J = [r[4] for r in rows if r[4] is not None]
    print("SUMMARY", sys.argv[2], "frames", len(rows), "hard specks max", max(H) if H else None, "mean", round(float(np.mean(H)), 2) if H else None,
          "soft max", max(S) if S else None, "mean", round(float(np.mean(S)), 2) if S else None, "jitter median (8-bit levels)", round(float(np.median(J)), 3) if J else None)
elif sys.argv[1] == "seed":
    A, B = luma(sys.argv[2]), luma(sys.argv[3]); D = A - B
    sig = float(np.sqrt(np.mean(D * D)) / np.sqrt(2))                   # per-image noise (RMS of the difference / sqrt 2)
    big = np.abs(D) > 0.06; nbig = n_blobs(big)                          # spots that change by >= 15 levels with the seed
    ha, sa = specks(A); hb, sb = specks(B)
    grow = lambda m: ndi.binary_dilation(m, iterations=2)
    only = lambda x, y: n_blobs(x & ~grow(y))
    print("SEED noise sigma (8-bit levels)", round(sig * 255, 3), "p99.9 |diff|", round(float(np.percentile(np.abs(D), 99.9)) * 255, 2),
          "| spots changing >= 15 levels:", nbig, "(", int(big.sum()), "px)",
          "| hard specks a/b", n_blobs(ha), n_blobs(hb), "only-in-one", only(ha, hb) + only(hb, ha),
          "| soft a/b", n_blobs(sa), n_blobs(sb), "only-in-one", only(sa, sb) + only(sb, sa))
elif sys.argv[1] == "pair":
    A, B = luma(sys.argv[2]), luma(sys.argv[3]); ha, sa = specks(A); hb, sb = specks(B)
    grow = lambda m: ndi.binary_dilation(m, iterations=2)
    darker = (B - A) > 0.08                                               # pixels the particles made clearly darker
    print("PAIR hard specks with/without", n_blobs(ha), n_blobs(hb), "added", n_blobs(ha & ~grow(hb)), "| soft", n_blobs(sa), n_blobs(sb),
          "added", n_blobs(sa & ~grow(sb)), "| pixels darker by > 0.08:", int(darker.sum()), "in", n_blobs(darker), "blobs",
          "| pixels brighter by > 0.08:", int(((A - B) > 0.08).sum()))
