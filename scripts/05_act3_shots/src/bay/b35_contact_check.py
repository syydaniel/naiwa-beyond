"""Contact / clipping check for the cast in every 'bay' shot, run before rendering. For each character
placed by the shot: the lowest point of each foot (toe + foot bones' ends, world) vs the ground under it (> 3 cm floating
or < -4 cm sunk is flagged); hands inside the own body (distance from the hand bone to the body centre axis below the body
radius); the two characters' bodies overlapping (centre distance < 0.5 m). Prints a table; non-zero exit is not used.
env ONLY=..."""
import bpy, json, math, os
from mathutils import Vector, Matrix
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
exec(open(f"{R}/src/bay/tod.py").read())
exec(open(f"{R}/src/bay/shots_v2.py").read())
ST = json.load(open(f"{R}/work/bay/staging.json"))
ONLY = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
terr = bpy.data.objects["BAY_Terrain"]; bed = bpy.data.objects.get("BAY_PondBed"); water = bpy.data.objects.get("BAY_PondWater"); P = ST["POND"]
exec(open(f"{R}/src/bay/stage_lib.py").read())
issues = 0


def foot_report(rig):
    out = []
    for side in ("L", "R"):
        pts = [rig.matrix_world @ rig.pose.bones[f"toe.{side}"].tail, rig.matrix_world @ rig.pose.bones[f"foot.{side}"].head]
        low = min(pts, key=lambda p: p.z)
        g = ground(low.x, low.y); out.append((side, round(low.z - g, 3)))
    return out


for s in SHOTS:
    if s["kind"] != "bay" or (ONLY and s["id"] not in ONLY):
        continue
    set_pond_stage(s.get("pond", 1))
    l3 = s.get("l3")
    park("L3_Ship_Open", ST["L3"]["x"], ST["L3"]["y"])
    bpy.context.view_layer.update()
    place_actor(naiwa, "NAIWA", s.get("naiwa")); place_actor(grandpa, "GRANDPA", s.get("grandpa")); sync_interactors()
    bpy.context.view_layer.update()
    for nm, rig, spec in (("naiwa", naiwa, s.get("naiwa")), ("grandpa", grandpa, s.get("grandpa"))):
        if not spec:
            continue
        fr = foot_report(rig)
        flags = [f"{sd}:{d:+.3f}" for sd, d in fr if d > 0.03 or d < -0.04]
        hips = rig.matrix_world @ rig.pose.bones["hips"].head
        for side in ("L", "R"):
            h = rig.matrix_world @ rig.pose.bones[f"hand.{side}"].head
            dxy = math.hypot(h.x - hips.x, h.y - hips.y)
            if dxy < 0.22 and abs(h.z - (hips.z + 0.15)) < 0.35:
                flags.append(f"hand.{side} in body ({dxy:.2f} m)")
        if flags:
            issues += 1
        print("CHECK", s["id"], nm, "feet", fr, "FLAGS: " + ", ".join(flags) if flags else "ok")
    if s.get("naiwa") and s.get("grandpa"):
        d = (naiwa.matrix_world.translation - grandpa.matrix_world.translation).length
        print("CHECK", s["id"], "distance naiwa-grandpa %.2f m" % d, "OVERLAP" if d < 0.5 else "")
print("CHECK done, shots with flags:", issues)
