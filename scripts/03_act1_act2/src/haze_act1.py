"""Compositor cleanup: removes the mist-pass haze (a mist pass gives bright outlines on anti-aliased edges, and an EEVEE
crash coincides with the extra pass). The ground shader handles distance haze; the WALL-E air (glow, halation, grain,
flares) is done in Resolve."""
import bpy
sc = bpy.data.scenes["Dust"]
w = bpy.data.worlds["W_Dust"]
if w.node_tree.nodes.get("HAZE"):
    w.node_tree.nodes.remove(w.node_tree.nodes["HAZE"])
for vl in sc.view_layers:
    vl.use_pass_mist = False
ct = sc.compositing_node_group; N = ct.nodes
for nm in ("HZ_low", "HZ_cut", "HZ_fac", "HZ_mix", "HZ_col"):
    if N.get(nm):
        N.remove(N[nm])
rl = next(n for n in N if n.type == 'R_LAYERS'); gl = next(n for n in N if n.type == 'GLARE')
gin = next(s for s in gl.inputs if s.name == "Image")
if not gin.is_linked:
    ct.links.new(rl.outputs["Image"], gin)
print("compositor clean:", [(l.from_node.name, l.to_node.name) for l in ct.links])
