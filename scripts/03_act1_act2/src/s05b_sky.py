"""S05b (861-960): the rocket climbs out of its own trail into the dust sky (plate tex/gpt3/22, rocket painted out).
A long-lens camera ~2.7 km away is solved so the real 3D rocket sits exactly on the painted trail head at 861,
with the painted tilt; the plate card rides with the camera; a ribbon of hot exhaust joins the old trail to the rocket.
Run after shots_act1.py. Re-runnable."""
import bpy, math
from mathutils import Vector, Matrix, Euler
from bpy_extras.object_utils import world_to_camera_view
R_ = "~/Movies/NAIWA_BEYOND"
SMOKE_RGB = (0.86, 0.60, 0.40, 1.0)          # measured on the painted trail (plate 22) near its head
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
F0, F1 = 861, 960
IMG_W, IMG_H = 1536, 1024
NOZ_PX, TIP_PX = (909.0, 222.0), (921.0, 174.0)          # from plate22_clean.py
CROP_X0, CROP_W, CROP_Y0 = 183.0, 1320.0, 12.0          # image region the frame shows
ASPECT = sc.render.resolution_x / sc.render.resolution_y
CROP_H = CROP_W / ASPECT
U0 = (NOZ_PX[0] - CROP_X0) / CROP_W                     # nozzle in frame coords (x from left, y from bottom)
V0 = 1.0 - (NOZ_PX[1] - CROP_Y0) / CROP_H
TILT = math.degrees(math.atan2(TIP_PX[0] - NOZ_PX[0], NOZ_PX[1] - TIP_PX[1]))
print("nozzle frame", round(U0, 3), round(V0, 3), "tilt", round(TILT, 1))

root = bpy.data.objects["LAUNCH_ROOT"]
engines = [o for o in bpy.data.collections["LAUNCH"].all_objects if o.name.startswith("LA_Engine")]


def nozzle(f):
    sc.frame_set(f); bpy.context.view_layer.update()
    zs = [min((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in engines]
    p = root.matrix_world.translation.copy(); p.z = min(zs)
    return p


GPOS = Vector((-0.40, 14.2, 0.0))
N0 = nozzle(F0); N1 = nozzle(F1)
dg = Vector(((GPOS - N0).x, (GPOS - N0).y, 0)).normalized()
C = Vector((N0.x, N0.y, 0)) + dg * 2700.0 + Vector((0, 0, (N0.z + N1.z) * 0.5))

cam = bpy.data.objects.get("CAM_S05b_sky")
if cam is None:
    cam = bpy.data.objects.new("CAM_S05b_sky", bpy.data.cameras.new("CAM_S05b_sky")); sc.collection.objects.link(cam)
cam.animation_data_clear(); cam.constraints.clear()
cam.data.lens = 85; cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'
cam.data.clip_start = 5.0; cam.data.clip_end = 20000.0; cam.data.dof.use_dof = False
cam.location = C; cam.rotation_mode = 'XYZ'


def residual(e):
    cam.rotation_euler = e; bpy.context.view_layer.update()
    a = world_to_camera_view(sc, cam, N0); b = world_to_camera_view(sc, cam, N0 + Vector((0, 0, 40)))
    ang = math.degrees(math.atan2((b.x - a.x) * ASPECT, b.y - a.y))
    return [a.x - U0, a.y - V0, (ang - TILT) / 60.0]


sc.frame_set(F0)
e = (N0 - C).to_track_quat('-Z', 'Y').to_euler()
for it in range(30):                                     # Gauss-Newton on (x, y, z) Euler
    r = residual(e)
    if max(abs(v) for v in r) < 1e-5:
        break
    J = []
    for k in range(3):
        e2 = e.copy(); e2[k] += 1e-4; r2 = residual(e2)
        J.append([(r2[i] - r[i]) / 1e-4 for i in range(3)])
    Jm = Matrix(J).transposed()
    d = Jm.inverted() @ Vector(r)
    e = Euler((e[0] - d[0], e[1] - d[1], e[2] - d[2]), 'XYZ')
cam.rotation_euler = e
print("solve residual", [round(v, 5) for v in residual(e)], "iters", it)
# a slow, almost imperceptible push (lens) keeps the frame alive; the card is sized for the widest lens
cam.data.lens = 85; cam.data.keyframe_insert("lens", frame=F0)
cam.data.lens = 88; cam.data.keyframe_insert("lens", frame=F1)
cam.data.lens = 85

# ---- plate card, parented to the camera (fills the 85 mm frame exactly as designed)
img = bpy.data.images.load(f"{R_}/tex/gpt3/22_sky_trailonly.png", check_existing=True)
pm = bpy.data.materials.get("S5B_PlateM") or bpy.data.materials["DU_PlateM"].copy()
pm.name = "S5B_PlateM"
next(n for n in pm.node_tree.nodes if n.type == "TEX_IMAGE").image = img
gain_src = bpy.data.materials["DU_PlateM"].node_tree.nodes["PLATE_GAIN"].outputs[0].default_value
pm.node_tree.nodes["PLATE_GAIN"].outputs[0].default_value = gain_src
card = bpy.data.objects.get("S5B_Plate")
if card is None:
    me = bpy.data.meshes.new("S5B_Plate")
    me.from_pydata([(-0.5, -0.5, 0), (0.5, -0.5, 0), (0.5, 0.5, 0), (-0.5, 0.5, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new();
    for i, co in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = co
    card = bpy.data.objects.new("S5B_Plate", me); sc.collection.objects.link(card)
card.data.materials.clear(); card.data.materials.append(pm)
for attr in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
    setattr(card, attr, False)
DC = 9000.0
Wf = 2 * DC * math.tan(math.atan(18.0 / 85.0)); Hf = Wf / ASPECT
Wc = Wf * IMG_W / CROP_W; Hc = Wc * IMG_H / IMG_W
cx = -Wf / 2 - (CROP_X0 / IMG_W) * Wc + Wc / 2
cy = Hf / 2 + (CROP_Y0 / IMG_H) * Hc - Hc / 2
card.parent = cam; card.matrix_parent_inverse = Matrix()
card.location = (cx, cy, -DC); card.rotation_euler = (0, 0, 0); card.scale = (Wc, Hc, 1)
card.animation_data_clear()
key_obj(card, 1, hide=True); key_obj(card, F0, hide=False); key_obj(card, F1 + 1, hide=True)

# ---- ribbon: the hot exhaust joining the old trail head (where the painted rocket was) to the climbing rocket
rib = bpy.data.objects.get("S5B_Trail")
if rib is None:
    me = bpy.data.meshes.new("S5B_Trail")
    rib = bpy.data.objects.new("S5B_Trail", bpy.data.meshes.new("S5B_Trail")); sc.collection.objects.link(rib)
me = rib.data; me.clear_geometry()
me.from_pydata([(-0.5, 0, 0), (0.5, 0, 0), (0.16, 0, 1), (-0.16, 0, 1)], [], [(0, 1, 2, 3)])
uv = me.uv_layers.new()
for i, co in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
    uv.data[i].uv = co
rm = bpy.data.materials.get("S5B_TrailM") or bpy.data.materials.new("S5B_TrailM")
rm.use_nodes = True
nt = rm.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (900, 0)
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs[0])
noi = nt.nodes.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 6.0; noi.inputs["Detail"].default_value = 6.0
nt.links.new(tc.outputs["UV"], noi.inputs["Vector"])
# across: soft gaussian-ish profile, ragged by noise
ac = nt.nodes.new("ShaderNodeMath"); ac.operation = 'SUBTRACT'; nt.links.new(sep.outputs[0], ac.inputs[0]); ac.inputs[1].default_value = 0.5
ab = nt.nodes.new("ShaderNodeMath"); ab.operation = 'ABSOLUTE'; nt.links.new(ac.outputs[0], ab.inputs[0])
prof = nt.nodes.new("ShaderNodeMapRange"); prof.interpolation_type = 'SMOOTHSTEP'
nt.links.new(ab.outputs[0], prof.inputs["Value"]); prof.inputs["From Min"].default_value = 0.05; prof.inputs["From Max"].default_value = 0.5; prof.inputs["To Min"].default_value = 1.0; prof.inputs["To Max"].default_value = 0.0
mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; nt.links.new(prof.outputs[0], mul.inputs[0])
nr = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(noi.outputs["Fac"], nr.inputs["Value"])
nr.inputs["From Min"].default_value = 0.35; nr.inputs["From Max"].default_value = 0.68; nr.inputs["To Min"].default_value = 0.25; nr.inputs["To Max"].default_value = 0.8
nt.links.new(nr.outputs[0], mul.inputs[1])
# along (V: 0 old head -> 1 nozzle): fades in from the old trail, hot near the rocket
along = nt.nodes.new("ShaderNodeMapRange"); along.interpolation_type = 'SMOOTHSTEP'
nt.links.new(sep.outputs[1], along.inputs["Value"]); along.inputs["From Min"].default_value = 0.0; along.inputs["From Max"].default_value = 0.25
alpha = nt.nodes.new("ShaderNodeMath"); alpha.operation = 'MULTIPLY'; nt.links.new(mul.outputs[0], alpha.inputs[0]); nt.links.new(along.outputs[0], alpha.inputs[1])
hot = nt.nodes.new("ShaderNodeMapRange"); hot.interpolation_type = 'SMOOTHSTEP'
nt.links.new(sep.outputs[1], hot.inputs["Value"]); hot.inputs["From Min"].default_value = 0.78; hot.inputs["From Max"].default_value = 1.0
ramp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(hot.outputs[0], ramp.inputs[0])
ramp.color_ramp.elements[0].color = SMOKE_RGB; ramp.color_ramp.elements[1].color = (1.0, 0.84, 0.58, 1)
st = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(hot.outputs[0], st.inputs["Value"])
st.inputs["To Min"].default_value = gain_src * 1.0; st.inputs["To Max"].default_value = 4.5
em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(ramp.outputs[0], em.inputs["Color"]); nt.links.new(st.outputs[0], em.inputs["Strength"])
tr = nt.nodes.new("ShaderNodeBsdfTransparent")
mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(alpha.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
nt.links.new(mx.outputs[0], out.inputs[0])
rib.data.materials.clear(); rib.data.materials.append(rm)
for attr in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
    setattr(rib, attr, False)
rib.animation_data_clear()
# base sits a little below the trail head (overlaps the recoloured column), faces the camera, top follows the nozzle
base = N0 - Vector((0, 0, 14.0))
yaw = math.atan2((C - base).y, (C - base).x) - math.pi / 2
for f in range(F0, F1 + 1, 3):
    n = nozzle(f)
    L = max(1.0, (n - base).z)
    rib.location = base; rib.rotation_euler = (0, 0, yaw)
    rib.scale = (20.0 + 0.06 * (f - F0), 1, L)
    rib.keyframe_insert("location", frame=f); rib.keyframe_insert("rotation_euler", frame=f); rib.keyframe_insert("scale", frame=f)
key_obj(rib, 1, hide=True); key_obj(rib, F0, hide=False); key_obj(rib, F1 + 1, hide=True)
for fc in fcurves_of(rib.animation_data.action):
    if fc.data_path.startswith("hide"):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'

# ---- cut: 861 goes to the sky camera; the horizon-locked card for c5b (DU_Plate_CAM_S05b from shots_act1.py) is not needed: removed
m = sc.timeline_markers.get("cam_861") or sc.timeline_markers.new("cam_861", frame=861)
m.camera = cam
old = bpy.data.objects.get("DU_Plate_CAM_S05b")
if old:
    bpy.data.objects.remove(old, do_unlink=True)
tower = [o for o in bpy.data.collections["LAUNCH"].all_objects if o.name.startswith(("LA_Leg", "LA_Rung", "LA_X", "LA_Pad", "LA_Arm", "LA_Tower"))]
for gname in ["DU_Ground", "DU_GroundFar"] + [o.name for o in tower if o.type == 'MESH']:            # never in this frame; keep them out of the long lens
    g = bpy.data.objects[gname]
    if g.animation_data:
        g.animation_data_clear()
    key_obj(g, 1, hide=False); key_obj(g, F0, hide=True); key_obj(g, F1 + 1, hide=False)
    for fc in fcurves_of(g.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'
print("S05b sky set; camera", tuple(round(x, 1) for x in C))
