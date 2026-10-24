"""Scene 'Approach' (Act 2 8a): a shot that shows how small the ship is in the universe.
A long pull-back: from 20 m behind the Lotus to 2.4 km, until the ship is a speck with three engine stars and two nav
lights, sliding toward a wormhole that fills half the frame and lenses the Milky Way, the ringed planet low on the left.
Units: metres. The throat (radius RHO = 1500 m) is at the origin; the ship flies toward it along -Y from y = +3.5 km.
The wormhole itself is a plate traced per frame from this camera (src/plates_8a.py, wh_trace.py CAM/ROT mode); the
ringed planet is part of that traced sky (the throat lenses it). This scene renders the ship over it (film
transparent) and the compositor lays it over the plate.
Frames 1441-1640 (+12 handles). Re-runnable."""
import bpy, math, os
from mathutils import Vector, Matrix, Euler
R_ = "~/Movies/NAIWA_BEYOND"
F0, F1, HD = 1441, 1640, 12                    # 8.3 s: a long exterior shot
RHO = 1200.0
sc = bpy.data.scenes.get("Approach") or bpy.data.scenes.new("Approach")
bpy.context.window.scene = sc                         # frame_set must evaluate this scene
ck = bpy.data.scenes["Cockpit"]
sc.render.engine = ck.render.engine; sc.render.resolution_x, sc.render.resolution_y = 1920, 804; sc.render.fps = 24
sc.render.film_transparent = True; sc.view_settings.view_transform = ck.view_settings.view_transform
sc.view_settings.look = ck.view_settings.look; sc.render.use_motion_blur = True
sc.eevee.taa_render_samples = 64; sc.eevee.use_raytracing = True
sc.frame_start, sc.frame_end = F0 - HD, F1 + HD
col = bpy.data.collections.get("APPROACH") or bpy.data.collections.new("APPROACH")
if col.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(col)
for o in list(col.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def new(name, data=None):
    o = bpy.data.objects.new(name, data); col.objects.link(o); return o


# world: the cockpit's sky (lights and reflects the ship the same way)
w = bpy.data.worlds.get("W_Approach")
if w is None:
    w = bpy.data.worlds["W_Cockpit"].copy(); w.name = "W_Approach"
sc.world = w
for n in w.node_tree.nodes:                                  # no ship yaw here: the sky in its own frame (pi offset only)
    if n.bl_idname == "ShaderNodeMapping":
        n.inputs["Rotation"].driver_remove("default_value", 2); n.inputs["Rotation"].default_value = (0, 0, math.pi)
    if n.name == "CP_SunYaw":
        n.inputs["Angle"].driver_remove("default_value"); n.inputs["Angle"].default_value = 0.0
# the sun: the same direction as the cockpit's key at yaw 0
sun_src = bpy.data.objects["CP2_Sun"]
sun = new("AP_Sun", bpy.data.lights.new("AP_Sun", 'SUN')); sun.data.energy = 3.2; sun.data.color = sun_src.data.color
sun.data.angle = math.radians(0.6)
sun.rotation_euler = (Vector((0.346, 0.841, -0.416))).to_track_quat('-Z', 'Y').to_euler()
# the ship: instance of SHIP2, nose toward the hole (-Y): turned half a turn
ship = new("AP_Ship"); ship.instance_type = 'COLLECTION'; ship.instance_collection = bpy.data.collections["SHIP2"]
ship.rotation_euler = (math.radians(2.0), 0, math.pi)
for f, y in ((F0 - HD, 9030.0), (F1 + HD, 8700.0)):
    ship.location = (0.0, y, 0.0); ship.keyframe_insert("location", frame=f)
for fc in ship.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    for k in fc.keyframe_points:
        k.interpolation = 'LINEAR'
# the ringed planet: true scale, 90 km out to the left and below, so its parallax over 2.4 km is right
pl = new("AP_Planet"); pl.instance_type = 'COLLECTION'; pl.instance_collection = bpy.data.collections["CP_PLANET"]
d = Vector((0.30, -0.86, -0.42)).normalized()                    # ahead-left and well below: its limb in the lower left
pl.location = Vector((0, 9030, 0)) + d * 90000.0; pl.scale = (10.0, 10.0, 10.0)        # radius 24 km (as seen from the cockpit)
pl.rotation_euler = (math.radians(-8), math.radians(14), math.radians(30))
# planetshine (AP_PlanetShine): a faint cool skylight fill from the planet's side on the ship's belly and flank (the sun is ahead: the ship is backlit)
ps = new("AP_PlanetShine", bpy.data.lights.new("AP_PlanetShine", 'SUN')); ps.data.energy = 0.25; ps.data.color = (0.78, 0.84, 1.0)
ps.data.angle = math.radians(25.0); ps.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
# engines lit (shared burn material): a steady cruise glow
burn = bpy.data.materials.get("M_ShipBurn")
if burn:                                                     # cruise, then the burn for the throat: the speck stays readable
    v = burn.node_tree.nodes["EngineGlow"].outputs[0]
    if burn.node_tree.animation_data:
        burn.node_tree.animation_data_clear()
    for f_, e_ in ((F0 - HD, 1.4), (F0 + 60, 1.6), (F0 + 130, 16.0), (F1 + HD, 18.0)):
        v.default_value = e_; v.keyframe_insert("default_value", frame=f_)
# camera: from 22 m behind-above-left to 2.4 km, turning so the throat comes in on the right
cam = new("AP_Cam", bpy.data.cameras.new("AP_Cam")); cd = cam.data
cd.lens = 35; cd.sensor_width = 36; cd.sensor_fit = 'HORIZONTAL'; cd.clip_start = 0.5; cd.clip_end = 300000.0
cd.dof.use_dof = False
tgt = new("AP_Target"); tgt.empty_display_size = 20
k = cam.constraints.new('TRACK_TO'); k.target = tgt; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'
sc.camera = cam


def at(f):
    sc.frame_set(f); bpy.context.view_layer.update(); return ship.matrix_world.translation.copy()


KEYS = [  # frame, camera offset from the ship (m), aim: 0 = at the ship, 1 = at the throat (blend of the two directions), lift (deg)
    (F0 - HD, Vector((7.0, 20.0, 5.5)), 0.34, 0.0),
    (F0 + 36, Vector((24.0, 58.0, 13.0)), 0.40, 0.0),
    (F0 + 96, Vector((230.0, 560.0, 115.0)), 0.46, 0.0),
    (F1 - 12, Vector((880.0, 2300.0, 430.0)), 0.52, -2.0),
    (F1 + HD, Vector((930.0, 2440.0, 455.0)), 0.53, -2.0),
]
for f, off, aim, lift in KEYS:
    p = at(f); c = p + off
    cam.location = c; cam.keyframe_insert("location", frame=f)
    ds = (p - c).normalized(); dh = (Vector((0, 0, 0)) - c).normalized()
    dv = (ds * (1 - aim) + dh * aim).normalized()
    dv = (Matrix.Rotation(math.radians(lift), 3, dv.cross(Vector((0, 0, 1))).normalized()) @ dv).normalized()
    tgt.location = c + dv * 500.0; tgt.keyframe_insert("location", frame=f)
for o in (cam, tgt):
    for fc in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'
# compositor: the traced plate behind, the ship over it, then the bloom
cg = bpy.data.node_groups.get("COMP_Approach") or bpy.data.node_groups.new("COMP_Approach", 'CompositorNodeTree')
cg.nodes.clear()
if not any(s.name == "Image" and s.in_out == 'OUTPUT' for s in cg.interface.items_tree):
    cg.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
sc.compositing_node_group = cg
N, L = cg.nodes, cg.links.new
rl = N.new("CompositorNodeRLayers"); rl.scene = sc
pim = N.new("CompositorNodeImage"); pim.name = "AP_Plate"
first = f"{R_}/frames/v4/A2/8a_plate/p_{F0 - HD:04d}.exr"
if os.path.exists(first):
    im = bpy.data.images.get("AP_PLATE") or bpy.data.images.load(first); im.name = "AP_PLATE"; im.filepath = first
    im.source = 'SEQUENCE'; im.colorspace_settings.name = 'Linear Rec.709'; pim.image = im
    pim.frame_start = F0 - HD; pim.frame_offset = F0 - HD - 1; pim.frame_duration = F1 - F0 + 1 + 2 * HD
ao = N.new("CompositorNodeAlphaOver"); L(pim.outputs["Image"], ao.inputs["Background"]); L(rl.outputs["Image"], ao.inputs["Foreground"])
gl = N.new("CompositorNodeGlare"); gl.inputs["Type"].default_value = 'Bloom'; gl.inputs["Threshold"].default_value = 1.2
gl.inputs["Strength"].default_value = 0.6; gl.inputs["Size"].default_value = 0.7
L(ao.outputs[0], gl.inputs["Image"])
st = N.new("CompositorNodeGlare"); st.inputs["Type"].default_value = 'Streaks'; st.inputs["Threshold"].default_value = 5.0
st.inputs["Strength"].default_value = 0.09; st.inputs["Streaks"].default_value = 2; st.inputs["Fade"].default_value = 0.9
L(gl.outputs[0], st.inputs["Image"]); go = N.new("NodeGroupOutput"); L(st.outputs[0], go.inputs[0])
# exhaust glow: a soft additive billboard behind each main nozzle, growing with the burn (reads as a speck far away)
fm = bpy.data.materials.get("AP_Plume") or bpy.data.materials.new("AP_Plume"); fm.use_nodes = True
nt = fm.node_tree; nt.nodes.clear(); o_ = nt.nodes.new("ShaderNodeOutputMaterial")
tcd = nt.nodes.new("ShaderNodeTexCoord"); grd = nt.nodes.new("ShaderNodeTexGradient"); grd.gradient_type = 'SPHERICAL'
mpg = nt.nodes.new("ShaderNodeMapping"); mpg.inputs["Location"].default_value = (0.5, 0.5, 0); nt.links.new(tcd.outputs["UV"], mpg.inputs[0])
mpg.inputs["Location"].default_value = (0, 0, 0); mpg.inputs["Scale"].default_value = (2, 2, 2)
sub_ = nt.nodes.new("ShaderNodeVectorMath"); sub_.operation = 'SUBTRACT'; nt.links.new(tcd.outputs["UV"], sub_.inputs[0]); sub_.inputs[1].default_value = (0.5, 0.5, 0)
scl = nt.nodes.new("ShaderNodeVectorMath"); scl.operation = 'SCALE'; nt.links.new(sub_.outputs[0], scl.inputs[0]); scl.inputs["Scale"].default_value = 2.0
nt.links.new(scl.outputs[0], grd.inputs[0])
pw = nt.nodes.new("ShaderNodeMath"); pw.operation = 'POWER'; nt.links.new(grd.outputs["Fac"], pw.inputs[0]); pw.inputs[1].default_value = 3.0
em_ = nt.nodes.new("ShaderNodeEmission"); em_.inputs["Color"].default_value = (0.62, 0.78, 1.0, 1)
gv = nt.nodes.new("ShaderNodeValue"); gv.name = "PlumeGain"
mm = nt.nodes.new("ShaderNodeMath"); mm.operation = 'MULTIPLY'; nt.links.new(pw.outputs[0], mm.inputs[0]); nt.links.new(gv.outputs[0], mm.inputs[1])
nt.links.new(mm.outputs[0], em_.inputs["Strength"])
tr_ = nt.nodes.new("ShaderNodeBsdfTransparent"); ad_ = nt.nodes.new("ShaderNodeAddShader")
nt.links.new(em_.outputs[0], ad_.inputs[0]); nt.links.new(tr_.outputs[0], ad_.inputs[1]); nt.links.new(ad_.outputs[0], o_.inputs[0])
fm.surface_render_method = 'BLENDED'
if nt.animation_data:
    nt.animation_data_clear()
for f_, g_ in ((F0 - HD, 0.35), (F0 + 60, 0.5), (F0 + 130, 9.0), (F1 + HD, 30.0)):
    gv.outputs[0].default_value = g_; gv.outputs[0].keyframe_insert("default_value", frame=f_)
import bmesh
for k_, (x_, z_) in enumerate(((0.0, 0.25), (-0.75, -0.25), (0.75, -0.25), (2.95, -0.15), (-2.95, -0.15))):
    bm_ = bmesh.new(); uvl = bm_.loops.layers.uv.new()
    vs_ = [bm_.verts.new((x * 3.0, 0, z * 3.0)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    ff = bm_.faces.new(vs_)
    for l_, c_ in zip(ff.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l_[uvl].uv = c_
    pm_ = bpy.data.meshes.new(f"AP_Plume{k_}"); bm_.to_mesh(pm_); bm_.free(); pm_.materials.append(fm)
    pp = new(f"AP_Plume{k_}", pm_); pp.parent = ship
    pp.location = (x_, -7.6 if k_ < 3 else -6.2, z_)               # just aft of the nozzles (ship space, +Y forward)
    tk = pp.constraints.new('TRACK_TO'); tk.target = cam; tk.track_axis = 'TRACK_Y'; tk.up_axis = 'UP_Z'
    pp.visible_shadow = False
    for f_, sz in ((F0 - HD, 0.18), (F0 + 40, 0.3), (F0 + 110, 1.4), (F1 + HD, 3.2)):   # grows with distance: a speck far away
        pp.scale = (sz, sz, sz); pp.keyframe_insert("scale", frame=f_)
# the planet, placed from the final framing: its centre 24 deg left and 21 deg below the lens axis, 90 km out
sc.frame_set(F1); bpy.context.view_layer.update()
Mc = cam.matrix_world.to_3x3(); fw_, rt_, up_ = -(Mc @ Vector((0, 0, 1))), Mc @ Vector((1, 0, 0)), Mc @ Vector((0, 1, 0))
dpl = (fw_ * math.cos(math.radians(28)) - rt_ * math.sin(math.radians(28))).normalized()
dpl = (dpl * math.cos(math.radians(22)) - up_ * math.sin(math.radians(22))).normalized()
pl.location = cam.matrix_world.translation + dpl * 70000.0                 # its sunlit upper-right limb fills the lower-left corner
pl.hide_render = True             # the planet is in the traced plate (planet_pano.py -> sky_home_mwp): the throat lenses it
ps.rotation_euler = (-dpl).to_track_quat('-Z', 'Y').to_euler()
# the camera per frame for the plate tracer (throat radii, hole at the origin)
import json
os.makedirs(f"{R_}/frames/v4/A2/8a_plate", exist_ok=True)
CAMS = {}
for f in range(F0 - HD, F1 + HD + 1):
    sc.frame_set(f); bpy.context.view_layer.update(); m = cam.matrix_world
    CAMS[f] = dict(cam=[c / RHO for c in m.translation], rot=[x for row in m.to_3x3().normalized() for x in row])
json.dump(dict(rho=RHO, fov=2 * math.degrees(math.atan(18 / cd.lens)), cams=CAMS), open(f"{R_}/frames/v4/A2/8a_plate/cams.json", "w"))
print("approach 8a: ship", tuple(round(c) for c in at(F0)), "cam end", tuple(round(c) for c in (at(F1) + KEYS[3][1])))
