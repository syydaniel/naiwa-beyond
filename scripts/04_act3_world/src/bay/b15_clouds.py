"""彼岸谷 clouds from Cloudscapes V2 VDBs (real simulated cloud volumes), shaded with the Mie phase function
(water droplets ~20 um: bright silver lining when backlit), density scaled to real cloud extinction (~0.05 / m in the core).
Layers: cumulus over the whole area (bases 0.95-1.25 km, scattered over 18 km so their shadows cross the valley), stratus
caps sitting on the north and south ridges (the Faroese look), a far bank over the open sea to the west.
Wind: everything drifts together (WIND m/s toward WIND_DIR); a Volume Displace modifier with a slowly moving noise
lets every cloud evolve. Drift is keyed for frames 1..KF (linear) so time-lapse shots can use the same motion.
Re-runnable (removes BAY_Cloud* objects)."""
import bpy, json, math, os, random
from mathutils import Vector
R = "~/Movies/NAIWA_BEYOND"; VD = f"{R}/assets/user_libraries/cloudscapes_v2/CloudScapes/volumes"
sc = bpy.data.scenes["BAY"]
if bpy.context.window:
    bpy.context.window.scene = sc
WIND, WIND_DIR, KF = 7.0, 70.0, 2400                                # 7 m/s toward the valley head (east-north-east)
rnd = random.Random(11)
coll = bpy.data.collections.get("BAY_CLOUDS") or bpy.data.collections.new("BAY_CLOUDS")
if coll.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(coll)
for o in [o for o in bpy.data.objects if o.name.startswith("BAY_Cloud")]:
    bpy.data.objects.remove(o, do_unlink=True)
# material (shared): Mie scatter, density from the grid
m = bpy.data.materials.get("BAY_CloudMat") or bpy.data.materials.new("BAY_CloudMat")
nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
at = N.new("ShaderNodeAttribute"); at.attribute_type = 'GEOMETRY'; at.attribute_name = "density"
oi = N.new("ShaderNodeObjectInfo")                                   # per-object density multiplier in the object's colour R
sepc = N.new("ShaderNodeSeparateColor"); L(oi.outputs["Color"], sepc.inputs[0])
mul = N.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; L(at.outputs["Fac"], mul.inputs[0]); L(sepc.outputs["Red"], mul.inputs[1])
vs = N.new("ShaderNodeVolumeScatter"); vs.phase = 'HENYEY_GREENSTEIN'; vs.inputs["Anisotropy"].default_value = 0.6
vs.inputs["Color"].default_value = (0.98, 0.98, 1.0, 1.0)
vm = N.new("ShaderNodeVolumeScatter"); vm.phase = 'MIE'; vm.inputs["Diameter"].default_value = 20.0   # silver lining lobe
vm.inputs["Color"].default_value = (0.98, 0.98, 1.0, 1.0)
d1 = N.new("ShaderNodeMath"); d1.operation = 'MULTIPLY'; L(mul.outputs[0], d1.inputs[0]); d1.inputs[1].default_value = 0.85
d2 = N.new("ShaderNodeMath"); d2.operation = 'MULTIPLY'; L(mul.outputs[0], d2.inputs[0]); d2.inputs[1].default_value = 0.15
L(d1.outputs[0], vs.inputs["Density"]); L(d2.outputs[0], vm.inputs["Density"])
ad = N.new("ShaderNodeAddShader"); L(vs.outputs[0], ad.inputs[0]); L(vm.outputs[0], ad.inputs[1])
out = N.new("ShaderNodeOutputMaterial"); L(ad.outputs[0], out.inputs["Volume"])
# a moving noise texture for the displacement (same for all clouds)
tex = bpy.data.textures.get("BAY_CloudEvolve") or bpy.data.textures.new("BAY_CloudEvolve", 'CLOUDS')
tex.noise_scale = 0.9; tex.noise_depth = 2


def load_cloud(fname, name, centre, width, height=None, dens=0.05, rot=0.0):
    vol = bpy.data.volumes.get(fname) or bpy.data.volumes.new(fname)
    vol.filepath = f"{VD}/{fname}"
    o = bpy.data.objects.new(name, vol); coll.objects.link(o)
    if not vol.materials:
        vol.materials.append(m)
    try:
        vol.grids.load()
    except Exception:
        pass
    if not len(vol.grids):
        bpy.data.objects.remove(o, do_unlink=True); return None
    o.rotation_euler = (math.pi / 2, 0, rot)                         # Cloudscapes VDBs are Y-up
    bpy.context.view_layer.update()
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bb = [ev.matrix_world @ Vector(c) for c in ev.bound_box]          # world box at scale 1, origin at 0
    mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb))); size = mx - mn
    s = width / max(size.x, size.y, 1e-6); sz = s if height is None else height / max(size.z, 1e-6)
    o.scale = (s, sz, s)                                             # local y is the vertical axis after the rotation
    c = (mn + mx) / 2
    o.location = Vector(centre) - Vector((c.x * s, c.y * s, mn.z * sz))
    o.color = (dens, 0, 0, 1)
    o.visible_shadow = True
    md = o.modifiers.new("evolve", 'VOLUME_DISPLACE'); md.texture = tex; md.strength = 0.18
    md.texture_map_mode = 'GLOBAL'
    return o


clouds = []
# cumulus field: 34 clouds over ~18 km, bases 0.95-1.25 km
cum = [f"Cumulus_{k}.vdb" for k in range(1, 21) if os.path.exists(f"{VD}/Cumulus_{k}.vdb")]
pts = []
while len(pts) < 34:                                                 # broken cumulus over 18 km, not overlapping
    x, y = rnd.uniform(-9000, 9000), rnd.uniform(-9000, 9000)
    if all((x - a) ** 2 + (y - b) ** 2 > 1900 ** 2 for a, b in pts):
        pts.append((x, y))
for k, (x, y) in enumerate(pts):
    clouds.append(load_cloud(rnd.choice(cum), f"BAY_CloudCu{k:02d}", (x, y, rnd.uniform(950, 1250)), rnd.uniform(1200, 2400),
                             dens=rnd.uniform(0.10, 0.18), rot=rnd.uniform(0, 6.28)))
# stratus caps on the ridges (north ridge ~ y +900..1400, south ridge ~ y -900..-1500 in this frame), at 420-620 m
st = [f"Strutus_{k}.vdb" for k in range(1, 21) if os.path.exists(f"{VD}/Strutus_{k}.vdb")]
for k, (x, y, z, w) in enumerate([(-400, 1350, 470, 1300), (800, 1500, 520, 1500), (1900, 1200, 560, 1200),
                                  (300, -1500, 450, 1400), (1600, -1300, 520, 1300)]):
    clouds.append(load_cloud(rnd.choice(st), f"BAY_CloudSt{k}", (x, y, z), w, height=rnd.uniform(180, 300), dens=0.08, rot=rnd.uniform(0, 6.28)))
# a far bank over the open sea to the west
far = [f"Cumulonimbus_{k}.vdb" for k in range(1, 21) if os.path.exists(f"{VD}/Cumulonimbus_{k}.vdb")]
for k in range(3):
    clouds.append(load_cloud(rnd.choice(far), f"BAY_CloudFar{k}", (rnd.uniform(-16000, -11000), rnd.uniform(-6000, 6000), 700),
                             rnd.uniform(3000, 5000), dens=0.06, rot=rnd.uniform(0, 6.28)))
# wind drift: linear keys 1 -> KF; the displacement noise is driven by an empty that drifts slower (shapes evolve)
dv = Vector((math.sin(math.radians(WIND_DIR)), math.cos(math.radians(WIND_DIR)), 0)) * WIND * (KF - 1) / sc.render.fps
clouds = [c for c in clouds if c]
for o in clouds:
    o.keyframe_insert("location", frame=1); o.location += dv; o.keyframe_insert("location", frame=KF)
    for fc in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
        fc.extrapolation = 'LINEAR'
    o.location -= dv
print("clouds:", len(clouds), "drift %.0f m over %d frames" % (dv.length, KF))
bpy.ops.wm.save_mainfile()

