"""Prologue sand pass on top of s_pro_detail.py (PRE order "src/a12/s_pro_detail.py;src/a12/s_pro_sand2.py"); in
memory only. With s_pro_detail.py alone the dust devils read as white steam plumes and the ground sand as a uniform
brown haze. Here:
 - dust devils: darker sandy brown, absorbing (no white glow in the sun), a debris skirt at the foot, the density
   faded to zero before the volume box walls; two, not three;
 - P1 dust layer: more contrast in its streaming sheets;
 - P2 / P3 ground sand: the 2.4 m volume gets more contrast in its streaks and 1.5x the density; optional SALTATION
   (PS_GRAINS_ON=1): tens of thousands of fine sand streaks (geometry nodes) skimming the ground downwind at 3-7 m/s
   in short hops, gathered into moving bands ("sand snakes") by a travelling noise, so the ground itself is seen to
   blow.
env PS_GRAINS (grains per m2, default 55), PS_GRAINS_ON=1 (the grains are off by default), PRO_NOBOXFADE=1 (no fade
at the box walls)."""
import bpy, os, math
from mathutils import Vector
pro = bpy.data.scenes["Prologue"]


def fcurves_of(idb):
    ad = idb.animation_data; out = []
    if ad and ad.action:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    return out

# ---------------------------------------------------------------- dust devils
for i in range(3):
    o = bpy.data.objects.get(f"PRO_DustDevil{i}")
    if o is None:
        continue
    if i == 1:                                                          # the smallest one goes: two read less staged
        for fc in fcurves_of(o):
            if fc.data_path == "hide_render":
                fc.mute = True
        o.hide_render = True
        continue
    m = o.active_material; nt = m.node_tree; N, L = nt.nodes, nt.links.new
    pv = next(n for n in N if n.type == 'PRINCIPLED_VOLUME')
    pv.inputs["Color"].default_value = (0.56, 0.40, 0.24, 1)                       # sandy brown, not white
    pv.inputs["Absorption Color"].default_value = (0.42, 0.30, 0.18, 1)
    pv.inputs["Anisotropy"].default_value = 0.2
    dsrc = pv.inputs["Density"].links[0].from_socket
    co = next(n for n in N if n.type == 'TEX_COORD'); sp = next(n for n in N if n.type == 'SEPXYZ')
    h = o.dimensions.z; r = o.dimensions.x / 7.0

    def mm(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for j, xx in enumerate((a, b)):
            if xx is None:
                continue
            (n.inputs[j].__setattr__("default_value", xx) if isinstance(xx, (int, float)) else L(xx, n.inputs[j]))
        return n.outputs[0]
    zn = mm('ADD', mm('DIVIDE', sp.outputs["Z"], h), 0.5)
    rad = mm('SQRT', mm('ADD', mm('MULTIPLY', sp.outputs["X"], sp.outputs["X"]), mm('MULTIPLY', sp.outputs["Y"], sp.outputs["Y"])))
    skirt = mm('MULTIPLY', mm('EXPONENT', mm('MULTIPLY', mm('POWER', mm('DIVIDE', rad, r * 2.6), 2.0), -1.0)),
               mm('EXPONENT', mm('MULTIPLY', zn, -18.0)))                    # a wide low skirt of dust at the foot
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 4.0
    L(co.outputs["Object"], nz.inputs["Vector"])
    skirt = mm('MULTIPLY', skirt, mm('MULTIPLY', nz.outputs["Fac"], 0.5))
    dn = mm('ADD', mm('MULTIPLY', dsrc, 1.9), skirt)
    # the density fades to zero before the volume box walls, so the leaning top and the wide skirt are never cut off
    # there: EEVEE's froxels quantise such a hard vertical edge and can switch whole columns of the devil on in one
    # frame. (The single-frame pops at P1 51, 77, 80 have another cause: fix_p1_devil_pops.py removes them in 2D.)
    hx = o.dimensions.x / 2.0; hy = o.dimensions.y / 2.0
    if os.environ.get("PRO_NOBOXFADE") != "1":
        def _win(v, h_):
            a_ = N.new("ShaderNodeMapRange"); a_.interpolation_type = 'SMOOTHSTEP'; L(mm('ABSOLUTE', v), a_.inputs["Value"])
            a_.inputs["From Min"].default_value = 0.62 * h_; a_.inputs["From Max"].default_value = 0.95 * h_
            a_.inputs["To Min"].default_value = 1.0; a_.inputs["To Max"].default_value = 0.0
            return a_.outputs[0]
        dn = mm('MULTIPLY', dn, mm('MULTIPLY', _win(sp.outputs["X"], hx), _win(sp.outputs["Y"], hy)))
    L(dn, pv.inputs["Density"])

# ---------------------------------------------------------------- P1 dust layer: more contrast in the sheets
dl = bpy.data.objects.get("PRO_DustLayer")
if dl is not None:
    for n in dl.active_material.node_tree.nodes:
        if n.type == 'MAP_RANGE' and abs(n.inputs["From Min"].default_value - 0.46) < 1e-3:
            n.inputs["From Min"].default_value = 0.52; n.inputs["From Max"].default_value = 0.66
        if n.type == 'PRINCIPLED_VOLUME':
            n.inputs["Color"].default_value = (0.74, 0.55, 0.35, 1)

# ---------------------------------------------------------------- P2 / P3: a thin streaky volume + saltating grains
GR = float(os.environ.get("PS_GRAINS", "55"))
for nm in ("PRO_SandP2", "PRO_SandP3"):
    o = bpy.data.objects.get(nm)
    if o is None:
        continue
    nt = o.active_material.node_tree
    # keep the 2.4 m layer (a thinner one loses the visible drift, and 2.5 cm grains are sub-pixel with the foreground
    # out of focus): give its streaks more contrast and a bit more density
    for n in nt.nodes:
        if n.type == 'MAP_RANGE' and abs(n.inputs["From Min"].default_value - 0.5) < 1e-3:
            n.inputs["From Min"].default_value = 0.52; n.inputs["From Max"].default_value = 0.68
        if n.type == 'MATH' and n.operation == 'MULTIPLY' and not n.inputs[1].is_linked and abs(n.inputs[1].default_value - float(os.environ.get("PD_SAND", "0.35"))) < 1e-6:
            n.inputs[1].default_value *= 1.5
    if os.environ.get("PS_GRAINS_ON") != "1":                           # the grains stay off unless asked for
        continue
    # the grains: a ground patch in front of the camera, GN points skimming downwind
    sx, sy = o.dimensions.x * 0.6, o.dimensions.y * 0.6
    me = bpy.data.meshes.new(nm + "_GrainBed")
    me.from_pydata([(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)], [], [(0, 1, 2, 3)])
    gb = bpy.data.objects.new(nm + "_Grains", me); gb.location = (o.location.x, o.location.y, 0.0)
    for c in o.users_collection:
        c.objects.link(gb)
    # a grain: a thin elongated octahedron (a motion-streaked sand grain), 2.5 cm x 2.5 mm
    import bmesh
    gm = bpy.data.meshes.new("PRO_Grain"); b = bmesh.new()
    vs = [b.verts.new(p) for p in ((0.0125, 0, 0), (-0.0125, 0, 0), (0, 0.0012, 0), (0, -0.0012, 0), (0, 0, 0.0012), (0, 0, -0.0012))]
    for f in ((0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2), (1, 4, 2), (1, 3, 4), (1, 5, 3), (1, 2, 5)):
        b.faces.new([vs[k] for k in f])
    b.to_mesh(gm); b.free()
    grain = bpy.data.objects.get("PRO_Grain") or bpy.data.objects.new("PRO_Grain", gm)
    if not grain.users_collection:
        pro.collection.objects.link(grain)
    grain.hide_render = True; grain.hide_viewport = True
    gmat = bpy.data.materials.get("PRO_GrainM") or bpy.data.materials.new("PRO_GrainM"); gmat.use_nodes = True
    bs = gmat.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = (0.70, 0.52, 0.33, 1)
    bs.inputs["Roughness"].default_value = 0.9; bs.inputs["Alpha"].default_value = 0.75
    try:
        gmat.surface_render_method = 'DITHERED'
    except Exception:
        pass
    if not gm.materials:
        gm.materials.append(gmat)
    ng = bpy.data.node_groups.new(nm + "_SaltationGN", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    Nn, Ll = ng.nodes, ng.links.new
    gi = Nn.new("NodeGroupInput"); go = Nn.new("NodeGroupOutput")
    dp = Nn.new("GeometryNodeDistributePointsOnFaces"); dp.inputs["Density"].default_value = GR; dp.inputs["Seed"].default_value = 7
    Ll(gi.outputs[0], dp.inputs["Mesh"])
    idx = Nn.new("GeometryNodeInputIndex")                              # per-grain randoms stored BEFORE any deletion (stable)
    rv = Nn.new("FunctionNodeRandomValue"); rv.data_type = 'FLOAT_VECTOR'; rv.inputs["Min"].default_value = (0, 0, 0); rv.inputs["Max"].default_value = (1, 1, 1)
    Ll(idx.outputs[0], rv.inputs["ID"])
    sa = Nn.new("GeometryNodeStoreNamedAttribute"); sa.data_type = 'FLOAT_VECTOR'; sa.domain = 'POINT'; sa.inputs["Name"].default_value = "rnd"
    Ll(dp.outputs["Points"], sa.inputs["Geometry"]); Ll(rv.outputs["Value"], sa.inputs["Value"])
    na = Nn.new("GeometryNodeInputNamedAttribute"); na.data_type = 'FLOAT_VECTOR'; na.inputs["Name"].default_value = "rnd"
    st = Nn.new("GeometryNodeInputSceneTime"); pos = Nn.new("GeometryNodeInputPosition")
    rs = Nn.new("ShaderNodeSeparateXYZ"); Ll(na.outputs["Attribute"], rs.inputs[0]); ps_ = Nn.new("ShaderNodeSeparateXYZ"); Ll(pos.outputs[0], ps_.inputs[0])

    def fm(op, a, b=None, c=None):
        n = Nn.new("ShaderNodeMath"); n.operation = op
        for j_, xx in enumerate((a, b, c)):
            if xx is None:
                continue
            (n.inputs[j_].__setattr__("default_value", xx) if isinstance(xx, (int, float)) else Ll(xx, n.inputs[j_]))
        return n.outputs[0]
    t = st.outputs["Seconds"]
    v = fm('ADD', 3.0, fm('MULTIPLY', rs.outputs["X"], 4.0))            # 3-7 m/s downwind (+x)
    x = fm('WRAP', fm('ADD', ps_.outputs["X"], fm('MULTIPLY', v, t)), sx / 2, -sx / 2)   # from the ORIGINAL position
    hop = fm('ABSOLUTE', fm('SINE', fm('MULTIPLY', fm('ADD', fm('MULTIPLY', t, fm('ADD', 2.0, fm('MULTIPLY', rs.outputs["Y"], 3.0))), rs.outputs["Z"]), math.pi)))
    z = fm('MULTIPLY', hop, fm('MULTIPLY', fm('POWER', rs.outputs["Y"], 2.0), 0.16))   # most grains skim, a few hop 16 cm
    # sand snakes: only grains inside a travelling noise band (decided on the original positions, then moved)
    bandp = Nn.new("ShaderNodeCombineXYZ"); Ll(fm('MULTIPLY', fm('SUBTRACT', x, fm('MULTIPLY', t, 5.0)), 0.18), bandp.inputs["X"])
    Ll(fm('MULTIPLY', ps_.outputs["Y"], 0.9), bandp.inputs["Y"])
    bn = Nn.new("ShaderNodeTexNoise"); bn.inputs["Scale"].default_value = 1.0; bn.inputs["Detail"].default_value = 3.0; Ll(bandp.outputs[0], bn.inputs["Vector"])
    dl_ = Nn.new("GeometryNodeDeleteGeometry"); dl_.domain = 'POINT'; Ll(sa.outputs["Geometry"], dl_.inputs["Geometry"])
    Ll(fm('LESS_THAN', bn.outputs["Fac"], 0.55), dl_.inputs["Selection"])
    cp = Nn.new("ShaderNodeCombineXYZ"); Ll(x, cp.inputs["X"]); Ll(ps_.outputs["Y"], cp.inputs["Y"]); Ll(z, cp.inputs["Z"])
    sp2 = Nn.new("GeometryNodeSetPosition"); Ll(dl_.outputs[0], sp2.inputs["Geometry"]); Ll(cp.outputs[0], sp2.inputs["Position"])
    oi = Nn.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = grain; oi.inputs["As Instance"].default_value = True
    ii = Nn.new("GeometryNodeInstanceOnPoints"); Ll(sp2.outputs[0], ii.inputs["Points"]); Ll(oi.outputs["Geometry"], ii.inputs["Instance"])
    Ll(fm('ADD', 0.6, fm('MULTIPLY', rs.outputs["Z"], 0.9)), ii.inputs["Scale"])
    sm = Nn.new("GeometryNodeSetMaterial"); Ll(ii.outputs[0], sm.inputs["Geometry"]); sm.inputs["Material"].default_value = gmat
    Ll(sm.outputs[0], go.inputs[0])
    md = gb.modifiers.new("saltation", 'NODES'); md.node_group = ng
    gb.visible_shadow = False
    f0, f1 = (217, 408) if nm.endswith("P2") else (385, 584)              # the same window as the sand volume
    gb.hide_render = True; gb.keyframe_insert("hide_render", frame=1); gb.keyframe_insert("hide_render", frame=f1 + 1)
    gb.hide_render = False; gb.keyframe_insert("hide_render", frame=f0)
    for fc in fcurves_of(gb):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'
print("s_pro_sand2: brown devils with skirts (2), P1 sheets with contrast, P2/P3 thin streaky sand + saltating grains", GR, "/m2", flush=True)
