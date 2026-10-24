"""Grandpa's eyes reflect the launch. Real reflection, not a painted glint: a camera REF_EyeCam sits on
his cornea looking toward the pad; src/eye_reflect_render.py renders what that eye sees (EEVEE, same look as the shots)
as HDR frames. Here the eye material looks that image up along the true world reflection vector (projected into
REF_EyeCam's frustum) and adds whatever is brighter than the sky (flash, flame, glowing cloud, the rising rocket),
weighted by a cornea Fresnel term. Run in the live Blender after lighting_act1.py; re-runnable."""
import bpy, math, os
from mathutils import Vector
sc = bpy.data.scenes["Dust"]
R_ = "~/Movies/NAIWA_BEYOND"; SEQ = f"{R_}/frames/eyerefl"
F0, F1 = 795, 862                                   # covers the eye (801-816) and face (817-836) shots plus handles
W, H = 1024, 512
PAD_AIM = Vector((-95.0, 260.0, 15.0))              # pad base and the first 60 m of the climb
sc.frame_set(808); bpy.context.view_layer.update()
eye = bpy.data.objects["FOC2_GrandpaEye"].matrix_world.translation.copy()
cam = bpy.data.objects.get("REF_EyeCam") or bpy.data.objects.new("REF_EyeCam", bpy.data.cameras.new("REF_EyeCam"))
if cam.name not in sc.collection.objects:
    sc.collection.objects.link(cam)
cam.data.lens = 49.5; cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'
cam.data.clip_start = 0.05; cam.data.clip_end = 3000; cam.data.dof.use_dof = False
cam.location = eye; cam.rotation_mode = 'QUATERNION'
cam.rotation_quaternion = (PAD_AIM - eye).to_track_quat('-Z', 'Y')
bpy.context.view_layer.update()
M3 = cam.matrix_world.to_3x3()
RT, UP, FW = (M3 @ Vector((1, 0, 0))).normalized(), (M3 @ Vector((0, 1, 0))).normalized(), (M3 @ Vector((0, 0, -1))).normalized()
TH = 18.0 / cam.data.lens; TV = TH * H / W                       # tan of the half angles
MAG = 5.0                                     # the cornea minifies a lot: the reflection is enlarged (a usual VFX cheat) so it reads

m = bpy.data.materials["Naiwa_Eye.001"]; nt = m.node_tree; N, L = nt.nodes, nt.links.new
for n in [n for n in N if n.name.startswith("REFL_")]:
    N.remove(n)
bs = next(n for n in N if n.type == 'BSDF_PRINCIPLED')


def node(t, name, x, y, **kw):
    n = N.new(t); n.name = n.label = name; n.location = (x, y)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


tc = node("ShaderNodeTexCoord", "REFL_tc", -2400, -900)
def dot(name, vec, y):
    d = node("ShaderNodeVectorMath", name, -2200, y, operation='DOT_PRODUCT'); L(tc.outputs["Reflection"], d.inputs[0])
    d.inputs[1].default_value = vec; return d
dx, dy, dz = dot("REFL_dx", RT, -800), dot("REFL_dy", UP, -950), dot("REFL_dz", FW, -1100)
def math_(name, op, a, b, x, y):
    n = node("ShaderNodeMath", name, x, y, operation=op)
    for i, s in enumerate((a, b)):
        if isinstance(s, (int, float)):
            n.inputs[i].default_value = s
        else:
            L(s, n.inputs[i])
    return n
zc = math_("REFL_zc", 'MAXIMUM', dz.outputs["Value"], 1e-3, -2000, -1100)
u = math_("REFL_u", 'MULTIPLY_ADD', math_("REFL_xz", 'DIVIDE', dx.outputs["Value"], zc.outputs[0], -1850, -800).outputs[0], 0.5 / (TH * MAG), -1700, -800)
u.inputs[2].default_value = 0.5
v = math_("REFL_v", 'MULTIPLY_ADD', math_("REFL_yz", 'DIVIDE', dy.outputs["Value"], zc.outputs[0], -1850, -950).outputs[0], 0.5 / (TV * MAG), -1700, -950)
v.inputs[2].default_value = 0.5
uv = node("ShaderNodeCombineXYZ", "REFL_uv", -1550, -870); L(u.outputs[0], uv.inputs[0]); L(v.outputs[0], uv.inputs[1])
img = node("ShaderNodeTexImage", "REFL_img", -1400, -870, extension='CLIP', interpolation='Cubic')
first = f"{SEQ}/r_{F0:04d}.exr"
if os.path.exists(first):
    im = bpy.data.images.get("REFL_seq") or bpy.data.images.load(first)
    im.name = "REFL_seq"; im.filepath = first; im.source = 'SEQUENCE'; im.colorspace_settings.name = 'Linear Rec.709'
    img.image = im
    iu = img.image_user; iu.frame_start = F0; iu.frame_offset = F0 - 1; iu.frame_duration = F1 - F0 + 1
    iu.use_auto_refresh = True; iu.use_cyclic = False
else:
    print("eye_reflect: no frames yet at", first, "(render src/eye_reflect_render.py, then re-run)")
L(uv.outputs[0], img.inputs["Vector"])
front = math_("REFL_front", 'GREATER_THAN', dz.outputs["Value"], 0.05, -1400, -1100)
# only what is brighter than the dusk sky: flash, flame, glowing cloud, rocket glint
thr = node("ShaderNodeVectorMath", "REFL_thr", -1150, -870, operation='SUBTRACT'); L(img.outputs["Color"], thr.inputs[0])
thr.inputs[1].default_value = (0.45, 0.45, 0.45)
mx = node("ShaderNodeVectorMath", "REFL_max", -1000, -870, operation='MAXIMUM'); L(thr.outputs[0], mx.inputs[0])
mx.inputs[1].default_value = (0, 0, 0)
fr = node("ShaderNodeFresnel", "REFL_fresnel", -1150, -1050); fr.inputs["IOR"].default_value = 1.376
# keep the launch region only (the sun glint on the wet mud at the left edge is not part of the event: it would pop in)
mu1 = node("ShaderNodeMapRange", "REFL_mu1", -1400, -1250, interpolation_type='SMOOTHSTEP'); L(u.outputs[0], mu1.inputs["Value"])
mu1.inputs["From Min"].default_value = 0.30; mu1.inputs["From Max"].default_value = 0.38
mu2 = node("ShaderNodeMapRange", "REFL_mu2", -1400, -1450, interpolation_type='SMOOTHSTEP'); L(u.outputs[0], mu2.inputs["Value"])
mu2.inputs["From Min"].default_value = 0.66; mu2.inputs["From Max"].default_value = 0.74
mu2.inputs["To Min"].default_value = 1.0; mu2.inputs["To Max"].default_value = 0.0
win = math_("REFL_win", 'MULTIPLY', mu1.outputs[0], mu2.outputs[0], -1250, -1300)
fw = math_("REFL_fw", 'MULTIPLY', front.outputs[0], win.outputs[0], -1150, -1200)
amt = math_("REFL_amt", 'MULTIPLY', fr.outputs[0], fw.outputs[0], -1000, -1050)
gain = node("ShaderNodeValue", "REFL_gain", -1000, -1200)
amt2 = math_("REFL_amt2", 'MULTIPLY', amt.outputs[0], gain.outputs[0], -850, -1050)
sc_ = node("ShaderNodeVectorMath", "REFL_scale", -850, -870, operation='SCALE'); L(mx.outputs[0], sc_.inputs[0]); L(amt2.outputs[0], sc_.inputs["Scale"])
L(sc_.outputs[0], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = 1.0
# the reflection exists only while the launch burns (flash at 801); keyed on the Value node
GAIN = 8.0                                          # cornea Fresnel is ~2.5 %: lifted so the launch reads in the close-up
for f, val in ((1, 0.0), (799, 0.0), (801, GAIN), (F1, GAIN), (F1 + 2, 0.0)):
    gain.outputs[0].default_value = val; gain.outputs[0].keyframe_insert("default_value", frame=f)
print("eye reflection wired: REF_EyeCam at", tuple(round(c, 3) for c in eye), "lens", cam.data.lens, "tanH", round(TH, 3))
