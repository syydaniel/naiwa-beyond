"""9g / 9h (scene 'Cockpit', 1860-2010): the hard stop and the cracked globe.
FS = the stop (matches 9f). The prongs spring open, the globe flies on (inertia) and hits the centre pane, a crack
spreads over its glass (GPT 16 crack map revealed from the impact point), water starts to seep and float as droplets
(zero g: the engines are off), the globe drifts back tumbling, slowly enough for Naiwa to reach out and catch it palm-up
(crack into the palm, as if to hold the water in); droplets keep escaping between his fingers. Outside: the far universe
with Gargantua ahead (tex/sky_far_bh.exr); inside: dark, gold disk light from ahead, a slow red alarm.
Run after cockpit_tunnel.py. Re-runnable."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Quaternion, noise
R_ = "~/Movies/NAIWA_BEYOND"; GEN = "~/Desktop/奶蛙_生图素材包/生成结果"
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
sc = bpy.data.scenes["Cockpit"]; bpy.context.window.scene = sc
FS = 1866; FH = FS + 8; FC = FS + 66; FE = FS + 150
nw = Actor("Naiwa_Rig", "Naiwa_Mouth")
CV2 = bpy.data.collections["COCKPIT_V2"]
g = bpy.data.objects["GLOBE_ROOT.A2"]; shell = bpy.data.objects["GL_Shell.A2"]
GR = 0.045


def upd(f):
    sc.frame_set(f); bpy.context.view_layer.update()


# ---------------- world: the far universe after the stop (Gargantua ahead)
w = sc.world; nt = w.node_tree; N, L = nt.nodes, nt.links.new
_tm = N["TUN_mix"]; _lk = _tm.inputs[6].links
_src = _lk[0].from_socket if _lk else None
if _src is not None and _src.node.name == "S9_FarMix":                 # re-run: recover the original sky source
    _src = _src.node.inputs[6].links[0].from_socket if _src.node.inputs[6].links else None
if _src is None:
    _src = N["Vector Math.002"].outputs[0]                                 # the cockpit sky (+ sun disk)
for n in [n for n in N if n.name.startswith("S9_")]: N.remove(n)
mp = next(n for n in N if n.bl_idname == "ShaderNodeMapping")
far = N.new("ShaderNodeTexEnvironment"); far.name = "S9_Far"; far.interpolation = 'Cubic'
far.image = bpy.data.images.load(f"{R_}/tex/sky_far_bh.exr", check_existing=True); L(mp.outputs[0], far.inputs["Vector"])
fg = N.new("ShaderNodeVectorMath"); fg.name = "S9_FarGain"; fg.operation = 'SCALE'; fg.inputs["Scale"].default_value = 0.35; L(far.outputs["Color"], fg.inputs[0])
tmix = N["TUN_mix"]; src = _src
fm = N.new("ShaderNodeMix"); fm.name = "S9_FarMix"; fm.data_type = 'RGBA'
L(src, fm.inputs[6]); L(fg.outputs[0], fm.inputs[7]); L(fm.outputs[2], tmix.inputs[6])
fon = N.new("ShaderNodeValue"); fon.name = "S9_FarOn"; L(fon.outputs[0], fm.inputs[0])
for f_, v_ in ((1, 0.0), (FS - 1, 0.0), (FS, 1.0)):
    fon.outputs[0].default_value = v_; fon.outputs[0].keyframe_insert("default_value", frame=f_)
ton = N["TUN_On"].outputs[0]; ton.default_value = 0.0; ton.keyframe_insert("default_value", frame=FS)
cgn = N.get("CP_CamGain")
cgn.inputs["To Min"].default_value = 0.06; cgn.inputs["To Min"].keyframe_insert("default_value", frame=FS)
def const_world_keys():
    for idb in (w, nt):
        ad = idb.animation_data
        if ad and ad.action:
            for l_ in ad.action.layers:
                for s_ in l_.strips:
                    for cb in s_.channelbags:
                        for fc in cb.fcurves:
                            if any(k in fc.data_path for k in ("S9_FarOn", "TUN_On", "CP_CamGain")):
                                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
const_world_keys()
# ---------------- light: the sweeps end; gold from Gargantua ahead; a slow red alarm
for k in range(4):
    lo = bpy.data.objects.get(f"TUN_L{k}")
    if lo:
        lo.data.energy = 0.0; lo.data.keyframe_insert("energy", frame=FS)
whl = bpy.data.objects["CP2_WHLight"].data
whl.color = (1.0, 0.72, 0.38); whl.keyframe_insert("color", frame=FS)
for f_, e_ in ((FS, 0.0), (FS + 30, 18.0), (FE, 22.0)):
    whl.energy = e_; whl.keyframe_insert("energy", frame=f_)
al = bpy.data.objects.get("S9_Alarm")
if al: bpy.data.objects.remove(al, do_unlink=True)
ald = bpy.data.lights.get("S9_Alarm") or bpy.data.lights.new("S9_Alarm", 'POINT'); ald.color = (1.0, 0.08, 0.04); ald.shadow_soft_size = 0.15
if ald.animation_data: ald.animation_data_clear()
al = bpy.data.objects.new("S9_Alarm", ald); CV2.objects.link(al); al.location = (0.0, 0.25, 1.72)
for f_ in range(FS - 2, FE + 30, 2):
    t = (f_ - FS - 4) / 24.0
    ald.energy = 0.0 if t < 0 else 26.0 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 1.4)) ** 2; ald.keyframe_insert("energy", frame=f_)
al.light_linking.receiver_collection = bpy.data.collections.get("CP2_GLASS_EXCL")
# ---------------- the clamp springs open
cr = bpy.data.objects["CP2_ClampRing"]
for pr in [o for o in cr.children if o.name.startswith("CP2_ClampProng")]:
    upd(FS - 1); a0 = pr.rotation_euler.y
    pr.keyframe_insert("rotation_euler", index=1, frame=FS - 1)
    pr.rotation_euler.y = math.radians(55); pr.keyframe_insert("rotation_euler", index=1, frame=FS + 2)
    pr.rotation_euler.y = math.radians(46); pr.keyframe_insert("rotation_euler", index=1, frame=FS + 6)
# ---------------- Naiwa: the jolt, eyes on the globe, the reach, the catch
nw.clear_range(FS - 1, FE + 10)
upd(FS - 2); nw.hold_all(FS - 1)
for f_, sx, hx in ((FS + 2, 15.0, 9.0), (FS + 7, -6.0, -5.0), (FS + 12, 3.0, 2.0), (FS + 18, 0.0, 0.0)):
    nw.turn("spine", f_, x=sx); nw.turn("head", f_, x=hx)
nw.pupil(FS + 2, 0.95); nw.lids(FS + 2, -0.12)
# left hand: flung forward off the globe, pulled back, then reaching palm-up for it
def hold_L(f, raise_=0.0, out=0.0, fwd=0.0, curl=16):
    w_ = Vector((0.285 + out, -0.115 - fwd, 0.875 + raise_))
    nw.hand("L", f, w_, Vector((0.45, -0.85, 0.12)), Vector((0.0, 0.10, 1.0)), elbow_world=Vector((0.62, 0.30, 0.80)), curl=curl)
upd(FS - 1); W0 = nw.world("hand_ik.L") if "hand_ik.L" in nw.pb else nw.world("hand.L")
nw.hand("L", FS + 3, Vector((0.30, -0.13, 0.93)), Vector((0.3, -0.9, -0.3)), Vector((0.0, 0.25, -1.0)), elbow_world=Vector((0.62, 0.30, 0.80)), curl=8)
nw.hand("L", FS + 16, Vector((0.27, -0.03, 0.92)), Vector((0.2, -0.9, 0.1)), Vector((-0.2, 0.2, 0.95)), elbow_world=Vector((0.62, 0.30, 0.80)), curl=24)
hold_L(FS + 48, raise_=0.06, fwd=0.03, curl=6)                          # open palm, reaching up into its path
hold_L(FC, raise_=0.07, fwd=0.03, curl=10)
hold_L(FC + 6, raise_=0.05, fwd=0.02, curl=24)                          # the catch: fingers close round it
hold_L(FC + 30, raise_=0.07, fwd=0.0, curl=30)                          # drawn in, held close
hold_L(FE, raise_=0.07, fwd=0.0, curl=30)
# right hand: lets go of the pod and comes up beside the left (protective), stays clear of the body
nw.hand("R", FS + 40, Vector((-0.27, -0.02, 0.92)), Vector((-0.2, -0.9, 0.1)), Vector((0.2, 0.2, 0.95)), elbow_world=Vector((-0.60, 0.30, 0.80)), curl=20)
nw.hand("R", FE, Vector((-0.25, -0.03, 0.95)), Vector((-0.2, -0.9, 0.1)), Vector((0.2, 0.2, 0.95)), elbow_world=Vector((-0.60, 0.30, 0.80)), curl=24)
# ---------------- the globe's flight (rotation as a quaternion: it tumbles)
g.rotation_mode = 'QUATERNION'
upd(FS - 1); C0 = g.matrix_world.translation.copy()
x_h, z_h = 0.28, 1.0
r_p = 0.88 + 0.42 * (z_h - 0.80) / 0.82
HIT = Vector((x_h, -math.sqrt((r_p - GR - 0.004) ** 2 - x_h * x_h), z_h))
W_IMP = (Vector((x_h, -math.sqrt(r_p ** 2 - x_h * x_h), z_h)) - HIT).normalized()     # impact direction (world, at the hit)
# palm cup offset (as in 7a)
upd(FS - 1)
def palm_cup(f):
    upd(f); P, n, u = nw.palm_frame("L"); return P + n * (GR - 0.013) + u * 0.032, n
CATCH, NC = palm_cup(FC)
D_L = W_IMP.copy()                                                     # impact point in the globe's local frame (no rotation at impact)
Q_CATCH = D_L.rotation_difference(-NC)                                 # crack turned into the palm
Q_CATCH = Quaternion(-NC, math.radians(140)) @ Q_CATCH                 # plus a lazy spin about it
if g.animation_data and g.animation_data.action:
    for fc in fcurves_of(g.animation_data.action):
        for i_ in reversed(range(len(fc.keyframe_points))):
            if fc.keyframe_points[i_].co.x >= FS - 1: fc.keyframe_points.remove(fc.keyframe_points[i_])
PATH = {}
for f in range(FS - 1, FE + 11):
    if f <= FS:
        c = C0; q = Quaternion()
    elif f <= FH:
        t = (f - FS) / (FH - FS); c = C0.lerp(HIT, t ** 1.3); q = Quaternion()
    elif f < FC:
        t = (f - FH) / (FC - FH)
        ctrl = HIT.lerp(CATCH, 0.5) + Vector((0, 0, 0.09))
        c = (1 - t) ** 2 * HIT + 2 * (1 - t) * t * ctrl + t * t * CATCH
        q = Quaternion().slerp(Q_CATCH, t * t * (3 - 2 * t))
    else:
        c, _ = palm_cup(f); q = Q_CATCH
    PATH[f] = (c.copy(), q.copy())
for f, (c, q) in PATH.items():
    g.location = c; g.rotation_quaternion = q
    g.keyframe_insert("location", frame=f); g.keyframe_insert("rotation_quaternion", frame=f)
for fc in fcurves_of(g.animation_data.action):
    for kp in fc.keyframe_points:
        if kp.co.x >= FS - 1: kp.interpolation = 'LINEAR'
# eyes on the globe (eyes lead, head follows), then on the cupped hands
for f_ in (FS + 4, FS + 10, FS + 22, FS + 36, FS + 50):
    nw.glance(f_, PATH[f_][0]); nw.face(f_ + 4, PATH[f_ + 4][0], share=0.55, spine_share=0.05)
nw.look(FC, PATH[FC][0]); nw.face(FC + 4, PATH[FC][0], share=0.6, spine_share=0.06)
nw.blink(FC + 24, dur=8); nw.look(FC + 40, PATH[FC + 40][0] + Vector((0, 0, 0.01)))
nw.micro_saccades(FC + 2, FE, seed=41, deg=0.5)
nw.hold_all(FE + 10)
# ---------------- the crack: revealed from the impact point across the glass
gm = bpy.data.materials["GL_Glass_A2"]; nt2 = gm.node_tree; N2, L2 = nt2.nodes, nt2.links.new
for n in [n for n in N2 if n.name.startswith("CRK_")]: N2.remove(n)
out = next(n for n in N2 if n.type == 'OUTPUT_MATERIAL'); glass = next(n for n in N2 if n.type == 'BSDF_PRINCIPLED')
tcn = N2.new("ShaderNodeTexCoord"); tcn.name = "CRK_tc"
nv = N2.new("ShaderNodeVectorMath"); nv.name = "CRK_n"; nv.operation = 'NORMALIZE'; L2(tcn.outputs["Object"], nv.inputs[0])
t1 = D_L.cross(Vector((0, 0, 1))); t1 = t1.normalized() if t1.length > 1e-3 else Vector((1, 0, 0)); t2 = D_L.cross(t1).normalized()
def dotn(name, vec):
    d = N2.new("ShaderNodeVectorMath"); d.name = name; d.operation = 'DOT_PRODUCT'; L2(nv.outputs[0], d.inputs[0]); d.inputs[1].default_value = vec; return d.outputs["Value"]
du, dvv, dd = dotn("CRK_u", t1), dotn("CRK_v", t2), dotn("CRK_d", D_L)
def mth(name, op, a, b=None, c=None):
    n = N2.new("ShaderNodeMath"); n.name = name; n.operation = op
    for k_, x in enumerate((a, b, c)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[k_].default_value = x
        else: L2(x, n.inputs[k_])
    return n.outputs[0]
uu = mth("CRK_uu", 'MULTIPLY_ADD', du, 0.5, 0.5); vv = mth("CRK_vv", 'MULTIPLY_ADD', dvv, 0.5, 0.5)
cv = N2.new("ShaderNodeCombineXYZ"); cv.name = "CRK_uv"; L2(uu, cv.inputs[0]); L2(vv, cv.inputs[1])
img = N2.new("ShaderNodeTexImage"); img.name = "CRK_img"; img.image = bpy.data.images.load(f"{GEN}/16_glass_crack_alpha.png", check_existing=True)
img.extension = 'CLIP'; img.image.colorspace_settings.name = 'Non-Color'; L2(cv.outputs[0], img.inputs["Vector"])
lum = N2.new("ShaderNodeRGBToBW"); lum.name = "CRK_lum"; L2(img.outputs["Color"], lum.inputs[0])
face_m = N2.new("ShaderNodeMapRange"); face_m.name = "CRK_face"; L2(dd, face_m.inputs["Value"]); face_m.inputs["From Min"].default_value = -0.1; face_m.inputs["From Max"].default_value = 0.25
rr_ = mth("CRK_r", 'SQRT', mth("CRK_r2", 'ADD', mth("CRK_uu2", 'MULTIPLY', du, du), mth("CRK_vv2", 'MULTIPLY', dvv, dvv)))
rad = N2.new("ShaderNodeValue"); rad.name = "CRK_R"
rev = N2.new("ShaderNodeMapRange"); rev.name = "CRK_rev"; L2(rr_, rev.inputs["Value"]); L2(rad.outputs[0], rev.inputs["From Min"])
rev.inputs["To Min"].default_value = 1.0; rev.inputs["To Max"].default_value = 0.0
radp = mth("CRK_Rp", 'ADD', rad.outputs[0], 0.04); L2(radp, rev.inputs["From Max"])
crack = mth("CRK_k", 'MULTIPLY', mth("CRK_k1", 'MULTIPLY', lum.outputs["Val"], face_m.outputs[0]), rev.outputs[0])
crack = mth("CRK_k2", 'MINIMUM', mth("CRK_k3", 'MULTIPLY', crack, 1.6), 1.0)
white = N2.new("ShaderNodeBsdfPrincipled"); white.name = "CRK_white"; white.inputs["Base Color"].default_value = (0.95, 0.97, 1.0, 1)
white.inputs["Roughness"].default_value = 0.3; white.inputs["Transmission Weight"].default_value = 0.3
mx = N2.new("ShaderNodeMixShader"); mx.name = "CRK_mix"; L2(crack, mx.inputs[0]); L2(glass.outputs[0], mx.inputs[1]); L2(white.outputs[0], mx.inputs[2])
L2(mx.outputs[0], out.inputs["Surface"])
bmp = N2.new("ShaderNodeBump"); bmp.name = "CRK_bump"; bmp.inputs["Strength"].default_value = 0.6; bmp.inputs["Distance"].default_value = 0.0005
L2(crack, bmp.inputs["Height"]); L2(bmp.outputs[0], glass.inputs["Normal"])
if nt2.animation_data: nt2.animation_data_clear()
for f_, r_ in ((1, -0.1), (FH - 1, -0.1), (FH, 0.18), (FH + 3, 0.38), (FH + 20, 0.62), (FC, 0.86), (FE, 1.15)):
    rad.outputs[0].default_value = r_; rad.outputs[0].keyframe_insert("default_value", frame=f_)
# ---------------- the seed fades and flickers
sv = bpy.data.materials["GL_Seed_A2"].node_tree.nodes["SeedGlow"].outputs[0]
gl = bpy.data.objects["GL_Light.A2"].data
rq = random.Random(9)
for f_ in range(FS, FE + 11, 3):
    t = (f_ - FS) / (FE - FS); base = 0.22 * (1 - t) + 0.06 * t                 # fading: the water is leaving
    v_ = base * (0.45 if rq.random() < 0.18 and f_ > FH else 1.0)
    sv.default_value = v_; sv.keyframe_insert("default_value", frame=f_)
    gl.energy = 0.03 * v_ / 0.5; gl.keyframe_insert("energy", frame=f_)
# ---------------- water droplets (analytic GN cloud in world space: birth, life, velocity)
for o in [o for o in bpy.data.objects if o.name.startswith(("S9_Drop",))]: bpy.data.objects.remove(o, do_unlink=True)
P, B, LF, V = [], [], [], []
rd = random.Random(77)
def gvel(f):
    a, b = PATH[max(FS - 1, f - 1)][0], PATH[min(FE + 10, f + 1)][0]; return (b - a) * 12.0     # m/s
for f in range(FH + 1, FE):
    if f < FC:
        n_ = 1 if rd.random() < 0.7 else 2
    else:
        n_ = 1 if rd.random() < 0.45 else 0
    for _ in range(n_):
        c, q = PATH[f]
        if f < FC:
            d = (q @ D_L).normalized(); jit = Vector((rd.gauss(0, 0.25), rd.gauss(0, 0.25), rd.gauss(0, 0.25)))
            p = c + (d + jit * 0.3).normalized() * (GR + 0.003)
            v = gvel(f) * rd.uniform(0.6, 0.95) + (d + jit).normalized() * rd.uniform(0.01, 0.05)
        else:                                                      # between the fingers: round the cup, drifting up and out
            a_ = rd.uniform(0, 2 * math.pi); d = Vector((math.cos(a_), math.sin(a_), rd.uniform(-0.1, 0.5))).normalized()
            p = c + d * (GR + 0.018); v = (d * 0.6 + Vector((0, 0, 1.0))).normalized() * rd.uniform(0.008, 0.035)
        P.append(p); B.append(float(f) + rd.random()); LF.append(400.0); V.append(v)
me = bpy.data.meshes.new("S9_DropCloud"); me.from_pydata([tuple(p) for p in P], [], [])
for name, vals in (("birth", B), ("life", LF)):
    at_ = me.attributes.new(name, 'FLOAT', 'POINT'); at_.data.foreach_set("value", vals)
at_ = me.attributes.new("vel", 'FLOAT_VECTOR', 'POINT'); at_.data.foreach_set("vector", [x for v in V for x in v])
cloud = bpy.data.objects.new("S9_DropCloud", me); CV2.objects.link(cloud)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.0022); dm = bpy.data.meshes.new("S9_Drop"); bm.to_mesh(dm); bm.free()
for p_ in dm.polygons: p_.use_smooth = True
wm = bpy.data.materials.get("S9_Water") or bpy.data.materials.new("S9_Water"); wm.use_nodes = True
bs = next(n for n in wm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
bs.inputs["Base Color"].default_value = (0.95, 0.98, 1.0, 1); bs.inputs["Roughness"].default_value = 0.0; bs.inputs["IOR"].default_value = 1.333
bs.inputs["Transmission Weight"].default_value = 1.0; wm.use_raytrace_refraction = True; wm.thickness_mode = 'SPHERE'
dm.materials.append(wm)
drop = bpy.data.objects.new("S9_Drop", dm); CV2.objects.link(drop); drop.location = (0, 0, -50); drop.hide_render = True
ng = bpy.data.node_groups.get("TN_SparkGN")                      # same analytic mover as the sparks (id, drag, cull)
ng2 = ng.copy(); ng2.name = "S9_DropGN"
for n in ng2.nodes:
    if n.bl_idname == "GeometryNodeObjectInfo": n.inputs["Object"].default_value = drop
    if n.bl_idname == "FunctionNodeRandomValue" and n.inputs["Min"].default_value == 0.5:
        n.inputs["Min"].default_value = 0.4; n.inputs["Max"].default_value = 1.8
    if n.bl_idname == "ShaderNodeMath" and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value - 0.35) < 1e-6:
        n.inputs[1].default_value = 0.0                                   # zero g, no air: no drag
old = bpy.data.node_groups.get("S9_DropGN.001")
mod = cloud.modifiers.new("drops", 'NODES'); mod.node_group = ng2
# ---------------- cameras
CAMC = bpy.data.collections["CAMS_S7"]
def cam(name, lens, fstop, focus, path, tgt, f0, f1, shake=0.0):
    c = bpy.data.objects.get(name)
    if c is None:
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); CAMC.objects.link(c)
    c.animation_data_clear(); c.constraints.clear(); d = c.data
    d.lens = lens; d.sensor_width = 36; d.clip_start = 0.01; d.clip_end = 3000
    d.dof.use_dof = fstop is not None
    if fstop: d.dof.aperture_fstop = fstop; d.dof.focus_object = focus; d.dof.aperture_blades = 7; d.dof.aperture_ratio = 1.0
    c.rotation_mode = 'XYZ'
    for f_ in range(f0, f1 + 1):
        t = (f_ - f0) / max(1, f1 - f0); t = t * t * (3 - 2 * t)
        p = path(f_, t); j = math.exp(-max(0, f_ - FS) / 5.0) * (1.0 if f_ >= FS else 0.0)
        sh = Vector((noise.noise(Vector((f_ * 0.9, 0, 0))), noise.noise(Vector((0, f_ * 0.8, 0))), noise.noise(Vector((0, 0, f_ * 0.95))))) * (0.004 + shake * j)
        c.location = p + sh; c.rotation_euler = (tgt(f_) - c.location).to_track_quat('-Z', 'Y').to_euler()
        c.keyframe_insert("location", frame=f_); c.keyframe_insert("rotation_euler", frame=f_)
    return c
glob = lambda f_: PATH[max(FS - 1, min(FE + 10, f_))][0]
feye = bpy.data.objects["FOC7_EyeL"]
c1 = cam("CAM_9g1", 26, 4.0, g, lambda f_, t: Vector((0.78, -0.62, 1.18)).lerp(Vector((0.74, -0.58, 1.17)), t), lambda f_: Vector((0.12, -0.42, 1.0)), FS - 14, FS + 30, 0.03)
c2 = cam("CAM_9g2", 50, 4.0, g, lambda f_, t: Vector((0.66, -0.58, 1.14)), lambda f_: glob(f_).lerp(HIT, 0.5), FS + 2, FS + 34, 0.01)
# 9g3: on the crack's side, the crack face-on, the cabin and Naiwa behind; focus on the cracked surface
fcr = bpy.data.objects.get("S9_FocusCrack") or bpy.data.objects.new("S9_FocusCrack", None)
if fcr.name not in CAMC.objects: CAMC.objects.link(fcr)
fcr.animation_data_clear()
def crack_dir(f_):
    c_, q_ = PATH[max(FS - 1, min(FE + 10, f_))]; return (q_ @ D_L).normalized()
for f_ in range(FS + 20, FC + 10):
    fcr.location = glob(f_) + crack_dir(f_) * GR; fcr.keyframe_insert("location", frame=f_)
c3 = cam("CAM_9g3", 65, 4.0, fcr, lambda f_, t: Vector((0.20, -0.64, 0.88)).lerp(Vector((0.24, -0.58, 0.89)), t),
         lambda f_: glob(f_), FS + 32, FC + 6)          # low on the console, looking up at the cracked face, Naiwa behind it
c4 = cam("CAM_9h1", 35, 4.0, g, lambda f_, t: Vector((-0.30, -0.78, 1.02)).lerp(Vector((-0.26, -0.72, 1.03)), t), lambda f_: Vector((0.18, -0.12, 1.02)), FC - 20, FC + 40)
c5 = cam("CAM_9h2", 65, 2.0, g, lambda f_, t: Vector((0.58, -0.48, 1.04)).lerp(Vector((0.52, -0.44, 1.05)), t), lambda f_: glob(f_) + Vector((0.0, 0.0, 0.03)), FC + 20, FE)
print("9g/9h: stop", FS, "hit", FH, "catch", FC, "drops", len(P), "catch at", tuple(round(x, 3) for x in CATCH))
