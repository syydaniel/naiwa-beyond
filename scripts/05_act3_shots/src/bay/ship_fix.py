"""Runtime fixes for the landers (exec'd by stage_lib; the .blend is not changed):
1. The lotus emblem is a planar projection inside the shared hull material (M3_TilesWhite / AR10_M3_TilesWhite), so on
   its own it also prints on the greeble boxes in front of the hull (a doubled lotus) and wraps over steps and the
   curved bottom. It is painted only on objects carrying the custom property emblem = 1 (the hulls) and only where the
   surface faces sideways (object-space |normal.x| > 0.9).
2. The airlock spill light stands outside the hull at 9 W and turns the open doorway into a glowing white box around
   whoever stands in it; as an area light at belly height it also cuts a hard horizontal line across them: off (the
   inner airlock light still makes the doorway glow).
3. The hull materials use tex/emblem/lotus_emblem_v3.png (src/bay/emblem_mask3.py: almond petals with convex sides and
   soft points, the outer pair flaring; ogee-pointed petals read as a spiky dark leaf up close). env NOEMBLEM3=1 keeps
   the emblem image stored in the .blend."""
import bpy


def _emblem_gate(mat):
    if mat is None or mat.get("emblem_gate_v1"):
        return False
    nt = mat.node_tree; N, L = nt.nodes, nt.links.new
    paint = N.get("EMB2_paint")
    if paint is None:
        return False
    src = paint.inputs[0].links[0].from_socket if paint.inputs[0].is_linked else None
    if src is None:
        return False
    at = N.new("ShaderNodeAttribute"); at.attribute_type = 'OBJECT'; at.attribute_name = "emblem"
    geo = N.new("ShaderNodeNewGeometry"); vt = N.new("ShaderNodeVectorTransform"); vt.vector_type = 'NORMAL'
    vt.convert_from = 'WORLD'; vt.convert_to = 'OBJECT'; L(geo.outputs["Normal"], vt.inputs[0])
    sx = N.new("ShaderNodeSeparateXYZ"); L(vt.outputs[0], sx.inputs[0])
    ab = N.new("ShaderNodeMath"); ab.operation = 'ABSOLUTE'; L(sx.outputs["X"], ab.inputs[0])
    side = N.new("ShaderNodeMapRange"); L(ab.outputs[0], side.inputs["Value"]); side.inputs["From Min"].default_value = 0.88; side.inputs["From Max"].default_value = 0.96
    g1 = N.new("ShaderNodeMath"); g1.operation = 'MULTIPLY'; L(at.outputs["Fac"], g1.inputs[0]); L(side.outputs["Result"], g1.inputs[1])
    g2 = N.new("ShaderNodeMath"); g2.operation = 'MULTIPLY'; L(src, g2.inputs[0]); L(g1.outputs[0], g2.inputs[1])
    L(g2.outputs[0], paint.inputs[0]); mat["emblem_gate_v1"] = True
    return True


n_mat = sum(_emblem_gate(bpy.data.materials.get(m)) for m in ("M3_TilesWhite", "AR10_M3_TilesWhite"))
n_hull = 0
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.endswith("SHIP2_Hull"):
        o["emblem"] = 1.0; n_hull += 1
n_emb3 = 0
if __import__("os").environ.get("NOEMBLEM3") != "1":
    _e3 = bpy.data.images.load("~/Movies/NAIWA_BEYOND/tex/emblem/lotus_emblem_v3.png", check_existing=True)
    _e3.colorspace_settings.name = "Non-Color"
    for _mn in ("M3_TilesWhite", "AR10_M3_TilesWhite"):
        _m = bpy.data.materials.get(_mn)
        for _nn in ("EMB2_imgL", "EMB2_imgR"):
            _nd = _m.node_tree.nodes.get(_nn) if _m else None
            if _nd is not None and _nd.image is not _e3:
                if _nd.image is not None:
                    _e3.colorspace_settings.name = _nd.image.colorspace_settings.name   # same colour space as the image it replaces
                _nd.image = _e3; n_emb3 += 1
# Emblem size (m) and centre height on the hull. The vertical side ends at the shoulder (~z 1.12, where the side-facing
# gate fades the paint) and petal tips above it are cut off flat: 1.0 m centred at z 0.73 puts the tips at ~1.05 and the
# lowest petals at ~0.36, all on the flat side.
EMB_SIZE, EMB_Z = 1.0, 0.73
n_fit = 0
if __import__("os").environ.get("NOEMBLEM3") != "1":
    for _mn in ("M3_TilesWhite", "AR10_M3_TilesWhite"):
        _m = bpy.data.materials.get(_mn)
        if _m is None or _m.get("emblem_fit_v1"):
            continue
        _N = _m.node_tree.nodes
        for _sd in ("L", "R"):
            _dz = _N.get(f"EMB2_dz{_sd}"); _v = _N.get(f"EMB2_v{_sd}"); _u = _N.get(f"EMB2_u{_sd}")
            if _dz is None or _v is None or _u is None:
                continue
            _dz.inputs[1].default_value = EMB_Z
            _v.inputs[1].default_value = 1.0 / EMB_SIZE
            _u.inputs[1].default_value = (1.0 / EMB_SIZE) * (1.0 if _u.inputs[1].default_value > 0 else -1.0)
            n_fit += 1
        _m["emblem_fit_v1"] = True
n_light = 0
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.name.endswith("AirlockSpill"):
        o.data.energy = 0.0; n_light += 1          # an area light at belly height cuts a hard line across whoever stands there
print("ship_fix: emblem gated in", n_mat, "materials,", n_hull, "hulls; spill lights", n_light, "; emblem v3 in", n_emb3, "nodes; fitted below the shoulder in", n_fit)
