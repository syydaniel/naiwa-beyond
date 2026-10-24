"""Background (EEVEE, run with --python src/render_hooks.py first): what Grandpa's eye sees of the launch, from REF_EyeCam
(made by src/eye_reflect.py), as linear HDR frames for the eye material. -> frames/eyerefl/r_####.exr
env RF_FRAMES ("795-862" or a comma list)."""
import bpy, os
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
R_ = "~/Movies/NAIWA_BEYOND"; OUT = f"{R_}/frames/eyerefl"; os.makedirs(OUT, exist_ok=True)
spec = os.environ.get("RF_FRAMES", "795-862")
FR = list(range(int(spec.split("-")[0]), int(spec.split("-")[1]) + 1)) if "-" in spec else [int(x) for x in spec.split(",")]


def fcurves_of(idb):
    ad = idb.animation_data; out = []
    if ad and ad.action:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    return out


for m in list(sc.timeline_markers):
    sc.timeline_markers.remove(m)
for o in bpy.data.objects:                         # per-shot camera cards are not part of the real surroundings
    if o.name.startswith(("DU_Plate_", "S5B_Plate", "S5B_Trail")):
        for fc in fcurves_of(o):
            if fc.data_path in ("hide_render", "hide_viewport"):
                fc.mute = True
        o.hide_render = True
for n in ("DU_Ground", "DU_GroundFar"):            # ground and tower are always there from his eye
    o = bpy.data.objects.get(n)
    if o:
        for fc in fcurves_of(o):
            if fc.data_path in ("hide_render", "hide_viewport"):
                fc.mute = True
        o.hide_render = False
for n in ("Grandpa_Body", "Grandpa_Lid", "Grandpa_Lid.001", "Grandpa_Eye", "Grandpa_Eye.001", "Grandpa_Whisker.L", "Grandpa_Whisker.R"):
    o = bpy.data.objects.get(n)
    if o:
        o.visible_camera = False                   # the camera sits on his cornea
sc.camera = bpy.data.objects["REF_EyeCam"]
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1024, 512, 100
sc.eevee.taa_render_samples = 32
sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'
sc.render.image_settings.exr_codec = 'ZIP'
sc.render.use_compositing = False                   # linear scene light, no grade or glare
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
for f in FR:
    sc.frame_set(f)
    sc.render.filepath = f"{OUT}/r_{f:04d}.exr"
    bpy.ops.render.render(write_still=True)
    print("RF", f, flush=True)
print("EYE REFLECT FRAMES DONE")
