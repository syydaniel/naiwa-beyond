"""Withered lotus leaves (DU_Leaf*), dried and papery: the GPT lotus leaf (121 top / 122 underside) turned to burnt
tan-brown, dark mould spots, sun-bleached rims, a little light through it, the leaf outline + torn edges as alpha; 60 %
of the leaves are flipped from domes into curled-up cups (showing the radiating veins), all get a fine crumple.
Re-runnable (the flip is stored as a property)."""
import bpy, random
R_ = "~/Movies/NAIWA_BEYOND"; T10 = f"{R_}/tex/gpt10"
rnd = random.Random(12)
m = bpy.data.materials.get("DU_DryLeaf2") or bpy.data.materials.new("DU_DryLeaf2"); m.use_nodes = True
nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled")
uv = N.new("ShaderNodeUVMap")
def img(p, nonc=False):
    im = bpy.data.images.load(p, check_existing=True)
    if nonc: im.colorspace_settings.name = 'Non-Color'
    return im
top = N.new("ShaderNodeTexImage"); top.image = img(f"{T10}/121_leaf_top_rgba.png"); top.extension = 'CLIP'; L(uv.outputs[0], top.inputs[0])
bot = N.new("ShaderNodeTexImage"); bot.image = img(f"{T10}/122_leaf_back_rgba.png"); bot.extension = 'CLIP'; L(uv.outputs[0], bot.inputs[0])
geo = N.new("ShaderNodeNewGeometry")
mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; L(geo.outputs["Backfacing"], mx.inputs[0]); L(top.outputs["Color"], mx.inputs[6]); L(bot.outputs["Color"], mx.inputs[7])
bw = N.new("ShaderNodeRGBToBW"); L(mx.outputs[2], bw.inputs[0])                       # vein / texture detail as a value
ramp = N.new("ShaderNodeValToRGB"); L(bw.outputs[0], ramp.inputs[0]); el = ramp.color_ramp.elements
el[0].position = 0.05; el[0].color = (0.10, 0.06, 0.03, 1); el[1].position = 0.55; el[1].color = (0.42, 0.30, 0.17, 1)
e2 = el.new(0.8); e2.color = (0.62, 0.50, 0.34, 1)                                     # dried tan, light veins
tc = N.new("ShaderNodeTexCoord")
spots = N.new("ShaderNodeTexNoise"); spots.inputs["Scale"].default_value = 9.0; spots.inputs["Detail"].default_value = 6.0; L(tc.outputs["Object"], spots.inputs["Vector"])
sp = N.new("ShaderNodeMapRange"); L(spots.outputs["Fac"], sp.inputs["Value"]); sp.inputs["From Min"].default_value = 0.55; sp.inputs["From Max"].default_value = 0.7
mould = N.new("ShaderNodeMix"); mould.data_type = 'RGBA'; mould.blend_type = 'MULTIPLY'; L(sp.outputs["Result"], mould.inputs[0])
L(ramp.outputs["Color"], mould.inputs[6]); mould.inputs[7].default_value = (0.35, 0.3, 0.26, 1)
sepuv = N.new("ShaderNodeSeparateXYZ"); L(uv.outputs[0], sepuv.inputs[0])
cx = N.new("ShaderNodeMath"); cx.operation = 'SUBTRACT'; L(sepuv.outputs["X"], cx.inputs[0]); cx.inputs[1].default_value = 0.5
cy = N.new("ShaderNodeMath"); cy.operation = 'SUBTRACT'; L(sepuv.outputs["Y"], cy.inputs[0]); cy.inputs[1].default_value = 0.5
rr = N.new("ShaderNodeVectorMath"); rr.operation = 'LENGTH'; cv = N.new("ShaderNodeCombineXYZ"); L(cx.outputs[0], cv.inputs[0]); L(cy.outputs[0], cv.inputs[1]); L(cv.outputs[0], rr.inputs[0])
rim = N.new("ShaderNodeMapRange"); L(rr.outputs["Value"], rim.inputs["Value"]); rim.inputs["From Min"].default_value = 0.36; rim.inputs["From Max"].default_value = 0.49
bleach = N.new("ShaderNodeMix"); bleach.data_type = 'RGBA'; L(rim.outputs["Result"], bleach.inputs[0]); L(mould.outputs[2], bleach.inputs[6]); bleach.inputs[7].default_value = (0.66, 0.58, 0.45, 1)
L(bleach.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.78
bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4; bp.inputs["Distance"].default_value = 0.002; L(bw.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
tl = N.new("ShaderNodeBsdfTranslucent"); L(bleach.outputs[2], tl.inputs["Color"])
ms = N.new("ShaderNodeMixShader"); ms.inputs[0].default_value = 0.12; L(bs.outputs[0], ms.inputs[1]); L(tl.outputs[0], ms.inputs[2])
tear = N.new("ShaderNodeTexNoise"); tear.inputs["Scale"].default_value = 14.0; tear.inputs["Detail"].default_value = 4.0; L(uv.outputs[0], tear.inputs["Vector"])
tm = N.new("ShaderNodeMath"); tm.operation = 'MULTIPLY_ADD'; L(rim.outputs["Result"], tm.inputs[0]); tm.inputs[1].default_value = -0.75; L(tear.outputs["Fac"], tm.inputs[2])
keep = N.new("ShaderNodeMath"); keep.operation = 'GREATER_THAN'; L(tm.outputs[0], keep.inputs[0]); keep.inputs[1].default_value = 0.08
alpha = N.new("ShaderNodeMath"); alpha.operation = 'MULTIPLY'; L(top.outputs["Alpha"], alpha.inputs[0]); L(keep.outputs[0], alpha.inputs[1])
a2 = N.new("ShaderNodeMath"); a2.operation = 'GREATER_THAN'; L(alpha.outputs[0], a2.inputs[0]); a2.inputs[1].default_value = 0.5
tr = N.new("ShaderNodeBsdfTransparent"); ma = N.new("ShaderNodeMixShader"); L(a2.outputs[0], ma.inputs[0]); L(tr.outputs[0], ma.inputs[1]); L(ms.outputs[0], ma.inputs[2])
L(ma.outputs[0], out.inputs[0]); m.surface_render_method = 'DITHERED'
tx = bpy.data.textures.get("DU_LeafCrumple") or bpy.data.textures.new("DU_LeafCrumple", 'CLOUDS'); tx.noise_scale = 0.06; tx.noise_depth = 3
n_flip = 0
for o in [o for o in bpy.data.objects if o.name.startswith("DU_Leaf") and o.type == 'MESH']:
    o.data.materials.clear(); o.data.materials.append(m)
    if "dry_flip" not in o:
        r = random.Random(hash(o.name) & 0xffff).random()
        o["dry_flip"] = 1 if r < 0.6 else 0
        if o["dry_flip"]:
            zs = [v.co.z for v in o.data.vertices]; zc = zs[0]
            h = zc - min(zs)
            for v in o.data.vertices: v.co.z = zc - (v.co.z - zc) * 0.85 + 0.002          # the dome becomes a curled-up cup
            o.data.update(); o.location.z -= h * 0.85 * o.scale.z; n_flip += 1             # so its middle rests on the mud
    if not o.modifiers.get("crumple"):
        d = o.modifiers.new("crumple", 'DISPLACE'); d.texture = tx; d.strength = 0.012; d.mid_level = 0.5
print("dry leaves:", n_flip, "flipped to cups")
