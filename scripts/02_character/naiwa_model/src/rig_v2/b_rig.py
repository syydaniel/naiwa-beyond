"""Base animation rig for Naiwa: first step of rig_all.sh. fix_rig.py then rebuilds the limb chains with fixed
length, adds the shoulder helpers and loads the weights from weights.py.

* all four limbs + one bone per digit of the SDF hand, head, spine, hips, root
* arms & legs: FK/IK switch (custom props ik_arm.L/R, ik_leg.L/R)
* limbs at this stage: hidden MCH IK chain with IK stretch; deform bones follow with Stretch To (no volume
  change: limbs get longer but keep their thickness)
* B-bones on torso/limbs for smooth bends
* skin weights computed procedurally from the SDF part fields (smooth, predictable) instead of bone heat
"""
import bpy, json, math
import numpy as np
from mathutils import Vector, Matrix

D = "~/naiwa_model_work"
MM = 0.001
B = json.load(open(f"{D}/rig.json"))
G = json.load(open(f"{D}/rig_geo.json"))
body = bpy.data.objects["Naiwa_Body"]
col = bpy.data.collections["Naiwa"]
PARTS = [bpy.data.objects[n] for n in ("Naiwa_Eye.L", "Naiwa_Eye.R", "Naiwa_Mouth", "Naiwa_Lid.L", "Naiwa_Lid.R")]
MET = json.load(open(f"{D}/sdf_meta.json"))


def eye_frame(sg):
    E = Vector(MET["eye"]["E"]) * MM; g = Vector(MET["eye"]["g"])
    E.x *= sg; g.x *= sg
    g.normalize()
    up = (Vector((0, 0, 1)) - g * g.z).normalized()
    return E, g, up.cross(g).normalized()
SIDES = (("L", 1), ("R", -1))


def activate(ob):
    bpy.context.view_layer.update()
    for o in list(bpy.context.view_layer.objects):
        if o is not None and o.select_get():
            o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)


if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')
old = bpy.data.objects.get("Naiwa_Rig")
if old:
    old.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    for ch in list(old.children):
        mw = ch.matrix_world.copy(); ch.parent = None; ch.matrix_world = mw
    bpy.data.objects.remove(old, do_unlink=True)
for m in list(body.modifiers):
    if m.type == 'ARMATURE':
        body.modifiers.remove(m)
body.vertex_groups.clear()
body.parent = None
for ob in PARTS:
    mw = ob.matrix_world.copy(); ob.parent = None; ob.matrix_world = mw

# ------------------------------------------------------------------ armature
arm = bpy.data.armatures.new("Naiwa_Rig")
rig = bpy.data.objects.new("Naiwa_Rig", arm)
col.objects.link(rig)
rig.show_in_front = True
arm.display_type = 'BBONE'
activate(rig)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.edit_bones


def add(name, h, t, parent, deform=True, connect=False):
    b = eb.new(name)
    b.head, b.tail = Vector(h) * MM, Vector(t) * MM
    b.use_deform = deform
    if parent:
        b.parent = eb[parent]
        b.use_connect = connect and (eb[parent].tail - b.head).length < 1e-7
    return b


def mir(v):
    return [-v[0], v[1], v[2]]


for name, (h, t, par) in B.items():
    add(name, h, t, par, deform=(name != "root"), connect=True)
for name, (h, t, par) in B.items():
    if name.endswith(".L"):
        add(name[:-2] + ".R", mir(h), mir(t), par[:-2] + ".R" if par and par.endswith(".L") else par, connect=True)

add("body_ctrl", [0, 35, 60], [0, 50, 60], "root", deform=False)
# face: eye aim + upper lids
look_pts = []
for s, sg in SIDES:
    E, g, xa = eye_frame(sg)
    for nm, h, t in ((f"eye.{s}", E, E + g * 0.008), (f"lid.{s}", E, E + xa * 0.008)):
        b = eb.new(nm); b.head, b.tail = h, t; b.use_deform = False; b.parent = eb["head"]
    T = E + g * 0.11
    b = eb.new(f"eye_target.{s}"); b.head, b.tail = T, T + Vector((0, 0, 0.006)); b.use_deform = False
    look_pts.append(T)
lk = (look_pts[0] + look_pts[1]) / 2
b = eb.new("eyes_look"); b.head, b.tail = lk, lk + Vector((0, 0, 0.012)); b.use_deform = False
b.parent = eb["head"]
for s, _ in SIDES:
    eb[f"eye_target.{s}"].parent = eb["eyes_look"]
eb["hips"].parent = eb["body_ctrl"]
for s, sg in SIDES:
    X = lambda v: [v[0] * sg, v[1], v[2]]
    # controls
    ank = B["foot.L"][0]
    add(f"leg_ik.{s}", X(ank), X([ank[0], ank[1] + 18, ank[2]]), "root", deform=False)
    kn = B["shin.L"][0]
    add(f"knee_pole.{s}", X([kn[0], kn[1] - 45, kn[2]]), X([kn[0], kn[1] - 53, kn[2]]), "root", deform=False)
    wr, ht = np.array(B["hand.L"][0]), np.array(B["hand.L"][1])
    add(f"hand_ik.{s}", X(wr.tolist()), X((wr + (ht - wr) * 2.2).tolist()), "root", deform=False)
    el = B["forearm.L"][0]
    add(f"elbow_pole.{s}", X([el[0], el[1] + 45, el[2]]), X([el[0], el[1] + 53, el[2]]), "root", deform=False)
    # hidden IK chains (MCH) that the deform bones follow
    for n, par in ((f"upper_arm", f"shoulder.{s}"), (f"forearm", f"MCH-upper_arm.{s}"),
                   (f"thigh", "hips"), (f"shin", f"MCH-thigh.{s}")):
        src = eb[f"{n}.{s}"]
        m = eb.new(f"MCH-{n}.{s}")
        m.head, m.tail, m.roll = src.head.copy(), src.tail.copy(), 0
        m.use_deform = False
        m.parent = eb[par]
        m.use_connect = n in ("forearm", "shin")
    eb[f"foot.{s}"].use_connect = False
    eb[f"foot.{s}"].parent = eb[f"leg_ik.{s}"]
bpy.ops.armature.select_all(action='SELECT')
bpy.ops.armature.calculate_roll(type='GLOBAL_POS_Z')
for n in ("hips", "spine", "upper_arm.L", "forearm.L", "upper_arm.R", "forearm.R",
          "thigh.L", "shin.L", "thigh.R", "shin.R"):
    eb[n].bbone_segments = 6
for s, _ in SIDES:
    for n in (f"hand.{s}", f"forearm.{s}", f"shin.{s}", f"shoulder.{s}", f"thigh.{s}"):
        eb[n].inherit_scale = 'NONE'     # stretched parents do not inflate their children
bpy.ops.object.mode_set(mode='POSE')

for s, _ in SIDES:
    for key, desc in (("ik_arm", "arm: 0 = FK, 1 = IK (stretchy rubber arm)"),
                      ("ik_leg", "leg: 0 = FK, 1 = IK (stretchy rubber leg)")):
        rig[f"{key}.{s}"] = 1.0
        rig.id_properties_ui(f"{key}.{s}").update(min=0.0, max=1.0, description=desc)


def drive(con, prop):
    dr = con.driver_add("influence").driver
    dr.type = 'AVERAGE'
    v = dr.variables.new(); v.name = "ik"; v.type = 'SINGLE_PROP'
    v.targets[0].id = rig; v.targets[0].data_path = f'["{prop}"]'


pbs = rig.pose.bones
rest = {b.name: b.matrix.copy() for b in pbs}


def mat_err(names):
    return sum(sum(abs(x) for row in (pbs[n].matrix - rest[n]) for x in row) for n in names)


for s, _ in SIDES:
    for up, lo, tgt, pole, prop in (("upper_arm", "forearm", "hand_ik", "elbow_pole", "ik_arm"),
                                    ("thigh", "shin", "leg_ik", "knee_pole", "ik_leg")):
        mu, ml = f"MCH-{up}.{s}", f"MCH-{lo}.{s}"
        ik = pbs[ml].constraints.new('IK')
        ik.target, ik.subtarget = rig, f"{tgt}.{s}"
        ik.pole_target, ik.pole_subtarget = rig, f"{pole}.{s}"
        ik.chain_count, ik.use_stretch = 2, True
        pbs[mu].ik_stretch = pbs[ml].ik_stretch = 0.1
        best = None
        for ang in np.arange(-180, 180.1, 2.0):
            ik.pole_angle = math.radians(ang)
            bpy.context.view_layer.update()
            e = mat_err([mu, ml])
            if best is None or e < best[0]:
                best = (e, ang)
        for ang in np.arange(best[1] - 2, best[1] + 2.01, 0.1):
            ik.pole_angle = math.radians(ang)
            bpy.context.view_layer.update()
            e = mat_err([mu, ml])
            if e < best[0]:
                best = (e, ang)
        ik.pole_angle = math.radians(best[1])
        print("IK", ml, "pole", round(best[1], 1), "residual", round(best[0], 5))
        # deform bones follow the MCH chain: aim + stretch length only (keeps thickness, like rubber)
        for dn, tgt_bone, ht in ((f"{up}.{s}", ml, 0.0), (f"{lo}.{s}", ml, 1.0)):
            if dn.startswith("forearm") or dn.startswith("shin"):
                cl = pbs[dn].constraints.new('COPY_LOCATION')
                cl.target, cl.subtarget = rig, ml
                drive(cl, f"{prop}.{s}")
            st = pbs[dn].constraints.new('STRETCH_TO')
            st.target, st.subtarget, st.head_tail = rig, tgt_bone, ht
            st.volume = 'NO_VOLUME'
            st.keep_axis = 'PLANE_Z'
            drive(st, f"{prop}.{s}")
    # hand follows the IK control's rotation in IK mode
    cr = pbs[f"hand.{s}"].constraints.new('COPY_ROTATION')
    cr.target, cr.subtarget = rig, f"hand_ik.{s}"
    cr.mix_mode = 'REPLACE'
    cr.target_space = cr.owner_space = 'WORLD'
    drive(cr, f"ik_arm.{s}")
    # MCH hand_ik must start aligned with the rest hand for the copy-rotation to be neutral
for s, sg in SIDES:
    dt = pbs[f"eye.{s}"].constraints.new('DAMPED_TRACK')
    dt.target, dt.subtarget, dt.track_axis = rig, f"eye_target.{s}", 'TRACK_Y'
    rig[f"blink.{s}"] = 0.0
    rig.id_properties_ui(f"blink.{s}").update(min=0.0, max=1.0, description="upper lid: 0 open, 0.5 squint, 1 closed")
    pbs[f"lid.{s}"].rotation_mode = 'XYZ'
for n in ("hips", "spine"):
    c = pbs[n].constraints.new('MAINTAIN_VOLUME')
    c.mode, c.free_axis, c.owner_space = 'STRICT', 'SAMEVOL_Y', 'LOCAL'
bpy.context.view_layer.update()
print("rest-pose drift after constraints:",
      round(mat_err([n for n in rest if not n.startswith("MCH")]), 5))
bpy.ops.object.mode_set(mode='OBJECT')

# hand_ik rest orientation == hand rest orientation (so Copy Rotation is identity at rest)
bpy.ops.object.mode_set(mode='EDIT')
for s, _ in SIDES:
    h, c = eb[f"hand.{s}"], eb[f"hand_ik.{s}"]
    c.head = h.head.copy()
    c.tail = h.head + (h.tail - h.head) * 2.2
    c.roll = h.roll
bpy.ops.object.mode_set(mode='OBJECT')

for cname, pred in (("Body", lambda b: b.use_deform and not b.name.startswith("f_")),
                    ("Fingers", lambda b: b.name.startswith("f_")),
                    ("Controls", lambda b: not b.use_deform and not b.name.startswith("MCH")),
                    ("MCH", lambda b: b.name.startswith("MCH"))):
    bc = arm.collections.new(cname)
    for b in arm.bones:
        if pred(b):
            bc.assign(b)
arm.collections["MCH"].is_visible = False

# ------------------------------------------------------------------ procedural skin weights
me = body.data
nv = len(me.vertices)
co = np.empty(nv * 3); me.vertices.foreach_get("co", co)
p = co.reshape(-1, 3) / MM


def attr(name):
    a = np.empty(nv, np.float32); me.attributes[name].data.foreach_get("value", a); return a.astype(float)


dT, dA, dL = attr("dT"), attr("dA"), attr("dL")


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def softmax(ds, tau):
    ds = np.stack(ds)
    e = np.exp(-(ds - ds.min(0)) / tau)
    return e / e.sum(0)


# family ownership: tighter at the armpit (no webbing when the arm is raised), softer at the hips
eA = np.exp(np.clip(-(dA - dT) / 1.3, -50, 50))
eL = np.exp(np.clip(-(dL - dT) / 2.5, -50, 50))
wT, wA, wL = 1 / (1 + eA + eL), eA / (1 + eA + eL), eL / (1 + eA + eL)
W = {}


def put(name, w):
    W[name] = W.get(name, 0) + w


# torso family: hips / spine / head along z
z = p[:, 2]
w_head = sstep(122, 142, z)
w_hips = 1 - sstep(64, 92, z)
w_spine = np.clip(1 - w_head - w_hips, 0, 1)
put("head", wT * w_head); put("spine", wT * w_spine); put("hips", wT * w_hips)


def seg_param(pts, P0):
    """closest point on polyline -> (global param, distance)"""
    best_d = np.full(len(pts), np.inf); best_s = np.zeros(len(pts))
    for i in range(len(P0) - 1):
        a, b = np.array(P0[i]), np.array(P0[i + 1])
        ab = b - a
        t = np.clip(((pts - a) @ ab) / (ab @ ab), 0, 1)
        d = np.linalg.norm(pts - (a + t[:, None] * ab), axis=1)
        m = d < best_d
        best_d[m], best_s[m] = d[m], i + t[m]
    return best_s, best_d


for s, sg in SIDES:
    side = np.sign(p[:, 0]) == sg
    q = p * np.array([sg, 1, 1])                 # mirror right side onto left-side geometry
    # ---- arm: shoulder | upper_arm | forearm | hand | fingers
    path = G["arm"]
    sp, _ = seg_param(q, path)
    wrist, u = np.array(path[-1]), np.array(G["u"])
    beyond = (q - wrist) @ u                     # mm past the wrist along the hand
    w_hand = sstep(-2.5, 2.0, beyond)
    w_sh = 1 - sstep(0.55, 1.15, sp)
    w_fa = sstep(1.75, 2.25, sp)
    w_ua = np.clip(1 - w_sh - w_fa, 0, 1)
    arm_w = np.stack([w_sh, w_ua, w_fa]) * (1 - w_hand)
    fing = np.zeros((5, nv)); fd = np.full((5, nv), np.inf)
    for i, (nm, a, b, r) in enumerate(G["digits"]):
        a, b = np.array(a), np.array(b)
        ab = b - a
        t = ((q - a) @ ab) / (ab @ ab)
        d = np.linalg.norm(q - (a + np.clip(t, 0, 1)[:, None] * ab), axis=1)
        fd[i] = d
        fing[i] = sstep(-0.05, 0.3, t)           # from the knuckle outward
    nearest = np.argmin(fd, 0)
    close = sstep(r + 3.0, r + 1.0, fd.min(0))
    fw = np.zeros((5, nv))
    fw[nearest, np.arange(nv)] = fing[nearest, np.arange(nv)] * close
    fsum = fw.sum(0)
    wa = wA * side
    for nm, w in zip(("shoulder", "upper_arm", "forearm"), arm_w):
        put(f"{nm}.{s}", wa * w)
    put(f"hand.{s}", wa * w_hand * (1 - fsum))
    for i, (nm, *_rest) in enumerate(G["digits"]):
        put(f"f_{nm}.{s}", wa * w_hand * fw[i])
    # ---- leg: thigh | shin | foot | toe ; top of the thigh shares with the hips
    wl = wL * side
    hip, knee, ank, ball, fwd = (np.array(G[k]) for k in ("hip", "knee", "ankle", "ball", "fwd"))
    w_foot_zone = 1 - sstep(12.0, 17.0, z)
    w_toe = sstep(-3.0, 3.0, (q - ball) @ fwd) * w_foot_zone
    w_foot = w_foot_zone - w_toe
    w_shin = (1 - w_foot_zone) * (1 - sstep(24.0, 31.0, z))
    w_thigh_all = (1 - w_foot_zone) * sstep(24.0, 31.0, z)
    w_hipshare = sstep(38.0, 50.0, z)
    put(f"toe.{s}", wl * w_toe); put(f"foot.{s}", wl * w_foot); put(f"shin.{s}", wl * w_shin)
    put(f"thigh.{s}", wl * w_thigh_all * (1 - w_hipshare)); put("hips", wl * w_thigh_all * w_hipshare)

tot = sum(W.values())
print("weight sum min/max before normalise", round(float(tot.min()), 3), round(float(tot.max()), 3))
for name, w in W.items():
    w = w / np.maximum(tot, 1e-6)
    vg = body.vertex_groups.new(name=name)
    idx = np.nonzero(w > 1e-3)[0]
    for i in idx:
        vg.add([int(i)], float(w[i]), 'REPLACE')

mod = body.modifiers.new("Armature", 'ARMATURE')
mod.object = rig
mod.use_deform_preserve_volume = False       # linear skinning: DQS does not like stretch scale
mods = body.modifiers
mods.move(len(mods) - 1, 0)
body.parent = rig
body.matrix_parent_inverse = rig.matrix_world.inverted()
BONE_OF = {"Naiwa_Eye.L": "eye.L", "Naiwa_Eye.R": "eye.R", "Naiwa_Lid.L": "lid.L", "Naiwa_Lid.R": "lid.R",
           "Naiwa_Mouth": "head"}
for ob in PARTS:
    mw = ob.matrix_world.copy()
    ob.parent, ob.parent_type, ob.parent_bone = rig, 'BONE', BONE_OF[ob.name]
    ob.matrix_world = mw
bpy.context.view_layer.update()

# blink drivers: find the rotation sign that swings the lid over the front of the eye
for s, sg in SIDES:
    E, g, xa = eye_frame(sg)
    lid, pb = bpy.data.objects[f"Naiwa_Lid.{s}"], rig.pose.bones[f"lid.{s}"]
    best = None
    for sign in (1, -1):
        pb.rotation_euler = (0, sign * math.radians(170), 0)
        bpy.context.view_layer.update()
        vs = [lid.matrix_world @ v.co for v in lid.data.vertices]
        c = sum(vs, Vector()) / len(vs)
        score = (c - E).normalized().dot(g)
        if best is None or score > best[0]:
            best = (score, sign)
    pb.rotation_euler = (0, 0, 0)
    fc = pb.driver_add("rotation_euler", 1)
    dr = fc.driver; dr.type = 'SCRIPTED'
    v = dr.variables.new(); v.name = "b"; v.type = 'SINGLE_PROP'
    v.targets[0].id = rig; v.targets[0].data_path = f'["blink.{s}"]'
    dr.expression = f"b * {best[1] * math.radians(170):.5f}"
    print("lid", s, "sign", best[1], "closed-lid centre . gaze =", round(best[0], 3))
bc = arm.collections.new("Face")
for b in arm.bones:
    if b.name.startswith(("eye", "lid")):
        bc.assign(b)
print("vertex groups", len(body.vertex_groups), "verts", nv)
