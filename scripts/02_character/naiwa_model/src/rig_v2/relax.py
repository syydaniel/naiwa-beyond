"""Untangle folded quads: tangential Laplacian relax + re-projection onto the SDF surface (shape unchanged).
usage: python3 relax.py mesh_export.npz sdf.npy sdf_meta.json out_co.npy"""
import sys, json, numpy as np
import scipy.sparse as sp
from scipy import ndimage
src, sdf_p, meta_p, out = sys.argv[1:5]
d = np.load(src); V = d["co"].copy(); E = d["edges"]; T = d["tri"]
S = np.load(sdf_p).astype(np.float32); M = json.load(open(meta_p)); lo = np.array(M["lo"]); vox = M["vox"]
G = np.gradient(S, vox)
def samp(A, P): return ndimage.map_coordinates(A, ((P - lo) / vox).T, order=1, mode='nearest')
def grad(P): return np.stack([samp(g, P) for g in G], 1)
nv = len(V)
Adj = sp.coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(nv, nv)).tocsr()
deg = np.asarray(Adj.sum(1)).ravel()

def folds(V):
    # cheap fold detector: triangles whose normal disagrees with the SDF gradient (flipped / folded)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    n = np.cross(b - a, c - a); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    g = grad((a + b + c) / 3); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-12
    return (n * g).sum(1)
dots = folds(V)
bad = np.unique(T[dots < 0.3].ravel())
import os
if os.path.exists("selfx_verts.npy"):
    bad = np.unique(np.r_[bad, np.load("selfx_verts.npy")])
print("faces with normal . sdf-gradient < 0.3:", (dots < 0.3).sum(), " < 0:", (dots < 0).sum())
region = np.zeros(nv, bool); region[bad] = True
for _ in range(4):
    region = region | (Adj @ region.astype(float) > 0)
print("relax region verts", region.sum())
if region.sum() == 0:
    np.save(out, V); print("nothing to relax"); sys.exit(0)
for it in range(40):
    L = (Adj @ V) / deg[:, None] - V
    g = grad(V); n = g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-12)
    Lt = L if it < 10 else L - (L * n).sum(1, keepdims=True) * n   # plain Laplacian first (untangles), then tangential
    V[region] += 0.5 * Lt[region]
    for _ in range(2):
        s = samp(S, V[region]); g = grad(V[region])
        V[region] -= (s / ((g * g).sum(1) + 1e-9))[:, None] * g
dots2 = folds(V)
print("after: faces < 0.3:", (dots2 < 0.3).sum(), " < 0:", (dots2 < 0).sum(), " max move mm", np.linalg.norm(V - d["co"], axis=1).max().round(3),
      " |sdf| on moved verts max", np.abs(samp(S, V[region])).max().round(3))
np.save(out, V)
