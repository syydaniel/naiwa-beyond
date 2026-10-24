"""Background: render the Prologue shots with handles -> frames/v4/PRO/<NN>_<camera>/f_####.png
env SHOTS (comma list of indices), HANDLE, FRAMES (comma list: test stills instead), PCT, OUTDIR, FR ("a-b": only these
frames of the shot). Each shot sees ONLY its own backplate (PRO_Plate_<i>) and only P1 gets the aerial haze: the plates
are keyed visible over their shot + handles, so otherwise the P1 storm plate would still be up in the first 24 frames
of P2 (a background jump at 241)."""
import bpy, os
pro = bpy.data.scenes["Prologue"]; bpy.context.window.scene = pro
HANDLE = int(os.environ.get("HANDLE", "24")); PCT = int(os.environ.get("PCT", "100"))
OUT = os.environ.get("OUTDIR", "~/Movies/NAIWA_BEYOND/frames/v4/PRO")
for n in ("DU_GroundFar", "DU_Ground", "DU_HeroLotus_Pod", "DU_HeroLotus_PodDrop", "HERO_Seed", "DU_HeroLotus", "LA_Pebbles"):
    o = bpy.data.objects.get(n)
    if o:
        if o.animation_data:
            o.animation_data_clear()
        o.hide_render = True
# dead stalks right in front of the village lens read as a grey hose: clear the first 4 m of the P3 camera path
c3 = bpy.data.objects.get("CAM_P3")
if c3:
    from mathutils import Vector
    pts = []
    for f in (385, 470, 560):
        pro.frame_set(f); pts.append(c3.matrix_world.translation.copy())
    for o in bpy.data.collections["BROLL_A1"].objects:
        if o.name.startswith("DU_Lotus") and min((o.matrix_world.translation - p).length for p in pts) < 4.5:
            o.hide_render = True
marks = sorted([(m.frame, m.camera) for m in pro.timeline_markers if m.camera], key=lambda t: t[0])
SH = [(f0, (marks[i + 1][0] - 1 if i + 1 < len(marks) else 560), c) for i, (f0, c) in enumerate(marks)]
pro.timeline_markers.clear()
pro.render.resolution_percentage = PCT
PLATES = [o for o in bpy.data.objects if o.name.startswith("PRO_Plate_")]


def only_plate(i):
    for o in PLATES:
        ad = o.animation_data
        if ad and ad.action:
            for L in ad.action.layers:
                for st in L.strips:
                    for cb in st.channelbags:
                        for fc in cb.fcurves:
                            if fc.data_path.startswith("hide"):
                                fc.mute = True
        vis = o.name == f"PRO_Plate_{i}"
        o.hide_render = not vis; o.hide_viewport = not vis
    cg = pro.compositing_node_group                  # the P1 aerial haze is also keyed on through 240 (P1 + handle)
    gn = cg.nodes.get("PRO_HAZE_gain") if cg else None
    if gn:
        ad = cg.animation_data
        if ad and ad.action:
            for L in ad.action.layers:
                for st in L.strips:
                    for cb in st.channelbags:
                        for fc in cb.fcurves:
                            if "PRO_HAZE_gain" in fc.data_path:
                                fc.mute = True
        gn.inputs[1].default_value = 1.0 if i == 0 else 0.0


if os.environ.get("FRAMES"):
    for f in [int(x) for x in os.environ["FRAMES"].split(",")]:
        i_, cam = [(k, c) for k, (f0, f1, c) in enumerate(SH) if f0 <= f <= f1][0]; pro.camera = cam; only_plate(i_)
        pro.frame_set(f); pro.render.filepath = f"{OUT}/test_{f:04d}.png"
        bpy.ops.render.render(write_still=True)
else:
    ONLY = [int(x) for x in os.environ["SHOTS"].split(",")] if os.environ.get("SHOTS") else range(len(SH))
    for i in ONLY:
        f0, f1, cam = SH[i]; pro.camera = cam; only_plate(i)
        d = f"{OUT}/{i:02d}_{cam.name}"; os.makedirs(d, exist_ok=True)
        pro.frame_start, pro.frame_end = max(1, f0 - HANDLE), f1 + HANDLE
        if os.environ.get("FR"):
            a_, b_ = (int(x) for x in os.environ["FR"].split("-"))
            pro.frame_start, pro.frame_end = max(pro.frame_start, a_), min(pro.frame_end, b_)
        pro.render.filepath = f"{d}/f_"; print("PRO SHOT", i, cam.name, pro.frame_start, pro.frame_end, flush=True)
        bpy.ops.render.render(animation=True)
print("PROLOGUE DONE")
