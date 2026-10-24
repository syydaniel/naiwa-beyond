"""Scene 10 in the cockpit (2026-2240): the silence beside Gargantua. The alarm dies away; the accretion disk's gold light
fills the cabin from ahead. Naiwa holds the cracked globe against his chest and looks out (10c); the globe: almost no
water left, the seed's light a faint ember, a droplet drifting by catches the gold (10d); he reaches out toward the light,
fingers spread (10e; his arms are too short to touch the glass: he reaches anyway). Run after shots_act2_s9gh.py.
Re-runnable."""
import bpy, math, random
from mathutils import Vector, Matrix, Quaternion, noise
R_ = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
sc = bpy.data.scenes["Cockpit"]; bpy.context.window.scene = sc
S0, S1 = 2026, 2240
nw = Actor("Naiwa_Rig", "Naiwa_Mouth")
g = bpy.data.objects["GLOBE_ROOT.A2"]
GR = 0.045


def upd(f):
    sc.frame_set(f); bpy.context.view_layer.update()


# ---------------- the alarm fades to silence; the disk light grows warm and broad
ald = bpy.data.lights["S9_Alarm"]
for f_ in range(S0, S1 + 1, 2):
    t = (f_ - 1870) / 24.0; fade = max(0.0, 1.0 - (f_ - S0) / 40.0)
    ald.energy = 26.0 * fade * (0.5 - 0.5 * math.cos(2 * math.pi * t / 1.4)) ** 2; ald.keyframe_insert("energy", frame=f_)
whl = bpy.data.objects["CP2_WHLight"].data
whl.size = 1.6
for f_, e_ in ((S0, 22.0), (S0 + 50, 48.0), (S1, 52.0)):
    whl.energy = e_; whl.keyframe_insert("energy", frame=f_)
# ---------------- Naiwa
nw.clear_range(S0 + 1, S1 + 10)
upd(S0); nw.hold_all(S0 + 1)
def hold_L(f, raise_=0.0, out=0.0, fwd=0.0, curl=16):
    w_ = Vector((0.285 + out, -0.115 - fwd, 0.875 + raise_))
    nw.hand("L", f, w_, Vector((0.45, -0.85, 0.12)), Vector((0.0, 0.10, 1.0)), elbow_world=Vector((0.62, 0.30, 0.80)), curl=curl)
nw.hand("R", S0 + 24, Vector((-0.30, 0.04, 0.865)), Vector((-0.6, -0.75, -0.3)), Vector((0.1, 0.2, -1.0)), elbow_world=Vector((-0.60, 0.30, 0.80)), curl=10)   # the right hand settles on the pad
nw.hand("R", S0 + 110, Vector((-0.30, 0.04, 0.865)), Vector((-0.6, -0.75, -0.3)), Vector((0.1, 0.2, -1.0)), elbow_world=Vector((-0.60, 0.30, 0.80)), curl=10)
hold_L(S0 + 20, raise_=0.09, fwd=0.02, curl=26)                           # drawn to the chest, the globe in an open cup
hold_L(S0 + 120, raise_=0.09, fwd=0.02, curl=26)
hold_L(S1, raise_=0.09, fwd=0.02, curl=26)
# the black hole: 6 deg below the horizon, straight ahead (ship yaw -2)
upd(S0); E = nw.eyes_mid()
yaw = bpy.data.objects["SPACE_YAW"].matrix_world.to_euler().z
BH = E + (Matrix.Rotation(yaw, 3, 'Z') @ Vector((0.0, -math.cos(math.radians(6)), -math.sin(math.radians(6))))) * 30.0
gl_c = lambda f_: (upd(f_), g.matrix_world.translation.copy())[1]
nw.glance(S0 + 6, BH); nw.face(S0 + 14, BH, share=0.6, spine_share=0.05)
nw.pupil(S0 + 10, 0.2); nw.lids(S0 + 10, 0.12)                           # the gold is bright: pupils narrow, lids heavy
nw.micro_saccades(S0 + 16, S0 + 70, seed=51, deg=0.5)
nw.blink(S0 + 52, dur=9)
nw.glance(S0 + 78, gl_c(S0 + 78)); nw.face(S0 + 86, gl_c(S0 + 86), share=0.65, spine_share=0.06)   # down at the globe (10d)
nw.blink(S0 + 112, dur=9)
nw.glance(S0 + 128, BH); nw.face(S0 + 136, BH, share=0.6, spine_share=0.05)                        # up again
# 10e: the right hand rises and reaches toward the light, fingers spread, palm to the glass
nw.hand("R", S0 + 128, Vector((-0.27, -0.03, 0.93)), Vector((-0.1, -0.9, 0.3)), Vector((0.1, -0.5, 0.85)), elbow_world=Vector((-0.60, 0.30, 0.85)), curl=14)
nw.hand("R", S0 + 150, Vector((-0.28, -0.10, 1.00)), Vector((0.05, -0.75, 0.65)), Vector((0.0, -0.98, 0.1)), elbow_world=Vector((-0.58, 0.25, 0.95)), curl=-4)
nw.hand("R", S0 + 172, Vector((-0.28, -0.12, 1.02)), Vector((0.05, -0.75, 0.65)), Vector((0.0, -0.98, 0.1)), elbow_world=Vector((-0.58, 0.25, 0.95)), curl=-8)
nw.hand("R", S1, Vector((-0.28, -0.12, 1.02)), Vector((0.05, -0.75, 0.65)), Vector((0.0, -0.98, 0.1)), elbow_world=Vector((-0.58, 0.25, 0.95)), curl=-8)
nw.micro_saccades(S0 + 140, S1, seed=53, deg=0.45)
nw.hold_all(S1 + 8)
# ---------------- the globe: the water is almost gone (a small trembling ball inside), the seed an ember
gw = bpy.data.objects["GL_Water.A2"]
if gw.animation_data: gw.animation_data_clear()
for f_, s_ in ((1, 1.0), (1873, 1.0), (1934, 0.62), (S0, 0.42), (S1, 0.34)):
    gw.scale = (s_, s_, s_); gw.keyframe_insert("scale", frame=f_)
sv = bpy.data.materials["GL_Seed_A2"].node_tree.nodes["SeedGlow"].outputs[0]
gll = bpy.data.objects["GL_Light.A2"].data
rq = random.Random(4)
for f_ in range(S0, S1 + 1, 4):
    base = 0.05 + 0.03 * (0.5 + 0.5 * math.sin((f_ - S0) / 40.0))
    if rq.random() < 0.12: base *= 0.4
    sv.default_value = base; sv.keyframe_insert("default_value", frame=f_)
    gll.energy = 0.006 * base / 0.06; gll.keyframe_insert("energy", frame=f_)
# ---------------- cameras
CAMC = bpy.data.collections["CAMS_S7"]
def cam(name, lens, fstop, focus, path, tgt, f0, f1):
    c = bpy.data.objects.get(name)
    if c is None:
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); CAMC.objects.link(c)
    c.animation_data_clear(); c.constraints.clear(); d = c.data
    d.lens = lens; d.sensor_width = 36; d.clip_start = 0.01; d.clip_end = 3000
    d.dof.use_dof = fstop is not None
    if fstop: d.dof.aperture_fstop = fstop; d.dof.focus_object = focus; d.dof.aperture_blades = 7; d.dof.aperture_ratio = 1.0
    c.rotation_mode = 'XYZ'
    for f_ in range(f0, f1 + 1, 2):
        t = (f_ - f0) / max(1, f1 - f0); t = t * t * (3 - 2 * t)
        p = path(t); sh = Vector((noise.noise(Vector((f_ * 0.11, 0, 0))), noise.noise(Vector((0, f_ * 0.1, 0))), 0)) * 0.002   # breathing, no rattle: silence
        c.location = p + sh; c.rotation_euler = (tgt(f_) - c.location).to_track_quat('-Z', 'Y').to_euler()
        c.keyframe_insert("location", frame=f_); c.keyframe_insert("rotation_euler", frame=f_)
    return c
feye = bpy.data.objects["FOC7_EyeL"]
EYES = {}
for f_ in range(S0, S1 + 1, 2):
    upd(f_); EYES[f_] = nw.eyes_mid()
c10c = cam("CAM_10c", 35, 2.8, feye, lambda t: Vector((0.40, -0.82, 1.24)).lerp(Vector((0.36, -0.76, 1.23)), t), lambda f_: EYES[f_ - f_ % 2] + Vector((0.04, -0.06, -0.09)), S0, S0 + 96)   # front-right, wider: face, chest and the cupped globe, floating drops
gsh = bpy.data.objects["GL_Shell.A2"]
c10d = cam("CAM_10d", 100, 4.0, gsh, lambda t: Vector((0.36, -0.42, 1.24)).lerp(Vector((0.345, -0.40, 1.235)), t), lambda f_: gl_c(f_) + Vector((0.0, 0.0, 0.0)), S0 + 70, S0 + 136)   # high, looking down into the cup: the cracked globe between his fingers
hand = None
c10e = cam("CAM_10e", 40, 4.0, None, lambda t: Vector((-0.42, 0.24, 1.22)).lerp(Vector((-0.38, 0.16, 1.20)), t), lambda f_: Vector((-0.20, -0.9, 1.02)), S0 + 124, S1)
c10e.data.dof.use_dof = True; c10e.data.dof.aperture_fstop = 4.0; c10e.data.dof.focus_distance = 0.45
print("scene 10 cockpit:", S0, S1, "black hole at", tuple(round(x, 2) for x in BH))
