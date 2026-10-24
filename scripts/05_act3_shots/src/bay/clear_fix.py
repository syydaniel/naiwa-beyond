"""Per-shot clearing of tree instances (runtime patch of the tree-layer geometry-node trees; the .blend is not changed).
The planet hangs at 19 deg over a valley full of trees, so from a low eye it is always behind a canopy. A shot can open a
sector: shots_v2 clear=dict(eye=(x, y), az=deg, half=deg, r=m) deletes the tree instances whose base lies inside that
wedge seen from the eye (a classic film cheat: the trees beside the wedge stay and frame the view). The wedge lives on an
empty BAY_ClearZone: location = eye, scale = (az rad, half-width rad, radius m); radius ~0 = nothing is cleared."""
import bpy, math

TREE_LAYERS = ("Acacia", "GhostGum", "Kapok", "Willow", "Mangrove")


def _zone():
    z = bpy.data.objects.get("BAY_ClearZone")
    if z is None:
        z = bpy.data.objects.new("BAY_ClearZone", None); bpy.context.scene.collection.objects.link(z)
        z.hide_render = True; z.scale = (1e-6, 1e-6, 1e-6)
    return z


def add_clear(ng, zone):
    if ng is None or any(n.name == "CLEAR_del" for n in ng.nodes):
        return False
    N, L = ng.nodes, ng.links.new
    out = next(n for n in ng.nodes if n.bl_idname == 'NodeGroupOutput')
    if not out.inputs[0].is_linked:
        return False
    last = out.inputs[0].links[0].from_socket

    def m(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b, c)):
            if x is None:
                continue
            (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else L(x, n.inputs[i]))
        return n.outputs[0]

    oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = zone; oi.transform_space = 'RELATIVE'
    pos = N.new("GeometryNodeInputPosition")
    rel = N.new("ShaderNodeVectorMath"); rel.operation = 'SUBTRACT'; L(pos.outputs[0], rel.inputs[0]); L(oi.outputs["Location"], rel.inputs[1])
    rs = N.new("ShaderNodeSeparateXYZ"); L(rel.outputs[0], rs.inputs[0])
    zs = N.new("ShaderNodeSeparateXYZ"); L(oi.outputs["Scale"], zs.inputs[0])
    hz = m('SQRT', m('ADD', m('MULTIPLY', rs.outputs["X"], rs.outputs["X"]), m('MULTIPLY', rs.outputs["Y"], rs.outputs["Y"])))
    az = m('ARCTAN2', rs.outputs["X"], rs.outputs["Y"])                  # azimuth from +Y, clockwise (dir_azel)
    dlt = m('ABSOLUTE', m('WRAP', m('SUBTRACT', az, zs.outputs["X"]), math.pi, -math.pi))
    inside = m('MULTIPLY', m('MULTIPLY', m('LESS_THAN', dlt, zs.outputs["Y"]), m('LESS_THAN', hz, zs.outputs["Z"])), m('GREATER_THAN', hz, 1.0))
    dl = N.new("GeometryNodeDeleteGeometry"); dl.name = "CLEAR_del"; dl.domain = 'INSTANCE'
    L(last, dl.inputs["Geometry"]); L(inside, dl.inputs["Selection"]); L(dl.outputs[0], out.inputs[0])
    return True


def set_clear(spec):
    """b40: spec = None or dict(eye=(x, y), az=deg, half=deg, r=m)"""
    z = _zone()
    if not spec:
        z.scale = (1e-6, 1e-6, 1e-6)                                       # (not 0: a singular matrix)
    else:
        x, y = spec["eye"]; z.location = (x, y, 0.0)
        z.scale = (math.radians(spec["az"]), math.radians(spec.get("half", 12.0)), float(spec.get("r", 150.0)))
    z.update_tag()
    for ln in TREE_LAYERS:
        o = bpy.data.objects.get(f"BAY_Flora_{ln}")
        if o is not None:
            o.update_tag()


_zn = _zone(); _n = sum(add_clear(bpy.data.node_groups.get(f"BAY_GN_{_l}"), _zn) for _l in TREE_LAYERS)
print("clear_fix:", _n, "tree layers can open a sector")
