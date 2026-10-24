"""Pre-render check (run in the live Blender: bmcp exec, env-free; set SCENE / FRAMES at the top or via bpy text):
  1. characters: lowest body point vs the ground under it (floating feet / sinking)
  2. animation leaks: rig channels whose first key is after the scene's range with a non-rest value
  3. floating props: visible meshes within CAM_RANGE of the shot cameras whose lowest point is > 3 cm above the
     ground below AND that touch nothing (no BVH overlap with any other nearby mesh, 1 cm tolerance)
Prints a report; anything listed must be looked at before rendering."""
import bpy, numpy as np, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SCENE = globals().get("CHECK_SCENE", "Dust"); FRAMES = globals().get("CHECK_FRAMES", [200, 400, 600, 780])
GROUND = globals().get("CHECK_GROUND", ["DU_Ground", "DU_GroundFar", "BR_PondBed", "PRO_Bed", "BR2_FlakesFG", "BR2_FlakesMid", "BR2_FlakesBoat"])
CAM_RANGE = globals().get("CHECK_RANGE", 60.0)
CHARACTERS = globals().get("CHECK_CHARACTERS", ("Naiwa_Body", "Grandpa_Body"))
RIGS = globals().get("CHECK_RIGS", ("Naiwa_Rig", "Grandpa_Rig"))
EXCLUDE = globals().get("CHECK_EXCLUDE", ())
GROUND_GAPS = globals().get("CHECK_GROUND_GAPS", {})
FOOT_SUPPORT = globals().get("CHECK_FOOT_SUPPORT", False)
sc = bpy.data.scenes[SCENE]; bpy.context.window.scene = sc
def world_verts(o, dg, instance_matrix=None):
    ev = o.evaluated_get(dg)
    try: me = ev.to_mesh()
    except RuntimeError: return None, None
    if me is None or not len(me.vertices): ev.to_mesh_clear(); return None, None
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(instance_matrix if instance_matrix is not None else ev.matrix_world); w = co @ M[:3, :3].T + M[:3, 3]
    polys = [tuple(p.vertices) for p in me.polygons]; ev.to_mesh_clear(); return w, polys
report = []
for f in FRAMES:
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    gb = []
    for gn in GROUND:
        g = bpy.data.objects.get(gn)
        if g and g.visible_get() and not g.hide_render:
            w, p = world_verts(g, dg)
            if w is not None and p: gb.append(BVHTree.FromPolygons([Vector(v) for v in w], p))
        # Collection-instanced ship stairs are also real support surfaces.
        # Their source objects are not directly visible in the shot's scene.
        if g and not g.hide_render:
            for inst in dg.object_instances:
                if not inst.is_instance or inst.object.original != g: continue
                w, p = world_verts(g, dg, inst.matrix_world)
                if w is not None and p: gb.append(BVHTree.FromPolygons([Vector(v) for v in w], p))
    def ground_z(x, y):
        best = None
        for t in gb:
            hit = t.ray_cast(Vector((x, y, 50.0)), Vector((0, 0, -1)))
            if hit[0] is not None: best = hit[0].z if best is None else max(best, hit[0].z)
        return best
    cam = sc.camera; cp = cam.matrix_world.translation
    # 1. characters
    for n in CHARACTERS:
        o = bpy.data.objects.get(n)
        if not o or not o.visible_get() or o.hide_render: continue
        w, _ = world_verts(o, dg)
        if w is None: continue
        allowed_lo, allowed_hi = GROUND_GAPS.get(n, (-0.02, 0.02))
        if FOOT_SUPPORT:
            # On stairs the front toe may overhang a tread. Test all sole points
            # on both feet: at least one support and no sole below a support.
            names = {g.index:g.name for g in o.vertex_groups}
            ev=o.evaluated_get(dg); me=ev.to_mesh(); soles=[]
            for side in ('L','R'):
                idx=[v.index for v in me.vertices if any(names.get(g.group,'').startswith('foot.'+side) and g.weight>.5 for g in v.groups)]
                if idx:
                    zmin=min(w[i,2] for i in idx);soles.extend(i for i in idx if w[i,2]<zmin+.004)
            ev.to_mesh_clear()
            gaps=[w[i,2]-z for i in soles if (z:=ground_z(w[i,0],w[i,1])) is not None]
            if gaps and min(gaps)<allowed_lo:report.append(f"[{f}] {n}: sole penetrates support {min(gaps):+.3f} m")
            elif gaps and min(abs(g) for g in gaps)>allowed_hi:report.append(f"[{f}] {n}: no sole support within {allowed_hi:.3f} m, nearest {min(abs(g) for g in gaps):.3f} m")
        else:
            i = int(np.argmin(w[:, 2])); gz = ground_z(w[i, 0], w[i, 1])
            if gz is not None and not allowed_lo <= w[i, 2] - gz <= allowed_hi: report.append(f"[{f}] {n}: lowest point {w[i, 2] - gz:+.3f} m from the ground")
    # 3. floating props near the camera
    cands = []
    for o in sc.objects:
        if o.type != 'MESH' or o.hide_render or not o.visible_get() or o.name in GROUND or any(o.name.startswith(x) for x in EXCLUDE): continue
        if (o.matrix_world.translation - cp).length > CAM_RANGE or o.name.startswith(("Naiwa_", "Grandpa_", "DU_Plate", "S5B_")) or any(o.name.startswith(n.rsplit('_Body',1)[0]+'_') for n in CHARACTERS): continue
        w, p = world_verts(o, dg)
        if w is None or not p: continue
        i = int(np.argmin(w[:, 2])); gz = ground_z(w[i, 0], w[i, 1])
        if gz is None or w[i, 2] - gz < 0.03: continue
        cands.append((o, w, p, w[i, 2] - gz))
    if cands:
        near = {}
        for o in sc.objects:
            if o.type in ('MESH', 'CURVE') and not o.hide_render and o.visible_get() and (o.matrix_world.translation - cp).length < CAM_RANGE + 10:
                w, p = world_verts(o, dg)
                if w is not None and p: near[o.name] = (BVHTree.FromPolygons([Vector(v) for v in w], p), w.min(0) - 0.01, w.max(0) + 0.01)
        for o, w, p, gap in cands:
            t = near[o.name][0]; lo, hi = w.min(0) - 0.012, w.max(0) + 0.012; touch = False
            support = w[np.argsort(w[:, 2])[:24]]                 # the points it would rest or hang on: lowest, plus its extremes
            support = np.vstack([support, w[np.argmax(w[:, 2])], w[np.argmin(w[:, 0])], w[np.argmax(w[:, 0])], w[np.argmin(w[:, 1])], w[np.argmax(w[:, 1])]])
            for n2, (t2, lo2, hi2) in near.items():
                if n2 == o.name or np.any(hi < lo2) or np.any(hi2 < lo): continue
                if t.overlap(t2): touch = True; break
                if any((t2.find_nearest(Vector(pnt), 0.012)[0] is not None) for pnt in support): touch = True; break
            if not touch: report.append(f"[{f}] FLOATING? {o.name} {gap:+.2f} m above ground, touches nothing")
# 4. plants must stand IN the ground: every DU_Lotus stalk's base must be at or below the ground under it (a stalk
#    leaning on a boat 'touches' something but still floats, so the touch test alone does not catch it)
for o in sc.objects:
    if not (o.name.startswith("DU_Lotus") and o.type == 'CURVE') or o.hide_render: continue
    sp = o.data.splines[0]; b = o.matrix_world @ (sp.bezier_points[0].co if sp.type == 'BEZIER' else sp.points[0].co.xyz)
    zs = [h[0].z for t in gb for h in [t.ray_cast(b + Vector((0, 0, 3.0)), Vector((0, 0, -1)))] if h[0] is not None]
    if zs and b.z - max(zs) > 0.01: report.append(f"STALK ABOVE GROUND {o.name} {b.z - max(zs):+.2f} m")
# 2. animation leaks (rigs)
def fcs(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action: return []
    return [fc for l in ad.action.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
for rn in RIGS:
    for fc in fcs(bpy.data.objects[rn]):
        ks = fc.keyframe_points
        if not len(ks) or ks[0].co.x <= sc.frame_end: continue
        d = (1.0 if fc.array_index == 0 else 0.0) if fc.data_path.endswith("rotation_quaternion") else (1.0 if fc.data_path.endswith("scale") else 0.0)
        if abs(ks[0].co.y - d) > 1e-4: report.append(f"LEAK {rn} {fc.data_path}[{fc.array_index}] first key {int(ks[0].co.x)} = {ks[0].co.y:.3f}")
print(f"PRE-RENDER CHECK {SCENE} frames {FRAMES}:", "clean" if not report else f"{len(report)} issues")
for r in sorted(set(report)): print("  ", r)
