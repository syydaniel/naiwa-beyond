"""Act 1 launch vehicle: the LOTUS herself rides the booster, Energia-Buran style, so the ship that leaves the dry lake
is the ship of Acts 2-3. The fairing of b_launch.py (LA_Fairing, which would hide the payload) is hidden; the booster
gets an ogive nose; SHIP2 (collection instance) is mounted on the booster's -X side, nose up, belly to the booster on
three struts, its right flank (lotus emblem) toward the village. Everything is a child of LAUNCH_ROOT (the keyed
lift-off carries it). Run after b_launch.py (and shots_act1.py). Re-runnable."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
LC = bpy.data.collections["LAUNCH"]; root = bpy.data.objects["LAUNCH_ROOT"]
for o in [o for o in LC.objects if o.name.startswith("LA2_")]: bpy.data.objects.remove(o, do_unlink=True)
fair = bpy.data.objects.get("LA_Fairing")
if fair: fair.hide_render = True; fair.hide_viewport = True
boost = bpy.data.objects["LA_Booster"]
R_B, TOP = 2.2, 30.0                                           # booster radius, top (root-local z)
# ogive nose cone in the booster's paint
bm = bmesh.new(); prof = [(R_B * (1 - (i / 16) ** 1.6) ** 0.55 + 0.001, TOP + 6.0 * i / 16) for i in range(17)]
segs = 64; rings = []
for r, z in prof:
    rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z)) for k in range(segs)])
for a, b in zip(rings, rings[1:]):
    for k in range(segs): bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
me = bpy.data.meshes.new("LA2_Nose"); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
for m in boost.data.materials: me.materials.append(m)
nose = bpy.data.objects.new("LA2_Nose", me); LC.objects.link(nose); nose.parent = root
# the ship: nose (+Y) up, top (+Z) to -X (away from the booster), so its right flank (+X) faces -Y, the village side
ship = bpy.data.objects.new("LA2_Lotus", None); LC.objects.link(ship); ship.parent = root
ship.instance_type = 'COLLECTION'; ship.instance_collection = bpy.data.collections["SHIP2"]
Rm = Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0)))               # columns: images of local x, y, z
ship.matrix_basis = Matrix.Translation((-(R_B + 1.13 + 0.35), 0.0, TOP - 7.1 + 1.5)) @ Rm.to_4x4()
# three struts belly -> booster
mst = next((m for m in bpy.data.materials if m.name.startswith("LA_Steel") or m.name == "M_LA_Steel"), None)
for k, (dz, dy) in enumerate(((-4.5, 0.0), (1.0, 1.1), (1.0, -1.1))):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.16, radius2=0.16, depth=0.55)
    sm = bpy.data.meshes.new(f"LA2_Strut{k}"); bm.to_mesh(sm); bm.free()
    if mst: sm.materials.append(mst)
    st = bpy.data.objects.new(f"LA2_Strut{k}", sm); LC.objects.link(st); st.parent = root
    st.location = (-(R_B + 0.2), dy, TOP - 7.1 + 1.5 + dz); st.rotation_euler = (0.0, math.radians(90), 0.0)
print("launch v2: LOTUS on the booster; fairing hidden")
