"""The red lotus emblem on the LOTUS: each emblem is a 48 x 48 grid (UVs kept) shrinkwrapped onto SHIP2_Hull 1.5 mm
off the skin, so it lies on the panel and wraps over the bend like paint (a flat quad off a hull side that bends under
it sticks out past the hull edge). Material: painted (roughness 0.5, the image's own wear, alpha), no glossy plastic.
Re-runnable."""
import bpy, bmesh
hull = bpy.data.objects["SHIP2_Hull"]
for n in ("SHIP2_EmblemL", "SHIP2_EmblemR"):
    o = bpy.data.objects[n]; me = o.data
    if len(me.vertices) <= 4:
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=47, use_grid_fill=True)
        bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    sw = o.modifiers.get("onhull") or o.modifiers.new("onhull", 'SHRINKWRAP')
    sw.target = hull; sw.wrap_method = 'NEAREST_SURFACEPOINT'; sw.wrap_mode = 'OUTSIDE_SURFACE'; sw.offset = 0.0015
m = bpy.data.materials["M3_Emblem"]; N = m.node_tree.nodes
b = next(x for x in N if x.type == 'BSDF_PRINCIPLED')
b.inputs["Roughness"].default_value = 0.5; b.inputs["Specular IOR Level"].default_value = 0.4
if "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value = 0.0
m.surface_render_method = 'DITHERED'
# placement: the port windows run along z ~1.5 (every 0.8 m); the clear panel is the near-vertical
# side between them and the dark belly. Centre each emblem there, 1.2 m tall, plane aligned to the hull normal found by
# a ray from outside (in a temp scene where the ship collection is evaluated)
from mathutils import Vector
tmp = bpy.data.scenes.get("TMP_ShipCheck") or bpy.data.scenes.new("TMP_ShipCheck")
if "SHIP2" not in [c.name for c in tmp.collection.children]: tmp.collection.children.link(bpy.data.collections["SHIP2"])
prev = bpy.context.window.scene; bpy.context.window.scene = tmp; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
root = bpy.data.objects["SHIP2_ROOT"]; Ri = root.matrix_world.inverted()
for n, sx in (("SHIP2_EmblemL", -1.0), ("SHIP2_EmblemR", 1.0)):
    o = bpy.data.objects[n]
    C = root.matrix_world @ Vector((0.0, 0.25, 0.80))
    ok, loc, nrm, idx, ob, mw = tmp.ray_cast(dg, C + root.matrix_world.to_3x3() @ Vector((sx * 5.0, 0, 0)), root.matrix_world.to_3x3() @ Vector((-sx, 0, 0)))
    if not ok: print(n, "no hull hit"); continue
    lp = Ri @ loc; ln = (Ri.to_3x3() @ nrm).normalized()
    o.location = lp + ln * 0.01
    import math
    tilt = math.atan2(ln.z, abs(ln.x))                              # keep ship_v3's convention: L (0, +tilt, 0), R (0, -tilt, 0)
    o.rotation_euler = (0.0, -sx * tilt, 0.0)
    o.scale = (0.63, 0.63, 0.63)
    print(n, "at", tuple(round(v, 2) for v in lp), "normal", tuple(round(v, 2) for v in ln))
bpy.context.window.scene = prev
print("emblems shrink-wrapped onto the hull")
