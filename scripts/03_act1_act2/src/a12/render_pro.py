"""The Prologue shots from the WORK COPY (blend/a12_work.blend) through src/render_prologue.py, with PRE scripts run
in memory first (never saved). env PRE="a.py;b.py", TAA (EEVEE samples, tests only), plus everything render_prologue.py
reads: SHOTS, HANDLE, FRAMES, PCT, OUTDIR, FR. Run: Blender -b blend/a12_work.blend --python src/a12/render_pro.py"""
import bpy, os
R = "~/Movies/NAIWA_BEYOND"
if bpy.context.window:
    bpy.context.window.scene = bpy.data.scenes["Prologue"]
for pre in [p for p in os.environ.get("PRE", "").split(";") if p]:
    exec(open(pre).read(), {"__name__": "__pre__"}); print("PRE", pre, flush=True)
if os.environ.get("TAA"):
    bpy.data.scenes["Prologue"].eevee.taa_render_samples = int(os.environ["TAA"])
if os.environ.get("RESUME") == "1":                                 # existing frames are kept (restart-safe)
    bpy.data.scenes["Prologue"].render.use_overwrite = False; bpy.data.scenes["Prologue"].render.use_placeholder = False
exec(open(f"{R}/src/render_prologue.py").read(), {"__name__": "__main__"})
