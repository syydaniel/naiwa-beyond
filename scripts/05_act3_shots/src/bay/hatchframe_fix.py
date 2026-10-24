"""Runtime fixes for the parked landers (exec'd by stage_lib after ship_fix; the .blend is not changed).
1. HATCH FRAME. The open hatch is a boolean box cut through the hull. Its top (z 1.35 in rig space) lies above the
   hull's shoulder (the side is vertical only up to z ~1.15), so the opening's upper corners bend round the shoulder:
   from a low side camera (E6) a white wedge seems to stick out of the hull, and the razor-thin cut edges read as a
   paper box. A frame (coaming) runs up the sides and across the top of each open hatch, sampled on the hull's own
   outer surface (its boolean switched off while sampling): FW wide, FT proud, lined FD into the opening (M3_Frame).
2. SHIP CLEAR. Grass, rushes, ferns ... scattered under a parked lander would stand inside its hull and show through
   the open hatch as blades in the cabin and across the step (E6, B1). Every scatter group's point cull (the Delete
   Geometry before Instance on Points) also drops the points inside the parked landers' footprints (hull, deck and
   steps): BAY_ShipClearSel, one shared node group; shipclear_update(l3, gp) sets its boxes per shot (b40, after park /
   fly).
env NOHATCHFRAME=1 / NOSHIPCLEAR=1: off."""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

FW, FT, FD, STEPS = 0.06, 0.025, 0.07, 0.03


def _scene_coll(o):
    """the first of o's collections that the scene renders (the terrain's FIRST collection is BAY_RAIN_COLLIDE, a
    collision list that is not in the scene: objects linked only there are not rendered)"""
    sc_ = bpy.context.scene; ok = {sc_.collection.name} | {c.name for c in sc_.collection.children_recursive}
    for c in o.users_collection:
        if c.name in ok:
            return c
    return sc_.collection


def _rig_space(rig, o):
    return rig.matrix_world.inverted() @ o.matrix_world


def hatch_frame_build(rig_key, prefix):
    """the frame for one open lander, parented to its rig (rig space = hull axes: the hatch faces -X)"""
    name = f"{prefix}_HatchFrame"
    if bpy.data.objects.get(name) is not None:
        return bpy.data.objects[name]
    rig = RIG[rig_key]; hull = bpy.data.objects.get(f"{prefix}_SHIP2_Hull"); cut = bpy.data.objects.get(f"{prefix}_SHIP2_HatchCut")
    deck = bpy.data.objects.get(f"{prefix}_DeckFloor")
    if hull is None or cut is None:
        print("hatch frame: no hull / cutter for", prefix, flush=True); return None
    boo = [m for m in hull.modifiers if m.type == 'BOOLEAN']
    keep = [(m, m.show_viewport) for m in boo]
    for m in boo:
        m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    bvh = BVHTree.FromObject(hull.evaluated_get(dg), dg)                  # hull-local space, without the cut
    for m, v in keep:
        m.show_viewport = v
    bpy.context.view_layer.update()
    Mrh = _rig_space(rig, hull); Mhr = Mrh.inverted(); R3 = Mhr.to_3x3(); N3 = Mrh.to_3x3().inverted().transposed()
    Mrc = _rig_space(rig, cut); cc = [Mrc @ Vector(c) for c in cut.bound_box]
    y0, y1 = min(c.y for c in cc), max(c.y for c in cc); z1 = max(c.z for c in cc); xin = max(c.x for c in cc)
    zb = min(c.z for c in cc)
    if deck is not None:                                                 # the side posts start on the deck floor
        zb = max(zb, max((_rig_space(rig, deck) @ Vector(c)).z for c in deck.bound_box))

    def surf(y, z):
        o = Mhr @ Vector((-8.0, y, z)); d = (R3 @ Vector((1.0, 0.0, 0.0))).normalized()
        loc, nrm, _, _ = bvh.ray_cast(o, d, 20.0)
        if loc is None:
            return None, None
        n = (N3 @ nrm).normalized()
        return Mrh @ loc, (n if n.x < 0 else -n)                          # the normal pointing out of the hull (-X side)
    path = []                                                            # left post up, across the top, right post down
    nz = max(2, int((z1 - zb) / STEPS)); ny = max(2, int((y1 - y0) / STEPS))
    path += [(y0, zb + (z1 - zb) * k / nz, False) for k in range(nz)]
    path += [(y0 + (y1 - y0) * k / ny, z1, k == 0) for k in range(ny)]
    path += [(y1, z1 - (z1 - zb) * k / nz, k == 0) for k in range(nz + 1)]
    pts = []; corner = []
    for y, z, cn in path:
        p, n = surf(y, z)
        if p is not None:
            pts.append((p, n)); corner.append(cn)
    if len(pts) < 8:
        print("hatch frame: sampling failed for", prefix, len(pts), flush=True); return None
    cy, cz = (y0 + y1) / 2, (zb + z1) / 2

    def side(i):                                                         # in-surface direction away from the opening
        a = pts[max(0, i - 1)][0]; b = pts[min(len(pts) - 1, i + 1)][0]; t = (b - a).normalized(); n = pts[i][1]
        s = n.cross(t).normalized(); p = pts[i][0]
        if s.y * (p.y - cy) + s.z * (p.z - cz) < 0:
            s = -s
        return s
    S = [side(i) for i in range(len(pts))]
    for i in range(1, len(pts) - 1):                                     # mitre the two top corners (keep the width)
        if corner[i]:
            S[i] = S[i] / max(0.55, S[i].dot(S[i - 1]))
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rows = []
    X = Vector((1.0, 0.0, 0.0))
    for (p, n), sd in zip(pts, S):
        d = p + X * FD - sd * 0.006                                      # the lining, along the cut wall into the ship
        a = p + n * FT - sd * 0.006                                      # inner top edge (just over the opening)
        b = p + n * FT + sd * FW                                         # outer top edge
        c = p - n * 0.012 + sd * FW                                      # outer foot, sunk into the hull
        rows.append([bm.verts.new(v) for v in (d, a, b, c)])
    for r0, r1 in zip(rows[:-1], rows[1:]):                              # lining, top, outer side
        for k in range(3):
            try:
                bm.faces.new((r0[k], r1[k], r1[k + 1], r0[k + 1]))
            except ValueError:
                pass
    for r in (rows[0], rows[-1]):                                        # end caps on the deck
        try:
            bm.faces.new(tuple(r))
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    for poly in me.polygons:
        poly.use_smooth = False
    o = bpy.data.objects.new(name, me)
    _scene_coll(hull).objects.link(o)
    o.parent = rig; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4)
    mat = bpy.data.materials.get("M3_Frame") or bpy.data.materials.get("M3_TilesDark")
    if mat is not None:
        me.materials.append(mat)
    bv = o.modifiers.new("soft", 'BEVEL'); bv.width = 0.006; bv.segments = 2; bv.limit_method = 'ANGLE'
    print("hatch frame:", name, len(pts), "samples, y", round(y0, 2), round(y1, 2), "z", round(zb, 2), round(z1, 2), flush=True)
    return o


NBOX = 6                                                                 # L3 hull + step, GP25 hull + step, 2 trail boxes
# with the footprint alone, tall grass rooted just outside the hull leans across / into it and stands in the doorway
# and over the step. Margins: 1.2 m round the hull, 2.5 m out from the hatch (a trodden apron) and 1.2 m to its sides;
# only the TALL scatter groups are cleared (moss, litter, pebbles and stones stay, so the ground round the ship is not
# bare)
HULL_M, STEP_OUT, STEP_SIDE = 1.2, 2.5, 1.2
LOW_GROUPS = ("Moss", "Litter", "Pebble", "Stone")


def _shipclear_group():
    ng = bpy.data.node_groups.get("BAY_ShipClearSel")
    if ng is not None:
        return ng
    ng = bpy.data.node_groups.new("BAY_ShipClearSel", 'GeometryNodeTree')
    ng.interface.new_socket("Position", in_out='INPUT', socket_type='NodeSocketVector')
    ng.interface.new_socket("Expand", in_out='INPUT', socket_type='NodeSocketFloat')    # the group's plant reach (m)
    ng.interface.new_socket("Inside", in_out='OUTPUT', socket_type='NodeSocketBool')
    N, L = ng.nodes, ng.links.new
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput"); acc = None

    def vm(op, a, b):
        n = N.new("ShaderNodeVectorMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if isinstance(x, tuple):
                n.inputs[i].default_value = x
            else:
                L(x, n.inputs[i])
        return n.outputs["Value" if op == 'DOT_PRODUCT' else "Vector"]

    def fm(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L(x, n.inputs[i])
        return n.outputs[0]
    for k in range(NBOX):
        C = N.new("FunctionNodeInputVector"); C.name = f"SC_C{k}"
        U = N.new("FunctionNodeInputVector"); U.name = f"SC_U{k}"; U.vector = (1.0, 0.0, 0.0)
        H = N.new("FunctionNodeInputVector"); H.name = f"SC_H{k}"; H.vector = (0.0, 0.0, 0.0)
        d = vm('SUBTRACT', gi.outputs["Position"], C.outputs[0])
        V = vm('CROSS_PRODUCT', (0.0, 0.0, 1.0), U.outputs[0])
        lx = vm('DOT_PRODUCT', d, U.outputs[0]); ly = vm('DOT_PRODUCT', d, V)
        hs = N.new("ShaderNodeSeparateXYZ"); L(H.outputs[0], hs.inputs[0])
        if k < 4:                                                        # the landers' hull / step boxes grow by the plant
            act = fm('GREATER_THAN', hs.outputs["X"], 0.0)               # reach (an unused box (0, 0) stays empty); trail
            ex = fm('MULTIPLY', gi.outputs["Expand"], act)               # and view corridors keep their own width
            ix = fm('LESS_THAN', fm('ABSOLUTE', lx), fm('ADD', hs.outputs["X"], ex)); iy = fm('LESS_THAN', fm('ABSOLUTE', ly), fm('ADD', hs.outputs["Y"], ex))
        else:
            ix = fm('LESS_THAN', fm('ABSOLUTE', lx), hs.outputs["X"]); iy = fm('LESS_THAN', fm('ABSOLUTE', ly), hs.outputs["Y"])
        ins = fm('MULTIPLY', ix, iy)
        acc = ins if acc is None else fm('MAXIMUM', acc, ins)
    cmp_ = N.new("FunctionNodeCompare"); cmp_.data_type = 'FLOAT'; cmp_.operation = 'GREATER_THAN'
    L(acc, cmp_.inputs[0]); cmp_.inputs[1].default_value = 0.5; L(cmp_.outputs[0], go.inputs["Inside"])
    return ng


def shipclear_setup():
    ng = _shipclear_group(); n = 0; bad = []; reaches = {}
    for g in bpy.data.node_groups:
        if not g.name.startswith("BAY_GN_") or g.get("shipclear") or any(k in g.name for k in LOW_GROUPS):
            continue
        dl = next((nd for nd in g.nodes if nd.bl_idname == "GeometryNodeDeleteGeometry" and nd.outputs[0].is_linked
                   and any(l.to_node.bl_idname == "GeometryNodeInstanceOnPoints" for l in nd.outputs[0].links)), None)
        if dl is None:
            continue
        sel = dl.inputs["Selection"]; old = sel.links[0].from_socket if sel.is_linked else None
        ps = g.nodes.new("GeometryNodeInputPosition"); gr = g.nodes.new("GeometryNodeGroup"); gr.node_tree = ng
        g.links.new(ps.outputs[0], gr.inputs[0])
        # the delete tests the plant's ROOT; big tufts (Carex 2.3 m, Festuca 0.9 m) rooted outside a box would still lay
        # their blades over the hull (B1, E6): each group's boxes grow by its widest source plant's reach
        reach = 0.0
        for nd in g.nodes:
            if nd.bl_idname == "GeometryNodeCollectionInfo" and nd.inputs["Collection"].default_value is not None:
                for o in nd.inputs["Collection"].default_value.all_objects:
                    if o.type == 'MESH':
                        reach = max(reach, max(max(abs(c[0]), abs(c[1])) for c in o.bound_box))
        gr.inputs["Expand"].default_value = min(2.5, reach * 1.1)
        reaches[g.name] = round(gr.inputs["Expand"].default_value, 2)
        if old is not None:
            orn = g.nodes.new("FunctionNodeBooleanMath"); orn.operation = 'OR'
            g.links.new(old, orn.inputs[0]); g.links.new(gr.outputs[0], orn.inputs[1]); g.links.new(orn.outputs[0], sel)
        else:
            g.links.new(gr.outputs[0], sel)
        g["shipclear"] = 1; n += 1
        for o in bpy.data.objects:
            if any(m.type == 'NODES' and m.node_group == g for m in o.modifiers) and \
                    (o.matrix_world.translation.length > 1e-4 or abs(o.matrix_world.determinant() - 1.0) > 1e-4):
                bad.append(o.name)
    print("ship clear: point culls patched in", n, "scatter groups", ("NON-IDENTITY flora objects " + str(bad)) if bad else "", "reach", reaches, flush=True)


def _boxes(rig_key, prefix):
    """(centre xy, hull axis, half extents) in rig space for the hull and for the deck + steps"""
    rig = RIG[rig_key]; out = []
    hull = bpy.data.objects.get(f"{prefix}_SHIP2_Hull")
    if hull is not None:
        hb = [_rig_space(rig, hull) @ Vector(c) for c in hull.bound_box]
        out.append((min(v.x for v in hb) - HULL_M, max(v.x for v in hb) + HULL_M, min(v.y for v in hb) - HULL_M, max(v.y for v in hb) + HULL_M))
    st = [o for o in rig.children_recursive if o.type == 'MESH' and ("DeckFloor" in o.name or "_step" in o.name)]
    if st:
        sb = [_rig_space(rig, o) @ Vector(c) for o in st for c in o.bound_box]
        out.append((min(v.x for v in sb) - STEP_OUT, max(v.x for v in sb) + 0.05, min(v.y for v in sb) - STEP_SIDE, max(v.y for v in sb) + STEP_SIDE))
    return out


def shipclear_update(l3, gp, extra=()):
    """boxes for the PARKED landers of this shot ('open' / 'closed'); a flying one (dict) clears nothing.
    extra: more boxes (cx, cy, ux, uy, hx, hy) in world space (B5: a trail along his walk, no rushes on it)"""
    ng = bpy.data.node_groups.get("BAY_ShipClearSel")
    if ng is None:
        return
    k = 0; used = []
    for state, key_open, key_closed, prefix in ((l3, "L3_Ship_Open", "L3_Ship_Closed", "L3_Open"),
                                                (gp, "GP25_Open", "GP25_Closed", "GP25_Open_L3_Open")):
        boxes = _boxes(key_open, prefix) if state in ("open", "closed") else []
        rig = RIG[key_open if state == "open" else key_closed]
        for b in (boxes + [None, None])[:2]:
            C = ng.nodes[f"SC_C{k}"]; U = ng.nodes[f"SC_U{k}"]; H = ng.nodes[f"SC_H{k}"]
            if b is None:
                H.vector = (0.0, 0.0, 0.0)
            else:
                x0, x1, y0, y1 = b; M = rig.matrix_world
                c = M @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0.0)); u = (M.to_3x3() @ Vector((1.0, 0.0, 0.0))); u.z = 0.0; u.normalize()
                C.vector = (c.x, c.y, 0.0); U.vector = tuple(u); H.vector = ((x1 - x0) / 2, (y1 - y0) / 2, 0.0)
                used.append((prefix, round(c.x, 1), round(c.y, 1), round((x1 - x0) / 2, 2), round((y1 - y0) / 2, 2)))
            k += 1
    for (cx, cy, ux, uy, hx, hy) in extra:
        if k >= NBOX:
            print("ship clear: no box left for", (cx, cy), flush=True); break
        ng.nodes[f"SC_C{k}"].vector = (cx, cy, 0.0); ng.nodes[f"SC_U{k}"].vector = (ux, uy, 0.0); ng.nodes[f"SC_H{k}"].vector = (hx, hy, 0.0)
        used.append(("trail", round(cx, 1), round(cy, 1), round(hx, 2), round(hy, 2))); k += 1
    while k < NBOX:
        ng.nodes[f"SC_H{k}"].vector = (0.0, 0.0, 0.0); k += 1
    for g in bpy.data.node_groups:
        if g.get("shipclear"):
            for o in bpy.data.objects:
                for m in o.modifiers:
                    if m.type == 'NODES' and m.node_group == g:
                        o.update_tag()
    print("ship clear boxes", used, flush=True)


if os.environ.get("NOHATCHFRAME") != "1":
    for _rk, _pf in (("L3_Ship_Open", "L3_Open"), ("GP25_Open", "GP25_Open_L3_Open")):
        try:
            hatch_frame_build(_rk, _pf)
        except Exception as _e:
            print("hatch frame failed", _pf, _e, flush=True)
if os.environ.get("NOSHIPCLEAR") != "1":
    shipclear_setup()
