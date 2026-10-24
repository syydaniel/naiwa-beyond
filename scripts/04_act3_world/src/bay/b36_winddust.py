"""Wind-blown sand and dust: fine grains skimming the ground near the lens, streaming up-valley with
the wind in gusts. BAY_WindDust: GN points in a 40 x 40 m box that follows BAY_ShotCam (centred 16 m ahead), each grain
0-0.7 m above the real ground (raycast to the terrain, denser near the ground), travelling along the wind at 2-5 m/s with
gusty speed changes and small lift / drop, wrapped inside the box (endless, scene time). Grains are tiny stretched
specks aligned with the wind (reads like motion-blurred sand), tan-grey, translucent: they show against the light.
Fixed count: 9000 grains (hide BAY_WindDust in shots without blowing dust, e.g. at night or in rain). Re-runnable."""
import bpy, bmesh, math, os
sc = bpy.data.scenes["BAY"]
FL = bpy.data.collections["BAY_FLORA"]
WIND_DIR = 70.0
for o in [o for o in bpy.data.objects if o.name in ("BAY_WindDust", "BAY_DustGrain")]:
    bpy.data.objects.remove(o, do_unlink=True)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.001)
bmesh.ops.scale(bm, vec=(5.0, 1.0, 1.0), verts=bm.verts)                 # stretched along local X (the wind direction)
me = bpy.data.meshes.new("BAY_DustGrain"); bm.to_mesh(me); bm.free()
grain = bpy.data.objects.new("BAY_DustGrain", me); bpy.data.collections["BAY_FLORA_SRC"].objects.link(grain)
m = bpy.data.materials.get("BAY_DustMat") or bpy.data.materials.new("BAY_DustMat")
nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
tr = N.new("ShaderNodeBsdfTranslucent"); tr.inputs["Color"].default_value = (0.82, 0.74, 0.60, 1)
df = N.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (0.55, 0.50, 0.42, 1)
mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.5; L(df.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
ts = N.new("ShaderNodeBsdfTransparent"); m2 = N.new("ShaderNodeMixShader"); m2.inputs[0].default_value = 0.6
L(ts.outputs[0], m2.inputs[1]); L(mx.outputs[0], m2.inputs[2])
out = N.new("ShaderNodeOutputMaterial"); L(m2.outputs[0], out.inputs["Surface"]); me.materials.append(m)
ng = bpy.data.node_groups.get("BAY_GN_WindDust")
if ng:
    bpy.data.node_groups.remove(ng)
ng = bpy.data.node_groups.new("BAY_GN_WindDust", 'GeometryNodeTree')
ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
G, LL = ng.nodes, ng.links.new
go = G.new("NodeGroupOutput"); G.new("NodeGroupInput")


def fm(op, a, b=None):
    n = G.new("ShaderNodeMath"); n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else LL(x, n.inputs[i]))
    return n.outputs[0]


ci = G.new("GeometryNodeObjectInfo"); ci.inputs["Object"].default_value = bpy.data.objects["BAY_ShotCam"]; ci.transform_space = 'ORIGINAL'
fwd = G.new("FunctionNodeRotateVector"); fwd.inputs["Vector"].default_value = (0, 0, -1); LL(ci.outputs["Rotation"], fwd.inputs["Rotation"])
flat = G.new("ShaderNodeVectorMath"); flat.operation = 'MULTIPLY'; LL(fwd.outputs[0], flat.inputs[0]); flat.inputs[1].default_value = (16, 16, 0)
cen = G.new("ShaderNodeVectorMath"); cen.operation = 'ADD'; LL(flat.outputs[0], cen.inputs[0]); LL(ci.outputs["Location"], cen.inputs[1])
cs = G.new("ShaderNodeSeparateXYZ"); LL(cen.outputs[0], cs.inputs[0])
pts = G.new("GeometryNodePoints"); pts.inputs["Count"].default_value = 9000
idx = G.new("GeometryNodeInputIndex"); tm = G.new("GeometryNodeInputSceneTime")
rv = G.new("FunctionNodeRandomValue"); rv.data_type = 'FLOAT_VECTOR'; rv.inputs["Min"].default_value = (0, 0, 0); rv.inputs["Max"].default_value = (1, 1, 1)
LL(idx.outputs[0], rv.inputs["ID"]); rv.inputs["Seed"].default_value = 31
rs = G.new("ShaderNodeSeparateXYZ"); LL(rv.outputs[0], rs.inputs[0])
wd = math.radians(WIND_DIR); wx, wy = math.sin(wd), math.cos(wd)
gust = fm('ADD', 1.0, fm('MULTIPLY', 0.45, fm('SINE', fm('ADD', fm('MULTIPLY', tm.outputs["Seconds"], 0.9), fm('MULTIPLY', rs.outputs["X"], 2.0)))))
spd = fm('MULTIPLY', fm('ADD', 2.0, fm('MULTIPLY', rs.outputs["Y"], 3.0)), gust)
dist = fm('MULTIPLY', spd, tm.outputs["Seconds"])
# box coordinates: along-wind a in [-20, 20) wrapped, across b in [-20, 20)
a0 = fm('SUBTRACT', fm('MULTIPLY', rs.outputs["X"], 40.0), 20.0); b0 = fm('SUBTRACT', fm('MULTIPLY', rs.outputs["Z"], 40.0), 20.0)
aw = G.new("ShaderNodeMath"); aw.operation = 'WRAP'; LL(fm('ADD', a0, dist), aw.inputs[0]); aw.inputs[1].default_value = 20.0; aw.inputs[2].default_value = -20.0
x = fm('ADD', cs.outputs["X"], fm('ADD', fm('MULTIPLY', aw.outputs[0], wx), fm('MULTIPLY', b0, wy)))
y = fm('ADD', cs.outputs["Y"], fm('SUBTRACT', fm('MULTIPLY', aw.outputs[0], wy), fm('MULTIPLY', b0, wx)))
src = G.new("ShaderNodeCombineXYZ"); LL(x, src.inputs["X"]); LL(y, src.inputs["Y"]); src.inputs["Z"].default_value = 2000.0
ti = G.new("GeometryNodeObjectInfo"); ti.inputs["Object"].default_value = bpy.data.objects["BAY_Terrain"]; ti.transform_space = 'ORIGINAL'
rc = G.new("GeometryNodeRaycast"); LL(ti.outputs["Geometry"], rc.inputs["Target Geometry"]); LL(src.outputs[0], rc.inputs["Source Position"])
rc.inputs["Ray Direction"].default_value = (0, 0, -1); rc.inputs["Ray Length"].default_value = 5000.0
gz = G.new("ShaderNodeSeparateXYZ"); LL(rc.outputs["Hit Position"], gz.inputs[0])
hgt = fm('MULTIPLY', fm('POWER', rs.outputs["Y"], 3.0), 0.7)                                       # most grains skim low
bob = fm('MULTIPLY', 0.08, fm('SINE', fm('ADD', fm('MULTIPLY', tm.outputs["Seconds"], 7.0), fm('MULTIPLY', rs.outputs["Z"], 40.0))))
pz = fm('ADD', fm('ADD', gz.outputs["Z"], 0.02), fm('ADD', hgt, bob))
pos = G.new("ShaderNodeCombineXYZ"); LL(x, pos.inputs["X"]); LL(y, pos.inputs["Y"]); LL(pz, pos.inputs["Z"])
setp = G.new("GeometryNodeSetPosition"); LL(pts.outputs[0], setp.inputs["Geometry"]); LL(pos.outputs[0], setp.inputs["Position"])
gi = G.new("GeometryNodeObjectInfo"); gi.inputs["Object"].default_value = grain; gi.inputs["As Instance"].default_value = True
rot = G.new("ShaderNodeCombineXYZ"); rot.inputs["Z"].default_value = math.atan2(wy, wx)                # local X along the wind
sclr = fm('ADD', 0.6, fm('MULTIPLY', rs.outputs["X"], 1.4))
ii = G.new("GeometryNodeInstanceOnPoints"); LL(setp.outputs[0], ii.inputs["Points"]); LL(gi.outputs["Geometry"], ii.inputs["Instance"])
LL(rot.outputs[0], ii.inputs["Rotation"]); LL(sclr, ii.inputs["Scale"])
LL(ii.outputs[0], go.inputs[0])
cm = bpy.data.meshes.get("BAY_FloraCarrier") or bpy.data.meshes.new("BAY_FloraCarrier")
o = bpy.data.objects.new("BAY_WindDust", cm); FL.objects.link(o); o.modifiers.new("dust", 'NODES').node_group = ng; o.visible_shadow = False
print("wind dust ready")
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
