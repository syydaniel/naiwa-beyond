"""Lander downwash particles that interact with the ground: under each lander interactor (BAY_INT_L3 / BAY_INT_GP25,
scale.x = radius, scale.z = strength, set per shot) a looping particle field: points scattered on the ground in a disc
around the point under the ship, each one travelling outward along the ground and lifting in a low arc (speed and
height with the strength), re-born at the centre when it reaches the rim (endless, deterministic in scene time).
Over land they are dust / torn grass bits (tan-green, small); over water (ground under the water level) white spray
droplets. Nothing is emitted when strength = 0 (parked). Objects BAY_Downwash_L3 / _GP25 (GN on an empty mesh).
Re-runnable."""
import bpy, bmesh, math, os
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
FL = bpy.data.collections["BAY_FLORA"]
# particle shapes: a dust/grass bit (small bent quad) and a droplet (tiny icosphere)
def piece(name, kind):
    o = bpy.data.objects.get(name)
    if o:
        return o
    bm = bmesh.new()
    if kind == "bit":
        a = bm.verts.new((-0.006, 0, 0)); b = bm.verts.new((0.006, 0, 0)); c = bm.verts.new((0.004, 0.0015, 0.03)); d = bm.verts.new((-0.004, 0.0015, 0.03))
        bm.faces.new((a, b, c, d))
    else:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.006)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    src = bpy.data.collections.get("BAY_FLORA_SRC"); src.objects.link(o)
    m = bpy.data.materials.get(name + "Mat") or bpy.data.materials.new(name + "Mat"); m.use_nodes = True
    bsd = m.node_tree.nodes["Principled BSDF"]
    if kind == "bit":
        bsd.inputs["Base Color"].default_value = (0.32, 0.30, 0.16, 1); bsd.inputs["Roughness"].default_value = 0.8
    else:
        bsd.inputs["Base Color"].default_value = (0.9, 0.95, 1.0, 1); bsd.inputs["Transmission Weight"].default_value = 1.0
        bsd.inputs["Roughness"].default_value = 0.05; bsd.inputs["IOR"].default_value = 1.333
    me.materials.append(m)
    return o


BIT = piece("BAY_DW_Bit", "bit"); DROP = piece("BAY_DW_Drop", "drop")
terr = bpy.data.objects["BAY_Terrain"]


def build(name, inter):
    for o in [o for o in bpy.data.objects if o.name == name]:
        bpy.data.objects.remove(o, do_unlink=True)
    ng = bpy.data.node_groups.get("BAY_GN_" + name)
    if ng:
        bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new("BAY_GN_" + name, 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links.new
    gout = N.new("NodeGroupOutput"); N.new("NodeGroupInput")

    def fm(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else L(x, n.inputs[i]))
        return n.outputs[0]

    oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = bpy.data.objects[inter]; oi.transform_space = 'ORIGINAL'
    sc_ = N.new("ShaderNodeSeparateXYZ"); L(oi.outputs["Scale"], sc_.inputs[0]); lc = N.new("ShaderNodeSeparateXYZ"); L(oi.outputs["Location"], lc.inputs[0])
    strength = sc_.outputs["Z"]; radius = sc_.outputs["X"]
    count = fm('MULTIPLY', strength, 2600.0)
    pts = N.new("GeometryNodePoints"); L(fm('FLOOR', count), pts.inputs["Count"])
    idx = N.new("GeometryNodeInputIndex"); tm = N.new("GeometryNodeInputSceneTime")
    rnd = N.new("FunctionNodeRandomValue"); rnd.data_type = 'FLOAT_VECTOR'; rnd.inputs["Min"].default_value = (0, 0, 0); rnd.inputs["Max"].default_value = (1, 1, 1)
    L(idx.outputs[0], rnd.inputs["ID"]); rnd.inputs["Seed"].default_value = 3
    rsp = N.new("ShaderNodeSeparateXYZ"); L(rnd.outputs[0], rsp.inputs[0])
    ang = fm('MULTIPLY', rsp.outputs["X"], 6.2832)
    speed = fm('MULTIPLY', fm('ADD', 0.6, rsp.outputs["Y"]), fm('MULTIPLY', strength, 7.0))      # m/s outward
    life = fm('DIVIDE', radius, fm('MAXIMUM', speed, 0.1))
    ph = fm('FRACT', fm('ADD', rsp.outputs["Z"], fm('DIVIDE', tm.outputs["Seconds"], life)))       # 0..1 along its path
    rr = fm('MULTIPLY', fm('ADD', 0.08, fm('MULTIPLY', ph, 0.92)), radius)
    x = fm('ADD', lc.outputs["X"], fm('MULTIPLY', rr, fm('COSINE', ang)))
    y = fm('ADD', lc.outputs["Y"], fm('MULTIPLY', rr, fm('SINE', ang)))
    src = N.new("ShaderNodeCombineXYZ"); L(x, src.inputs["X"]); L(y, src.inputs["Y"]); src.inputs["Z"].default_value = 2000.0
    ti = N.new("GeometryNodeObjectInfo"); ti.inputs["Object"].default_value = terr; ti.transform_space = 'ORIGINAL'
    rc = N.new("GeometryNodeRaycast"); L(ti.outputs["Geometry"], rc.inputs["Target Geometry"]); L(src.outputs[0], rc.inputs["Source Position"])
    rc.inputs["Ray Direction"].default_value = (0, 0, -1); rc.inputs["Ray Length"].default_value = 5000.0
    gz = N.new("ShaderNodeSeparateXYZ"); L(rc.outputs["Hit Position"], gz.inputs[0])
    ground = fm('MAXIMUM', gz.outputs["Z"], 0.0)                                               # water surface at 0 over the lagoon
    lift = fm('MULTIPLY', fm('SINE', fm('MULTIPLY', ph, 3.1416)), fm('MULTIPLY', fm('ADD', 0.3, rsp.outputs["Y"]), fm('MULTIPLY', strength, 2.2)))
    pos = N.new("ShaderNodeCombineXYZ"); L(x, pos.inputs["X"]); L(y, pos.inputs["Y"]); L(fm('ADD', fm('ADD', ground, 0.03), lift), pos.inputs["Z"])
    setp = N.new("GeometryNodeSetPosition"); L(pts.outputs[0], setp.inputs["Geometry"]); L(pos.outputs[0], setp.inputs["Position"])
    wet = N.new("FunctionNodeCompare"); wet.data_type = 'FLOAT'; wet.operation = 'LESS_THAN'; L(gz.outputs["Z"], wet.inputs[0]); wet.inputs[1].default_value = 0.05
    bit = N.new("GeometryNodeObjectInfo"); bit.inputs["Object"].default_value = BIT; bit.inputs["As Instance"].default_value = True
    drp = N.new("GeometryNodeObjectInfo"); drp.inputs["Object"].default_value = DROP; drp.inputs["As Instance"].default_value = True
    sw = N.new("GeometryNodeSwitch"); sw.input_type = 'GEOMETRY'; L(wet.outputs[0], sw.inputs["Switch"]); L(bit.outputs["Geometry"], sw.inputs["False"]); L(drp.outputs["Geometry"], sw.inputs["True"])
    rot = N.new("FunctionNodeRandomValue"); rot.data_type = 'FLOAT_VECTOR'; rot.inputs["Min"].default_value = (0, 0, 0); rot.inputs["Max"].default_value = (6.28, 6.28, 6.28)
    L(idx.outputs[0], rot.inputs["ID"]); rot.inputs["Seed"].default_value = 4
    spin = N.new("ShaderNodeVectorMath"); spin.operation = 'ADD'; L(rot.outputs[0], spin.inputs[0])
    sv = N.new("ShaderNodeCombineXYZ"); L(fm('MULTIPLY', tm.outputs["Seconds"], 9.0), sv.inputs["X"]); L(fm('MULTIPLY', tm.outputs["Seconds"], 6.0), sv.inputs["Z"]); L(sv.outputs[0], spin.inputs[1])
    scl = fm('ADD', 0.5, fm('MULTIPLY', rsp.outputs["Y"], 1.6))
    inst = N.new("GeometryNodeInstanceOnPoints"); L(setp.outputs[0], inst.inputs["Points"]); L(sw.outputs[0], inst.inputs["Instance"])
    L(spin.outputs[0], inst.inputs["Rotation"]); L(scl, inst.inputs["Scale"])
    L(inst.outputs[0], gout.inputs[0])
    me = bpy.data.meshes.get("BAY_FloraCarrier") or bpy.data.meshes.new("BAY_FloraCarrier")
    o = bpy.data.objects.new(name, me); FL.objects.link(o); o.modifiers.new("dw", 'NODES').node_group = ng
    return o


made = [build("BAY_Downwash_L3", "BAY_INT_L3"), build("BAY_Downwash_GP25", "BAY_INT_GP25")]
print("downwash:", [o.name for o in made])
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
