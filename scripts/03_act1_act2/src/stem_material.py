"""Dead lotus stem material. A dried lotus stem is a grey-brown / tan straw tube with fine
lengthwise ridges, darker rotted blotches near the base and the odd pale sun-bleached stretch, matte, rough with tiny
prickles. Object space: the stalk curves stand up their local Z, so noise stretched along Z gives the lengthwise grain."""
import bpy
m = bpy.data.materials["DU_DeadStem"]; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
st = N.new("ShaderNodeMapping"); st.inputs["Scale"].default_value = (90.0, 90.0, 3.0); L(tc.outputs["Object"], st.inputs["Vector"])
grain = N.new("ShaderNodeTexNoise"); grain.inputs["Scale"].default_value = 1.0; grain.inputs["Detail"].default_value = 3.0; L(st.outputs[0], grain.inputs["Vector"])
blot = N.new("ShaderNodeTexNoise"); blot.inputs["Scale"].default_value = 9.0; blot.inputs["Detail"].default_value = 4.0; L(tc.outputs["Object"], blot.inputs["Vector"])
c1 = N.new("ShaderNodeMix"); c1.data_type = 'RGBA'; L(grain.outputs["Fac"], c1.inputs[0])
c1.inputs[6].default_value = (0.055, 0.044, 0.032, 1); c1.inputs[7].default_value = (0.15, 0.115, 0.075, 1)    # dark grey-brown dried stem (pale straw vanishes against the lake bed: the pods look afloat)
low = N.new("ShaderNodeMapRange"); L(sep.outputs["Z"], low.inputs["Value"]); low.inputs["From Min"].default_value = 0.0; low.inputs["From Max"].default_value = 0.12
bm_ = N.new("ShaderNodeMapRange"); L(blot.outputs["Fac"], bm_.inputs["Value"]); bm_.inputs["From Min"].default_value = 0.5; bm_.inputs["From Max"].default_value = 0.66
rot = N.new("ShaderNodeMath"); rot.operation = 'MULTIPLY'; L(bm_.outputs[0], rot.inputs[0]); inv = N.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'
inv.inputs[0].default_value = 1.0; L(low.outputs[0], inv.inputs[1]); mx_ = N.new("ShaderNodeMath"); mx_.operation = 'MAXIMUM'; L(inv.outputs[0], mx_.inputs[0]); mx_.inputs[1].default_value = 0.35
L(mx_.outputs[0], rot.inputs[1])                                                   # rot blotches, most near the mud
c2 = N.new("ShaderNodeMix"); c2.data_type = 'RGBA'; L(rot.outputs[0], c2.inputs[0]); L(c1.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (0.065, 0.05, 0.038, 1)
pale = N.new("ShaderNodeMapRange"); L(blot.outputs["Fac"], pale.inputs["Value"]); pale.inputs["From Min"].default_value = 0.36; pale.inputs["From Max"].default_value = 0.28
pale.inputs["To Max"].default_value = 0.3
c3 = N.new("ShaderNodeMix"); c3.data_type = 'RGBA'; L(pale.outputs[0], c3.inputs[0]); L(c2.outputs[2], c3.inputs[6]); c3.inputs[7].default_value = (0.22, 0.19, 0.15, 1)
L(c3.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.82
bs.inputs["Sheen Weight"].default_value = 0.25; bs.inputs["Sheen Roughness"].default_value = 0.6
pr = N.new("ShaderNodeTexVoronoi"); pr.inputs["Scale"].default_value = 260.0; L(tc.outputs["Object"], pr.inputs["Vector"])
hh = N.new("ShaderNodeMath"); hh.operation = 'MULTIPLY_ADD'; L(grain.outputs["Fac"], hh.inputs[0]); hh.inputs[1].default_value = 0.6; L(pr.outputs["Distance"], hh.inputs[2])
bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.0006; L(hh.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
print("DU_DeadStem: straw stem")

# a little thicker so the stems read at mid distance
for cd in {o.data for o in bpy.data.objects if o.name.startswith("DU_Lotus") and o.type == 'CURVE'}:
    if "bevel0" not in cd: cd["bevel0"] = cd.bevel_depth
    cd.bevel_depth = cd["bevel0"] * 1.3
print("stems darker, x1.3 thicker")
