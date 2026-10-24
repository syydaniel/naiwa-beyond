"""Background: render every Act 1 shot from its own camera with handles (HANDLE frames before/after the cut) for the edit
in Resolve. Per-shot visibility (plates, ground, tower, pebbles, sky card) is forced for the whole extended range.
-> frames/v4/A1/<NN>_<camera>/f_####.png (global frame numbers). env SHOTS=comma list of NN to render (default all), HANDLE."""
import bpy, os
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
HANDLE = int(os.environ.get("HANDLE", "24"))
ONLY = [int(x) for x in os.environ["SHOTS"].split(",")] if os.environ.get("SHOTS") else None
OUT = os.environ.get("ACT1_OUT", "~/Movies/NAIWA_BEYOND/frames/v4/A1")
if os.environ.get("RESUME") == "1":
    sc.render.use_overwrite = False
    sc.render.use_placeholder = False
marks = sorted([(m.frame, m.camera) for m in sc.timeline_markers if m.camera], key=lambda t: t[0])
SH = [(f0, (marks[i + 1][0] - 1 if i + 1 < len(marks) else 960), c) for i, (f0, c) in enumerate(marks)]
import json
os.makedirs(OUT, exist_ok=True)
json.dump([dict(i=i, f0=f0, f1=f1, cam=c.name) for i, (f0, f1, c) in enumerate(SH)], open(f"{OUT}/shots.json", "w"), indent=1)
for m in list(sc.timeline_markers):
    sc.timeline_markers.remove(m)


def fcurves_of(idb):
    ad = idb.animation_data
    out = []
    if ad and ad.action:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    return out


def force_visible(o, vis):
    if any(t in o.name for t in ("_LOD1", "_LOD2", "_LOD3")):   # the scans are placed with all LODs on top of each other
        vis = False
    for fc in fcurves_of(o):
        if fc.data_path in ("hide_render", "hide_viewport"):
            fc.mute = True
    o.hide_render = not vis; o.hide_viewport = not vis


plates = [o for o in bpy.data.objects if o.name.startswith("DU_Plate_")]
ground = [bpy.data.objects[n] for n in ("DU_Ground", "DU_GroundFar")]
tower = [o for o in bpy.data.collections["LAUNCH"].all_objects if o.type == 'MESH' and o.name.startswith(("LA_Leg", "LA_Rung", "LA_X", "LA_Pad", "LA_Tower", "LA_Arm"))]
peb = bpy.data.objects.get("LA_Pebbles"); skycard = [bpy.data.objects[n] for n in ("S5B_Plate", "S5B_Trail") if bpy.data.objects.get(n)]
rig = bpy.data.objects.get("EYE_RIG_Dust")
BROLL = [o for cn in ("BROLL_A1", "BROLL_A1_V2", "BROLL_A1_SIM") if bpy.data.collections.get(cn)
         for o in bpy.data.collections[cn].all_objects]          # the opening sets: never in the story shots (the 2.4 km sky
                                                                 # shot would see the three huts as black dots against the clouds)
for i in (ONLY if ONLY else range(len(SH))):                 # in the given order: parallel workers start on different shots
    f0, f1, cam = SH[i]
    sky = cam.name == "CAM_S05b_sky"
    for p in plates:
        force_visible(p, p.name.endswith("_" + cam.name) and p.name.split("_")[2] == f"{i:02d}")
    for o in ground + tower:
        force_visible(o, not sky)
    for o in skycard:
        force_visible(o, sky)
    if peb:
        force_visible(peb, cam.name == "CAM_A1_ground")
    for n_ in ("DU_MotesGN", "DU_Motes"):                    # 1 mm motes a few metres off a 190 mm lens read as glitter
        if bpy.data.objects.get(n_):
            force_visible(bpy.data.objects[n_], cam.name != "CAM_A1_pad_tele")
    for o in BROLL:
        force_visible(o, cam.name in ("CAM_A1_pond", "CAM_A1_huts"))
    if rig:                                          # catchlight rides with this camera for the whole range
        for fc in fcurves_of(rig):
            fc.mute = True
        for c in rig.constraints:
            c.influence = 1.0 if c.target == cam else 0.0
    sc.camera = cam
    if os.environ.get("FRAMES"):                     # test stills: FRAMES=comma list (must lie in this shot), TESTDIR
        td = os.environ.get("TESTDIR", f"{OUT}/test"); os.makedirs(td, exist_ok=True)
        for f in [int(x) for x in os.environ["FRAMES"].split(",") if x and f0 <= int(x) <= f1]:
            sc.frame_set(f); sc.render.filepath = f"{td}/{cam.name}_{f:04d}.png"; bpy.ops.render.render(write_still=True)
        continue
    a, b = max(1, f0 - HANDLE), min(1000, f1 + HANDLE)
    d = f"{OUT}/{i:02d}_{cam.name}"; os.makedirs(d, exist_ok=True)
    sc.frame_start, sc.frame_end = a, b
    sc.render.filepath = f"{d}/f_"
    print(f"SHOT {i:02d} {cam.name} {a}-{b} (cut {f0}-{f1})", flush=True)
    bpy.ops.render.render(animation=True)
print("ALL SHOTS DONE")
