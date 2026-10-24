"""Scene 'Cockpit' during the passage (9c-9e, cockpit frames 1740-1860): emotional close-ups with the light
flowing outside, abstract conceptual landscapes (in the spirit of 2001's star gate and Contact's wormhole): the canopy fills with radial
streams of coloured light, and through them, smeared and false-coloured, the things Naiwa carries in memory (lotus seas,
the dried pond, the family photo, the village, Grandpa) stream outward from the centre of the view.
- World W_Cockpit gets a keyed TUNNEL mix (0 before 1736, 1 from 1740): radial streak field + the memory strip
  (tex/memory_strip.png, 8 GPT stills) in a tunnel mapping, hue cycling with time.
- Sweeping coloured lights wash over Naiwa and the cabin; practicals dim; the camera shakes a little.
- Naiwa: eyes wide on the light, pupils open, head follows a sweep, a breath; the seed glows with the light.
- Cameras CAM_9c (face CU 85 mm), CAM_9d (POV, 22 mm), CAM_9e (globe INS 85 mm). Run after cockpit_space.py,
  shots_act2_s7.py. Re-runnable."""
import bpy, math, random
from mathutils import Vector, Matrix, noise
R_ = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
sc = bpy.data.scenes["Cockpit"]; bpy.context.window.scene = sc
T0, T1 = 1740, 1860
w = sc.world; nt = w.node_tree; N, L = nt.nodes, nt.links.new
bg = next(n for n in N if n.bl_idname == "ShaderNodeBackground")
# the sky colour feeding the background: the sun-disk sum (Vector Math.002), whatever a previous run left behind
_lk = bg.inputs["Color"].links
src_node = _lk[0].from_node if _lk else None
if src_node is None or src_node.name.startswith("TUN_"):
    src_node = N.get("Vector Math.002")
src_col = src_node.outputs[0]
for n in [n for n in N if n.name.startswith("TUN_")]:
    N.remove(n)


def node(t, name, **kw):
    n = N.new(t); n.name = name
    for k, v in kw.items(): setattr(n, k, v)
    return n


def m_(op, a, b=None, c=None, name=None):
    n = node("ShaderNodeMath", name or f"TUN_m{len(N)}", operation=op)
    for k_, x in enumerate((a, b, c)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[k_].default_value = x
        else: L(x, n.inputs[k_])
    return n.outputs[0]


tc = node("ShaderNodeTexCoord", "TUN_tc"); sp = node("ShaderNodeSeparateXYZ", "TUN_sep"); L(tc.outputs["Generated"], sp.inputs[0])
tv = node("ShaderNodeValue", "TUN_T")
# forward in the cockpit is -Y: f = -y; radial = sqrt(x^2 + z^2); s = log(f / r) (a tunnel depth coordinate); angle around
f = m_('MULTIPLY', sp.outputs["Y"], -1.0)
r = m_('SQRT', m_('ADD', m_('MULTIPLY', sp.outputs["X"], sp.outputs["X"]), m_('MULTIPLY', sp.outputs["Z"], sp.outputs["Z"])))
depth = m_('LOGARITHM', m_('DIVIDE', m_('MAXIMUM', m_('ADD', f, 1.05), 0.02), m_('MAXIMUM', r, 0.02)), 2.718)
ang = m_('ARCTAN2', sp.outputs["Z"], sp.outputs["X"])
u = m_('MULTIPLY_ADD', ang, 0.5 / math.pi, 0.5)
# the same tunnel as the exterior (tunnel_v2.py): the GPT nebulae smeared along the flight, desaturated and deepened,
# scrolling outward from the centre of the view, plus the far universe's stars streaking; faint memories in a band
GEN = "~/Desktop/奶蛙_生图素材包/生成结果"
def neb(img, along, around, speed, gain, tint):
    t = node("ShaderNodeTexImage", f"TUN_n{len(N)}"); t.image = bpy.data.images.load(img, check_existing=True); t.extension = 'REPEAT'; t.interpolation = 'Cubic'
    cv = node("ShaderNodeCombineXYZ", f"TUN_nv{len(N)}"); L(m_('MULTIPLY', u, around), cv.inputs[0])
    L(m_('MULTIPLY_ADD', depth, along, m_('MULTIPLY', tv.outputs[0], speed)), cv.inputs[1]); L(cv.outputs[0], t.inputs["Vector"])
    hs = node("ShaderNodeHueSaturation", f"TUN_nh{len(N)}"); hs.inputs["Saturation"].default_value = 0.35; L(t.outputs["Color"], hs.inputs["Color"])
    gm = node("ShaderNodeGamma", f"TUN_ng{len(N)}"); gm.inputs["Gamma"].default_value = 3.2; L(hs.outputs[0], gm.inputs["Color"])
    mu = node("ShaderNodeVectorMath", f"TUN_nm{len(N)}", operation='MULTIPLY'); L(gm.outputs[0], mu.inputs[0]); mu.inputs[1].default_value = tuple(x * gain for x in tint)
    return mu.outputs[0]
def add(a, b):
    n = node("ShaderNodeVectorMath", f"TUN_ad{len(N)}", operation='ADD'); L(a, n.inputs[0]); L(b, n.inputs[1]); return n.outputs[0]
c_ = neb(f"{GEN}/101_space_nebula_teal.png", 0.12, 5.0, -0.22, 0.8, (0.85, 0.97, 1.0))
c_ = add(c_, neb(f"{GEN}/103_space_nebula_magenta.png", 0.18, 7.0, -0.16, 0.25, (1.0, 0.92, 0.95)))
c_ = add(c_, neb(f"{GEN}/102_space_dust_gold.png", 0.10, 4.0, -0.3, 1.0, (1.0, 0.86, 0.62)))
st_ = node("ShaderNodeTexEnvironment", "TUN_stars"); st_.image = bpy.data.images.load(f"{R_}/tex/tunnel_far.exr", check_existing=True)
lat = m_('SINE', m_('MULTIPLY_ADD', depth, 1.6, m_('MULTIPLY', tv.outputs[0], -2.6)))
dv = node("ShaderNodeCombineXYZ", "TUN_sdv"); L(m_('COSINE', m_('MULTIPLY', u, 6.2832)), dv.inputs[0]); L(m_('SINE', m_('MULTIPLY', u, 6.2832)), dv.inputs[1]); L(m_('MULTIPLY', lat, 0.85), dv.inputs[2])
L(dv.outputs[0], st_.inputs["Vector"])
sg = node("ShaderNodeVectorMath", "TUN_sg", operation='SCALE'); L(st_.outputs["Color"], sg.inputs[0]); sg.inputs["Scale"].default_value = 3.0
c_ = add(c_, sg.outputs[0])
# memories: faint, desaturated, in a band around the view centre (visions, not pictures)
mem = node("ShaderNodeTexImage", "TUN_mem"); mem.image = bpy.data.images.load(f"{R_}/tex/memory_strip.png", check_existing=True)
mem.extension = 'REPEAT'; mem.interpolation = 'Linear'
mv = node("ShaderNodeCombineXYZ", "TUN_mv"); L(u, mv.inputs[0]); L(m_('MULTIPLY_ADD', depth, 0.45, m_('MULTIPLY', tv.outputs[0], -0.32)), mv.inputs[1])
L(mv.outputs[0], mem.inputs["Vector"])
mhs = node("ShaderNodeHueSaturation", "TUN_mhs"); mhs.inputs["Saturation"].default_value = 0.45; L(mem.outputs["Color"], mhs.inputs["Color"])
mgm = node("ShaderNodeGamma", "TUN_mgm"); mgm.inputs["Gamma"].default_value = 2.0; L(mhs.outputs[0], mgm.inputs["Color"])
ring = node("ShaderNodeMapRange", "TUN_ring", interpolation_type='SMOOTHSTEP'); L(depth, ring.inputs["Value"])
ring.inputs["From Min"].default_value = -0.2; ring.inputs["From Max"].default_value = 0.9
ring2 = node("ShaderNodeMapRange", "TUN_ring2", interpolation_type='SMOOTHSTEP'); L(depth, ring2.inputs["Value"])
ring2.inputs["From Min"].default_value = 2.4; ring2.inputs["From Max"].default_value = 1.4
mvis = node("ShaderNodeValue", "TUN_MemVis"); mvis.outputs[0].default_value = 0.12
band = m_('MULTIPLY', m_('MULTIPLY', ring.outputs[0], ring2.outputs[0]), mvis.outputs[0])
mb = node("ShaderNodeVectorMath", "TUN_mb", operation='SCALE'); L(mgm.outputs[0], mb.inputs[0]); L(band, mb.inputs["Scale"])
a2p = node("ShaderNodeVectorMath", "TUN_a2p", operation='ADD'); L(c_, a2p.inputs[0]); L(mb.outputs[0], a2p.inputs[1])
dm = node("ShaderNodeMapRange", "TUN_dmask", interpolation_type='SMOOTHSTEP'); L(depth, dm.inputs["Value"])   # the tunnel recedes: dark straight up/sideways
dm.inputs["From Min"].default_value = 0.75; dm.inputs["From Max"].default_value = 1.6
a2 = node("ShaderNodeVectorMath", "TUN_a2", operation='SCALE'); L(a2p.outputs[0], a2.inputs[0]); L(dm.outputs[0], a2.inputs["Scale"])
mixw = node("ShaderNodeMix", "TUN_mix", data_type='RGBA'); fac = node("ShaderNodeValue", "TUN_On")
tg_ = node("ShaderNodeVectorMath", "TUN_gain", operation='SCALE'); L(a2.outputs[0], tg_.inputs[0]); tg_.inputs["Scale"].default_value = 0.35   # x4 camera-ray lift downstream
L(fac.outputs[0], mixw.inputs[0]); L(src_col, mixw.inputs[6]); L(tg_.outputs[0], mixw.inputs[7])
L(mixw.outputs[2], bg.inputs["Color"])
# keys: off in scene 7, on for the passage; time runs (world node keys may live on the world or on its node tree)
def world_fcurves():
    out = []
    for idb in (w, nt):
        ad = idb.animation_data
        if ad and ad.action:
            for l_ in ad.action.layers:
                for s_ in l_.strips:
                    for cb in s_.channelbags:
                        out += [(cb, fc) for fc in cb.fcurves]
    return out
for cb, fc in world_fcurves():
    if "TUN_" in fc.data_path:
        cb.fcurves.remove(fc)
for f_, v_ in ((1, 0.0), (T0 - 4, 0.0), (T0, 1.0)):
    fac.outputs[0].default_value = v_; fac.outputs[0].keyframe_insert("default_value", frame=f_)
for f_, v_ in ((T0 - 12, 0.0), (T1 + 12, (T1 - T0 + 24) / 24.0)):
    tv.outputs[0].default_value = v_; tv.outputs[0].keyframe_insert("default_value", frame=f_)
for cb, fc in world_fcurves():
    if "TUN_On" in fc.data_path:
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    if "TUN_T" in fc.data_path:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        fc.extrapolation = 'LINEAR'
# ---------------- sweeping coloured lights (they ride the streams), practicals dimmed for the passage
CV2 = bpy.data.collections["COCKPIT_V2"]
for n in [o.name for o in CV2.objects if o.name.startswith("TUN_L")]:
    bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
COLS = ((0.55, 0.85, 1.0), (1.0, 0.8, 0.5), (1.0, 0.92, 0.82), (0.5, 0.75, 1.0))     # the tunnel's palette: gold, white, cold blue
for k, col in enumerate(COLS):
    # spots outside the canopy, sweeping across the cabin: hard light, the mullions' shadows race over his face
    ld = bpy.data.lights.get(f"TUN_L{k}")
    if ld: bpy.data.lights.remove(ld)
    ld = bpy.data.lights.new(f"TUN_L{k}", 'SPOT'); ld.spot_size = math.radians(55); ld.spot_blend = 0.6; ld.shadow_soft_size = 0.06; ld.color = col
    lo = bpy.data.objects.new(f"TUN_L{k}", ld); CV2.objects.link(lo); lo.rotation_mode = 'QUATERNION'
    for f_ in range(T0 - 12, T1 + 13, 2):
        t = (f_ - T0) / 24.0; ph = k / len(COLS)
        cyc = (t * 0.7 + ph) % 1.0
        a = math.radians(-70 + 140 * cyc) * (1 if k % 2 == 0 else -1)            # sweeps across the canopy, side to side
        el = math.radians(12 + 18 * math.sin(t * 1.3 + k))
        pos = Vector((math.sin(a) * 2.6 * math.cos(el), -math.cos(a) * 2.6 * math.cos(el), 1.15 + 2.6 * math.sin(el)))
        tgt = Vector((0.0, -0.05, 1.05)) + Vector((0.25 * math.sin(t * 2.1 + k), 0, 0.15 * math.cos(t * 1.7 + k)))
        lo.location = pos; lo.rotation_quaternion = (tgt - pos).to_track_quat('-Z', 'Y')
        on = 1.0 if f_ >= T0 else 0.0
        ld.energy = on * 350.0 * math.sin(math.pi * cyc) ** 2
        lo.keyframe_insert("location", frame=f_); lo.keyframe_insert("rotation_quaternion", frame=f_); ld.keyframe_insert("energy", frame=f_)
    lo.light_linking.receiver_collection = bpy.data.collections.get("CP2_GLASS_EXCL")
BASE_E = {"CP2_AmberL": 14.0, "CP2_AmberR": 7.0, "CP2_TealDash": 22.0, "CP2_Fill": 18.0, "CP2_Overhead.001": 4.0,
          "CP2_Sun": 3.2, "CP2_Rim": 28.0}                                  # design values (no compounding on re-runs)
for n_, e0 in BASE_E.items():
    L_ = bpy.data.objects.get(n_)
    if not L_: continue
    d = L_.data
    if d.animation_data and d.animation_data.action:
        for fc in [fc for l_ in d.animation_data.action.layers for s_ in l_.strips for cb in s_.channelbags for fc in cb.fcurves if fc.data_path == "energy"]:
            for i_ in reversed(range(len(fc.keyframe_points))):
                if fc.keyframe_points[i_].co.x >= T0 - 6: fc.keyframe_points.remove(fc.keyframe_points[i_])
    d.energy = e0; d.keyframe_insert("energy", frame=T0 - 4)
    d.energy = 0.0 if n_ in ("CP2_Sun",) else e0 * 0.08; d.keyframe_insert("energy", frame=T0); d.energy = e0   # no sun inside the throat; practicals glow, barely light
    for fc in [fc for l_ in d.animation_data.action.layers for s_ in l_.strips for cb in s_.channelbags for fc in cb.fcurves if fc.data_path == "energy"]:
        for kp in fc.keyframe_points:
            if kp.co.x >= T0 - 4: kp.interpolation = 'CONSTANT'
whl = bpy.data.objects.get("CP2_WHLight")
if whl:
    d = whl.data
    for fc in [fc for l_ in d.animation_data.action.layers for s_ in l_.strips for cb in s_.channelbags for fc in cb.fcurves if fc.data_path == "energy"]:
        for i_ in reversed(range(len(fc.keyframe_points))):
            if T0 - 6 <= fc.keyframe_points[i_].co.x <= T1 + 20: fc.keyframe_points.remove(fc.keyframe_points[i_])
    d.energy = 0.0; d.keyframe_insert("energy", frame=T0)
# ---------------- Naiwa: awe
nw = Actor("Naiwa_Rig", "Naiwa_Mouth")
nw.clear_range(T0 - 8, T1 + 8)
sc.frame_set(1436); bpy.context.view_layer.update()
nw.hold_all(T0 - 8)
E = nw.eyes_mid()
def ahead(f, dx=0.0, dz=0.0):
    return E + Vector((dx, -8.0, dz))
nw.look(T0, ahead(T0, 0.0, 0.6)); nw.face(T0 + 6, ahead(T0, 0.0, 0.8), share=0.65, spine_share=0.06)
nw.pupil(T0, 0.9); nw.lids(T0, -0.08)
nw.glance(T0 + 34, ahead(T0, -2.2, 1.6)); nw.face(T0 + 42, ahead(T0, -2.0, 1.4), share=0.6, spine_share=0.06)   # follows a sweep
nw.glance(T0 + 70, ahead(T0, 1.8, 0.4)); nw.face(T0 + 78, ahead(T0, 1.6, 0.6), share=0.6, spine_share=0.06)
nw.blink(T0 + 58, dur=7)
nw.glance(T0 + 96, ahead(T0, 0.0, 0.9)); nw.face(T0 + 104, ahead(T0, 0.0, 0.9), share=0.65, spine_share=0.07)
nw.micro_saccades(T0 + 2, T1, seed=21, deg=0.7)
nw.hold_all(T1 + 8)
# the seed answers the light: brighter, pulsing with the sweeps
sm = bpy.data.materials["GL_Seed_A2"]; sv = sm.node_tree.nodes["SeedGlow"].outputs[0]
gl = bpy.data.objects["GL_Light.A2"].data
for f_ in range(T0 - 8, T1 + 9, 6):
    t = (f_ - T0) / 24.0; p = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 0.9)
    sv.default_value = 0.35 + 0.35 * p if f_ >= T0 else 0.2; sv.keyframe_insert("default_value", frame=f_)
    gl.energy = (0.012 + 0.02 * p) if f_ >= T0 else 0.008; gl.keyframe_insert("energy", frame=f_)
# ---------------- cameras (with a small shake)
CAMC = bpy.data.collections["CAMS_S7"]
def cam(name, lens, fstop, focus, path, tgt):
    c = bpy.data.objects.get(name)
    if c is None:
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); CAMC.objects.link(c)
    c.animation_data_clear(); c.constraints.clear(); d = c.data
    d.lens = lens; d.sensor_width = 36; d.clip_start = 0.01; d.clip_end = 3000
    d.dof.use_dof = fstop is not None
    if fstop: d.dof.aperture_fstop = fstop; d.dof.focus_object = focus; d.dof.aperture_blades = 7; d.dof.aperture_ratio = 1.0
    c.rotation_mode = 'XYZ'
    for f_ in range(T0 - 12, T1 + 13, 1):
        t = (f_ - (T0 - 12)) / (T1 - T0 + 24); t = t * t * (3 - 2 * t)
        p = path[0].lerp(path[1], t)
        sh = Vector((noise.noise(Vector((f_ * 0.9, 0, 0))), noise.noise(Vector((0, f_ * 0.8, 0))), noise.noise(Vector((0, 0, f_ * 0.95))))) * 0.0035   # high-frequency rattle (the hull hums)
        c.location = p + sh; c.rotation_euler = (tgt(f_) - c.location).to_track_quat('-Z', 'Y').to_euler()
        c.keyframe_insert("location", frame=f_); c.keyframe_insert("rotation_euler", frame=f_)
    return c
feye = bpy.data.objects["FOC7_EyeL"]
def eye_t(f_):
    sc.frame_set(f_); bpy.context.view_layer.update(); return nw.eyes_mid() + Vector((0.02, 0, -0.02))
EYES = {f_: eye_t(f_) for f_ in range(T0 - 12, T1 + 13, 1)}
c9c = cam("CAM_9c", 65, 2.8, feye, (Vector((0.16, -0.78, 1.16)), Vector((0.12, -0.72, 1.17))), lambda f_: EYES[f_] + Vector((0.0, 0.0, -0.01)))   # just inside the glass: the light sweeps across his face
c9d = cam("CAM_9d", 24, None, None, (Vector((0.05, -0.16, 1.2)), Vector((-0.05, -0.26, 1.22))), lambda f_: Vector((0.6 * math.sin((f_ - T0) / 40.0), -5.0, 1.45)))
g = bpy.data.objects["GL_Shell.A2"]
c9e = cam("CAM_9e", 65, 2.8, g, (Vector((0.58, -0.36, 0.9)), Vector((0.48, -0.48, 0.905))), lambda f_: g.matrix_world.translation + Vector((0.0, 0.0, 0.0)))   # low: the seed under his protective fingers
# ---------------- the cockpit rattles: switch bats, knobs, lamps, cables, the photo's tape, the clamp prongs and the seat
# jitter at high frequency (1-3 mm), only during the passage (noise F-modifiers with blend in/out)
rnd = random.Random(5)
SHAKERS = [o for o in CV2.objects if o.type in ('MESH', 'CURVE') and o.name.startswith(("CP2_TogF", "CP2_TogO", "CP2_TogS", "CP2_TogP", "CP2_Knob",
           "CP2_Lamp", "CP2_Cable", "CP2_Tape", "CP2_ClampProng", "CP2_Screen", "CP2_Bezel", "CP2_Num", "CP2_Photo"))]
for o in SHAKERS:
    if o.animation_data and o.animation_data.action:
        fcs = [fc for l_ in o.animation_data.action.layers for s_ in l_.strips for cb in s_.channelbags for fc in cb.fcurves if fc.data_path == "location"]
    else:
        fcs = []
    if not fcs:
        o.keyframe_insert("location", frame=1)
        fcs = [fc for l_ in o.animation_data.action.layers for s_ in l_.strips for cb in s_.channelbags for fc in cb.fcurves if fc.data_path == "location"]
    amp = 0.0025 if o.name.startswith("CP2_Cable") else 0.0012
    for fc in fcs:
        for md in [md for md in fc.modifiers if md.type == 'NOISE']:
            fc.modifiers.remove(md)
        md = fc.modifiers.new('NOISE'); md.scale = rnd.uniform(0.7, 1.4); md.strength = amp * 2; md.phase = rnd.uniform(0, 100); md.depth = 1
        md.use_restricted_range = True; md.frame_start = T0; md.frame_end = T1 + 12; md.blend_in = 6; md.blend_out = 6
print("rattling objects:", len(SHAKERS))
# ambient: during the passage the cabin is lit by the sweeping lights, not by a glowing world (non-camera rays x0.12)
cgn = N.get("CP_CamGain")
if cgn:
    for f_, v_ in ((T0 - 4, 1.0), (T0, 0.12)):
        cgn.inputs["To Min"].default_value = v_; cgn.inputs["To Min"].keyframe_insert("default_value", frame=f_)
    for cb, fc in world_fcurves():
        if "CP_CamGain" in fc.data_path:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
# the screens glitch: emission stutters (2-3 frame steps), some frames drop out
rg = random.Random(31)
for mname in [m.name for m in bpy.data.materials if m.name.startswith("CP2_UI_")]:
    m = bpy.data.materials[mname]; bsd = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bsd: continue
    es = bsd.inputs["Emission Strength"]; base = es.default_value
    f_ = T0
    es.keyframe_insert("default_value", frame=T0 - 2)
    while f_ < T1 + 12:
        es.default_value = base * (0.0 if rg.random() < 0.12 else rg.uniform(0.5, 1.7)); es.keyframe_insert("default_value", frame=f_)
        f_ += rg.choice((2, 2, 3, 4))
    es.default_value = base
    ad = m.node_tree.animation_data
    if ad and ad.action:
        for l_ in ad.action.layers:
            for s_ in l_.strips:
                for cb in s_.channelbags:
                    for fc in cb.fcurves:
                        if "Emission Strength" in fc.data_path:
                            for k in fc.keyframe_points:
                                if k.co.x >= T0 - 2: k.interpolation = 'CONSTANT'
# detail inserts (close, shallow, handheld rattle)
tog = min([o for o in CV2.objects if o.name.startswith("CP2_TogO") and not o.name.endswith("_bat")],
          key=lambda o: (o.matrix_world.translation - Vector((0.0, -0.2, 1.57))).length)
photo = bpy.data.objects["CP2_Photo"]; nav = bpy.data.objects["CP2_Screen_ui_traj"]
c9i1 = cam("CAM_9i1", 50, 2.0, tog, (Vector((0.24, 0.06, 1.40)), Vector((0.20, 0.03, 1.41))), lambda f_: tog.matrix_world.translation)
c9i2 = cam("CAM_9i2", 65, 2.8, photo, (Vector((-0.22, -0.34, 0.96)), Vector((-0.24, -0.32, 0.95))), lambda f_: photo.matrix_world.translation)
c9i3 = cam("CAM_9i3", 50, 2.8, nav, (Vector((-0.02, -0.30, 1.06)), Vector((-0.05, -0.33, 1.05))), lambda f_: nav.matrix_world.translation)
print("cockpit tunnel: frames", T0, T1)
