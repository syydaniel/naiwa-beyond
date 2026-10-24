"""Scene 'Tunnel': inside the wormhole. A long emissive tube of light streaks along +Y. exec inside Blender."""
import bpy, bmesh, math
exec(open("~/Movies/NAIWA_BEYOND/src/b_common.py").read())

w = bpy.data.worlds.get("W_Black") or bpy.data.worlds.new("W_Black")
w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0, 0, 0, 1)
sc = scene("Tunnel", w)
bpy.context.window.scene = sc
C = coll(sc, "TUNNEL_ENV")
for ob in list(C.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

R, LEN = 22.0, 9000.0
bm = bmesh.new()
segs, rings = 96, 120
rows = []
for i in range(rings + 1):
    y = -500 + LEN * i / rings
    # gentle bends so the walls drift across the frame
    cx = 6 * math.sin(i * 0.09); cz = 4 * math.sin(i * 0.07 + 1.0)
    rows.append([bm.verts.new((cx + R * math.cos(2 * math.pi * k / segs), y, cz + R * math.sin(2 * math.pi * k / segs))) for k in range(segs)])
for a, b in zip(rows[:-1], rows[1:]):
    for k in range(segs):
        bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
me = bpy.data.meshes.new("TN_Tube"); bm.to_mesh(me); bm.free()
for p in me.polygons:
    p.use_smooth = True
tube = bpy.data.objects.new("TN_Tube", me); C.objects.link(tube)

m, nt, out = mat("M_Tunnel")
tc = N(nt, "ShaderNodeTexCoord", (-1500, 0))
sep = N(nt, "ShaderNodeSeparateXYZ", (-1300, 0)); L(nt, tc.outputs["Object"], sep.inputs[0])
ang = N(nt, "ShaderNodeMath", (-1100, 100), operation='ARCTAN2'); L(nt, sep.outputs["Z"], ang.inputs[0]); L(nt, sep.outputs["X"], ang.inputs[1])
tv = N(nt, "ShaderNodeValue", (-1300, -300)); tv.name = "TN_Time"; tv.label = "TN_Time"
ca = N(nt, "ShaderNodeMath", (-900, 150), operation='COSINE'); L(nt, ang.outputs[0], ca.inputs[0])
sa = N(nt, "ShaderNodeMath", (-900, 0), operation='SINE'); L(nt, ang.outputs[0], sa.inputs[0])
yy = N(nt, "ShaderNodeMath", (-900, -150), operation='MULTIPLY', in_1=0.004); L(nt, sep.outputs["Y"], yy.inputs[0])
v = N(nt, "ShaderNodeCombineXYZ", (-700, 0)); L(nt, ca.outputs[0], v.inputs["X"]); L(nt, sa.outputs[0], v.inputs["Y"]); L(nt, yy.outputs[0], v.inputs["Z"])
vs = N(nt, "ShaderNodeVectorMath", (-550, 0), operation='MULTIPLY', in_1=(9.0, 9.0, 1.0)); L(nt, v.outputs[0], vs.inputs[0])
nz = N(nt, "ShaderNodeTexNoise", (-350, 0), noise_dimensions='4D', in_Scale=1.0, in_Detail=6.0, in_Roughness=0.5)
L(nt, vs.outputs[0], nz.inputs["Vector"]); L(nt, tv.outputs[0], nz.inputs["W"])
streak = N(nt, "ShaderNodeMapRange", (-150, 0), in_1=0.55, in_2=0.85, in_3=0.0, in_4=1.0); L(nt, nz.outputs["Fac"], streak.inputs[0])
st2 = N(nt, "ShaderNodeMath", (0, 0), operation='POWER', in_1=2.5); L(nt, streak.outputs[0], st2.inputs[0])
# travelling rings of light
yb = N(nt, "ShaderNodeMath", (-350, -300), operation='MULTIPLY', in_1=0.012); L(nt, sep.outputs["Y"], yb.inputs[0])
yb2 = N(nt, "ShaderNodeMath", (-200, -300), operation='SUBTRACT'); L(nt, yb.outputs[0], yb2.inputs[0]); L(nt, tv.outputs[0], yb2.inputs[1])
sn = N(nt, "ShaderNodeMath", (-50, -300), operation='SINE'); L(nt, yb2.outputs[0], sn.inputs[0])
band = N(nt, "ShaderNodeMapRange", (100, -300), in_1=0.93, in_2=1.0, in_3=0.0, in_4=1.0); L(nt, sn.outputs[0], band.inputs[0])
hue = N(nt, "ShaderNodeTexNoise", (-350, -550), in_Scale=0.5); L(nt, vs.outputs[0], hue.inputs["Vector"])
ramp = N(nt, "ShaderNodeValToRGB", (0, -550)); L(nt, hue.outputs["Fac"], ramp.inputs[0])
ramp.color_ramp.elements[0].color = (0.35, 0.55, 1.0, 1); ramp.color_ramp.elements[1].color = (1.0, 0.75, 0.45, 1)
ramp.color_ramp.elements[0].position = 0.4; ramp.color_ramp.elements[1].position = 0.7
tot = N(nt, "ShaderNodeMath", (250, -100), operation='MULTIPLY_ADD', in_1=1.0); L(nt, band.outputs[0], tot.inputs[0]); L(nt, st2.outputs[0], tot.inputs[2])
gain = N(nt, "ShaderNodeValue", (250, -350)); gain.name = "TN_Gain"; gain.label = "TN_Gain"; gain.outputs[0].default_value = 6.0
tg = N(nt, "ShaderNodeMath", (400, -100), operation='MULTIPLY'); L(nt, tot.outputs[0], tg.inputs[0]); L(nt, gain.outputs[0], tg.inputs[1])
em = N(nt, "ShaderNodeEmission", (600, -100)); L(nt, ramp.outputs[0], em.inputs["Color"]); L(nt, tg.outputs[0], em.inputs["Strength"])
L(nt, em.outputs[0], out.inputs[0])
tube.data.materials.append(m); tube.visible_shadow = False

# moving lights that sweep over the ship (sold as light from the walls)
for k in range(3):
    lo = bpy.data.objects.new(f"TN_Light{k}", bpy.data.lights.new(f"TN_Light{k}", 'POINT')); C.objects.link(lo)
    lo.data.energy = 4000.0; lo.data.color = (0.5, 0.7, 1.0) if k != 1 else (1.0, 0.75, 0.45)
    lo.data.shadow_soft_size = 2.0

compositor(sc, bloom=0.5, threshold=1.0, size=0.6)
print("tunnel ok")
