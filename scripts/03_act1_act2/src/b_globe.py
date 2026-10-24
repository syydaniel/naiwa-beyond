"""Seed globe: 9 cm glass sphere, water, lotus seed, a curled sprout, inner glow. Collection GLOBE, root GLOBE_ROOT."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
exec(open("~/Movies/NAIWA_BEYOND/src/b_common.py").read())

G = bpy.data.collections.get("GLOBE") or bpy.data.collections.new("GLOBE")
for ob in list(G.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
RG = 0.045


def sphere(name, r, segs=64, rings=32, mat_=None, parent=None, loc=(0, 0, 0), scale=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me); G.objects.link(ob)
    ob.location, ob.scale = loc, scale
    if parent:
        ob.parent = parent
    if mat_:
        ob.data.materials.append(mat_)
    return ob


root = bpy.data.objects.new("GLOBE_ROOT", None); G.objects.link(root); root.empty_display_size = 0.06

# glass shell (thick, refractive)
m, nt, out = mat("GL_Glass")
bs = N(nt, "ShaderNodeBsdfPrincipled", (300, 0))
bs.inputs["Base Color"].default_value = (0.95, 0.98, 1.0, 1); bs.inputs["Transmission Weight"].default_value = 1.0
bs.inputs["IOR"].default_value = 1.5; bs.inputs["Roughness"].default_value = 0.0
L(nt, bs.outputs[0], out.inputs[0])
m.use_raytrace_refraction = True; m.thickness_mode = 'SPHERE'
glass = sphere("GL_Shell", RG, mat_=m, parent=root)
# water (fills ~80 %): slightly smaller sphere, flat top via boolean-free trick: scale z a bit lower
m, nt, out = mat("GL_Water")
bs = N(nt, "ShaderNodeBsdfPrincipled", (300, 0))
bs.inputs["Base Color"].default_value = (0.85, 0.97, 0.95, 1); bs.inputs["Transmission Weight"].default_value = 1.0
bs.inputs["IOR"].default_value = 1.33; bs.inputs["Roughness"].default_value = 0.0
L(nt, bs.outputs[0], out.inputs[0])
m.use_raytrace_refraction = True; m.thickness_mode = 'SPHERE'
water = sphere("GL_Water", RG * 0.9, mat_=m, parent=root)
# seed: lotus seed (ovoid, dark olive-brown, faint inner glow through a crack)
m, nt, out = mat("GL_Seed")
tc = N(nt, "ShaderNodeTexCoord", (-700, 0))
nz = N(nt, "ShaderNodeTexNoise", (-500, 0), in_Scale=40.0, in_Detail=6.0)
L(nt, tc.outputs["Object"], nz.inputs["Vector"])
bs = N(nt, "ShaderNodeBsdfPrincipled", (100, 100))
bs.inputs["Base Color"].default_value = (0.16, 0.12, 0.06, 1); bs.inputs["Roughness"].default_value = 0.45
bump = N(nt, "ShaderNodeBump", (-200, -100), in_Strength=0.3, in_Distance=0.0005)
L(nt, nz.outputs["Fac"], bump.inputs["Height"]); L(nt, bump.outputs[0], bs.inputs["Normal"])
glow = N(nt, "ShaderNodeValue", (-200, -300)); glow.name = "SeedGlow"; glow.label = "SeedGlow"; glow.outputs[0].default_value = 1.0
em = N(nt, "ShaderNodeEmission", (100, -200), in_Color=(1.0, 0.78, 0.40, 1))
sep = N(nt, "ShaderNodeSeparateXYZ", (-500, -400)); L(nt, tc.outputs["Object"], sep.inputs[0])
crack = N(nt, "ShaderNodeMapRange", (-300, -400), in_1=0.006, in_2=0.0085, in_3=0.0, in_4=1.0); L(nt, sep.outputs["Z"], crack.inputs[0])
es = N(nt, "ShaderNodeMath", (-50, -350), operation='MULTIPLY'); L(nt, crack.outputs[0], es.inputs[0]); L(nt, glow.outputs[0], es.inputs[1])
es2 = N(nt, "ShaderNodeMath", (100, -350), operation='MULTIPLY', in_1=6.0); L(nt, es.outputs[0], es2.inputs[0])
L(nt, es2.outputs[0], em.inputs["Strength"])
ad = N(nt, "ShaderNodeAddShader", (350, 0)); L(nt, bs.outputs[0], ad.inputs[0]); L(nt, em.outputs[0], ad.inputs[1])
L(nt, ad.outputs[0], out.inputs[0])
seed = sphere("GL_Seed", 0.011, 32, 16, m, root, loc=(0, 0, -0.012), scale=(1, 1, 1.25))
# sprout: curved stem + two tiny leaves (glowing green-gold rim)
m, nt, out = mat("GL_Sprout")
bs = N(nt, "ShaderNodeBsdfPrincipled", (100, 0))
bs.inputs["Base Color"].default_value = (0.32, 0.62, 0.18, 1); bs.inputs["Roughness"].default_value = 0.4
bs.inputs["Subsurface Weight"].default_value = 0.4; bs.inputs["Subsurface Radius"].default_value = (0.4, 1.0, 0.3)
bs.inputs["Subsurface Scale"].default_value = 0.002
bs.inputs["Emission Color"].default_value = (0.6, 1.0, 0.45, 1); bs.inputs["Emission Strength"].default_value = 0.25
L(nt, bs.outputs[0], out.inputs[0])
cu = bpy.data.curves.new("GL_Stem", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0016; cu.bevel_resolution = 3
sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
for p, co in zip(sp.bezier_points, ((0, 0, 0.0), (0.004, 0.002, 0.014), (-0.002, 0.004, 0.026))):
    p.co = co; p.handle_left_type = p.handle_right_type = 'AUTO'
stem = bpy.data.objects.new("GL_Stem", cu); G.objects.link(stem); stem.parent = root; stem.location = (0, 0, 0.0)
cu.materials.append(m)
for k, (ang, s) in enumerate(((35, 1.0), (-140, 0.8))):
    bm = bmesh.new()
    pts = [(0, 0, 0), (0.004, 0.003, 0.0), (0.009, 0.0, 0.001), (0.004, -0.003, 0.0)]
    vs = [bm.verts.new(p) for p in pts]; bm.faces.new(vs)
    me = bpy.data.meshes.new(f"GL_Leaf{k}"); bm.to_mesh(me); bm.free()
    lf = bpy.data.objects.new(f"GL_Leaf{k}", me); G.objects.link(lf); lf.parent = root
    lf.location = (-0.002, 0.004, 0.026); lf.rotation_euler = (math.radians(25), math.radians(-20), math.radians(ang)); lf.scale = (s, s, s)
    sm = lf.modifiers.new("Sub", 'SUBSURF'); sm.levels = sm.render_levels = 2
    so = lf.modifiers.new("Sol", 'SOLIDIFY'); so.thickness = 0.0006
    lf.data.materials.append(m)
# inner light: warm glow that lights the hand and face
li = bpy.data.objects.new("GL_Light", bpy.data.lights.new("GL_Light", 'POINT')); G.objects.link(li); li.parent = root
li.data.energy = 1.2; li.data.color = (1.0, 0.82, 0.5); li.data.shadow_soft_size = 0.02
li.location = (0, 0, -0.004)
for o in (glass, water):
    o.visible_shadow = False
print("globe ok", [o.name for o in G.objects])
