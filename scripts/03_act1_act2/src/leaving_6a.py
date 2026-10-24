"""Scene 'Leaving' (shot 6a): the Lotus climbs away from the dying home planet.
The planet (HOME_PLANET, radius 3000 units) fills the lower half; the sun stands low beyond the terminator, so the home
world is a wide lit crescent of ochre deserts and dust storms. The ship starts 18 m from the lens and burns away into the
black until it is a single star. 961-1152 (8 s) + 12-frame handles. Run after home_planet.py. Re-runnable."""
import bpy, math, bmesh
from mathutils import Vector, Matrix
R_ = "~/Movies/NAIWA_BEYOND"
F0, F1, HD = 961, 1152, 12
sc = bpy.data.scenes.get("Leaving") or bpy.data.scenes.new("Leaving")
bpy.context.window.scene = sc
ap = bpy.data.scenes["Approach"]
sc.render.engine = ap.render.engine; sc.render.resolution_x, sc.render.resolution_y = 1920, 804; sc.render.fps = 24
sc.view_settings.view_transform = ap.view_settings.view_transform; sc.view_settings.look = ap.view_settings.look
sc.render.use_motion_blur = True; sc.eevee.taa_render_samples = 64; sc.eevee.use_raytracing = True
sc.frame_start, sc.frame_end = F0 - HD, F1 + HD
col = bpy.data.collections.get("LEAVING") or bpy.data.collections.new("LEAVING")
for c in (col, bpy.data.collections["HOME_PLANET"]):
    if c.name not in [x.name for x in sc.collection.children]:
        sc.collection.children.link(c)
for o in list(col.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def new(name, data=None, parent=None):
    o = bpy.data.objects.new(name, data); col.objects.link(o)
    if parent: o.parent = parent
    return o


# sky: stars + the galaxy band, no wormhole
w = bpy.data.worlds.get("W_Leaving")
if w is None:
    w = bpy.data.worlds.new("W_Leaving"); w.use_nodes = True
nt = w.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.pi)
env = N.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(f"{R_}/tex/sky_home_mw.exr", check_existing=True)
bg = N.new("ShaderNodeBackground"); out = N.new("ShaderNodeOutputWorld")
lp = N.new("ShaderNodeLightPath"); gm = N.new("ShaderNodeMapRange"); gm.inputs["To Min"].default_value = 0.3; gm.inputs["To Max"].default_value = 2.0
L(tc.outputs["Generated"], mp.inputs[0]); L(mp.outputs[0], env.inputs[0]); L(env.outputs[0], bg.inputs[0])
L(lp.outputs["Is Camera Ray"], gm.inputs[0]); L(gm.outputs[0], bg.inputs["Strength"]); L(bg.outputs[0], out.inputs[0])
sc.world = w
RP = 3000.0
SUN = None                                                          # set below from the camera frame
_d0 = Vector((1.0, 0.0, 0.0)); _o0 = Vector((0.0, -1.0, 0.0)); _r0 = _d0.cross(_o0).normalized()
SUN = (_o0 * 0.45 + _r0 * 0.70 + _d0 * 0.55).normalized()          # toward the sun: high on the right, a little ahead (raking light)
sun = new("LV_Sun", bpy.data.lights.new("LV_Sun", 'SUN')); sun.data.energy = 3.4; sun.data.color = (1.0, 0.9, 0.78)
sun.data.angle = math.radians(0.5); sun.rotation_euler = (-SUN).to_track_quat('-Z', 'Y').to_euler()
for mn, node in (("HP_Surface", "HP_SunDir"), ("HP_Atmo", "HP_SunDirA")):
    n = bpy.data.materials[mn].node_tree.nodes.get(node)
    if n:
        n.inputs[0].default_value, n.inputs[1].default_value, n.inputs[2].default_value = SUN
# the planet turns slowly (dust storms drift a little more)
hp = bpy.data.objects["HP_Root"]
if hp.animation_data: hp.animation_data_clear()
hp.rotation_euler = (math.radians(12), 0, 0); hp.keyframe_insert("rotation_euler", index=2, frame=F0 - HD)
hp.rotation_euler = (math.radians(12), 0, math.radians(0.6)); hp.keyframe_insert("rotation_euler", index=2, frame=F1 + HD)
dsh = bpy.data.objects["HP_Dust"]
if dsh.animation_data: dsh.animation_data_clear()
dsh.rotation_euler = (0, 0, 0); dsh.keyframe_insert("rotation_euler", index=2, frame=F0 - HD)
dsh.rotation_euler = (0, 0, math.radians(0.5)); dsh.keyframe_insert("rotation_euler", index=2, frame=F1 + HD)
# camera: ALT = 5200 units above the surface, looking out along the horizon, the limb across the lower third
ALT = 5200.0; C0 = Vector((0.0, -(RP + ALT), 0.0))                     # high enough that home reads as a world (a ball), not a horizon
horizon_dip = math.acos(RP / (RP + ALT))                           # angle from horizontal down to the limb
cam = new("CAM_6a_leave", bpy.data.cameras.new("CAM_6a_leave")); cd = cam.data
cd.lens = 32; cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.5; cd.clip_end = 60000.0
cd.dof.use_dof = False
fov_v = 2 * math.atan(18.0 / cd.lens * 804 / 1920)
look_down = horizon_dip - fov_v * 0.18                             # the limb sits 32 % up from the bottom
fwd0 = Vector((1.0, 0.0, 0.0))                                     # tangent: along +X
outv = (C0 - Vector()).normalized()                                # up = away from the planet centre
def cam_dir(extra_yaw=0.0, extra_pitch=0.0):
    d = (fwd0 * math.cos(look_down + extra_pitch) - outv * math.sin(look_down + extra_pitch)).normalized()
    return (Matrix.Rotation(math.radians(extra_yaw), 3, outv) @ d).normalized()
cam.location = C0
for f, yaw, pitch, drift in ((F0 - HD, -6.0, 0.0, 0.0), (F1 + HD, 3.0, math.radians(-2.0), 25.0)):
    cam.location = C0 + fwd0 * drift; cam.keyframe_insert("location", frame=f)
    cam.rotation_euler = cam_dir(yaw, pitch).to_track_quat('-Z', 'Y').to_euler(); cam.keyframe_insert("rotation_euler", frame=f)
cam.rotation_mode = 'XYZ'
for fc in cam.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.easing = 'AUTO'
# up-vector fix: build the camera matrix with 'out' as up for both keys
for f in (F0 - HD, F1 + HD):
    sc.frame_set(f)
    d = cam_dir(-6.0 if f < F1 else 3.0, 0.0 if f < F1 else math.radians(-2.0))
    r = d.cross(outv).normalized(); u = r.cross(d).normalized()
    cam.rotation_euler = Matrix((r, u, -d)).transposed().to_euler(); cam.keyframe_insert("rotation_euler", frame=f)
# the sun from the right, a little behind the planet: home is a half-lit ball with a soft terminator (lonelier than full sun)
_d = cam_dir(0.0, 0.0); _r = _d.cross(outv).normalized()
SUN = (_r * 0.93 + _d * 0.22 + outv * 0.12).normalized()
sun.rotation_euler = (-SUN).to_track_quat('-Z', 'Y').to_euler()
for mn, node in (("HP_Surface", "HP_SunDir"), ("HP_Atmo", "HP_SunDirA")):
    n = bpy.data.materials[mn].node_tree.nodes.get(node)
    if n:
        n.inputs[0].default_value, n.inputs[1].default_value, n.inputs[2].default_value = SUN
# the ship: from 18 m ahead (slightly above the frame centre) burning away along the view, climbing; accelerates
ship = new("LV_Ship"); ship.instance_type = 'COLLECTION'; ship.instance_collection = bpy.data.collections["SHIP2"]
d_mid = cam_dir(4.0, 0.0); away = (d_mid + outv * 0.13).normalized()            # into the dark above the limb, a little right
_sr = away.cross(outv).normalized(); _su = _sr.cross(away).normalized()
ship.rotation_mode = 'QUATERNION'; ship.rotation_quaternion = Matrix((_sr, away, _su)).transposed().to_quaternion()   # deck up = away from the planet
for f in range(F0 - HD, F1 + HD + 1, 6):
    t = (f - (F0 - HD)) / (F1 - F0 + 2 * HD)
    dist = 30.0 + 2600.0 * t ** 3.0                                # lingers near the lens, then burns away
    ship.location = C0 + fwd0 * (25.0 * t) + away * dist - outv * 1.5; ship.keyframe_insert("location", frame=f)
# engine glow: billboards behind the nozzles facing the lens, growing with distance (a star far away)
fm = bpy.data.materials.get("AP_Plume")
for k_, (x_, z_) in enumerate(((0.0, 0.25), (-0.75, -0.25), (0.75, -0.25), (2.95, -0.15), (-2.95, -0.15))):
    src = bpy.data.objects.get(f"AP_Plume{k_}")
    me_ = src.data if src else None
    if me_ is None:
        continue
    pp = new(f"LV_Plume{k_}", me_, ship); pp.location = (x_, -7.6 if k_ < 3 else -6.2, z_)
    tk = pp.constraints.new('TRACK_TO'); tk.target = cam; tk.track_axis = 'TRACK_Y'; tk.up_axis = 'UP_Z'
    for f_, sz in ((F0 - HD, 0.12), (F0 + 60, 0.6), (F1 + HD, 4.5)):
        pp.scale = (sz, sz, sz); pp.keyframe_insert("scale", frame=f_)
    pp.visible_shadow = False
m = sc.timeline_markers.get("lv6a") or sc.timeline_markers.new("lv6a", frame=F0); m.camera = cam
sc.camera = cam
cg = bpy.data.node_groups.get("COMP_Leaving") or bpy.data.node_groups.new("COMP_Leaving", 'CompositorNodeTree')
cg.nodes.clear()
if not any(s_.name == "Image" and s_.in_out == 'OUTPUT' for s_ in cg.interface.items_tree):
    cg.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
sc.compositing_node_group = cg; N2, L2 = cg.nodes, cg.links.new
rl = N2.new("CompositorNodeRLayers"); rl.scene = sc
gl = N2.new("CompositorNodeGlare"); gl.inputs["Type"].default_value = 'Bloom'; gl.inputs["Threshold"].default_value = 1.2
gl.inputs["Strength"].default_value = 0.5; gl.inputs["Size"].default_value = 0.7; L2(rl.outputs["Image"], gl.inputs["Image"])
go = N2.new("NodeGroupOutput"); L2(gl.outputs[0], go.inputs[0])
print("leaving 6a: camera alt", ALT, "limb dip", round(math.degrees(horizon_dip), 1))
