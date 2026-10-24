"""Create blend/a3_bay.blend, the Act 3 world ("彼岸湾"). Scene BAY: Cycles (Metal GPU), 1920x804, 24 fps, AgX.
Run: Blender -b --factory-startup --python src/bay/b00_new.py   (refuses to overwrite an existing file)"""
import bpy, os
R = "~/Movies/NAIWA_BEYOND"; OUT = f"{R}/blend/a3_bay.blend"
if os.path.exists(OUT):
    raise SystemExit("a3_bay.blend exists: not overwriting")
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene; sc.name = "BAY"
sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = 'METAL'; prefs.refresh_devices()
    for d in prefs.devices:
        d.use = True
except Exception as e:
    print("gpu prefs:", e)
sc.render.resolution_x, sc.render.resolution_y = 1920, 804
sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, 240
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'
sc.unit_settings.system = 'METRIC'
sc.cycles.samples = 64; sc.cycles.use_denoising = True
w = bpy.data.worlds.new("BAY_World"); sc.world = w; w.use_nodes = True
for n in ("ENV", "TERRAIN", "WATER", "SKY", "CAST", "SHIPS", "CAMS", "FX"):
    bpy.context.scene.collection.children.link(bpy.data.collections.new(f"BAY_{n}"))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("created", OUT)
