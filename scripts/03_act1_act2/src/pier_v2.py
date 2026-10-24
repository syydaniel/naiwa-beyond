"""The scanned pier, assembled from the Poly Haven modular_wooden_pier: two straight deck sections (01 + 03, 2.5 m wide,
3.3 m each) chained along the pier line (P_far -> P_near), from the bank out over the dry pond; the asset is a tidal
pier (deck 2.6 m up), so it is sunk until the deck stands ~0.85 m above the pond floor (the posts go on down into the
mud); the outer section has broken from the inner one and slumped 10 deg, its end in the mud; a few of its loose planks
lie below. Shifted sideways off the moored boat until nothing overlaps. Re-runnable."""
import bpy, math
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
col = bpy.data.collections["BROLL_A1_V2"]; LIB = bpy.data.collections["PH_LIB"]
bpy.context.window.scene = bpy.data.scenes["Prologue"]; bpy.context.scene.frame_set(300)
for o in [o for o in col.objects if o.name.startswith(("BR4_Pier", "modular_wooden_pier"))]:
    bpy.data.objects.remove(o, do_unlink=True)
src = {o["ph_src"] if "ph_src" in o else o.name.split(".")[0]: o for o in LIB.objects if o.get("ph_id") == "modular_wooden_pier"}
P_far, P_near = Vector((48.85, 34.0, 0)), Vector((46.15, 28.15, 0))
dirv = (P_near - P_far).normalized(); perp = Vector((-dirv.y, dirv.x, 0))
yaw = math.atan2(dirv.x, -dirv.y)                                  # local -Y (the section's length) along the pier
DECK, WANT = 2.6, 0.58                                             # asset deck height; wanted deck height at the bank end
dg = bpy.context.evaluated_depsgraph_get()
def bvh(o):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); M = o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); ev.to_mesh_clear(); return t
boat = [bvh(o) for o in bpy.data.objects if o.name.startswith("BR4_") and o.type in ('MESH', 'CURVE') and o.parent and o.parent.name == "BR4_Boat"]
def build(shift):
    for o in [o for o in col.objects if o.name.startswith(("BR4_Pier", "modular_wooden_pier"))]:
        bpy.data.objects.remove(o, do_unlink=True)
    root = bpy.data.objects.new("BR4_Pier", None); col.objects.link(root)
    root.location = P_far + perp * shift + Vector((0, 0, WANT - DECK))
    root.rotation_euler = Euler((math.radians(-1.5), 0, yaw))     # a little lower toward the pond
    parts = []
    for k, (nm, tilt) in enumerate((("modular_wooden_pier_section_01", 0.0), ("modular_wooden_pier_section_03", -10.0))):
        hinge = bpy.data.objects.new(f"BR4_PierHinge{k}", None); col.objects.link(hinge); hinge.parent = root
        hinge.location = (0.0, -3.38 * k - 0.33, DECK); hinge.rotation_euler = (math.radians(tilt), 0, 0)
        c = src[nm].copy(); col.objects.link(c); c.parent = hinge
        c.matrix_parent_inverse = Matrix.Identity(4); c.location = (-0.95, 0.0, -DECK)       # section's far edge (y=+0.33) at the hinge
        parts.append(c)
    pl = src["modular_wooden_pier_planks"].copy(); col.objects.link(pl); pl.parent = root     # boards fallen from the break
    pl.location = (-0.6, -6.2, DECK - WANT - 0.85); pl.rotation_euler = (math.radians(4), math.radians(-6), 0.5); parts.append(pl)
    bpy.context.view_layer.update(); dg.update()
    return parts
shift = 0.0
for it in range(30):
    parts = build(shift)
    hit = any(bvh(p).overlap(b) for p in parts for b in boat)
    if not hit: break
    shift += 0.12
print("pier v2: two sections + fallen boards; sideways shift off the boat", round(shift, 2), "m")
