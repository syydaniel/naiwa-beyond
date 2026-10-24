"""PRE for the Act 1 departure shot, which shows Naiwa leaving Grandpa (between Naiwa's close-up S04 and Grandpa alone
watching the rocket). Seen through CAM_S05a (behind Grandpa, toward the launch pad 268 m away): Naiwa walks out from
beside Grandpa toward the rocket carrying the globe in both hands, stops, turns to look back at Grandpa, then turns and
walks on. Rendered on Dust frames DEP_F0..760 (the rocket is idle; the rendered S04 / S05a are untouched). In memory
only: Naiwa_Rig gets a NEW action (his S04 close-up keys and the 'gone' teleport after 760 are not used here);
GLOBE_ROOT rides on his hand.R bone.
env: DEP_F0 (default 665), DEP_STOP (frame he stops, default 722), DEP_BACK (look-back length, default 22); also
DEP_SPEED (m/s), DEP_CAMZ / DEP_TILT / DEP_PAN (camera), DEP_HANDX / DEP_HANDY / DEP_HANDZ (hand IK offsets) and
DEP_GLFWD / DEP_GLOUT / DEP_GLSEAT / DEP_GLUP (globe placement)."""
import bpy, math, os
from mathutils import Vector, Matrix
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
P = {}; exec(open(f"{R}/src/bay/poses.py").read(), P)
rig = bpy.data.objects["Naiwa_Rig"]; gp = bpy.data.objects["Grandpa_Rig"]
F0 = int(os.environ.get("DEP_F0", "665")); STOP = int(os.environ.get("DEP_STOP", "722")); BACK = int(os.environ.get("DEP_BACK", "22"))
F_END = 760
PAD = Vector((-95.0, 260.0)); start = Vector((0.4, 14.2))
d = (PAD - start).normalized(); speed = float(os.environ.get("DEP_SPEED", "0.9"))
dist1 = (STOP - F0) / 24.0 * speed; stop = start + d * dist1
if rig.animation_data is None:
    rig.animation_data_create()
rig.animation_data.action = bpy.data.actions.new("DEPART_Naiwa")


def _fcs(idb):
    ad = idb.animation_data; out = []
    if ad and ad.action:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    return out


# Grandpa keeps the facing he has in S05a (toward the rocket, his back to us): it switches at 761 only
for fc in _fcs(gp):
    if fc.data_path == "rotation_euler":
        fc.mute = True
gp.rotation_euler = (0.0, 0.0, -2.78)
# the camera: straight behind Grandpa toward the pad, 0.5 m to his right, so Naiwa walks into the frame centre toward
# the rocket instead of behind Grandpa (CAM_S05a itself is re-placed in memory: its sky plate stays in use)
cam = bpy.data.objects["CAM_S05a"]
for fc in _fcs(cam):
    fc.mute = True
G2 = Vector((gp.matrix_world.translation.x, gp.matrix_world.translation.y))
rt = Vector((d.y, -d.x)); C = G2 - d * 4.2 + rt * 0.5
aim = (PAD - C).normalized(); th = math.atan2(-aim.x, aim.y)
cam.location = (C.x, C.y, float(os.environ.get("DEP_CAMZ", "0.75")))
cam.rotation_euler = (math.radians(90.0 + float(os.environ.get("DEP_TILT", "3.5"))), 0.0, th + math.radians(float(os.environ.get("DEP_PAN", "0"))))
print("DEPART cam", tuple(round(v, 2) for v in cam.location), "heading deg", round(math.degrees(th), 1), flush=True)


def key(f, names, loc=True, rot=True):
    for n in names:
        b = rig.pose.bones[n]
        if loc:
            b.keyframe_insert("location", frame=f)
        if rot:
            b.keyframe_insert("rotation_quaternion" if b.rotation_mode == 'QUATERNION' else "rotation_euler", frame=f)


def key_obj(f, loc, yaw):
    rig.location = (loc.x, loc.y, 0.0); rig.rotation_euler = (0.0, 0.0, yaw)
    rig.keyframe_insert("location", frame=f); rig.keyframe_insert("rotation_euler", frame=f)


ALL = [b.name for b in rig.pose.bones]
# 1) walk out toward the rocket
sc.frame_set(F0)
P["walk"](rig, [tuple(start), tuple(stop)], speed, f0=F0, ground=lambda x, y: 0.0, fps=24)
end1 = F0 + int(dist1 / speed * 24)
heading = rig.rotation_euler.z
# 2) stop: feet together (rest pose keyed 3 frames after the last step), then the look back
toG = (Vector((gp.matrix_world.translation.x, gp.matrix_world.translation.y)) - stop).normalized()
face_g = math.atan2(-toG.x, toG.y) + math.pi
turn = heading + (((face_g - heading + math.pi) % (2 * math.pi)) - math.pi) * 0.6     # the body turns 60 % of the way
f_back0, f_back1 = end1 + 3, end1 + 3 + BACK
P["reset"](rig)
for f in (f_back0, f_back1):
    key(f, ALL)
key_obj(end1 + 1, stop, heading); key_obj(f_back0 + 6, stop, turn); key_obj(f_back1 - 6, stop, turn); key_obj(f_back1, stop, heading)
tgt = gp.matrix_world.translation + Vector((0, 0, 1.0))                                  # Grandpa's face
# look() rotates the head ON TOP of its current pose, and frame_set() restores the previous frame's key first, so a
# plain look() per frame compounds the head turn and the head spins around. So: head and eye target back to rest each
# frame, look() once, then eased in / out (w) by slerp from rest: absolute, no compounding.
from mathutils import Quaternion
for f in range(f_back0 + 1, f_back1):
    sc.frame_set(f)
    for n in ("head", "eyes_look"):
        if n in rig.pose.bones:
            rig.pose.bones[n].matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    w = min(1.0, max(0.0, (f - f_back0) / 7.0)) * min(1.0, max(0.0, (f_back1 - f) / 6.0)); w = w * w * (3 - 2 * w)
    P["look"](rig, tuple(tgt))
    hb = rig.pose.bones["head"]; hb.rotation_mode = 'QUATERNION'
    hb.rotation_quaternion = Quaternion((1, 0, 0, 0)).slerp(hb.matrix_basis.to_quaternion(), w)
    eb = rig.pose.bones.get("eyes_look")
    if eb is not None:
        eb.location = eb.location * w
    key(f, [n for n in ("head", "eyes_look") if n in rig.pose.bones])
# 3) walk on
if F_END - f_back1 > 6:
    stop2 = stop + d * ((F_END - f_back1) / 24.0 * speed + 0.1)
    P["walk"](rig, [tuple(stop), tuple(stop2)], speed, f0=f_back1 + 1, ground=lambda x, y: 0.0, fps=24)
# 4) the globe in both hands in front of his belly all the way (the walk's arm swing would sling it)
for f in range(F0, F_END + 1):
    sc.frame_set(f)
    for s, sx in (("L", 1), ("R", -1)):
        P["_set_loc"](rig, f"hand_ik.{s}", (float(os.environ.get("DEP_HANDX", "-0.040")) * sx, float(os.environ.get("DEP_HANDY", "-0.080")), float(os.environ.get("DEP_HANDZ", "0.004")))); P["_set_loc"](rig, f"elbow_pole.{s}", (0.04 * sx, 0.01, -0.02))
    key(f, ["hand_ik.L", "hand_ik.R", "elbow_pole.L", "elbow_pole.R"], rot=False)
# 5) the globe: its own keys are offsets for the hand pose of the main animation (with these hands it would sit inside
#    his belly); pin it between his two hands, a little in front of them, upright, every frame
gl = bpy.data.objects["GLOBE_ROOT"]
for fc in _fcs(gl):
    fc.mute = True
from mathutils import Matrix
GL_FWD = float(os.environ.get("DEP_GLFWD", "0.04")); GL_R = 0.046   # the shell is 9 cm across
for f in range(F0, F_END + 1):
    sc.frame_set(f); bpy.context.view_layer.update()
    hl = rig.matrix_world @ rig.pose.bones["hand.L"].tail; hr = rig.matrix_world @ rig.pose.bones["hand.R"].tail
    fwd = Vector((-math.sin(rig.rotation_euler.z + math.pi), math.cos(rig.rotation_euler.z + math.pi), 0.0))
    mid = (hl + hr) / 2
    if os.environ.get("DEP_GLOUT", "0") == "1":                       # outward from his own body axis: never back into the belly
        ax = rig.matrix_world.translation; out_ = Vector((mid.x - ax.x, mid.y - ax.y, 0.0))
        if out_.length > 1e-4: fwd = out_.normalized()
    pos = mid + fwd * GL_FWD
    if os.environ.get("DEP_GLSEAT", "0") == "1":                      # seated ON the palms (otherwise, seen from behind, the fingers cut through it)
        dg_ = bpy.context.evaluated_depsgraph_get(); bo = bpy.data.objects["Naiwa_Body"].evaluated_get(dg_); me_ = bo.to_mesh(); Mb = bo.matrix_world
        top = None
        for v in me_.vertices:
            w = Mb @ v.co
            if (w.xy - pos.xy).length < GL_R * 0.7 and abs(w.z - pos.z) < 0.07:      # only the palm right under the globe
                top = w.z if top is None else max(top, w.z)
        bo.to_mesh_clear()
        if top is not None: pos.z = max(pos.z, top + GL_R * 0.82)   # sunk a little into the cupped palm
    _u = min(1.0, max(0.0, (f - (int(os.environ.get("DEP_STOP", "724")) - 6)) / 6.0)); _u = _u * _u * (3 - 2 * _u)
    pos.z += float(os.environ.get("DEP_GLUP", "0")) * _u               # lifted for the turn only (eased in over 6 frames before the stop): the top shows above the fingers
    gl.matrix_world = Matrix.Translation(pos)
    gl.keyframe_insert("location", frame=f); gl.keyframe_insert("rotation_euler", frame=f); gl.keyframe_insert("scale", frame=f)
print("DEPART walk", F0, "-", end1, "| look back", f_back0, "-", f_back1, "| walk on to", F_END, "| stop at", tuple(round(v, 2) for v in stop), flush=True)
