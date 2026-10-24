"""Act 1 handover performance (scene Dust, frames 470-600): natural arms and a real grip.

Grandpa's pod slides to the middle of his palm while he lifts it (472-486) and every finger closes until it touches the
pod (per-finger contact curl, BVH-measured); the fingers continue the forearm (toward Naiwa), so the thumb, not three
fingers, is on the lens side; he turns the pod over by pronation through a thumb-up mid pose (sampled every 2 frames,
slerped: no flips), taps once, the seed falls, he turns it back the same way and draws it in to his own side (searched:
clear of his belly, soft elbow, away from Naiwa's hands). Naiwa holds the globe still until 482 and lifts it in one move;
the exchange point is 2-3 cm nearer Grandpa so Naiwa's elbow bends ~40 deg (no crease), elbow hanging down. Both pairs
of eyes follow the moved globe (every eyes_look key, micro-saccades included, shifted by the globe's displacement).
Quaternion keys stay in one hemisphere (keys 180 deg apart give a twisted, blurred flip).
Re-runnable: the first run snapshots the original keys (src/handover_v2_orig.json); later runs restore them first.
Env (tests only): HO_POLE = down | lens | downfwd (Naiwa's elbow during the exchange)."""
import bpy, math, json, os
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
R_ = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
pod = bpy.data.objects["DU_HeroLotus_Pod"]; g = bpy.data.objects["GLOBE_ROOT"]; hs = bpy.data.objects["HERO_Seed"]
F0, REL = 161, 598
POD_S = 0.60; POD_T = 0.076 * POD_S; POD_RB = 0.035 * POD_S          # pod: 4.6 cm tall, 2.1 cm base radius (64-vert frustum)
GW = (471, 598); NWW = (446, 571)                                    # key windows rewritten (Grandpa L arm / Naiwa R arm)
EYE_N = (482, 624); EYE_G = (496, 581)                               # eye-target keys shifted with the globe
ARM = lambda s: [f"hand_ik.{s}", f"elbow_pole.{s}", f"f_index.{s}", f"f_middle.{s}", f"f_ring.{s}", f"f_thumb.{s}"]
FING = ("f_index", "f_middle", "f_ring", "f_thumb")
REACH = 0.267                                                        # upper arm 0.131 + forearm 0.136 (fixed length)
up = Vector((0, 0, 1))


def fc_list(idb):
    return fcurves_of(idb.animation_data.action) if idb.animation_data and idb.animation_data.action else []


def bone_of(fc):
    return fc.data_path.split('"')[1] if fc.data_path.startswith("pose.bones") else None


def frame(f):
    sc.frame_set(f); bpy.context.view_layer.update()


# ------------------------------------------------------------------ snapshot / restore the original keys
SNAP = f"{R_}/src/handover_v2_orig.json"
GFING_EARLY = (156, 470)                                             # Grandpa's finger keys before the handover (pod held all act)
TARGETS = [("Grandpa_Rig", ARM("L"), GW), ("Naiwa_Rig", ARM("R"), NWW),
           ("Naiwa_Rig", ["eyes_look"], EYE_N), ("Grandpa_Rig", ["eyes_look"], EYE_G),
           ("Grandpa_Rig", [f"{fn}.L" for fn in FING], GFING_EARLY)]


def take_snapshot():
    d = {"keys": [], "pod_loc": list(pod.location), "seed": []}
    for rn, bones, (a, b) in TARGETS:
        for fc in fc_list(bpy.data.objects[rn]):
            if bone_of(fc) in bones:
                d["keys"].append([rn, a, b, fc.data_path, fc.array_index, [[k.co.x, k.co.y, k.interpolation, k.easing,
                                  list(k.handle_left), list(k.handle_right), k.handle_left_type, k.handle_right_type]
                                  for k in fc.keyframe_points if a - 0.5 <= k.co.x <= b + 0.5]])
    for fc in fc_list(hs):
        d["seed"].append([fc.data_path, fc.array_index, [[k.co.x, k.co.y, k.interpolation] for k in fc.keyframe_points]])
    json.dump(d, open(SNAP, "w"))
    print("handover_v2: snapshot written", SNAP)


def restore_snapshot():
    d = json.load(open(SNAP))
    for rn, a, b, path, idx, keys in d["keys"]:
        fc = next(f for f in fc_list(bpy.data.objects[rn]) if f.data_path == path and f.array_index == idx)
        for k in reversed(list(fc.keyframe_points)):
            if a - 0.5 <= k.co.x <= b + 0.5:
                fc.keyframe_points.remove(k)
        for x, y, it, ea, hl, hr, hlt, hrt in keys:
            k = fc.keyframe_points.insert(x, y, options={'FAST'})
            k.interpolation, k.easing = it, ea
            k.handle_left_type, k.handle_right_type = hlt, hrt
            k.handle_left, k.handle_right = hl, hr
        fc.update()
    ad = pod.animation_data                                          # remove location curves (an empty curve is not inert)
    if ad and ad.action:
        for L in ad.action.layers:
            for st in L.strips:
                for cb in st.channelbags:
                    for fc in [f for f in cb.fcurves if f.data_path == "location"]:
                        cb.fcurves.remove(fc)
    pod.location = d["pod_loc"]
    hs.animation_data_clear()
    for path, idx, keys in d["seed"]:
        for x, y, it in keys:
            if path.startswith("hide"):
                hs.keyframe_insert(path, frame=x)                    # not an array property: no index
            else:
                hs.keyframe_insert(path, index=idx, frame=x)
        fc = next(f for f in fc_list(hs) if f.data_path == path and f.array_index == idx)
        for (x, y, it), k in zip(keys, fc.keyframe_points):
            k.co.y = y; k.interpolation = it
        fc.update()
    print("handover_v2: original keys restored")


def top_up_snapshot():
    d = json.load(open(SNAP)); have = {(r[0], r[1], r[2]) for r in d["keys"]}; n = 0
    for rn, bones, (a, b) in TARGETS:
        if (rn, a, b) in have:
            continue
        for fc in fc_list(bpy.data.objects[rn]):
            if bone_of(fc) in bones:
                d["keys"].append([rn, a, b, fc.data_path, fc.array_index, [[k.co.x, k.co.y, k.interpolation, k.easing,
                                  list(k.handle_left), list(k.handle_right), k.handle_left_type, k.handle_right_type]
                                  for k in fc.keyframe_points if a - 0.5 <= k.co.x <= b + 0.5]]); n += 1
    if n:
        json.dump(d, open(SNAP, "w")); print("handover_v2: snapshot topped up,", n, "curves")


if os.path.exists(SNAP):
    top_up_snapshot()
    restore_snapshot()
else:
    take_snapshot()
SNAPD = json.load(open(SNAP))
frame(470)
gp = Actor("Grandpa_Rig", "Grandpa_Mouth"); nw = Actor("Naiwa_Rig", "Naiwa_Mouth")


def hand_frame(a, s):
    hw, u, n = a.palm(s)
    return hw, u, n


def q_of(u, n):
    u = u.normalized(); n = (n - n.dot(u) * u).normalized()
    return Matrix((u, n.cross(u), n)).transposed().to_quaternion()


def un_of(q):
    M = q.to_matrix()
    return M.col[0].normalized(), M.col[2].normalized()


def q_mid(q_a):
    """thumb-up mid pose of a pronation/supination from palm-up q_a: fingers kept, palm turned to the midline"""
    u, n = un_of(q_a); th = (up - up.dot(u) * u).normalized()
    return q_of(u, u.cross(th))


def ease(t):
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ read what we build on (before clearing)
ORIG_G = {}
for f in (470, 488, 505, 590):
    frame(f); hw, u, n = hand_frame(gp, "L"); ORIG_G[f] = (gp.world("hand_ik.L"), u, n)
ORIG_N = {}
for f in (505, 535, 547):
    frame(f); hw, u, n = hand_frame(nw, "R"); ORIG_N[f] = (nw.world("hand_ik.R"), u, n)
GLOBE_OLD = {}
for f in range(EYE_N[0], EYE_N[1] + 1):
    frame(f); GLOBE_OLD[f] = g.matrix_world.translation.copy()
_shell = bpy.data.objects["GL_Shell"]
_xs = [(_shell.matrix_world @ Vector(c_)).x for c_ in _shell.bound_box]
GLOBE_R = (max(_xs) - min(_xs)) / 2
NW445 = {(fc.data_path, fc.array_index): fc.evaluate(445) for fc in fc_list(nw.rig) if bone_of(fc) in ARM("R")}

# ------------------------------------------------------------------ clear the arm windows
for rn, bones, (a, b) in TARGETS[:2]:
    for fc in fc_list(bpy.data.objects[rn]):
        if bone_of(fc) in bones:
            for k in reversed(list(fc.keyframe_points)):
                if a - 0.5 <= k.co.x <= b + 0.5:
                    fc.keyframe_points.remove(k)
            fc.update()

# ------------------------------------------------------------------ Naiwa: still until 482, one lift; exchange point nearer Grandpa
for (path, idx), v in NW445.items():
    fc = next(f for f in fc_list(nw.rig) if f.data_path == path and f.array_index == idx)
    fc.keyframe_points.insert(482, v); fc.update()
for rn, a, b, path, idx, keys in SNAPD["keys"]:                      # fingers + thumb wrap of the exchange, unchanged
    if rn == "Naiwa_Rig" and path.split('"')[1].startswith("f_") and a == NWW[0]:
        fc = next(f for f in fc_list(nw.rig) if f.data_path == path and f.array_index == idx)
        for x, y, it, *_ in keys:
            if x > 496:
                fc.keyframe_points.insert(x, y).interpolation = it
        fc.update()
frame(528)
SN = nw.world("upper_arm.R"); SG = gp.world("upper_arm.L")
toG = (SG - SN) * Vector((1, 1, 0)); toG.normalize()


def at_dist(p, d):
    """slide p along toG until it is d from Naiwa's shoulder"""
    lo, hi = -0.10, 0.10
    for _ in range(40):
        m = (lo + hi) / 2
        if (p + toG * m - SN).length < d:
            lo = m
        else:
            hi = m
    return p + toG * lo


D_EX, D_BACK = 0.250, 0.236                                          # elbow ~40 deg / ~55 deg
W_EX = at_dist(ORIG_N[505][0], D_EX)
frame(572); W572 = nw.world("hand_ik.R")
W_BACK = W_EX.lerp(W572, 0.40)                                       # draws it in toward his own front (the 572 pose)
W_BACK = SN + (W_BACK - SN).normalized() * min((W_BACK - SN).length, 0.95 * REACH)   # elbow ~35 deg, not locked
POLES = {"down": Vector((0.02, 0.06, -0.60)), "lens": Vector((-0.10, -0.60, -0.10)), "downfwd": Vector((-0.05, -0.30, -0.52))}
PK = os.environ.get("HO_POLE", "down"); POLE = SN + POLES[PK]
for f_, w_ in ((505, W_EX), (535, W_EX), (547, W_BACK)):
    frame(f_); nw.hand("R", f_, w_, ORIG_N[f_][1], ORIG_N[f_][2], elbow_world=POLE)
print("naiwa: exchange moved %.1f cm toward Grandpa; 547 at %.0f %% reach; elbow pole %s" % (
    (W_EX - ORIG_N[505][0]).length * 100, (W_BACK - SN).length / REACH * 100, PK))
frame(528)
GC = g.matrix_world.translation.copy()
PC = GC + Vector((0, 0, GLOBE_R + POD_T / 2 + 0.045))                # the pod's centre while tipped (as in shots_act1)
STEP = Vector((math.cos(math.radians(10.0)), math.sin(math.radians(10.0)), 0)) * 0.045

# ------------------------------------------------------------------ Grandpa: the pod to the middle of the palm, then the grip
body_g = bpy.data.objects["Grandpa_Body"]; body_n = bpy.data.objects["Naiwa_Body"]


def groups_of(body):
    nm = {gg.index: gg.name for gg in body.vertex_groups}
    return [nm[max(v.groups, key=lambda gg: gg.weight).group] if v.groups else "" for v in body.data.vertices]


GV = groups_of(body_g); NV = groups_of(body_n)


def body_mesh(body):
    subs = [m for m in body.modifiers if m.type == 'SUBSURF']; was = [m.show_viewport for m in subs]
    for m in subs:
        m.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
    V = [body.matrix_world @ v.co for v in me.vertices]; P = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    for m, w in zip(subs, was):
        m.show_viewport = w
    return V, P


def obj_bvh(o):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); pe = o.evaluated_get(dg); pm = pe.to_mesh()
    t = BVHTree.FromPolygons([o.matrix_world @ v.co for v in pm.vertices], [tuple(p.vertices) for p in pm.polygons])
    pe.to_mesh_clear(); return t


def part_bvh(V, P, G, pred):
    return BVHTree.FromPolygons(V, [p for p in P if all(i < len(G) and pred(G[i]) for i in p)])


frame(488)
hw, u, n = hand_frame(gp, "L"); b = n.cross(u).normalized(); ht = gp.world("hand.L", tail=True); c = (hw + ht) / 2
d0 = pod.matrix_world.translation - c
axis = c + u * 0.004 + b * (-0.006)                                  # the middle of the palm, a hair toward the little finger
V, P = body_mesh(body_g)
hv = [V[i] for i in range(min(len(V), len(GV))) if GV[i] == "hand.L"]
foot = [v for v in hv if ((v - axis) - n * (v - axis).dot(n)).length < POD_RB * 1.1]
h = max(((v - axis).dot(n) for v in foot), default=0.02)
M = pod.matrix_world.copy(); M.translation = axis + n * (h + POD_T / 2 - 0.004)    # base 4 mm into the palm's soft surface
pod.matrix_world = M; bpy.context.view_layer.update()                # a static seat in the hand bone: the whole act
d1 = pod.matrix_world.translation - c
print("pod in hand: thumb-side offset %.1f -> %.1f cm" % (d0.dot(b) * 100, d1.dot(b) * 100))


def set_finger(a, s, fn, deg, f=None):
    p = a.pb[f"{fn}.{s}"]; p.rotation_mode = 'QUATERNION'
    p.rotation_quaternion = Quaternion(Vector((1, 0, 0)), math.radians(-deg))
    if f is not None:
        p.keyframe_insert("rotation_quaternion", frame=f)


def contact_curl(fn, gap=0.003):
    """largest curl (deg) at which this finger is still >= gap from the pod (the others held open)"""
    pb = obj_bvh(pod); lo, hi = 0.0, 80.0
    for m in FING:
        set_finger(gp, "L", m, 2)

    def clear_(deg):
        set_finger(gp, "L", fn, deg)
        V, P = body_mesh(body_g)
        idx = [i for i in range(min(len(V), len(GV))) if GV[i] == f"{fn}.L"]
        if part_bvh(V, P, GV, lambda gn: gn == f"{fn}.L").overlap(pb):
            return False
        return min(pb.find_nearest(V[i])[3] for i in idx) >= gap
    if clear_(hi):
        return hi
    for _ in range(9):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if clear_(mid) else (lo, mid)
    return lo


GRIP = {fn: round(contact_curl(fn), 1) for fn in FING}
print("grip (contact curls, deg):", GRIP)
OPEN = {"f_index": 2.0, "f_middle": 2.1, "f_ring": 1.9, "f_thumb": 1.2}
for fn in FING:                                                      # he holds it in a closed hand from the start of the act
    fc0 = next(f for f in fc_list(gp.rig) if f.data_path == f'pose.bones["{fn}.L"].rotation_quaternion' and f.array_index == 0)
    for x in sorted({round(k.co.x) for k in fc0.keyframe_points if GFING_EARLY[0] - 0.5 <= k.co.x <= GFING_EARLY[1] + 0.5}):
        set_finger(gp, "L", fn, GRIP[fn], x)
print("grip keyed on the earlier finger keys", GFING_EARLY)


# ------------------------------------------------------------------ Grandpa: hand orientations along the forearm
def along_arm(f, pos, fwd=0.25, dz=0.0):
    """finger direction continuing the line shoulder -> wrist (no sideways wrist bend), a little toward the lens"""
    frame(f); sh = gp.world("upper_arm.L")
    d = (pos - sh) * Vector((1, 1, 0)); d.normalize()
    return (d + Vector((0, -fwd, dz))).normalized()


U_DN = along_arm(528, PC, fwd=0.25, dz=-0.25)
Q_DN = q_of(U_DN, Vector((0, -0.35, -1)).normalized())              # palm down, fingers along the forearm; mouth a little to the lens
U_UP = along_arm(505, PC, fwd=0.25, dz=0.05)
Q_UP = q_of(U_UP, up)                                                # the same hand before the turn, palm up
Q_MID = q_mid(Q_UP)
Q_MID_B = q_mid(Q_UP)                                                # (on the way back the same thumb-up pose)


def g_hand(f, pos, q):
    frame(f); u_, n_ = un_of(q); gp.hand("L", f, pos, u_, n_)


TIP = PC + Vector((0, 0, 0.06))
for it_ in range(8):
    g_hand(528, TIP, Q_DN)
    err = PC - pod.matrix_world.translation; TIP = TIP + err
    if err.length < 0.002:
        break
g_hand(528, TIP, Q_DN)
print("tip solve: residual %.1f mm (%d it), wrist miss %.1f mm, reach %.0f %%" % (
    (PC - pod.matrix_world.translation).length * 1000, it_ + 1, (gp.world("hand.L") - TIP).length * 1000,
    (TIP - gp.world("upper_arm.L")).length / REACH * 100))


# the empty pod goes back to his own side: searched in his body frame (clear of the belly, soft elbow, away from Naiwa's hand)
def find_hold(f, z_lo, z_hi):
    frame(f); sh = gp.world("upper_arm.L"); nh = nw.world("hand.R"); best = None
    for r_lo, r_hi, clr in ((0.80, 0.93, 0.075), (0.78, 0.95, 0.07), (0.75, 0.97, 0.06)):      # relaxed only if needed
        for x in [0.12 + 0.02 * i for i in range(11)]:
            for y in [-0.34 + 0.02 * j for j in range(12)]:
                for z in [z_lo + 0.02 * k for k in range(int(round((z_hi - z_lo) / 0.02)) + 1)]:
                    p = gp.cw((x, y, z)); r = (p - sh).length / REACH
                    if not (r_lo <= r <= r_hi) or (gp.clear_body(p, clr) - p).length > 1e-4:
                        continue
                    score = (p - nh).length - 0.5 * abs(r - 0.87) - 0.2 * x
                    if best is None or score > best[0]:
                        best = (score, p, (x, y, z), r)
        if best:
            break
    print("hold @%d: local (%.2f, %.2f, %.2f), reach %.0f %%, %.1f cm from Naiwa's hand (limits %.2f-%.2f, clear %.3f)" % (
        f, *best[2], best[3] * 100, (best[1] - nh).length * 100, r_lo, r_hi, clr))
    return best[1]


HOLD1 = find_hold(562, 0.62, 0.72); HOLD2 = find_hold(582, 0.58, 0.68)
frame(590); sh590 = gp.world("upper_arm.L"); d590 = ORIG_G[590][0] - sh590
P590 = sh590 + d590.normalized() * min(d590.length, 0.93 * REACH)
Q_HOLD = q_of(along_arm(562, HOLD1, fwd=0.6, dz=0.05), up)
Q590 = q_of(ORIG_G[590][1], ORIG_G[590][2])
P470, Q470 = ORIG_G[470][0], q_of(ORIG_G[470][1], ORIG_G[470][2])
frame(488); P488 = ORIG_G[488][0]; Q488 = q_of(ORIG_G[488][1], ORIG_G[488][2])
P505 = TIP - Vector((0, 0, 0.03)) - STEP * 0.4


def lerp_d(a, b_, t):
    return {k: a[k] + (b_[k] - a[k]) * t for k in a}


def g_pose(f, pos, q, curls):
    g_hand(f, pos, q)
    for fn in FING:
        set_finger(gp, "L", fn, curls[fn], f)


def g_move(fa, fb, pa, pb_, qa, qb, ca, cb, via=None, arc=0.0, step=2):
    for f in list(range(fa, fb, step)) + [fb]:
        t = ease((f - fa) / (fb - fa))
        q = qa.slerp(qb, t) if via is None else (qa.slerp(via, t * 2) if t < 0.5 else via.slerp(qb, t * 2 - 1))
        g_pose(f, pa.lerp(pb_, t) + up * arc * math.sin(math.pi * t), q, lerp_d(ca, cb, t))


z_ = lambda dz: Vector((0, 0, dz))
g_move(470, 488, P470, P488, Q470, Q488, GRIP, GRIP)                  # lifts it on his own side
g_move(488, 505, P488, P505, Q488, Q_UP, GRIP, GRIP)                  # carries it over the globe, fingers toward Naiwa
g_move(505, 521, P505, TIP, Q_UP, Q_DN, GRIP, GRIP, via=Q_MID, arc=0.012)     # turns it over (pronation, thumb up mid-way)
g_move(521, 524, TIP, TIP + z_(0.010), Q_DN, Q_DN, GRIP, GRIP, step=1)        # one small tap
g_move(524, 526, TIP + z_(0.010), TIP - z_(0.002), Q_DN, Q_DN, GRIP, GRIP, step=1)
g_move(526, 529, TIP - z_(0.002), TIP, Q_DN, Q_DN, GRIP, GRIP, step=1)
g_pose(536, TIP, Q_DN, GRIP)                                          # holds while the seed sinks
frame(540); toGp = (gp.world("upper_arm.L") - TIP) * Vector((1, 1, 0)); toGp.normalize()
LIFT = TIP + z_(0.040) + toGp * 0.03                                  # straight up off the globe first
frame(553); OVER = gp.clear_body(LIFT.lerp(HOLD1, 0.5), 0.13)        # half way down to his side, the pod clear of his chest
g_move(536, 544, TIP, LIFT, Q_DN, Q_DN, GRIP, GRIP)
g_move(544, 553, LIFT, OVER, Q_DN, Q_MID_B, GRIP, GRIP)              # turns it back (thumb up) while drawing it in
g_move(553, 562, OVER, HOLD1, Q_MID_B, Q_HOLD, GRIP, GRIP)
g_move(562, 582, HOLD1, HOLD2, Q_HOLD, Q_HOLD, GRIP, GRIP, step=3)
g_move(582, 590, HOLD2, P590, Q_HOLD, Q590, GRIP, GRIP)


def tidy_quats(rig, bones, win):
    """same quaternion hemisphere as the previous key (else the long way round); linear between the dense samples"""
    bucket = {}
    for fc in fc_list(rig):
        bn = bone_of(fc)
        if bn in bones and fc.data_path.endswith("rotation_quaternion"):
            bucket.setdefault(bn, {})[fc.array_index] = fc
    for bn, comps in bucket.items():
        prev = None
        for x in sorted({round(k.co.x, 3) for k in comps[0].keyframe_points}):
            q = Quaternion([comps[i].evaluate(x) for i in range(4)])
            if prev is not None and q.dot(prev) < 0 and win[0] <= x <= win[1]:
                for i in range(4):
                    for k in comps[i].keyframe_points:
                        if abs(k.co.x - x) < 1e-3:
                            k.co.y = -k.co.y; k.handle_left.y = -k.handle_left.y; k.handle_right.y = -k.handle_right.y
                q = -q
            prev = q
        for fc in comps.values():
            fc.update()


tidy_quats(gp.rig, ARM("L"), GW); tidy_quats(nw.rig, ARM("R"), NWW)
for fc in fc_list(gp.rig):
    if bone_of(fc) in ARM("L"):
        for k in fc.keyframe_points:
            if GW[0] <= k.co.x <= GW[1]:
                k.interpolation = 'LINEAR'
        fc.update()

# ------------------------------------------------------------------ eyes follow the moved globe (every key, saccades included)
GLOBE_NEW = {}
for f in range(EYE_N[0], EYE_N[1] + 1):
    frame(f); GLOBE_NEW[f] = g.matrix_world.translation.copy()


def shift_eyes(a, win, delta_of):
    fs = sorted({round(k.co.x) for fc in fc_list(a.rig) if fc.data_path == 'pose.bones["eyes_look"].location'
                 for k in fc.keyframe_points if win[0] <= k.co.x <= win[1]})
    for f in fs:
        frame(f); w = a.world("eyes_look")
        a.ctrl("eyes_look", f, world=w + delta_of(f))
    return len(fs)


nN = shift_eyes(nw, EYE_N, lambda f: GLOBE_NEW[f] - GLOBE_OLD[f])
dG = GLOBE_NEW[528] - GLOBE_OLD[528]
nG = shift_eyes(gp, EYE_G, lambda f: dG * min(1.0, max(0.0, (f - EYE_G[0]) / 7.0)))
print("eyes: %d Naiwa keys, %d Grandpa keys shifted (globe moved %.1f cm at 528)" % (nN, nG, dG.length * 100))

# ------------------------------------------------------------------ the seed falls after the tap; the empty pod is released at 598
frame(526)
mouth = pod.matrix_world.translation + (pod.matrix_world.to_3x3().normalized() @ Vector((0, 0, 1))) * (POD_T / 2)
frame(534); gc_ = g.matrix_world.translation.copy()
hs.animation_data_clear()
key_obj(hs, F0, loc=(0, 0, -50), hide=True)
key_obj(hs, 526, loc=mouth, hide=False)
for f_, t in ((526, 0.0), (528, 0.3), (530, 0.6), (533, 1.0)):     # lands at 533 (frame 534 holds the hide position:
    key_obj(hs, f_, loc=mouth.lerp(gc_ + Vector((0, 0, 0.01)), t * t))   # a landing key there would be overwritten)
key_obj(hs, 534, hide=True); key_obj(hs, 534, loc=(0, 0, -50))
for fc in fc_list(hs):
    for k in fc.keyframe_points:
        if fc.data_path.startswith("hide") or k.co.x in (161, 533):
            k.interpolation = 'CONSTANT'


def release_pod():
    """(as shots_act1) a free copy takes over at the release frame, falls, bounces once, rolls still"""
    frame(REL); M = pod.matrix_world.copy()
    drop = bpy.data.objects["DU_HeroLotus_PodDrop"]
    drop.animation_data_clear(); drop.parent = None; drop.constraints.clear()
    l0, r0, s0 = M.to_translation(), M.to_euler(), M.to_scale()
    drop.rotation_mode = 'XYZ'; drop.scale = s0
    key_obj(drop, 1, hide=True); key_obj(drop, REL, hide=True); key_obj(drop, REL + 1, hide=False)
    for fc_ in fc_list(drop):
        if fc_.data_path.startswith("hide"):
            for k in fc_.keyframe_points:
                k.interpolation = 'CONSTANT'
    key_obj(drop, REL + 1, loc=l0, rot=r0)
    drop_at = gp.cw((0.36, -0.30, 0.0)); ground = Vector((drop_at.x, drop_at.y, POD_T / 2))
    for f, zz, rx, ry in ((REL + 6, l0.z * 0.55, r0.x + 0.6, r0.y + 0.2), (REL + 10, POD_T / 2 + 0.005, r0.x + 1.3, r0.y + 0.5),
                          (REL + 13, POD_T / 2 + 0.04, r0.x + 1.55, r0.y + 0.6), (REL + 16, POD_T / 2, r0.x + 1.75, r0.y + 0.7),
                          (REL + 24, POD_T / 2, r0.x + 1.9, r0.y + 0.72)):
        k_ = min(1.0, (f - REL) / 24.0 * 1.6)
        key_obj(drop, f, loc=(l0.x + (ground.x - l0.x) * k_, l0.y + (ground.y - l0.y) * k_, zz), rot=(rx, ry, r0.z))


release_pod()

# ------------------------------------------------------------------ checks: hands / pod / globe / bodies never pass through each other
rows = []
for f in sorted(set(range(482, 600, 4)) | set(range(540, 568, 2))):
    frame(f)
    Vg, Pg = body_mesh(body_g); Vn, Pn = body_mesh(body_n)
    g_hand_ = part_bvh(Vg, Pg, GV, lambda s: s.endswith(".L") and s.startswith(("hand", "f_")))
    g_torso = part_bvh(Vg, Pg, GV, lambda s: s.startswith(("spine", "hips", "head")))
    n_hand = part_bvh(Vn, Pn, NV, lambda s: s.endswith(".R") and s.startswith(("hand", "f_")))
    n_arm = part_bvh(Vn, Pn, NV, lambda s: s.endswith(".R") and s.startswith(("upper_arm", "forearm")))
    n_torso = part_bvh(Vn, Pn, NV, lambda s: s.startswith(("spine", "hips", "head")))
    pb, gb = obj_bvh(pod), obj_bvh(_shell)
    hits = {k: len(x.overlap(y)) for k, (x, y) in {
        "Ghand-Nhand": (g_hand_, n_hand), "pod-Nhand": (pb, n_hand), "pod-globe": (pb, gb), "Ghand-globe": (g_hand_, gb),
        "globe-Gtorso": (gb, g_torso), "pod-Gtorso": (pb, g_torso), "Ghand-Ntorso": (g_hand_, n_torso),
        "Narm-Ntorso": (n_arm, n_torso)}.items()}
    bad = {k: v for k, v in hits.items() if v}
    if bad:
        rows.append(f"{f}: {bad}")
print("contact check (482-598 every 4):", "clean" if not rows else "\n  " + "\n  ".join(rows))
frame(530)
