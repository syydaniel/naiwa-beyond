"""彼岸谷 real terrain in blend/a3_bay.blend from assets/dem/valley_fields.npz (src/bay/dem_fields.py).
Origin = where the main river enters the upper lagoon of Saksun (Faroe Islands, ArcticDEM v4.1 2 m); x grid-east,
y grid-north, z above the lagoon surface (sea level), metres.
BAY_Terrain: hero zone at the native 2 m (x -700..700, y -500..900); BAY_TFar: the whole 4 km window at 8 m with the hero
zone removed except a 3-cell overlap that sits 0.5 m lower (no seam); BAY_WSea: the water plane at z 0.
Vertex attributes: slope, flow, curv, wet, depth, water (used by the terrain shader and the scatter).
Removes any existing terrain and water objects (BAY_T*, BAY_W*) first. Re-runnable."""
import bpy, json, math, numpy as np
R = "~/Movies/NAIWA_BEYOND"
F = np.load(f"{R}/assets/dem/valley_fields.npz")
sc = bpy.data.scenes["BAY"]
if bpy.context.window:
    bpy.context.window.scene = sc
CT = bpy.data.collections["BAY_TERRAIN"]; CW = bpy.data.collections["BAY_WATER"]
for o in [o for o in bpy.data.objects if o.name.startswith(("BAY_T", "BAY_W"))]:
    me = o.data if o.type == 'MESH' else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


def grid_mesh(name, xs, ys, Z, attrs, keep_face=None, coll=CT):
    ny, nx = Z.shape
    X, Y = np.meshgrid(xs, ys)
    me = bpy.data.meshes.new(name)
    co = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(np.float32)
    me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
    idx = np.arange(nx * ny).reshape(ny, nx)
    q = np.stack([idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()], 1)
    if keep_face is not None:
        q = q[keep_face.ravel()]
    me.loops.add(len(q) * 4); me.loops.foreach_set("vertex_index", q.ravel().astype(np.int32))
    me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", (np.arange(len(q)) * 4).astype(np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(q), 4, np.int32))
    me.update(calc_edges=True); me.validate(verbose=False)
    for an, arr in attrs.items():
        at = me.attributes.new(an, 'FLOAT', 'POINT'); at.data.foreach_set("value", arr.ravel().astype(np.float32))
    me.shade_smooth()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o


KEYS = ("slope", "flow", "curv", "wet", "depth", "water", "talus")
# hero zone: ys run north -> south in the arrays (row 0 = north)
hero = grid_mesh("BAY_Terrain", F["hx"], F["hy"], F["h_z"], {k: F[f"h_{k}"] for k in KEYS})
# far zone: drop faces fully inside the hero rectangle (minus a 3-cell overlap), lower the overlap a little
fx, fy, fz = F["fx"], F["fy"], F["f_z"].copy()
x0, x1, y0, y1 = float(F["hx"].min()), float(F["hx"].max()), float(F["hy"].min()), float(F["hy"].max())
step = float(fx[1] - fx[0]); ov = 3 * step
FX, FY = np.meshgrid(fx, fy)
inside_v = (FX > x0 + ov) & (FX < x1 - ov) & (FY > y0 + ov) & (FY < y1 - ov)
overlap_v = (FX > x0) & (FX < x1) & (FY > y0) & (FY < y1) & ~inside_v
dist_in = np.minimum.reduce([FX - x0, x1 - FX, FY - y0, y1 - FY])          # metres inside the hero rectangle
fz = np.where(overlap_v, fz - 0.6 * np.clip(dist_in / ov, 0, 1), fz)          # ramps under the hero mesh, no step
inside_f = inside_v[:-1, :-1] & inside_v[1:, :-1] & inside_v[1:, 1:] & inside_v[:-1, 1:]
far = grid_mesh("BAY_TFar", fx, fy, fz, {k: F[f"f_{k}"] for k in KEYS}, keep_face=~inside_f)
# water plane (the lagoon and the sea arm), big enough for the whole window
import bmesh
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
me = bpy.data.meshes.new("BAY_WSea"); bm.to_mesh(me); bm.free()
sea = bpy.data.objects.new("BAY_WSea", me); CW.objects.link(sea)
sea.scale = (2600, 2600, 1); sea.location = ((fx.min() + fx.max()) / 2, (fy.min() + fy.max()) / 2, 0.0)
# temporary clay so the meshes render until the terrain shader (b12) is applied
def mat(name, rgb, rough=0.85, transmission=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission; b.inputs["IOR"].default_value = 1.333
    return m
for o in (hero, far):
    o.data.materials.append(mat("BAY_TerrainClay", (0.16, 0.17, 0.12)))
sea.data.materials.append(mat("BAY_WaterClay", (0.02, 0.10, 0.10), 0.05, 1.0))
json.dump(dict(hero=[x0, x1, y0, y1], far=[float(fx.min()), float(fx.max()), float(fy.min()), float(fy.max())]),
          open(f"{R}/work/bay/terrain_extent.json", "w"))
print("terrain: hero %d verts, far %d verts; hero x %.0f..%.0f y %.0f..%.0f" % (len(hero.data.vertices), len(far.data.vertices), x0, x1, y0, y1))
bpy.ops.wm.save_mainfile()
