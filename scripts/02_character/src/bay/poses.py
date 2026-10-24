"""Procedural poses / motion for Naiwa_Rig and Grandpa_Rig (same 50-bone IK rig, armature scale 6, character faces
local -Y, ~1.07 m tall). Everything is set in ARMATURE space through pb.matrix, so bone roll does not matter.
  reset(rig)                          rest pose, IK targets back home
  crouch(rig, amt, hands="mouth")     knees bend, hips drop, torso leans; hands cupped at the mouth / at the ground
  kneel(rig, reach=0.6)               one knee down (planting), hands forward low
  sit(rig, seat_dz, feet_dy, feet_dz) sit on a step: hips at the seat, feet on the lower step
  carry(rig)                          hands together in front of the chest (a stone)
  look(rig, world_point)              head + eyes toward a point
  walk(rig, path, speed, f0, run=False) keyframes: rig object along the path (heading follows it), feet planted in the
                                      stance phase (no sliding), hips bob, arms swing; returns the last frame
Units: armature-local (1 = 6 m)."""
import bpy, math
from mathutils import Vector, Matrix, Quaternion


def _pb(rig, n):
    return rig.pose.bones[n]


def _rest(rig, n):
    return rig.data.bones[n].matrix_local.copy()


def _set_loc(rig, n, offset):
    """move a root-level control (IK target / pole / body_ctrl) by an armature-space offset from its rest"""
    pb = _pb(rig, n); M = _rest(rig, n); M.translation = M.translation + Vector(offset); pb.matrix = M


def _set_rot(rig, n, axis, ang):
    """rotate a bone about an armature-space axis through its head (applied to the current pose matrix)"""
    pb = _pb(rig, n); bpy.context.view_layer.update()
    M = pb.matrix.copy(); h = M.translation.copy()
    Rm = Matrix.Rotation(ang, 4, Vector(axis))
    pb.matrix = Matrix.Translation(h) @ Rm @ Matrix.Translation(-h) @ M


def reset(rig):
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def crouch(rig, amt=1.0, hands="mouth"):
    reset(rig)
    _set_loc(rig, "body_ctrl", (0, -0.006 * amt, -0.022 * amt))
    for s in ("L", "R"):
        _set_loc(rig, f"knee_pole.{s}", (0.01 * (1 if s == "L" else -1), -0.03 * amt, 0.0))
    bpy.context.view_layer.update()
    _set_rot(rig, "hips", (1, 0, 0), math.radians(13 * amt))         # the round body leans from the hips (spine bends little)
    _set_rot(rig, "spine", (1, 0, 0), math.radians(5 * amt))
    _set_rot(rig, "head", (1, 0, 0), math.radians((-18 if hands == "cup" else -12) * amt))
    for s, sx in (("L", 1), ("R", -1)):
        if hands == "mouth":
            _set_loc(rig, f"hand_ik.{s}", (-0.040 * sx, -0.052 * amt, 0.014 * amt))
        elif hands == "cup":                                          # water cupped well in front of the belly, elbows out,
            _set_loc(rig, f"hand_ik.{s}", (-0.027 * sx, -0.082 * amt, 0.010 * amt))   # head bowed over it (short arms can't
        else:                                                         # reach the mouth); scooping at the ground in front
            _set_loc(rig, f"hand_ik.{s}", (-0.034 * sx, -0.080 * amt, -0.060 * amt))
        _set_loc(rig, f"elbow_pole.{s}", (0.035 * sx, -0.01, -0.03) if hands == "cup" else (0.02 * sx, -0.02, -0.03))
    bpy.context.view_layer.update()


def kneel(rig, reach=0.6):
    reset(rig)
    _set_loc(rig, "body_ctrl", (0, 0.004, -0.026))
    _set_loc(rig, "leg_ik.L", (0, 0.022, -0.004)); _set_loc(rig, "leg_ik.R", (0, -0.022, 0.0))
    _set_loc(rig, "knee_pole.L", (0, -0.02, -0.02)); _set_loc(rig, "knee_pole.R", (0, -0.04, 0.01))
    bpy.context.view_layer.update()
    _set_rot(rig, "hips", (1, 0, 0), math.radians(12 + 6 * reach))
    _set_rot(rig, "spine", (1, 0, 0), math.radians(5 + 3 * reach))
    _set_rot(rig, "head", (1, 0, 0), math.radians(6))
    for s, sx in (("L", 1), ("R", -1)):
        _set_loc(rig, f"hand_ik.{s}", (-0.034 * sx, -0.07 - 0.03 * reach, -0.065 - 0.01 * reach))
        _set_loc(rig, f"elbow_pole.{s}", (0.03 * sx, -0.01, -0.02))
    bpy.context.view_layer.update()


def drink(rig, bend=1.0):
    """on his knees at the water's edge, bowed far over it to drink with his mouth (short arms cannot bring water up):
    the kneel pose plus a deeper bow from the hips, spine and head, hands planted further ahead"""
    kneel(rig, 1.0)
    _set_rot(rig, "hips", (1, 0, 0), math.radians(22 * bend))
    _set_rot(rig, "spine", (1, 0, 0), math.radians(10 * bend))
    _set_rot(rig, "head", (1, 0, 0), math.radians(14 * bend))
    for s, sx in (("L", 1), ("R", -1)):
        _set_loc(rig, f"hand_ik.{s}", (-0.036 * sx, -0.112, -0.074))
        _set_loc(rig, f"elbow_pole.{s}", (0.035 * sx, -0.01, -0.02))
    bpy.context.view_layer.update()


def sit(rig, seat_dz=-0.03, feet_dy=-0.02, feet_dz=-0.03):
    reset(rig)
    _set_loc(rig, "body_ctrl", (0, 0.006, seat_dz))
    for s in ("L", "R"):
        _set_loc(rig, f"leg_ik.{s}", (0, feet_dy, feet_dz)); _set_loc(rig, f"knee_pole.{s}", (0, -0.03, 0.02))
    bpy.context.view_layer.update()
    _set_rot(rig, "spine", (1, 0, 0), math.radians(4))
    for s, sx in (("L", 1), ("R", -1)):
        _set_loc(rig, f"hand_ik.{s}", (-0.022 * sx, -0.035, -0.035))
    bpy.context.view_layer.update()


def carry(rig):
    reset(rig)
    _set_rot(rig, "spine", (1, 0, 0), math.radians(-6))
    for s, sx in (("L", 1), ("R", -1)):
        _set_loc(rig, f"hand_ik.{s}", (-0.040 * sx, -0.080, 0.004)); _set_loc(rig, f"elbow_pole.{s}", (0.04 * sx, 0.01, -0.02))
    bpy.context.view_layer.update()


def look(rig, world_point):
    """eyes (eyes_look target) + a little head turn toward a world point"""
    inv = rig.matrix_world.inverted(); p = inv @ Vector(world_point)
    pb = _pb(rig, "eyes_look"); M = _rest(rig, "eyes_look"); M.translation = p; pb.matrix = M
    head = _rest(rig, "head").translation; d = (p - head)
    yaw = math.atan2(d.x, -d.y); pitch = math.atan2(d.z, math.hypot(d.x, d.y))
    _set_rot(rig, "head", (0, 0, 1), max(-0.7, min(0.7, yaw)) * 0.6)
    _set_rot(rig, "head", (1, 0, 0), max(-0.5, min(0.5, -pitch)) * 0.5)
    bpy.context.view_layer.update()


def reach(rig, side, world_point, elbow_out=0.03):
    """put one hand (IK target) on a world point, e.g. Grandpa's hand on Naiwa's head; the elbow pole goes outward"""
    p = rig.matrix_world.inverted() @ Vector(world_point)
    pb = _pb(rig, f"hand_ik.{side}"); M = _rest(rig, f"hand_ik.{side}"); M.translation = p; pb.matrix = M
    sx = 1 if side == "L" else -1
    _set_loc(rig, f"elbow_pole.{side}", (elbow_out * sx, 0.0, 0.02))
    bpy.context.view_layer.update()


def _key_controls(rig, f):
    for n in ("body_ctrl", "hips", "leg_ik.L", "leg_ik.R", "hand_ik.L", "hand_ik.R", "elbow_pole.L", "elbow_pole.R", "spine", "head"):
        pb = _pb(rig, n); pb.keyframe_insert("location", frame=f)
        pb.keyframe_insert("rotation_quaternion" if pb.rotation_mode == 'QUATERNION' else "rotation_euler", frame=f)


def _rot_local(rig, n, axis, ang):
    """set (not accumulate) a bone rotation: identity first, then rotate about an armature-space axis through its head"""
    pb = _pb(rig, n); pb.rotation_quaternion = (1, 0, 0, 0); bpy.context.view_layer.update(); _set_rot(rig, n, axis, ang)


def walk(rig, path, speed=0.9, f0=1, run=False, ground=None, fps=24):
    """path = [(x, y), ...] world points; ground(x, y) -> z. A round-bodied 'penguin' gait: the rig object follows the
    path (heading = travel direction); feet keyed in armature space with stance = 60 % of the cycle and the cadence set
    so a planted foot moves back exactly as fast as the body moves forward (no skating); each foot is lifted to the
    ground under it (slopes); the body sways over the stance foot, rolls (waddle) and twists a little, bobs (lowest at
    foot contact) and leans forward; the arms hang clear of the belly, follow the body and swing against the legs."""
    if rig.animation_data is None:
        rig.animation_data_create()
    S = rig.matrix_world.to_scale()[0] or 6.0                         # armature unit in metres (rig scale 6)
    stride = (0.30 if not run else 0.55) / S
    cadence = 0.6 * speed / (stride * S)                             # cycles / s: stance (0.6 of a cycle) covers one stride
    lift_h = 0.012 if not run else 0.022; sway = 0.0030 if not run else 0.0018; bob = 0.0024 if not run else 0.0045
    lean = math.radians(5.0 if not run else 13.0); roll_a = math.radians(5.0 if not run else 3.5); yaw_a = math.radians(4.0 if not run else 6.0)
    arm_out = 0.010; arm_sw = 0.014 if not run else 0.022
    pts = [Vector((x, y, 0)) for x, y in path]
    seg = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum((b - a).length for a, b in seg); n = int(total / speed * fps) + 1
    def at(dist):
        for a, b in seg:
            L = (b - a).length
            if dist <= L or (a, b) == seg[-1]:
                t = min(1.0, dist / max(L, 1e-6)); p = a.lerp(b, t); d = (b - a).normalized(); return p, d
            dist -= L
    reset(rig)
    foot_rest = {s: _rest(rig, f"leg_ik.{s}").translation.copy() for s in ("L", "R")}
    for k in range(n):
        f = f0 + k; dist = k / fps * speed; p, d = at(dist)
        z = ground(p.x, p.y) if ground else 0.0
        rig.location = (p.x, p.y, z); rig.rotation_euler = (0, 0, math.atan2(-d.x, d.y) + math.pi)   # faces the travel direction
        rig.keyframe_insert("location", frame=f); rig.keyframe_insert("rotation_euler", frame=f)
        bpy.context.view_layer.update()
        ph = (k / fps * cadence) % 1.0
        for s, off, sx in (("L", 0.0, 1), ("R", 0.5, -1)):
            q = (ph + off) % 1.0                                       # 0..0.6 stance, 0.6..1 swing
            if q < 0.6:
                y = stride * (-0.5 + q / 0.6); lift = 0.0
            else:
                w = (q - 0.6) / 0.4; y = stride * (0.5 - w); lift = lift_h * math.sin(math.pi * w)
            dz = 0.0
            if ground:                                                 # the ground under this foot (slopes, steps)
                wp = rig.matrix_world @ (foot_rest[s] + Vector((0.002 * sx, y, 0)))
                dz = (ground(wp.x, wp.y) - z) / S
            _set_loc(rig, f"leg_ik.{s}", (0.002 * sx, y, lift + dz))
        sx_ = sway * math.cos(2 * math.pi * (ph - 0.3))                  # over the stance foot (L at ph 0.3, R at 0.8)
        bz = -0.003 - bob * math.cos(4 * math.pi * ph)                   # lowest at contact
        fwd = -0.004 if not run else -0.012
        _set_loc(rig, "body_ctrl", (sx_, fwd, bz))
        bpy.context.view_layer.update()
        roll = roll_a * math.cos(2 * math.pi * (ph - 0.3)); yaw = yaw_a * math.sin(2 * math.pi * ph)
        _rot_local(rig, "hips", (0, 1, 0), -roll); _set_rot(rig, "hips", (0, 0, 1), yaw)
        _rot_local(rig, "spine", (1, 0, 0), lean); _set_rot(rig, "spine", (0, 1, 0), 0.45 * roll); _set_rot(rig, "spine", (0, 0, 1), -0.6 * yaw)
        _rot_local(rig, "head", (1, 0, 0), -0.6 * lean + 0.03 * math.cos(4 * math.pi * ph))
        for s, sx, opp in (("L", 1, 0.5), ("R", -1, 0.0)):              # arm swings with the opposite leg
            sw = -arm_sw * math.cos(2 * math.pi * (ph - opp))
            _set_loc(rig, f"hand_ik.{s}", (arm_out * sx + sx_, sw + fwd, bz + 0.003 + 0.002 * abs(math.sin(2 * math.pi * (ph - opp)))))
            _set_loc(rig, f"elbow_pole.{s}", (0.03 * sx, 0.0, 0.0))
        _key_controls(rig, f)
    return f0 + n - 1
