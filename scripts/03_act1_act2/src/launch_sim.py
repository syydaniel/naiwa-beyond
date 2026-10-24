"""Mantaflow launch cloud for S05a (ignition 801): exhaust jet from the engines (follows the rocket), deflected by the
ground into a billowing ring of dust and smoke. Domain visible only 795-860. env SIM_RES (default 64), SIM_NOISE (0/1).
Bake separately (bake_launch.py). Re-runnable."""
import bpy, os, math
from mathutils import Vector
R_ = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
RES = int(os.environ.get("SIM_RES", "128")); NOISE = os.environ.get("SIM_NOISE", "1") == "1"
FS, FE = 795, 860
PAD = Vector((-95.0, 260.0, 0.0))
root = bpy.data.objects["LAUNCH_ROOT"]
env = bpy.data.collections.get("LAUNCH_SIM") or bpy.data.collections.new("LAUNCH_SIM")
if env.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(env)


def mesh_obj(name, maker):
    o = bpy.data.objects.get(name)
    if o is None:
        maker()
        o = bpy.context.active_object; o.name = name
        for c in list(o.users_collection):
            c.objects.unlink(o)
        env.objects.link(o)
    return o


# ---- domain: 260 x 260 x 130 m around the pad, sitting on the ground
dom = mesh_obj("LA_SimDomain", lambda: bpy.ops.mesh.primitive_cube_add(size=2.0))
dom.location = PAD + Vector((0, 0, 65.0)); dom.scale = (130.0, 130.0, 65.0); dom.rotation_euler = (0, 0, 0)
md = dom.modifiers.get("Fluid") or dom.modifiers.new("Fluid", 'FLUID')
md.fluid_type = 'DOMAIN'
ds = md.domain_settings
ds.domain_type = 'GAS'
ds.resolution_max = RES
ds.use_adaptive_domain = True
ds.cache_directory = f"{R_}/blend/cache_launch_r{RES}{'n' if NOISE else ''}"
ds.cache_type = 'ALL'
ds.cache_frame_start, ds.cache_frame_end = FS, FE
ds.use_noise = NOISE
if NOISE:
    ds.noise_scale = 2; ds.noise_strength = 1.2
ds.vorticity = 0.25
ds.alpha = 0.4                 # density buoyancy
ds.beta = 1.1                  # heat buoyancy: hot gas rises in billows
ds.burning_rate = 0.6; ds.flame_smoke = 1.6; ds.flame_vorticity = 0.6; ds.flame_ignition = 1.25; ds.flame_max_temp = 3.0
ds.use_dissolve_smoke = True; ds.dissolve_speed = 400; ds.use_dissolve_smoke_log = True
for b in ("use_collision_border_bottom", "use_collision_border_front", "use_collision_border_back",
          "use_collision_border_left", "use_collision_border_right", "use_collision_border_top"):
    setattr(ds, b, b == "use_collision_border_bottom")
ds.timesteps_max = 6; ds.timesteps_min = 1; ds.cfl_condition = 3.0
ds.time_scale = 1.0
# volume shader: sunlit dust with fire glow from the flame grid
vm = bpy.data.materials.get("LA_SimVol") or bpy.data.materials.new("LA_SimVol")
vm.use_nodes = True; nt = vm.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
pv = nt.nodes.new("ShaderNodeVolumePrincipled")
ad = nt.nodes.new("ShaderNodeAttribute"); ad.attribute_name = "density"
af = nt.nodes.new("ShaderNodeAttribute"); af.attribute_name = "flame"
dm = nt.nodes.new("ShaderNodeMath"); dm.operation = 'MULTIPLY'; dm.inputs[1].default_value = 6.0
nt.links.new(ad.outputs["Fac"], dm.inputs[0]); nt.links.new(dm.outputs[0], pv.inputs["Density"])
pv.inputs["Color"].default_value = (0.55, 0.44, 0.34, 1.0)
pv.inputs["Absorption Color"].default_value = (0.30, 0.24, 0.18, 1.0)
pv.inputs["Anisotropy"].default_value = 0.55
fm = nt.nodes.new("ShaderNodeMath"); fm.operation = 'MULTIPLY'; fm.inputs[1].default_value = 3.5
nt.links.new(af.outputs["Fac"], fm.inputs[0]); nt.links.new(fm.outputs[0], pv.inputs["Emission Strength"])
pv.inputs["Emission Color"].default_value = (1.0, 0.55, 0.18, 1.0)
nt.links.new(pv.outputs[0], out.inputs["Volume"])
dom.data.materials.clear(); dom.data.materials.append(vm)
dom.display_type = 'WIRE'

# ---- flow: exhaust jet at the engines, parented to the rocket
flow = mesh_obj("LA_SimJet", lambda: bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=16, ring_count=8))
eng = [o for o in bpy.data.collections["LAUNCH"].all_objects if o.name.startswith("LA_Engine")]
sc.frame_set(801); bpy.context.view_layer.update()
zmin = min(min((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in eng)
flow.parent = root; flow.matrix_parent_inverse = root.matrix_world.inverted()     # root as at 801 (on the pad)
flow.location = (PAD.x, PAD.y, zmin - 2.5); flow.rotation_euler = (0, 0, 0); flow.scale = (4.2, 4.2, 4.2)
fmd = flow.modifiers.get("Fluid") or flow.modifiers.new("Fluid", 'FLUID')
fmd.fluid_type = 'FLOW'
fs = fmd.flow_settings
fs.flow_type = 'BOTH'; fs.flow_behavior = 'INFLOW'; fs.flow_source = 'MESH'
fs.surface_distance = 2.0; fs.subframes = 2
fs.use_initial_velocity = True; fs.velocity_coord = (0.0, 0.0, -120.0)
fs.smoke_color = (0.50, 0.43, 0.36); fs.temperature = 3.0
flow.hide_render = True; flow.display_type = 'WIRE'
for f, d, fu in ((FS, 0.0, 0.0), (800, 0.0, 0.0), (802, 2.0, 1.6), (815, 1.6, 1.2), (FE, 1.2, 1.0)):
    fs.density = d; fs.fuel_amount = fu
    fs.keyframe_insert("density", frame=f); fs.keyframe_insert("fuel_amount", frame=f)

# ---- radial push along the ground (flame-trench deflection): a repelling force field at the pad
fz = bpy.data.objects.get("LA_SimPush")
if fz is None:
    fz = bpy.data.objects.new("LA_SimPush", None); env.objects.link(fz)
fz.location = PAD + Vector((0, 0, 2.0))
if fz.field is None or fz.field.type != 'FORCE':
    bpy.context.view_layer.objects.active = fz
    with bpy.context.temp_override(object=fz, active_object=fz):
        bpy.ops.object.forcefield_toggle()
fz.field.type = 'FORCE'; fz.field.shape = 'POINT'
fz.field.use_max_distance = True; fz.field.distance_max = 60.0; fz.field.falloff_type = 'SPHERE'
for f, st in ((FS, 0.0), (803, 0.0), (806, -50.0), (840, -30.0), (FE, -20.0)):
    fz.field.strength = st; fz.field.keyframe_insert("strength", frame=f)

# ---- a volume-only key from camera-left (the real sun is behind the pad and leaves the cloud flat)
kl = bpy.data.objects.get("LA_SimKey")
if kl is None:
    kl = bpy.data.objects.new("LA_SimKey", bpy.data.lights.new("LA_SimKey", 'SUN')); env.objects.link(kl)
kl.data.energy = 3.2; kl.data.color = (1.0, 0.86, 0.68); kl.data.angle = math.radians(3)
kl.data.diffuse_factor = 0.0; kl.data.specular_factor = 0.0; kl.data.volume_factor = 1.0
cam5 = bpy.data.objects["CAM_S05a"]
sc.frame_set(830); bpy.context.view_layer.update()
vdir = (PAD - cam5.matrix_world.translation); vdir.z = 0; vdir.normalize()
side = Vector((-vdir.y, vdir.x, 0))                     # camera-left
ldir = (vdir * 0.55 - side * 0.75 + Vector((0, 0, -0.55))).normalized()   # light travel direction: from left-front-above
kl.rotation_euler = ldir.to_track_quat('-Z', 'Y').to_euler()
bpy.data.objects["DU_Sun"].data.volume_factor = 0.5

# ---- visibility: only during S05a's sim window; EEVEE volume range covers the pad from the S05a camera
key_obj(dom, 1, hide=True); key_obj(dom, FS, hide=False); key_obj(dom, FE + 1, hide=True)
for fc in fcurves_of(dom.animation_data.action):
    for k in fc.keyframe_points:
        k.interpolation = 'CONSTANT'
ee = sc.eevee
for k, v in (("volumetric_start", 60.0), ("volumetric_end", 900.0), ("volumetric_tile_size", "2"),
             ("volumetric_samples", 96), ("volumetric_sample_distribution", 0.4), ("use_volumetric_shadows", True)):
    try:
        setattr(ee, k, v)
    except Exception as ex:
        print("eevee", k, ex)
print("launch sim set: res", RES, "noise", NOISE, "cache", ds.cache_directory)
