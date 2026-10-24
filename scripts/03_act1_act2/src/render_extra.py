"""Background: render a list of (camera, f0, f1) from the current scene (env EXTRA json, SHOTS = indices in order)
-> frames/v4/A2/<OUTD>/<cam>/f_####.png. Placeholders/no-overwrite so parallel workers share the work."""
import bpy, os, json
sc = bpy.context.scene
L = json.load(open(os.environ["EXTRA"])); OUTD = os.environ["OUTD"]
for m in list(sc.timeline_markers): sc.timeline_markers.remove(m)
order = [int(x) for x in os.environ.get("SHOTS", ",".join(str(i) for i in range(len(L)))).split(",")]
for i in order:
    d = L[i]; cam = bpy.data.objects[d["cam"]]; sc.camera = cam
    sc.frame_start, sc.frame_end = d["f0"], d["f1"]
    out = f"~/Movies/NAIWA_BEYOND/frames/v4/A2/{OUTD}/{d['cam']}"; os.makedirs(out, exist_ok=True)
    sc.render.filepath = f"{out}/f_"
    print("SHOT", d, flush=True); bpy.ops.render.render(animation=True)
print("EXTRA DONE")
