"""Act 1 atmosphere: airborne dust motes + low sand streaks (Geometry Nodes driven only by scene time: deterministic,
no sim cache, no flicker). Also sets the dust state on the characters' skin. Re-runnable."""
import bpy, math
from mathutils import Vector
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
envc = bpy.data.collections["DUST_ENV"]
WIND = Vector((0.35, -1.1, 0.0))          # m/s: from the storm wall (+Y) toward the cameras, a little crosswind


def mat_mote():
    m = bpy.data.materials.get("DU_MoteM") or bpy.data.materials.new("DU_MoteM")
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    t = nt.nodes.new("ShaderNodeBsdfTranslucent"); mx = nt.nodes.new("ShaderNodeMixShader")
    p.inputs["Base Color"].default_value = (0.70, 0.56, 0.42, 1); p.inputs["Roughness"].default_value = 0.95
    p.inputs["Emission Color"].default_value = (1.0, 0.78, 0.52, 1); p.inputs["Emission Strength"].default_value = 1.4   # backlit dust glows
    t.inputs["Color"].default_value = (0.85, 0.66, 0.45, 1); mx.inputs[0].default_value = 0.55
    nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(t.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    return m


def mat_streak():
    m = bpy.data.materials.get("DU_StreakM") or bpy.data.materials.new("DU_StreakM")
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    p = nt.nodes.new("ShaderNodeBsdfPrincipled"); p.inputs["Base Color"].default_value = (0.66, 0.53, 0.40, 1)
    p.inputs["Roughness"].default_value = 1.0
    p.inputs["Emission Color"].default_value = (0.95, 0.74, 0.50, 1); p.inputs["Emission Strength"].default_value = 0.9   # backlit sand glows
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs[0])

    def sinpi(sock):
        a = nt.nodes.new("ShaderNodeMath"); a.operation = 'MULTIPLY'; a.inputs[1].default_value = math.pi; nt.links.new(sock, a.inputs[0])
        b = nt.nodes.new("ShaderNodeMath"); b.operation = 'SINE'; nt.links.new(a.outputs[0], b.inputs[0]); return b.outputs[0]
    su, sv = sinpi(sep.outputs[0]), sinpi(sep.outputs[1])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = 'MULTIPLY'; nt.links.new(su, m1.inputs[0]); nt.links.new(sv, m1.inputs[1])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["UV"], nz.inputs["Vector"])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = 'MULTIPLY'; nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(nz.outputs["Fac"], m2.inputs[1])
    m3 = nt.nodes.new("ShaderNodeMath"); m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = 0.5; nt.links.new(m2.outputs[0], m3.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m3.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(p.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs[0])
    return m


def build(nm, cnt, bmin, bmax, spd, turb, size, mat, seed, shape):
    ng = bpy.data.node_groups.get(nm) or bpy.data.node_groups.new(nm, 'GeometryNodeTree')
    ng.nodes.clear(); ng.interface.clear()
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; L = ng.links.new
    go = N.new("NodeGroupOutput")
    if shape == 'ico':
        inst = N.new("GeometryNodeMeshIcoSphere"); inst.inputs["Radius"].default_value = 1.0; inst.inputs["Subdivisions"].default_value = 1
        inst_out = inst.outputs[0]
    else:                                            # vertical quad in XZ (long along X = wind), UVs from the grid
        g = N.new("GeometryNodeMeshGrid"); g.inputs["Size X"].default_value = 1.0; g.inputs["Size Y"].default_value = 1.0
        g.inputs["Vertices X"].default_value = 2; g.inputs["Vertices Y"].default_value = 2
        tg = N.new("GeometryNodeTransform"); L(g.outputs[0], tg.inputs["Geometry"])
        tg.inputs["Rotation"].default_value = (math.pi / 2, 0, 0)
        inst_out = tg.outputs[0]
    pts = N.new("GeometryNodePoints"); pts.inputs["Count"].default_value = cnt
    rv = N.new("FunctionNodeRandomValue"); rv.data_type = 'FLOAT_VECTOR'
    rv.inputs[0].default_value = bmin; rv.inputs[1].default_value = bmax; rv.inputs["Seed"].default_value = seed
    t = N.new("GeometryNodeInputSceneTime")
    wv = N.new("ShaderNodeVectorMath"); wv.operation = 'SCALE'; wv.inputs[0].default_value = tuple(WIND * spd)
    L(t.outputs["Seconds"], wv.inputs["Scale"])
    add = N.new("ShaderNodeVectorMath"); add.operation = 'ADD'; L(rv.outputs[0], add.inputs[0]); L(wv.outputs[0], add.inputs[1])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'; nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 2.0
    L(rv.outputs[0], nz.inputs["Vector"])
    tw = N.new("ShaderNodeMath"); tw.operation = 'MULTIPLY'; tw.inputs[1].default_value = 0.35; L(t.outputs["Seconds"], tw.inputs[0])
    L(tw.outputs[0], nz.inputs["W"])
    nc = N.new("ShaderNodeVectorMath"); nc.operation = 'SUBTRACT'; L(nz.outputs["Color"], nc.inputs[0]); nc.inputs[1].default_value = (0.5, 0.5, 0.5)
    ns = N.new("ShaderNodeVectorMath"); ns.operation = 'SCALE'; L(nc.outputs[0], ns.inputs[0]); ns.inputs["Scale"].default_value = turb
    add2 = N.new("ShaderNodeVectorMath"); add2.operation = 'ADD'; L(add.outputs[0], add2.inputs[0]); L(ns.outputs[0], add2.inputs[1])
    sep = N.new("ShaderNodeSeparateXYZ"); L(add2.outputs[0], sep.inputs[0])
    comb = N.new("ShaderNodeCombineXYZ")
    for i in range(3):                                # wrap back into the box: a steady, repeatable stream
        w = N.new("ShaderNodeMath"); w.operation = 'WRAP'; L(sep.outputs[i], w.inputs[0])
        w.inputs[1].default_value = bmax[i]; w.inputs[2].default_value = bmin[i]
        L(w.outputs[0], comb.inputs[i])
    L(comb.outputs[0], pts.inputs["Position"])
    iop = N.new("GeometryNodeInstanceOnPoints"); L(pts.outputs[0], iop.inputs["Points"]); L(inst_out, iop.inputs["Instance"])
    rs = N.new("FunctionNodeRandomValue"); rs.data_type = 'FLOAT'; rs.inputs[0].default_value = size[0]; rs.inputs[1].default_value = size[1]
    rs.inputs["Seed"].default_value = seed + 1
    if shape == 'quad':
        sx = N.new("ShaderNodeCombineXYZ"); L(rs.outputs[0], sx.inputs[0]); sx.inputs[1].default_value = 1.0; sx.inputs[2].default_value = 0.022
        L(sx.outputs[0], iop.inputs["Scale"])
        al = N.new("FunctionNodeAlignRotationToVector"); al.axis = 'X'; al.inputs["Vector"].default_value = tuple(WIND.normalized())
        L(al.outputs[0], iop.inputs["Rotation"])
    else:
        L(rs.outputs[0], iop.inputs["Scale"])
    smn = N.new("GeometryNodeSetMaterial"); smn.inputs["Material"].default_value = mat
    L(iop.outputs[0], smn.inputs["Geometry"]); L(smn.outputs[0], go.inputs[0])
    on = nm.replace("GN", "")
    o = bpy.data.objects.get(on)
    if o is None:
        o = bpy.data.objects.new(on, bpy.data.meshes.new(on)); envc.objects.link(o)
    md = o.modifiers.get("GN") or o.modifiers.new("GN", 'NODES'); md.node_group = ng
    o.visible_shadow = False
    return o


mm, ms = mat_mote(), mat_streak()
build("DU_MotesGN", 16000, (-6.0, 2.0, 0.05), (6.0, 18.0, 2.6), 1.0, 0.8, (0.0004, 0.0012), mm, 11, 'ico')
build("DU_StreaksGN", 2600, (-9.0, 0.0, 0.004), (9.0, 22.0, 0.10), 3.2, 0.25, (0.12, 0.55), ms, 23, 'quad')

# dust on skin for Act 1 (carried into the cockpit until the water washes it off in Act 3)
for on, v in (("Naiwa_Body", 0.32), ("Naiwa_Lid.L", 0.15), ("Naiwa_Lid.R", 0.15),
              ("Grandpa_Body", 0.55), ("Grandpa_Lid", 0.3), ("Grandpa_Lid.001", 0.3)):
    o = bpy.data.objects[on]; o["dust"] = v; o.keyframe_insert('["dust"]', frame=1)
print("dust atmosphere set")
