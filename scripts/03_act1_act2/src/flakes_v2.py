"""Curled mud flakes, rebuilt with variation (straight Voronoi edges, one thickness and one colour read as paper). Same
three patches as broll_v2 (FG / Mid / Boat, same cells), with: ragged outlines (each edge broken into short jittered
steps, a bite out of some), asymmetric curl (one side lifts more), thickness 6-14 mm per plate (solidify vertex group), a
per-plate value shift (attribute "plate" in BR2_Flake), seated on the scan-displaced floor. Re-runnable."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
src = open("~/Movies/NAIWA_BEYOND/src/broll_v2.py").read()
exec("def voronoi_cells" + src.split("def voronoi_cells")[1].split("\ndef mud_flakes")[0])
dg = bpy.context.evaluated_depsgraph_get()
pb = bpy.data.objects["BR_PondBed"].evaluated_get(dg); pme = pb.to_mesh()
GT = BVHTree.FromPolygons([pb.matrix_world @ v.co for v in pme.vertices], [tuple(p.vertices) for p in pme.polygons]); pb.to_mesh_clear()
def ground_z(x, y):
    h = GT.ray_cast(Vector((x, y, 5.0)), Vector((0, 0, -1)))
    return h[0].z if h[0] is not None else 0.0
boat = bpy.data.objects["BR_Boat"]; bl = boat.matrix_world.translation.copy()
vdir = Vector((0.55, 0.835, 0)).normalized(); right = Vector((vdir.y, -vdir.x, 0))
CAM0 = bl - vdir * 5.6 + right * 0.35
fg = CAM0 + vdir * 1.8 - right * 0.05
yaw0 = math.atan2(vdir.y, vdir.x)
SPEC = [("BR2_FlakesFG", fg, 1.0, 0.75, 70, yaw0, 3, 0.045, 0.95), ("BR2_FlakesMid", CAM0 + vdir * 3.2, 2.2, 1.4, 160, yaw0, 4, 0.035, 0.94),
        ("BR2_FlakesBoat", bl - vdir * 0.3, 2.4, 1.6, 130, 0.4, 5, 0.03, 0.94)]
POD = bpy.data.objects["BR2_FallenPod"].matrix_world.translation.copy()      # the fallen pod lies in a gap between plates
for name, center, sx, sy, n, yaw, seed, curl, gap in SPEC:
    o = bpy.data.objects[name]; rot = Matrix.Rotation(yaw, 3, 'Z'); r = random.Random(seed + 101)
    bm = bmesh.new(); thk = bm.verts.layers.deform.verify(); pl = bm.faces.layers.float.new("plate")
    for c, poly in voronoi_cells(Vector((0, 0, 0)), sx, sy, n, seed):
        cw = sum(poly, Vector()) / len(poly)
        wpoly = [center + rot @ v for v in poly]
        if min((Vector((v.x, v.y)) - POD.xy).length for v in wpoly) < 0.16 or (center + rot @ cw - Vector((POD.x, POD.y, center.z))).xy.length < 0.2:
            continue
        # ragged outline: short steps, radial jitter (star-shaped about the centre, so the fan stays valid), the odd bite
        rag = []
        for k in range(len(poly)):
            a, b = poly[k], poly[(k + 1) % len(poly)]; m = max(2, int((b - a).length / 0.025))
            bite = r.random() < 0.18; bc = r.randint(1, m - 1) if m > 2 else 1
            for j in range(m):
                v = a.lerp(b, j / m); f = 1.0 + r.uniform(-0.09, 0.03)
                if bite and abs(j - bc) <= 1: f -= r.uniform(0.12, 0.25) * (1.0 if j == bc else 0.5)
                rag.append(cw + (v - cw) * f)
        k_curl = curl * r.uniform(0.35, 1.6); phi = r.uniform(0, 2 * math.pi); asym = r.uniform(0.2, 0.8)
        tip = Vector((r.uniform(-0.07, 0.07), r.uniform(-0.07, 0.07), 0)); w8 = r.uniform(0.45, 1.0); val = r.uniform(0.0, 1.0)
        cz = None; rings = []
        for t in (0.0, 0.35, 0.6, 0.8, 0.92, 1.0):
            ring = []
            for v in rag:
                q = cw + (v - cw) * gap * t; w = center + rot @ q
                ang = math.atan2((v - cw).y, (v - cw).x); lift = 1.0 + asym * math.cos(ang - phi)
                z = ground_z(w.x, w.y) + 0.010 + k_curl * lift * t ** 2.6 + (q - cw).dot(tip) * 0.6
                vv = bm.verts.new((w.x, w.y, z)); vv[thk][0] = w8; ring.append(vv)
            rings.append(ring)
        L = len(rag)
        for j in range(L):
            f_ = bm.faces.new((rings[0][j], rings[1][j], rings[1][(j + 1) % L])); f_[pl] = val
        for a_, b_ in zip(rings[1:], rings[2:]):
            for j in range(L):
                f_ = bm.faces.new((a_[j], b_[j], b_[(j + 1) % L], a_[(j + 1) % L])); f_[pl] = val
    old = o.data; me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (co.x * 0.7, co.y * 0.7)
    for mt in old.materials: me.materials.append(mt)
    o.data = me; bpy.data.meshes.remove(old)
    if "thk" not in o.vertex_groups: o.vertex_groups.new(name="thk")
    vg = o.vertex_groups["thk"]
    # deform layer index 0 is the first group
    sol = o.modifiers.get("thick"); sol.thickness = 0.014; sol.vertex_group = vg.name; sol.thickness_vertex_group = 0.0
    print(name, len(me.polygons), "faces")
# per-plate value + darker, tan silt on the flake tops
m = bpy.data.materials["BR2_Flake"]; N = m.node_tree.nodes; Ln = m.node_tree.links.new
hs = next(n for n in N if n.type == 'HUE_SAT')
at = N.get("plate_attr") or N.new("ShaderNodeAttribute"); at.name = "plate_attr"; at.attribute_name = "plate"
mr = N.get("plate_mr") or N.new("ShaderNodeMapRange"); mr.name = "plate_mr"; Ln(at.outputs["Fac"], mr.inputs["Value"])
mr.inputs["To Min"].default_value = 0.72; mr.inputs["To Max"].default_value = 0.98; Ln(mr.outputs[0], hs.inputs["Value"])
hs.inputs["Saturation"].default_value = 0.9
# the transom: its own copy of the boat paint, with the planks running across
tr = bpy.data.objects.get("BR4_Transom")
if tr:
    pm = bpy.data.materials["PH_BoatPaint"]; tm = bpy.data.materials.get("PH_BoatPaintTransom")
    if tm: bpy.data.materials.remove(tm)
    tm = pm.copy(); tm.name = "PH_BoatPaintTransom"
    tm.node_tree.nodes["Mapping"].inputs["Rotation"].default_value = (math.radians(90), 0.0, 0.0)
    tr.data.materials.clear(); tr.data.materials.append(tm)
print("flakes v2 done")
