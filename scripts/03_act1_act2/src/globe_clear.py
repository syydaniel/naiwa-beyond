"""The Act 2 globe in close-ups: two stacked refractive surfaces (glass + water) turn milky white in EEVEE, so the glass
becomes a 'clear' shader: tinted transparency plus a Fresnel-weighted sharp reflection (the crack layer, CRK_*, stays on
top of the glass), and the water stays the one refractive layer. Re-runnable."""
import bpy
def clear(mat_name, tint, ior, rough, normal_from=None):
    m = bpy.data.materials[mat_name]; nt = m.node_tree; N, L = nt.nodes, nt.links.new
    for n in [n for n in N if n.name.startswith("CLR_")]: N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    tr = N.new("ShaderNodeBsdfTransparent"); tr.name = "CLR_tr"; tr.inputs[0].default_value = tint
    gy = N.new("ShaderNodeBsdfGlossy"); gy.name = "CLR_gy"; gy.inputs["Roughness"].default_value = rough
    fr = N.new("ShaderNodeFresnel"); fr.name = "CLR_fr"; fr.inputs["IOR"].default_value = ior
    lw = N.new("ShaderNodeLayerWeight"); lw.name = "CLR_lw"; lw.inputs["Blend"].default_value = 0.25
    rim = N.new("ShaderNodeMath"); rim.name = "CLR_rim"; rim.operation = 'MULTIPLY_ADD'; L(lw.outputs["Fresnel"], rim.inputs[0]); rim.inputs[1].default_value = 0.85; rim.inputs[2].default_value = 0.07
    mx = N.new("ShaderNodeMixShader"); mx.name = "CLR_mix"; L(rim.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gy.outputs[0], mx.inputs[2])
    crk = N.get("CRK_mix")
    if crk:
        L(mx.outputs[0], crk.inputs[1])
        bump = N.get("CRK_bump")
        if bump: L(bump.outputs[0], gy.inputs["Normal"]); L(bump.outputs[0], fr.inputs["Normal"])
    else:
        L(mx.outputs[0], out.inputs["Surface"])
    m.surface_render_method = 'BLENDED'; m.use_transparent_shadow = True
clear("GL_Glass_A2", (0.96, 0.98, 1.0, 1), 1.5, 0.01)
# the water stays a real refractive volume (one refractive layer is fine): it bends the cabin behind it
wm = bpy.data.materials["GL_Water_A2"]; wn = wm.node_tree
for n in [n for n in wn.nodes if n.name.startswith("CLR_")]: wn.nodes.remove(n)
wb = next(n for n in wn.nodes if n.type == 'BSDF_PRINCIPLED'); wo = next(n for n in wn.nodes if n.type == 'OUTPUT_MATERIAL')
wn.links.new(wb.outputs[0], wo.inputs["Surface"])
wb.inputs["Base Color"].default_value = (0.86, 0.95, 1.0, 1); wb.inputs["Roughness"].default_value = 0.0; wb.inputs["Transmission Weight"].default_value = 1.0
wb.inputs["IOR"].default_value = 1.333; wm.surface_render_method = 'DITHERED'; wm.use_raytrace_refraction = True; wm.thickness_mode = 'SPHERE'
print("globe clear")
