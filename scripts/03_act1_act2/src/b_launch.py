"""Launch: booster rocket with the LOTUS fairing, lattice tower, engine flame and volumetric smoke. In scene 'Dust'.
Rocket root: LAUNCH_ROOT (animate its Z for lift-off). Flame / smoke strengths are Value nodes FLAME_GAIN / SMOKE_GAIN."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
exec(open("~/Movies/NAIWA_BEYOND/src/b_common.py").read())
random.seed(12)
sc = bpy.data.scenes["Dust"]
LC = bpy.data.collections.get("LAUNCH") or bpy.data.collections.new("LAUNCH")
if LC.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(LC)
for ob in list(LC.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
PAD = Vector((-95.0, 260.0, 0.0))


def obj(name, me, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); LC.objects.link(o)
    if parent:
        o.parent = parent
    o.location = loc
    return o


def lathe(name, prof, segs=64, parent=None, loc=(0, 0, 0), m=None):
    bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z)) for k in range(segs)])
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(segs):
            bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = obj(name, me, parent, loc)
    if m:
        o.data.materials.append(m)
    return o


def pbr(name, base, rough, metal=0.0):
    m, nt, out = mat(name)
    bs = N(nt, "ShaderNodeBsdfPrincipled", (0, 0)); bs.inputs["Base Color"].default_value = (*base, 1)
    bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = metal
    # dust settling on everything (grime from below)
    tc = N(nt, "ShaderNodeTexCoord", (-900, 0)); sep = N(nt, "ShaderNodeSeparateXYZ", (-700, 0)); L(nt, tc.outputs["Object"], sep.inputs[0])
    nz = N(nt, "ShaderNodeTexNoise", (-700, -250), in_Scale=3.0, in_Detail=8.0); L(nt, tc.outputs["Object"], nz.inputs["Vector"])
    g = N(nt, "ShaderNodeMapRange", (-500, 0), in_1=0.0, in_2=14.0, in_3=0.55, in_4=0.0); L(nt, sep.outputs["Z"], g.inputs[0])
    g2 = N(nt, "ShaderNodeMath", (-350, 0), operation='MULTIPLY'); L(nt, g.outputs[0], g2.inputs[0]); L(nt, nz.outputs["Fac"], g2.inputs[1])
    mx = N(nt, "ShaderNodeMix", (-200, 100), data_type='RGBA', in_6=(*base, 1), in_7=(0.40, 0.31, 0.21, 1)); L(nt, g2.outputs[0], mx.inputs[0])
    L(nt, mx.outputs[2], bs.inputs["Base Color"])
    L(nt, bs.outputs[0], out.inputs[0])
    return m


M_white = pbr("LA_White", (0.72, 0.71, 0.68), 0.5)
M_black = pbr("LA_Black", (0.04, 0.04, 0.045), 0.6)
M_steel = pbr("LA_Steel", (0.30, 0.20, 0.12), 0.65, 0.6)       # rusty orange-brown tower steel
M_noz = pbr("LA_Nozzle", (0.16, 0.15, 0.14), 0.4, 1.0)

root = bpy.data.objects.new("LAUNCH_ROOT", None); LC.objects.link(root); root.location = PAD
R_ = 2.2
# booster (white with black roll bands), interstage, fairing with the lotus mark
lathe("LA_Booster", [(R_, 2.0), (R_, 30.0)], parent=root, m=M_white)
for z0 in (8.0, 19.0):
    lathe("LA_Band", [(R_ + 0.01, z0), (R_ + 0.01, z0 + 1.6)], parent=root, m=M_black)
lathe("LA_Interstage", [(R_, 30.0), (R_ * 0.97, 31.2)], parent=root, m=M_black)
fair = [(R_ * 0.97, 31.2), (R_ * 0.97, 36.5)] + [(R_ * 0.97 * math.cos(t * math.pi / 2) ** 0.7, 36.5 + 6.0 * math.sin(t * math.pi / 2)) for t in [i / 12 for i in range(1, 13)]]
lathe("LA_Fairing", fair, parent=root, m=M_white)
# engines
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    lathe("LA_Engine", [(0.35, 2.0), (0.45, 1.6), (0.75, 0.6), (0.85, 0.0)], segs=32, parent=root,
          loc=(1.1 * math.cos(a), 1.1 * math.sin(a), 0.0), m=M_noz)
# lattice tower beside the rocket
tw = bpy.data.objects.new("LA_TowerRoot", None); LC.objects.link(tw); tw.parent = None; tw.location = PAD + Vector((6.5, 1.0, 0))


def beam(name, a, b, r=0.12, m=M_steel):
    a, b = Vector(a), Vector(b)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = obj(name, me, tw)
    d = b - a
    o.location = (a + b) / 2; o.scale = (r, r, d.length)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    o.data.materials.append(m)
    return o


H, W2 = 44.0, 1.8
corners = [(-W2, -W2), (W2, -W2), (W2, W2), (-W2, W2)]
for (x, y) in corners:
    beam("LA_Leg", (x, y, 0), (x, y, H), 0.22)
lv = 0.0
while lv < H:
    for i in range(4):
        (x0, y0), (x1, y1) = corners[i], corners[(i + 1) % 4]
        beam("LA_Rung", (x0, y0, lv), (x1, y1, lv), 0.1)
        beam("LA_X", (x0, y0, lv), (x1, y1, lv + 3.0), 0.07)
    lv += 3.0
for z_ in (12.0, 26.0, 38.0):
    beam("LA_Arm", (-W2, 0, z_), (-6.5 + R_ + 0.3, 0, z_), 0.25)
# launch pad slab + flame trench
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); me = bpy.data.meshes.new("LA_Pad"); bm.to_mesh(me); bm.free()
pad = obj("LA_Pad", me, None, PAD + Vector((0, 0, -0.5))); pad.scale = (30, 30, 1.0); pad.data.materials.append(pbr("LA_Concrete", (0.36, 0.33, 0.29), 0.9))

# ------------------------------------------------------------------ flame: emissive tapered cone with flowing noise
m, nt, out = mat("LA_Flame")
tc = N(nt, "ShaderNodeTexCoord", (-1000, 0)); sep = N(nt, "ShaderNodeSeparateXYZ", (-800, 0)); L(nt, tc.outputs["Generated"], sep.inputs[0])
tv = N(nt, "ShaderNodeValue", (-1000, -300)); tv.name = "FLAME_T"
nz = N(nt, "ShaderNodeTexNoise", (-600, -150), noise_dimensions='4D', in_Scale=4.0, in_Detail=6.0, in_Distortion=0.6)
L(nt, tc.outputs["Object"], nz.inputs["Vector"]); L(nt, tv.outputs[0], nz.inputs["W"])
fz = N(nt, "ShaderNodeMapRange", (-600, 150), in_1=0.0, in_2=1.0, in_3=0.0, in_4=1.0); L(nt, sep.outputs["Z"], fz.inputs[0])
it = N(nt, "ShaderNodeMath", (-400, 0), operation='MULTIPLY'); L(nt, fz.outputs[0], it.inputs[0]); L(nt, nz.outputs["Fac"], it.inputs[1])
ramp = N(nt, "ShaderNodeValToRGB", (-200, 0)); L(nt, it.outputs[0], ramp.inputs[0])
ramp.color_ramp.elements[0].position = 0.15; ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1)
ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (1.0, 0.9, 0.7, 1)
e = ramp.color_ramp.elements.new(0.4); e.color = (1.0, 0.45, 0.12, 1)
fg = N(nt, "ShaderNodeValue", (-200, -250)); fg.name = "FLAME_GAIN"; fg.outputs[0].default_value = 0.0
em = N(nt, "ShaderNodeEmission", (100, 0)); L(nt, ramp.outputs[0], em.inputs["Color"])
es = N(nt, "ShaderNodeMath", (0, -200), operation='MULTIPLY', in_1=40.0); L(nt, fg.outputs[0], es.inputs[0]); L(nt, es.outputs[0], em.inputs["Strength"])
tr = N(nt, "ShaderNodeBsdfTransparent", (100, -150))
lum = N(nt, "ShaderNodeRGBToBW", (100, 200)); L(nt, ramp.outputs[0], lum.inputs[0])
al = N(nt, "ShaderNodeMath", (250, 200), operation='MULTIPLY', in_1=3.0); L(nt, lum.outputs[0], al.inputs[0])
alc = N(nt, "ShaderNodeClamp", (400, 200)); L(nt, al.outputs[0], alc.inputs[0])
alg = N(nt, "ShaderNodeMath", (550, 200), operation='MULTIPLY'); L(nt, alc.outputs[0], alg.inputs[0]); L(nt, fg.outputs[0], alg.inputs[1])
alg2 = N(nt, "ShaderNodeClamp", (700, 200)); L(nt, alg.outputs[0], alg2.inputs[0])
mx = N(nt, "ShaderNodeMixShader", (500, 0)); L(nt, alg2.outputs[0], mx.inputs[0]); L(nt, tr.outputs[0], mx.inputs[1]); L(nt, em.outputs[0], mx.inputs[2])
L(nt, mx.outputs[0], out.inputs[0])
m.surface_render_method = 'BLENDED'
flame = lathe("LA_FlameCone", [(1.6, 0.0), (2.2, -6.0), (1.8, -16.0), (0.6, -28.0), (0.05, -34.0)], segs=48, parent=root, m=m)
flame.visible_shadow = False
fl = bpy.data.objects.new("LA_FlameLight", bpy.data.lights.new("LA_FlameLight", 'POINT')); LC.objects.link(fl); fl.parent = root
fl.location = (0, 0, -4); fl.data.color = (1.0, 0.6, 0.3); fl.data.energy = 0.0; fl.data.shadow_soft_size = 3.0

# ------------------------------------------------------------------ exhaust smoke: volume blob around the pad, grows with SMOKE_GAIN
m, nt, out = mat("LA_Smoke")
tc = N(nt, "ShaderNodeTexCoord", (-900, 0))
st = N(nt, "ShaderNodeValue", (-900, -300)); st.name = "SMOKE_T"
nz = N(nt, "ShaderNodeTexNoise", (-650, 0), noise_dimensions='4D', in_Scale=1.6, in_Detail=6.0, in_Roughness=0.6)
L(nt, tc.outputs["Object"], nz.inputs["Vector"]); L(nt, st.outputs[0], nz.inputs["W"])
ln = N(nt, "ShaderNodeVectorMath", (-650, 250), operation='LENGTH'); L(nt, tc.outputs["Object"], ln.inputs[0])
fall = N(nt, "ShaderNodeMapRange", (-450, 250), in_1=0.4, in_2=1.0, in_3=1.0, in_4=0.0); L(nt, ln.outputs["Value"], fall.inputs[0])
d = N(nt, "ShaderNodeMapRange", (-450, 0), in_1=0.42, in_2=0.7, in_3=0.0, in_4=1.0); L(nt, nz.outputs["Fac"], d.inputs[0])
dd = N(nt, "ShaderNodeMath", (-250, 100), operation='MULTIPLY'); L(nt, d.outputs[0], dd.inputs[0]); L(nt, fall.outputs[0], dd.inputs[1])
sg = N(nt, "ShaderNodeValue", (-250, -150)); sg.name = "SMOKE_GAIN"; sg.outputs[0].default_value = 0.0
den = N(nt, "ShaderNodeMath", (-50, 100), operation='MULTIPLY'); L(nt, dd.outputs[0], den.inputs[0]); L(nt, sg.outputs[0], den.inputs[1])
vol = N(nt, "ShaderNodeVolumePrincipled", (200, 0)); vol.inputs["Color"].default_value = (0.62, 0.52, 0.42, 1)
L(nt, den.outputs[0], vol.inputs["Density"])
vol.inputs["Emission Color"].default_value = (1.0, 0.5, 0.2, 1)
eg = N(nt, "ShaderNodeMath", (50, -250), operation='MULTIPLY', in_1=0.4); L(nt, fg.outputs[0] if False else sg.outputs[0], eg.inputs[0])
L(nt, vol.outputs[0], out.inputs["Volume"])
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
me = bpy.data.meshes.new("LA_SmokeM"); bm.to_mesh(me); bm.free()
smk = obj("LA_Smoke", me, None, PAD + Vector((0, 0, 6))); smk.scale = (40, 40, 14); smk.data.materials.append(m)
smk.visible_shadow = True
sc.eevee.volumetric_tile_size = '4'
sc.eevee.volumetric_samples = 64
sc.eevee.volumetric_end = 2000.0
print("launch assets ok")
