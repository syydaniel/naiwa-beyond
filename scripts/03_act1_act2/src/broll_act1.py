"""Opening B-roll sets in 3D (modeled after GPT plates 42 / 43, which are references only): a dried lotus pond with a
stranded rowboat and a broken pier; three abandoned domed mud huts with fluttering cloth strips, a wind chime, sand drifts.
Built in scene Dust at remote spots (out of every other camera's view). Re-runnable."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
R_ = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
col = bpy.data.collections.get("BROLL_A1") or bpy.data.collections.new("BROLL_A1")
if col.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(col)
for o in list(col.objects):
    bpy.data.objects.remove(o, do_unlink=True)
rnd = random.Random(7)
POND = Vector((46.0, 30.0, 0.0)); HUTS = Vector((-46.0, 14.0, 0.0))


def obj(name, me):
    o = bpy.data.objects.new(name, me); col.objects.link(o); return o


def img(path):
    return bpy.data.images.load(path, check_existing=True)


def mat_tex(name, path, rough=0.85, bump=0.4, scale=1.0, tint=(1, 1, 1, 1)):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled")
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    L(tc.outputs["UV"], mp.inputs["Vector"])
    ti = N.new("ShaderNodeTexImage"); ti.image = img(path); L(mp.outputs[0], ti.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    L(ti.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = tint; L(mx.outputs[2], bs.inputs["Base Color"])
    bw = N.new("ShaderNodeRGBToBW"); L(ti.outputs["Color"], bw.inputs[0])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.004
    L(bw.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    bs.inputs["Roughness"].default_value = rough
    L(bs.outputs[0], out.inputs[0])
    return m


WOOD = mat_tex("BR_Wood", f"{R_}/tex/gpt3/19_old_wood.png", rough=0.8, bump=0.6, scale=1.0, tint=(0.82, 0.74, 0.64, 1))
PAINT = mat_tex("BR_BoatPaint", f"{R_}/tex/gpt3/19_old_wood.png", rough=0.7, bump=0.5, scale=1.0, tint=(0.42, 0.58, 0.55, 1))
MUD = bpy.data.materials["DU_Mud"]


def uv_box(me, s=1.0):
    bm = bmesh.new(); bm.from_mesh(me)
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co; u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            l[uv].uv = (u * s, v * s)
    bm.to_mesh(me); bm.free()


def box(name, size, loc, rot=(0, 0, 0), mat=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts); bm.to_mesh(me); bm.free(); uv_box(me, 1.5)
    o = obj(name, me); o.location = loc; o.rotation_euler = rot
    if mat: me.materials.append(mat)
    return o


def cyl(name, r, h, loc, rot=(0, 0, 0), mat=None, seg=14):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=max(seg, 20), radius1=r, radius2=r * 0.92, depth=h)
    for v in bm.verts:                                                   # hand-hewn: slightly irregular
        v.co.x *= 1 + 0.06 * noise.noise(v.co * 9); v.co.y *= 1 + 0.06 * noise.noise(v.co * 9 + Vector((3, 1, 2)))
    bm.to_mesh(me); bm.free(); uv_box(me, 2.0)
    for poly in me.polygons:
        poly.use_smooth = True
    o = obj(name, me); o.location = loc; o.rotation_euler = rot
    if mat: me.materials.append(mat)
    return o


# ======================================================================= the dried pond
# basin: a fine grid around the boat, sunk gently, cracks displaced from the mud texture
me = bpy.data.meshes.new("BR_PondBed"); bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=180, y_segments=140, size=1.0)
for v in bm.verts:
    x, y = v.co.x * 9.0, v.co.y * 7.0
    r = math.hypot(x / 8.0, y / 6.0)
    v.co = Vector((x, y, -0.35 * max(0.0, 1 - r * r) + 0.04 * noise.noise(Vector((x * 0.6, y * 0.6, 0.0)))))
bm.to_mesh(me); bm.free()
pond = obj("BR_PondBed", me); pond.location = POND + Vector((0, 0, 0.005))
me.materials.append(MUD)
for poly in me.polygons:
    poly.use_smooth = True
dsp = pond.modifiers.new("cracks", 'DISPLACE')
tx = bpy.data.textures.get("BR_CrackTex") or bpy.data.textures.new("BR_CrackTex", 'IMAGE')
tx.image = img(f"{R_}/tex/gpt/gpt_cracked_mud.png") if __import__("os").path.exists(f"{R_}/tex/gpt/gpt_cracked_mud.png") else None
dsp.texture = tx; dsp.texture_coords = 'GLOBAL'; dsp.strength = 0.035; dsp.mid_level = 0.6

# rowboat: lofted U sections, tapered bow / stern, half sunk and tilted
def hull(name, L=3.2, B=1.05, D=0.48, n=24, m=12):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rows = []
    for i in range(n + 1):
        t = i / n; x = (t - 0.5) * L
        w = B / 2 * (math.sin(math.pi * t) ** 0.55); d = D * (0.75 + 0.25 * math.sin(math.pi * t)); sheer = 0.12 * (2 * t - 1) ** 2
        row = []
        for j in range(m + 1):
            a = math.pi * j / m
            row.append(bm.verts.new((x, -math.cos(a) * w, -math.sin(a) * d + sheer)))
        rows.append(row)
    for i in range(n):
        for j in range(m):
            bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    bm.to_mesh(me); bm.free(); uv_box(me, 1.2)
    o = obj(name, me); s = o.modifiers.new("thick", 'SOLIDIFY'); s.thickness = 0.03; s.offset = 1.0
    o.modifiers.new("sub", 'SUBSURF').levels = 1
    for poly in me.polygons:
        poly.use_smooth = True
    return o


boat = hull("BR_Boat"); boat.data.materials.append(PAINT)
boat.location = POND + Vector((0.6, 1.4, 0.36)); boat.rotation_euler = (math.radians(5), math.radians(-7), math.radians(28))
for k, xo in enumerate((-0.55, 0.45)):                                   # thwarts and oars, parented to the hull
    th = box(f"BR_Thwart{k}", (0.22, 0.98, 0.035), (xo, 0, 0.0), mat=WOOD); th.parent = boat
oar = cyl("BR_Oar", 0.025, 2.2, (0.1, 0.18, -0.12), rot=(0, math.radians(84), math.radians(7)), mat=WOOD); oar.parent = boat
blade = box("BR_OarBlade", (0.42, 0.13, 0.015), (1.15, 0.27, -0.11), rot=(0, math.radians(-6), math.radians(7)), mat=WOOD); blade.parent = boat
# broken pier: posts and planks heading out over the dry bed, ending in nothing, a few planks missing
pier0 = POND + Vector((2.6, 3.4, 0.0)); pdir = Vector((-0.42, -0.91, 0)).normalized(); side = Vector((-pdir.y, pdir.x, 0))
for i in range(5):
    for s_ in (-0.62, 0.62):
        h = 0.95 + rnd.uniform(-0.12, 0.22) - i * 0.05
        p = pier0 + pdir * (i * 1.35) + side * s_
        cyl(f"BR_Post{i}{'L' if s_ < 0 else 'R'}", 0.075, h, p + Vector((0, 0, h / 2 - 0.25)), rot=(rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), 0), mat=WOOD)
yaw = math.atan2(pdir.y, pdir.x)
for i in range(22):
    if i in (9, 13, 14, 18):
        continue
    p = pier0 + pdir * (i * 0.27 - 0.1) + Vector((0, 0, 0.58 - i * 0.012))
    box(f"BR_Plank{i}", (0.24, 1.42 + rnd.uniform(-0.06, 0.06), 0.045), p, rot=(rnd.uniform(-0.03, 0.03), rnd.uniform(-0.04, 0.04), yaw + rnd.uniform(-0.05, 0.05)), mat=WOOD)
box("BR_PlankFallen", (0.24, 1.3, 0.045), pier0 + pdir * 3.0 + side * 0.9 + Vector((0, 0, 0.06)), rot=(0.4, 0.1, yaw + 0.6), mat=WOOD)
# dead lotus: linked copies of existing stalks + pods around the boat
srcs = [o for o in bpy.data.objects if o.name.startswith("DU_Lotus") and o.type == 'CURVE'][:12]
for i in range(46):
    s0 = rnd.choice(srcs)
    c = s0.copy(); col.objects.link(c); c.parent = None
    a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0.8, 7.0)
    c.location = POND + Vector((math.cos(a) * r * 1.2, math.sin(a) * r * 0.9, -0.02)); c.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
    pod_name = s0.name + "_Pod"
    if bpy.data.objects.get(pod_name):
        pc_ = bpy.data.objects[pod_name].copy(); col.objects.link(pc_)
        rel = bpy.data.objects[pod_name].matrix_world.translation - s0.matrix_world.translation
        pc_.parent = None; pc_.location = c.location + Matrix.Rotation(c.rotation_euler.z - s0.rotation_euler.z, 3, 'Z') @ rel

# ======================================================================= the abandoned huts
ADOBE = bpy.data.materials.get("BR_Adobe") or bpy.data.materials.new("BR_Adobe")
ADOBE.use_nodes = True; nt = ADOBE.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 8.0
vo = N.new("ShaderNodeTexVoronoi"); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value = 2.6
cr = N.new("ShaderNodeValToRGB"); L(nz.outputs["Fac"], cr.inputs[0])
cr.color_ramp.elements[0].color = (0.42, 0.30, 0.19, 1); cr.color_ramp.elements[1].color = (0.66, 0.50, 0.34, 1)
L(cr.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.95
bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.55
mth = N.new("ShaderNodeMath"); mth.operation = 'MULTIPLY_ADD'; mth.inputs[1].default_value = 0.6; L(vo.outputs["Distance"], mth.inputs[0]); L(nz.outputs["Fac"], mth.inputs[2])
L(mth.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
SAND = bpy.data.materials.get("BR_Sand") or bpy.data.materials.new("BR_Sand")
SAND.use_nodes = True; sb = next(n for n in SAND.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
sb.inputs["Base Color"].default_value = (0.70, 0.55, 0.38, 1); sb.inputs["Roughness"].default_value = 0.92
CLOTH = bpy.data.materials.get("BR_Cloth") or bpy.data.materials.new("BR_Cloth")
CLOTH.use_nodes = True; cb = next(n for n in CLOTH.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
cb.inputs["Base Color"].default_value = (0.42, 0.10, 0.06, 1); cb.inputs["Roughness"].default_value = 0.9
cb.inputs["Subsurface Weight"].default_value = 0.0; cb.inputs["Sheen Weight"].default_value = 0.3


def hut(name, center, R=1.8, H=1.5, door_yaw=0.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
    for v in bm.verts:                                                     # a dome on a straight round wall, lumpy hand-made shape
        x, y, z = v.co
        rr = math.hypot(x, y)
        if z <= 0:                                                         # lower hemisphere -> vertical wall from 0 to H
            if rr > 1e-6:
                x, y = x / rr, y / rr
            v.co = Vector((x * R, y * R, H * (1.0 + z)))
        else:
            v.co = Vector((x * R, y * R, H + z * R * 0.95))
        k = 1 + 0.035 * noise.noise(v.co * 1.7)
        v.co.x *= k; v.co.y *= k
    bm.to_mesh(me); bm.free()
    o = obj(name, me); o.location = center; o.rotation_euler = (0, 0, door_yaw)
    me.materials.append(ADOBE)
    for poly in me.polygons:
        poly.use_smooth = True
    door = box(name + "_DoorCut", (0.5, 0.9, 1.25), (R, 0, 0.62), mat=None); door.parent = o; door.display_type = 'WIRE'; door.hide_render = True
    b = o.modifiers.new("door", 'BOOLEAN'); b.object = door; b.operation = 'DIFFERENCE'
    s = o.modifiers.new("wall", 'SOLIDIFY'); s.thickness = 0.16
    lint = box(name + "_Lintel", (0.16, 1.05, 0.12), (R + 0.02, 0, 1.28), mat=WOOD); lint.parent = o
    drift = bpy.data.meshes.new(name + "_Drift"); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 1.4, v.co.y * 0.7, max(0.0, v.co.z) * 0.35))
    bm.to_mesh(drift); bm.free(); dr = obj(name + "_Drift", drift); dr.data.materials.append(SAND)
    dr.parent = o; dr.location = (R * 0.6, -R * 0.75, 0); dr.rotation_euler = (0, 0, 0.9)
    for poly in drift.polygons:
        poly.use_smooth = True
    return o


h1 = hut("BR_Hut1", HUTS, door_yaw=math.radians(152))                    # doors face west: grazing late light
h2 = hut("BR_Hut2", HUTS + Vector((4.6, 3.6, 0)), R=1.5, H=1.3, door_yaw=math.radians(160))
h3 = hut("BR_Hut3", HUTS + Vector((8.8, 8.0, 0)), R=1.3, H=1.1, door_yaw=math.radians(168))
bpy.context.view_layer.update()                                            # world matrices of the huts for the props below
# cloth strips at hut 1's door: thin subdivided strips, fluttering by a time-driven wave + noise displace (deterministic)
d_world = h1.matrix_world @ Vector((1.8 + 0.12, 0, 1.25))
for k in range(4):
    me = bpy.data.meshes.new(f"BR_Cloth{k}"); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=4, y_segments=24, size=0.5)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.13, 0.0, -(v.co.y + 0.5) * (0.62 + 0.12 * k)))
    bm.to_mesh(me); bm.free()
    c = obj(f"BR_Cloth{k}", me); me.materials.append(CLOTH)
    c.location = d_world + h1.matrix_world.to_3x3() @ Vector((0.02, -0.38 + k * 0.24, 0)); c.rotation_euler = (0, 0, h1.rotation_euler.z + math.pi / 2)
    w = c.modifiers.new("flutter", 'WAVE'); w.use_normal = True; w.use_x = False; w.use_y = True
    w.height = 0.07; w.width = 0.30; w.speed = 0.35 + 0.06 * k; w.time_offset = -k * 7; w.start_position_x = 0
    t = bpy.data.textures.get("BR_ClothNoise") or bpy.data.textures.new("BR_ClothNoise", 'CLOUDS'); t.noise_scale = 0.4
    dp = c.modifiers.new("gust", 'DISPLACE'); dp.texture = t; dp.strength = 0.08; dp.texture_coords = 'GLOBAL'
    c.modifiers.new("sub", 'SUBSURF').levels = 1
    for poly in me.polygons:
        poly.use_smooth = True
# wind chime: a ring and five rods, gently swinging (rotation noise)
ch = cyl("BR_ChimeRing", 0.07, 0.015, d_world + h1.matrix_world.to_3x3() @ Vector((0.05, 0.55, -0.15)), mat=WOOD, seg=16)
for k in range(5):
    a = k / 5 * 2 * math.pi
    r = cyl(f"BR_ChimeRod{k}", 0.008, 0.22 + 0.04 * k, (math.cos(a) * 0.05, math.sin(a) * 0.05, -0.16 - 0.02 * k), mat=WOOD, seg=8)
    r.parent = ch
ch.rotation_mode = 'XYZ'; ch.keyframe_insert("rotation_euler", frame=1)
for axis in (0, 1):
    fc = next(fc for fc in fcurves_of(ch.animation_data.action) if fc.data_path == "rotation_euler" and fc.array_index == axis)
    m_ = fc.modifiers.new('NOISE'); m_.scale = 14 + 4 * axis; m_.strength = 0.25; m_.phase = 3 * axis
# a clay pot by the door
me = bpy.data.meshes.new("BR_Pot"); bm = bmesh.new()
prof = [(0.0, 0.0), (0.16, 0.0), (0.22, 0.12), (0.24, 0.24), (0.18, 0.38), (0.1, 0.44), (0.11, 0.48)]
ring = [bm.verts.new((x, 0, z)) for x, z in prof]
for a_, b_ in zip(ring, ring[1:]):
    bm.edges.new((a_, b_))
bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=24, use_duplicate=False)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
bm.to_mesh(me); bm.free(); pot = obj("BR_Pot", me); me.materials.append(ADOBE)
pot.location = h1.matrix_world @ Vector((2.2, 0.75, 0)); pot.rotation_euler = (0.12, 0.05, 0)
for poly in me.polygons:
    poly.use_smooth = True
# dead stalks around the huts too
for i in range(28):
    s0 = rnd.choice(srcs); c = s0.copy(); col.objects.link(c); c.parent = None
    c.location = HUTS + Vector((rnd.uniform(-12, 6), rnd.uniform(-8, 10), -0.02)); c.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
print("B-roll sets built:", len(col.objects), "objects")
