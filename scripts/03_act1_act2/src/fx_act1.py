"""Act 1 launch FX: the flash on Grandpa (light-linked), whiskers in the blast, pebbles that jump on the trembling ground,
dead stalks shaking, a gust that whips the sand streaks and motes when the shock arrives. Deterministic. Re-runnable."""
import bpy, math, random
from mathutils import Vector, noise
R_ = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
GPOS = Vector((-0.40, 14.2, 0.0)); PAD = Vector((-95.0, 260.0, 0.0))
dpad = Vector(((PAD - GPOS).x, (PAD - GPOS).y, 0)).normalized()
IGN, SHOCK = 801, 820                 # flash, then the pressure wave (~0.8 s later at 270 m)
col = bpy.data.collections["LAUNCH_SIM"]


def at(f):
    sc.frame_set(f); bpy.context.view_layer.update()


# ---- 1. flash key on Grandpa (and his eyes): orange, flickering, only he receives it
rc = bpy.data.collections.get("FLASH_RECV") or bpy.data.collections.new("FLASH_RECV")
for o in list(rc.objects):
    rc.objects.unlink(o)
for n in ("Grandpa_Body", "Grandpa_Lid", "Grandpa_Lid.001", "Grandpa_Eye", "Grandpa_Eye.001", "Grandpa_Whisker.L",
          "Grandpa_Whisker.R", "Grandpa_Stick", "Grandpa_Mouth", "DU_HeroLotus_Pod"):
    if bpy.data.objects.get(n):
        rc.objects.link(bpy.data.objects[n])
fk = bpy.data.objects.get("LA_FlashKey")
if fk is None:
    fk = bpy.data.objects.new("LA_FlashKey", bpy.data.lights.new("LA_FlashKey", 'AREA')); col.objects.link(fk)
fk.data.shape = 'DISK'; fk.data.size = 1.2; fk.data.color = (1.0, 0.68, 0.34)
fk.location = GPOS + dpad * 3.2 + Vector((0, 0, 1.9))
fk.rotation_euler = ((GPOS + Vector((0, 0, 0.9))) - fk.location).to_track_quat('-Z', 'Y').to_euler()
fk.light_linking.receiver_collection = rc
ld = fk.data
if ld.animation_data:
    ld.animation_data_clear()
for f, e in ((1, 0.0), (IGN - 1, 0.0), (IGN, 15.0), (IGN + 2, 130.0), (IGN + 10, 60.0), (SHOCK, 55.0), (860, 45.0), (960, 35.0)):
    ld.energy = e; ld.keyframe_insert("energy", frame=f)
fc = next(fc for fc in fcurves_of(ld.animation_data.action) if fc.data_path == "energy")
nm = fc.modifiers.new('NOISE'); nm.scale = 1.3; nm.strength = 20; nm.phase = 7; nm.use_restricted_range = True
nm.frame_start, nm.frame_end, nm.blend_in, nm.blend_out = IGN + 3, 960, 4, 0

# ---- 2. whiskers flutter in the blast (tips move with the wind from the pad, decaying turbulence)
rng = random.Random(5)
for wn, seed in (("Grandpa_Whisker.L", 1.7), ("Grandpa_Whisker.R", 4.3)):
    w = bpy.data.objects[wn]; sp = w.data.splines[0]
    pts = sp.bezier_points if len(sp.bezier_points) else sp.points
    if w.data.animation_data:
        w.data.animation_data_clear()
    if "whisker_rest" not in w.keys():                      # remember the groomed shape once (re-runs must not drift)
        w["whisker_rest"] = [c for p in pts for c in p.co]
    flat = list(w["whisker_rest"]); dim = len(pts[0].co)
    rest = [tuple(flat[i * dim:(i + 1) * dim]) for i in range(len(pts))]
    for f in range(SHOCK - 2, 961, 2):
        at(f)
        inv = w.matrix_world.inverted().to_3x3()
        t = f - SHOCK
        amp = 0.0 if t < 0 else min(1.0, t / 4.0) * (0.55 + 0.45 * math.exp(-t / 30.0))
        for i, p in enumerate(pts):
            k = (i / max(1, len(pts) - 1)) ** 1.6                  # root stays, tip moves most
            n = noise.noise_vector(Vector((f * 0.23, seed, i * 0.7)))
            off = (-dpad * 0.022 + Vector((n.x * 0.010, n.y * 0.010, n.z * 0.008 + 0.006))) * amp * k
            loc = inv @ off
            p.co = (rest[i][0] + loc.x, rest[i][1] + loc.y, rest[i][2] + loc.z) + ((rest[i][3],) if len(rest[i]) == 4 else ())
            p.keyframe_insert("co", frame=f)
            if hasattr(p, "handle_left"):
                p.handle_left_type = p.handle_right_type = 'AUTO'

# ---- 3. pebbles on the trembling ground in front of the ground camera
cam = bpy.data.objects["CAM_A1_ground"]; at(848)
cp = cam.matrix_world.translation.copy()
center = Vector((cp.x, cp.y, 0)) + dpad * 0.75
ng = bpy.data.node_groups.get("LA_PebblesGN") or bpy.data.node_groups.new("LA_PebblesGN", 'GeometryNodeTree')
ng.nodes.clear(); ng.interface.clear()
ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
N = ng.nodes; L = ng.links.new
go = N.new("NodeGroupOutput")
pts_ = N.new("GeometryNodePoints"); pts_.inputs["Count"].default_value = 420
rv = N.new("FunctionNodeRandomValue"); rv.data_type = 'FLOAT_VECTOR'
rv.inputs[0].default_value = (-0.7, -0.35, 0.0); rv.inputs[1].default_value = (0.7, 0.9, 0.0); rv.inputs["Seed"].default_value = 31
idx = N.new("GeometryNodeInputIndex")
t = N.new("GeometryNodeInputSceneTime")
TREM = N.new("ShaderNodeValue"); TREM.name = TREM.label = "TREMOR"
# jump height = tremor * |noise(index, time * 9)|^2 ; little lateral skitter
nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '2D'; nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 0.0
ts = N.new("ShaderNodeMath"); ts.operation = 'MULTIPLY'; ts.inputs[1].default_value = 9.0; L(t.outputs["Seconds"], ts.inputs[0])
cv = N.new("ShaderNodeCombineXYZ"); L(idx.outputs[0], cv.inputs[0]); L(ts.outputs[0], cv.inputs[1]); L(cv.outputs[0], nz.inputs["Vector"])
j = N.new("ShaderNodeMath"); j.operation = 'SUBTRACT'; L(nz.outputs["Fac"], j.inputs[0]); j.inputs[1].default_value = 0.5
ja = N.new("ShaderNodeMath"); ja.operation = 'MAXIMUM'; L(j.outputs[0], ja.inputs[0]); ja.inputs[1].default_value = 0.0
jh = N.new("ShaderNodeMath"); jh.operation = 'MULTIPLY'; L(ja.outputs[0], jh.inputs[0]); L(TREM.outputs[0], jh.inputs[1])
up = N.new("ShaderNodeCombineXYZ"); L(jh.outputs[0], up.inputs[2])
add = N.new("ShaderNodeVectorMath"); add.operation = 'ADD'; L(rv.outputs[0], add.inputs[0]); L(up.outputs[0], add.inputs[1])
L(add.outputs[0], pts_.inputs["Position"])
ico = N.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 1.0; ico.inputs["Subdivisions"].default_value = 2
iop = N.new("GeometryNodeInstanceOnPoints"); L(pts_.outputs[0], iop.inputs["Points"]); L(ico.outputs[0], iop.inputs["Instance"])
rs = N.new("FunctionNodeRandomValue"); rs.data_type = 'FLOAT_VECTOR'; rs.inputs[0].default_value = (0.003, 0.0025, 0.0018)
rs.inputs[1].default_value = (0.022, 0.018, 0.012); rs.inputs["Seed"].default_value = 32; L(rs.outputs[0], iop.inputs["Scale"])
rr = N.new("FunctionNodeRandomValue"); rr.data_type = 'FLOAT_VECTOR'; rr.inputs[0].default_value = (0, 0, 0); rr.inputs[1].default_value = (6.3, 6.3, 6.3)
rr.inputs["Seed"].default_value = 33
spin = N.new("ShaderNodeVectorMath"); spin.operation = 'SCALE'; L(rr.outputs[0], spin.inputs[0]); L(TREM.outputs[0], spin.inputs["Scale"])
rot = N.new("ShaderNodeVectorMath"); rot.operation = 'ADD'; L(rr.outputs[0], rot.inputs[0]); L(spin.outputs[0], rot.inputs[1])
L(rot.outputs[0], iop.inputs["Rotation"])
pm = bpy.data.materials.get("LA_PebbleM") or bpy.data.materials.new("LA_PebbleM")
pm.use_nodes = True; pb = next(n for n in pm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
pb.inputs["Base Color"].default_value = (0.30, 0.23, 0.16, 1); pb.inputs["Roughness"].default_value = 0.85
sm = N.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = pm
L(iop.outputs[0], sm.inputs["Geometry"]); L(sm.outputs[0], go.inputs[0])
peb = bpy.data.objects.get("LA_Pebbles")
if peb is None:
    peb = bpy.data.objects.new("LA_Pebbles", bpy.data.meshes.new("LA_Pebbles")); bpy.data.collections["DUST_ENV"].objects.link(peb)
md = peb.modifiers.get("GN") or peb.modifiers.new("GN", 'NODES'); md.node_group = ng
peb.location = center; peb.rotation_euler = (0, 0, math.atan2(dpad.y, dpad.x) - math.pi / 2)
peb.animation_data_clear()
key_obj(peb, 1, hide=True); key_obj(peb, 837, hide=False); key_obj(peb, 861, hide=True)     # only in the ground shot
for fc_ in fcurves_of(peb.animation_data.action):
    for k in fc_.keyframe_points:
        k.interpolation = 'CONSTANT'
if ng.animation_data:
    ng.animation_data_clear()
for f, v in ((1, 0.0), (SHOCK - 1, 0.0), (SHOCK + 3, 0.05), (SHOCK + 14, 0.035), (860, 0.03), (960, 0.02)):
    TREM.outputs[0].default_value = v; TREM.outputs[0].keyframe_insert("default_value", frame=f)

# ---- 4. dead stalks near the ground camera shake (base stays planted: origin is the base)
stalks = [o for o in sc.objects if o.type == 'CURVE' and o.name.startswith(("DU_Lotus", "DU_HeroLotus")) and
          (o.matrix_world.translation - cp).length < 4.0]
for k, o in enumerate(stalks):
    o.rotation_mode = 'XYZ'
    o.keyframe_insert("rotation_euler", frame=SHOCK - 1)
    for axis in (0, 1):
        fc_ = next(c for c in fcurves_of(o.animation_data.action) if c.data_path == "rotation_euler" and c.array_index == axis)
        for old in list(fc_.modifiers):
            fc_.modifiers.remove(old)
        m_ = fc_.modifiers.new('NOISE'); m_.scale = 1.6 + 0.3 * k; m_.strength = 0.07; m_.phase = 11 * k + axis * 3
        m_.use_restricted_range = True; m_.frame_start, m_.frame_end, m_.blend_in, m_.blend_out = SHOCK, 960, 3, 0

# ---- 5. the shock gust: extra wind displacement for the sand streaks and motes (monotonic, so no snapping)
for gn, disp in (("DU_StreaksGN", 9.0), ("DU_MotesGN", 3.0)):
    g = bpy.data.node_groups[gn]
    v = g.nodes.get("GUST_DISP") or g.nodes.new("ShaderNodeValue"); v.name = v.label = "GUST_DISP"
    add2 = next(n for n in g.nodes if n.type == 'VECT_MATH' and n.operation == 'ADD' and any(l.from_node.type == 'TEX_NOISE' or (l.from_node.type == 'VECT_MATH' and l.from_node.operation == 'SCALE' and l.from_node.inputs[0].is_linked) for l in g.links if l.to_node == n))
    sc_ = g.nodes.get("GUST_VEC") or g.nodes.new("ShaderNodeVectorMath"); sc_.name = "GUST_VEC"; sc_.operation = 'SCALE'
    w_ = -dpad; sc_.inputs[0].default_value = (w_.x, w_.y, 0.05)
    g.links.new(v.outputs[0], sc_.inputs["Scale"])
    ad = g.nodes.get("GUST_ADD") or g.nodes.new("ShaderNodeVectorMath"); ad.name = "GUST_ADD"; ad.operation = 'ADD'
    if not ad.inputs[0].is_linked:
        out_link = next(l for l in g.links if l.from_node == add2)
        dst = out_link.to_socket
        g.links.new(add2.outputs[0], ad.inputs[0]); g.links.new(sc_.outputs[0], ad.inputs[1]); g.links.new(ad.outputs[0], dst)
    if g.animation_data:
        g.animation_data_clear()
    for f, d_ in ((1, 0.0), (SHOCK, 0.0), (SHOCK + 18, disp * 0.6), (860, disp), (960, disp * 1.5)):
        v.outputs[0].default_value = d_; v.outputs[0].keyframe_insert("default_value", frame=f)
print("launch fx set: stalks", len(stalks))
