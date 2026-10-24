"""Seat the withered lotus leaves (DU_Leaf*) on the ground after the cup flip of dry_leaves_fix (which can leave a leaf
5-26 cm in the air). For each leaf: lowest evaluated point vs the highest ground surface under it (DU_Ground,
DU_GroundFar, BR_PondBed, PRO_Bed, flakes), moved down so the lowest point sinks 4 mm. Re-runnable."""
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc; sc.frame_set(300); dg = bpy.context.evaluated_depsgraph_get()
def wv(o):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3); M = np.array(ev.matrix_world); w = co @ M[:3, :3].T + M[:3, 3]; p = [tuple(q.vertices) for q in me.polygons]; ev.to_mesh_clear(); return w, p
G = []
for n in ("DU_Ground", "DU_GroundFar", "BR_PondBed"):
    o = bpy.data.objects.get(n)
    if o: w, p = wv(o); G.append(BVHTree.FromPolygons([Vector(v) for v in w], p))
def gz(x, y):
    zs = [t.ray_cast(Vector((x, y, 50.0)), Vector((0, 0, -1)))[0] for t in G]
    zs = [h.z for h in zs if h is not None]; return max(zs) if zs else None
moved = []
for o in [o for o in bpy.data.objects if o.name.startswith("DU_Leaf") and o.type == 'MESH']:
    w, _ = wv(o)
    # the leaf rests where it is lowest relative to the ground: sample its 30 lowest points
    idx = np.argsort(w[:, 2])[:30]; gaps = []
    for i in idx:
        g = gz(w[i, 0], w[i, 1])
        if g is not None: gaps.append(w[i, 2] - g)
    if not gaps: continue
    gap = min(gaps)
    if abs(gap + 0.004) > 0.008:
        dz = -(gap + 0.004); o.location.z += dz / (o.parent.matrix_world.to_scale().z if o.parent else 1.0); moved.append((o.name, round(gap, 3)))
print("leaves seated:", len(moved), moved[:20])
