"""Act 1 shots from the WORK COPY (blend/a12_work.blend; the main naiwa_beyond.blend is never touched) through the
per-shot logic of src/render_shots_act1.py (plates, ground, b-roll, motes, catchlight rig, shots.json).
env: PRE="a.py;b.py" set-up scripts run in memory first (never saved); PCT (default 100); TAA (EEVEE samples override,
tests only); then everything render_shots_act1.py reads: SHOTS, HANDLE, ACT1_OUT, FRAMES + TESTDIR, RESUME.
Run as: Blender -b blend/a12_work.blend --python src/render_hooks.py --python src/a12/render_a1.py"""
import bpy, os
R = "~/Movies/NAIWA_BEYOND"
for pre in [p for p in os.environ.get("PRE", "").split(";") if p]:
    exec(open(pre).read(), {"__name__": "__pre__"}); print("PRE", pre, flush=True)
sc = bpy.data.scenes["Dust"]
sc.render.resolution_percentage = int(os.environ.get("PCT", "100"))
if os.environ.get("TAA"):
    sc.eevee.taa_render_samples = int(os.environ["TAA"])
exec(open(f"{R}/src/render_shots_act1.py").read(), {"__name__": "__main__"})
