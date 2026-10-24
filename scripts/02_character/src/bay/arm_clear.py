"""Keep the arms outside the torso (Naiwa / Grandpa: round bodies, short arms). After a pose is set, evaluate the body
(without subdivision), test every arm-tube vertex against a BVH of the torso-only faces; while an arm sinks into the
body, push that hand's IK target and elbow pole out along the torso normal (world space -> armature space) and re-solve.
clear_arms(rig, body) -> list of (side, iterations, final penetration m). Exec'd by stage_lib / test scripts."""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ARM_GROUPS = ("upper_arm", "forearm", "hand", "f_index", "f_middle", "f_ring", "f_thumb")
TEST_GROUPS = ("forearm", "hand", "f_index", "f_middle", "f_ring", "f_thumb")   # the tube root (upper arm) joins the skin: not tested
_CACHE = {}


def _arm_sets(body):
    key = body.name
    if key in _CACHE:
        return _CACHE[key]
    me = body.data; vg = {g.name: g.index for g in body.vertex_groups}
    side_idx = {s: {vg[f"{n}.{s}"] for n in ARM_GROUPS if f"{n}.{s}" in vg} for s in ("L", "R")}
    armw = {"L": {}, "R": {}}
    for v in me.vertices:
        for g in v.groups:
            for s in ("L", "R"):
                if g.group in side_idx[s]:
                    armw[s][v.index] = armw[s].get(v.index, 0.0) + g.weight
    tidx = {s: {vg[f"{n}.{s}"] for n in TEST_GROUPS if f"{n}.{s}" in vg} for s in ("L", "R")}
    testw = {"L": {}, "R": {}}
    for v in me.vertices:
        for g in v.groups:
            for s in ("L", "R"):
                if g.group in tidx[s]:
                    testw[s][v.index] = testw[s].get(v.index, 0.0) + g.weight
    arm_verts = {s: [i for i, w in testw[s].items() if w > 0.5] for s in ("L", "R")}
    anyarm = {i: max(armw["L"].get(i, 0.0), armw["R"].get(i, 0.0)) for i in set(armw["L"]) | set(armw["R"])}
    torso_faces = [tuple(p.vertices) for p in me.polygons if max(anyarm.get(i, 0.0) for i in p.vertices) < 0.15]
    _CACHE[key] = (arm_verts, torso_faces)
    return _CACHE[key]


def _eval_coords(body):
    sub = [m for m in body.modifiers if m.type == 'SUBSURF']
    vis = [(m, m.show_viewport) for m in sub]
    for m, _ in vis:
        m.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
    W = body.matrix_world; co = [W @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    for m, v in vis:
        m.show_viewport = v
    return co


def _move(rig, bone, v_world):
    pb = rig.pose.bones[bone]; va = rig.matrix_world.inverted().to_3x3() @ v_world
    M = pb.matrix.copy(); M.translation = M.translation + va; pb.matrix = M


def clear_arms(rig, body, max_iter=14, tol=0.003, margin=0.004, sides=("L", "R")):
    """sides: only these arms are moved (e.g. a hand that rests on the belly stays where it is)"""
    arm_verts, torso_faces = _arm_sets(body); report = []
    for it in range(max_iter):
        co = _eval_coords(body)
        if len(co) != len(body.data.vertices):
            return report                                             # topology changing modifier: give up quietly
        bvh = BVHTree.FromPolygons(co, torso_faces)
        worst = {}
        for s in sides:
            push = Vector(); n_in = 0; deep = 0.0
            for i in arm_verts[s]:
                p = co[i]; q, nrm, _, dist = bvh.find_nearest(p)
                if q is None:
                    continue
                d = (p - q).dot(nrm)
                if d < margin:                                       # inside, or skimming the skin
                    push += nrm * (margin - d); n_in += 1; deep = max(deep, margin - d)
            worst[s] = (deep, push / n_in if n_in else Vector(), n_in)
        if all(w[0] < tol for w in worst.values()):
            report = [(s, it, round(worst[s][0], 4)) for s in sides]; break
        for s, (deep, pv, n_in) in worst.items():
            if deep >= tol and pv.length > 1e-6:
                step = pv.normalized() * (deep * 1.3 + 0.004)
                _move(rig, f"hand_ik.{s}", step); _move(rig, f"elbow_pole.{s}", step * 1.6)
        bpy.context.view_layer.update()
        report = [(s, it + 1, round(worst[s][0], 4)) for s in sides]
    return report
