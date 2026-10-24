"""Interpenetration checker (run inside Blender via bmcp exec). For each frame in the range it reports, in metres:
  X   : deepest point of one character inside the other (both bodies, evaluated, world space)
  N_hand / G_hand : deepest forearm/hand/finger vertex inside that character's own torso
  props : deepest prop vertex (globe, pod, stick) inside either body
Settings from the scene props cc_f0, cc_f1, cc_step (defaults 161, 760, 4). Writes /tmp/clipcheck.json."""
import bpy, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sc = bpy.context.scene
F0 = int(sc.get("cc_f0", 161)); F1 = int(sc.get("cc_f1", 760)); ST = int(sc.get("cc_step", 4))
ARM = ("forearm", "hand", "f_")
TORSO = ("spine", "hips", "head", "shoulder.", "joint_smooth")
PROPS = [n for n in ("GL_Shell", "DU_HeroLotus_Pod") if bpy.data.objects.get(n)]


def groups(o):
    names = {g.index: g.name for g in o.vertex_groups}
    dom = []
    for v in o.data.vertices:
        best = max(v.groups, key=lambda g: g.weight, default=None)
        dom.append(names[best.group] if best else "")
    return dom


def world_mesh(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    mw = o.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return verts, polys


def axis_pt(rig, z):
    """point on the character's spine line (hips -> spine -> head -> head tip) at height z"""
    pts = [rig.matrix_world @ rig.pose.bones[b].head for b in ("hips", "spine", "head")] + [rig.matrix_world @ rig.pose.bones["head"].tail]
    pts.sort(key=lambda v: v.z)
    if z <= pts[0].z:
        return pts[0]
    for a_, b_ in zip(pts, pts[1:]):
        if a_.z <= z <= b_.z:
            t = (z - a_.z) / max(1e-6, b_.z - a_.z); return a_.lerp(b_, t)
    return pts[-1]


def radial_depth(points, bvh, rig):
    """how far points sit inside a star-shaped body: ray from the spine axis (same height) out toward the point"""
    deep = 0.0
    for p in points:
        a = axis_pt(rig, p.z); a = Vector((a.x, a.y, p.z))
        d = p - a; r = d.length
        if r < 1e-4:
            continue
        hit = bvh.ray_cast(a, d / r, 3.0)
        if hit[0] is not None and hit[3] > r:
            deep = max(deep, hit[3] - r)
    return deep


chars = {"N": bpy.data.objects["Naiwa_Body"], "G": bpy.data.objects["Grandpa_Body"]}
rigs = {"N": bpy.data.objects["Naiwa_Rig"], "G": bpy.data.objects["Grandpa_Rig"]}
dom = {k: groups(o) for k, o in chars.items()}
mods = {}
for o in chars.values():                       # check on the cage (subsurf off) for speed; same topology as vertex groups
    for m in o.modifiers:
        if m.type == 'SUBSURF':
            mods[(o.name, m.name)] = m.show_viewport; m.show_viewport = False
rows = []
try:
    for f in range(F0, F1 + 1, ST):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        data = {}
        for k, o in chars.items():
            if o.matrix_world.translation.y < 0 or o.parent and o.parent.matrix_world.translation.y < 0:
                continue
            v, p = world_mesh(o, dg)
            d = dom[k]
            torso_polys = [pp for pp in p if all(d[i].startswith(TORSO) for i in pp)]
            data[k] = dict(v=v, bvh=BVHTree.FromPolygons(v, p), torso=BVHTree.FromPolygons(v, torso_polys) if torso_polys else None,
                           arm=[v[i] for i in range(len(v)) if d[i].startswith(ARM)])
        r = {"f": f}
        if "N" in data and "G" in data:
            r["X"] = round(max(radial_depth(data["N"]["v"][::2], data["G"]["torso"], rigs["G"]),
                               radial_depth(data["G"]["v"][::2], data["N"]["torso"], rigs["N"])), 4)
        for k in data:
            if data[k]["torso"]:
                r[f"{k}_hand"] = round(radial_depth(data[k]["arm"], data[k]["torso"], rigs[k]), 4)
        pd = 0.0
        for pn in PROPS:
            po = bpy.data.objects[pn]
            if po.type != 'MESH' or po.hide_render:
                continue
            pts = [po.matrix_world @ vv.co for vv in list(po.data.vertices)[::4]]
            for k in data:
                pd = max(pd, radial_depth(pts, data[k]["torso"], rigs[k]))
        r["props"] = round(pd, 4)
        rows.append(r)
finally:
    for (on, mn), val in mods.items():
        bpy.data.objects[on].modifiers[mn].show_viewport = val
json.dump(rows, open("/tmp/clipcheck.json", "w"))
bad = [r for r in rows if max(v for k, v in r.items() if k != "f") > 0.008]
print("frames checked", len(rows), "| with penetration > 8 mm:", len(bad))
for r in bad[:60]:
    print(r)
