"""Ship rigs. Each ship collection gets one parent empty (BAY_RIG_<coll>) so it moves as one piece; the LOTUS is set
down in the shallow lagoon beside the lava shelf (water ~0.7 m), nose toward the bay mouth (heading 165 deg), so its
hatch (-X side) faces the stream mouth and the waterfall. Other ships parked out of the way (shots place them).
Re-runnable."""
import bpy, json, math
from mathutils import Vector, Matrix
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
if bpy.context.window:
    bpy.context.window.scene = sc
SHIPS = ["L3_Ship_Closed", "L3_Ship_Open", "GP25_Closed", "GP25_Open", "AR10_Mothership_Owned"]
for cn in SHIPS:
    c = bpy.data.collections[cn]; rn = f"BAY_RIG_{cn}"
    e = bpy.data.objects.get(rn)
    if e is None:
        e = bpy.data.objects.new(rn, None); e.empty_display_type = 'ARROWS'; e.empty_display_size = 4
        bpy.data.collections["BAY_SHIPS"].objects.link(e)
    objs = set(c.all_objects)
    bpy.context.view_layer.update()
    for o in objs:
        if o.parent is None:
            mw = o.matrix_world.copy(); o.parent = e; o.matrix_world = mw
    print(cn, "->", rn, len(objs))


def heading_matrix(loc, heading_deg):
    """world matrix for a ship whose nose (+Y local) points to compass heading_deg"""
    return Matrix.Translation(loc) @ Matrix.Rotation(-math.radians(heading_deg), 4, 'Z')


bpy.context.view_layer.update()
x, y = 22.0, 1.0
terr = bpy.data.objects["BAY_Terrain"]                              # terrain only (the sea plane would be hit first)
hit, pos, *_ = terr.ray_cast(Vector((x, y, 200)), Vector((0, 0, -1)))
bed = pos.z if hit else -0.7
print("lagoon bed under the LOTUS: %.2f m" % bed)
lot = bpy.data.objects["BAY_RIG_L3_Ship_Closed"]; lot.matrix_world = heading_matrix(Vector((x, y, bed + 1.10)), 165.0)
op = bpy.data.objects["BAY_RIG_L3_Ship_Open"]; op.matrix_world = lot.matrix_world.copy()
for n, loc in (("BAY_RIG_GP25_Closed", (400, 400, -50)), ("BAY_RIG_GP25_Open", (420, 400, -50)), ("BAY_RIG_AR10_Mothership_Owned", (0, -3000, 1200))):
    bpy.data.objects[n].location = loc
json.dump({"lotus": [x, y, bed + 1.10, 165.0], "lagoon_bed": bed}, open(f"{R}/work/bay/ships.json", "w"), indent=1)
bpy.ops.wm.save_mainfile()
