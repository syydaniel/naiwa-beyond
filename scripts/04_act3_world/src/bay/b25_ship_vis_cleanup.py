"""Removes keyframed / driven VISIBILITY (hide_render, hide_viewport, visible_*) from the ship, mothership and cast
objects in a3_bay.blend. The appended objects carry per-shot visibility keys from the main file; in the bay file the
shot scripts set visibility directly, and animation evaluation would write the keyed values back over it (e.g. a phantom
second ship).
Other animation (doors, lights) is kept. Re-runnable."""
import bpy, os
COLLS = ("L3_Ship_Closed", "L3_Ship_Open", "GP25_Closed", "GP25_Open", "AR10_Mothership_Owned", "NAIWA", "GRANDPA", "GLOBE")
VIS = ("hide_render", "hide_viewport", "visible_camera", "visible_shadow", "visible_diffuse", "visible_glossy")
removed = 0; drv = 0
for cn in COLLS:
    c = bpy.data.collections.get(cn)
    if not c:
        continue
    for o in list(c.all_objects):
        ad = o.animation_data
        if not ad:
            continue
        if ad.action:
            for layer in ad.action.layers:
                for strip in layer.strips:
                    for cb in strip.channelbags:
                        for fc in list(cb.fcurves):
                            if fc.data_path in VIS:
                                cb.fcurves.remove(fc); removed += 1
        for d in list(ad.drivers):
            if d.data_path in VIS:
                ad.drivers.remove(d); drv += 1
print("visibility fcurves removed:", removed, "drivers:", drv)
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
