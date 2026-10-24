"""Act 1 anti-clipping pass. The dead lotus stalks (curves + pods, scattered in DUST_ENV and around the B-roll boat and
huts) are placed without regard to the props, so some run straight through the boat, the huts, posts and barrels.
For every stalk: evaluate it (curve -> mesh, with its pod), test its BVH against every solid
prop (boat, huts, planks, posts, oars, scanned barrels/pots/stools/baskets, the launch tower, the lean-to); if it
overlaps, slide it away from the prop in 0.15 m steps (up to 2 m, keeping it on the ground); if that fails, hide it.
Prints what moved. Re-runnable (idempotent: a clean stalk is not touched)."""
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.context.window.scene = bpy.data.scenes["Dust"]; bpy.context.scene.frame_set(90)
dg = bpy.context.evaluated_depsgraph_get()
SOLID_PREFIX = ("BR_Boat", "BR_Hut", "BR_Plank", "BR_Post", "BR_Thwart", "BR_Oar", "BR_Hut1", "BR2_Door", "BR2_Lean", "BR2_Pottery",
                "BR2_Bucket", "BR2_Basket", "BR2_Tub", "BR2_Pot", "BR2_LidBasket", "wooden_barrels", "wooden_bucket", "wicker_basket",
                "jug_", "ceramic_pot", "chinese_stool", "planter_pot", "antique_ceramic", "LA_Leg", "LA_Pad", "BR2_FlagStick", "BR4_", "modular_wooden_pier")
def bvh_of(o):
    try:
        ev = o.evaluated_get(dg); me = ev.to_mesh()
    except Exception:
        return None, None
    if me is None or len(me.polygons) == 0:
        ev.to_mesh_clear(); return None, None
    M = o.matrix_world
    verts = [M @ v.co for v in me.vertices]; polys = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    lo = Vector((min(v.x for v in verts), min(v.y for v in verts), min(v.z for v in verts)))
    hi = Vector((max(v.x for v in verts), max(v.y for v in verts), max(v.z for v in verts)))
    return BVHTree.FromPolygons(verts, polys), (lo, hi)
solids = []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    if not o.name.startswith(SOLID_PREFIX): continue
    if not any(c.name in ("BROLL_A1", "BROLL_A1_V2", "DUST_ENV", "LAUNCH", "PH_LIB") for c in o.users_collection): continue
    b, box = bvh_of(o)
    if b: solids.append((o, b, box))
print("solids:", len(solids))
def overlaps(bv, box, cands):
    lo, hi = box
    for o, b, (lo2, hi2) in cands:
        if lo.x > hi2.x or hi.x < lo2.x or lo.y > hi2.y or hi.y < lo2.y or lo.z > hi2.z or hi.z < lo2.z: continue
        if bv.overlap(b): return o
    return None
stalks = [o for o in bpy.data.objects if o.name.startswith("DU_Lotus") and o.type == 'CURVE' and not o.hide_render]
moved, hidden = [], []
for st in stalks:
    kids = [c for c in st.children if c.type == 'MESH']
    def stalk_bvh():
        parts = [bvh_of(st)] + [bvh_of(k) for k in kids]
        parts = [p for p in parts if p[0]]
        return parts
    parts = stalk_bvh()
    hit = None
    for bv, box in parts:
        hit = overlaps(bv, box, solids)
        if hit: break
    if not hit: continue
    c0 = (Vector(hit.matrix_world.translation.xy)); p0 = st.location.copy()
    away = Vector((st.matrix_world.translation.x - c0.x, st.matrix_world.translation.y - c0.y, 0.0))
    away = away.normalized() if away.length > 1e-4 else Vector((1, 0, 0))
    ok = False
    for k in range(1, 14):
        st.location = p0 + away * 0.15 * k; bpy.context.view_layer.update(); dg.update()
        if not any(overlaps(bv, box, solids) for bv, box in stalk_bvh()): ok = True; break
    if ok: moved.append((st.name, hit.name, round(0.15 * k, 2)))
    else:
        st.location = p0; st.hide_render = True
        for k_ in kids: k_.hide_render = True
        hidden.append((st.name, hit.name))
print("moved", len(moved), moved[:30]); print("hidden", len(hidden), hidden[:30])
