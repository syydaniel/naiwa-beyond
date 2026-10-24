"""The curled mud flakes in the P2 foreground (BR2_FlakesFG/Mid/Boat) in the same photoscan as the pond floor
(mud_cracked_dry_03, 1.5 m tile, object XY = world), warm silt colour, normal 0.45, high roughness; the plate sides stay
dark silt (brown_mud_dry's crumb normal at 1.2 under a low sun, desaturated to grey, reads as crumpled foil). The pond
floor's tint is brought to the same silt colour so plates and floor are one material. Re-runnable."""
import bpy
R_ = "~/Movies/NAIWA_BEYOND"; A = f"{R_}/assets/ph_tex/mud_cracked_dry_03"; TILE = 1.5
SILT = (0.80, 0.75, 0.70, 1)
def img(p, nonc):
    im = bpy.data.images.load(p, check_existing=True)
    if nonc: im.colorspace_settings.name = 'Non-Color'
    return im
m = bpy.data.materials["BR2_Flake"]; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / TILE,) * 3; L(tc.outputs["Object"], mp.inputs["Vector"])
def t(k, nonc):
    x = N.new("ShaderNodeTexImage"); x.image = img(f"{A}/{k}.jpg", nonc); L(mp.outputs[0], x.inputs["Vector"]); return x
d, nr, rg = t("diff", False), t("nor", True), t("rough", True)
geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sep.inputs[0])
top = N.new("ShaderNodeMapRange"); L(sep.outputs[2], top.inputs["Value"]); top.inputs["From Min"].default_value = 0.5; top.inputs["From Max"].default_value = 0.85
tint = N.new("ShaderNodeMix"); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1.0
L(d.outputs["Color"], tint.inputs[6]); tint.inputs[7].default_value = SILT
hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.82; hs.inputs["Value"].default_value = 1.08; L(tint.outputs[2], hs.inputs["Color"])
mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; L(top.outputs[0], mx.inputs[0])
mx.inputs[6].default_value = (0.13, 0.105, 0.08, 1); L(hs.outputs[0], mx.inputs[7]); L(mx.outputs[2], bs.inputs["Base Color"])   # sides / undersides: dark silt
rm = N.new("ShaderNodeMath"); rm.operation = 'MULTIPLY_ADD'; L(rg.outputs["Color"], rm.inputs[0]); rm.inputs[1].default_value = 0.45; rm.inputs[2].default_value = 0.52
L(rm.outputs[0], bs.inputs["Roughness"]); bs.inputs["Specular IOR Level"].default_value = 0.3
nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.45; L(nr.outputs["Color"], nm.inputs["Color"]); L(nm.outputs[0], bs.inputs["Normal"])
# the floor: same silt
pm = bpy.data.materials["PH_PondMud"]; pn = pm.node_tree.nodes
mul = [n for n in pn if n.type == 'MIX' and n.blend_type == 'MULTIPLY' and not n.inputs[7].is_linked and n.inputs[0].default_value == 1.0][0]
mul.inputs[7].default_value = SILT
bsp = next(n for n in pn if n.type == 'BSDF_PRINCIPLED'); lk = bsp.inputs["Base Color"].links[0]
if lk.from_node.type != 'HUE_SAT':
    h2 = pn.new("ShaderNodeHueSaturation"); h2.inputs["Saturation"].default_value = 0.82; h2.inputs["Value"].default_value = 1.08
    pm.node_tree.links.new(lk.from_socket, h2.inputs["Color"]); pm.node_tree.links.new(h2.outputs[0], bsp.inputs["Base Color"])
print("flakes + floor: one scanned silt")
