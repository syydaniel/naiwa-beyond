"""彼岸谷 sky layers: a real sky is layered, not a few cotton balls. Adds to b15's local
cumulus (Cloudscapes V2 VDBs, all drifting with the same wind):
  - a far cumulus / stratocumulus field 9-32 km out (perspective piles them up toward the horizon, as in photographs);
  - altocumulus / altostratus patches at 3.2-4.4 km (mid layer, thinner, finer texture);
  - cirrus / cirrostratus / cirrocumulus at 7.5-9.5 km (ice: one strong forward lobe, faint, bluish white), the streaks
    that make a sky read as real air depth.
The far / high layers drift faster (winds aloft). Re-runnable (removes BAY_CloudF*, BAY_CloudA*, BAY_CloudI*)."""
import bpy, math, os, random
from mathutils import Vector
R = "~/Movies/NAIWA_BEYOND"; VD = f"{R}/assets/user_libraries/cloudscapes_v2/CloudScapes/volumes"
sc = bpy.data.scenes["BAY"]
coll = bpy.data.collections["BAY_CLOUDS"]
KF = 2400
rnd = random.Random(23)
for o in [o for o in bpy.data.objects if o.name.startswith(("BAY_CloudF", "BAY_CloudA", "BAY_CloudI"))]:
    bpy.data.objects.remove(o, do_unlink=True)
water = bpy.data.materials["BAY_CloudMat"]
ice = bpy.data.materials.get("BAY_CirrusMat") or bpy.data.materials.new("BAY_CirrusMat")
nt = ice.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
at = N.new("ShaderNodeAttribute"); at.attribute_type = 'GEOMETRY'; at.attribute_name = "density"
oi = N.new("ShaderNodeObjectInfo"); sp = N.new("ShaderNodeSeparateColor"); L(oi.outputs["Color"], sp.inputs[0])
mu = N.new("ShaderNodeMath"); mu.operation = 'MULTIPLY'; L(at.outputs["Fac"], mu.inputs[0]); L(sp.outputs["Red"], mu.inputs[1])
vs = N.new("ShaderNodeVolumeScatter"); vs.phase = 'HENYEY_GREENSTEIN'; vs.inputs["Anisotropy"].default_value = 0.75
vs.inputs["Color"].default_value = (0.93, 0.96, 1.0, 1); L(mu.outputs[0], vs.inputs["Density"])
out = N.new("ShaderNodeOutputMaterial"); L(vs.outputs[0], out.inputs["Volume"])


def files(prefix):
    return [f for f in sorted(os.listdir(VD)) if f.startswith(prefix) and f.endswith(".vdb")]


def load_cloud(fname, name, centre, width, height=None, dens=0.05, rot=0.0, mat=water):
    vol = bpy.data.volumes.get(fname) or bpy.data.volumes.new(fname)
    vol.filepath = f"{VD}/{fname}"
    try:
        vol.grids.load()
    except Exception:
        pass
    if not len(vol.grids):
        return None
    o = bpy.data.objects.new(name, vol); coll.objects.link(o)
    if mat.name not in [m.name for m in vol.materials if m]:
        if len(vol.materials) == 0:
            vol.materials.append(mat)
    o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mat      # per object: one VDB, two cloud kinds
    o.rotation_euler = (math.pi / 2, 0, rot)                                     # Cloudscapes VDBs are Y-up
    bpy.context.view_layer.update()
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb))); size = mx - mn
    s = width / max(size.x, size.y, 1e-6); sz = s if height is None else height / max(size.z, 1e-6)
    o.scale = (s, sz, s)
    c = (mn + mx) / 2
    o.location = Vector(centre) - Vector((c.x * s, c.y * s, mn.z * sz))
    o.color = (dens, 0, 0, 1); o.visible_shadow = True
    return o


made = []
# far cumulus / stratocumulus ring
cu = files("Cumulus_") + files("stratcumulus_")
pts = []
while len(pts) < 46:
    a, d = rnd.uniform(0, 2 * math.pi), rnd.uniform(9500, 32000)
    x, y = d * math.sin(a), d * math.cos(a)
    if all((x - p) ** 2 + (y - q) ** 2 > 2600 ** 2 for p, q in pts):
        pts.append((x, y))
for k, (x, y) in enumerate(pts):
    made.append(load_cloud(rnd.choice(cu), f"BAY_CloudF{k:02d}", (x, y, rnd.uniform(900, 1500)), rnd.uniform(1800, 4200),
                           dens=rnd.uniform(0.08, 0.15), rot=rnd.uniform(0, 6.28)))
# mid layer
ac = files("Altocumulus_") + files("Altostratus_")
for k in range(14):
    a, d = rnd.uniform(0, 2 * math.pi), rnd.uniform(0, 26000)
    made.append(load_cloud(rnd.choice(ac), f"BAY_CloudA{k:02d}", (d * math.sin(a), d * math.cos(a), rnd.uniform(3200, 4400)),
                           rnd.uniform(3500, 7000), height=rnd.uniform(250, 500), dens=rnd.uniform(0.03, 0.06), rot=rnd.uniform(0, 6.28)))
# high ice clouds
ci = files("Cirrus_") + files("cirrostratus_") + files("cirrucomulus_")
for k in range(16):
    a, d = rnd.uniform(0, 2 * math.pi), rnd.uniform(0, 30000)
    made.append(load_cloud(rnd.choice(ci), f"BAY_CloudI{k:02d}", (d * math.sin(a), d * math.cos(a), rnd.uniform(7500, 9500)),
                           rnd.uniform(7000, 15000), height=rnd.uniform(300, 700), dens=rnd.uniform(0.012, 0.03),
                           rot=math.radians(70.0) + rnd.uniform(-0.4, 0.4), mat=ice))
made = [o for o in made if o]
# winds aloft: the same direction, faster with height
for o in made:
    spd = 7.0 if o.name.startswith("BAY_CloudF") else (12.0 if o.name.startswith("BAY_CloudA") else 22.0)
    dv = Vector((math.sin(math.radians(70.0)), math.cos(math.radians(70.0)), 0)) * spd * (KF - 1) / sc.render.fps
    o.keyframe_insert("location", frame=1); o.location += dv; o.keyframe_insert("location", frame=KF); o.location -= dv
    for fc in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
        fc.extrapolation = 'LINEAR'
print("sky layers: far %d, mid %d, high %d" % tuple(sum(o.name.startswith(p) for o in made) for p in ("BAY_CloudF", "BAY_CloudA", "BAY_CloudI")))
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
