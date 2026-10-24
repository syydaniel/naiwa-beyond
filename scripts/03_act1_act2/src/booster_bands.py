"""Paints the booster's two black bands into the booster's own material (LA_WhiteBooster = LA_White + bands by
object Z: 8.0-9.6, 19.0-20.6, slightly soft edges) and hides the separate band cylinders (LA_Band, LA_Band.001): only
1 cm outside the booster skin, they z-fight at 270 m with a 5 mm camera near clip. Re-runnable."""
import bpy
src = bpy.data.materials["LA_White"]
m = bpy.data.materials.get("LA_WhiteBooster")
if m: bpy.data.materials.remove(m)
m = src.copy(); m.name = "LA_WhiteBooster"; nt = m.node_tree; N, L = nt.nodes, nt.links.new
bs = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); lk = bs.inputs["Base Color"].links[0]
tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
band = None
for z0, z1 in ((8.0, 9.6), (19.0, 20.6)):
    a = N.new("ShaderNodeMapRange"); a.interpolation_type = 'SMOOTHSTEP'; L(sp.outputs["Z"], a.inputs["Value"]); a.inputs["From Min"].default_value = z0 - 0.02; a.inputs["From Max"].default_value = z0 + 0.02
    b = N.new("ShaderNodeMapRange"); b.interpolation_type = 'SMOOTHSTEP'; L(sp.outputs["Z"], b.inputs["Value"]); b.inputs["From Min"].default_value = z1 + 0.02; b.inputs["From Max"].default_value = z1 - 0.02
    mn = N.new("ShaderNodeMath"); mn.operation = 'MINIMUM'; L(a.outputs[0], mn.inputs[0]); L(b.outputs[0], mn.inputs[1])
    if band is None: band = mn
    else:
        mx = N.new("ShaderNodeMath"); mx.operation = 'MAXIMUM'; L(band.outputs[0], mx.inputs[0]); L(mn.outputs[0], mx.inputs[1]); band = mx
mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'; L(band.outputs[0], mix.inputs[0]); L(lk.from_socket, mix.inputs[6]); mix.inputs[7].default_value = (0.025, 0.025, 0.027, 1)
L(mix.outputs[2], bs.inputs["Base Color"])
rr = N.new("ShaderNodeMix"); rr.data_type = 'FLOAT'; L(band.outputs[0], rr.inputs[0])
if bs.inputs["Roughness"].is_linked: L(bs.inputs["Roughness"].links[0].from_socket, rr.inputs[2])
else: rr.inputs[2].default_value = bs.inputs["Roughness"].default_value
rr.inputs[3].default_value = 0.55; L(rr.outputs[0], bs.inputs["Roughness"])
bo = bpy.data.objects["LA_Booster"]; bo.data.materials.clear(); bo.data.materials.append(m)
for n in ("LA_Band", "LA_Band.001"):
    o = bpy.data.objects[n]; o.hide_render = True; o.hide_viewport = True
print("booster bands painted; band cylinders hidden")
