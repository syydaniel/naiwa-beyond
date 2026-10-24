"""Debug view (not saved): shows the terrain shader masks as flat emission colours. env MASKS=r,g,b (names from b12:
cliff scree moss shore under dry heath near), then runs b90_testviews.py with the same VIEWS/TOD/PCT/SPP/OUTD env."""
import bpy, os
R = "~/Movies/NAIWA_BEYOND"
tm = bpy.data.materials["BAY_TerrainMat"]; nt = tm.node_tree
names = os.environ.get("MASKS", "cliff,scree,dry").split(",")
cc = nt.nodes.new("ShaderNodeCombineColor")
for i, n in enumerate(names[:3]):
    nd = nt.nodes.get(f"MASK_{n}")
    if nd is not None:
        nt.links.new(nd.outputs[0], cc.inputs[i])
em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(cc.outputs[0], em.inputs["Color"])
out = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs["Surface"])
for o in bpy.data.objects:                                          # flat look: no flora, clouds, haze
    if o.name.startswith(("BAY_Flora_", "BAY_Cloud", "BAY_Atmos")):
        o.hide_render = True
exec(open(f"{R}/src/bay/b90_testviews.py").read())
