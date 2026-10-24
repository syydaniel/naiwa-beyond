"""Scene 'Dust': the dying homeworld. Matte-painting backplate + 3D cracked lakebed, dead lotus, the last puddle,
low dust-filtered sun. exec inside Blender."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
exec(open("~/Movies/NAIWA_BEYOND/src/b_common.py").read())
random.seed(3)
GPT = f"{TEX}/gpt"

w = bpy.data.worlds.get("W_Dust") or bpy.data.worlds.new("W_Dust")
w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = N(nt, "ShaderNodeOutputWorld", (400, 0))
bg = N(nt, "ShaderNodeBackground", (200, 0), in_Color=(0.30, 0.24, 0.17, 1), in_Strength=0.55)
L(nt, bg.outputs[0], out.inputs[0])
w.sun_threshold = 1e6
sc = scene("Dust", w)
bpy.context.window.scene = sc
C = coll(sc, "DUST_ENV")
for ob in list(C.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

# ------------------------------------------------------------------ sun (dim, warm, behind dust: soft)
sun = bpy.data.objects.new("DU_Sun", bpy.data.lights.new("DU_Sun", 'SUN')); C.objects.link(sun)
sun.data.energy = 2.6; sun.data.color = (1.0, 0.74, 0.48); sun.data.angle = math.radians(6)
SUN_DIR = Vector((-0.55, 0.75, 0.30)).normalized()       # to the sun: front-left, low (matches the plate)
sun.rotation_euler = (-SUN_DIR).to_track_quat('-Z', 'Y').to_euler()

# ------------------------------------------------------------------ ground: displaced cracked mud (near patch) + far plane
mud = img(f"{GPT}/gpt_cracked_mud.png", 'sRGB')
tex = bpy.data.textures.get("DU_MudHeight") or bpy.data.textures.new("DU_MudHeight", 'IMAGE')
tex.image = mud; tex.extension = 'REPEAT'; tex.repeat_x = tex.repeat_y = 1


def ground(name, size, segs, loc, disp):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=segs, y_segments=segs, size=size / 2)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    o = bpy.data.objects.new(name, me); C.objects.link(o); o.location = loc
    if disp:
        # displacement in object space: 1 texture tile per 1.5 m
        uvl = me.uv_layers.new().data
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                uvl[li].uv = ((co.x + loc[0]) / 1.5, (co.y + loc[1]) / 1.5)
        dm = o.modifiers.new("Disp", 'DISPLACE'); dm.texture = tex; dm.texture_coords = 'UV'; dm.strength = 0.03; dm.mid_level = 0.55
    return o


g_near = ground("DU_Ground", 40.0, 700, (0, 14, 0), True)
g_far = ground("DU_GroundFar", 1600.0, 4, (0, 700, -0.02), False)
m, nt, out = mat("DU_Mud")
tc = N(nt, "ShaderNodeTexCoord", (-1400, 0))
mp = N(nt, "ShaderNodeVectorMath", (-1200, 0), operation='SCALE', in_Scale=1.0 / 1.5)
L(nt, tc.outputs["Object"], mp.inputs[0])
# object coords differ per object: use world position instead (Geometry > Position) for a seamless tile across both grounds
geo = N(nt, "ShaderNodeNewGeometry", (-1400, -200))
L(nt, geo.outputs["Position"], mp.inputs[0])
tx = N(nt, "ShaderNodeTexImage", (-950, 0)); tx.image = mud
L(nt, mp.outputs[0], tx.inputs[0])
nz = N(nt, "ShaderNodeTexNoise", (-950, -300), in_Scale=0.06, in_Detail=6.0); L(nt, geo.outputs["Position"], nz.inputs["Vector"])
dust = N(nt, "ShaderNodeMix", (-650, 0), data_type='RGBA', blend_type='MIX')
L(nt, tx.outputs["Color"], dust.inputs[6]); dust.inputs[7].default_value = (0.40, 0.34, 0.26, 1)
dm2 = N(nt, "ShaderNodeMapRange", (-800, -300), in_1=0.35, in_2=0.75, in_3=0.0, in_4=0.5); L(nt, nz.outputs["Fac"], dm2.inputs[0]); L(nt, dm2.outputs[0], dust.inputs[0])
hs = N(nt, "ShaderNodeHueSaturation", (-450, 0), in_Saturation=1.05, in_Value=0.8); L(nt, dust.outputs[2], hs.inputs["Color"])
bs = N(nt, "ShaderNodeBsdfPrincipled", (0, 0), in_Roughness=0.92); L(nt, hs.outputs[0], bs.inputs["Base Color"])
bw = N(nt, "ShaderNodeRGBToBW", (-650, -550)); L(nt, tx.outputs["Color"], bw.inputs[0])
bp = N(nt, "ShaderNodeBump", (-300, -450), in_Strength=0.7, in_Distance=0.012); L(nt, bw.outputs[0], bp.inputs["Height"]); L(nt, bp.outputs[0], bs.inputs["Normal"])
cd = N(nt, "ShaderNodeCameraData", (0, 400))
hz = N(nt, "ShaderNodeMath", (150, 400), operation='MULTIPLY', in_1=-1.0 / 70.0); L(nt, cd.outputs["View Distance"], hz.inputs[0])
hz2 = N(nt, "ShaderNodeMath", (300, 400), operation='EXPONENT'); L(nt, hz.outputs[0], hz2.inputs[0])
hz3 = N(nt, "ShaderNodeMath", (450, 400), operation='SUBTRACT', in_0=1.0); L(nt, hz2.outputs[0], hz3.inputs[1])
hc = N(nt, "ShaderNodeRGB", (150, 200)); hc.name = "HAZE_COL"; hc.outputs[0].default_value = (0.46, 0.34, 0.21, 1)
hem = N(nt, "ShaderNodeEmission", (300, 200), in_Strength=1.0); L(nt, hc.outputs[0], hem.inputs["Color"])
mx = N(nt, "ShaderNodeMixShader", (650, 100)); L(nt, hz3.outputs[0], mx.inputs[0]); L(nt, bs.outputs[0], mx.inputs[1]); L(nt, hem.outputs[0], mx.inputs[2])
L(nt, mx.outputs[0], out.inputs[0])
for g_ in (g_near, g_far):
    g_.data.materials.append(m)

# ------------------------------------------------------------------ backplate (matte painting), camera-facing card
plate = img(f"{GPT}/gpt_dustworld_plate.png", 'sRGB')
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
pme = bpy.data.meshes.new("DU_Plate"); bm.to_mesh(pme); bm.free()
pme.uv_layers.new()
for poly in pme.polygons:
    for li in poly.loop_indices:
        co = pme.vertices[pme.loops[li].vertex_index].co
        pme.uv_layers[0].data[li].uv = (co.x + 0.5, co.y + 0.5)
pl = bpy.data.objects.new("DU_Plate", pme); C.objects.link(pl)
m, nt, out = mat("DU_PlateM")
tc = N(nt, "ShaderNodeTexCoord", (-600, 0))
t2 = N(nt, "ShaderNodeTexImage", (-400, 0)); t2.image = plate; t2.extension = 'EXTEND'
L(nt, tc.outputs["UV"], t2.inputs[0])
gain = N(nt, "ShaderNodeValue", (-400, -250)); gain.name = "PLATE_GAIN"; gain.outputs[0].default_value = 1.0
em = N(nt, "ShaderNodeEmission", (-100, 0)); L(nt, t2.outputs["Color"], em.inputs["Color"]); L(nt, gain.outputs[0], em.inputs["Strength"])
L(nt, em.outputs[0], out.inputs[0])
pl.data.materials.append(m)
pl.visible_shadow = False
for attr in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
    if hasattr(pl, attr):
        setattr(pl, attr, False)


PLATE_HORIZON = 0.47          # plate horizon height, fraction from the top of the painting


def fit_plate(cam, dist=900.0, scale=1.38):
    """parent the plate to a camera, fill the frame, and slide it so the painted horizon sits on the true horizon."""
    pl.parent = cam
    pl.matrix_parent_inverse = Matrix()
    w_ = 2 * dist * math.tan(cam.data.angle_x / 2) * scale
    h_ = w_ / (1940 / 811)
    fwd = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
    pitch = math.asin(max(-1, min(1, fwd.z)))
    y_h = -dist * math.tan(pitch)                       # where the true horizon crosses the plate plane (camera up axis)
    pl.location = (0, y_h - (0.5 - PLATE_HORIZON) * h_, -dist)
    pl.rotation_euler = (0, 0, 0)
    pl.scale = (w_, h_, 1)


# ------------------------------------------------------------------ dead lotus: stems, dried pods, withered leaves
def pod_mesh():
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.035, radius2=0.08, depth=0.075)
    me = bpy.data.meshes.new("DU_PodM"); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


pod_me = pod_mesh()
m_pod, nt, out = mat("DU_DeadPod")
tc = N(nt, "ShaderNodeTexCoord", (-900, 0))
vo = N(nt, "ShaderNodeTexVoronoi", (-650, 0), in_Scale=26.0); L(nt, tc.outputs["Object"], vo.inputs["Vector"])
holes = N(nt, "ShaderNodeMapRange", (-450, 0), in_1=0.12, in_2=0.2, in_3=0.0, in_4=1.0); L(nt, vo.outputs["Distance"], holes.inputs[0])
col = N(nt, "ShaderNodeMix", (-200, 100), data_type='RGBA', in_6=(0.02, 0.016, 0.012, 1), in_7=(0.13, 0.095, 0.06, 1)); L(nt, holes.outputs[0], col.inputs[0])
bs = N(nt, "ShaderNodeBsdfPrincipled", (100, 0), in_Roughness=0.85); L(nt, col.outputs[2], bs.inputs["Base Color"])
bp = N(nt, "ShaderNodeBump", (-100, -250), in_Strength=0.8, in_Distance=0.004); L(nt, holes.outputs[0], bp.inputs["Height"]); L(nt, bp.outputs[0], bs.inputs["Normal"])
L(nt, bs.outputs[0], out.inputs[0])
m_stem, nt, out = mat("DU_DeadStem")
tc = N(nt, "ShaderNodeTexCoord", (-700, 0))
nz = N(nt, "ShaderNodeTexNoise", (-500, 0), in_Scale=30.0, in_Detail=4.0); L(nt, tc.outputs["Object"], nz.inputs["Vector"])
col = N(nt, "ShaderNodeMix", (-250, 0), data_type='RGBA', in_6=(0.10, 0.075, 0.05, 1), in_7=(0.24, 0.18, 0.11, 1)); L(nt, nz.outputs["Fac"], col.inputs[0])
bs = N(nt, "ShaderNodeBsdfPrincipled", (0, 0), in_Roughness=0.8); L(nt, col.outputs[2], bs.inputs["Base Color"])
L(nt, bs.outputs[0], out.inputs[0])


def dead_lotus(name, base, height, bend, yaw, pod=True, leaf=False):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.006 + 0.004 * height; cu.bevel_resolution = 2
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    pts = [Vector((0, 0, 0)), d * bend * 0.25 * height + Vector((0, 0, height * 0.6)), d * bend * height + Vector((0, 0, height * (1 - 0.5 * bend)))]
    for p, co in zip(sp.bezier_points, pts):
        p.co = co; p.handle_left_type = p.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new(name, cu); C.objects.link(ob); ob.location = base
    cu.materials.append(m_stem)
    if pod:
        pd = bpy.data.objects.new(name + "_Pod", pod_me); C.objects.link(pd); pd.parent = ob
        pd.location = pts[-1]
        tilt = Vector((0, 0, 1)).lerp(d, min(1.0, bend * 1.2)).normalized()
        pd.rotation_euler = tilt.to_track_quat('Z', 'Y').to_euler()
        s = 0.7 + 0.6 * random.random(); pd.scale = (s, s, s)
        pd.data.materials.clear() if False else None
        if not pd.data.materials:
            pd.data.materials.append(m_pod)
    return ob


m_leaf, nt, out = mat("DU_DeadLeaf")
tc = N(nt, "ShaderNodeTexCoord", (-900, 0))
lt = N(nt, "ShaderNodeTexImage", (-700, 0)); lt.image = img(f"{GPT}/gpt_lotus_leaf.png", 'sRGB'); L(nt, tc.outputs["UV"], lt.inputs[0])
hs = N(nt, "ShaderNodeHueSaturation", (-450, 0), in_Hue=0.30, in_Saturation=0.55, in_Value=0.75); L(nt, lt.outputs["Color"], hs.inputs["Color"])
bs = N(nt, "ShaderNodeBsdfPrincipled", (0, 0), in_Roughness=0.75); L(nt, hs.outputs[0], bs.inputs["Base Color"])
bs.inputs["Subsurface Weight"].default_value = 0.15; bs.inputs["Subsurface Radius"].default_value = (1.0, 0.6, 0.3)
bw = N(nt, "ShaderNodeRGBToBW", (-450, -250)); L(nt, lt.outputs["Color"], bw.inputs[0])
bp = N(nt, "ShaderNodeBump", (-200, -250), in_Strength=0.5, in_Distance=0.003); L(nt, bw.outputs[0], bp.inputs["Height"]); L(nt, bp.outputs[0], bs.inputs["Normal"])
L(nt, bs.outputs[0], out.inputs[0])


def dead_leaf(name, loc, radius, droop, yaw):
    """a crumpled, curled, half-collapsed lotus leaf"""
    bm = bmesh.new(); rings, segs = 10, 40
    center = bm.verts.new((0, 0, 0)); rows = []
    for i in range(1, rings + 1):
        rr = radius * i / rings; row = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            crump = 0.18 * radius * (i / rings) ** 1.5 * (math.sin(5 * a + i) + 0.6 * math.sin(11 * a + 2 * i) + random.uniform(-0.4, 0.4))
            curl = -droop * radius * (i / rings) ** 2 * (0.6 + 0.4 * math.cos(a - 1.0))
            row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), crump + curl)))
        rows.append(row)
    for k in range(segs):
        bm.faces.new((center, rows[0][k], rows[0][(k + 1) % segs]))
    for a_, b_ in zip(rows[:-1], rows[1:]):
        for k in range(segs):
            bm.faces.new((a_[k], b_[k], b_[(k + 1) % segs], a_[(k + 1) % segs]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    uv = me.uv_layers.new().data
    for poly in me.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (0.5 + co.x / (2 * radius), 0.5 + co.y / (2 * radius))
    o = bpy.data.objects.new(name, me); C.objects.link(o); o.location = loc; o.rotation_euler = (random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), yaw)
    so = o.modifiers.new("Sol", 'SOLIDIFY'); so.thickness = 0.004
    o.data.materials.append(m_leaf)
    return o


for i in range(70):
    r = 1.5 + 30 * random.random() ** 1.7; a = random.uniform(-1.35, 1.35) + math.pi / 2
    z = random.choice((0.015, 0.015, 0.015, 0.2, 0.35))
    dead_leaf(f"DU_Leaf{i}", (r * math.cos(a), r * math.sin(a) + 0.5, z), random.uniform(0.10, 0.26), random.uniform(0.8, 1.8), random.uniform(0, 6.28))

HERO = Vector((0.0, 14.1, 0.0))
k_ = 0
for i in range(220):
    r = 2.0 + 26 * random.random() ** 1.6; a = random.uniform(-1.3, 1.3) + math.pi / 2
    base = Vector((r * math.cos(a), r * math.sin(a) + 0.5, 0))
    if (base - HERO).length < 1.8 or (abs(base.x) < 1.2 and base.y < 13.0):     # keep the hero spot and the camera path clear
        continue
    o = dead_lotus(f"DU_Lotus{k_}", base, random.uniform(0.35, 1.1), random.uniform(0.1, 1.1), random.uniform(0, 6.28), pod=random.random() < 0.7)
    # wind sway (deterministic, never jitters)
    for ax, amp in ((0, 0.035), (1, 0.025)):
        fc = o.driver_add("rotation_euler", ax); fc.driver.expression = f"{amp}*sin(frame*0.11+{random.uniform(0, 6.28):.2f})+{amp*0.4}*sin(frame*0.29+{random.uniform(0, 6.28):.2f})"
    k_ += 1
# the hero pod: on a stalk at Grandpa's hand height, face up, with the dried-pod photo on its face
hp = dead_lotus("DU_HeroLotus", Vector((-0.42, 14.42, 0)), 0.52, 0.15, 0.6, pod=True)
hpod = bpy.data.objects["DU_HeroLotus_Pod"]
m_hp, nt, out = mat("DU_HeroPod")
tc = N(nt, "ShaderNodeTexCoord", (-900, 0)); sep = N(nt, "ShaderNodeSeparateXYZ", (-750, 0)); L(nt, tc.outputs["Object"], sep.inputs[0])
uv = N(nt, "ShaderNodeCombineXYZ", (-600, 0))
ux = N(nt, "ShaderNodeMath", (-750, 150), operation='MULTIPLY_ADD', in_1=1 / 0.17, in_2=0.5); L(nt, sep.outputs["X"], ux.inputs[0]); L(nt, ux.outputs[0], uv.inputs["X"])
uy = N(nt, "ShaderNodeMath", (-750, -150), operation='MULTIPLY_ADD', in_1=1 / 0.17, in_2=0.5); L(nt, sep.outputs["Y"], uy.inputs[0]); L(nt, uy.outputs[0], uv.inputs["Y"])
ti = N(nt, "ShaderNodeTexImage", (-400, 0)); ti.image = img(f"{TEX}/gpt2/18_dried_lotus_pod.png", 'sRGB'); ti.extension = 'EXTEND'
L(nt, uv.outputs[0], ti.inputs[0])
bs = N(nt, "ShaderNodeBsdfPrincipled", (0, 0), in_Roughness=0.8); L(nt, ti.outputs["Color"], bs.inputs["Base Color"])
bw = N(nt, "ShaderNodeRGBToBW", (-200, -250)); L(nt, ti.outputs["Color"], bw.inputs[0])
bp = N(nt, "ShaderNodeBump", (-100, -250), in_Strength=0.6, in_Distance=0.004); L(nt, bw.outputs[0], bp.inputs["Height"]); L(nt, bp.outputs[0], bs.inputs["Normal"])
L(nt, bs.outputs[0], out.inputs[0])
hpod.data = hpod.data.copy(); hpod.data.materials.clear(); hpod.data.materials.append(m_hp)
hpod.rotation_euler = (0, 0, 0); hpod.scale = (1.25, 1.25, 1.25)

# drifting dust motes (Geometry Nodes): specks blown along +x through a box around the hero spot, wrapped, wind speed WIND
ng = bpy.data.node_groups.get("GN_DustMotes")
if ng: bpy.data.node_groups.remove(ng)
ng = bpy.data.node_groups.new("GN_DustMotes", 'GeometryNodeTree')
ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
gN, gL = ng.nodes, ng.links
gi_ = gN.new("NodeGroupInput"); go_ = gN.new("NodeGroupOutput")
pts = gN.new("GeometryNodeDistributePointsInVolume") if False else None
cube = gN.new("GeometryNodeMeshCube"); cube.inputs["Size"].default_value = (14.0, 14.0, 2.2)
dp = gN.new("GeometryNodeDistributePointsOnFaces"); dp.inputs["Density"].default_value = 6.0
gL.new(cube.outputs[0], dp.inputs["Mesh"])
pos = gN.new("GeometryNodeInputPosition"); rnd = gN.new("FunctionNodeRandomValue"); rnd.data_type = 'FLOAT_VECTOR'
next(i for i in rnd.inputs if i.name == "Min" and i.enabled and i.type == 'VECTOR').default_value = (-7, -7, 0.02)
next(i for i in rnd.inputs if i.name == "Max" and i.enabled and i.type == 'VECTOR').default_value = (7, 7, 2.2)
tm = gN.new("GeometryNodeInputSceneTime")
wind = gN.new("ShaderNodeVectorMath"); wind.operation = 'SCALE'; wind.inputs[0].default_value = (2.2, 0.4, 0.05)
gL.new(tm.outputs["Seconds"], wind.inputs["Scale"])
add = gN.new("ShaderNodeVectorMath"); add.operation = 'ADD'
gL.new(next(o for o in rnd.outputs if o.enabled and o.type == 'VECTOR'), add.inputs[0]); gL.new(wind.outputs[0], add.inputs[1])
off = gN.new("ShaderNodeVectorMath"); off.operation = 'ADD'; off.inputs[1].default_value = (7, 7, 0); gL.new(add.outputs[0], off.inputs[0])
wr = gN.new("ShaderNodeVectorMath"); wr.operation = 'WRAP'; wr.inputs[1].default_value = (14, 14, 2.2); wr.inputs[2].default_value = (0, 0, 0)
gL.new(off.outputs[0], wr.inputs[0])
sub_ = gN.new("ShaderNodeVectorMath"); sub_.operation = 'SUBTRACT'; sub_.inputs[1].default_value = (7, 7, 0); gL.new(wr.outputs[0], sub_.inputs[0])
sp_ = gN.new("GeometryNodeSetPosition"); gL.new(dp.outputs["Points"], sp_.inputs["Geometry"]); gL.new(sub_.outputs[0], sp_.inputs["Position"])
ico = gN.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 0.0035; ico.inputs["Subdivisions"].default_value = 1
iop = gN.new("GeometryNodeInstanceOnPoints"); gL.new(sp_.outputs[0], iop.inputs["Points"]); gL.new(ico.outputs[0], iop.inputs["Instance"])
rs_ = gN.new("FunctionNodeRandomValue"); rs_.data_type = 'FLOAT'
next(i for i in rs_.inputs if i.name == "Min" and i.enabled and i.type == 'VALUE').default_value = 0.4
next(i for i in rs_.inputs if i.name == "Max" and i.enabled and i.type == 'VALUE').default_value = 1.6
gL.new(next(o for o in rs_.outputs if o.enabled and o.type == 'VALUE'), iop.inputs["Scale"])
sm_ = gN.new("GeometryNodeSetMaterial"); gL.new(iop.outputs[0], sm_.inputs["Geometry"])
mm, nt, out = mat("DU_Mote"); bsm = N(nt, "ShaderNodeBsdfPrincipled", (0, 0)); bsm.inputs["Base Color"].default_value = (0.55, 0.42, 0.28, 1)
bsm.inputs["Roughness"].default_value = 0.9; L(nt, bsm.outputs[0], out.inputs[0])
sm_.inputs["Material"].default_value = mm
gL.new(sm_.outputs[0], go_.inputs[0])
mo_ = bpy.data.objects.new("DU_Motes", bpy.data.meshes.new("DU_Motes")); C.objects.link(mo_)
mo_.location = (0, 14.0, 0); mo_.modifiers.new("Motes", 'NODES').node_group = ng

# the last puddle (a little dark water, slightly sunken) near the hero spot
bm = bmesh.new()
verts = []
for k in range(48):
    a = 2 * math.pi * k / 48
    rr = 0.75 + 0.18 * math.sin(3 * a + 1) + 0.1 * math.sin(7 * a)
    verts.append(bm.verts.new((rr * math.cos(a), rr * 0.7 * math.sin(a), 0)))
bm.faces.new(verts)
pme2 = bpy.data.meshes.new("DU_Puddle"); bm.to_mesh(pme2); bm.free()
pud = bpy.data.objects.new("DU_Puddle", pme2); C.objects.link(pud); pud.location = (0.15, 14.55, 0.012); pud.scale = (0.7, 0.7, 1)
m, nt, out = mat("DU_PuddleWater")
bs = N(nt, "ShaderNodeBsdfPrincipled", (0, 0)); bs.inputs["Base Color"].default_value = (0.05, 0.045, 0.035, 1)
bs.inputs["Roughness"].default_value = 0.03; bs.inputs["IOR"].default_value = 1.33
L(nt, bs.outputs[0], out.inputs[0])
pud.data.materials.append(m)

compositor(sc, bloom=0.25, threshold=1.5, size=0.5)
print("dust scene ok")
