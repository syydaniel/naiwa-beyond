"""Render one Act 1 / Act 2 shot from the WORK COPY blend/a12_work.blend (the main naiwa_beyond.blend is never
touched: it stays open in the Blender GUI). env: SCENE, CAM, F0, F1 (inclusive), OUT dir, PRE="a.py;b.py" (set-up
scripts run in memory), SWAP="old.png=new.png;..." (image paths swapped by file name, in memory), PCT (default 100),
STEP (default 1). Frames -> OUT/f_####.png (resume-safe)."""
import bpy, os
sc = bpy.data.scenes[os.environ["SCENE"]]
if bpy.context.window:
    bpy.context.window.scene = sc
for pre in [p for p in os.environ.get("PRE", "").split(";") if p]:          # shot set-up scripts (b-roll cameras etc.),
    src = open(pre).read().replace("bpy.context.window.scene = sc", "(bpy.context.window.__setattr__('scene', sc) if bpy.context.window else None)")
    exec(src, {"__name__": "__pre__"}); print("PRE", pre, flush=True)                # run in memory only, never saved
cam = bpy.data.objects[os.environ["CAM"]]; sc.camera = cam
for m in sc.timeline_markers:                                            # camera-bound markers would switch the camera back
    m.camera = None
for pair in [p for p in os.environ.get("SWAP", "").split(";") if "=" in p]:
    old, new = pair.split("=")
    for im in bpy.data.images:
        if os.path.basename(im.filepath) == old:
            im.filepath = im.filepath.replace(old, new); im.reload(); print("SWAP", im.name, "->", im.filepath, flush=True)
sc.render.resolution_percentage = int(os.environ.get("PCT", "100"))
out = os.environ["OUT"]; os.makedirs(out, exist_ok=True)
f0, f1, st = int(os.environ["F0"]), int(os.environ["F1"]), int(os.environ.get("STEP", "1"))
for f in range(f0, f1 + 1, st):
    p = f"{out}/f_{f:04d}.png"
    if os.path.exists(p):
        continue
    sc.frame_set(f); sc.render.filepath = p
    bpy.ops.render.render(write_still=True, scene=sc.name)
print("SHOT DONE", sc.name, cam.name, f0, f1, flush=True)
