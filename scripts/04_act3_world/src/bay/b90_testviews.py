"""Test renders of the bay (not saved into the file). env VIEWS=name,... TOD=hour PCT=50 SPP=32 OUTD=work/bay/test
Each view: camera location, target, lens. Uses b02's set_tod via exec of src/bay/tod.py."""
import bpy, os, math, json
from mathutils import Vector
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
if bpy.context.window:
    bpy.context.window.scene = sc
exec(open(f"{R}/src/bay/tod.py").read())
VIEWS = {
    "map": ((0, 200, 1600), "DOWN", 0),
    "g_mouth": ((20, 30, 1.6), (400, 120, 30), 30),
    "g_flat": ((120, 120, 1.6), (-200, -150, 20), 28),
    "g_slope": ((200, 250, 1.8), (-400, -50, 0), 28),
    "g_lagoon": ((-60, 20, 1.0), (100, 150, 20), 32),
    "v_lagoon": ((-160, -40, 2.0), (520, 230, 60), 28),
    "v_flat": ((30, 70, 1.6), (40, 750, 160), 24),
    "v_aerial": ((-700, -420, 380), (200, 300, 40), 24),
    "v_upvalley": ((520, 170, 3.0), (-300, -60, 0), 28),
    "est": ((-120, 8, 2.0), (150, 45, 18), 28),
    "pond": ((40, 112, 8), (35, 0, 4), 32),
    "sea": ((40, -230, 7), (60, 60, 14), 35),
    "planet": ((20, 30, 2), None, 40),
    "sun": ((20, 30, 2), "SUN", 35),
    "fall": ((80, 62, 1.7), (140, 95, 22), 30),
    "bay": ((-60, -20, 2.5), (140, 110, 34), 26),
    "a_stream": ((345, 45, 1.5), (380, 62, 7.5), 30),
    "a_flat": ((-45, 225, 1.5), (-15, 262, 9.0), 28),
    "pond_wide": ((262, 138, 1.7), (205, 186, 45.0), 26),
    "pond_low": ((240, 158, 0.6), (222, 180, 43.6), 32),
    "fall": ((290.5, 121.8, 1.6), (282.5, 125.6, 31.0), 24),
    "fall2": ((301.4, 108.7, 1.4), (283.0, 125.0, 27.0), 20),
    "fall3": ((295.0, 113.5, 1.2), (282.5, 125.8, 30.0), 16),
    "fall_far": ((293.5, 114.5, 1.8), (282.5, 125.6, 31.5), 20),
}
TOD = float(os.environ.get("TOD", "10.5")); PCT = int(os.environ.get("PCT", "50")); SPP = int(os.environ.get("SPP", "32"))
OUTD = os.environ.get("OUTD", f"{R}/work/bay/test"); os.makedirs(OUTD, exist_ok=True)
az, el = set_tod(TOD)
if os.environ.get("DISC"):
    sc.world.node_tree.nodes["BAY_Sky"].sun_disc = True      # test only: is the sky's sun where the lamp is?
exec(open(f"{R}/src/bay/render_profile.py").read()); apply_profile(sc, 'preview')
sc.render.resolution_percentage = PCT; sc.cycles.samples = SPP
for cn in ('NAIWA', 'GRANDPA', 'GLOBE', 'L3_Ship_Closed', 'L3_Ship_Open', 'GP25_Closed', 'GP25_Open', 'AR10_Mothership_Owned'):
    for o in list(bpy.data.collections[cn].all_objects):
        o.hide_render = True
cam = bpy.data.objects.get("BAY_ShotCam")                         # the flora culls against this camera
if cam is None:
    cd = bpy.data.cameras.new("BAY_ShotCam"); cam = bpy.data.objects.new("BAY_ShotCam", cd); sc.collection.objects.link(cam)
cd = cam.data; cd.clip_start = 0.1; cd.clip_end = 200000; cd.type = 'PERSP'; sc.camera = cam
VOLS = [o for o in sc.objects if o.type == 'VOLUME' or o.name in ("BAY_Mist", "BAY_Atmos")]


def cast(origin, direction):
    """scene ray cast that ignores the volume boxes (mist, air, clouds)"""
    keep = [(o, o.hide_viewport) for o in VOLS]
    for o, _ in keep:
        o.hide_viewport = True
    r = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), origin, direction)
    for o, hv in keep:
        o.hide_viewport = hv
    return r
for name in os.environ.get("VIEWS", ",".join(VIEWS)).split(","):
    loc, tgt, lens = VIEWS[name]
    hit, pos, *_ = cast(Vector((loc[0], loc[1], 500.0)), Vector((0, 0, -1)))   # z in VIEWS = height above the ground
    loc = Vector((loc[0], loc[1], (max(pos.z, 0.0) if hit else 0.0) + loc[2])); cam.location = loc; cd.lens = lens
    if tgt == "DOWN":
        cam.location = (loc[0], loc[1], 1600); cd.type = 'ORTHO'; cd.ortho_scale = 1400; cam.rotation_euler = (0, 0, 0)
        sc.render.resolution_x, sc.render.resolution_y = 1400, 1400
        sc.render.filepath = f"{OUTD}/{name}_t{TOD:05.2f}.png"; bpy.ops.render.render(write_still=True)
        sc.render.resolution_x, sc.render.resolution_y = 1920, 804; cd.type = 'PERSP'; print("rendered", name); continue
    if tgt == "SUN":
        d = dir_azel(az, el)
    elif tgt is None:
        d = dir_azel(PLANET_AZ, PLANET_EL)
    else:
        d = (Vector(tgt) - Vector(loc)).normalized()
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    zone = bpy.data.objects.get("BAY_SpriteZone")                    # drifting seeds fill the 60 m in front of the lens
    if zone:
        fw = Vector((d.x, d.y, 0)).normalized() if Vector((d.x, d.y)).length > 1e-3 else Vector((0, 1, 0))
        zone.location = Vector((loc.x, loc.y, 0)) + fw * 28.0; zone.scale = (30, 30, 7)
    if float(os.environ.get("FSTOP", "2.8")) > 0:                    # depth of field on the subject at the frame centre
        hit, hp, *_ = cast(cam.location + d * 0.5, d)
        cd.dof.use_dof = True; cd.dof.focus_object = None; cd.dof.aperture_fstop = float(os.environ.get("FSTOP", "2.8"))
        cd.dof.focus_distance = min(400.0, (hp - cam.location).length) if hit else 400.0
        cd.dof.aperture_blades = 7
    else:
        cd.dof.use_dof = False
    if os.environ.get("MIST"):
        sc["bay_mist"] = float(os.environ["MIST"])
    sc.render.filepath = f"{OUTD}/{name}_t{TOD:05.2f}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", name, "focus %.1f m" % cd.dof.focus_distance if cd.dof.use_dof else "")
