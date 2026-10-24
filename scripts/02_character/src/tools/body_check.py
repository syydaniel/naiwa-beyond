"""Background: render body check views (flanks, bellies) at given frames -> previews/body/<frame>_<view>.png. env BC_FRAMES."""
import bpy, os
from mathutils import Vector
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
for m in list(sc.timeline_markers):
    sc.timeline_markers.remove(m)
OUT = "~/Movies/NAIWA_BEYOND/previews/body"; os.makedirs(OUT, exist_ok=True)
FR = [int(x) for x in os.environ.get("BC_FRAMES", "345,400,470,560,700").split(",")]
sc.render.resolution_percentage = int(os.environ.get("BC_PCT", "30")); sc.eevee.taa_render_samples = 24
for p in [o for o in bpy.data.objects if o.name.startswith("DU_Plate_")]:
    p.hide_render = False
nr, gr = bpy.data.objects["Naiwa_Rig"], bpy.data.objects["Grandpa_Rig"]
cd = bpy.data.cameras.new("BC"); cam = bpy.data.objects.new("BC", cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = 35; cd.clip_start = 0.01
for f in FR:
    sc.frame_set(f); bpy.context.view_layer.update()
    views = {}
    for nm, rig, side in (("N", nr, 1), ("G", gr, -1)):
        T = rig.matrix_world.translation; rw = rig.matrix_world.to_3x3().normalized()
        tgt = T + rw @ Vector((0, 0, 0.6))
        views[f"{nm}_outer"] = (T + rw @ Vector((side * 1.15, -0.45, 0.62)), tgt)
        views[f"{nm}_front3q"] = (T + rw @ Vector((side * 0.7, -1.1, 0.68)), tgt)
    for k, (loc, tgt) in views.items():
        cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f"{OUT}/{f}_{k}.png"
        bpy.ops.render.render(write_still=True)
print("body check done")
