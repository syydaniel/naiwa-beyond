"""The B-roll pond floor in a real scan: Poly Haven mud_cracked_dry_03 (photoscan, 1.5 m tile): colour / roughness /
normal in the shader (flat-projected in object XY), and the same scan's height map displacing the floor geometry (GN:
subdivided to ~2.5 cm, sampled at the very same coordinates, so every crack in the colour is a real crack in the
surface), plus the existing broad warp of the plates kept low. (Painted crack maps over a shallow displacement read as
crumpled foil from the 6 cm high P2 camera.) Re-runnable."""
import bpy
R_ = "~/Movies/NAIWA_BEYOND"; A = f"{R_}/assets/ph_tex/mud_cracked_dry_03"; TILE = 1.5; DEPTH = 0.022
def img(p, nonc):
    im = bpy.data.images.load(p, check_existing=True)
    if nonc: im.colorspace_settings.name = 'Non-Color'
    return im
o = bpy.data.objects["BR_PondBed"]
m = bpy.data.materials.get("PH_PondMud") or bpy.data.materials.new("PH_PondMud"); m.use_nodes = True
nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / TILE, 1 / TILE, 1 / TILE)
L(tc.outputs["Object"], mp.inputs["Vector"])
def t(k, nonc):
    x = N.new("ShaderNodeTexImage"); x.image = img(f"{A}/{k}.jpg", nonc); x.extension = 'REPEAT'; L(mp.outputs[0], x.inputs["Vector"]); return x
d, nr, rg = t("diff", False), t("nor", True), t("rough", True)
# large-scale variation so the 1.5 m tile never repeats visibly: a second, rotated, larger sampling of the colour + soft noise
mp2 = N.new("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (1 / 4.1, 1 / 4.1, 1); mp2.inputs["Rotation"].default_value = (0, 0, 0.9)
L(tc.outputs["Object"], mp2.inputs["Vector"]); d2 = N.new("ShaderNodeTexImage"); d2.image = d.image; L(mp2.outputs[0], d2.inputs["Vector"])
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 3.0; L(tc.outputs["Object"], nz.inputs["Vector"])
mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs[0].default_value = 0.35; L(d.outputs["Color"], mx.inputs[6]); L(d2.outputs["Color"], mx.inputs[7])
var = N.new("ShaderNodeMix"); var.data_type = 'RGBA'; var.blend_type = 'MULTIPLY'; L(nz.outputs["Fac"], var.inputs[0])
L(mx.outputs[2], var.inputs[6]); var.inputs[7].default_value = (0.78, 0.72, 0.66, 1)
tint = N.new("ShaderNodeMix"); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1.0
L(var.outputs[2], tint.inputs[6]); tint.inputs[7].default_value = (0.86, 0.80, 0.74, 1)          # toward the basin's dusty brown
L(tint.outputs[2], bs.inputs["Base Color"])
rm = N.new("ShaderNodeMath"); rm.operation = 'MULTIPLY_ADD'; L(rg.outputs["Color"], rm.inputs[0]); rm.inputs[1].default_value = 0.6; rm.inputs[2].default_value = 0.4
L(rm.outputs[0], bs.inputs["Roughness"]); bs.inputs["Specular IOR Level"].default_value = 0.35
nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.7; L(nr.outputs["Color"], nm.inputs["Color"]); L(nm.outputs[0], bs.inputs["Normal"])
o.data.materials.clear(); o.data.materials.append(m)
# geometry: the scan's height
dm = o.modifiers.get("cracks")
if dm: dm.strength = 0.012                                             # the existing plate warp, kept as a low broad undulation
g = bpy.data.node_groups.get("BR_PondMudDisp") or bpy.data.node_groups.new("BR_PondMudDisp", 'GeometryNodeTree')
g.nodes.clear()
if not g.interface.items_tree:
    g.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
G, GL = g.nodes, g.links.new
gi = G.new("NodeGroupInput"); go = G.new("NodeGroupOutput")
sd = G.new("GeometryNodeSubdivideMesh"); sd.inputs["Level"].default_value = 2; GL(gi.outputs[0], sd.inputs["Mesh"])
pos = G.new("GeometryNodeInputPosition"); sc = G.new("ShaderNodeVectorMath"); sc.operation = 'SCALE'; sc.inputs["Scale"].default_value = 1 / TILE; GL(pos.outputs[0], sc.inputs[0])
it = G.new("GeometryNodeImageTexture"); it.inputs["Image"].default_value = img(f"{A}/disp.jpg", True); it.interpolation = 'Linear'; it.extension = 'REPEAT'
GL(sc.outputs[0], it.inputs["Vector"])
sub = G.new("ShaderNodeMath"); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = 0.5
sep = G.new("ShaderNodeSeparateColor") if False else G.new("FunctionNodeSeparateColor"); GL(it.outputs["Color"], sep.inputs[0]); GL(sep.outputs[0], sub.inputs[0])
nrm = G.new("GeometryNodeInputNormal"); off = G.new("ShaderNodeVectorMath"); off.operation = 'SCALE'; GL(nrm.outputs[0], off.inputs[0])
mul = G.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = DEPTH; GL(sub.outputs[0], mul.inputs[0]); GL(mul.outputs[0], off.inputs["Scale"])
spn = G.new("GeometryNodeSetPosition"); GL(sd.outputs[0], spn.inputs["Geometry"]); GL(off.outputs[0], spn.inputs["Offset"])
ssm = G.new("GeometryNodeSetShadeSmooth"); GL(spn.outputs[0], ssm.inputs["Geometry"]); GL(ssm.outputs[0], go.inputs[0])
gm = o.modifiers.get("scan_disp") or o.modifiers.new("scan_disp", 'NODES'); gm.node_group = g
print("pond floor: PH mud_cracked_dry_03, scan displacement", DEPTH, "m; verts", len(o.data.vertices), "x16")
