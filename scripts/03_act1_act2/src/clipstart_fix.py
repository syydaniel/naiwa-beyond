"""Depth precision: every Act 1 / Prologue camera gets its clip_start from the focus distance at mid-shot:
>= 1.5 m -> 5 cm, 0.4-1.5 m -> 2 cm, closer -> 1 cm (with a 5 mm clip_start, surfaces closer than ~10 cm z-fight at
100-270 m: booster bands, ground layers). Run after cams_act1.py (cams_act1 calls it at the end)."""
import bpy
for scn in ("Dust", "Prologue"):
    sc = bpy.data.scenes[scn]
    marks = sorted([(m.frame, m.camera) for m in sc.timeline_markers if m.camera], key=lambda t: t[0])
    for i, (f0, c) in enumerate(marks):
        f1 = marks[i + 1][0] - 1 if i + 1 < len(marks) else f0 + 60
        sc.frame_set((f0 + f1) // 2); d = c.data
        if d.dof.use_dof and d.dof.focus_object:
            fd = (d.dof.focus_object.matrix_world.translation - c.matrix_world.translation).length
        elif d.dof.use_dof:
            fd = d.dof.focus_distance
        else:
            fd = 10.0
        d.clip_start = 0.05 if fd >= 1.5 else (0.02 if fd >= 0.4 else 0.01)
        print(f"{scn:9s} {c.name:24s} focus {fd:7.2f} m -> clip_start {d.clip_start}")
