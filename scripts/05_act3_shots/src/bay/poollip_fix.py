"""A bank for the plunge pool (runtime, exec'd by stage_lib for the waterfall shots; the .blend is not changed).
BAY_FallPool is a flat 17 x 14 m water n-gon at z 14.855 over a flat floor 25 cm below it, and on the open
(downstream) side the sand outside its rim is 25-40 cm BELOW the water: from a low camera the pool reads as a sheet
floating over the sand (B7, B7b, B8).
BAY_FallPoolLip: a GN skin around the rim, signed distance s from the rim (negative inside):
  inside (s < 0): an underwater shelf sloping from the waterline to 12 cm deep at 0.6 m in;
  outside: a 5 cm crest just past the waterline, flat to 0.35 m, then down to the real ground at 1.3 m (+1 cm);
  dropped where the ground is a cliff (more than 35 cm above the water).
It uses the terrain's own material with the terrain's attributes (slope, curv, wet, ...) sampled under each point
(identity transform like the terrain, so its object-space textures line up), wet near the water.
stage_lib.ground() includes it, so actors stand on it."""
import bpy, math

LIP_W, SHELF, CREST = 1.3, 0.6, 0.05
LIP_SINK = -0.03                                                         # the lip ends 3 cm UNDER the ground: a border above
POND_ATTR_FROM_GROUND = False                                            # it shows as a saw-tooth line (B10)
if __import__("os").environ.get("LIP_TARGET", "fall") == "pond":       # B10: the lotus pond's bank, wider and lower so
    LIP_W = float(__import__("os").environ.get("POND_LIP_W", "3.0"))    # the near shore rises gently to the water (a 1.3 m
    CREST = float(__import__("os").environ.get("POND_LIP_CREST", "0.025"))   # berm reads as a kerb from Naiwa's eye height)
    LIP_SINK = -0.03
    POND_ATTR_FROM_GROUND = True
ATTRS = ("slope", "curv", "wet", "flow", "depth", "talus", "stream", "water", "clear")


def _scene_coll(o):
    """the first of o's collections that the scene renders (the terrain's FIRST collection is BAY_RAIN_COLLIDE, a
    collision list that is not in the scene: objects linked only there are not rendered)"""
    sc_ = bpy.context.scene; ok = {sc_.collection.name} | {c.name for c in sc_.collection.children_recursive}
    for c in o.users_collection:
        if c.name in ok:
            return c
    return sc_.collection


def _poollip(lip_name="BAY_FallPoolLip", water_name="BAY_FallPool", extra_ground=None, size=24.0, res=161, ng_name="BAY_GN_PoolLip"):
    """the lip around a flat one-face water n-gon; extra_ground: another object whose surface counts as ground
    (the lotus pond's staged bed); size / res: the square grid the lip is cut from (around the water's centre)"""
    o = bpy.data.objects.get(lip_name)
    if o is not None:
        return o
    pool = bpy.data.objects[water_name]; terr = bpy.data.objects["BAY_Terrain"]
    WZ = pool.matrix_world.translation.z; C = pool.matrix_world.translation
    ng = bpy.data.node_groups.new(ng_name, 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links.new
    go = N.new("NodeGroupOutput"); N.new("NodeGroupInput")

    def m(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b, c)):
            if x is None:
                continue
            (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else L(x, n.inputs[i]))
        return n.outputs[0]

    def smooth(x, a, b):                                                   # smoothstep(a, b, x)
        n = N.new("ShaderNodeMapRange"); n.interpolation_type = 'SMOOTHSTEP'; L(x, n.inputs["Value"])
        n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b
        return n.outputs[0]

    def vec(x, y, z):
        n = N.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            (n.inputs[i].__setattr__("default_value", v) if isinstance(v, (int, float)) else L(v, n.inputs[i]))
        return n.outputs[0]

    grid = N.new("GeometryNodeMeshGrid")                                   # 24 x 24 m around the pool, 15 cm cells
    grid.inputs["Size X"].default_value = size; grid.inputs["Size Y"].default_value = size
    grid.inputs["Vertices X"].default_value = res; grid.inputs["Vertices Y"].default_value = res
    tr = N.new("GeometryNodeTransform"); L(grid.outputs["Mesh"], tr.inputs["Geometry"])
    tr.inputs["Translation"].default_value = (C.x, C.y, WZ)
    pos = N.new("GeometryNodeInputPosition"); sp = N.new("ShaderNodeSeparateXYZ"); L(pos.outputs[0], sp.inputs[0])
    pinfo = N.new("GeometryNodeObjectInfo"); pinfo.inputs["Object"].default_value = pool; pinfo.transform_space = 'RELATIVE'
    tinfo = N.new("GeometryNodeObjectInfo"); tinfo.inputs["Object"].default_value = terr; tinfo.transform_space = 'RELATIVE'
    TG = tinfo.outputs["Geometry"]
    if extra_ground is not None and bpy.data.objects.get(extra_ground) is not None:     # the ground = terrain + the staged bed
        binfo = N.new("GeometryNodeObjectInfo"); binfo.inputs["Object"].default_value = bpy.data.objects[extra_ground]
        binfo.transform_space = 'RELATIVE'; jg = N.new("GeometryNodeJoinGeometry")
        L(binfo.outputs["Geometry"], jg.inputs[0]); L(tinfo.outputs["Geometry"], jg.inputs[0]); TG = jg.outputs[0]
    # inside the pool?
    rin = N.new("GeometryNodeRaycast"); L(pinfo.outputs["Geometry"], rin.inputs["Target Geometry"])
    L(vec(sp.outputs["X"], sp.outputs["Y"], WZ + 2.0), rin.inputs["Source Position"])
    rin.inputs["Ray Direction"].default_value = (0, 0, -1); rin.inputs["Ray Length"].default_value = 10.0
    # distance to the rim: the pool is ONE n-gon, so its edges are exactly the rim (measured in plan, at water level)
    prox = N.new("GeometryNodeProximity"); L(pinfo.outputs["Geometry"], prox.inputs["Geometry"])
    prox.target_element = 'EDGES'
    L(vec(sp.outputs["X"], sp.outputs["Y"], WZ), prox.inputs["Source Position"])
    d = prox.outputs["Distance"]
    sgn = m('SUBTRACT', 1.0, m('MULTIPLY', rin.outputs["Is Hit"], 2.0))     # +1 outside, -1 inside
    s = m('MULTIPLY', d, sgn)
    # the ground under each point, and the terrain's attributes there
    rt = N.new("GeometryNodeRaycast"); L(TG, rt.inputs["Target Geometry"])
    L(vec(sp.outputs["X"], sp.outputs["Y"], WZ + 60.0), rt.inputs["Source Position"])
    rt.inputs["Ray Direction"].default_value = (0, 0, -1); rt.inputs["Ray Length"].default_value = 200.0
    gsep = N.new("ShaderNodeSeparateXYZ"); L(rt.outputs["Hit Position"], gsep.inputs[0])
    g = m('MINIMUM', gsep.outputs["Z"], WZ + 0.4)
    # profile
    inner = m('SUBTRACT', WZ, m('MULTIPLY', smooth(m('MULTIPLY', s, -1.0), 0.0, SHELF), 0.12))
    # a uniform crest draws one ruler-straight line across the frame (a kerb): its height varies 0.4 .. 1.6 x
    # along the shore (slow noise) and the dry part of the bank carries small bumps (+-1.2 cm)
    nz1 = N.new("ShaderNodeTexNoise"); nz1.inputs["Scale"].default_value = 0.9; nz1.inputs["Detail"].default_value = 2.0
    L(pos.outputs[0], nz1.inputs["Vector"])
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 5.0; nz2.inputs["Detail"].default_value = 3.0
    L(pos.outputs[0], nz2.inputs["Vector"])
    crest_h = m('MULTIPLY', CREST, m('ADD', 0.4, m('MULTIPLY', nz1.outputs["Fac"], 1.2)))
    bump = m('MULTIPLY', m('SUBTRACT', nz2.outputs["Fac"], 0.5), 0.024)
    crest = m('ADD', m('ADD', WZ, m('MULTIPLY', smooth(s, 0.0, 0.15), crest_h)), m('MULTIPLY', bump, smooth(s, 0.05, 0.3)))
    k = smooth(s, min(0.35, LIP_W * 0.2), LIP_W)                               # a flat crest, then down
    # the lip sinks 3 cm below the ground at its outer border (LIP_SINK), so the visible edge is where two smooth
    # surfaces meet; an outer border above the ground (deleted grid cells) shows as a saw-tooth line
    outer = m('ADD', m('MULTIPLY', crest, m('SUBTRACT', 1.0, k)), m('MULTIPLY', m('ADD', g, LIP_SINK), k))
    isin = m('LESS_THAN', s, 0.0)
    z = m('ADD', m('MULTIPLY', inner, isin), m('MULTIPLY', outer, m('SUBTRACT', 1.0, isin)))
    setp = N.new("GeometryNodeSetPosition"); L(tr.outputs[0], setp.inputs["Geometry"])
    L(vec(sp.outputs["X"], sp.outputs["Y"], z), setp.inputs["Position"])
    # what to keep: the ring, not under the cliffs, only where the terrain was hit
    far_in = m('LESS_THAN', s, -SHELF); far_out = m('GREATER_THAN', s, LIP_W)
    cliff = m('GREATER_THAN', gsep.outputs["Z"], WZ + 0.35); nohit = m('SUBTRACT', 1.0, rt.outputs["Is Hit"])
    kill = m('MAXIMUM', m('MAXIMUM', far_in, far_out), m('MAXIMUM', cliff, nohit))
    cur = setp.outputs[0]
    # sample the terrain's attributes BEFORE moving (same x/y); store them on the lip, wet near the water
    for an in ATTRS:
        ra = N.new("GeometryNodeRaycast"); ra.data_type = 'FLOAT'
        L((TG if POND_ATTR_FROM_GROUND else tinfo.outputs["Geometry"]), ra.inputs["Target Geometry"])   # the pond lip takes
        #   the attributes of the ground it covers (the staged bed where it is higher), so it is the same wet channel / grass
        na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = 'FLOAT'; na.inputs["Name"].default_value = an
        L(na.outputs["Attribute"], ra.inputs["Attribute"])
        L(vec(sp.outputs["X"], sp.outputs["Y"], WZ + 60.0), ra.inputs["Source Position"])
        ra.inputs["Ray Direction"].default_value = (0, 0, -1); ra.inputs["Ray Length"].default_value = 200.0
        val = ra.outputs["Attribute"]
        if an == "wet":
            val = m('MAXIMUM', val, m('SUBTRACT', 1.0, smooth(s, 0.0, 0.5)))
        st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = 'FLOAT'; st.domain = 'POINT'
        st.inputs["Name"].default_value = an; L(cur, st.inputs["Geometry"]); L(val, st.inputs["Value"])
        cur = st.outputs[0]
    dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = 'POINT'; L(cur, dl.inputs["Geometry"]); L(kill, dl.inputs["Selection"])
    ss = N.new("GeometryNodeSetShadeSmooth"); L(dl.outputs[0], ss.inputs["Geometry"])
    sm = N.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = bpy.data.materials["BAY_TerrainMat"]
    L(ss.outputs[0], sm.inputs["Geometry"]); L(sm.outputs[0], go.inputs[0])
    carrier = bpy.data.meshes.new(lip_name + "Carrier")
    o = bpy.data.objects.new(lip_name, carrier)
    _scene_coll(terr).objects.link(o)
    o.modifiers.new("lip", 'NODES').node_group = ng
    return o


def _pooldepth():
    """the pool reads as deep water: a dark plane 9 cm under the surface, inset ~0.6 m from the rim (the bank's sandy
    shelf shows at the edge and fades into it), and the pool surface gets the lagoon's water with a teal tint"""
    pool = bpy.data.objects["BAY_FallPool"]
    o = bpy.data.objects.get("BAY_FallPoolDepth")
    if o is None:
        o = bpy.data.objects.new("BAY_FallPoolDepth", pool.data.copy()); o.data.name = "BAY_FallPoolDepth"
        _scene_coll(pool).objects.link(o)
        dm = bpy.data.materials.new("BAY_PoolDepthMat"); nt = dm.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
        co = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6
        L(co.outputs["Object"], nz.inputs["Vector"])
        rp = N.new("ShaderNodeValToRGB"); L(nz.outputs["Fac"], rp.inputs["Fac"])
        rp.color_ramp.elements[0].color = (0.006, 0.016, 0.016, 1); rp.color_ramp.elements[1].color = (0.02, 0.045, 0.04, 1)
        df = N.new("ShaderNodeBsdfDiffuse"); L(rp.outputs["Color"], df.inputs["Color"])
        L(df.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])
        o.data.materials.clear(); o.data.materials.append(dm)
    M = pool.matrix_world.copy(); loc, rot, scl = M.decompose()
    o.matrix_world = __import__("mathutils").Matrix.LocRotScale(loc + __import__("mathutils").Vector((0, 0, -0.09)), rot, scl * 0.92)
    o.visible_shadow = False
    wm = bpy.data.materials.get("BAY_FallPoolWaterMat")
    if wm is None:
        wm = bpy.data.materials["BAY_WaterMat"].copy(); wm.name = "BAY_FallPoolWaterMat"
        b = next(n for n in wm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs["Base Color"].default_value = (0.03, 0.075, 0.07, 1.0)          # deep pool: mostly reflection, a dark
        b.inputs["Transmission Weight"].default_value = float(__import__("os").environ.get("POOL_TRANS", "0.35"))   # teal body
        for n in wm.node_tree.nodes:                    # the lagoon's ripples are ~1.7 m wide on this small object: calm them,
            if n.type == 'BUMP':                         # or every grazing reflection of the falls scatters into black
                n.inputs["Strength"].default_value = float(__import__("os").environ.get("POOL_BUMP", "0.06"))
    pool.data.materials.clear(); pool.data.materials.append(wm)
    return o


def _pool_shape():
    """an organic outline instead of a perfect ellipse: the 64-gon gets 4x the rim points and a smooth radial
    wobble of up to +-0.09 of the radius (~0.7 m), so the shore has bays and points (the bank and the dark depth
    plane are built from this outline)"""
    import bmesh
    pool = bpy.data.objects["BAY_FallPool"]
    if pool.get("rim_noise"):
        return
    me = pool.data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=False)
    for v in bm.verts:
        a = math.atan2(v.co.y, v.co.x)
        r = 1.0 + 0.045 * math.sin(3 * a + 0.7) + 0.03 * math.sin(7 * a + 2.1) + 0.015 * math.sin(13 * a + 4.0)
        v.co.x *= r; v.co.y *= r
    bm.to_mesh(me); bm.free(); pool["rim_noise"] = 1


def lip_flora(lip_name="BAY_PondLip"):
    """B10: the bank carries the same sedges and grass as the ground round it: the lip joins the terrain + bed in every
    scatter group's Join Geometry, so the plants grow on it by the same rules"""
    lip = bpy.data.objects.get(lip_name); n = 0
    if lip is None:
        return 0
    for g in bpy.data.node_groups:
        if not g.name.startswith("BAY_GN_") or g.get("lipflora"):
            continue
        dp = next((nd for nd in g.nodes if nd.bl_idname == "GeometryNodeDistributePointsOnFaces"), None)
        jn = dp.inputs["Mesh"].links[0].from_node if dp is not None and dp.inputs["Mesh"].is_linked else None
        if jn is None or jn.bl_idname != "GeometryNodeJoinGeometry":
            continue
        objs = [l.from_node.inputs["Object"].default_value for l in jn.inputs[0].links if l.from_node.bl_idname == "GeometryNodeObjectInfo"]
        if bpy.data.objects.get("BAY_Terrain") not in objs:
            continue
        oi = g.nodes.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = lip; oi.transform_space = 'RELATIVE'
        g.links.new(oi.outputs["Geometry"], jn.inputs[0]); g["lipflora"] = 1; n += 1
    print("lip flora: the bank joins", n, "scatter groups", flush=True)
    return n


if __import__("os").environ.get("LIP_TARGET", "fall") == "fall":
    _pool_shape()
    _poollip()
    _pooldepth()
    print("poollip_fix: BAY_FallPoolLip + BAY_FallPoolDepth ready (bank, sandy shelf, deep dark pool, lagoon water)")
else:                                                                     # the lotus pond: the same lip round its staged disc
    _poollip("BAY_PondLip", "BAY_PondWater", extra_ground="BAY_PondBed", size=44.0, res=293, ng_name="BAY_GN_PondLip")   # room for stage 2 + a 3 m bank
    print("poollip_fix: BAY_PondLip ready (bank round the lotus pond at its current stage)")
