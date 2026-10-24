"""The last puddle: a drying mud puddle (muddy water core, wet mud ring, ragged edge that
fades into the cracked ground). Re-runnable."""
import bpy
m = bpy.data.materials["DU_PuddleWater"]; nt = m.node_tree; nt.nodes.clear()
N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled")
tc = N.new("ShaderNodeTexCoord")
c = N.new("ShaderNodeVectorMath"); c.operation = 'SUBTRACT'; L(tc.outputs["Generated"], c.inputs[0]); c.inputs[1].default_value = (0.5, 0.5, 0.5)
s2 = N.new("ShaderNodeVectorMath"); s2.operation = 'MULTIPLY'; L(c.outputs[0], s2.inputs[0]); s2.inputs[1].default_value = (2.0, 2.0, 0.0)
r = N.new("ShaderNodeVectorMath"); r.operation = 'LENGTH'; L(s2.outputs[0], r.inputs[0])
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.5; nz.inputs["Detail"].default_value = 6.0; nz.inputs["Roughness"].default_value = 0.6
L(tc.outputs["Generated"], nz.inputs["Vector"])
nzs = N.new("ShaderNodeMath"); nzs.operation = 'MULTIPLY_ADD'; L(nz.outputs["Fac"], nzs.inputs[0]); nzs.inputs[1].default_value = 0.55; nzs.inputs[2].default_value = -0.27
rr = N.new("ShaderNodeMath"); rr.operation = 'ADD'; L(r.outputs[1], rr.inputs[0]); L(nzs.outputs[0], rr.inputs[1])
def ss(lo, hi, a=1.0, b=0.0):
    n = N.new("ShaderNodeMapRange"); n.interpolation_type = 'SMOOTHSTEP'; L(rr.outputs[0], n.inputs["Value"])
    n.inputs["From Min"].default_value = lo; n.inputs["From Max"].default_value = hi; n.inputs["To Min"].default_value = a; n.inputs["To Max"].default_value = b
    return n.outputs[0]
water = ss(0.16, 0.28)            # 1 inside the water
wet = ss(0.36, 0.62)              # 1 inside the wet ring
alpha = ss(0.50, 0.74)            # fades to the dry ground
col = N.new("ShaderNodeMix"); col.data_type = 'RGBA'; L(water, col.inputs[0])
col.inputs[6].default_value = (0.20, 0.145, 0.095, 1); col.inputs[7].default_value = (0.13, 0.10, 0.07, 1)
col2 = N.new("ShaderNodeMix"); col2.data_type = 'RGBA'; L(wet, col2.inputs[0])
col2.inputs[6].default_value = (0.36, 0.28, 0.20, 1); L(col.outputs[2], col2.inputs[7])
L(col2.outputs[2], bs.inputs["Base Color"])
ro = N.new("ShaderNodeMapRange"); L(water, ro.inputs["Value"]); ro.inputs["To Min"].default_value = 0.42; ro.inputs["To Max"].default_value = 0.10
L(ro.outputs[0], bs.inputs["Roughness"])
bs.inputs["IOR"].default_value = 1.33
bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.004
bn = N.new("ShaderNodeTexNoise"); bn.inputs["Scale"].default_value = 60.0; bn.inputs["Detail"].default_value = 3.0
L(tc.outputs["Generated"], bn.inputs["Vector"])
bm = N.new("ShaderNodeMath"); bm.operation = 'MULTIPLY'; L(bn.outputs["Fac"], bm.inputs[0])
inv = N.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L(water, inv.inputs[1])
L(inv.outputs[0], bm.inputs[1]); L(bm.outputs[0], bump.inputs["Height"]); L(bump.outputs[0], bs.inputs["Normal"])
L(alpha, bs.inputs["Alpha"])
L(bs.outputs[0], out.inputs[0])
print("puddle material rebuilt")
