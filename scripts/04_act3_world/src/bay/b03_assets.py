"""Append the cast and the ships from the main project (copies; the main file is only read).
Naiwa, Grandpa, the globe, the LOTUS (closed + open-hatch variants from Act 3), Grandpa's lander (GP25 closed/open),
the mothership (KBS_Ship_C based). Animation on the appended rigs is cleared (each Act 3 shot gets its own actions).
The root objects of every appended collection are written to work/bay/asset_roots.json; placement is done by
b05_place.py (ship rigs) and b20_staging.py (story positions).
Re-runnable: skips collections that are already here."""
import bpy, json, math
from mathutils import Vector
R = "~/Movies/NAIWA_BEYOND"; MAIN = f"{R}/blend/naiwa_beyond.blend"
sc = bpy.data.scenes["BAY"]
if bpy.context.window:
    bpy.context.window.scene = sc
LAY = json.load(open(f"{R}/work/bay/layout.json"))
WANT = {"NAIWA": "BAY_CAST", "GRANDPA": "BAY_CAST", "GLOBE": "BAY_CAST", "L3_Ship_Closed": "BAY_SHIPS", "L3_Ship_Open": "BAY_SHIPS",
        "GP25_Closed": "BAY_SHIPS", "GP25_Open": "BAY_SHIPS", "AR10_Mothership_Owned": "BAY_SHIPS"}
need = [c for c in WANT if c not in bpy.data.collections]
if need:
    with bpy.data.libraries.load(MAIN, link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c in need]
    for c in dst.collections:
        bpy.data.collections[WANT[c.name]].children.link(c)
        print("appended", c.name, len(c.all_objects))


def roots(coll):
    objs = set(coll.all_objects)
    return [o for o in objs if o.parent is None or o.parent not in objs]


for rn in ("Naiwa_Rig", "Grandpa_Rig"):
    r = bpy.data.objects.get(rn)
    if r and r.animation_data:
        r.animation_data.action = None
        for p in r.pose.bones:
            p.location = (0, 0, 0); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = (1, 0, 0, 0); p.scale = (1, 1, 1)
for o in list(bpy.data.collections["GLOBE"].all_objects):
    o.animation_data_clear()
# report the roots so the shot scripts can place things
info = {}
for cn in WANT:
    c = bpy.data.collections[cn]; rs = roots(c)
    info[cn] = [(o.name, tuple(round(v, 2) for v in o.location), o.parent.name if o.parent else None) for o in rs][:6]
    print(cn, "roots:", info[cn][:4])
json.dump(info, open(f"{R}/work/bay/asset_roots.json", "w"), indent=1)
bpy.ops.wm.save_mainfile()
