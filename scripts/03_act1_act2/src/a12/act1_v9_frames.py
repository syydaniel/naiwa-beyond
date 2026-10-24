"""Act 1 frame set for the edit: one symlinked directory per shot in frames/v5/A1_edit (+ the same shots.json as
frames/v4/A1), read by src/assemble_act1_v4.py through ACT1_FRAMES. Assembly rule per shot, first match wins:
frames/v6/A1 if it holds every cut frame; frames/v5/A1 if the shot exists there (it must then hold every cut frame,
else the script stops); frames/v8/A1 if it holds every cut frame; else frames/v4/A1. Frame-level holds (HOLD) go
through a per-frame symlink directory in frames/v5/A1_fix. The departure shot (Dust 665-760, replacing shot 16 through
edit.json) comes from the first complete one of frames/v7/A1, frames/v6/A1 and frames/v5/A1; while none is complete,
edit.json is removed."""
import json, os
R = "~/Movies/NAIWA_BEYOND"; V4, V5, OUT = f"{R}/frames/v4/A1", f"{R}/frames/v5/A1", f"{R}/frames/v5/A1_edit"
os.makedirs(OUT, exist_ok=True)
shots = json.load(open(f"{V4}/shots.json")); json.dump(shots, open(f"{OUT}/shots.json", "w"), indent=1)
# the seed macro (shot 12) opens with a 2-frame focus snap (521 soft, 522 softer, 523 sharp): hold 523
HOLD = {"12_CAM_A1_seed": {521: 523, 522: 523}}
for sh in shots:
    d = f"{sh['i']:02d}_{sh['cam']}"
    V8 = f"{R}/frames/v8/A1"                   # Grandpa giving Naiwa the globe as animated by src/handover_v3.py (no hand or globe cuts through Grandpa)
    v8ok = os.path.isdir(f"{V8}/{d}") and all(os.path.exists(f"{V8}/{d}/f_{f:04d}.png") for f in range(sh["f0"], sh["f1"] + 1))
    src = f"{V5}/{d}" if os.path.isdir(f"{V5}/{d}") else (f"{V8}/{d}" if v8ok else f"{V4}/{d}")   # v5 if present, else v8 if complete, else v4
    V6 = f"{R}/frames/v6/A1"                   # shots with the moving storm wall (s_storm_flow.py): win when complete
    if os.path.isdir(f"{V6}/{d}") and all(os.path.exists(f"{V6}/{d}/f_{f:04d}.png") for f in range(sh["f0"], sh["f1"] + 1)):
        src = f"{V6}/{d}"
    if src.startswith(V5):                       # a v5 shot must cover the whole cut
        miss = [f for f in range(sh["f0"], sh["f1"] + 1) if not os.path.exists(f"{src}/f_{f:04d}.png")]
        if miss:
            raise SystemExit(f"{d}: {len(miss)} frames missing in v5 ({miss[:3]}...)")
    if d in HOLD:                                # frame-level holds (a per-frame symlink dir in frames/v5/A1_fix)
        fx = f"{R}/frames/v5/A1_fix/{d}"; os.makedirs(fx, exist_ok=True)
        for f in range(sh["f0"], sh["f1"] + 1):
            p = f"{fx}/f_{f:04d}.png"
            if os.path.lexists(p):
                os.unlink(p)
            os.symlink(f"{os.path.realpath(src)}/f_{HOLD[d].get(f, f):04d}.png", p)
        src = fx
    dst = f"{OUT}/{d}"
    if os.path.islink(dst):
        os.unlink(dst)
    os.symlink(src, dst); print(d, "<-", "fix" if d in HOLD else ("v6" if "/v6/" in src else ("v5" if src.startswith(V5) else ("v8" if "/v8/" in src else "v4"))))
# the departure (Naiwa walks out toward the rocket, looks back at Grandpa: src/a12/render_depart.py) replaces
# S05a (shot 16, Grandpa alone); S04 (Naiwa's close-up) ends right after Grandpa's line. Only when every frame exists.
DEP = (f"{R}/frames/v7/A1/16b_CAM_S05a_depart" if all(os.path.exists(f"{R}/frames/v7/A1/16b_CAM_S05a_depart/f_{f:04d}.png") for f in range(665, 761)) else None) or (f"{R}/frames/v6/A1/16b_CAM_S05a_depart" if all(os.path.exists(f"{R}/frames/v6/A1/16b_CAM_S05a_depart/f_{f:04d}.png") for f in range(665, 761)) else f"{R}/frames/v5/A1/16b_CAM_S05a_depart")   # first complete of v7 (the globe held clear of his belly), v6, else v5
ej = f"{OUT}/edit.json"
if all(os.path.exists(f"{DEP}/f_{f:04d}.png") for f in range(665, 761)):
    json.dump({"trim": {"15": [701, 746]}, "replace": {"16": {"dir": DEP, "f0": 665, "f1": 760}},
               "mix": "audio/act1_v5_mix.wav", "L04": 790}, open(ej, "w"), indent=1)
    print("edit.json: departure shot in (S04 701-746, departure 665-760 replaces S05a)")
elif os.path.exists(ej):
    os.remove(ej); print("edit.json removed: departure frames incomplete")

