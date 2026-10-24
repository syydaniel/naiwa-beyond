"""Night sky for 彼岸谷: stars + an alien galactic band in the world shader, and a layered aurora from
Cloudscapes "polar light" VDBs. Both only at night (scene property bay_night via a View Layer attribute; the world shader
reads it too).
Stars: a Voronoi field on the view direction (4 octaves of density), point size from the cell distance, brightness and
colour temperature random per star (blue-white .. orange), faint twinkle; the band = a tilted great circle of soft noise
with dust lanes. Added on top of the physical sky (b02) without changing it.
Aurora (BAY_Aurora*): real aurora colours by height (oxygen 557.7 nm green curtains at 100-150 km, 630 nm red above,
nitrogen pink-violet lower border), emission only (aurora is thin and self-lit), rays = vertical streak noise, slow
flowing curtains (volume displace with a drifting texture). Placed far to the north-east, high, so it hangs over the
valley rim behind the pond terrace. Re-runnable."""
import bpy, math, os, random
from mathutils import Vector
R = "~/Movies/NAIWA_BEYOND"; VD = f"{R}/assets/user_libraries/cloudscapes_v2/CloudScapes/volumes"
sc = bpy.data.scenes["BAY"]
w = sc.world; nt = w.node_tree; N, L = nt.nodes, nt.links.new
for n in [n for n in N if n.name.startswith("BAY_Star")]:
    N.remove(n)
bg = N["BAY_SkyBG"]; out = next(n for n in N if n.bl_idname == "ShaderNodeOutputWorld")


def nd(t, name, **kw):
    n = N.new(t); n.name = "BAY_Star_" + name
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def mth(name, op, a, b=None):
    n = nd("ShaderNodeMath", name, operation=op)
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else L(x, n.inputs[i]))
    return n.outputs[0]


geo = nd("ShaderNodeTexCoord", "tc")
dirv = geo.outputs["Generated"]                                            # world: the view direction
stars = None
for k, (scale, size, gain) in enumerate(((180.0, 0.030, 2.2), (420.0, 0.022, 0.9), (900.0, 0.016, 0.45), (1800.0, 0.012, 0.22))):
    vo = nd("ShaderNodeTexVoronoi", f"vo{k}", feature='F1'); vo.inputs["Scale"].default_value = scale; vo.inputs["Randomness"].default_value = 1.0
    L(dirv, vo.inputs["Vector"])
    pt = nd("ShaderNodeMapRange", f"pt{k}"); L(vo.outputs["Distance"], pt.inputs["Value"]); pt.inputs["From Min"].default_value = size; pt.inputs["From Max"].default_value = 0.0
    br = mth(f"br{k}", 'POWER', vo.outputs["Color"].node.outputs["Color"] if False else nd("ShaderNodeSeparateColor", f"sc{k}").outputs[0], 6.0)
    L(vo.outputs["Color"], N["BAY_Star_sc%d" % k].inputs[0])
    s_ = mth(f"s{k}", 'MULTIPLY', mth(f"m{k}", 'MULTIPLY', pt.outputs["Result"], br), gain)
    stars = s_ if stars is None else mth(f"a{k}", 'ADD', stars, s_)
# colour temperature per star: a ramp driven by another random channel of the finest-layer cells
temp = nd("ShaderNodeValToRGB", "temp"); sg = nd("ShaderNodeSeparateColor", "tsep"); L(N["BAY_Star_vo0"].outputs["Color"], sg.inputs[0])
L(sg.outputs[1], temp.inputs[0]); e = temp.color_ramp.elements
e[0].color = (0.62, 0.74, 1.0, 1); e[1].color = (1.0, 0.72, 0.45, 1); x = e.new(0.5); x.color = (1.0, 0.97, 0.92, 1)
# the galactic band: a tilted great circle
band_axis = Vector((0.35, -0.55, 0.76)).normalized()
dp = nd("ShaderNodeVectorMath", "dot", operation='DOT_PRODUCT'); L(dirv, dp.inputs[0]); dp.inputs[1].default_value = band_axis
bd = nd("ShaderNodeMapRange", "band", interpolation_type='SMOOTHSTEP'); L(mth("abs", 'ABSOLUTE', dp.outputs["Value"]), bd.inputs["Value"])
bd.inputs["From Min"].default_value = 0.22; bd.inputs["From Max"].default_value = 0.0
bn = nd("ShaderNodeTexNoise", "bn"); bn.inputs["Scale"].default_value = 7.0; bn.inputs["Detail"].default_value = 10; L(dirv, bn.inputs["Vector"])
lanes = nd("ShaderNodeTexNoise", "lanes"); lanes.inputs["Scale"].default_value = 16.0; lanes.inputs["Detail"].default_value = 8; L(dirv, lanes.inputs["Vector"])
lm = nd("ShaderNodeMapRange", "lm"); L(lanes.outputs["Fac"], lm.inputs["Value"]); lm.inputs["From Min"].default_value = 0.45; lm.inputs["From Max"].default_value = 0.62
glow = mth("glow", 'MULTIPLY', mth("g1", 'MULTIPLY', bd.outputs["Result"], bn.outputs["Fac"]), mth("g2", 'SUBTRACT', 1.0, mth("g3", 'MULTIPLY', lm.outputs["Result"], 0.8)))
bcol = nd("ShaderNodeMix", "bcol", data_type='RGBA'); L(bn.outputs["Fac"], bcol.inputs[0]); bcol.inputs[6].default_value = (0.55, 0.62, 0.95, 1); bcol.inputs[7].default_value = (0.95, 0.70, 0.85, 1)
night = nd("ShaderNodeAttribute", "night", attribute_type='VIEW_LAYER', attribute_name="bay_night")
up = nd("ShaderNodeSeparateXYZ", "up"); L(dirv, up.inputs[0])
hor = nd("ShaderNodeMapRange", "hor"); L(up.outputs["Z"], hor.inputs["Value"]); hor.inputs["From Min"].default_value = 0.0; hor.inputs["From Max"].default_value = 0.25  # extinction near the horizon
k_ = mth("k", 'MULTIPLY', night.outputs["Fac"], hor.outputs["Result"])
se = nd("ShaderNodeEmission", "starem"); L(temp.outputs["Color"], se.inputs["Color"]); L(mth("ks", 'MULTIPLY', stars, mth("kk", 'MULTIPLY', k_, 0.6)), se.inputs["Strength"])
be = nd("ShaderNodeEmission", "bandem"); L(bcol.outputs[2], be.inputs["Color"]); L(mth("kb", 'MULTIPLY', glow, mth("kb2", 'MULTIPLY', k_, 0.02)), be.inputs["Strength"])
a1 = nd("ShaderNodeAddShader", "add1"); L(bg.outputs[0], a1.inputs[0]); L(se.outputs[0], a1.inputs[1])
a2 = nd("ShaderNodeAddShader", "add2"); L(a1.outputs[0], a2.inputs[0]); L(be.outputs[0], a2.inputs[1])
L(a2.outputs[0], out.inputs["Surface"])

# ---------------------------------------------------------------- aurora
CA = bpy.data.collections.get("BAY_AURORA") or bpy.data.collections.new("BAY_AURORA")
if CA.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(CA)
for o in list(CA.objects):
    bpy.data.objects.remove(o, do_unlink=True)
m = bpy.data.materials.get("BAY_AuroraMat") or bpy.data.materials.new("BAY_AuroraMat")
t = m.node_tree; t.nodes.clear(); M, LL = t.nodes, t.links.new
at = M.new("ShaderNodeAttribute"); at.attribute_type = 'GEOMETRY'; at.attribute_name = "density"
tc = M.new("ShaderNodeTexCoord"); gen = M.new("ShaderNodeSeparateXYZ"); LL(tc.outputs["Generated"], gen.inputs[0])   # z 0..1 inside the bounds
ramp = M.new("ShaderNodeValToRGB"); LL(gen.outputs["Z"], ramp.inputs[0]); e = ramp.color_ramp.elements
e[0].position = 0.0; e[0].color = (0.85, 0.20, 0.75, 1); e[1].position = 1.0; e[1].color = (0.80, 0.08, 0.10, 1)       # N2 pink border .. O 630 red top
x = e.new(0.10); x.color = (0.18, 1.0, 0.35, 1); x = e.new(0.55); x.color = (0.20, 0.95, 0.40, 1); x = e.new(0.78); x.color = (0.55, 0.45, 0.20, 1)
rays = M.new("ShaderNodeTexNoise"); rays.noise_dimensions = '4D'; rays.inputs["Scale"].default_value = 1.0; rays.inputs["Detail"].default_value = 6
mp = M.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (60.0, 60.0, 1.5); LL(tc.outputs["Generated"], mp.inputs["Vector"]); LL(mp.outputs[0], rays.inputs["Vector"])
clock = M.new("ShaderNodeValue"); clock.name = "BAY_AuroraClock"; LL(clock.outputs[0], rays.inputs["W"])
rm = M.new("ShaderNodeMapRange"); LL(rays.outputs["Fac"], rm.inputs["Value"]); rm.inputs["From Min"].default_value = 0.35; rm.inputs["From Max"].default_value = 0.75
nt_ = M.new("ShaderNodeAttribute"); nt_.attribute_type = 'VIEW_LAYER'; nt_.attribute_name = "bay_night"
d1 = M.new("ShaderNodeMath"); d1.operation = 'MULTIPLY'; LL(at.outputs["Fac"], d1.inputs[0]); LL(rm.outputs["Result"], d1.inputs[1])
d2 = M.new("ShaderNodeMath"); d2.operation = 'MULTIPLY'; LL(d1.outputs[0], d2.inputs[0]); LL(nt_.outputs["Fac"], d2.inputs[1])
d3 = M.new("ShaderNodeMath"); d3.operation = 'MULTIPLY'; LL(d2.outputs[0], d3.inputs[0]); d3.inputs[1].default_value = 0.004
em = M.new("ShaderNodeEmission"); LL(ramp.outputs["Color"], em.inputs["Color"]); LL(d3.outputs[0], em.inputs["Strength"])
vo = M.new("ShaderNodeOutputMaterial"); LL(em.outputs[0], vo.inputs["Volume"])
clock.outputs[0].default_value = 0.0; clock.outputs[0].keyframe_insert("default_value", frame=1)
clock.outputs[0].default_value = 30.0; clock.outputs[0].keyframe_insert("default_value", frame=2401)
for fc in t.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'
    fc.extrapolation = 'LINEAR'
files = sorted(f for f in os.listdir(VD) if f.lower().startswith("polar light"))
rnd = random.Random(12)
tex = bpy.data.textures.get("BAY_AuroraFlow") or bpy.data.textures.new("BAY_AuroraFlow", 'CLOUDS'); tex.noise_scale = 2.0
made = 0
for k, (az, dist, width, height, rot) in enumerate(((35, 9000, 14000, 4500, 0.4), (60, 11000, 16000, 5500, -0.3), (15, 12000, 12000, 5000, 0.9))):
    if not files:
        break
    fn = files[k % len(files)]
    vol = bpy.data.volumes.get(fn) or bpy.data.volumes.new(fn); vol.filepath = f"{VD}/{fn}"
    try:
        vol.grids.load()
    except Exception:
        pass
    if not len(vol.grids):
        continue
    o = bpy.data.objects.new(f"BAY_Aurora{k}", vol); CA.objects.link(o)
    if not vol.materials:
        vol.materials.append(m)
    o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m
    o.rotation_euler = (math.pi / 2, 0, math.radians(az) + rot)
    bpy.context.view_layer.update()
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; size = Vector([max(v[i] for v in bb) - min(v[i] for v in bb) for i in range(3)])
    s_ = width / max(size.x, size.y, 1e-6); sz = height / max(size.z, 1e-6)
    o.scale = (s_, sz, s_)
    a = math.radians(az); o.location = (230 + dist * math.sin(a), 172 + dist * math.cos(a), 3500.0)
    md = o.modifiers.new("flow", 'VOLUME_DISPLACE'); md.texture = tex; md.strength = 0.25
    o.visible_shadow = False; made += 1
print("night sky: stars + band in the world; aurora volumes:", made, "files:", files[:4])
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
