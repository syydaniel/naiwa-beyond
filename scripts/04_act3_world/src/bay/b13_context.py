"""彼岸谷 surroundings: the real 32 km around Saksun (ArcticDEM 32 m) as BAY_TContext, with the 4 km valley window cut out
(overlap tapered under the valley mesh), sea cells pushed down so the sea plane shows; the sea plane grows to 80 km.
Same world frame as b11 (origin = the river mouth into the upper lagoon). Re-runnable."""
import bpy, json, math, numpy as np
R = "~/Movies/NAIWA_BEYOND"
j2 = json.load(open(f"{R}/assets/dem/saksun_2m.json")); jc = json.load(open(f"{R}/assets/dem/saksun_ctx_32m.json"))
v = json.load(open(f"{R}/work/bay/valley.json")); ext = json.load(open(f"{R}/work/bay/terrain_extent.json"))
WL = v["water_level_ellipsoid"]; r0, c0 = v["origin_rc"]
ox = j2["x_min"] + (c0 + 0.5) * j2["res"]; oy = j2["y_max"] - (r0 + 0.5) * j2["res"]
A = np.load(f"{R}/assets/dem/saksun_ctx_32m.npy").astype(np.float32) - WL
res = jc["res"]; H, W = A.shape
xs = jc["x_min"] + (np.arange(W) + 0.5) * res - ox; ys = jc["y_max"] - (np.arange(H) + 0.5) * res - oy
X, Y = np.meshgrid(xs, ys)
gy, gx = np.gradient(A, res); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
sea = (A < 1.5) & (slope < 2.5)
Z = np.where(sea, -30.0, A)
# cut out the 4 km valley window (the far mesh of b11) with a tapered overlap
fx0, fx1, fy0, fy1 = ext["far"]
ov = 2 * res
inside = (X > fx0 + ov) & (X < fx1 - ov) & (Y > fy0 + ov) & (Y < fy1 - ov)
band = (X > fx0) & (X < fx1) & (Y > fy0) & (Y < fy1) & ~inside
Z = np.where(band, Z - 2.0, Z)
inside_f = inside[:-1, :-1] & inside[1:, :-1] & inside[1:, 1:] & inside[:-1, 1:]
sc = bpy.data.scenes["BAY"]
for o in [o for o in bpy.data.objects if o.name == "BAY_TContext"]:
    me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
me = bpy.data.meshes.new("BAY_TContext")
co = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(np.float32)
me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
idx = np.arange(W * H).reshape(H, W)
q = np.stack([idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()], 1)[~inside_f.ravel()]
me.loops.add(len(q) * 4); me.loops.foreach_set("vertex_index", q.ravel().astype(np.int32))
me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", (np.arange(len(q)) * 4).astype(np.int32))
me.polygons.foreach_set("loop_total", np.full(len(q), 4, np.int32))
me.update(calc_edges=True); me.validate(verbose=False)
for an, arr in (("slope", slope), ("sea", sea.astype(np.float32))):
    at = me.attributes.new(an, 'FLOAT', 'POINT'); at.data.foreach_set("value", arr.ravel().astype(np.float32))
me.shade_smooth()
o = bpy.data.objects.new("BAY_TContext", me); bpy.data.collections["BAY_TERRAIN"].objects.link(o)
o.data.materials.append(bpy.data.materials["BAY_TerrainClay"])
seao = bpy.data.objects["BAY_WSea"]; seao.scale = (40000, 40000, 1); seao.location = (0, 0, 0)
for c in bpy.data.cameras:
    c.clip_end = max(c.clip_end, 200000)
print("context: %d verts, x %.0f..%.0f y %.0f..%.0f, sea %.0f%%" % (len(me.vertices), xs.min(), xs.max(), ys.min(), ys.max(), sea.mean() * 100))
bpy.ops.wm.save_mainfile()
