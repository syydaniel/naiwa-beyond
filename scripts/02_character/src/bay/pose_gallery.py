"""Pose gallery for clipping checks (CPU, not saved): Naiwa / Grandpa in every procedural pose, front and side, lifted
600 m above the sea so nothing else is in the shot. -> work/space/poses/<rig>_<pose>_<view>.png and a contact sheet.
env ONLY=naiwa|grandpa, POSES=reset,crouch_mouth,..."""
import bpy, math, os
from mathutils import Vector, Matrix
R = "~/Movies/NAIWA_BEYOND"; OUT = f"{R}/work/space/poses"; os.makedirs(OUT, exist_ok=True)
sc = bpy.data.scenes["BAY"]; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get("SPP", "16"))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 640, 420, 100
sc.render.film_transparent = False
for o in sc.objects:                                                        # only the actors + lights render
    if o.type in ('MESH', 'VOLUME', 'CURVES', 'EMPTY') and not o.name.startswith(("Naiwa", "Grandpa")):
        o.hide_render = True
for c in ("NAIWA", "GRANDPA"):
    for o in bpy.data.collections[c].all_objects:
        o.hide_render = False
if os.environ.get("RIGFIX", "1") == "1":
    exec(open(f"{R}/src/bay/rig_fix.py").read())
_pz = {}; exec(open(f"{R}/src/bay/poses.py").read(), _pz)
_ac = {}; exec(open(f"{R}/src/bay/arm_clear.py").read(), _ac)
CLEAR = os.environ.get("CLEAR", "1") == "1"
BODY = {"naiwa": "Naiwa_Body", "grandpa": "Grandpa_Body"}
naiwa = bpy.data.objects["Naiwa_Rig"]; grandpa = bpy.data.objects["Grandpa_Rig"]
for rg in (naiwa, grandpa):
    if rg.animation_data:
        rg.animation_data.action = None
naiwa.location = (0, 0, 600); grandpa.location = (40, 0, 600); naiwa.rotation_euler = (0, 0, 0); grandpa.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update()
print('RIGS', naiwa.parent, tuple(naiwa.matrix_world.translation), tuple(naiwa.scale), naiwa.rotation_mode)
cam = bpy.data.objects["BAY_ShotCam"]; sc.camera = cam; cam.data.lens = 50; cam.data.dof.use_dof = False; cam.data.clip_start = 0.05
sun = bpy.data.objects["BAY_Sun"]; sun.rotation_euler = (math.radians(50), 0, math.radians(30)); sun.data.energy = 4.0
sc.view_settings.exposure = 0.0
POSE = {
    "reset": lambda r: _pz["reset"](r),
    "crouch_mouth": lambda r: _pz["crouch"](r, 1.0, "mouth"),
    "crouch_water": lambda r: _pz["crouch"](r, 1.0, "water"),
    "kneel": lambda r: _pz["kneel"](r, 0.8),
    "sit": lambda r: _pz["sit"](r),
    "carry": lambda r: _pz["carry"](r),
    "drink": lambda r: _pz["drink"](r, 1.0),
    "drink13": lambda r: _pz["drink"](r, 1.3),
    "drink16": lambda r: _pz["drink"](r, 1.6),
}
only = os.environ.get("ONLY", "naiwa,grandpa").split(",")
for bn in ("Naiwa_Body", "Grandpa_Body"):                                  # test overrides for the shoulder smoothing
    cs = bpy.data.objects[bn].modifiers["JointSmooth"]
    if os.environ.get("CSF"): cs.factor = float(os.environ["CSF"])
    if os.environ.get("CSI"): cs.iterations = int(os.environ["CSI"])
POLE_OUT = float(os.environ.get("POLE_OUT", "0"))
TAG = os.environ.get("TAG", "")


def poles_out(r):
    if not POLE_OUT:
        return
    for sd, sx in (("L", 1), ("R", -1)):
        pb = r.pose.bones[f"elbow_pole.{sd}"]; M = pb.matrix.copy(); M.translation = M.translation + Vector((POLE_OUT * sx, 0.01, 0)); pb.matrix = M
    bpy.context.view_layer.update()
names = os.environ.get("POSES", ",".join(POSE)).split(",")
for who, rg in (("naiwa", naiwa), ("grandpa", grandpa)):
    if who not in only:
        continue
    base = rg.matrix_world.translation.copy()
    for pn in names:
        POSE[pn](rg); bpy.context.view_layer.update(); poles_out(rg)
        if CLEAR:
            print('CLEAR', who, pn, _ac['clear_arms'](rg, bpy.data.objects[BODY[who]]), flush=True)
        c = base + Vector((0, 0, 0.5))
        for view, d in (("front", Vector((0.25, -2.6, 0.25))), ("side", Vector((2.6, 0.2, 0.25)))):   # the rig faces local -Y
            cam.location = c + d; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = f"{OUT}/{who}_{pn}_{view}{TAG}.png"; bpy.ops.render.render(write_still=True)
            print("POSE", who, pn, view, flush=True)
