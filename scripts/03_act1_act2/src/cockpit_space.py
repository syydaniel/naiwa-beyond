"""Act 2 scene 7: the space outside the cockpit canopy. Run after cockpit_v2.py. Re-runnable.
- World W_Cockpit: the Ellis-wormhole equirect (tex/sky_cockpit_wh.exr, src/wh_trace.py MODE=equi LC=9 AZ=180 ELEV=3:
  the throat sits dead ahead, 3 deg down, the far side shows Gargantua's galaxy) + the sun disk of W_Home.
- The ringed planet of scene 6 (GasGiant, GasGiant_Atmo, Rings, linked into collection CP_PLANET) instanced off the
  left-forward quarter, scaled 1/100 at 1/100 of the distance (same angular size, no clipping-range trouble); the
  instance is hidden (no gas giant in the cockpit shots).
- SPACE_YAW: one empty that carries the sky, the sun disk, the key sun lamp and the planet, so a keyed ship yaw turns
  the whole universe outside the glass coherently (light sweeps across the cockpit as the ship turns)."""
import bpy, math
from mathutils import Vector, Matrix, Euler
sc = bpy.data.scenes["Cockpit"]; bpy.context.window.scene = sc
R_ = "~/Movies/NAIWA_BEYOND"
CV2 = bpy.data.collections["COCKPIT_V2"]
CAM_GAIN = 4.0
# ---------------- SPACE_YAW
yaw = bpy.data.objects.get("SPACE_YAW")
if yaw is None:
    yaw = bpy.data.objects.new("SPACE_YAW", None); CV2.objects.link(yaw)
yaw.empty_display_size = 0.3; yaw.location = (0, 0, 0); yaw.rotation_mode = 'XYZ'
if yaw.animation_data:
    yaw.animation_data_clear()
yaw.rotation_euler = (0, 0, 0)
sun = bpy.data.objects["CP2_Sun"]
if sun.parent != yaw:
    mw = sun.matrix_world.copy(); sun.parent = yaw; sun.matrix_world = mw
SUN_FROM = (-(sun.matrix_world.to_3x3() @ Vector((0, 0, -1)))).normalized()     # direction toward the sun (world, yaw 0)
# ---------------- the planet
cp = bpy.data.collections.get("CP_PLANET") or bpy.data.collections.new("CP_PLANET")
gg = bpy.data.objects["GasGiant"]
for n in ("GasGiant", "GasGiant_Atmo", "Rings"):
    o = bpy.data.objects[n]
    if o.name not in cp.objects:
        cp.objects.link(o)
cp.instance_offset = gg.location.copy()
inst = bpy.data.objects.get("CP2_PlanetInst")
if inst is None:
    inst = bpy.data.objects.new("CP2_PlanetInst", None); CV2.objects.link(inst)
inst.instance_type = 'COLLECTION'; inst.instance_collection = cp; inst.parent = yaw
S = 0.01                                     # 2400 m -> 24 m
AZL, EL, ANG = math.radians(58), math.radians(-17), math.radians(15.5)   # 58 deg left of the nose, 17 below, 15.5 deg radius
D = 2400 * S / math.sin(ANG)
d = Vector((math.sin(AZL) * math.cos(EL), -math.cos(AZL) * math.cos(EL), math.sin(EL)))   # left of the nose is +X
inst.location = d * D; inst.scale = (S, S, S)
inst.rotation_euler = (math.radians(-8), math.radians(14), math.radians(30))           # ring plane tilted toward the sun
inst.hide_render = True; inst.hide_viewport = True     # hidden: no gas giant in the cockpit shots
# ---------------- the world
w = bpy.data.worlds.get("W_Cockpit")
if w is None:
    w = bpy.data.worlds["W_Home"].copy(); w.name = "W_Cockpit"
sc.world = w
nt = w.node_tree; N = nt.nodes
env = next(n for n in N if n.bl_idname == "ShaderNodeTexEnvironment")
img = bpy.data.images.load(f"{R_}/tex/sky_cockpit_wh.exr", check_existing=True); env.image = img; env.interpolation = 'Cubic'
mp = next(n for n in N if n.bl_idname == "ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, 0)
# the living throat: WH_SKY = static sky + the per-frame window (approach, flowing far side, swirl)
exec(open(f"{R_}/src/wh_sky_group.py").read())
gsky = N.get("CP_WHSKY") or N.new("ShaderNodeGroup"); gsky.name = "CP_WHSKY"; gsky.node_tree = wh_sky_group()
nt.links.new(mp.outputs[0], gsky.inputs[0])
for l in [l for l in nt.links if l.from_node == env]:
    to = l.to_socket; nt.links.remove(l); nt.links.new(gsky.outputs[0], to)
cxyz = next(n for n in N if n.bl_idname == "ShaderNodeCombineXYZ"); cxyz.inputs[0].default_value = SUN_FROM.x
cxyz.inputs[1].default_value = SUN_FROM.y; cxyz.inputs[2].default_value = SUN_FROM.z
vr = N.get("CP_SunYaw") or N.new("ShaderNodeVectorRotate"); vr.name = "CP_SunYaw"; vr.rotation_type = 'Z_AXIS'
vm = next(n for n in N if n.name == "Vector Math")
nt.links.new(cxyz.outputs[0], vr.inputs["Vector"]); nt.links.new(vr.outputs[0], vm.inputs[1])


def drive(sock_owner, path, idx, expr):
    sock_owner.driver_remove(path, idx) if idx is not None else None
    fc = sock_owner.driver_add(path, idx) if idx is not None else sock_owner.driver_add(path)
    dr = fc.driver; dr.type = 'SCRIPTED'
    v = dr.variables.new(); v.name = "yaw"; v.type = 'TRANSFORMS'
    v.targets[0].id = yaw; v.targets[0].transform_type = 'ROT_Z'; v.targets[0].transform_space = 'WORLD_SPACE'
    dr.expression = expr


# the tracers' equirect (u = lon/2pi + 0.5, D = (-cos lat cos lon, cos lat sin lon, sin lat)) sits half a turn from
# Blender's (u = 0.5 - atan2(y, x)/2pi): rotate the lookup by pi
drive(mp.inputs["Rotation"], "default_value", 2, "pi - yaw")
try:
    vr.inputs["Angle"].driver_remove("default_value")
except Exception:
    pass
fc = vr.inputs["Angle"].driver_add("default_value"); dr = fc.driver; dr.type = 'SCRIPTED'
v = dr.variables.new(); v.name = "yaw"; v.type = 'TRANSFORMS'; v.targets[0].id = yaw
v.targets[0].transform_type = 'ROT_Z'; v.targets[0].transform_space = 'WORLD_SPACE'; dr.expression = "yaw"
# the camera sees space brighter than it lights the cabin (the cabin exposure is set by the practicals; a real
# camera exposed for the cabin would lose the wormhole, the grade lifts it the same way)
bg = next(n for n in N if n.bl_idname == "ShaderNodeBackground")
lp = N.get("CP_LP") or N.new("ShaderNodeLightPath"); lp.name = "CP_LP"
cg_ = N.get("CP_CamGain") or N.new("ShaderNodeMapRange"); cg_.name = "CP_CamGain"
cg_.inputs["To Min"].default_value = 1.0; cg_.inputs["To Max"].default_value = CAM_GAIN
nt.links.new(lp.outputs["Is Camera Ray"], cg_.inputs[0]); nt.links.new(cg_.outputs[0], bg.inputs["Strength"])
# camera clip_end at least 2 km
for o in sc.objects:
    if o.type == 'CAMERA':
        o.data.clip_end = max(o.data.clip_end, 2000.0)
print("cockpit space: sun from", tuple(round(x, 3) for x in SUN_FROM), "planet at", tuple(round(x, 1) for x in inst.location), "D", round(D, 1))
# light from the wormhole: an area light out along the throat direction (rides SPACE_YAW, so it swings with the turn),
# breathing slowly between the far side's gold and a cool blue, growing as the ship closes in. Mullion shadows sweep.
whl = bpy.data.objects.get("CP2_WHLight")
if whl is None:
    whl = bpy.data.objects.new("CP2_WHLight", bpy.data.lights.new("CP2_WHLight", 'AREA')); CV2.objects.link(whl)
whl.parent = yaw; wd = Vector((0.0, -math.cos(math.radians(3)), -math.sin(math.radians(3))))
whl.location = wd * 3.2 + Vector((0, 0, 1.1)); whl.rotation_mode = 'QUATERNION'; whl.rotation_quaternion = (-wd).to_track_quat('-Z', 'Y')
ld = whl.data; ld.shape = 'DISK'; ld.size = 0.9; ld.use_shadow = True
if ld.animation_data:
    ld.animation_data_clear()
for f in range(1189, 1460, 6):
    t = max(0.0, min(1.0, (f - 1290) / 70.0)); br = 0.5 + 0.5 * math.sin((f - 1189) / 96.0 * 2 * math.pi)   # 4 s breath
    ld.energy = 6.0 + 54.0 * t * t * (3 - 2 * t) * (0.85 + 0.15 * br)
    ld.color = (1.0 - 0.32 * br, 0.80 + 0.02 * br, 0.50 + 0.48 * br)
    ld.keyframe_insert("energy", frame=f); ld.keyframe_insert("color", frame=f)
# a reflection probe so the glass, the brass and the eyes reflect the cabin (screen-space tracing only sees what is on screen)
pr = bpy.data.objects.get("CP2_Probe")
if pr is None:
    pr = bpy.data.objects.new("CP2_Probe", bpy.data.lightprobes.new("CP2_Probe", 'SPHERE')); CV2.objects.link(pr)
pr.location = (0.0, -0.05, 1.15); pr.data.influence_distance = 1.7; pr.data.falloff = 0.3; pr.data.clip_start = 0.02
# glare: the existing bloom, then a faint anamorphic streak on the brightest points (the Einstein rings, the sun glints)
cg = sc.compositing_node_group
if cg and cg.nodes.get("CP_Streak"):
    _st = cg.nodes["CP_Streak"]; _st.inputs["Threshold"].default_value = 5.0; _st.inputs["Strength"].default_value = 0.09; _st.inputs["Fade"].default_value = 0.90
if cg and not cg.nodes.get("CP_Streak"):
    gl0 = next(n for n in cg.nodes if n.bl_idname == 'CompositorNodeGlare'); go_ = next(n for n in cg.nodes if n.bl_idname == 'NodeGroupOutput')
    st = cg.nodes.new("CompositorNodeGlare"); st.name = "CP_Streak"
    st.inputs["Type"].default_value = 'Streaks'
    for k_, v_ in (("Threshold", 5.0), ("Strength", 0.09), ("Streaks", 2), ("Streaks Angle", 0.0), ("Fade", 0.90), ("Size", 0.6)):
        if k_ in st.inputs:
            try:
                st.inputs[k_].default_value = v_
            except Exception as e_:
                print("streak input", k_, e_)
    cg.links.new(gl0.outputs[0], st.inputs["Image"]); cg.links.new(st.outputs[0], go_.inputs[0])
# ice from the rings drifting past (the ship has just crossed the ring plane): a sparse field of chunks ahead of the canopy,
# swinging with the turn (child of SPACE_YAW) and streaming past at ~1 m/s; sun and wormhole light make them glint, near
# ones defocus into bokeh. Nothing enters the ship's corridor.
import random as _rnd
_rnd.seed(1204)
ICE = bpy.data.materials.get("CP2_Ice") or bpy.data.materials.new("CP2_Ice"); ICE.use_nodes = True
_in = ICE.node_tree.nodes; _il = ICE.node_tree.links.new
for _n in list(_in):
    _in.remove(_n)
_io = _in.new("ShaderNodeOutputMaterial"); _ib = _in.new("ShaderNodeBsdfPrincipled"); _it = _in.new("ShaderNodeBsdfTranslucent")
_ib.inputs["Base Color"].default_value = (0.97, 0.99, 1.0, 1); _ib.inputs["Roughness"].default_value = 0.12; _ib.inputs["IOR"].default_value = 1.31
_ib.inputs["Emission Color"].default_value = (0.75, 0.85, 1.0, 1); _ib.inputs["Emission Strength"].default_value = 0.35   # frost scatters the wormhole light
_ib.inputs["Coat Weight"].default_value = 0.6; _ib.inputs["Coat Roughness"].default_value = 0.03     # glints
_it.inputs["Color"].default_value = (0.75, 0.88, 1.0, 1)                                               # backlit glow (the sun is ahead)
_im = _in.new("ShaderNodeMixShader"); _im.inputs[0].default_value = 0.45; _il(_ib.outputs[0], _im.inputs[1]); _il(_it.outputs[0], _im.inputs[2])
_il(_im.outputs[0], _io.inputs["Surface"])
ice = bpy.data.objects.get("CP2_IceField")
if ice is not None:
    bpy.data.objects.remove(ice, do_unlink=True)
import bmesh as _bm
_me = bpy.data.meshes.new("CP2_IceField"); _b = _bm.new()
n_ice = 0
while n_ice < 320:
    p_ = Vector((_rnd.uniform(-8, 8), -2.5 - 30.0 * _rnd.random() ** 1.6, _rnd.uniform(-4.5, 4.5)))   # denser near the glass
    if abs(p_.x) < 1.7 and -1.0 < p_.z < 2.6:
        continue
    r_ = 0.008 + 0.045 * _rnd.random() ** 3                                       # mostly grains, a few pebbles
    _g = _bm.ops.create_icosphere(_b, subdivisions=2, radius=r_)
    _rot = Euler((_rnd.uniform(0, 6.3), _rnd.uniform(0, 6.3), _rnd.uniform(0, 6.3))).to_matrix()
    _sq = Vector((_rnd.uniform(0.6, 1.4), _rnd.uniform(0.6, 1.4), _rnd.uniform(0.5, 1.2)))
    for v_ in _g["verts"]:
        v_.co = _rot @ Vector((v_.co.x * _sq.x, v_.co.y * _sq.y, v_.co.z * _sq.z)) + p_
    n_ice += 1
_b.to_mesh(_me); _b.free()
for _p in _me.polygons:
    _p.use_smooth = True
ice = bpy.data.objects.new("CP2_IceField", _me); CV2.objects.link(ice); _me.materials.append(ICE); ice.parent = yaw
for f_, y_ in ((1189, 0.0), (1452, 10.5)):
    ice.location = (0, y_, 0); ice.keyframe_insert("location", index=1, frame=f_)
for fc_ in ice.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    for k_ in fc_.keyframe_points:
        k_.interpolation = 'LINEAR'
    fc_.extrapolation = 'LINEAR'
ice.visible_shadow = False
# the amber practical on the +X side, lower and further back (0.3 m from the brass cradle its prongs read as glowing rods)
_al = bpy.data.objects.get("CP2_AmberR")
if _al:
    _al.location = (0.64, 0.10, 0.58); _al.data.energy = 7.0
bpy.data.materials["CP2_Brass"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.38   # satin brass: no glowing rods
# the cabin practicals/fills must not paint big specular patches on the canopy glass (they read as a grey wall outside):
# light-link the panes out of every cabin light except the sun
gx = bpy.data.collections.get("CP2_GLASS_EXCL") or bpy.data.collections.new("CP2_GLASS_EXCL")
for o in [o for o in CV2.objects if o.name.startswith("CP2_Pane")]:
    if o.name not in gx.objects:
        gx.objects.link(o)
for co in gx.collection_objects:
    co.light_linking.link_state = 'EXCLUDE'
LIGHTS = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type != 'SUN' and not o.name.startswith(("REF_", "EYE"))]
for L in LIGHTS:
    if L.light_linking.receiver_collection is None or L.light_linking.receiver_collection == gx:
        L.light_linking.receiver_collection = gx
# the leftover S03 shot lights in the scene root (CP_KeyS03, CP_RimS03) are not part of this set: hidden
for n in ("CP_KeyS03", "CP_RimS03"):
    if n in bpy.data.objects:
        bpy.data.objects[n].hide_render = True; bpy.data.objects[n].hide_viewport = True
print("glass excluded from", [L.name for L in LIGHTS if L.light_linking.receiver_collection == gx])
