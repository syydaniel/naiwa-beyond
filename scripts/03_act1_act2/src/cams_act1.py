"""Act 1 coverage: one continuous performance, cut across ~20 cameras: opening B-roll, shot / reverse-shot dialogue
(over-the-shoulder + clean singles on each other's eyeline), inserts (stick hand, pod snap, seed macro, glow on the face),
launch coverage (eye in the flash, face in the blast, ground tremor). Run after shots_act1.py and s05b_sky.py. Re-runnable."""
import bpy, math
from mathutils import Vector, Matrix
R_ = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
sc.frame_start, sc.frame_end = 25, 960
nw = Actor("Naiwa_Rig", "Naiwa_Mouth"); gp = Actor("Grandpa_Rig", "Grandpa_Mouth")
GPOS, NPOS = Vector((-0.40, 14.2, 0.0)), Vector((0.40, 14.2, 0.0))
PAD = Vector((-95.0, 260.0, 0.0))
CAMC = bpy.data.collections.get("ACT1_CAMS") or bpy.data.collections.new("ACT1_CAMS")
if CAMC.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(CAMC)


def at(f):
    sc.frame_set(f); bpy.context.view_layer.update()


def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.get(name)
    if e is None:
        e = bpy.data.objects.new(name, None); CAMC.objects.link(e)
    e.animation_data_clear(); e.constraints.clear(); e.parent = None
    e.location = loc; e.empty_display_size = 0.03
    return e


def cam(name, lens, fstop=None, focus=None):
    c = bpy.data.objects.get(name)
    if c is None:
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); CAMC.objects.link(c)
    c.animation_data_clear(); c.constraints.clear()
    if c.data.animation_data:
        c.data.animation_data_clear()
    d = c.data; d.lens = lens; d.sensor_width = 36; d.sensor_fit = 'HORIZONTAL'; d.clip_start = 0.005; d.clip_end = 5000
    d.dof.use_dof = fstop is not None
    if fstop:
        d.dof.aperture_fstop = fstop; d.dof.focus_object = focus
        d.dof.aperture_ratio = 1.6          # anamorphic: oval bokeh
        d.dof.aperture_blades = 0
    return c


def aim(c, target):
    t = c.constraints.new('TRACK_TO'); t.target = target; t.track_axis = 'TRACK_NEGATIVE_Z'; t.up_axis = 'UP_Y'


def kpos(c, f, loc):
    c.location = loc; c.keyframe_insert("location", frame=f)


def kloc(e, f, loc):
    e.location = loc; e.keyframe_insert("location", frame=f)


def cornea_focus(name, eye_obj):
    e = empty(name); eo = bpy.data.objects[eye_obj]
    e.parent = eo; e.matrix_parent_inverse = Matrix()
    r_local = max(eo.data.vertices[i].co.length for i in range(0, len(eo.data.vertices), 37))
    e.location = (0, 0, r_local * 0.95)
    return e


FG = cornea_focus("FOC2_GrandpaEye", "Grandpa_Eye"); FN = cornea_focus("FOC2_NaiwaEye", "Naiwa_Eye.R")


def focus_pull(name, a_obj, b_obj, f0, f1):
    """a focus-puller's rack: the focus point glides from A to B with ease in/out (Bezier on the blend), never jumps"""
    e = empty(name)
    ca = e.constraints.new('COPY_LOCATION'); ca.target = a_obj
    cb = e.constraints.new('COPY_LOCATION'); cb.target = b_obj; cb.name = "toB"
    cb.influence = 0.0; cb.keyframe_insert("influence", frame=f0)
    cb.influence = 1.0; cb.keyframe_insert("influence", frame=f1)
    return e
at(330); GPF = gp.eyes_mid(); NWF = nw.eyes_mid()
dGN = Vector(((GPF - NWF).x, (GPF - NWF).y, 0)).normalized()     # from Naiwa toward Grandpa (about -X)
FWD = Vector((0, -1, 0))
SH = []                                                            # (f0, f1, camera, plate)

# ---------------- opening B-roll under L01 (3D sets modeled after the GPT references): the dried pond, the empty huts
boat = bpy.data.objects["BR_Boat"]; bl = boat.matrix_world.translation.copy()
if bpy.data.objects.get("BR2_PondCam0"):                          # the src/broll_v2.py set: low at the bank, f/2, flakes -> boat
    C0, C1 = bpy.data.objects["BR2_PondCam0"].location.copy(), bpy.data.objects["BR2_PondCam1"].location.copy()
    tb = empty("TGT_Pond"); kloc(tb, 25, bl.lerp(bpy.data.objects["BR2_PondFG"].location, 0.62) + Vector((0, 0, -0.05)))
    kloc(tb, 44, bl.lerp(bpy.data.objects["BR2_PondFG"].location, 0.55) + Vector((0, 0, -0.05)))
    kloc(tb, 76, bl + Vector((0, 0, -0.05)))
    fpond = focus_pull("FOC_PondPull", bpy.data.objects["BR2_PondFG"], boat, 44, 58)
    c = cam("CAM_A1_pond", 50, 2.0, fpond); aim(c, tb)
    kpos(c, 25, C0); kpos(c, 76, C1)
else:
    tb = empty("TGT_Pond", bl + Vector((0.0, 0.0, 0.15)))
    c = cam("CAM_A1_pond", 32, 4.0, tb); aim(c, tb)
    kpos(c, 25, bl + Vector((-3.4, -5.2, 0.55))); kpos(c, 76, bl + Vector((-2.7, -4.3, 0.48)))
SH.append((25, 76, c, "storm"))
h1 = bpy.data.objects["BR_Hut1"]; door = h1.matrix_world @ Vector((1.9, 0, 0.75))
dd = (h1.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized(); ds = Vector((-dd.y, dd.x, 0))
if bpy.data.objects.get("BR2_HutFlagFocus"):                      # the broll_v2.py set: 50 mm f/1.8, faded cloth strips in the foreground -> the empty doorway
    ff_, fd_ = bpy.data.objects["BR2_HutFlagFocus"], bpy.data.objects["BR2_HutDoorFocus"]
    d0 = h1.matrix_world @ Vector((1.8, 0, 0))
    th_ = empty("TGT_Huts"); kloc(th_, 77, d0 + dd * 0.9 - ds * 0.35 + Vector((0, 0, 0.62))); kloc(th_, 112, d0 + dd * 0.6 - ds * 0.1 + Vector((0, 0, 0.6)))
    fhut = focus_pull("FOC_HutPull", ff_, fd_, 88, 102)
    c = cam("CAM_A1_huts", 50, 2.8, fhut); aim(c, th_)
    kpos(c, 77, d0 + dd * 4.6 - ds * 1.9 + Vector((0, 0, 0.78))); kpos(c, 112, d0 + dd * 4.45 - ds * 1.45 + Vector((0, 0, 0.8)))
else:
    th_ = empty("TGT_Huts"); kloc(th_, 77, door + Vector((0, 0, 0.1))); kloc(th_, 112, door + ds * 0.8 + Vector((0, 0, 0.15)))
    cl = bpy.data.objects["BR_Cloth1"]
    c = cam("CAM_A1_huts", 35, 4.0, cl); aim(c, th_)
    kpos(c, 77, door + dd * 4.6 - ds * 1.8 + Vector((0, 0, 0.35))); kpos(c, 112, door + dd * 4.4 - ds * 0.6 + Vector((0, 0, 0.4)))
SH.append((77, 112, c, "rev_ns"))
pud = bpy.data.objects["DU_Puddle"]; pc = sum((pud.matrix_world @ Vector(b) for b in pud.bound_box), Vector()) / 8
tp = empty("TGT_Open2", pc + Vector((-0.05, -0.15, 0.02)))
c = cam("CAM_A1_open_puddle", 50, 2.0, tp); aim(c, tp)
kpos(c, 113, pc + Vector((0.55, 0.48, 0.09))); kpos(c, 160, pc + Vector((0.50, 0.44, 0.09)))
SH.append((113, 160, c, "rev"))

# ---------------- S02: the wide, the stick hand, the storm
SH.append((161, 240, bpy.data.objects["CAM_S02"], "storm"))
at(260); hw = gp.world("hand.R")
th = empty("TGT_Hand"); th.parent = gp.rig; th.parent_type = 'BONE'; th.parent_bone = "hand.R"; th.matrix_parent_inverse = Matrix()
th.location = (0, 0, 0)
c = cam("CAM_A1_hand", 85, 2.8, th); aim(c, th)
kpos(c, 241, hw + Vector((0.50, -0.80, 0.12))); kpos(c, 280, hw + Vector((0.46, -0.74, 0.12)))
SH.append((241, 280, c, "storm"))
ts = empty("TGT_Storm", (1.0, 60.0, 9.0))
c = cam("CAM_A1_storm", 32); aim(c, ts)
kpos(c, 281, (2.6, 16.6, 0.22)); kpos(c, 320, (2.55, 16.9, 0.24))
SH.append((281, 320, c, "storm"))

# ---------------- S03a dialogue: two-shot, OTS on Grandpa, pod snap, Naiwa's reaction, two-shot
c3a = bpy.data.objects["CAM_S03a"]
SH.append((321, 368, c3a, "storm"))
tg = empty("TGT_OTS_G", GPF + Vector((0, 0, -0.04)))
c = cam("CAM_A1_ots_grandpa", 40, 2.8, FG); aim(c, tg)
base = NWF - dGN * 0.45 + FWD * 0.62 + Vector((0, 0, 0.10))
kpos(c, 369, base); kpos(c, 394, base + dGN * 0.03)
SH.append((369, 394, c, "rev"))
POD0 = Vector((-0.11, 14.02, 0.63))
pod = bpy.data.objects["DU_HeroLotus_Pod"]
tpod = empty("TGT_Pod"); tpod.parent = pod; tpod.matrix_parent_inverse = Matrix(); tpod.location = (0, 0, 0)
c = cam("CAM_A1_pod", 50, 2.8, tpod); aim(c, tpod)                 # straight down onto the seed head
kpos(c, 395, POD0 + Vector((-0.02, -0.12, 0.52))); kpos(c, 420, POD0 + Vector((-0.02, -0.11, 0.48)))
SH.append((395, 420, c, "storm"))
tn = empty("TGT_OTS_N", NWF + Vector((0, 0, -0.04)))
c = cam("CAM_A1_ots_naiwa", 40, 2.8, FN); aim(c, tn)
base = GPF + dGN * 0.45 + FWD * 0.62 + Vector((0, 0, 0.10))
kpos(c, 421, base); kpos(c, 452, base - dGN * 0.03)
SH.append((421, 452, c, "rev_ns"))
SH.append((453, 480, c3a, "storm"))

# ---------------- S03b the seed: high angle, macro of the drop, the glow on Naiwa's face, Grandpa's single
SH.append((481, 520, bpy.data.objects["CAM_S03b"], "storm"))
g = bpy.data.objects["GLOBE_ROOT"]
at(530); gcen = g.matrix_world.translation.copy(); at(524); podat = pod.matrix_world.translation.copy()
tsd = empty("TGT_Seed", gcen.lerp(podat, 0.5))
fseed = focus_pull("FOC_SeedPull", pod, g, 525, 537)          # follow the seed from the pod's mouth down into the globe
c = cam("CAM_A1_seed", 40, 4.0, fseed); aim(c, tsd)
kpos(c, 521, tsd.location + Vector((-0.03, -0.50, 0.16))); kpos(c, 545, tsd.location + Vector((-0.03, -0.47, 0.15)))
SH.append((521, 545, c, "storm"))
tgl = empty("TGT_Glow")                                        # globe low in frame, the face above it lit by the glow
at(550); t1 = g.matrix_world.translation.lerp(nw.eyes_mid(), 0.55)
at(580); t2 = g.matrix_world.translation.lerp(nw.eyes_mid(), 0.55)
kloc(tgl, 546, t1); kloc(tgl, 575, t2); kloc(tgl, 590, t2 + Vector((0, 0, 0.01)))
fglow = focus_pull("FOC_GlowPull", g, FN, 566, 584)           # on the glowing globe while the shoot uncurls, then rack to the eyes
c = cam("CAM_A1_glow", 32, 2.8, fglow); aim(c, tgl)
kpos(c, 546, t1 + Vector((-0.08, -0.88, -0.03))); kpos(c, 590, t2 + Vector((-0.07, -0.78, -0.03)))
SH.append((546, 590, c, "storm"))
# Grandpa's clean single on Naiwa's eyeline (mirror of CAM_S04), carries on into his line at 650
dNG = -dGN
dcam = (dNG + Vector((0, -0.95, 0))).normalized()
CG = GPF + dcam * 1.15 + Vector((0, 0, 0.015))
right_g = Vector((-dcam.y, dcam.x, 0)).normalized()
if right_g.dot(dNG) < 0:
    right_g = -right_g
tgs = empty("TGT_G_single")
for f in (591, 620, 650, 680, 700):
    at(f); kloc(tgs, f, gp.eyes_mid() + Vector((0, 0, -0.07)) + right_g * 0.075)
c = cam("CAM_A1_grandpa_single", 70, 2.8, FG); aim(c, tgs)
kpos(c, 591, CG); kpos(c, 700, CG + (GPF - CG).normalized() * 0.10)
SH.append((591, 700, c, "rev_ns"))
SH.append((701, 760, bpy.data.objects["CAM_S04"], "storm"))

# ---------------- launch: wide, the eye in the flash, the face in the blast, the ground trembles, the sky
SH.append((761, 786, bpy.data.objects["CAM_S05a"], "storm"))
at(805); dpad = Vector(((PAD - GPOS).x, (PAD - GPOS).y, 0)).normalized(); side = Vector((dpad.y, -dpad.x, 0))
# the LOTUS on the pad (so the ship that lands in Act 3 is the one we saw leave): a long lens from beside Grandpa at his eye
# height, under his line "莲号，发射。"; the ship on top of the booster through 267 m of dust haze, a slow push 200 -> 214 mm,
# the first light of ignition at the base (800-803), cut to his eye
tpad = empty("TGT_PadTele", Vector((-100.0, 260.0, 25.2)))
tpad.keyframe_insert("location", frame=787)                        # a long lens off the shoulder: a faint hand-held drift
for ax, (st, sc_) in enumerate(((0.10, 9.0), (0.0, 1.0), (0.08, 7.0))):
    if st == 0.0: continue
    fc_ = next(f for f in fcurves_of(tpad.animation_data.action) if f.data_path == "location" and f.array_index == ax)
    nm_ = fc_.modifiers.new('NOISE'); nm_.strength = st; nm_.scale = sc_; nm_.phase = 3.7 * ax + 1.0
c = cam("CAM_A1_pad_tele", 185, 4.0, tpad); aim(c, tpad)
kpos(c, 787, GPOS + side * 0.95 - dpad * 0.55 + Vector((0, 0, 1.32))); kpos(c, 803, GPOS + side * 1.08 - dpad * 0.55 + Vector((0, 0, 1.33)))
c.data.keyframe_insert("lens", frame=787); c.data.lens = 196; c.data.keyframe_insert("lens", frame=803)
SH.append((787, 803, c, "storm"))
ge = gp.world("eye.L")
te = empty("TGT_Eye"); te.parent = bpy.data.objects["Grandpa_Eye"]; te.matrix_parent_inverse = Matrix(); te.location = (0, 0, 0)
c = cam("CAM_A1_eye", 100, 4.0, FG); aim(c, te)
kpos(c, 801, ge + dpad * 0.30 + side * 0.07 + Vector((0, 0, 0.03))); kpos(c, 816, ge + dpad * 0.28 + side * 0.07 + Vector((0, 0, 0.03)))
SH.append((804, 816, c, "rev_ns"))
at(825); gf = gp.eyes_mid()
tf = empty("TGT_Face"); kloc(tf, 817, gf + Vector((0, 0, -0.05))); at(836); kloc(tf, 836, gp.eyes_mid() + Vector((0, 0, -0.04)))
c = cam("CAM_A1_face", 50, 2.8, FG); aim(c, tf)
kpos(c, 817, gf + dpad * 0.95 + side * 0.30 + Vector((0, 0, -0.18))); kpos(c, 836, gf + dpad * 0.90 + side * 0.28 + Vector((0, 0, -0.17)))
SH.append((817, 836, c, "rev_ns"))
gnd = GPOS + dpad * 0.75 + side * 0.35
tgr = empty("TGT_Ground", gnd + dpad * 0.45 + Vector((0, 0, 0.02)))
c = cam("CAM_A1_ground", 35, 2.8, tgr)
tsk = empty("TGT_GroundAim", gnd + dpad * 6.0 + side * 1.6 + Vector((0, 0, 0.9))); aim(c, tsk)
kpos(c, 837, gnd + Vector((0, 0, 0.06))); kpos(c, 860, gnd + dpad * 0.04 + Vector((0, 0, 0.065)))
SH.append((837, 860, c, "storm"))
SH.append((861, 960, bpy.data.objects["CAM_S05b_sky"], None))
for c_ in {s[2] for s in SH}:
    interp(c_)

# ---------------- cuts
sc.timeline_markers.clear()
for f0, f1, c_, _ in SH:
    bind_cam(sc, f0, c_)
sc.camera = SH[0][2]


# ---------------- backplates (horizon-locked world cards; storm plate toward the storm, reverse plate 23 otherwise)
def plate_mat(key):
    if key == "storm":
        return bpy.data.materials["DU_PlateM"], 0.47, 0.0
    m = bpy.data.materials.get("DU_PlateRevM") or bpy.data.materials["DU_PlateM"].copy()
    m.name = "DU_PlateRevM"
    next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE").image = bpy.data.images.load(
        f"{R_}/tex/gpt3/23_dust_plate_reverse.png", check_existing=True)
    return m, 0.455, (-0.19 if key == "rev_ns" else 0.0)      # rev_ns: slide the card so the painted sun stays out of frame


for o in [o for o in bpy.data.objects if o.name.startswith("DU_Plate_")]:
    bpy.data.objects.remove(o, do_unlink=True)
DIST = 900.0
for i, (f0, f1, c_, key) in enumerate(SH):
    if key is None:
        continue
    mat, HOR, shift = plate_mat(key)
    img = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE").image
    ASPECT = img.size[0] / img.size[1]
    me = bpy.data.meshes.get(f"DU_PlateMesh_{key}")
    if me is None:
        me = bpy.data.meshes.new(f"DU_PlateMesh_{key}")
        me.from_pydata([(-0.5, -0.5, 0), (0.5, -0.5, 0), (0.5, 0.5, 0), (-0.5, 0.5, 0)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new()
        for j, co in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[j].uv = co
        me.materials.append(mat)
    pc_ = bpy.data.collections.get("DU_PLATES") or bpy.data.collections.new("DU_PLATES")      # own collection: the Prologue scene
    if pc_.name not in [c.name for c in sc.collection.children]:                                # shares DUST_ENV but not these cards
        sc.collection.children.link(pc_)
    o = bpy.data.objects.new(f"DU_Plate_{i:02d}_{c_.name}", me); pc_.objects.link(o)
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        setattr(o, attr, False)
    fm = (f0 + f1) // 2; at(fm)
    cpos = c_.matrix_world.translation.copy(); fwd = c_.matrix_world.to_3x3() @ Vector((0, 0, -1))
    hd = Vector((fwd.x, fwd.y, 0)).normalized(); rv = Vector((hd.y, -hd.x, 0))
    top = -1.0
    for ff in range(f0, f1 + 1, 4):
        at(ff); fw_ = c_.matrix_world.to_3x3() @ Vector((0, 0, -1))
        top = max(top, math.asin(max(-1.0, min(1.0, fw_.z))) + c_.data.angle_y / 2)
    at(fm)
    w_ = 2 * DIST * math.tan(c_.data.angle_x / 2) * 2.0; h_ = w_ / ASPECT          # 2x the view: still covers after the rev_ns slide
    h_ = max(h_, DIST * math.tan(max(0.0, top)) / HOR * 1.08); w_ = h_ * ASPECT
    o.location = cpos + hd * DIST + Vector((0, 0, -(0.5 - HOR) * h_)) + rv * (shift * w_)
    o.rotation_euler = (math.pi / 2, 0, math.atan2(hd.y, hd.x) - math.pi / 2)
    o.scale = (w_, h_, 1)
    key_obj(o, 1, hide=True); key_obj(o, f0, hide=False); key_obj(o, f1 + 1, hide=True)
    for fc in fcurves_of(o.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'

# ---------------- catchlights follow the live camera; EEVEE volume range per shot (launch cloud is 270 m away)
exec(open(f"{R_}/src/eyelight.py").read())
eye_lights(sc, [(f0, f1, c_) for f0, f1, c_, _ in SH])
# EEVEE volume range is not animatable: src/render_hooks.py sets it per frame at render time (launch cloud 270 m away)
exec(open(f"{R_}/src/clipstart_fix.py").read())          # depth precision (no 5 mm near clip on wide shots)
print("act 1 coverage:", len(SH), "shots")
for f0, f1, c_, key in SH:
    print(f"  {f0:4d}-{f1:4d} {c_.name:26s} {c_.data.lens:5.0f}mm plate={key}")
