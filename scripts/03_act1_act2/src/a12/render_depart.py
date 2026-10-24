"""Render the Act 1 departure shot through CAM_S05a on Dust frames DEP_F0..760 (PRE src/a12/s_depart.py sets up the walk).
Visibility exactly as render_shots_act1.py does for shot 16 (CAM_S05a). env: PCT (default 100), TAA (EEVEE samples),
DEP_FRAMES ("a-b" range or "a,b,c" list; default DEP_F0-760), OUTD (default frames/v5/A1/16b_CAM_S05a_depart).
Run: Blender -b blend/a12_work.blend --python src/render_hooks.py --python src/a12/render_depart.py (the main blend is
never touched; nothing is saved)."""
import bpy, os
R = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R}/src/a12/s_depart.py").read(), {"__name__": "__pre__"})
if os.environ.get("STORMFLOW") == "1":                                # the storm wall plate moves (s_storm_flow.py)
    exec(open(f"{R}/src/a12/s_storm_flow.py").read(), {"__name__": "__pre__"})
if os.environ.get("LEAVESFLAT", "1") == "1":                           # the dry leaves lie on the lake bed (s_leaves_flat.py)
    exec(open(f"{R}/src/a12/s_leaves_flat.py").read(), {"__name__": "__pre__"})
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
sc.render.resolution_percentage = int(os.environ.get("PCT", "100"))
if os.environ.get("TAA"):
    sc.eevee.taa_render_samples = int(os.environ["TAA"])
cam = bpy.data.objects["CAM_S05a"]; I = 16
for m in list(sc.timeline_markers):                                  # camera-binding markers would switch to S04 / the
    sc.timeline_markers.remove(m)                                   # Grandpa close-up on these frames


def fcurves_of(idb):
    ad = idb.animation_data; out = []
    if ad and ad.action:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    return out


def force_visible(o, vis):
    if any(t in o.name for t in ("_LOD1", "_LOD2", "_LOD3")):
        vis = False
    for fc in fcurves_of(o):
        if fc.data_path in ("hide_render", "hide_viewport"):
            fc.mute = True
    o.hide_render = not vis; o.hide_viewport = not vis


for p in [o for o in bpy.data.objects if o.name.startswith("DU_Plate_")]:
    force_visible(p, p.name.endswith("_" + cam.name) and p.name.split("_")[2] == f"{I:02d}")
for o in [bpy.data.objects[n] for n in ("DU_Ground", "DU_GroundFar")] + [o for o in bpy.data.collections["LAUNCH"].all_objects
          if o.type == 'MESH' and o.name.startswith(("LA_Leg", "LA_Rung", "LA_X", "LA_Pad", "LA_Tower", "LA_Arm"))]:
    force_visible(o, True)
for n in ("S5B_Plate", "S5B_Trail"):
    if bpy.data.objects.get(n):
        force_visible(bpy.data.objects[n], False)
if bpy.data.objects.get("LA_Pebbles"):
    force_visible(bpy.data.objects["LA_Pebbles"], False)
for n_ in ("DU_MotesGN", "DU_Motes"):
    if bpy.data.objects.get(n_):
        force_visible(bpy.data.objects[n_], True)
for o in [o for cn in ("BROLL_A1", "BROLL_A1_V2", "BROLL_A1_SIM") if bpy.data.collections.get(cn) for o in bpy.data.collections[cn].all_objects]:
    force_visible(o, False)
rig = bpy.data.objects.get("EYE_RIG_Dust")
if rig:
    for fc in fcurves_of(rig):
        fc.mute = True
    for c in rig.constraints:
        c.influence = 1.0 if c.target == cam else 0.0
for o in (bpy.data.objects["Naiwa_Rig"],):                        # Naiwa is hidden after 760 in the edit's timeline
    for fc in fcurves_of(o):
        if fc.data_path in ("hide_render", "hide_viewport"):
            fc.mute = True
    o.hide_render = False
sc.camera = cam
F0 = int(os.environ.get("DEP_F0", "665"))
spec = os.environ.get("DEP_FRAMES", f"{F0}-760")
frames = list(range(int(spec.split("-")[0]), int(spec.split("-")[1]) + 1)) if "-" in spec else [int(x) for x in spec.split(",")]
OUT = os.environ.get("OUTD", f"{R}/frames/v5/A1/16b_CAM_S05a_depart"); os.makedirs(OUT, exist_ok=True)
for f in frames:
    p = f"{OUT}/f_{f:04d}.png"
    if os.path.exists(p) and os.environ.get("RESUME", "1") == "1":
        continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print("DEPART frame", f, flush=True)
print("DEPART DONE", len(frames), flush=True)
