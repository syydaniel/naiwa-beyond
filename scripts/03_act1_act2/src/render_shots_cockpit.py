"""Background: render the Cockpit scene's shots (Act 2) from their own cameras with handles, for the edit in Resolve.
env RANGE=f0-f1 (markers inside it are the shots, default 1201-1440), SHOTS=comma list of shot indices (default all,
in that order: parallel workers start on different shots), HANDLE (default 12).
-> frames/v4/A2/<f0>_<camera>/f_####.png (global frame numbers). Per-shot cheats: the headrest is a wild wall in 7c."""
import bpy, os, json
sc = bpy.data.scenes["Cockpit"]; bpy.context.window.scene = sc
HANDLE = int(os.environ.get("HANDLE", "12"))
R0, R1 = map(int, os.environ.get("RANGE", "1201-1440").split("-"))
OUT = "~/Movies/NAIWA_BEYOND/frames/v4/A2"
marks = sorted([(m.frame, m.camera) for m in sc.timeline_markers if m.camera and R0 <= m.frame <= R1], key=lambda t: t[0])
SH = [(f0, (marks[i + 1][0] - 1 if i + 1 < len(marks) else R1), c) for i, (f0, c) in enumerate(marks)]
ONLY = [int(x) for x in os.environ["SHOTS"].split(",")] if os.environ.get("SHOTS") else range(len(SH))
os.makedirs(OUT, exist_ok=True)
json.dump([dict(i=i, f0=f0, f1=f1, cam=c.name) for i, (f0, f1, c) in enumerate(SH)], open(f"{OUT}/shots_{R0}_{R1}.json", "w"), indent=1)
for m in list(sc.timeline_markers):
    sc.timeline_markers.remove(m)


def fcurves_of(idb):
    ad = idb.animation_data; out = []
    if ad and ad.action:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    return out


def force_visible(o, vis):
    for fc in fcurves_of(o):
        if fc.data_path in ("hide_render", "hide_viewport"):
            fc.mute = True
    o.hide_render = not vis; o.hide_viewport = not vis


rig = bpy.data.objects.get("EYE_RIG_Cockpit"); hr = bpy.data.objects.get("CP2_Headrest")
if os.environ.get("EXTRA"):                       # empty shots / alternates: [{cam, f0, f1}] rendered over their own ranges
    SH = [(d["f0"], d["f1"], bpy.data.objects[d["cam"]]) for d in json.load(open(os.environ["EXTRA"]))]
    ONLY = [int(x) for x in os.environ["SHOTS"].split(",")] if os.environ.get("SHOTS") else range(len(SH))
    HANDLE = 0
for i in ONLY:
    f0, f1, cam = SH[i]
    if hr:
        force_visible(hr, cam.name != "CAM_7c")
    if rig:
        for fc in fcurves_of(rig):
            fc.mute = True
        for c in rig.constraints:
            c.influence = 1.0 if c.target == cam else 0.0
    sc.camera = cam
    a, b = f0 - HANDLE, f1 + HANDLE
    d = f"{OUT}/{f0}_{cam.name}"; os.makedirs(d, exist_ok=True)
    sc.frame_start, sc.frame_end = a, b
    sc.render.filepath = f"{d}/f_"
    print(f"SHOT {i} {cam.name} {a}-{b} (cut {f0}-{f1})", flush=True)
    bpy.ops.render.render(animation=True)
print("ALL SHOTS DONE")
