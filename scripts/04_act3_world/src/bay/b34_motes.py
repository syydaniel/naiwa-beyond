"""Airborne motes (pollen, seed fluff, dust) close to the lens: the cinematic glints that show the air in backlight.
BAY_Motes: GN points in a box that follows BAY_ShotCam (24 x 24 x 5 m, centred 9 m in front), each drifting with a slow
noise wind and rising / sinking a little, tiny (1.5-4 mm) translucent specks with strong forward scattering look: they
glint only against the sun and vanish in front light, like the real thing. Fixed count: 2200 points.
Re-runnable."""
import bpy, bmesh, math, os
sc = bpy.data.scenes["BAY"]
FL = bpy.data.collections["BAY_FLORA"]
for o in [o for o in bpy.data.objects if o.name in ("BAY_Motes", "BAY_MoteSpeck")]:
    bpy.data.objects.remove(o, do_unlink=True)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0012); me = bpy.data.meshes.new("BAY_MoteSpeck"); bm.to_mesh(me); bm.free()
speck = bpy.data.objects.new("BAY_MoteSpeck", me); bpy.data.collections["BAY_FLORA_SRC"].objects.link(speck)
m = bpy.data.materials.get("BAY_MoteMat") or bpy.data.materials.new("BAY_MoteMat"); m.use_nodes = True
nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
tr = N.new("ShaderNodeBsdfTranslucent"); tr.inputs["Color"].default_value = (1.0, 0.97, 0.9, 1)
ts = N.new("ShaderNodeBsdfTransparent")
mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.65; L(ts.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
out = N.new("ShaderNodeOutputMaterial"); L(mx.outputs[0], out.inputs["Surface"]); me.materials.append(m)
ng = bpy.data.node_groups.get("BAY_GN_Motes")
if ng:
    bpy.data.node_groups.remove(ng)
ng = bpy.data.node_groups.new("BAY_GN_Motes", 'GeometryNodeTree')
ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
G, LL = ng.nodes, ng.links.new
go = G.new("NodeGroupOutput"); G.new("NodeGroupInput")
ci = G.new("GeometryNodeObjectInfo"); ci.inputs["Object"].default_value = bpy.data.objects["BAY_ShotCam"]; ci.transform_space = 'ORIGINAL'
fwd = G.new("FunctionNodeRotateVector"); fwd.inputs["Vector"].default_value = (0, 0, -1); LL(ci.outputs["Rotation"], fwd.inputs["Rotation"])
cen = G.new("ShaderNodeVectorMath"); cen.operation = 'MULTIPLY_ADD'; LL(fwd.outputs[0], cen.inputs[0]); cen.inputs[1].default_value = (9, 9, 9); LL(ci.outputs["Location"], cen.inputs[2])
pts = G.new("GeometryNodePoints"); pts.inputs["Count"].default_value = 2200
idx = G.new("GeometryNodeInputIndex"); tm = G.new("GeometryNodeInputSceneTime")
rv = G.new("FunctionNodeRandomValue"); rv.data_type = 'FLOAT_VECTOR'; rv.inputs["Min"].default_value = (-12, -12, -2.5); rv.inputs["Max"].default_value = (12, 12, 2.5)
LL(idx.outputs[0], rv.inputs["ID"]); rv.inputs["Seed"].default_value = 21
drift = G.new("ShaderNodeVectorMath"); drift.operation = 'SCALE'; drift.inputs[0].default_value = (0.35, 0.2, 0.04); LL(tm.outputs["Seconds"], drift.inputs["Scale"])
p0 = G.new("ShaderNodeVectorMath"); p0.operation = 'ADD'; LL(rv.outputs[0], p0.inputs[0]); LL(drift.outputs[0], p0.inputs[1])
wr = G.new("ShaderNodeVectorMath"); wr.operation = 'WRAP'; LL(p0.outputs[0], wr.inputs[0]); wr.inputs[1].default_value = (12, 12, 2.5); wr.inputs[2].default_value = (-12, -12, -2.5)
nz = G.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'; nz.inputs["Scale"].default_value = 0.25; LL(wr.outputs[0], nz.inputs["Vector"])
tw = G.new("ShaderNodeMath"); tw.operation = 'MULTIPLY'; LL(tm.outputs["Seconds"], tw.inputs[0]); tw.inputs[1].default_value = 0.1; LL(tw.outputs[0], nz.inputs["W"])
wob = G.new("ShaderNodeVectorMath"); wob.operation = 'SUBTRACT'; LL(nz.outputs["Color"], wob.inputs[0]); wob.inputs[1].default_value = (0.5, 0.5, 0.5)
wsc = G.new("ShaderNodeVectorMath"); wsc.operation = 'SCALE'; LL(wob.outputs[0], wsc.inputs[0]); wsc.inputs["Scale"].default_value = 1.6
pp = G.new("ShaderNodeVectorMath"); pp.operation = 'ADD'; LL(wr.outputs[0], pp.inputs[0]); LL(wsc.outputs[0], pp.inputs[1])
pw = G.new("ShaderNodeVectorMath"); pw.operation = 'ADD'; LL(pp.outputs[0], pw.inputs[0]); LL(cen.outputs[0], pw.inputs[1])
sp = G.new("GeometryNodeSetPosition"); LL(pts.outputs[0], sp.inputs["Geometry"]); LL(pw.outputs[0], sp.inputs["Position"])
si = G.new("GeometryNodeObjectInfo"); si.inputs["Object"].default_value = speck; si.inputs["As Instance"].default_value = True
rs = G.new("FunctionNodeRandomValue"); rs.data_type = 'FLOAT'; rs.inputs["Min"].default_value = 1.2; rs.inputs["Max"].default_value = 3.2; LL(idx.outputs[0], rs.inputs["ID"])
ii = G.new("GeometryNodeInstanceOnPoints"); LL(sp.outputs[0], ii.inputs["Points"]); LL(si.outputs["Geometry"], ii.inputs["Instance"]); LL(rs.outputs[0], ii.inputs["Scale"])
LL(ii.outputs[0], go.inputs[0])
cm = bpy.data.meshes.get("BAY_FloraCarrier") or bpy.data.meshes.new("BAY_FloraCarrier")
o = bpy.data.objects.new("BAY_Motes", cm); FL.objects.link(o); o.modifiers.new("motes", 'NODES').node_group = ng
o.visible_shadow = False
print("motes ready")
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
