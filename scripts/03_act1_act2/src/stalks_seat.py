"""Seat every dead lotus stalk (DU_Lotus* curves) in the ground: base 4 cm below the highest ground surface under it
(unseated, the P2 pond stalks stand 18-30 cm in the air). Ground = BR_PondBed + the mud flakes (evaluated in
the Prologue, where the pond's scan displacement runs) and DU_Ground / DU_GroundFar (evaluated in Dust). Pods are
parented to their stalks and follow. Prints the moves. Re-runnable (idempotent within 5 mm)."""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def bvhs(scene, names, frame=300):
    bpy.context.window.scene = bpy.data.scenes[scene]; bpy.data.scenes[scene].frame_set(frame); dg = bpy.context.evaluated_depsgraph_get(); out = []
    for n in names:
        o = bpy.data.objects.get(n)
        if not o: continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); M = ev.matrix_world
        if len(me.polygons): out.append((n, BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])))
        ev.to_mesh_clear()
    return out
prev = bpy.context.window.scene
G = bvhs("Prologue", ["BR_PondBed", "BR2_FlakesFG", "BR2_FlakesMid", "BR2_FlakesBoat"]) + bvhs("Dust", ["DU_Ground", "DU_GroundFar"])
moved = []
for o in [o for o in bpy.data.objects if o.name.startswith("DU_Lotus") and o.type == 'CURVE']:
    sp = o.data.splines[0]; lb = sp.bezier_points[0].co if sp.type == 'BEZIER' else sp.points[0].co.xyz
    b = o.matrix_world @ lb
    hits = [(h[0].z, n) for n, t in G for h in [t.ray_cast(b + Vector((0, 0, 3.0)), Vector((0, 0, -1)))] if h[0] is not None]
    if not hits: continue
    gz, gn = max(hits)
    dz = (gz - 0.04) - b.z
    if abs(dz) > 0.005:
        if o.parent: o.matrix_world = __import__("mathutils").Matrix.Translation((0, 0, dz)) @ o.matrix_world
        else: o.location.z += dz
        moved.append((round(dz, 3), o.name, gn))
bpy.context.window.scene = prev
moved.sort()
print("stalks seated:", len(moved), "| biggest drops", moved[:6], "| biggest lifts", moved[-4:])
