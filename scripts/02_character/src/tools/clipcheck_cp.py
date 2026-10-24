"""Clipping check for the cockpit scenes (run in the live Blender: set env CP_RANGE="f0-f1" before exec for a step-2
scan, or call run(f0, f1, step) afterwards).
Reports, per frame, penetration depths in cm (ray-parity inside tests, 6 directions, majority):
  self   Naiwa's forearm/hand/finger verts inside his own torso
  props  Naiwa's verts inside cockpit solids (seat, pods, pads, desk, clamp)
  globe  Naiwa's verts inside the Act 2 globe sphere; the globe sphere inside props
Only depths above TOL (env CP_TOL in metres, default 0.006) are listed."""
import bpy, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sc = bpy.data.scenes["Cockpit"]
body = bpy.data.objects["Naiwa_Body"]
PROPS = ["CP2_SeatBase", "CP2_SeatBack", "CP2_Headrest", "CP2_Pod-1", "CP2_Pod1", "CP2_PodPad-1", "CP2_PodPad1", "CP2_ClampPost", "CP2_ClampFoot",
         "CP2_DeskFace", "CP2_DeskTop", "CP2_ClampRing", "CP2_ClampBase", "CP2_Photo"]
PROPS = [bpy.data.objects[n] for n in PROPS if n in bpy.data.objects]
G = bpy.data.objects.get("GL_Shell.A2"); GR = 0.045
ARM = ("upper_arm", "forearm", "hand", "f_"); LOW = ("forearm", "hand", "f_")
names = {g.index: g.name for g in body.vertex_groups}
DOM = [names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in body.data.vertices]
DIRS = [Vector(d) for d in ((0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))]
TOL = float(os.environ.get("CP_TOL", "0.006"))


def hits(tree, p, d):
    n = 0; o = p.copy()
    for _ in range(40):
        loc, nr, i, dist = tree.ray_cast(o, d)
        if loc is None:
            break
        n += 1; o = loc + d * 1e-4
    return n


def inside(tree, p, need=4):
    return sum(hits(tree, p, d) % 2 for d in DIRS) >= need


def run(f0, f1, step=2):
    subs = [m for m in body.modifiers if m.type == 'SUBSURF']; was = [m.show_viewport for m in subs]
    for m in subs:
        m.show_viewport = False
    out = []
    try:
        for f in range(f0, f1 + 1, step):
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            ev = body.evaluated_get(dg); me = ev.to_mesh(); V = [body.matrix_world @ v.co for v in me.vertices]
            Pall = [tuple(p.vertices) for p in me.polygons]
            Ptor = [p for p in Pall if not any(DOM[i].startswith(ARM) for i in p)]; ev.to_mesh_clear()
            rep = []
            # self
            T = BVHTree.FromPolygons(V, Ptor); w = (0.0, "")
            for i, p in enumerate(V):
                if not DOM[i].startswith(LOW):
                    continue
                d = T.find_nearest(p)[3]
                if d is None or d > 0.12 or d < w[0]:
                    continue
                if inside(T, p, 5):
                    w = (d, DOM[i])
            if w[0] > TOL:
                rep.append(f"self {w[1]} {w[0] * 100:.1f}")
            # props
            for o in PROPS:
                eo = o.evaluated_get(dg); pm = eo.to_mesh()
                PV = [o.matrix_world @ v.co for v in pm.vertices]; PP = [tuple(p.vertices) for p in pm.polygons]; eo.to_mesh_clear()
                if not PP:
                    continue
                PT = BVHTree.FromPolygons(PV, PP)
                lo = Vector([min(v[k] for v in PV) - 0.02 for k in range(3)]); hi = Vector([max(v[k] for v in PV) + 0.02 for k in range(3)])
                w = (0.0, "")
                for i, p in enumerate(V):
                    if not all(lo[k] < p[k] < hi[k] for k in range(3)):
                        continue
                    d = PT.find_nearest(p)[3]
                    if d is None or d < w[0]:
                        continue
                    thin = o.name in ("CP2_Photo",)
                    if thin:                                   # a card: count verts below its plane within its footprint
                        n_ = (o.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
                        loc_ = PT.find_nearest(p)[0]
                        if (p - loc_).dot(n_) < 0 and d < 0.03 and d > w[0]:
                            w = (d, DOM[i])
                    elif inside(PT, p):
                        w = (d, DOM[i])
                if w[0] > TOL:
                    rep.append(f"{o.name}<{w[1]} {w[0] * 100:.1f}")
            # globe
            if G is not None and not G.hide_render:
                c = G.matrix_world.translation
                dmin = min((p - c).length for p in V)
                if GR - dmin > TOL:
                    i_ = min(range(len(V)), key=lambda i: (V[i] - c).length)
                    rep.append(f"globe<{DOM[i_]} {(GR - dmin) * 100:.1f}")
                for o in PROPS:
                    eo = o.evaluated_get(dg); pm = eo.to_mesh()
                    PV = [o.matrix_world @ v.co for v in pm.vertices]; PP = [tuple(p.vertices) for p in pm.polygons]; eo.to_mesh_clear()
                    if not PP:
                        continue
                    PT = BVHTree.FromPolygons(PV, PP); loc, nr, idx, d = PT.find_nearest(c)
                    if d is not None and (d < GR - TOL or inside(PT, c)):
                        rep.append(f"globe<{o.name} {(GR - d) * 100:.1f}")
            if rep:
                out.append((f, rep))
    finally:
        for m, w_ in zip(subs, was):
            m.show_viewport = w_
    for f, r in out:
        print(f, " | ".join(r))
    print(f"clipcheck_cp {f0}-{f1}: {len(out)} frames flagged (tol {TOL * 100:.1f} cm)")


rng = os.environ.get("CP_RANGE")
if rng:
    a, b = map(int, rng.split("-")); run(a, b)
