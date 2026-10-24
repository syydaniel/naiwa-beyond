"""Pose tests for the fixed-length Naiwa rig. Writes rig_tests.json (+ prints a table).

poses: both arms abducted to an absolute angle in the frontal plane (0 = straight down, 90 = horizontal,
180 = straight up), elbow flexion with the arm horizontal, IK out-of-reach with Rubber_Stretch 0 and 1.
"""
import bpy, math, json, os
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

D = "~/naiwa_model_work"
OUT = os.environ.get("RIGTEST_OUT", f"{D}/rig_tests.json")
rig, body = bpy.data.objects["Naiwa_Rig"], bpy.data.objects["Naiwa_Body"]
arm, pbs = rig.data, rig.pose.bones
me = body.data
nv = len(me.vertices)
sub = next(m for m in body.modifiers if m.type == 'SUBSURF')
SIDES = (("L", 1), ("R", -1))

rest = np.empty(nv * 3); me.vertices.foreach_get("co", rest); rest = rest.reshape(-1, 3)
me.calc_loop_triangles()
tris = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get("vertices", tris); tris = tris.reshape(-1, 3)
edges = np.empty(len(me.edges) * 2, np.int64); me.edges.foreach_get("vertices", edges); edges = edges.reshape(-1, 2)
J = {s: Vector(arm.bones[f"upper_arm.{s}"].head_local) for s, _ in SIDES}
gi = {g.name: g.index for g in body.vertex_groups}
Wua = np.zeros(nv)
for v in me.vertices:
    for g in v.groups:
        if g.group in (gi["upper_arm.L"], gi["upper_arm.R"]):
            Wua[v.index] += g.weight
P = rest * 1000
distJ = np.minimum(np.linalg.norm(P - np.array(J["L"]) * 1000, axis=1), np.linalg.norm(P - np.array(J["R"]) * 1000, axis=1))
shoulder_v = distJ < 30
chest_v = (np.abs(P[:, 0]) < 22) & (P[:, 2] < 115)
shoulder_e = shoulder_v[edges[:, 0]] & shoulder_v[edges[:, 1]]
rest_len = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1)
# mirror map for the symmetry check
kd = KDTree(nv)
for k, c in enumerate(rest):
    kd.insert(Vector((-c[0], c[1], c[2])), k)
kd.balance()
mirror = np.array([kd.find(Vector(c))[1] for c in rest])
tri_set = [set(t) for t in tris]


def face_normals(V):
    a, b, c = V[tris[:, 0]], V[tris[:, 1]], V[tris[:, 2]]
    n = np.cross(b - a, c - a)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-15)


# adjacency of triangles through shoulder-region edges (for the crease / dihedral check)
edge_tris = {}
for ti, t in enumerate(tris):
    for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
        key = (min(a, b), max(a, b))
        edge_tris.setdefault(key, []).append(ti)
pairs = np.array([v for k, v in edge_tris.items() if len(v) == 2 and shoulder_v[k[0]] and shoulder_v[k[1]]])


def dihedral(V):
    n = face_normals(V)
    cosang = np.clip((n[pairs[:, 0]] * n[pairs[:, 1]]).sum(1), -1, 1)
    return np.degrees(np.arccos(cosang))


rest_dih = dihedral(rest)


def evaluated():
    sub.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    ob = body.evaluated_get(dg)
    m = ob.to_mesh()
    V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V)
    ob.to_mesh_clear()
    sub.show_viewport = True
    return V.reshape(-1, 3)


def self_intersections(V):
    bvh = BVHTree.FromPolygons([Vector(v) for v in V], tris.tolist(), all_triangles=True, epsilon=0.0)
    hits = bvh.overlap(bvh)
    real = [(i, j) for i, j in hits if i < j and not (tri_set[i] & tri_set[j])]
    return real


def reset():
    for pb in pbs:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    for s, _ in SIDES:
        rig[f"ik_arm.{s}"] = 0.0
    rig["Rubber_Stretch"] = 0.0
    rig.update_tag()
    bpy.context.view_layer.update()


def frontal_angle(v):
    return math.degrees(math.atan2(abs(v.x), -v.z))


def pose_arm(s, sg, theta, elbow=None):
    """upper arm to absolute frontal-plane angle theta (deg); elbow flexion (deg, toward the front) if given"""
    b = arm.bones[f"upper_arm.{s}"]
    d0 = (b.tail_local - b.head_local)
    th0 = frontal_angle(d0)
    R = Matrix.Rotation(math.radians(theta - th0), 4, Vector((0, -sg, 0)))
    M = Matrix.Translation(b.head_local) @ R @ Matrix.Translation(-b.head_local) @ b.matrix_local
    pbs[f"upper_arm.{s}"].matrix = M
    bpy.context.view_layer.update()
    if elbow is not None:
        ua = pbs[f"upper_arm.{s}"]
        u = (ua.tail - ua.head).normalized()
        fwd = Vector((0, -1, 0))
        ax = u.cross(fwd).normalized()
        dnew = Quaternion(ax, math.radians(elbow)) @ u
        fb = arm.bones[f"forearm.{s}"]
        drest = (fb.tail_local - fb.head_local).normalized()
        # forearm keeps the upper arm's swing, then the hinge: rotation from its current direction to dnew
        cur = pbs[f"forearm.{s}"].matrix.copy()
        dcur = (pbs[f"forearm.{s}"].tail - pbs[f"forearm.{s}"].head).normalized()
        q = dcur.rotation_difference(dnew)
        Mf = Matrix.Translation(ua.tail) @ q.to_matrix().to_4x4() @ Matrix.Translation(-cur.translation) @ cur
        pbs[f"forearm.{s}"].matrix = Mf
        bpy.context.view_layer.update()


def measure(tag):
    V = evaluated()
    disp = np.linalg.norm(V - rest, axis=1) * 1000
    r = {"pose": tag}
    for s, _ in SIDES:
        for bn in ("upper_arm", "forearm"):
            pb = pbs[f"{bn}.{s}"]
            r[f"len_{bn}.{s}"] = round((pb.tail - pb.head).length / arm.bones[pb.name].length, 4)
        r[f"hand_gap_mm.{s}"] = round((pbs[f"hand.{s}"].head - pbs[f"forearm.{s}"].tail).length * 1000, 4)
        ua = pbs[f"upper_arm.{s}"]
        r[f"upper_arm_angle.{s}"] = round(frontal_angle(ua.tail - ua.head), 1)
    r["chest_belly_max_move_mm"] = round(float(disp[chest_v].max()), 3)
    el = np.linalg.norm(V[edges[:, 0]] - V[edges[:, 1]], axis=1) / rest_len
    r["shoulder_edge_stretch_max"] = round(float(el[shoulder_e].max()), 2)
    r["shoulder_edge_stretch_p99"] = round(float(np.percentile(el[shoulder_e], 99)), 2)
    r["shoulder_edge_compress_min"] = round(float(el[shoulder_e].min()), 2)
    dh = dihedral(V)
    r["shoulder_crease_max_deg"] = round(float(dh.max()), 1)
    r["shoulder_crease_p99_deg"] = round(float(np.percentile(dh, 99)), 1)
    r["rest_crease_max_deg"] = round(float(rest_dih.max()), 1)
    # arm roundness: distance of upper-arm skin to the bone axis, posed / rest
    ratios = []
    for s, sg in SIDES:
        pb = pbs[f"upper_arm.{s}"]; b = arm.bones[pb.name]
        m = (Wua > 0.9) & ((rest[:, 0] * sg) > 0)
        def axis_dist(X, h, t):
            h, t = np.array(h), np.array(t); u = (t - h) / np.linalg.norm(t - h)
            q = X - h; return np.linalg.norm(q - np.outer(q @ u, u), axis=1)
        ratios.append(axis_dist(V[m], pb.head, pb.tail) / axis_dist(rest[m], b.head_local, b.tail_local))
    rat = np.concatenate(ratios)
    r["upper_arm_radius_ratio_min"] = round(float(rat.min()), 3)
    r["upper_arm_radius_ratio_mean"] = round(float(rat.mean()), 3)
    # left/right symmetry of the deformation (shoulder region, displacement vs mirrored partner)
    dl = (V - rest)
    dm = dl[mirror] * np.array([-1, 1, 1])
    err = np.linalg.norm(dl - dm, axis=1)[shoulder_v] * 1000
    r["symmetry_err_mean_mm"] = round(float(err.mean()), 3)
    r["symmetry_err_p95_mm"] = round(float(np.percentile(err, 95)), 3)
    hits = self_intersections(V)
    r["self_intersections"] = len(hits)
    if hits:
        cen = np.array([V[list(tris[i])].mean(0) for i, _ in hits[:400]]) * 1000
        r["intersection_z_range"] = [round(float(cen[:, 2].min()), 1), round(float(cen[:, 2].max()), 1)]
    return r


results = []
bpy.ops.object.mode_set(mode='OBJECT') if bpy.context.object and bpy.context.object.mode != 'OBJECT' else None
reset()
results.append(measure("mesh_rest_FK"))
print("rest done, rest self-intersections:", results[-1]["self_intersections"])
for s_, _ in SIDES:
    rig[f"ik_arm.{s_}"] = 1.0
rig.update_tag()
bpy.context.view_layer.update()
results.append(measure("default_design_IK"))
for th in (36, 45, 55, 60, 90, 135, 150, 160, 170, 180):
    reset()
    for s, sg in SIDES:
        pose_arm(s, sg, th)
    results.append(measure(f"abduct_{th}"))
for el in (0, 45, 90, 120):
    reset()
    for s, sg in SIDES:
        pose_arm(s, sg, 90, elbow=el)
    results.append(measure(f"arm90_elbow_{el}"))
# IK: target 60 mm beyond full reach, rubber off / on
for rs in (0.0, 1.0):
    reset()
    rig["Rubber_Stretch"] = rs
    rig.update_tag()
    for s, sg in SIDES:
        rig[f"ik_arm.{s}"] = 1.0
        root = arm.bones[f"MCH-arm_root.{s}"].head_local
        tgt = root + Vector((sg * 1.0, -0.3, 0.6)).normalized() * 0.105
        pbs[f"hand_ik.{s}"].location = (0, 0, 0)
        bpy.context.view_layer.update()
        cur = pbs[f"hand_ik.{s}"].head
        mw = pbs[f"hand_ik.{s}"].matrix.copy(); mw.translation = tgt
        pbs[f"hand_ik.{s}"].matrix = mw
    bpy.context.view_layer.update()
    r = measure(f"ik_out_of_reach_rubber{rs:.0f}")
    for s, _ in SIDES:
        ua = pbs[f"upper_arm.{s}"]
        r[f"wrist_to_target_mm.{s}"] = round((pbs[f"forearm.{s}"].tail - pbs[f"hand_ik.{s}"].head).length * 1000, 2)
        r[f"upper_arm_scale.{s}"] = [round(x, 4) for x in ua.scale]
    results.append(r)
reset()
json.dump(results, open(OUT, "w"), indent=1)
keys = ["pose", "len_upper_arm.L", "len_forearm.L", "len_upper_arm.R", "hand_gap_mm.L", "chest_belly_max_move_mm",
        "shoulder_edge_stretch_max", "shoulder_crease_max_deg", "upper_arm_radius_ratio_min", "symmetry_err_p95_mm", "self_intersections"]
print(" | ".join(k.replace("shoulder_", "sh_") for k in keys))
for r in results:
    print(" | ".join(str(r.get(k, "")) for k in keys))
