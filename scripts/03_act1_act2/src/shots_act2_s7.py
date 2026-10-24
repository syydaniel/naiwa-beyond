"""Act 2 scene 7 (scene 'Cockpit', global frames 1201-1440): Naiwa in the pilot seat, day 1204.
Naiwa's arms are short (the belly is in the way), so what he touches lives on the two arm pods beside the seat
(cockpit_v2.py): the family photo on the right pod, the brass clamp on the left pod.
7a 1201-1256 MCU: the globe in his left palm at his flank, eyes down on the photo by his right hand
7b 1257-1296 ECU INS: the photo; his right fingertips touch it (the ship starts turning: the sunlight slides)
7c 1297-1360 OTS: he looks up; the wormhole slides into the canopy as the ship turns toward it; the nav screen lights
               the route; Lian: "前方虫洞。另一边，有水。"
7d 1361-1400 CU eye: the wormhole's lensed light in the eye; a blink
7e 1401-1440 INS: he tips the globe off his palm into the clamp; the prongs close; click
The globe is a copy for Act 2 (collection GLOBE_A2, data shared with Act 1's globe): it rides the left palm (baked per
frame from the hand bone, kept upright so the water stays level), then sits in the clamp. Re-runnable."""
import bpy, math
from mathutils import Vector, Matrix, Quaternion, Euler
R_ = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
sc = bpy.data.scenes["Cockpit"]; bpy.context.window.scene = sc
F0, F1 = 1201, 1440
sc.frame_start, sc.frame_end = F0, F1
nw = Actor("Naiwa_Rig", "Naiwa_Mouth")
nw.clear_range(F0 - 5, F1 + 5)
for fc in fcurves_of(nw.rig.animation_data.action):        # hold Act 1's last placement until the cut into the cockpit
    if fc.data_path in ("location", "rotation_euler"):
        for k in fc.keyframe_points:
            if 700 < k.co.x < 1000:
                k.interpolation = 'CONSTANT'
SEAT = Vector((0.0, 0.10, 0.27))
nw.place(F0 - 1, SEAT, 0.0); nw.place(F0, SEAT, 0.0)
for fc in fcurves_of(nw.rig.animation_data.action):
    if fc.data_path in ("location", "rotation_euler"):
        for k in fc.keyframe_points:
            if F0 - 2 < k.co.x < F0 + 1:
                k.interpolation = 'CONSTANT'
sc.frame_set(F0); bpy.context.view_layer.update()
for side, x in (("L", 0.13), ("R", -0.13)):                 # the legs are too short to dangle: little feet stick forward on the cushion
    nw.ctrl(f"leg_ik.{side}", F0, world=Vector((x, -0.21, 0.42)))

# ------------------------------------------------------------------ the Act 2 globe
GA2 = bpy.data.collections.get("GLOBE_A2")
if GA2 is None:
    GA2 = bpy.data.collections.new("GLOBE_A2")
    src = bpy.data.objects["GLOBE_ROOT"]; mp = {}
    for o in [src] + [o for o in bpy.data.collections["GLOBE"].all_objects if o != src]:
        c = o.copy(); c.name = o.name + ".A2"; GA2.objects.link(c); mp[o] = c
    for o, c in mp.items():
        if o.parent in mp:
            c.parent = mp[o.parent]; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    r2 = mp[src]; r2.parent = None; r2.animation_data_clear()
if "GLOBE" in [c.name for c in sc.collection.children]:
    sc.collection.children.unlink(bpy.data.collections["GLOBE"])
if "GLOBE_A2" not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(GA2)
g = bpy.data.objects["GLOBE_ROOT.A2"]; g.parent = None; g.animation_data_clear(); g.rotation_mode = 'XYZ'
g.scale = bpy.data.objects["GLOBE_ROOT"].matrix_world.to_scale()
_shell = bpy.data.objects["GL_Shell.A2"]
# its own glow: in the dim cabin the seed breathes softly (Act 1's sunset values would blow out)
_seed = bpy.data.objects["GL_Seed.A2"]
if _seed.material_slots[0].material.name == "GL_Seed":
    _seed.material_slots[0].link = 'OBJECT'; _seed.material_slots[0].material = bpy.data.materials["GL_Seed"].copy()
    _seed.material_slots[0].material.name = "GL_Seed_A2"
_sm = _seed.material_slots[0].material; _sm.node_tree.animation_data_clear()
_gl = bpy.data.objects["GL_Light.A2"]
if _gl.data.name == "GL_Light":
    _gl.data = bpy.data.objects["GL_Light"].data.copy(); _gl.data.name = "GL_Light_A2"
_gl.data.animation_data_clear()
# water and glass get their own copies with ray-traced refraction (probe refraction turns the water milky in close-ups)
for _on, _mn in (("GL_Water.A2", "GL_Water"), ("GL_Shell.A2", "GL_Glass")):
    _o = bpy.data.objects[_on]; _sl = _o.material_slots[0]
    if _sl.material.name == _mn:
        _sl.link = 'OBJECT'; _sl.material = bpy.data.materials[_mn].copy(); _sl.material.name = _mn + "_A2"
    _sl.material.use_raytrace_refraction = True; _sl.material.thickness_mode = 'SPHERE'
_sv = _sm.node_tree.nodes["SeedGlow"].outputs[0]
for f in range(F0 - 5, F1 + 6, 12):                      # a slow breath (~4 s); it answers Lian's "另一边，有水" (1334-1350)
    ph_ = 0.5 + 0.5 * math.sin((f - F0) / 96.0 * 2 * math.pi)
    sw = max(0.0, min(1.0, (f - 1334) / 16.0)); sw = sw * sw * (3 - 2 * sw)
    _sv.default_value = (0.16 + 0.08 * ph_) * (1 - sw) + (0.34 + 0.10 * ph_) * sw; _sv.keyframe_insert("default_value", frame=f)
    _gl.data.energy = (0.006 + 0.004 * ph_) * (1 + 1.6 * sw); _gl.data.keyframe_insert("energy", frame=f)   # 1-2 cm from the water: tiny
GLOBE_R = 0.045
sc.frame_set(F0); bpy.context.view_layer.update()
_off = _shell.matrix_world.translation - g.matrix_world.translation       # shell centre relative to the root

# ------------------------------------------------------------------ poses
SHO = {s: nw.rig.matrix_world @ nw.pb[f"upper_arm.{s}"].head for s in ("L", "R")}


def reach(side, f, target):
    sc.frame_set(f); bpy.context.view_layer.update()
    return round((nw.world(f"hand.{side}") - target).length * 100, 1)


def hold_L(f, raise_=0.0, out=0.0, fwd=0.0, curl=16):
    """left palm up at the flank, the globe sitting in it (mirror of Act 1's hold, pulled into reach)"""
    w = Vector((0.285 + out, -0.115 - fwd, 0.875 + raise_))
    nw.hand("L", f, w, Vector((0.45, -0.85, 0.12)), Vector((0.0, 0.10, 1.0)), elbow_world=Vector((0.62, 0.30, 0.80)), curl=curl)
    return w


def rest_R(f):
    """right hand resting on the pod beside the photo, palm down"""
    w = Vector((-0.30, 0.04, 0.865))                    # solved: fingertips 4 mm over the pod top, behind the photo
    nw.hand("R", f, w, Vector((-0.6, -0.75, -0.3)), Vector((0.1, 0.2, -1.0)), elbow_world=Vector((-0.60, 0.30, 0.80)), curl=10)
    return w


def touch_R(f, k=1.0):
    """right fingertips resting on the photo (k < 1: on the way); solved so the lowest finger sits ~2 mm over the pod top"""
    w = Vector((-0.30, -0.08 + 0.03 * (1 - k), 0.856 + 0.035 * (1 - k)))
    nw.hand("R", f, w, Vector((-0.6, -0.75, -0.3)), Vector((0.1, 0.2, -1.0)), elbow_world=Vector((-0.60, 0.30, 0.80)), curl=4 + 6 * (1 - k))
    return w


PHOTO = bpy.data.objects["CP2_Photo"].matrix_world.translation.copy()
CLAMP = bpy.data.objects["CP2_ClampRing"].matrix_world.translation.copy()
SEAT_G = CLAMP + Vector((0, 0, 0.006 + math.sqrt(GLOBE_R ** 2 - 0.034 ** 2)))     # globe centre resting on the ring's top edge
WH_DIR = Vector((0.0, -math.cos(math.radians(3)), -math.sin(math.radians(3))))        # the wormhole (world, ship yaw 0): 3 deg below the horizon


def wh_at(f, yaw_deg=None):
    """a point 30 m out toward the wormhole as seen at frame f (ship yaw read from SPACE_YAW unless given)"""
    sc.frame_set(f); bpy.context.view_layer.update()
    y_ = bpy.data.objects["SPACE_YAW"].matrix_world.to_euler().z if yaw_deg is None else math.radians(yaw_deg)
    return nw.eyes_mid() + (Matrix.Rotation(y_, 3, 'Z') @ WH_DIR) * 30.0


# 7a / 7b: hold, look at the photo, touch it
errs = []
for f in (F0, 1240):
    errs.append(("holdL", f, reach("L", f, hold_L(f))))
# the globe's place in the left palm, as an offset in hand-bone space (measured once on the F0 pose)
sc.frame_set(F0); bpy.context.view_layer.update()
_P, _n, _u = nw.palm_frame("L")
LOCAL = (nw.rig.matrix_world @ nw.pb["hand.L"].matrix).inverted() @ (_P + _n * (GLOBE_R - 0.013) + _u * 0.032)   # Act 1's cup


def palm_pos(f):
    sc.frame_set(f); bpy.context.view_layer.update()
    return (nw.rig.matrix_world @ nw.pb["hand.L"].matrix) @ LOCAL


def carry_L(f, gpos, fdir, pnorm, curl=14, it=6):
    """key the left hand so the globe it carries sits at gpos (the wrist is solved iteratively)"""
    w = gpos - Vector((0.03, -0.03, 0.05))
    for _ in range(it):
        nw.hand("L", f, w, fdir, pnorm, elbow_world=Vector((0.62, 0.30, 0.80)), curl=curl)
        e = gpos - palm_pos(f); w = w + e
        if e.length < 0.002:
            break
    return w, round(e.length * 100, 2)


rest_R(F0); rest_R(1262)
touch_R(1270, 0.5); touch_R(1276, 1.0); touch_R(1290, 1.0)


def point_R(f, on=True):
    """only the index finger touches the photo (three fat fingertips would cover it); the others fold under"""
    for fn, c in ((("f_index", 2), ("f_middle", 72), ("f_ring", 78), ("f_thumb", 40)) if on else
                  (("f_index", 10), ("f_middle", 10.5), ("f_ring", 9.5), ("f_thumb", 6))):
        p = nw.pb[f"{fn}.R"]; p.rotation_mode = 'QUATERNION'
        p.rotation_quaternion = Quaternion(Vector((1, 0, 0)), math.radians(-c)); p.keyframe_insert("rotation_quaternion", frame=f)



errs.append(("touchR", 1276, reach("R", 1276, touch_R(1276, 1.0))))
# (point_R stays unused: with a single pointing finger the folded fingers hit the pod top, so the touch is the solved flat one)
nw.hand("R", 1298, Vector((-0.30, -0.03, 0.885)), Vector((-0.6, -0.75, -0.2)), Vector((0.1, 0.2, -1.0)), elbow_world=Vector((-0.60, 0.30, 0.80)), curl=10)   # lifts off the photo
rest_R(1306)
hold_L(1290, raise_=0.01); hold_L(1330, raise_=0.03, fwd=0.01); hold_L(1395, raise_=0.03, fwd=0.01)
sc.frame_set(F0); bpy.context.view_layer.update()
nw.look(F0, PHOTO); nw.face(F0, PHOTO, share=0.62, spine_share=0.05)
nw.lids(F0, 0.10); nw.pupil(F0, 0.30)
nw.micro_saccades(F0 + 4, 1296, seed=7, deg=0.6)
nw.blink(1232)
nw.look(1268, PHOTO + Vector((0, -0.01, 0))); nw.face(1272, PHOTO, share=0.68, spine_share=0.06)
# ship yaw: the ship turns toward the wormhole from 1280 to 1352 (the universe outside rotates; the sun light slides)
yaw = bpy.data.objects["SPACE_YAW"]; yaw.animation_data_clear()
for f, d in ((F0 - 5, 22.0), (1280, 22.0), (1352, -2.0), (F1 + 5, -2.0)):     # ends 2 deg right of the nose
    yaw.rotation_euler = (0, 0, math.radians(d)); yaw.keyframe_insert("rotation_euler", index=2, frame=f)
for fc in fcurves_of(yaw.animation_data.action):
    for k in fc.keyframe_points:
        k.interpolation = 'BEZIER'; k.easing = 'AUTO'
# 7c: he looks up (eyes first, then the head); a small lean toward the glass as it fills the canopy
nw.glance(1304, wh_at(1304)); nw.face(1310, wh_at(1310), share=0.55, spine_share=0.05)
nw.look(1330, wh_at(1330)); nw.face(1336, wh_at(1336), share=0.6, spine_share=0.08)
nw.look(1352, wh_at(1352)); nw.face(1358, wh_at(1358), share=0.6, spine_share=0.09)
nw.pupil(1310, 0.55); nw.lids(1310, 0.0)
nw.micro_saccades(1318, 1400, seed=11, deg=0.5)
# 7d: the eye on the wormhole, a slow blink
nw.look(1395, wh_at(1395)); nw.blink(1384, dur=6)
nw.face(1400, wh_at(1400), share=0.6, spine_share=0.09)        # the head holds through 7d: the turn to the cradle is 7e's
# 7e: the globe is tipped off the palm into the clamp (1414-1424), prongs close (1425-1428), the hand goes back
hold_L(1400, raise_=0.03, fwd=0.01)
# (the grip changes off screen, on the cut from the eye CU) 7e: palm on top, fingers round the globe, set down into the cradle
GD = Vector((0.15, -0.75, -0.65)); DOWN = Vector((0.0, 0.25, -1.0))


def grip_key(f, w, curl):
    nw.hand("L", f, w, GD, DOWN, elbow_world=Vector((0.62, 0.30, 0.80)), curl=curl)


grip_key(1401, SEAT_G + Vector((-0.01, 0.035, 0.09)), 26)
sc.frame_set(1401); bpy.context.view_layer.update()
_P, _n, _u = nw.palm_frame("L")
LOCAL_TOP = (nw.rig.matrix_world @ nw.pb["hand.L"].matrix).inverted() @ (_P + _n * (GLOBE_R + 0.002) + _u * 0.012)


def top_pos(f):
    sc.frame_set(f); bpy.context.view_layer.update()
    return (nw.rig.matrix_world @ nw.pb["hand.L"].matrix) @ LOCAL_TOP


def grip_to(f, gpos, curl, it=6):
    w = gpos + Vector((-0.01, 0.035, 0.08))
    for _ in range(it):
        grip_key(f, w, curl); e = gpos - top_pos(f); w = w + e
        if e.length < 0.002:
            break
    return round(e.length * 100, 2)


errs.append(("grip1401", grip_to(1401, SEAT_G + Vector((-0.025, 0.02, 0.065)), 26)))
errs.append(("grip1412", grip_to(1412, SEAT_G + Vector((-0.004, 0.003, 0.010)), 26)))
errs.append(("grip1417", grip_to(1417, SEAT_G, 26)))
W_SET = nw.rig.matrix_world @ nw.pb["hand_ik.L"].head
grip_key(1421, W_SET + Vector((0, 0.004, 0.004)), 6)                          # fingers open
grip_key(1436, W_SET + Vector((0, 0.006, 0.008)), 8)                         # the hand stays on it a moment, protective
nw.glance(1408, SEAT_G); nw.face(1414, SEAT_G, share=0.55, spine_share=0.05)
nw.blink(1430)
sc.frame_set(1436); bpy.context.view_layer.update()
nw.hold_all(F1)

# ------------------------------------------------------------------ bake the globe: on the palm until 1414, rolls into the clamp by 1424
IN = 1421


g.animation_data_clear()
for f in range(F0 - 5, F1 + 6):
    if f <= 1400:
        c = palm_pos(f)                     # in the palm
    elif f < 1417:
        c = top_pos(f)                      # gripped from above, set down
    else:
        c = SEAT_G                          # in the cradle
    g.location = c - _off; g.rotation_euler = (0, 0, 0)
    g.keyframe_insert("location", frame=f); g.keyframe_insert("rotation_euler", frame=f)
for fc in fcurves_of(g.animation_data.action):
    for k in fc.keyframe_points:
        k.interpolation = 'LINEAR'
# clamp prongs: open (30 deg out) until the globe lands, then close onto it (angle solved against the globe surface)
cr = bpy.data.objects["CP2_ClampRing"]
prongs = sorted([o for o in cr.children if o.name.startswith("CP2_ClampProng")], key=lambda o: o.name)


def prong_clear(pr, ang):
    pr.rotation_euler.y = math.radians(ang); bpy.context.view_layer.update()
    mw = pr.matrix_world; dmin = 9.0
    for t in [i / 12 for i in range(13)]:
        for side_ in (-1, 1):
            pt = mw @ Vector((0.003 * side_, 0.0, 0.052 * t))
            dmin = min(dmin, (pt - SEAT_G).length)
    return dmin - GLOBE_R


CLOSED = []
for pr in prongs:
    pr.animation_data_clear()
    ang = 30.0
    while ang > -30 and prong_clear(pr, ang - 1.0) > 0.0015:
        ang -= 1.0
    CLOSED.append(ang)
    for f, a in ((F0 - 5, 30.0), (IN + 5, 30.0), (IN + 8, ang - 1.5), (IN + 10, ang)):   # snaps shut once the fingers are clear, tiny settle
        pr.rotation_euler.y = math.radians(a); pr.keyframe_insert("rotation_euler", index=1, frame=f)
# the nav screen lights up the route as Lian speaks
nav = bpy.data.materials["CP2_UI_ui_traj"].node_tree.nodes
bs = next(n_ for n_ in nav if n_.type == 'BSDF_PRINCIPLED')
for f, e in ((F0 - 5, 0.9), (1312, 0.9), (1322, 2.6), (F1 + 5, 2.4)):
    bs.inputs["Emission Strength"].default_value = e; bs.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
print("act 2 s7: reach errors (cm)", errs, "prongs closed at", CLOSED, "seat", tuple(round(x, 3) for x in SEAT_G))
