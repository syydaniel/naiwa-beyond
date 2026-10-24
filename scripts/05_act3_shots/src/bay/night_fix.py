"""Night refinements (runtime, exec'd by stage_lib in the b40 / b30 namespace; the .blend is not changed):
- the giant's reflected light is the night key: PLANETSHINE = 0.12 (tod.py sets 0.07; warm amber, set_tod reads the global);
- bioluminescence x2 (terrain moss dots, alien plants, tubes, seeds, the flower);
- BAY_Spores: glowing spores drifting up in a box in front of the lens, only at night (strength x bay_night);
- touch ripples on the pond: when a shot sets bay_touch_x / _y / _age (scene properties, read as View Layer attributes)
  two cyan rings spread from the touch point over the water and fade (Naiwa's hand in the water)."""
import bpy, bmesh, math

PLANETSHINE = 0.12
for _mn in ("BAY_HelicoMat", "BAY_LotusPetalMat", "BAY_SpriteMat", "BAY_TerrainMat", "BAY_TubeMat"):
    _m = bpy.data.materials.get(_mn)
    if _m is None or _m.get("night_gain_v1"):
        continue
    for _e in [n for n in _m.node_tree.nodes if n.bl_idname == 'ShaderNodeEmission']:
        _si = _e.inputs["Strength"]
        if _si.is_linked:
            _src = _si.links[0].from_socket; _mul = _m.node_tree.nodes.new("ShaderNodeMath"); _mul.operation = 'MULTIPLY'
            _mul.inputs[1].default_value = 2.0; _m.node_tree.links.new(_src, _mul.inputs[0]); _m.node_tree.links.new(_mul.outputs[0], _si)
        else:
            _si.default_value *= 2.0
    _m["night_gain_v1"] = True


def _va(nt, name):
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_type = 'VIEW_LAYER'; a.attribute_name = name; return a.outputs["Fac"]


def _touch_ripples():
    w = bpy.data.objects.get("BAY_PondWater")
    if w is None or w.active_material is None or w.active_material.get("touch_v1"):
        return
    m = w.active_material; nt = m.node_tree; N, L = nt.nodes, nt.links.new
    out = next(n for n in N if n.bl_idname == 'ShaderNodeOutputMaterial' and n.is_active_output)
    surf = out.inputs["Surface"].links[0].from_socket
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], sp.inputs[0])
    tx, ty, age, night = _va(nt, "bay_touch_x"), _va(nt, "bay_touch_y"), _va(nt, "bay_touch_age"), _va(nt, "bay_night")

    def M(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else L(x, n.inputs[i]))
        return n.outputs[0]

    dx = M('SUBTRACT', sp.outputs["X"], tx); dy = M('SUBTRACT', sp.outputs["Y"], ty)
    d = M('SQRT', M('ADD', M('MULTIPLY', dx, dx), M('MULTIPLY', dy, dy)))
    total = None
    for delay, gain in ((0.0, 1.0), (0.55, 0.7), (1.1, 0.45)):            # three rings, one after another
        a = M('SUBTRACT', age, delay); live = M('GREATER_THAN', a, 0.0)
        R = M('MULTIPLY', M('MAXIMUM', a, 0.0), 0.85); wdt = M('ADD', 0.016, M('MULTIPLY', M('MAXIMUM', a, 0.0), 0.011))   # fine rings
        z = M('DIVIDE', M('SUBTRACT', d, R), wdt); ring = M('EXPONENT', M('MULTIPLY', M('MULTIPLY', z, z), -1.0))
        fade = M('EXPONENT', M('MULTIPLY', M('MAXIMUM', a, 0.0), -0.45))
        term = M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', ring, fade), live), gain)
        total = term if total is None else M('ADD', total, term)
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.2, 0.95, 0.8, 1)
    L(M('MULTIPLY', M('MULTIPLY', total, night), 0.55), em.inputs["Strength"])
    ad = N.new("ShaderNodeAddShader"); L(surf, ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], out.inputs["Surface"])
    m["touch_v1"] = True


def _spores():
    if bpy.data.objects.get("BAY_Spores"):
        return
    cam = bpy.data.objects.get("BAY_ShotCam")
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.008); me = bpy.data.meshes.new("BAY_SporeGrain"); bm.to_mesh(me); bm.free()   # subdivisions 3: a coarser grain reads as a hexagon in focus
    grain = bpy.data.objects.new("BAY_SporeGrain", me)
    src = bpy.data.collections.get("BAY_FLORA_SRC") or bpy.context.scene.collection
    src.objects.link(grain); grain.hide_render = True
    m = bpy.data.materials.new("BAY_SporeMat"); nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (0.45, 1.0, 0.8, 1)
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 4.0
    nt.links.new(_va(nt, "bay_night"), mul.inputs[0]); nt.links.new(mul.outputs[0], e.inputs["Strength"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ad = nt.nodes.new("ShaderNodeAddShader")       # invisible by day (not black)
    nt.links.new(tr.outputs[0], ad.inputs[0]); nt.links.new(e.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"]); me.materials.append(m)
    ng = bpy.data.node_groups.new("BAY_GN_Spores", 'GeometryNodeTree')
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
    flat = G.new("ShaderNodeVectorMath"); flat.operation = 'MULTIPLY'; LL(fwd.outputs[0], flat.inputs[0]); flat.inputs[1].default_value = (14, 14, 0)
    cen = G.new("ShaderNodeVectorMath"); cen.operation = 'ADD'; LL(flat.outputs[0], cen.inputs[0]); LL(ci.outputs["Location"], cen.inputs[1])
    cs = G.new("ShaderNodeSeparateXYZ"); LL(cen.outputs[0], cs.inputs[0])
    pts = G.new("GeometryNodePoints"); pts.inputs["Count"].default_value = 100        # 220 spores read as noise over the sky
    idx = G.new("GeometryNodeInputIndex"); tm = G.new("GeometryNodeInputSceneTime")
    rv = G.new("FunctionNodeRandomValue"); rv.data_type = 'FLOAT_VECTOR'; rv.inputs["Min"].default_value = (0, 0, 0); rv.inputs["Max"].default_value = (1, 1, 1)
    LL(idx.outputs[0], rv.inputs["ID"]); rv.inputs["Seed"].default_value = 77
    rs = G.new("ShaderNodeSeparateXYZ"); LL(rv.outputs[0], rs.inputs[0])
    t = tm.outputs["Seconds"]
    x = fm('ADD', cs.outputs["X"], fm('ADD', fm('SUBTRACT', fm('MULTIPLY', rs.outputs["X"], 22.0), 11.0), fm('MULTIPLY', 0.4, fm('SINE', fm('ADD', fm('MULTIPLY', t, 0.5), fm('MULTIPLY', rs.outputs["Z"], 30.0))))))
    y = fm('ADD', cs.outputs["Y"], fm('ADD', fm('SUBTRACT', fm('MULTIPLY', rs.outputs["Y"], 22.0), 11.0), fm('MULTIPLY', 0.4, fm('COSINE', fm('ADD', fm('MULTIPLY', t, 0.37), fm('MULTIPLY', rs.outputs["X"], 30.0))))))
    zw = G.new("ShaderNodeMath"); zw.operation = 'WRAP'; LL(fm('ADD', fm('MULTIPLY', rs.outputs["Z"], 2.4), fm('MULTIPLY', t, 0.12)), zw.inputs[0])
    zw.inputs[1].default_value = 2.4; zw.inputs[2].default_value = 0.0                    # near the ground and water, not up in the sky
    z = fm('ADD', fm('SUBTRACT', cs.outputs["Z"], 1.2), zw.outputs[0])
    pos = G.new("ShaderNodeCombineXYZ"); LL(x, pos.inputs["X"]); LL(y, pos.inputs["Y"]); LL(z, pos.inputs["Z"])
    setp = G.new("GeometryNodeSetPosition"); LL(pts.outputs[0], setp.inputs["Geometry"]); LL(pos.outputs[0], setp.inputs["Position"])
    # a spore drifting within ~2 m of the lens becomes a big bright bokeh disc: spores shrink to nothing between 3.6
    # and 2.6 m from the lens (a size fade, not a delete: deleting points shifts the index-based random sizes of all
    # later spores, which would pop)
    dcam = G.new("ShaderNodeVectorMath"); dcam.operation = 'DISTANCE'; LL(pos.outputs[0], dcam.inputs[0]); LL(ci.outputs["Location"], dcam.inputs[1])
    nearf = G.new("ShaderNodeMapRange"); nearf.interpolation_type = 'SMOOTHSTEP'; LL(dcam.outputs["Value"], nearf.inputs["Value"])
    nearf.inputs["From Min"].default_value = 2.6; nearf.inputs["From Max"].default_value = 3.6
    gi = G.new("GeometryNodeObjectInfo"); gi.inputs["Object"].default_value = grain; gi.inputs["As Instance"].default_value = True
    sc_ = fm('MULTIPLY', fm('ADD', 0.5, fm('MULTIPLY', rs.outputs["Y"], 1.3)), nearf.outputs[0])
    # a spore drifting past a character reads as a white dot stuck on the body: spores shrink away smoothly within
    # ~1 m of either character's body centre (no popping: the size fades with the distance)
    for _rn in ("Naiwa_Rig", "Grandpa_Rig"):
        _ro = bpy.data.objects.get(_rn)
        if _ro is None:
            continue
        _ri = G.new("GeometryNodeObjectInfo"); _ri.inputs["Object"].default_value = _ro; _ri.transform_space = 'ORIGINAL'
        _rc = G.new("ShaderNodeVectorMath"); _rc.operation = 'ADD'; LL(_ri.outputs["Location"], _rc.inputs[0]); _rc.inputs[1].default_value = (0.0, 0.0, 0.55)
        _rd = G.new("ShaderNodeVectorMath"); _rd.operation = 'DISTANCE'; LL(pos.outputs[0], _rd.inputs[0]); LL(_rc.outputs[0], _rd.inputs[1])
        _rm = G.new("ShaderNodeMapRange"); _rm.interpolation_type = 'SMOOTHSTEP'; LL(_rd.outputs["Value"], _rm.inputs["Value"])
        _rm.inputs["From Min"].default_value = 0.6; _rm.inputs["From Max"].default_value = 1.2
        sc_ = fm('MULTIPLY', sc_, _rm.outputs[0])
    ii = G.new("GeometryNodeInstanceOnPoints"); LL(setp.outputs[0], ii.inputs["Points"]); LL(gi.outputs["Geometry"], ii.inputs["Instance"]); LL(sc_, ii.inputs["Scale"])
    LL(ii.outputs[0], go.inputs[0])
    carrier = bpy.data.meshes.get("BAY_FloraCarrier") or bpy.data.meshes.new("BAY_FloraCarrier")
    o = bpy.data.objects.new("BAY_Spores", carrier); (bpy.data.collections.get("BAY_FLORA") or bpy.context.scene.collection).objects.link(o)
    o.modifiers.new("spores", 'NODES').node_group = ng; o.visible_shadow = False


def aurora_gain(g, z=4000.0, detail=False):
    """b40 per shot (key aurora, default 0 = off): set the sky-curtain strength (BAY_AuroraSky) and scale the b33 aurora
    curtains' emission (base 0.004 x flames x rays x night). The Cloudscapes "polar light" VDBs keep their light in the
    'flames' grid; b33 reads 'density', which is almost empty, so the attribute is switched to 'flames'."""
    m = bpy.data.materials.get("BAY_AuroraMat")
    if m is None:
        return
    nt = m.node_tree
    for c in nt.nodes:
        if c.bl_idname == 'ShaderNodeAttribute' and c.attribute_type == 'GEOMETRY' and c.attribute_name == "density":
            c.attribute_name = "flames"
    from mathutils import Vector as _V
    dims = {"BAY_Aurora0": (14000.0, 4500.0), "BAY_Aurora1": (16000.0, 5500.0), "BAY_Aurora2": (12000.0, 5000.0)}
    place = {"BAY_Aurora0": (20.0, 9000.0, 18.0), "BAY_Aurora1": (118.0, 11000.0, -14.0), "BAY_Aurora2": (350.0, 12000.0, 24.0)}   # az, distance, skew
    # the pond: the giant's night place (67, 32) stays in the gap between the curtains
    for o in bpy.data.objects:
        if not (o.name.startswith("BAY_Aurora") and o.type == 'VOLUME'):
            continue
        o.hide_render = True                                             # hidden, the sky curtain (nebula_fix BAY_AuroraSky) is used:
        continue                                                         # the VDBs read as columns or fog sheets from the valley
        # (not reached while the VDBs are hidden) b33 rotates the curtains 90 deg about X (on their side) and stretches
        # their thin axis to 5 km: slabs with horizontal stripes. Stand them up (native Z = up, as the material's
        # colour-by-height assumes), scale uniformly in plan, bottom edge at z (m).
        o.rotation_euler = (0.0, 0.0, o.rotation_euler.z)
        lb = [_V(c) for c in o.bound_box]; mn = _V([min(v[i] for v in lb) for i in range(3)]); mx = _V([max(v[i] for v in lb) for i in range(3)])
        sz_ = mx - mn; W_, H_ = dims.get(o.name, (14000.0, 5000.0))
        sx = W_ / max(sz_.x, sz_.y, 1e-6); sh = H_ / max(sz_.z, 1e-6)
        o.scale = (sx, sx, sh); o.location.z = float(z) - mn.z * sh
        if o.name in place:
            a_, d_, sk = place[o.name]; o.location.x = 230.0 + d_ * math.sin(math.radians(a_)); o.location.y = 172.0 + d_ * math.cos(math.radians(a_))
            o.rotation_euler = (0.0, 0.0, math.radians(90.0 - a_ + sk))    # seen obliquely (nearly end-on) the folds and rays read;
            #                                                                 broadside a curtain is just a green fog sheet
    ws = bpy.data.scenes["BAY"].world.node_tree.nodes.get("BAY_AuroraSky")
    if ws is not None:
        ws.outputs[0].default_value = 0.007 * float(g)
    n = m.node_tree.nodes.get("AuroraGain")
    if n is None:
        for c in m.node_tree.nodes:
            if c.bl_idname == 'ShaderNodeMath' and c.operation == 'MULTIPLY' and not c.inputs[1].is_linked and abs(c.inputs[1].default_value - 0.004) < 1e-7:
                n = c; n.name = "AuroraGain"; break
    if n is not None:
        n.inputs[1].default_value = 0.004 * float(g)
    if detail:                                                           # close-up: finer rays, crisper, shimmering faster
        for c in nt.nodes:
            if c.bl_idname == 'ShaderNodeMapping':
                c.inputs["Scale"].default_value = (110.0, 110.0, 1.1)
            elif c.bl_idname == 'ShaderNodeMapRange':
                c.inputs["From Min"].default_value = 0.44; c.inputs["From Max"].default_value = 0.66
        tex = next((c for c in nt.nodes if c.bl_idname == 'ShaderNodeTexNoise'), None)
        if tex is not None and tex.inputs["W"].is_linked and tex.inputs["W"].links[0].from_node.bl_idname == 'ShaderNodeValue':
            clk = tex.inputs["W"].links[0].from_node; sp = nt.nodes.new("ShaderNodeMath"); sp.operation = 'MULTIPLY'; sp.inputs[1].default_value = 5.0
            nt.links.new(clk.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[0], tex.inputs["W"])


_touch_ripples(); _spores()
print("night_fix: planetshine", PLANETSHINE, "glow x2, spores, touch ripples")
