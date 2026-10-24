"""Rain that actually falls (runtime, exec'd by stage_lib; the .blend is not changed). The aquatiq generator (b32,
BAY_Rain) keeps all 528 000 drops at its 75 m emitter and culls them against an unset camera: no rain in D3-D5. BAY_RainLite:
14 000 streaks in a 24 x 24 x 11 m box that rides 9 m ahead of the shot camera, falling 8 m/s on scene time with a
little wind slant, a clear water shader (mostly transparent, a glossy sheen that lights up against dark backgrounds).
Hidden unless the shot sets rain (b40 toggles hide_render)."""
import bpy, bmesh


def _rain_lite():
    o = bpy.data.objects.get("BAY_RainLite")
    if o is not None:
        return o
    cam = bpy.data.objects.get("BAY_ShotCam")
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=1.0)
    me = bpy.data.meshes.new("BAY_RainStreak"); bm.to_mesh(me); bm.free()
    streak = bpy.data.objects.new("BAY_RainStreak", me)
    src = bpy.data.collections.get("BAY_FLORA_SRC") or bpy.context.scene.collection
    src.objects.link(streak); streak.hide_render = True
    m = bpy.data.materials.new("BAY_RainLiteMat"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.15; gl.inputs["Color"].default_value = (0.85, 0.9, 1.0, 1)
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.4
    L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.8, 0.88, 1.0, 1); em.inputs["Strength"].default_value = 0.05   # reads against dark ground
    ad = N.new("ShaderNodeAddShader"); L(mx.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])
    me.materials.append(m)
    ng = bpy.data.node_groups.new("BAY_GN_RainLite", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    G, LL = ng.nodes, ng.links.new; go = G.new("NodeGroupOutput"); G.new("NodeGroupInput")

    def fm(op, a, b=None):
        n = G.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else LL(x, n.inputs[i]))
        return n.outputs[0]

    ci = G.new("GeometryNodeObjectInfo"); ci.inputs["Object"].default_value = cam; ci.transform_space = 'ORIGINAL'
    fwd = G.new("FunctionNodeRotateVector"); fwd.inputs["Vector"].default_value = (0, 0, -1); LL(ci.outputs["Rotation"], fwd.inputs["Rotation"])
    flat = G.new("ShaderNodeVectorMath"); flat.operation = 'MULTIPLY'; LL(fwd.outputs[0], flat.inputs[0]); flat.inputs[1].default_value = (11, 11, 0)
    cen = G.new("ShaderNodeVectorMath"); cen.operation = 'ADD'; LL(flat.outputs[0], cen.inputs[0]); LL(ci.outputs["Location"], cen.inputs[1])
    cs = G.new("ShaderNodeSeparateXYZ"); LL(cen.outputs[0], cs.inputs[0])
    pts = G.new("GeometryNodePoints"); pts.inputs["Count"].default_value = 14000
    idx = G.new("GeometryNodeInputIndex"); tm = G.new("GeometryNodeInputSceneTime")
    rv = G.new("FunctionNodeRandomValue"); rv.data_type = 'FLOAT_VECTOR'; rv.inputs["Min"].default_value = (0, 0, 0); rv.inputs["Max"].default_value = (1, 1, 1)
    LL(idx.outputs[0], rv.inputs["ID"]); rv.inputs["Seed"].default_value = 41
    rs = G.new("ShaderNodeSeparateXYZ"); LL(rv.outputs[0], rs.inputs[0])
    t = tm.outputs["Seconds"]
    fall = G.new("ShaderNodeMath"); fall.operation = 'WRAP'; LL(fm('ADD', fm('MULTIPLY', rs.outputs["Z"], 11.0), fm('MULTIPLY', t, 8.0)), fall.inputs[0])
    fall.inputs[1].default_value = 11.0; fall.inputs[2].default_value = 0.0
    zz = fm('SUBTRACT', fm('ADD', cs.outputs["Z"], 7.0), fall.outputs[0])                # from 7 m above the camera down to 4 m below
    xx = fm('ADD', fm('ADD', cs.outputs["X"], fm('SUBTRACT', fm('MULTIPLY', rs.outputs["X"], 24.0), 12.0)), fm('MULTIPLY', fall.outputs[0], 0.12))  # slant
    yy = fm('ADD', cs.outputs["Y"], fm('SUBTRACT', fm('MULTIPLY', rs.outputs["Y"], 24.0), 12.0))
    pos = G.new("ShaderNodeCombineXYZ"); LL(xx, pos.inputs["X"]); LL(yy, pos.inputs["Y"]); LL(zz, pos.inputs["Z"])
    setp = G.new("GeometryNodeSetPosition"); LL(pts.outputs[0], setp.inputs["Geometry"]); LL(pos.outputs[0], setp.inputs["Position"])
    gi = G.new("GeometryNodeObjectInfo"); gi.inputs["Object"].default_value = streak; gi.inputs["As Instance"].default_value = True
    scl = G.new("ShaderNodeCombineXYZ"); scl.inputs["X"].default_value = 0.0022; scl.inputs["Y"].default_value = 0.0022
    LL(fm('ADD', 0.10, fm('MULTIPLY', rs.outputs["X"], 0.10)), scl.inputs["Z"])
    rot = G.new("ShaderNodeCombineXYZ"); rot.inputs["Y"].default_value = 0.12                                     # tilted with the slant
    ii = G.new("GeometryNodeInstanceOnPoints"); LL(setp.outputs[0], ii.inputs["Points"]); LL(gi.outputs["Geometry"], ii.inputs["Instance"])
    LL(scl.outputs[0], ii.inputs["Scale"]); LL(rot.outputs[0], ii.inputs["Rotation"])
    LL(ii.outputs[0], go.inputs[0])
    carrier = bpy.data.meshes.get("BAY_FloraCarrier") or bpy.data.meshes.new("BAY_FloraCarrier")
    o = bpy.data.objects.new("BAY_RainLite", carrier); (bpy.data.collections.get("BAY_WATER") or bpy.context.scene.collection).objects.link(o)
    o.modifiers.new("rain", 'NODES').node_group = ng; o.visible_shadow = False; o.hide_render = True
    return o


_rain_lite()
print("rain_fix: BAY_RainLite ready (shown by shots with rain)")
