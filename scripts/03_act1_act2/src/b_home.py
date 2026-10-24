"""Scene 'Home': ringed gas giant, sun, home star sky.  exec inside Blender (b_common first)."""
import bpy, math
from mathutils import Vector
exec(open("~/Movies/NAIWA_BEYOND/src/b_common.py").read())

R = 2400.0                                   # planet radius (m)
PC = Vector((600.0, 9500.0, -1700.0))        # planet centre
SUN_DIR = Vector((-0.93, 0.18, 0.32)).normalized()   # direction TO the sun: from the left, slightly behind (half-lit, strong terminator)

w = sky_world("W_Home", f"{TEX}/sky_home.exr", strength=1.0, rot_z=math.radians(35))
# sun disk + corona inside the world shader (no far-clip issues)
nt = w.node_tree
bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
env_out = bg.inputs["Color"].links[0].from_socket
tc = N(nt, "ShaderNodeTexCoord", (-800, -400))
sd = N(nt, "ShaderNodeCombineXYZ", (-800, -600), in_X=SUN_DIR.x, in_Y=SUN_DIR.y, in_Z=SUN_DIR.z)
dot = N(nt, "ShaderNodeVectorMath", (-600, -450), operation='DOT_PRODUCT')
L(nt, tc.outputs["Generated"], dot.inputs[0]); L(nt, sd.outputs[0], dot.inputs[1])
# disk: angle < 0.28 deg ; corona: exp falloff
ang = N(nt, "ShaderNodeMath", (-420, -450), operation='ARCCOSINE'); L(nt, dot.outputs["Value"], ang.inputs[0])
disk = N(nt, "ShaderNodeMath", (-250, -400), operation='LESS_THAN', in_1=math.radians(0.28)); L(nt, ang.outputs[0], disk.inputs[0])
cor = N(nt, "ShaderNodeMath", (-250, -560), operation='MULTIPLY', in_1=-60.0); L(nt, ang.outputs[0], cor.inputs[0])
cexp = N(nt, "ShaderNodeMath", (-80, -560), operation='EXPONENT'); L(nt, cor.outputs[0], cexp.inputs[0])
dsc = N(nt, "ShaderNodeMath", (-80, -400), operation='MULTIPLY', in_1=4000.0); L(nt, disk.outputs[0], dsc.inputs[0])
csc = N(nt, "ShaderNodeMath", (80, -560), operation='MULTIPLY', in_1=0.6); L(nt, cexp.outputs[0], csc.inputs[0])
tot = N(nt, "ShaderNodeMath", (220, -450), operation='ADD'); L(nt, dsc.outputs[0], tot.inputs[0]); L(nt, csc.outputs[0], tot.inputs[1])
suncol = N(nt, "ShaderNodeVectorMath", (380, -450), operation='SCALE', in_0=(1.0, 0.93, 0.82)); L(nt, tot.outputs[0], suncol.inputs["Scale"])
add = N(nt, "ShaderNodeVectorMath", (150, -150), operation='ADD'); L(nt, env_out, add.inputs[0]); L(nt, suncol.outputs[0], add.inputs[1])
L(nt, add.outputs[0], bg.inputs["Color"])

w.sun_threshold = 1e6          # the painted sun disk is visual only; the Home_Sun lamp lights the scene
sc = scene("Home", w)
bpy.context.window.scene = sc
C = coll(sc, "HOME_ENV")

# ------------------------------------------------------------------ sun lamp
sun = bpy.data.objects.get("Home_Sun")
if not sun:
    sun = bpy.data.objects.new("Home_Sun", bpy.data.lights.new("Home_Sun", 'SUN'))
link(sun, C)
sun.data.energy = 3.2
sun.data.color = (1.0, 0.95, 0.88)
sun.data.angle = math.radians(0.6)
sun.rotation_euler = (-SUN_DIR).to_track_quat('-Z', 'Y').to_euler()

# ------------------------------------------------------------------ planet
pl = bpy.data.objects.get("GasGiant")
if not pl:
    me = bpy.data.meshes.new("GasGiant")
    pl = bpy.data.objects.new("GasGiant", me)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=256, v_segments=128, radius=1.0); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
link(pl, C)
pl.location, pl.scale = PC, (R, R, R * 0.94)        # slight oblateness
pl.rotation_euler = (math.radians(18), math.radians(-12), math.radians(20))
m, nt, out = mat("M_GasGiant")
tc = N(nt, "ShaderNodeTexCoord", (-900, 0))
tx = N(nt, "ShaderNodeTexImage", (-650, 0)); tx.image = img(f"{TEX}/planet_albedo.exr"); tx.projection = 'SPHERE'
tx.interpolation = 'Cubic'
L(nt, tc.outputs["Object"], tx.inputs[0])
bs = N(nt, "ShaderNodeBsdfPrincipled", (-300, 0), in_Roughness=1.0)
bs.inputs["Specular IOR Level"].default_value = 0.0
bc = N(nt, "ShaderNodeBrightContrast", (-450, 0), in_Bright=0.0, in_Contrast=0.35)
L(nt, tx.outputs["Color"], bc.inputs["Color"])
hs = N(nt, "ShaderNodeHueSaturation", (-380, -150), in_Saturation=1.0, in_Value=0.62)
L(nt, bc.outputs[0], hs.inputs["Color"])
L(nt, hs.outputs[0], bs.inputs["Base Color"])
L(nt, bs.outputs[0], out.inputs[0])
pl.data.materials.clear(); pl.data.materials.append(m)

# atmosphere shell: thin rim glow on the lit side
at = bpy.data.objects.get("GasGiant_Atmo") or bpy.data.objects.new("GasGiant_Atmo", pl.data.copy())
link(at, C)
at.location, at.rotation_euler = pl.location, pl.rotation_euler
at.scale = (R * 1.006, R * 1.006, R * 0.94 * 1.006)
m2, nt, out = mat("M_GasGiantAtmo")
lw = N(nt, "ShaderNodeLayerWeight", (-900, 100), in_Blend=0.45)
geo = N(nt, "ShaderNodeNewGeometry", (-900, -150))
sdv = N(nt, "ShaderNodeCombineXYZ", (-900, -350), in_X=SUN_DIR.x, in_Y=SUN_DIR.y, in_Z=SUN_DIR.z)
d2 = N(nt, "ShaderNodeVectorMath", (-700, -250), operation='DOT_PRODUCT')
L(nt, geo.outputs["Normal"], d2.inputs[0]); L(nt, sdv.outputs[0], d2.inputs[1])
lit = N(nt, "ShaderNodeMapRange", (-500, -250), in_1=-0.25, in_2=0.6, in_3=0.0, in_4=1.0); L(nt, d2.outputs["Value"], lit.inputs[0])
rim = N(nt, "ShaderNodeMath", (-500, 100), operation='POWER', in_1=3.0); L(nt, lw.outputs["Facing"], rim.inputs[0])
fac = N(nt, "ShaderNodeMath", (-300, 0), operation='MULTIPLY'); L(nt, rim.outputs[0], fac.inputs[0]); L(nt, lit.outputs[0], fac.inputs[1])
em = N(nt, "ShaderNodeEmission", (-100, 100), in_Color=(0.62, 0.74, 0.95, 1), in_Strength=0.5)
tr = N(nt, "ShaderNodeBsdfTransparent", (-100, -100))
mx = N(nt, "ShaderNodeMixShader", (150, 0)); L(nt, fac.outputs[0], mx.inputs[0]); L(nt, tr.outputs[0], mx.inputs[1]); L(nt, em.outputs[0], mx.inputs[2])
L(nt, mx.outputs[0], out.inputs[0])
m2.surface_render_method = 'BLENDED'
m2.use_backface_culling = True
at.data.materials.clear(); at.data.materials.append(m2)
at.visible_shadow = False

# ------------------------------------------------------------------ rings
rg = bpy.data.objects.get("Rings")
if not rg:
    import bmesh
    me = bpy.data.meshes.new("Rings"); rg = bpy.data.objects.new("Rings", me)
    bm = bmesh.new()
    segs = 512
    inner, outer = 1.24, 2.30
    vi = [bm.verts.new((inner * math.cos(2 * math.pi * k / segs), inner * math.sin(2 * math.pi * k / segs), 0)) for k in range(segs)]
    vo = [bm.verts.new((outer * math.cos(2 * math.pi * k / segs), outer * math.sin(2 * math.pi * k / segs), 0)) for k in range(segs)]
    for k in range(segs):
        bm.faces.new((vi[k], vo[k], vo[(k + 1) % segs], vi[(k + 1) % segs]))
    bm.to_mesh(me); bm.free()
link(rg, C)
rg.location, rg.rotation_euler, rg.scale = pl.location, pl.rotation_euler, (R, R, R)
m3, nt, out = mat("M_Rings")
tc = N(nt, "ShaderNodeTexCoord", (-1100, 0))
ln = N(nt, "ShaderNodeVectorMath", (-900, 0), operation='LENGTH'); L(nt, tc.outputs["Object"], ln.inputs[0])
mr = N(nt, "ShaderNodeMapRange", (-700, 0), in_1=1.24, in_2=2.30, in_3=0.0, in_4=1.0); L(nt, ln.outputs["Value"], mr.inputs[0])
cx = N(nt, "ShaderNodeCombineXYZ", (-500, 0), in_Y=0.5); L(nt, mr.outputs[0], cx.inputs["X"])
rt = N(nt, "ShaderNodeTexImage", (-300, 0)); rt.image = img(f"{TEX}/ring_profile.exr"); rt.extension = 'EXTEND'
rt.interpolation = 'Linear'
L(nt, cx.outputs[0], rt.inputs[0])
rcol = N(nt, "ShaderNodeHueSaturation", (-100, 250), in_Value=0.55, in_Saturation=1.1); L(nt, rt.outputs["Color"], rcol.inputs["Color"])
df = N(nt, "ShaderNodeBsdfDiffuse", (0, 150)); L(nt, rcol.outputs[0], df.inputs["Color"])
tl = N(nt, "ShaderNodeBsdfTranslucent", (0, 0)); L(nt, rt.outputs["Color"], tl.inputs["Color"])
ms = N(nt, "ShaderNodeMixShader", (200, 100), in_0=0.35); L(nt, df.outputs[0], ms.inputs[1]); L(nt, tl.outputs[0], ms.inputs[2])
tr = N(nt, "ShaderNodeBsdfTransparent", (200, -100))
ac = N(nt, "ShaderNodeMath", (250, -250), operation='POWER', in_1=1.6); L(nt, rt.outputs["Alpha"], ac.inputs[0])
ma = N(nt, "ShaderNodeMixShader", (450, 0)); L(nt, ac.outputs[0], ma.inputs[0]); L(nt, tr.outputs[0], ma.inputs[1]); L(nt, ms.outputs[0], ma.inputs[2])
L(nt, ma.outputs[0], out.inputs[0])
m3.surface_render_method = 'BLENDED'
m3.use_transparent_shadow = True
rg.data.materials.clear(); rg.data.materials.append(m3)

compositor(sc, bloom=0.35, threshold=1.5, size=0.7)
sc.frame_start, sc.frame_end = 1, 144
print("home scene ok")
