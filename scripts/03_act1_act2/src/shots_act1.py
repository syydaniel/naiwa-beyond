"""Act 1 (scene 'Dust'): S02 lakebed, S03a/b the seed, S04 handover CU, S05a launch, S05b Grandpa watches.
Global frames 161-960. Re-runnable: clears its own key range first."""
import bpy, math, json, random
from mathutils import Vector, Matrix, Quaternion, Euler
R_ = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
random.seed(21)
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
for cn in ("NAIWA", "GRANDPA", "GLOBE"):
    if cn not in [c.name for c in sc.collection.children]:
        sc.collection.children.link(bpy.data.collections[cn])
VO = json.load(open(f"{R_}/vo/choice.json"))
F0, F1 = 161, 960
sc.frame_start, sc.frame_end = F0, F1

# ------------------------------------------------------------------ actors (clean their Act 1 range)
nw = Actor("Naiwa_Rig", "Naiwa_Mouth"); gp = Actor("Grandpa_Rig", "Grandpa_Mouth")
for a in (nw, gp):
    a.clear_range(F0 - 5, F1 + 5)
GPOS, NPOS = Vector((-0.40, 14.2, 0.0)), Vector((0.40, 14.2, 0.0))      # 0.80 m apart (bodies turned 18 deg toward each other)
BODY_YAW = 10.0                                  # turned toward each other while they talk (feet planted)
gp.place(F0, GPOS, BODY_YAW); nw.place(F0, NPOS, -BODY_YAW)
sc.frame_set(F0)
# Grandpa: stooped, heavy lids; Naiwa: wide open
gp.lids(F0, 0.42); nw.lids(F0, 0.0)

# ------------------------------------------------------------------ props: Grandpa holds the last dried pod (no stalk), seed, globe, stick
stalk = bpy.data.objects["DU_HeroLotus"]; pod = bpy.data.objects["DU_HeroLotus_Pod"]
stalk.hide_render = True; stalk.hide_viewport = True                  # just the pod in his hand (no stalk)
pod.animation_data_clear(); pod.parent = None; pod.constraints.clear()
POD_S = 0.60                                          # ~10 cm across: a real dried lotus pod at this character scale
pod.rotation_euler = (0, 0, 0); pod.scale = (POD_S, POD_S, POD_S)
seed_src = bpy.data.objects["GL_Seed"]
hs = bpy.data.objects.get("HERO_Seed") or bpy.data.objects.new("HERO_Seed", seed_src.data)
if hs.name not in bpy.data.collections["DUST_ENV"].objects:
    bpy.data.collections["DUST_ENV"].objects.link(hs)
hs.animation_data_clear(); hs.parent = None; hs.scale = (1.0, 1.0, 1.25)          # the same seed as the one that lands in the globe
g = bpy.data.objects["GLOBE_ROOT"]; g.animation_data_clear(); g.parent = None
g.rotation_euler = (0, 0, 0); g.scale = (1, 1, 1)          # unparenting keeps the bone-space scale (1/6): reset, or every re-run shrinks the globe 6x
gseed = bpy.data.objects["GL_Seed"]; gseed.animation_data_clear()
stick = bpy.data.objects["Grandpa_Stick"]; stick.animation_data_clear(); stick.parent = None

# ------------------------------------------------------------------ poses
# Naiwa: right hand holds the water globe at its flank, palm up, toward Grandpa
def naiwa_hold(f, raise_=0.0, curl=16, fwd=0.0):
    w = nw.cw((-0.26, -0.29 - fwd, 0.62 + raise_))       # inner-front of the flank: outside the belly, within the short arm's reach; clearance pushes it forward, not into Grandpa
    nw.hand("R", f, w, nw.cd((-0.45, -0.85, 0.12)), nw.cd((0.0, 0.10, 1.0)), elbow_world=nw.cw((-0.65, 0.25, 0.50)), curl=curl)   # fingers a little inward: the globe reads as sitting in the palm


def grandpa_rest_L(f):
    gp.hand("L", f, gp.cw((0.41, -0.10, 0.50)), gp.cd((0.05, -0.25, -1.0)), gp.cd((-1.0, 0.0, 0.0)),
            elbow_world=gp.cw((0.72, 0.18, 0.60)), curl=15)       # hanging at his side


def grandpa_pod_hold(f, lift=0.0, out=0.0):
    """left hand cupped, palm up and a little inward, the dried pod sitting in it like a bowl"""
    gp.hand("L", f, gp.cw((0.26 + out, -0.26 - out, 0.56 + lift)), gp.cd((0.15, -0.95, 0.05)), gp.cd((0.0, 0.0, 1.0)), curl=2)   # inner-front diagonal


# Grandpa's right hand rests on the stick (outer side), stick planted
gp.hand("R", F0, gp.cw((-0.38, -0.10, 0.50)), gp.cd((0.0, 0.0, -1.0)), gp.cd((0.25, -0.97, 0.0)), elbow_world=gp.cw((-0.62, 0.22, 0.56)), curl=55)
# Naiwa's free left hand: the rig's tested design pose (arms 35 deg down at the flank)
nw.hand("L", F0, nw.cw((0.35, -0.08, 0.50)), nw.cd((0.05, -0.25, -1.0)), nw.cd((-1.0, 0.0, 0.0)), elbow_world=nw.cw((0.62, 0.18, 0.62)), curl=12)
sc.frame_set(F0); bpy.context.view_layer.update()
hw = gp.world("hand.R")
stick.location = (hw.x - 0.01, hw.y - 0.01, 0.0); stick.rotation_euler = (0, 0, 0)
stick.scale = (1, 1, max(0.3, (hw.z - 0.02) / 0.62))
attach(stick, gp.rig, "hand.R")
naiwa_hold(F0); grandpa_pod_hold(F0)
# the pod is placed on the hand afterwards, every 3 frames, from the measured hand surface (place_pod_on_hand below)
pod.constraints.clear()
POD_T = 0.075 * POD_S; POD_R = 0.16 * POD_S / 2               # world thickness / radius (local bbox 0.075 x 0.16)


sc.frame_set(F0); bpy.context.view_layer.update()
_Pp, _np, _up = gp.palm_frame("L")
_rot = _np.to_track_quat('Z', 'Y').to_matrix().to_4x4()
pod.matrix_world = Matrix.Translation(_Pp + _np * (POD_T / 2 - 0.004)) @ _rot @ Matrix.Scale(POD_S, 4)
attach(pod, gp.rig, "hand.L")                       # rides rigidly in his hand: when he turns his hand over, it turns over


def pod_at(f):
    """where the pod will sit (for eyelines): on the cupped left hand"""
    sc.frame_set(f); bpy.context.view_layer.update()
    return (gp.world("hand.L") + gp.world("hand.L", tail=True)) / 2 + Vector((0, 0, 0.06))
sc.frame_set(F0); bpy.context.view_layer.update()
hw_, u_, n_ = nw.palm("R")
# the globe rests in Naiwa's palm: placed on the measured palm surface (palm_frame), 4 mm contact, then bone-parented
sc.frame_set(F0); bpy.context.view_layer.update()
_P, _n, _u = nw.palm_frame("R")
_shell = bpy.data.objects["GL_Shell"]
_xs = [(_shell.matrix_world @ Vector(c_)).x for c_ in _shell.bound_box]
GLOBE_R = (max(_xs) - min(_xs)) / 2
_off = _shell.matrix_world.translation - g.matrix_world.translation
_m = g.matrix_world.copy(); _m.translation = _P + _n * (GLOBE_R - 0.013) + _u * 0.032 - _off; g.matrix_world = _m   # cupped: centred on the finger roots, the fingers curl round it
attach(g, nw.rig, "hand.R")
# the globe rests in the middle of the palm; while the wrist bends for the handover (475-550) it rolls ~2 cm toward the
# fingers (keeps it off the wrist), and rolls back to the centre when he draws it in to watch it glow
bpy.context.view_layer.update(); L_mid = g.location.copy()
_mw = g.matrix_world.copy(); _mw.translation = _mw.translation + _u * 0.0; g.matrix_world = _mw
bpy.context.view_layer.update(); L_fwd = g.location.copy(); g.location = L_mid
for f_, L_ in ((F0, L_mid), (462, L_mid), (474, L_fwd), (550, L_fwd), (564, L_mid)):
    g.location = L_; g.keyframe_insert("location", frame=f_)
g.location = L_mid
key_obj(gseed, F0, hide=True)
sc.frame_set(F0); bpy.context.view_layer.update()
GPF, NWF = gp.eyes_mid(), nw.eyes_mid()           # where each one looks to meet the other's eyes
POD0 = pod_at(F0)
nw.look(F0, GPF); gp.look(F0, POD0)
nw.face(F0, GPF, share=0.5, spine_share=0.05)
gp.face(F0, POD0, share=0.6, spine_x=6, xmax=10)
nw.pupil(F0, 0.15); gp.pupil(F0, -0.15)

# ------------------------------------------------------------------ S02 (161-320): wide, slow push; the two small figures by the last stalk
c2 = camera(sc, "CAM_S02", lens=24); c2.animation_data_clear()
cam_key(c2, 161, (1.1, 3.6, 0.45), (0.0, 30.0, 1.5)); cam_key(c2, 320, (0.75, 7.8, 0.48), (0.0, 30.0, 1.45))
nw.blink(250); gp.blink(280, rest=0.42)

# ------------------------------------------------------------------ S03a (321-480): Grandpa speaks, snaps the pod off the stalk
l02 = 345
gp.lipsync("L02", l02, gain=1.4)
grandpa_pod_hold(360)
grandpa_pod_hold(398, lift=0.03); grandpa_pod_hold(420, lift=0.05, out=-0.03)        # "...找到水，它就会醒": he lifts it toward Naiwa
gp.hand("L", 440, gp.cw((0.26, -0.26, 0.58)), gp.cd((0.15, -0.95, 0.05)), gp.cd((0.0, 0.0, 1.0)), curl=2)
gp.hand("L", 470, gp.cw((0.26, -0.26, 0.58)), gp.cd((0.15, -0.95, 0.05)), gp.cd((0.0, 0.0, 1.0)), curl=2)
gp.hand("L", 488, gp.cw((0.30, -0.22, 0.76)), gp.cd((0.15, -0.95, 0.05)), gp.cd((0.0, 0.0, 1.0)), curl=2)     # lifted on his own side first
# ---- S03a gaze: Grandpa on the pod while he speaks; Naiwa on Grandpa, then the pod; eye contact; then the globe
GL0 = g.matrix_world.translation.copy()
gp.glance(330, pod_at(330)); gp.face(338, pod_at(338), share=0.6, spine_x=6, xmax=10)         # a gentle look down: the eyes do the rest
nw.glance(330, GPF); nw.face(340, GPF, share=0.5, spine_share=0.05)
nw.glance(376, pod_at(376)); nw.face(384, pod_at(384), share=0.5, spine_share=0.05)
gp.face(388, pod_at(388), share=0.7, spine_x=7, spine_share=0.04, xmax=10)
gp.blink(409, rest=0.42); gp.glance(412, NWF); gp.face(420, NWF, share=0.55, spine_x=6, spine_share=0.04)
nw.blink(415); nw.glance(418, GPF); nw.face(426, GPF, share=0.5, spine_share=0.05)
gp.glance(440, GL0); gp.face(447, GL0, share=0.6, spine_x=7, spine_share=0.04)
nw.glance(452, GL0); nw.face(461, GL0, share=0.5, spine_share=0.05)          # Naiwa follows Grandpa's gaze down
# ------------------------------------------------------------------ S03b (481-640): tip the pod over the globe, the last seed drops in
naiwa_hold(408); naiwa_hold(422, fwd=0.04); naiwa_hold(445, fwd=0.03)    # forward while the belly turns toward Grandpa
naiwa_hold(495, raise_=-0.10)                                              # (the handover keys at 505 / 548 come below)
naiwa_hold(572, raise_=0.04, curl=22, fwd=0.02); naiwa_hold(588, raise_=0.08, curl=23, fwd=0.07)   # lifts the waking seed up to his face
naiwa_hold(640, raise_=0.08, curl=23, fwd=0.07); naiwa_hold(668, raise_=0.0, curl=21)       # fingers cupped round the globe
STEP = Vector((math.cos(math.radians(BODY_YAW)), math.sin(math.radians(BODY_YAW)), 0)) * 0.045    # a short step toward Naiwa (more and his chest meets her thumb)
gp.place(482, GPOS, BODY_YAW); gp.place(498, GPOS + STEP, BODY_YAW); gp.place(560, GPOS + STEP, BODY_YAW); gp.place(578, GPOS, BODY_YAW)
# they face each other, so the space in front of both chests is the gap between them: the exchange happens there, at
# chest height above the bellies (found by a feasibility search: >=3.5 cm clear of both bodies, both wrists in reach).
# Naiwa lifts the globe into the gap; Grandpa's pod is solved so its mouth hangs straight over the globe's opening.
sc.frame_set(528); bpy.context.view_layer.update()
_sg = gp.world("upper_arm.L"); _sn = nw.world("upper_arm.R")
GL_W = _sg * 0.47 + _sn * 0.53 + Vector((0, 0, -0.095))
NW_POLE = _sn + Vector((-0.10, -0.60, -0.10))                      # elbow out toward the lens: clear of both bellies
for f_ in (505, 535):                                               # holds the globe still under the pod through the drop
    nw.hand("R", f_, GL_W, nw.cd((0.25, -0.95, 0.15)), nw.cd((0.0, 0.10, 1.0)), elbow_world=NW_POLE, curl=8)
sc.frame_set(528); bpy.context.view_layer.update()
_fa = nw.world("hand.R") - nw.world("forearm.R"); _fa.z = max(_fa.z, 0.0) * 0.5; _fa.normalize()
_fa = (_fa + Vector((0, -1.2, 0))).normalized()                       # half way to the lens: fingertips clear of his chest, wrist ~45 deg
THUMB_WRAP = 40.0
PALM_N = (_sn - _sg) * Vector((1, 1, 0)); PALM_N = (PALM_N.normalized() * 0.42 + Vector((0, 0, 0.91))).normalized()   # rolled toward himself: thumb up, off Grandpa's chest
for f_ in (505, 535):                                               # the hand continues the forearm (no folded wrist), palm up,
    nw.hand("R", f_, GL_W, _fa, PALM_N, elbow_world=NW_POLE, curl=24)   # fingers cupped round the globe
GL_BACK = GL_W + (_sn - GL_W) * Vector((0.30, 0.30, 0.0)) + Vector((0, -0.03, 0.02))   # then draws it in toward himself
nw.hand("R", 547, GL_BACK, _fa, PALM_N, elbow_world=NW_POLE, curl=24)
for f_ in (505, 535, 547):                                          # thumb wrapped up round the globe (not poking his chest)
    _th = nw.pb["f_thumb.R"]; _th.rotation_mode = 'QUATERNION'
    _th.rotation_quaternion = Quaternion(Vector((1, 0, 0)), math.radians(-THUMB_WRAP)); _th.keyframe_insert("rotation_quaternion", frame=f_)
sc.frame_set(528); bpy.context.view_layer.update()
GC = g.matrix_world.translation.copy()
PC = GC + Vector((0, 0, GLOBE_R + POD_T / 2 + 0.045))           # wanted pod centre while tipped
TIP = PC + Vector((0, 0, 0.05))
for it_ in range(5):
    for f_ in (522, 535):
        gp.hand("L", f_, TIP, gp.cd((0.05, -1.0, 0.1)), gp.cd((-0.2, 0.0, -0.9)), curl=2)   # tip: pod face down, fingers toward the lens (clear of his cheek)
    sc.frame_set(528); bpy.context.view_layer.update()
    err = PC - pod.matrix_world.translation
    TIP = TIP + err
    if err.length < 0.004:
        break
print("pod solve: residual %.3f m after %d iterations; Naiwa wrist miss %.3f, Grandpa wrist miss %.3f" % (err.length, it_ + 1, (nw.world("hand.R") - GL_W).length, (gp.world("hand.L") - TIP).length))
gp.hand("L", 505, TIP - Vector((0, 0, 0.03)) - STEP * 0.4, gp.cd((0.05, -1.0, 0.1)), gp.cd((0.0, 0.0, 1.0)), curl=2)   # carried up palm-up, fingers to the lens (clear of his cheek)
LOOK = (PC + GC) / 2                                              # both watch the pod's mouth over the globe
gp.glance(503, LOOK); nw.glance(507, LOOK)
gp.face(509, LOOK, share=0.65, spine_x=8, spine_share=0.04); nw.face(512, LOOK, share=0.55, spine_share=0.05)
sc.frame_set(512); bpy.context.view_layer.update()
gcen = g.matrix_world.translation.copy()


def drop_seed():
    """the last seed falls from the (now placed) pod's mouth into the globe"""
    sc.frame_set(534); bpy.context.view_layer.update()
    gc_ = g.matrix_world.translation.copy()                         # where the globe really is when the seed lands
    sc.frame_set(524); bpy.context.view_layer.update()
    mouth = pod.matrix_world.translation + (pod.matrix_world.to_3x3().normalized() @ Vector((0, 0, 1))) * (POD_T / 2)
    hs.animation_data_clear()
    key_obj(hs, F0, loc=(0, 0, -50), hide=True)
    key_obj(hs, 524, loc=mouth, hide=False)
    for t in (0.0, 0.25, 0.55, 1.0):
        key_obj(hs, 524 + int(t * 9), loc=mouth.lerp(gc_ + Vector((0, 0, 0.01)), t * t))
    key_obj(hs, 534, hide=True); key_obj(hs, 534, loc=(0, 0, -50))


key_obj(gseed, 534, hide=False)
# the seed wakes: a shoot uncurls out of it while it glows (stem drawn out along its curve, then the two leaves open)
_stem = bpy.data.objects["GL_Stem"]; _lv = [bpy.data.objects["GL_Leaf0"], bpy.data.objects["GL_Leaf1"]]
if _stem.data.animation_data:
    _stem.data.animation_data_clear()
_stem.data.bevel_factor_mapping_end = 'SPLINE'
for f_, v_ in ((1, 0.0), (552, 0.0), (565, 0.45), (578, 1.0)):
    _stem.data.bevel_factor_end = v_; _stem.data.keyframe_insert("bevel_factor_end", frame=f_)
for o_, s_ in zip(_lv, (1.0, 0.8)):
    o_.animation_data_clear()
    for f_, k_ in ((1, 0.0), (570, 0.0), (582, 0.7), (592, 1.0)):
        o_.scale = (s_ * k_ + 1e-4,) * 3; o_.keyframe_insert("scale", frame=f_)
_snt = bpy.data.materials["GL_Seed"].node_tree                    # warm gold glow over the seed's upper half (where it splits)
_snt.nodes["Map Range"].inputs["From Min"].default_value = -0.004; _snt.nodes["Map Range"].inputs["From Max"].default_value = 0.010
_snt.nodes["Emission"].inputs["Color"].default_value = (1.0, 0.60, 0.22, 1.0)
if _snt.animation_data:
    _snt.animation_data_clear()                                     # (old keys from earlier runs would otherwise stay)
for f_, v_ in ((534, 0.0), (548, 0.05), (566, 0.25), (582, 0.45), (600, 0.5)):   # stays gold under AgX (bloom is added in the grade)
    node_key(_snt, "SeedGlow", f_, v_)
gl = bpy.data.objects["GL_Light"]; gl.data.color = (1.0, 0.64, 0.30); gl.data.shadow_soft_size = 0.012
if gl.data.animation_data:
    gl.data.animation_data_clear()
for f_, e_ in ((534, 0.0), (548, 0.1), (566, 0.7), (582, 1.4), (600, 1.6)):
    gl.data.energy = e_; gl.data.keyframe_insert("energy", frame=f_)
gp.hand("L", 546, TIP + Vector((0, 0, 0.03)) - STEP * 0.5, gp.cd((0.05, -1.0, 0.1)), gp.cd((-0.2, 0.0, -0.9)), curl=2)   # draws back toward himself first
gp.hand("L", 551, TIP + Vector((0, 0, 0.12)) - STEP * 0.6, gp.cd((0.25, -0.95, 0.1)), gp.cd((-0.1, 0.0, -0.95)), curl=2)   # up and back to his side
gp.hand("L", 556, gp.cw((0.30, -0.22, 0.80)), gp.cd((0.15, -0.95, 0.05)), gp.cd((0.0, 0.0, 1.0)), curl=2)   # back over his own side, high
gp.hand("L", 568, gp.cw((0.32, -0.20, 0.78)), gp.cd((0.15, -0.95, 0.05)), gp.cd((0.0, 0.0, 1.0)), curl=2)   # stays up while he steps back
grandpa_pod_hold(582)
# the seed is given: Grandpa lets the empty pod fall to the cracked ground (it bounces once and rolls still)
REL = 598


def release_pod():
    """the empty pod leaves his hand: a free copy takes over at the release frame, falls, bounces once, rolls still"""
    sc.frame_set(REL); bpy.context.view_layer.update()
    M = pod.matrix_world.copy()
    drop = bpy.data.objects.get("DU_HeroLotus_PodDrop")
    if drop is None:
        drop = bpy.data.objects.new("DU_HeroLotus_PodDrop", pod.data); bpy.data.collections["DUST_ENV"].objects.link(drop)
    drop.animation_data_clear(); drop.parent = None; drop.constraints.clear()
    l0, r0, s0 = M.to_translation(), M.to_euler(), M.to_scale()
    drop.rotation_mode = 'XYZ'; drop.scale = s0
    key_obj(drop, 1, hide=True); key_obj(drop, REL, hide=True); key_obj(drop, REL + 1, hide=False)
    key_obj(pod, 1, hide=False); key_obj(pod, REL, hide=False); key_obj(pod, REL + 1, hide=True)
    for o_ in (drop, pod):
        for fc_ in fcurves_of(o_.animation_data.action):
            if fc_.data_path.startswith("hide"):
                for k in fc_.keyframe_points:
                    k.interpolation = 'CONSTANT'
    key_obj(drop, REL + 1, loc=l0, rot=r0)
    drop_at = gp.cw((0.36, -0.30, 0.0)); ground = Vector((drop_at.x, drop_at.y, POD_T / 2))
    for f, z, rx, ry in ((REL + 6, l0.z * 0.55, r0.x + 0.6, r0.y + 0.2), (REL + 10, POD_T / 2 + 0.005, r0.x + 1.3, r0.y + 0.5),
                         (REL + 13, POD_T / 2 + 0.04, r0.x + 1.55, r0.y + 0.6), (REL + 16, POD_T / 2, r0.x + 1.75, r0.y + 0.7),
                         (REL + 24, POD_T / 2, r0.x + 1.9, r0.y + 0.72)):
        k_ = min(1.0, (f - REL) / 24.0 * 1.6)
        key_obj(drop, f, loc=(l0.x + (ground.x - l0.x) * k_, l0.y + (ground.y - l0.y) * k_, z), rot=(rx, ry, r0.z))


gp.hand("L", REL - 8, gp.cw((0.39, -0.13, 0.52)), gp.cd((0.15, -0.95, 0.05)), gp.cd((0.0, 0.0, 1.0)), curl=2)
gp.hand("L", REL + 1, gp.cw((0.40, -0.13, 0.50)), gp.cd((0.15, -0.95, -0.15)), gp.cd((0.45, 0.0, 0.88)), curl=2)   # tilts: the pod slides off
grandpa_rest_L(616)
# the seed lands: Naiwa's eyes drop into the globe and the pupils open with the glow
def globe_at(f):
    sc.frame_set(f); bpy.context.view_layer.update(); return g.matrix_world.translation.copy()
nw.glance(538, globe_at(538)); nw.face(546, globe_at(546), share=0.7, spine_share=0.05)
for f_ in (556, 566, 576, 588, 600):                    # eyes and head follow the waking seed as he draws it in and lifts it
    nw.look(f_, globe_at(f_)); nw.face(f_ + 4, globe_at(f_ + 4), share=0.72, spine_share=0.05)
nw.pupil(534, 0.15); nw.pupil(578, 0.75)
gp.glance(540, gcen)
gp.glance(585, NWF); gp.face(592, NWF, share=0.55, spine_x=6, spine_share=0.04)
nw.blink(610); nw.glance(614, GPF); nw.face(622, GPF, share=0.5, spine_share=0.05)       # then up to Grandpa
gp.blink(622, rest=0.42)

# ------------------------------------------------------------------ S04 (641-760): Naiwa's face in the seed light; Grandpa: "莲花亮了，我们就来找你。"
gp.lipsync("L03", 650, gain=1.4)
# Naiwa glances at the globe (the promise), back up to Grandpa, then a small nod
# (timed for the cut: Grandpa's single 641-700, Naiwa's single 701-760)
nw.glance(712, globe_at(712)); nw.face(718, globe_at(718), share=0.75, spine_share=0.05)   # down at the seed in his hands (the head does the work)
nw.blink(727); nw.glance(731, GPF); nw.face(738, GPF, share=0.5, spine_share=0.05)
nw.face(744, GPF, share=0.5, spine_share=0.05); nw.face(750, GPF, share=0.5, spine_share=0.12, x_add=9); nw.face(757, GPF, share=0.5, spine_share=0.05)
nw.pupil(700, 0.5)
gp.blink(674, rest=0.42); gp.blink(748, rest=0.42)

# ------------------------------------------------------------------ S05: launch (Naiwa is aboard: move it away)
nw.place(760, NPOS, -BODY_YAW); nw.place(761, Vector((0, -400, -50)), 0)
gp.place(760, GPOS, BODY_YAW)
root = bpy.data.objects["LAUNCH_ROOT"]; root.animation_data_clear()
PAD = Vector((-95.0, 260.0, 0.0))
for f, z in ((761, 0.0), (801, 0.0), (815, 1.5), (830, 6.0), (845, 16.0), (860, 34.0)):
    key_obj(root, f, loc=PAD + Vector((0, 0, z)))
for f, z in ((861, 120.0), (900, 185.0), (960, 330.0)):
    key_obj(root, f, loc=PAD + Vector((0, 0, z)))
ft = bpy.data.materials["LA_Flame"].node_tree; smt = bpy.data.materials["LA_Smoke"].node_tree
node_key(ft, "FLAME_GAIN", 798, 0.0); node_key(ft, "FLAME_GAIN", 801, 1.4); node_key(ft, "FLAME_GAIN", 812, 1.0)
node_key(ft, "FLAME_T", 761, 0.0); node_key(ft, "FLAME_T", 960, 25.0)
node_key(smt, "SMOKE_GAIN", 800, 0.0); node_key(smt, "SMOKE_GAIN", 860, 0.55); node_key(smt, "SMOKE_T", 761, 0.0); node_key(smt, "SMOKE_T", 960, 3.0)
fl = bpy.data.objects["LA_FlameLight"]
for f, e in ((798, 0.0), (801, 1.6e5), (812, 9e4), (960, 9e4)):
    fl.data.energy = e; fl.data.keyframe_insert("energy", frame=f)
for idb in (root, ft, smt, fl.data):
    interp(idb)
for fc in fcurves_of(ft.animation_data.action) + fcurves_of(smt.animation_data.action):
    if "FLAME_T" in fc.data_path or "SMOKE_T" in fc.data_path:
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
c5 = camera(sc, "CAM_S05a", lens=35); c5.animation_data_clear()
cam_key(c5, 761, (40, 30, 3.0), PAD + Vector((0, 0, 24))); cam_key(c5, 800, (39, 31, 3.0), PAD + Vector((0, 0, 24)))
cam_key(c5, 860, (37, 34, 3.1), PAD + Vector((0, 0, 50)))
for axis in (0, 2):                                     # ground shake after ignition
    fc = next(fc for fc in fcurves_of(c5.animation_data.action) if fc.data_path == "rotation_euler" and fc.array_index == axis)
    nm = fc.modifiers.new('NOISE'); nm.scale = 1.6; nm.strength = 0.004; nm.use_restricted_range = True
    nm.frame_start, nm.frame_end, nm.blend_in, nm.blend_out = 801, 860, 3, 10
# Grandpa has turned to face the pad (hidden by the cut at 761); his eyes ride the rocket up
dpad = (PAD - GPOS).normalized()
YAW_PAD = math.degrees(math.atan2(dpad.x, -dpad.y))      # forward at yaw t is (sin t, -cos t)
sc.frame_set(760); bpy.context.view_layer.update(); gp.hold_all(760)
gp.place(761, GPOS, YAW_PAD)
def rocket(f):
    sc.frame_set(f); bpy.context.view_layer.update(); return root.matrix_world.translation + Vector((0, 0, 22))
gp.look(761, rocket(761)); gp.face(761, rocket(761), share=0.6, spine_x=8)
gp.blink(786, rest=0.42)
for f in range(801, 961, 8):
    gp.look(f, rocket(f))
for f, sx in ((806, 4), (830, 0), (860, -3), (900, -5), (960, -6)):
    gp.face(f, rocket(f), share=0.62, spine_x=sx, xmax=30)
gp.lids(800, 0.42); gp.lids(808, 0.24); gp.lids(900, 0.30); gp.lids(960, 0.34)
gp.pupil(800, -0.15); gp.pupil(808, -0.45)
gp.blink(930, rest=0.34)
c5b = camera(sc, "CAM_S05b", lens=40); c5b.animation_data_clear()
cam_key(c5b, 861, GPOS + Vector((0.55, -1.3, 0.32)), PAD + Vector((0, 0, 150)))
cam_key(c5b, 960, GPOS + Vector((0.50, -1.15, 0.30)), PAD + Vector((0, 0, 280)))

# ------------------------------------------------------------------ camera cuts + focus
def tgt(name, loc=None, parent=None, bone=None):
    e = bpy.data.objects.get(name) or bpy.data.objects.new(name, None)
    if e.name not in sc.collection.objects:
        sc.collection.objects.link(e)
    e.animation_data_clear(); e.constraints.clear()
    if parent is not None:
        e.parent = parent
        if bone:
            e.parent_type, e.parent_bone = 'BONE', bone
        e.matrix_parent_inverse = Matrix()
    else:
        e.parent = None
    if loc is not None:
        e.location = loc
    return e


def track(cam, target):
    cam.constraints.clear()
    t = cam.constraints.new('TRACK_TO'); t.target = target; t.track_axis = 'TRACK_NEGATIVE_Z'; t.up_axis = 'UP_Y'


def cam_pos(cam, f, loc, lens=None):
    cam.location = loc; cam.keyframe_insert("location", frame=f)
    if lens:
        cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=f)


for c in (c2,):
    c.animation_data_clear()
t2 = tgt("TGT_S02", (0.0, 30.0, 1.4)); track(c2, t2)
cam_pos(c2, 161, (1.1, 3.6, 0.45), 24); cam_pos(c2, 320, (0.75, 7.8, 0.48))
c3a = camera(sc, "CAM_S03a", lens=28, fstop=4.0); c3a.animation_data_clear()
t3a = tgt("TGT_S03a", (-0.02, 14.15, 0.66)); track(c3a, t3a)
cam_pos(c3a, 321, (0.86, 11.70, 0.62)); cam_pos(c3a, 480, (0.76, 11.98, 0.62))
c3b = camera(sc, "CAM_S03b", lens=50, fstop=4.0); c3b.animation_data_clear()
sc.frame_set(512); bpy.context.view_layer.update(); gcen = g.matrix_world.translation.copy()
t3b = tgt("TGT_S03b", gcen + Vector((0, 0, 0.05))); track(c3b, t3b)
key_obj(t3b, 481, loc=gcen + Vector((0, 0, 0.06))); key_obj(t3b, 585, loc=gcen + Vector((0, 0, 0.03)))
key_obj(t3b, 640, loc=gcen + Vector((-0.02, 0, 0.06)))
cam_pos(c3b, 481, (0.48, 12.70, 1.78)); cam_pos(c3b, 585, (0.44, 12.80, 1.72)); cam_pos(c3b, 640, (0.42, 12.86, 1.68))
# S04: Naiwa's single on Grandpa's eyeline (camera just in front of Grandpa, Naiwa looks just past the lens)
c4 = camera(sc, "CAM_S04", lens=70, fstop=2.8); c4.animation_data_clear()
t4 = tgt("TGT_S04", (0, 0, 0)); track(c4, t4)
sc.frame_set(660); bpy.context.view_layer.update()
NW4 = nw.eyes_mid(); GP4 = gp.eyes_mid()
dline = (GP4 - NW4); dline.z = 0; dline.normalize()
dcam = (dline + Vector((0, -0.95, 0))).normalized()
CAM4 = NW4 + dcam * 1.15 + Vector((0, 0, 0.015))
left4 = Vector((-dcam.y, dcam.x, 0)).normalized()           # camera-left as seen from the camera
if left4.dot(dline) < 0:
    left4 = -left4
for f in (641, 660, 694, 716, 744, 760):
    sc.frame_set(f); bpy.context.view_layer.update()
    key_obj(t4, f, loc=nw.eyes_mid() + Vector((0, 0, -0.03)) + left4 * 0.075)      # eyes near the upper third at 70 mm
cam_pos(c4, 641, CAM4); cam_pos(c4, 760, CAM4 + (NW4 - CAM4).normalized() * 0.08)
# S05a: low behind Grandpa (right third, back to us), cracked ground and dead stalks in front, the pad far away
c5 = camera(sc, "CAM_S05a", lens=35); c5.animation_data_clear()
t5 = tgt("TGT_S05a", (0, 0, 16), bpy.data.objects["LAUNCH_ROOT"]); track(c5, t5)
d5 = Vector(((PAD - GPOS).x, (PAD - GPOS).y, 0)).normalized(); r5 = Vector((d5.y, -d5.x, 0))
C5 = GPOS - d5 * 4.6 - r5 * 0.95
cam_pos(c5, 761, (C5.x, C5.y, 0.55)); cam_pos(c5, 860, (C5.x + d5.x * 0.35, C5.y + d5.y * 0.35, 0.56))
ci = c5.constraints[0]
c5b = camera(sc, "CAM_S05b", lens=40); c5b.animation_data_clear()
t5b = tgt("TGT_S05b", (0, 0, 0), bpy.data.objects["LAUNCH_ROOT"]); track(c5b, t5b)
cam_pos(c5b, 861, GPOS + Vector((0.55, -1.3, 0.32))); cam_pos(c5b, 960, GPOS + Vector((0.50, -1.15, 0.30)))
for c in (c2, c3a, c3b, c4, c5, c5b):
    interp(c)
# shake on the launch camera (location noise; rotation comes from the Track To)
for axis in (0, 2):
    fc = next(fc for fc in fcurves_of(c5.animation_data.action) if fc.data_path == "location" and fc.array_index == axis)
    nm = fc.modifiers.new('NOISE'); nm.scale = 1.4; nm.strength = 0.02; nm.use_restricted_range = True
    nm.frame_start, nm.frame_end, nm.blend_in, nm.blend_out = 801, 860, 3, 12

# focus
def cornea_focus(name, eye_obj):
    """focus empty on the cornea (eye centre + radius along the pupil axis), so the catchlight is the sharpest thing"""
    e = tgt(name, None); eo = bpy.data.objects[eye_obj]
    e.parent = eo; e.parent_type = 'OBJECT'; e.matrix_parent_inverse = Matrix()
    r_local = max(eo.data.vertices[i].co.length for i in range(0, len(eo.data.vertices), 37))
    e.location = (0, 0, r_local * 0.95)
    return e
fg_eye = cornea_focus("FOC_GrandpaEye", "Grandpa_Eye"); fn_eye = cornea_focus("FOC_NaiwaEye", "Naiwa_Eye.R")
c3a.data.dof.focus_object = fg_eye; c4.data.dof.focus_object = fn_eye; c3b.data.dof.focus_object = t3b
c2.data.dof.use_dof = False; c5.data.dof.use_dof = False; c5b.data.dof.use_dof = False
sc.timeline_markers.clear()
SHOTS = ((161, 320, c2), (321, 480, c3a), (481, 640, c3b), (641, 760, c4), (761, 860, c5), (861, 960, c5b))
for f0_, f1_, c in SHOTS:
    bind_cam(sc, f0_, c)
sc.camera = c2

# backplates: a distant world-space card per shot (true matte painting: horizon locked, no drift when the camera pans/tilts)
base_plate = bpy.data.objects["DU_Plate"]
for o in [o for o in bpy.data.objects if o.name.startswith("DU_Plate_")]:
    bpy.data.objects.remove(o, do_unlink=True)
DIST, ASPECT, HOR = 900.0, 1940 / 811, 0.47
for f0_, f1_, c in SHOTS:
    o = bpy.data.objects.new(f"DU_Plate_{c.name}", base_plate.data)
    bpy.data.collections["DUST_ENV"].objects.link(o)
    o.visible_shadow = False
    for attr in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        setattr(o, attr, False)
    fm = (f0_ + f1_) // 2
    sc.frame_set(fm); bpy.context.view_layer.update()
    cpos = c.matrix_world.translation.copy(); fwd = c.matrix_world.to_3x3() @ Vector((0, 0, -1))
    hd = Vector((fwd.x, fwd.y, 0)).normalized()
    pitch = math.asin(max(-1.0, min(1.0, fwd.z)))
    w_ = 2 * DIST * math.tan(c.data.angle_x / 2) * 1.6
    h_ = w_ / ASPECT
    if c is c5b:                     # looking steeply up: centre the card on the view (sky only)
        center = cpos + hd * DIST + Vector((0, 0, DIST * math.tan(pitch)))
        w_ *= 1.4; h_ *= 1.4
    else:                            # painted horizon (0.47 from the top) at eye level
        top = -1.0
        for ff in range(f0_, f1_ + 1, 6):
            sc.frame_set(ff); bpy.context.view_layer.update()
            fw_ = c.matrix_world.to_3x3() @ Vector((0, 0, -1))
            top = max(top, math.asin(max(-1.0, min(1.0, fw_.z))) + c.data.angle_y / 2)
        sc.frame_set(fm); bpy.context.view_layer.update()
        h_ = max(h_, DIST * math.tan(max(0.0, top)) / HOR * 1.08); w_ = h_ * ASPECT
        center = cpos + hd * DIST + Vector((0, 0, -(0.5 - HOR) * h_))
    o.location = center
    o.rotation_euler = (math.pi / 2, 0, math.atan2(hd.y, hd.x) - math.pi / 2)
    o.scale = (w_, h_, 1)
    key_obj(o, 1, hide=True); key_obj(o, f0_, hide=False); key_obj(o, f1_ + 1, hide=True)
    for fc in fcurves_of(o.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'
base_plate.hide_render = True; base_plate.hide_viewport = True
for c in (c2, c3a, c3b, c4, c5, c5b):
    c.data.clip_end = 5000.0
smk = bpy.data.objects.get("LA_Smoke")
if smk:
    smk.hide_render = True; smk.hide_viewport = True
def seat_globe(frames=(340, 470, 600, 700), ref=340):
    """lowest position (along palm -> glass) where the glass touches nothing of Naiwa's hand, fingers or forearm in any of
    `frames` (curl differs): it rests in the palm instead of hovering or sinking. Bone-parented: one offset for the act."""
    from mathutils.bvhtree import BVHTree
    body = bpy.data.objects["Naiwa_Body"]; shell = bpy.data.objects["GL_Shell"]
    names = {gg.index: gg.name for gg in body.vertex_groups}
    keep = [bool(v_.groups) and (lambda n_: n_.endswith(".R") and n_.startswith(("hand", "f_", "forearm")))(
        names[max(v_.groups, key=lambda gg: gg.weight).group]) for v_ in body.data.vertices]
    subs = [m_ for m_ in body.modifiers if m_.type == 'SUBSURF']; was = [m_.show_viewport for m_ in subs]
    for m_ in subs:
        m_.show_viewport = False
    hands = {}
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get()
        ev = body.evaluated_get(dg_); me_ = ev.to_mesh()
        V = [body.matrix_world @ v_.co for v_ in me_.vertices]
        P = [tuple(p_.vertices) for p_ in me_.polygons if all(i < len(keep) and keep[i] for i in p_.vertices)]
        ev.to_mesh_clear(); hands[f] = BVHTree.FromPolygons(V, P)
    sc.frame_set(ref); bpy.context.view_layer.update()
    _hw, _u, up = nw.palm("R")                                   # palm normal, flipped toward the glass if needed
    if (shell.matrix_world.translation - _hw).dot(up) < 0:
        up = -up
    base = g.matrix_world.copy()

    def clear_at(d):
        g.matrix_world = Matrix.Translation(up * d) @ base
        for f in frames:
            sc.frame_set(f); bpy.context.view_layer.update()
            sv = [shell.matrix_world @ v_.co for v_ in shell.data.vertices]
            sb = BVHTree.FromPolygons(sv, [tuple(p_.vertices) for p_ in shell.data.polygons])
            if sb.overlap(hands[f]):
                return False
        return True
    lo, hi = -0.03, 0.08
    if not clear_at(hi):
        print("seat_globe: no clear position found"); g.matrix_world = base
    else:
        for _ in range(14):
            mid = (lo + hi) / 2
            if clear_at(mid):
                hi = mid
            else:
                lo = mid
        clear_at(hi + 0.0005)
        print(f"seat_globe: glass offset {hi * 1000:.1f} mm along palm->glass, clear in frames {frames}")
    for m_, w_ in zip(subs, was):
        m_.show_viewport = w_


def place_pod_on_hand(f0=F0, f1=REL, step=3, gap=-0.015):          # pressed slightly into the palm: held, never hovering
    """key the pod every `step` frames on the measured hand surface: face up in the cupped palm, flipped face down
    under the palm while he tips the seed out (505-548). Contact without intersection, whatever the hand does."""
    import math as _m
    body = bpy.data.objects["Grandpa_Body"]
    names = {gg.index: gg.name for gg in body.vertex_groups}
    keep = [bool(v_.groups) and (lambda n_: n_.endswith(".L") and n_.startswith(("hand", "f_")))(
        names[max(v_.groups, key=lambda gg: gg.weight).group]) for v_ in body.data.vertices]
    subs = [m_ for m_ in body.modifiers if m_.type == 'SUBSURF']; was = [m_.show_viewport for m_ in subs]
    for m_ in subs:
        m_.show_viewport = False
    pod.animation_data_clear()

    def flip(f):                                     # 0 face up .. 1 face down
        pts = ((F0, 0.0), (492, 0.0), (514, 1.0), (546, 1.0), (558, 0.0), (10000, 0.0))
        for (a_, va), (b_, vb) in zip(pts, pts[1:]):
            if a_ <= f <= b_:
                t = (f - a_) / max(1, b_ - a_); t = t * t * (3 - 2 * t); return va + (vb - va) * t
        return 0.0
    fr = sorted(set(list(range(f0, f1, step)) + [f1] + list(range(488, 518)) + list(range(546, 570)) + list(range(592, f1 + 1))))
    for f in fr:
        sc.frame_set(f); bpy.context.view_layer.update()
        dg_ = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg_); me_ = ev.to_mesh()
        hv = [body.matrix_world @ v_.co for v_ in me_.vertices if v_.index < len(keep) and keep[v_.index]]
        ev.to_mesh_clear()
        a = flip(f) * _m.pi
        face = Vector((0, _m.sin(a), _m.cos(a)))                   # rotate about world X
        c0 = gp.world("hand.L", tail=True) + (gp.world("hand.L", tail=True) - gp.world("hand.L")).normalized() * 0.02   # toward the fingers
        foot = [v_ for v_ in hv if ((v_ - c0) - face * (v_ - c0).dot(face)).length < POD_R * 1.05]
        h = max(((v_ - c0).dot(face) for v_ in foot), default=0.02)
        key_obj(pod, f, loc=c0 + face * (h + POD_T / 2 + gap), rot=(a, 0, 0), scale=(POD_S, POD_S, POD_S))
    for m_, w_ in zip(subs, was):
        m_.show_viewport = w_
    print("place_pod_on_hand: keys", len(range(f0, f1, step)) + 1)


release_pod()
drop_seed()
for a in (nw, gp):
    interp(a.rig)
for a, sd in ((nw, 3), (gp, 7)):                     # living eyes: tiny saccades inside every long fixation
    print("saccades", a.rig.name, a.micro_saccades(F0, F1, seed=sd))
exec(open(f"{R_}/src/eyelight.py").read())
eye_lights(sc, SHOTS)
sc.render.filepath = f"{R_}/frames/v2/S01-05/f_"
# the cut at 761 hides two instant changes (Naiwa boards: moved away; Grandpa turns to face the pad): make them steps, or the
# motion blur of frames 760/761 smears a 1-frame teleport / 90-degree turn across the image (a one-frame flash in the edit)
# and the switch itself sits at 760.5, between the shutters of 760 and 761 (the shutter is centred on the frame, so a step
# exactly at 761 is still half inside frame 761's exposure: Grandpa would come out as a double image)
for a_ in (nw, gp):
    for fc in fcurves_of(a_.rig.animation_data.action):
        for k in fc.keyframe_points:
            if abs(k.co.x - 760) < 0.01:
                k.interpolation = 'CONSTANT'
        for k in fc.keyframe_points:
            if abs(k.co.x - 761) < 0.01:
                d_ = 760.5 - k.co.x; k.co.x += d_; k.handle_left.x += d_; k.handle_right.x += d_
        fc.update()
print("act 1 keyed")
