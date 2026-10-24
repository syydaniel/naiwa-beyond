# Check script used before the final departure render (originally a temporary script).
# Finger / hand penetration into Naiwa's own torso during the departure walk (run with the same DEP_* env as the render):
#   FR="700,724,...,760" Blender -b blend/a12_work.blend --python hand_pen2.py
# For every hand / thumb vertex: inside the torso if it lies behind the nearest torso surface AND rays along all six
# axis directions cross the torso an odd number of times. Prints, per frame, (count, deepest metres) for L and R.
import bpy, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R}/src/a12/s_depart.py").read(), {"__name__": "__pre__"})
sc = bpy.data.scenes["Dust"]; body = bpy.data.objects["Naiwa_Body"]
for m_ in body.modifiers:
    if m_.type in ("SUBSURF", "MULTIRES", "REMESH", "DECIMATE"): m_.show_viewport = False
names = {g.index: g.name for g in body.vertex_groups}
print("VGROUPS", sorted(set(n for n in names.values() if any(k in n.lower() for k in ("hand", "fing", "arm", "thumb", "wrist", "palm")))))
me0 = body.data
handL = np.array([any(names.get(g.group, "") in ("hand.L", "f_thumb.L") and g.weight > 0.5 for g in v.groups) for v in me0.vertices]); handR = np.array([any(names.get(g.group, "") in ("hand.R", "f_thumb.R") and g.weight > 0.5 for g in v.groups) for v in me0.vertices]); hand = handL | handR
arm = np.array([any(any(k in names.get(g.group, "").lower() for k in ("hand", "fing", "thumb", "arm", "elbow", "wrist", "fore")) and g.weight > 0.3 for g in v.groups) for v in me0.vertices])
print("hand verts", hand.sum(), "arm verts", arm.sum(), flush=True)
fr = [int(x) for x in os.environ.get("FR", "700,724,728,732,736,740,744,748,752,756,760").split(",")]
out = []
for f in fr:
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg); me = e.to_mesh(); M = body.matrix_world
    co = [M @ v.co for v in me.vertices]
    polys = [p.vertices[:] for p in me.polygons if not any(arm[i] for i in p.vertices)]       # the torso only
    t = BVHTree.FromPolygons(co, polys); res = []
    for hs in (handL, handR):
        worst = 0.0; n = 0
        for i in np.nonzero(hs)[0]:
            p = co[i]; loc, nrm, idx, d = t.find_nearest(p)
            if loc is None or (p - loc).dot(nrm) >= 0: continue
            # inside only if rays in all 6 axis directions hit the torso an odd number of times (the arm holes leak otherwise)
            ins = True
            for dv in (Vector((1,0,0)), Vector((-1,0,0)), Vector((0,1,0)), Vector((0,-1,0)), Vector((0,0,1)), Vector((0,0,-1))):
                k = 0; q = p.copy()
                while True:
                    h = t.ray_cast(q + dv * 1e-4, dv)
                    if h[0] is None: break
                    k += 1; q = h[0]
                if k % 2 == 0: ins = False; break
            if ins: n += 1; worst = max(worst, d)
        res += [n, round(worst, 3)]
    e.to_mesh_clear(); out.append((f, *res))
print("PEN", os.environ.get("DEP_HANDY"), os.environ.get("DEP_HANDX", "-"), out, flush=True)
