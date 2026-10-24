"""Load with --python on every render of naiwa_beyond.blend: per-frame settings that cannot be keyframed.
Only writes a property when its value actually changes (re-setting EEVEE volume settings every frame crashes
EEVEE in render_read_result during animation renders)."""
import bpy


def _act1_volume_range(scn, *_):
    if scn.name != "Dust":
        return
    f = scn.frame_current
    far = 761 <= f <= 860                      # launch shots see the Mantaflow cloud ~270 m away
    vs, ve = (60.0, 900.0) if far else (0.2, 250.0)
    ee = scn.eevee
    if abs(ee.volumetric_start - vs) > 1e-3:
        ee.volumetric_start = vs
    if abs(ee.volumetric_end - ve) > 1e-3:
        ee.volumetric_end = ve


bpy.app.handlers.frame_change_pre[:] = [h for h in bpy.app.handlers.frame_change_pre if getattr(h, "__name__", "") != "_act1_volume_range"]
bpy.app.handlers.frame_change_pre.append(_act1_volume_range)
print("render hooks loaded")
