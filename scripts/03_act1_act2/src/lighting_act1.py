"""Act 1 light toward the GPT reference plates: stronger low sun (rims, crisp shadows), less flat ambient,
glinting cracked mud (roughness variation + mica sparkles). Re-runnable."""
import bpy, math
sun = bpy.data.objects["DU_Sun"]; sun.data.energy = 4.5; sun.data.angle = math.radians(2.5); sun.data.color = (1.0, 0.76, 0.50)
w = bpy.data.worlds["W_Dust"]; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Strength"].default_value = 0.38
m = bpy.data.materials["DU_Mud"]; nt = m.node_tree; N, L = nt.nodes, nt.links.new
bs = next(n for n in N if n.type == "BSDF_PRINCIPLED")
for nm in ("GL_vor", "GL_thr", "GL_rough", "GL_noise", "GL_rmix"):
    if N.get(nm):
        N.remove(N[nm])
geo = next(n for n in N if n.type == "NEW_GEOMETRY")
# broad roughness variation (dry crust vs polished flats)
nz = N.new("ShaderNodeTexNoise"); nz.name = "GL_noise"; nz.inputs["Scale"].default_value = 0.9; nz.inputs["Detail"].default_value = 4.0
L(geo.outputs["Position"], nz.inputs["Vector"])
rr = N.new("ShaderNodeMapRange"); rr.name = "GL_rough"; L(nz.outputs["Fac"], rr.inputs["Value"])
rr.inputs["From Min"].default_value = 0.35; rr.inputs["From Max"].default_value = 0.7; rr.inputs["To Min"].default_value = 0.74; rr.inputs["To Max"].default_value = 0.96
# mica sparkles: tiny random cells become glossy
vo = N.new("ShaderNodeTexVoronoi"); vo.name = "GL_vor"; vo.inputs["Scale"].default_value = 260.0
L(geo.outputs["Position"], vo.inputs["Vector"])
sep = N.new("ShaderNodeSeparateColor"); L(vo.outputs["Color"], sep.inputs[0])
th = N.new("ShaderNodeMath"); th.name = "GL_thr"; th.operation = 'GREATER_THAN'; th.inputs[1].default_value = 0.968; L(sep.outputs[0], th.inputs[0])
mx = N.new("ShaderNodeMix"); mx.name = "GL_rmix"; mx.data_type = 'FLOAT'; L(th.outputs[0], mx.inputs[0]); L(rr.outputs[0], mx.inputs[2]); mx.inputs[3].default_value = 0.30
L(mx.outputs[0], bs.inputs["Roughness"])
bs.inputs["Specular IOR Level"].default_value = 0.6
print("act 1 light: sun", sun.data.energy, "ambient", bg.inputs["Strength"].default_value)
