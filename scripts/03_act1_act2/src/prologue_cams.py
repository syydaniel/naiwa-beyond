"""Prologue cameras, backplates and aerial haze.
P1   1-216  the grand dried lake from the air: slow descent and push NNW into the low sun (village, boats, tower, storm wall)
P2 217-384  the stranded boat: low across curled mud flakes and the fallen pod, slow dolly, natural rack focus at f/4
P3 385-560  the empty village door: slow lateral move, cloth strips moving in the wind, f/4
Each camera is keyed over its cut plus 24-frame handles. Re-runnable."""
import bpy, math
from mathutils import Vector, Matrix
pro = bpy.data.scenes["Prologue"]; bpy.context.window.scene = pro
cams = bpy.data.collections["PRO_CAMS"]
for o in list(cams.objects):
    bpy.data.objects.remove(o, do_unlink=True)
HANDLE = 24
SHOTS = []


def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); cams.objects.link(e); e.location = loc; return e


def cam(name, lens, fstop=None, focus=None, ratio=1.0, blades=7):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); cams.objects.link(c)
    d = c.data; d.lens = lens; d.sensor_width = 36; d.sensor_fit = 'HORIZONTAL'; d.clip_start = 0.02; d.clip_end = 6000
    d.dof.use_dof = fstop is not None
    if fstop:
        d.dof.aperture_fstop = fstop; d.dof.focus_object = focus; d.dof.aperture_ratio = ratio; d.dof.aperture_blades = blades
        d.dof.aperture_rotation = math.radians(12)
    return c


def aim(c, t):
    k = c.constraints.new('TRACK_TO'); k.target = t; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'


def key(o, f, loc):
    o.location = loc; o.keyframe_insert("location", frame=f)


def smooth_keys(o):
    if o.animation_data and o.animation_data.action:
        for l in o.animation_data.action.layers:
            for s in l.strips:
                for cb in s.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'
                        fc.extrapolation = 'LINEAR'                 # handles keep moving: no hold at the cut


def focus_pull(name, a, b, f0, f1):
    e = empty(name); ca = e.constraints.new('COPY_LOCATION'); ca.target = a
    cb = e.constraints.new('COPY_LOCATION'); cb.target = b; cb.influence = 0.0; cb.keyframe_insert("influence", frame=f0)
    cb.influence = 1.0; cb.keyframe_insert("influence", frame=f1); return e


# ---------------- P1: the grand dried lake, from the air
t1 = empty("PRO_T1"); key(t1, 1, (-30, 112, 2)); key(t1, 216, (-28, 96, 0))
c1 = cam("CAM_P1", 28); aim(c1, t1)
key(c1, 1, (78, -125, 64)); key(c1, 216, (46, -72, 27))
smooth_keys(c1); smooth_keys(t1)
SHOTS.append((1, 216, c1))
# ---------------- P2: the stranded boat (the same set as Act 1's pond shot at 25-76, a longer, calmer move)
boat = bpy.data.objects["BR_Boat"]; bl = boat.matrix_world.translation.copy()
C0, C1 = bpy.data.objects["BR2_PondCam0"].location.copy(), bpy.data.objects["BR2_PondCam1"].location.copy()
fg = bpy.data.objects["BR2_PondFG"]
t2 = empty("PRO_T2"); key(t2, 217, bl.lerp(fg.location, 0.6) + Vector((0, 0, -0.04))); key(t2, 290, bl.lerp(fg.location, 0.45))
key(t2, 384, bl + Vector((0, 0, -0.02)))
f2 = focus_pull("PRO_F2", fg, boat, 268, 312)
c2 = cam("CAM_P2", 40, 4.0, f2); aim(c2, t2)
vd = (bl - C0); vd.z = 0; vd.normalize(); side = Vector((vd.y, -vd.x, 0))
key(c2, 217, C0 - vd * 0.25 + side * 0.10 + Vector((0, 0, 0.04))); key(c2, 384, C1 + vd * 0.25 - side * 0.12 + Vector((0, 0, 0.03)))
smooth_keys(c2); smooth_keys(t2)
SHOTS.append((217, 384, c2))
# ---------------- P3: the empty village door
h1 = bpy.data.objects["BR_Hut1"]; dd = (h1.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized(); ds = Vector((-dd.y, dd.x, 0))
d0 = h1.matrix_world @ Vector((1.8, 0, 0))
fd = bpy.data.objects["BR2_HutDoorFocus"]; fs = bpy.data.objects["BR2_HutStoolFocus"]
t3 = empty("PRO_T3"); key(t3, 385, d0 + dd * 0.9 - ds * 0.45 + Vector((0, 0, 0.6))); key(t3, 560, d0 + dd * 0.55 + ds * 0.05 + Vector((0, 0, 0.62)))
f3 = focus_pull("PRO_F3", fs, fd, 430, 470)
c3 = cam("CAM_P3", 40, 4.0, f3); aim(c3, t3)
key(c3, 385, d0 + dd * 4.9 - ds * 2.3 + Vector((0, 0, 0.82))); key(c3, 560, d0 + dd * 4.6 - ds * 1.2 + Vector((0, 0, 0.86)))
smooth_keys(c3); smooth_keys(t3)
SHOTS.append((385, 560, c3))
pro.frame_end = 560 + HANDLE
# markers bind each camera over its cut (handles are rendered per shot by render_prologue.py)
pro.timeline_markers.clear()
for f0, f1, c in SHOTS:
    m = pro.timeline_markers.new(f"pro_{f0}", frame=f0); m.camera = c
pro.camera = SHOTS[0][2]

# ---------------- backplates (the storm wall / reverse dust plate), horizon-locked cards 900 m out, one per shot
for o in [o for o in bpy.data.objects if o.name.startswith("PRO_Plate_")]:
    bpy.data.objects.remove(o, do_unlink=True)
DIST = 900.0
for i, (f0, f1, c) in enumerate(SHOTS):
    key_ = "storm" if i < 2 else "rev_ns"
    mat = bpy.data.materials["DU_PlateM"] if key_ == "storm" else bpy.data.materials["DU_PlateRevM"]
    HOR = 0.47 if key_ == "storm" else 0.455; shift = 0.0 if key_ == "storm" else -0.19
    im = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE").image; ASPECT = im.size[0] / im.size[1]
    me = bpy.data.meshes.get(f"DU_PlateMesh_{key_}")
    o = bpy.data.objects.new(f"PRO_Plate_{i}", me); cams.objects.link(o)
    for a in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        setattr(o, a, False)
    fm = (f0 + f1) // 2; pro.frame_set(fm); bpy.context.view_layer.update()
    cp = c.matrix_world.translation.copy(); fw = c.matrix_world.to_3x3() @ Vector((0, 0, -1))
    hd = Vector((fw.x, fw.y, 0)).normalized(); rv = Vector((hd.y, -hd.x, 0))
    top = -1.0
    for ff in range(f0 - HANDLE, f1 + HANDLE + 1, 4):
        pro.frame_set(ff); fw_ = c.matrix_world.to_3x3() @ Vector((0, 0, -1))
        top = max(top, math.asin(max(-1.0, min(1.0, fw_.z))) + c.data.angle_y / 2)
    pro.frame_set(fm)
    w_ = 2 * DIST * math.tan(c.data.angle_x / 2) * 2.0; h_ = w_ / ASPECT
    h_ = max(h_, DIST * math.tan(max(0.0, top)) / HOR * 1.08); w_ = h_ * ASPECT
    o.location = cp + hd * DIST + Vector((0, 0, -(0.5 - HOR) * h_)) + rv * (shift * w_)
    o.rotation_euler = (math.pi / 2, 0, math.atan2(hd.y, hd.x) - math.pi / 2); o.scale = (w_, h_, 1)
    for f_, hid in ((1, True), (max(1, f0 - HANDLE), False), (f1 + HANDLE + 1, True)):
        o.hide_render = hid; o.keyframe_insert("hide_render", frame=f_)
        o.hide_viewport = hid; o.keyframe_insert("hide_viewport", frame=f_)
    for fc in [fc for l in o.animation_data.action.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'

# ---------------- aerial haze for P1 only: mist pass -> warm dust veil in the compositor
vl = pro.view_layers[0]; vl.use_pass_mist = True
w = pro.world; w.mist_settings.start = 40.0; w.mist_settings.depth = 1400.0; w.mist_settings.falloff = 'QUADRATIC'
cg = pro.compositing_node_group
print("prologue cams:", [(a, b, c.name) for a, b, c in SHOTS])
# aerial haze (P1 only): Mist -> map range -> keyed gain -> mix the image toward a warm dust veil, before the glare
N, L = cg.nodes, cg.links.new
for n in [n for n in N if n.name.startswith("PRO_HAZE")]:
    N.remove(n)
rl = next(n for n in N if n.bl_idname == 'CompositorNodeRLayers'); gl = next(n for n in N if n.bl_idname == 'CompositorNodeGlare')
for l in [l for l in cg.links if l.to_node == gl and l.to_socket.name == "Image"]:
    cg.links.remove(l)
mr = N.new("ShaderNodeMapRange"); mr.name = "PRO_HAZE_range"; L(rl.outputs["Mist"], mr.inputs["Value"])
mr.inputs["To Max"].default_value = 0.6
gn = N.new("ShaderNodeMath"); gn.name = "PRO_HAZE_gain"; gn.operation = 'MULTIPLY'; L(mr.outputs[0], gn.inputs[0])
gn.inputs[1].default_value = 1.0; gn.inputs[1].keyframe_insert("default_value", frame=240)
gn.inputs[1].default_value = 0.0; gn.inputs[1].keyframe_insert("default_value", frame=241)
mx = N.new("ShaderNodeMix"); mx.name = "PRO_HAZE_mix"; mx.data_type = 'RGBA'; L(gn.outputs[0], mx.inputs[0])
L(rl.outputs["Image"], mx.inputs[6]); mx.inputs[7].default_value = (0.62, 0.47, 0.33, 1.0)
L(mx.outputs[2], gl.inputs["Image"])
if cg.animation_data and cg.animation_data.action:
    for fc in [fc for l_ in cg.animation_data.action.layers for s in l_.strips for cb in s.channelbags for fc in cb.fcurves]:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
print("haze wired")
