"""Exact lotus opening. The flower meshes carry ONE shape key, 'open' (bud -> fully open), so every in-between state is
a linear blend of vertex positions: petals that should swing out about their base shorten, crease and cut through each
other (close-ups read as folded paper). Here the flower geometry (flower_geom2 below; with env LOTUS_OLD=1 petal /
flower_geom of src/bay/lotus.py, executed from that file so both stay identical) is evaluated at the wanted opening
amounts and written as shape keys 'exact_<k>'; b40 blends only between two neighbouring EXACT states (b40 key bloom, env
NOEXACTBLOOM=1 to switch it off). exact_keys(obj, values) -> list of key names (one per value), same vertex order as the
mesh built by lotus.flower (petal-major, rows, columns; 20 petals x 17 x 11 = 3740 vertices)."""
import math, random
from mathutils import Vector, Matrix
_src = open("~/Movies/NAIWA_BEYOND/src/bay/lotus.py").read()
_ns = {"math": math, "random": random, "Vector": Vector, "Matrix": Matrix}
exec(_src[_src.index("def petal("):_src.index("def flower(")], _ns)
NV = sum(len(pts) * len(pts[0]) for pts in _ns["flower_geom"](0.0))
import os as _os


def petal2(length, width, cup, base_r, yaw, tilt, z0, curl, imb):
    """Remodel of lotus.petal (same 17 x 11 grid, same vertex order). lotus.petal rotates each petal about the RADIAL
    axis (sideways: a pinwheel, neighbours cutting through each other) and cups it with the hollow facing OUT, which reads
    as folded paper in close-ups. Local frame: x across the petal, y radial (out), z along the petal. Spoon-shaped
    with the hollow facing the centre, an obtuse rounded tip (no spike), tilted OUT about the tangential axis; the right
    edge sits a little further out than the left (imb) so neighbouring petals nest like real ones."""
    rows, cols = 16, 10; vs = []
    Rz = Matrix.Rotation(yaw, 3, 'Z'); Rt = Matrix.Rotation(-tilt, 3, 'X')
    for i in range(rows + 1):
        t = i / rows
        w = width * (0.18 + 0.82 * math.sin(math.pi * 0.5 * min(t / 0.6, 1.0)) ** 0.9)     # narrow claw, widest at 60 %
        if t > 0.6:
            w *= max(0.0, 1.0 - ((t - 0.6) / 0.4) ** 2.4) ** 0.6                        # broad rounded (obtuse) top
        row = []
        for j in range(cols + 1):
            s = j / cols * 2 - 1
            x = s * w * 0.5
            y = cup * width * (1 - s * s) * (0.3 + 0.7 * math.sin(math.pi * min(t, 0.999))) ** 1.0   # hollow faces the centre
            y -= curl * length * t * t                                                   # the tip curls in (curl < 0: out)
            y += imb * s * (0.2 + 0.8 * t)                                               # imbricate: nest, do not cross
            z = t * length - 0.05 * length * t ** 3
            p = Rz @ (Rt @ Vector((x, y, z))) + Rz @ Vector((0, base_r, 0)) + Vector((0, 0, z0))
            row.append(p)
        vs.append(row)
    return vs


def flower_geom2(open_amt, seed=5):
    rr = random.Random(seed); out = []
    whorls = [(6, 0.105, 0.072, 0.0), (7, 0.115, 0.08, 0.45), (7, 0.122, 0.086, 0.9)]   # inner .. outer
    for wi, (n, ln, wd, ph) in enumerate(whorls[::-1]):                                  # outer first (the mesh order)
        inner = wi / 2.0                                                                 # 0 outer .. 1 inner
        for k in range(n):
            yaw = 2 * math.pi * (k + ph) / n + rr.uniform(-0.05, 0.05)
            open_tilt = (1.28 - 0.62 * inner) + rr.uniform(-0.06, 0.06)                   # 73 / 55 / 38 deg at full bloom
            bud_tilt = 0.10 - 0.08 * inner
            tilt = bud_tilt + (open_tilt - bud_tilt) * open_amt
            cup = 0.30 + 0.16 * (1 - open_amt) + 0.06 * inner
            curl = (0.10 + 0.06 * inner) * (1 - open_amt) + (0.035 * inner - 0.025) * open_amt   # outer tips flare at bloom
            out.append(petal2(ln * rr.uniform(0.94, 1.04), wd, cup, 0.022 - 0.006 * inner, yaw, tilt, 0.012 * inner, curl,
                              0.005 + 0.003 * inner))
    return out


GEOM = _ns["flower_geom"] if _os.environ.get("LOTUS_OLD") == "1" else flower_geom2


def exact_keys(obj, values):
    names = []
    for k, a in enumerate(values):
        nm = f"exact_{k}"
        kb = obj.data.shape_keys.key_blocks.get(nm) or obj.shape_key_add(name=nm, from_mix=False)
        flat = [p for pts in GEOM(a) for row in pts for p in row]
        for i, p in enumerate(flat):
            kb.data[i].co = p
        kb.value = 0.0; kb.slider_max = 1.0
        names.append(nm)
    return names


def apply(obj, names, values, v):
    """set the keys so the mesh is the exact flower at opening v (blend of the two nearest exact states)"""
    kbs = obj.data.shape_keys.key_blocks
    if "open" in kbs:
        kbs["open"].value = 0.0
    for nm in names:
        kbs[nm].value = 0.0
    if len(values) == 1:
        kbs[names[0]].value = 1.0; return
    t = (v - values[0]) / (values[-1] - values[0]) * (len(values) - 1) if values[-1] != values[0] else 0.0
    i = max(0, min(len(values) - 2, int(math.floor(t)))); f = max(0.0, min(1.0, t - i))
    kbs[names[i]].value = 1.0 - f; kbs[names[i + 1]].value = f
