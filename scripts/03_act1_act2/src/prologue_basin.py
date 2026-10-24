"""Prologue shot 1: the grand dried lake.
Prologue-only collection PRO_BASIN: a 1.6 km lake-bed terrain laid over the shared ground (holes where the hero sets keep
their own tuned ground), giant desiccation cracks, salt crust and old waterlines, a dead lotus forest (GN instances of
the real stalks), stranded boats, the village spread along the west shore, a broken rusted irrigation pipeline and the
last puddles. Re-runnable."""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, Euler, noise
R_ = "~/Movies/NAIWA_BEYOND"
pro = bpy.data.scenes["Prologue"]
col = bpy.data.collections.get("PRO_BASIN") or bpy.data.collections.new("PRO_BASIN")
if col.name not in [c.name for c in pro.collection.children]:
    pro.collection.children.link(col)
for o in list(col.all_objects):
    bpy.data.objects.remove(o, do_unlink=True)
rnd = random.Random(23)
LC = Vector((195.0, 100.0)); RX, RY = 250.0, 230.0                 # the old lake (an ellipse); the village sits on its west shore
POND_C, POND_R = Vector((46.0, 30.0)), (7.55, 5.65)            # the B-roll pond basin shows through an elliptical hole (GroundFar is hidden here)
PAD = Vector((-95.0, 260.0))


def rho(x, y):
    return math.hypot((x - LC.x) / RX, (y - LC.y) / RY)


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


# the dry west bank where the village stands: no ponds were dug there (the bank line wanders, recedes west to the north)
def shore_x(y):
    return -58.0 + 9.0 * math.sin(y / 41.0 + 0.6) + 5.0 * math.sin(y / 17.0 + 2.0) - 0.35 * max(0.0, y - 120.0)
def vm(x, y):
    return float(CELL_BANK[cell_of(x, y)[0]])


# a field of lotus ponds (塘田): dug by hand, so a patchwork of near-rectangular ponds of very different sizes (recursive
# splits), laid out along the land (a gentle low-frequency warp bends the dikes); the first splits are the main dikes
# (2-3 m wide, paths), later ones the minor dikes (~1 m). (A Voronoi field would read as a giraffe pattern.)
import numpy as np
from mathutils import noise as _mnoise                              # (the name 'noise' is reused for a node further down)
_R = random.Random(5)
WV = [(9.0, 1 / 430.0, 0.3, 0.8), (3.2, 1 / 175.0, 2.1, -0.6), (0.7, 1 / 63.0, 4.0, 1.3)]   # (amp, freq, phase, mix); max slope ~0.2: dikes bend, never fold
def _pwarp(x, y):
    """gentle bends of the dikes: a few crossed sinusoids (same formula in numpy for the pond map)"""
    u = x + sum(A * math.sin(f * (y + m * x) * 6.283 + ph) for A, f, ph, m in WV)
    v = y + sum(A * math.sin(f * (x - m * y) * 6.283 + ph * 1.7) for A, f, ph, m in WV)
    return u, v
def _pwarp_np(x, y):
    u = x + sum(A * np.sin(f * (y + m * x) * 6.283 + ph) for A, f, ph, m in WV)
    v = y + sum(A * np.sin(f * (x - m * y) * 6.283 + ph * 1.7) for A, f, ph, m in WV)
    return u, v
LEAVES = []
def split(x0, y0, x1, y1, d, sides):
    w, h = x1 - x0, y1 - y0
    lim = _R.uniform(24.0, 80.0)
    if d >= 3 and max(w, h) < lim or min(w, h) < 14.0:
        LEAVES.append((x0, y0, x1, y1, sides)); return ("leaf", len(LEAVES) - 1)
    axis = 0 if (w * 0.8 > h) else 1                                   # ponds tend to run east-west
    t = _R.uniform(0.32, 0.68)
    if axis == 0:
        xm = x0 + w * t; l_ = split(x0, y0, xm, y1, d + 1, (sides[0], sides[1], d, sides[3])); r_ = split(xm, y0, x1, y1, d + 1, (d, sides[1], sides[2], sides[3]))
        return ("x", xm, l_, r_)
    ym = y0 + h * t; l_ = split(x0, y0, x1, ym, d + 1, (sides[0], sides[1], sides[2], d)); r_ = split(x0, ym, x1, y1, d + 1, (sides[0], d, sides[2], sides[3]))
    return ("y", ym, l_, r_)
TREE = split(-760.0, -560.0, 1160.0, 1360.0, 0, (0, 0, 0, 0))          # sides: (left, bottom, right, top) = depth of the split that made them
def cell_of(x, y):
    u, v = _pwarp(x, y); n = TREE
    while n[0] != "leaf":
        n = n[2] if ((u if n[0] == "x" else v) < n[1]) else n[3]
    return n[1], u, v
def edge_dist(x, y):
    """(distance to the nearest dike, scaled so minor dikes are narrower; pond id)"""
    i, u, v = cell_of(x, y); x0, y0, x1, y1, sd = LEAVES[i]
    best = 1e9
    for dist, dep in ((u - x0, sd[0]), (v - y0, sd[1]), (x1 - u, sd[2]), (y1 - v, sd[3])):
        f = 1.0 if dep <= 2 else 2.2                                   # main dikes keep their width, minor ones ~ half
        best = min(best, dist * f)
    return best, i
HERO = np.array([[0.0, 14.0], [46.0, 30.0], [-42.0, 18.0]])
def unwarp(u, v):                                                    # first-order inverse of the warp (pond centres in world space)
    wx, wy = _pwarp(u, v); return 2 * u - wx, 2 * v - wy
SEEDS = np.array([(lambda c: [c[0], c[1] * 0.72])(unwarp((l[0] + l[2]) / 2, (l[1] + l[3]) / 2)) for l in LEAVES])   # (x, y * 0.72) as below expects
CELL_BANK = np.array([1.0 if (c[0] < shore_x(c[1] / 0.72) or math.hypot(c[0] + 42.0, c[1] / 0.72 - 18.0) < 26.0) else 0.0 for c in SEEDS])      # fields of the village bank (dry farmland, low bunds)
CELL_RAND = np.random.default_rng(9).random((len(LEAVES), 4))         # per-pond state: tint, damp, salt, puddle
CELL_RAND[:, 2] = np.where(np.random.default_rng(10).random(len(LEAVES)) < 0.10, CELL_RAND[:, 2], CELL_RAND[:, 2] * 0.6)   # salt only in ~1 pond in 10
# the pond map: every pixel's pond state (crisp, follows the warped dikes), for the bed shader and the lotus-forest GN
MAP_X0, MAP_Y0, MAP_S, MAP_N = LC.x - 140.0 - 600.0, LC.y - 40.0 - 600.0, 1200.0, 4096
def _pond_map():
    xs = MAP_X0 + (np.arange(MAP_N) + 0.5) / MAP_N * MAP_S; ys = MAP_Y0 + (np.arange(MAP_N) + 0.5) / MAP_N * MAP_S
    X, Y = np.meshgrid(xs, ys); U, V = _pwarp_np(X, Y); ids = np.zeros(X.shape, np.int32)
    def walk(n, mask):
        if n[0] == "leaf": ids[mask] = n[1]; return
        c = (U if n[0] == "x" else V) < n[1]
        walk(n[2], mask & c); walk(n[3], mask & ~c)
    walk(TREE, np.ones(X.shape, bool))
    rgba = CELL_RAND[ids].astype(np.float32)
    rgba[..., 3] = CELL_BANK[ids]                                                   # alpha = the village bank
    im = bpy.data.images.get("PRO_PondMap")
    if im: bpy.data.images.remove(im)
    im = bpy.data.images.new("PRO_PondMap", MAP_N, MAP_N, alpha=True, float_buffer=False)
    im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw = f"{R_}/tex/prologue_pond_map.png"; im.file_format = 'PNG'; im.save()
    return im
POND_MAP = _pond_map()
print("pond field:", len(LEAVES), "ponds")


def bed_z(x, y):
    e, ci = edge_dist(x, y)
    dike = 1.0 - smooth(1.1, 2.8, e)                                    # 2-3 m wide earthen banks
    z = -0.012 + 0.95 * dike + 0.06 * noise.noise(Vector((x / 9.0, y / 9.0, 0.7))) * dike
    z += 0.05 * noise.noise(Vector((x / 30.0, y / 30.0, 0.2))) * (1 - dike)   # pond floors: almost flat
    # the launch pad stands on flattened ground; the village and the meeting place are open ground (no dikes)
    z = -0.012 + (z + 0.012) * smooth(30.0, 70.0, (Vector((x, y)) - PAD).length)
    for c, r0, r1 in ((Vector((-42.0, 18.0)), 18.0, 30.0), (POND_C, 10.0, 16.0), (Vector((0.0, 14.0)), 22.0, 30.0)):
        k = smooth(r0, r1, (Vector((x, y)) - c).length); z = -0.012 + (z + 0.012) * k
    return z


# ------------------------------------------------------------------ terrain
LV = np.array([[l[0], l[1], l[2], l[3], *l[4]] for l in LEAVES], np.float64)
def leaf_ids_np(U, V):
    ids = np.zeros(U.shape, np.int32)
    def walk(n, mask):
        if n[0] == "leaf": ids[mask] = n[1]; return
        c = (U if n[0] == "x" else V) < n[1]
        walk(n[2], mask & c); walk(n[3], mask & ~c)
    walk(TREE, np.ones(U.shape, bool)); return ids
def edge_dist_np(X, Y):
    U, V = _pwarp_np(X, Y); ids = leaf_ids_np(U, V); l = LV[ids]
    f = lambda dep: np.where(dep <= 2, 1.0, 2.2)
    e = np.minimum.reduce([(U - l[:, 0]) * f(l[:, 4]), (V - l[:, 1]) * f(l[:, 5]), (l[:, 2] - U) * f(l[:, 6]), (l[:, 3] - V) * f(l[:, 7])])
    return e, ids
def smooth_np(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
me = bpy.data.meshes.new("PRO_Bed"); bm = bmesh.new()
S, N = 1200.0, 1200                                                  # 1 m grid: the 2-3 m dikes are resolved (no saw-tooth banks)
bmesh.ops.create_grid(bm, x_segments=N, y_segments=N, size=S / 2)
bm.to_mesh(me); bm.free()
co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
X = co[:, 0] + LC.x - 140.0; Y = co[:, 1] + LC.y - 40.0              # centred toward the camera's view (west of the old lake centre)
def bed_np(X, Y):
    e, ids = edge_dist_np(X, Y)
    VMn = CELL_BANK[ids]
    dike = (1.0 - smooth_np(1.1, 2.8, e)) * (1.0 - 0.72 * VMn)         # 2-3 m wide earthen banks; low bunds between the bank's fields
    n1 = np.array([noise.noise(Vector((x / 9.0, y / 9.0, 0.7))) for x, y in zip(X, Y)])
    n2 = np.array([noise.noise(Vector((x / 30.0, y / 30.0, 0.2))) for x, y in zip(X, Y)])
    Z = -0.012 + 0.95 * dike + 0.06 * n1 * dike + 0.05 * n2 * (1 - dike) + 0.08 * VMn
    Z = -0.012 + (Z + 0.012) * smooth_np(30.0, 70.0, np.hypot(X - PAD.x, Y - PAD.y))
    for c, r0, r1 in ((Vector((-42.0, 18.0)), 18.0, 30.0), (POND_C, 10.0, 16.0), (Vector((0.0, 14.0)), 22.0, 30.0)):
        Z = -0.012 + (Z + 0.012) * smooth_np(r0, r1, np.hypot(X - c.x, Y - c.y))
    return Z
def gz(x, y):
    return float(bed_np(np.array([x]), np.array([y]))[0])
Z = bed_np(X, Y)
# the B-roll pond's own floor (BR_PondBed, 18 x 14 m, scan-displaced) shows only through the hole: around it the lake bed
# hugs that floor 2 cm above it, so no rectangle of the other material peeks out (and the hole edge is seamless)
from mathutils.bvhtree import BVHTree as _BVH
_dg = bpy.context.evaluated_depsgraph_get(); _pb = bpy.data.objects["BR_PondBed"].evaluated_get(_dg); _pm = _pb.to_mesh(); _M = _pb.matrix_world
_pbt = _BVH.FromPolygons([_M @ v.co for v in _pm.vertices], [tuple(q.vertices) for q in _pm.polygons]); _pb.to_mesh_clear()
for _i in np.nonzero((np.abs(X - POND_C.x) < 10.5) & (np.abs(Y - POND_C.y) < 8.5))[0]:
    _h = _pbt.ray_cast(Vector((X[_i], Y[_i], 5.0)), Vector((0, 0, -1)))
    if _h[0] is not None:
        _e = math.sqrt(((X[_i] - POND_C.x) / (POND_R[0] - 1.4)) ** 2 + ((Y[_i] - POND_C.y) / (POND_R[1] - 1.1)) ** 2)
        Z[_i] = max(Z[_i], _h[0].z + 0.02 + 0.04 * smooth(1.0, 1.4, _e))     # more room away from the edge (1 m grid vs 2.5 cm relief)
me.vertices.foreach_set("co", np.column_stack([X, Y, Z]).ravel()); me.update()
def in_pond(p):
    return ((p.x - POND_C.x) / (POND_R[0] - 1.4)) ** 2 + ((p.y - POND_C.y) / (POND_R[1] - 1.1)) ** 2 < 1.0   # overlap the basin rim
bm = bmesh.new(); bm.from_mesh(me)
kill = [f for f in bm.faces if abs(f.verts[0].co.x - POND_C.x) < 12 and abs(f.verts[0].co.y - POND_C.y) < 12 and in_pond(f.calc_center_median())]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bm.to_mesh(me); bm.free()
bed = bpy.data.objects.new("PRO_Bed", me); col.objects.link(bed)
for p in me.polygons:
    p.use_smooth = True


def img(path, nonc=False):
    im = bpy.data.images.load(path, check_existing=True)
    if nonc:
        im.colorspace_settings.name = 'Non-Color'
    return im


# lake-bed material: two scales of real cracked mud, giant desiccation polygons, salt crust, damp silt, old waterlines
m = bpy.data.materials.get("PRO_BedMat") or bpy.data.materials.new("PRO_BedMat")
m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); Nn, L = nt.nodes, nt.links.new
out = Nn.new("ShaderNodeOutputMaterial"); bs = Nn.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
tc = Nn.new("ShaderNodeTexCoord"); sep = Nn.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
def mapping(scale, rotz=0.0):
    mp = Nn.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    mp.inputs["Rotation"].default_value = (0, 0, rotz); L(tc.outputs["Object"], mp.inputs["Vector"]); return mp
def teximg(path, mp, nonc=False):
    t = Nn.new("ShaderNodeTexImage"); t.image = img(path, nonc); L(mp.outputs[0], t.inputs["Vector"]); return t
mud_a = teximg(f"{R_}/tex/gpt/gpt_cracked_mud.png", mapping(0.33))
mud_b = teximg(f"{R_}/tex/gpt/gpt_cracked_mud.png", mapping(0.071, 0.7))
silt = teximg(f"{R_}/tex/gpt5/85_pondbed.png", mapping(0.45, 1.3))
nz = Nn.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.012; nz.inputs["Detail"].default_value = 6.0
L(tc.outputs["Object"], nz.inputs["Vector"])
mix1 = Nn.new("ShaderNodeMix"); mix1.data_type = 'RGBA'; mix1.blend_type = 'OVERLAY'; mix1.inputs[0].default_value = 0.55
L(mud_a.outputs["Color"], mix1.inputs[6]); L(mud_b.outputs["Color"], mix1.inputs[7])
damp = Nn.new("ShaderNodeMapRange"); L(nz.outputs["Fac"], damp.inputs["Value"]); damp.inputs["From Min"].default_value = 0.55; damp.inputs["From Max"].default_value = 0.68
mix2 = Nn.new("ShaderNodeMix"); mix2.data_type = 'RGBA'; L(damp.outputs[0], mix2.inputs[0]); L(mix1.outputs[2], mix2.inputs[6]); L(silt.outputs["Color"], mix2.inputs[7])
salt_n = Nn.new("ShaderNodeTexNoise"); salt_n.inputs["Scale"].default_value = 0.025; salt_n.inputs["Detail"].default_value = 9.0
salt_n.inputs["Roughness"].default_value = 0.7; L(tc.outputs["Object"], salt_n.inputs["Vector"])
salt = Nn.new("ShaderNodeMapRange"); L(salt_n.outputs["Fac"], salt.inputs["Value"]); salt.inputs["From Min"].default_value = 0.58; salt.inputs["From Max"].default_value = 0.66
salt.inputs["To Max"].default_value = 0.32
mix3 = Nn.new("ShaderNodeMix"); mix3.data_type = 'RGBA'; L(salt.outputs[0], mix3.inputs[0]); L(mix2.outputs[2], mix3.inputs[6])
mix3.inputs[7].default_value = (0.78, 0.74, 0.66, 1)                                   # pale salt crust
warp = Nn.new("ShaderNodeTexNoise"); warp.inputs["Scale"].default_value = 0.08; warp.inputs["Detail"].default_value = 3.0
L(tc.outputs["Object"], warp.inputs["Vector"])
wv = Nn.new("ShaderNodeVectorMath"); wv.operation = 'MULTIPLY_ADD'; L(warp.outputs["Color"], wv.inputs[0]); wv.inputs[1].default_value = (6.0, 6.0, 0.0)
L(tc.outputs["Object"], wv.inputs[2])
vor = Nn.new("ShaderNodeTexVoronoi"); vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs["Scale"].default_value = 0.11
vor.inputs["Randomness"].default_value = 1.0; L(wv.outputs[0], vor.inputs["Vector"])
crack = Nn.new("ShaderNodeMapRange"); L(vor.outputs["Distance"], crack.inputs["Value"]); crack.inputs["From Min"].default_value = 0.0
crack.inputs["From Max"].default_value = 0.02; crack.inputs["To Min"].default_value = 0.55; crack.inputs["To Max"].default_value = 1.0
mix4 = Nn.new("ShaderNodeMix"); mix4.data_type = 'RGBA'; mix4.blend_type = 'MULTIPLY'; mix4.inputs[0].default_value = 1.0
L(mix3.outputs[2], mix4.inputs[6]); L(crack.outputs[0], mix4.inputs[7])
# per pond: its own state (colour attribute "pond": r tint, g damp, b salt, a puddle) ; dikes: pale compacted earth
geo_ = Nn.new("ShaderNodeNewGeometry"); gsep = Nn.new("ShaderNodeSeparateXYZ"); L(geo_.outputs["Position"], gsep.inputs[0])
mu = Nn.new("ShaderNodeMath"); mu.operation = 'MULTIPLY_ADD'; L(gsep.outputs["X"], mu.inputs[0]); mu.inputs[1].default_value = 1.0 / MAP_S; mu.inputs[2].default_value = -MAP_X0 / MAP_S
mv = Nn.new("ShaderNodeMath"); mv.operation = 'MULTIPLY_ADD'; L(gsep.outputs["Y"], mv.inputs[0]); mv.inputs[1].default_value = 1.0 / MAP_S; mv.inputs[2].default_value = -MAP_Y0 / MAP_S
muv = Nn.new("ShaderNodeCombineXYZ"); L(mu.outputs[0], muv.inputs[0]); L(mv.outputs[0], muv.inputs[1])
att = Nn.new("ShaderNodeTexImage"); att.image = POND_MAP; att.interpolation = 'Closest'; att.extension = 'EXTEND'; L(muv.outputs[0], att.inputs[0])
psep = Nn.new("ShaderNodeSeparateColor"); L(att.outputs["Color"], psep.inputs[0])
dmp = Nn.new("ShaderNodeMapRange"); L(psep.outputs[1], dmp.inputs["Value"]); dmp.inputs["From Min"].default_value = 0.72; dmp.inputs["From Max"].default_value = 0.95
dmp.inputs["To Max"].default_value = 0.75
mix_d = Nn.new("ShaderNodeMix"); mix_d.data_type = 'RGBA'; mix_d.blend_type = 'MULTIPLY'; L(dmp.outputs[0], mix_d.inputs[0])
L(mix4.outputs[2], mix_d.inputs[6]); mix_d.inputs[7].default_value = (0.42, 0.36, 0.30, 1)          # damp ponds: darker silt
slt = Nn.new("ShaderNodeMapRange"); L(psep.outputs[2], slt.inputs["Value"]); slt.inputs["From Min"].default_value = 0.78; slt.inputs["From Max"].default_value = 0.98
slt.inputs["To Max"].default_value = 0.6
smask = Nn.new("ShaderNodeMath"); smask.operation = 'MULTIPLY'; L(slt.outputs[0], smask.inputs[0]); L(salt_n.outputs["Fac"], smask.inputs[1])
smask2 = Nn.new("ShaderNodeMapRange"); L(smask.outputs[0], smask2.inputs["Value"]); smask2.inputs["From Min"].default_value = 0.25; smask2.inputs["From Max"].default_value = 0.45
mix_s = Nn.new("ShaderNodeMix"); mix_s.data_type = 'RGBA'; L(smask2.outputs[0], mix_s.inputs[0]); L(mix_d.outputs[2], mix_s.inputs[6])
scm = Nn.new("ShaderNodeMix"); scm.data_type = 'RGBA'; scm.blend_type = 'MULTIPLY'; scm.inputs[0].default_value = 1.0
scm.inputs[6].default_value = (0.70, 0.66, 0.58, 1); L(crack.outputs[0], scm.inputs[7]); L(scm.outputs[2], mix_s.inputs[7])   # salt-crusted ponds (cracked)
hue = Nn.new("ShaderNodeHueSaturation"); L(mix_s.outputs[2], hue.inputs["Color"])
hv = Nn.new("ShaderNodeMapRange"); L(psep.outputs[0], hv.inputs["Value"]); hv.inputs["To Min"].default_value = 0.485; hv.inputs["To Max"].default_value = 0.52
L(hv.outputs[0], hue.inputs["Hue"]); vv = Nn.new("ShaderNodeMapRange"); L(psep.outputs[0], vv.inputs["Value"])
vv.inputs["To Min"].default_value = 0.85; vv.inputs["To Max"].default_value = 1.12; L(vv.outputs[0], hue.inputs["Value"])
stb = Nn.new("ShaderNodeTexVoronoi"); stb.inputs["Scale"].default_value = 2.2; L(tc.outputs["Object"], stb.inputs["Vector"])
stm = Nn.new("ShaderNodeMapRange"); L(stb.outputs["Distance"], stm.inputs["Value"]); stm.inputs["From Min"].default_value = 0.05; stm.inputs["From Max"].default_value = 0.22
stm.inputs["To Min"].default_value = 0.55; stm.inputs["To Max"].default_value = 1.0
sdn = Nn.new("ShaderNodeMapRange"); L(psep.outputs[0], sdn.inputs["Value"]); sdn.inputs["From Min"].default_value = 0.1; sdn.inputs["From Max"].default_value = 0.6
sst = Nn.new("ShaderNodeMix"); sst.data_type = 'RGBA'; sst.blend_type = 'MULTIPLY'; L(sdn.outputs[0], sst.inputs[0]); L(hue.outputs[0], sst.inputs[6])
sstc = Nn.new("ShaderNodeCombineColor"); L(stm.outputs[0], sstc.inputs[0]); L(stm.outputs[0], sstc.inputs[1]); L(stm.outputs[0], sstc.inputs[2]); L(sstc.outputs[0], sst.inputs[7])
hue = sst
dike = Nn.new("ShaderNodeMapRange"); L(sep.outputs[2], dike.inputs["Value"]); dike.inputs["From Min"].default_value = 0.25; dike.inputs["From Max"].default_value = 0.7
vya = Nn.new("ShaderNodeMath"); vya.operation = 'MULTIPLY'; L(att.outputs["Alpha"], vya.inputs[0]); vya.inputs[1].default_value = 0.4
dmax = Nn.new("ShaderNodeMath"); dmax.operation = 'MAXIMUM'; L(dike.outputs[0], dmax.inputs[0]); L(vya.outputs[0], dmax.inputs[1])
mix5 = Nn.new("ShaderNodeMix"); mix5.data_type = 'RGBA'; L(dmax.outputs[0], mix5.inputs[0]); L(hue.outputs[2] if hue.type == 'MIX' else hue.outputs[0], mix5.inputs[6])
L(mud_b.outputs["Color"], mix5.inputs[7])
dk = Nn.new("ShaderNodeMix"); dk.data_type = 'RGBA'; dk.blend_type = 'SCREEN'; L(dmax.outputs[0], dk.inputs[0])
L(mix5.outputs[2], dk.inputs[6]); dk.inputs[7].default_value = (0.16, 0.13, 0.10, 1)                     # compacted, sun-bleached banks
mix5 = dk
tint = Nn.new("ShaderNodeMix"); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1.0
L(mix5.outputs[2], tint.inputs[6]); tint.inputs[7].default_value = (0.95, 0.86, 0.74, 1)
L(tint.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.93; bs.inputs["Specular IOR Level"].default_value = 0.3
bump = Nn.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.05
hgt = Nn.new("ShaderNodeMath"); hgt.operation = 'MULTIPLY_ADD'; L(vor.outputs["Distance"], hgt.inputs[0]); hgt.inputs[1].default_value = 4.0
bwm = Nn.new("ShaderNodeRGBToBW"); L(mix1.outputs[2], bwm.inputs[0]); L(bwm.outputs[0], hgt.inputs[2])
L(hgt.outputs[0], bump.inputs["Height"]); L(bump.outputs[0], bs.inputs["Normal"])
me.materials.append(m)
print("prologue: lake bed", len(me.polygons), "faces")


# ------------------------------------------------------------------ dressing: lotus forest, boats, village, pipeline, puddles
def sub(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in [x.name for x in col.children]:
        col.children.link(c)
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    return c


# lotus sources: each real stalk (curve) baked to a mesh together with its pod -> one instanceable mesh
src = bpy.data.collections.get("PRO_LOTUS_SRC") or bpy.data.collections.new("PRO_LOTUS_SRC")
if src.name not in [x.name for x in pro.collection.children]:
    pro.collection.children.link(src)
src.hide_render = False
for o in list(src.objects):
    bpy.data.objects.remove(o, do_unlink=True)
dg = bpy.context.evaluated_depsgraph_get()
stalks = [o for o in bpy.data.collections["DUST_ENV"].objects if o.name.startswith("DU_Lotus") and o.type == 'CURVE'][:40]
made = 0
for st in stalks:
    pod = bpy.data.objects.get(st.name + "_Pod")
    me_ = bpy.data.meshes.new_from_object(st.evaluated_get(dg), depsgraph=dg)
    bm = bmesh.new(); bm.from_mesh(me_)
    if pod:
        pm = bpy.data.meshes.new_from_object(pod.evaluated_get(dg), depsgraph=dg)
        rel = st.matrix_world.inverted() @ pod.matrix_world
        pm.transform(rel); bm.from_mesh(pm); bpy.data.meshes.remove(pm)
    bm.to_mesh(me_); bm.free()
    if st.data.materials:
        me_.materials.clear()
        for mm in st.data.materials: me_.materials.append(mm)
        if pod and pod.data.materials:
            me_.materials.append(pod.data.materials[0])
    o = bpy.data.objects.new(f"PRO_LotusSrc{made}", me_); src.objects.link(o); o.location = (0, 0, -500)
    made += 1
    if made >= 12:
        break
# lotus forest: GN on a copy of the bed, density highest in the old shallows, none on the banks / near the hero sets
lf = bpy.data.objects.new("PRO_LotusField", me); col.objects.link(lf)
gm = lf.modifiers.new("forest", 'NODES')
ng = bpy.data.node_groups.get("PRO_LotusForest") or bpy.data.node_groups.new("PRO_LotusForest", 'GeometryNodeTree')
ng.nodes.clear()
if not ng.interface.items_tree:
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
G, GL = ng.nodes, ng.links.new
gi = G.new("NodeGroupInput"); go = G.new("NodeGroupOutput")
pos = G.new("GeometryNodeInputPosition"); sepp = G.new("ShaderNodeSeparateXYZ"); GL(pos.outputs[0], sepp.inputs[0])
# density from position: ellipse distance (shallows), noise patches, keep clear of the hero sets
def mathn(op, a=None, b=None, c=None):
    n = G.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: GL(v, n.inputs[i])
    return n
floor = G.new("ShaderNodeMapRange"); GL(sepp.outputs[2], floor.inputs["Value"])
floor.inputs["From Min"].default_value = 0.18; floor.inputs["From Max"].default_value = 0.06            # pond floors, not the dikes
guv = G.new("ShaderNodeVectorMath"); guv.operation = 'MULTIPLY_ADD'; GL(pos.outputs[0], guv.inputs[0])
guv.inputs[1].default_value = (1.0 / MAP_S, 1.0 / MAP_S, 0.0); guv.inputs[2].default_value = (-MAP_X0 / MAP_S, -MAP_Y0 / MAP_S, 0.0)
na = G.new("GeometryNodeImageTexture"); na.inputs["Image"].default_value = POND_MAP; na.interpolation = 'Closest'; GL(guv.outputs[0], na.inputs["Vector"])
pc_ = G.new("FunctionNodeSeparateColor"); GL(na.outputs["Color"], pc_.inputs[0])
perpond = G.new("ShaderNodeMapRange"); GL(pc_.outputs["Red"], perpond.inputs["Value"])
perpond.inputs["From Min"].default_value = 0.05; perpond.inputs["From Max"].default_value = 0.45
nz2 = G.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 0.08; GL(pos.outputs[0], nz2.inputs["Vector"])
patch = G.new("ShaderNodeMapRange"); GL(nz2.outputs["Fac"], patch.inputs["Value"])
patch.inputs["From Min"].default_value = 0.2; patch.inputs["From Max"].default_value = 0.45
dens = mathn('MULTIPLY', mathn('MULTIPLY', floor.outputs[0], perpond.outputs[0]).outputs[0], patch.outputs[0])
dens = mathn('MULTIPLY', dens.outputs[0], mathn('SUBTRACT', 1.0, na.outputs["Alpha"]).outputs[0])
for c, rr in ((Vector((-42.0, 18.0)), 14.0), (POND_C, 9.0), (Vector((0.0, 14.0)), 26.0), (PAD, 45.0)):
    dd = G.new("ShaderNodeVectorMath"); dd.operation = 'DISTANCE'; GL(pos.outputs[0], dd.inputs[0]); dd.inputs[1].default_value = (c.x, c.y, 0)
    cl = G.new("ShaderNodeMapRange"); GL(dd.outputs["Value"], cl.inputs["Value"]); cl.inputs["From Min"].default_value = rr; cl.inputs["From Max"].default_value = rr + 6
    dens = mathn('MULTIPLY', dens.outputs[0], cl.outputs[0])
dist = G.new("GeometryNodeDistributePointsOnFaces"); dist.distribute_method = 'RANDOM'
GL(gi.outputs[0], dist.inputs["Mesh"]); GL(dens.outputs[0], dist.inputs["Density"])
dist.inputs["Density"].default_value = 0.0
cp1 = bpy.data.objects.get("CAM_P1"); bpy.context.scene.frame_set(100)
VIEWC = (cp1.matrix_world.translation + cp1.matrix_world.to_3x3() @ Vector((0, 0, -1)) * 260.0) if cp1 else Vector((LC.x, LC.y, 0))
vd = G.new("ShaderNodeVectorMath"); vd.operation = 'DISTANCE'; GL(pos.outputs[0], vd.inputs[0]); vd.inputs[1].default_value = (VIEWC.x, VIEWC.y, 0.0)
vf = G.new("ShaderNodeMapRange"); GL(vd.outputs["Value"], vf.inputs["Value"]); vf.inputs["From Min"].default_value = 220.0; vf.inputs["From Max"].default_value = 420.0
vf.inputs["To Min"].default_value = 1.0; vf.inputs["To Max"].default_value = 0.08
mul_d = mathn('MULTIPLY', mathn('MULTIPLY', dens.outputs[0], vf.outputs[0]).outputs[0], 1.4); GL(mul_d.outputs[0], dist.inputs["Density"]); dist.inputs["Seed"].default_value = 11
ci = G.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = src
ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
iop = G.new("GeometryNodeInstanceOnPoints"); GL(dist.outputs["Points"], iop.inputs["Points"]); GL(ci.outputs[0], iop.inputs["Instance"])
iop.inputs["Pick Instance"].default_value = True
rv_i = G.new("FunctionNodeRandomValue"); rv_i.data_type = 'INT'; rv_i.inputs["Min"].default_value = 0; rv_i.inputs["Max"].default_value = 100
GL(rv_i.outputs["Value"], iop.inputs["Instance Index"])
rv_r = G.new("FunctionNodeRandomValue"); rv_r.data_type = 'FLOAT_VECTOR'
rv_r.inputs["Min"].default_value = (-0.18, -0.18, 0.0); rv_r.inputs["Max"].default_value = (0.18, 0.18, 6.283)
GL(rv_r.outputs["Value"], iop.inputs["Rotation"])
rv_s = G.new("FunctionNodeRandomValue"); rv_s.data_type = 'FLOAT'; rv_s.inputs["Min"].default_value = 1.0; rv_s.inputs["Max"].default_value = 2.2
GL(rv_s.outputs["Value"], iop.inputs["Scale"])
jo = G.new("GeometryNodeJoinGeometry"); GL(iop.outputs[0], jo.inputs[0]); GL(jo.outputs[0], go.inputs[0])   # the bed itself stays separate
gm.node_group = ng
lf.hide_render = False
# NOTE the field object shares the bed mesh: hide its own surface (only instances render)
lf.visible_camera = True
print("prologue: lotus forest from", made, "stalk meshes")


# ------------------------------------------------------------------ props in the pond field (within the aerial's view)
props = sub("PRO_PROPS")
VIEW = lambda x, y: -170 < x < 170 and -70 < y < 320
centres = [(float(a), float(b) / 0.72, i) for i, (a, b) in enumerate(SEEDS) if VIEW(a, b / 0.72)
           and min(math.hypot(a - h[0], b / 0.72 - h[1] / 0.72) for h in HERO) > 30 and math.hypot(a - PAD.x, b / 0.72 - PAD.y) > 60]
pr = random.Random(41)
# stranded boats
boat = bpy.data.objects["BR_Boat"]
for k, (x, y, i) in enumerate(pr.sample([c for c in centres if c[1] < 200 and vm(c[0], c[1]) < 0.05], 8)):
    b = boat.copy(); props.objects.link(b); b.parent = None
    ox, oy = pr.uniform(-6, 6), pr.uniform(-6, 6)
    b.location = (x + ox, y + oy, -0.012 + 0.30 + pr.uniform(-0.08, 0.05)); b.rotation_euler = (math.radians(pr.uniform(4, 13)), math.radians(pr.uniform(-8, 8)), pr.uniform(0, 6.28))
    s_ = pr.uniform(0.85, 1.15); b.scale = (s_, s_, s_)
exec(open(f"{R_}/src/prologue_village.inc.py").read())
# last puddles: a few ponds still hold a skin of water (sky in them), with a dark wet rim
WATER = bpy.data.materials.get("PRO_Water") or bpy.data.materials.new("PRO_Water")
WATER.use_nodes = True; wn = WATER.node_tree; wn.nodes.clear(); wo = wn.nodes.new("ShaderNodeOutputMaterial"); wb = wn.nodes.new("ShaderNodeBsdfPrincipled")
wn.links.new(wb.outputs[0], wo.inputs[0]); wb.inputs["Base Color"].default_value = (0.07, 0.055, 0.04, 1); wb.inputs["Roughness"].default_value = 0.34   # a muddy skin of water, not a mirror
wb.inputs["Specular IOR Level"].default_value = 0.3
wb.inputs["IOR"].default_value = 1.33
WET = bpy.data.materials.get("PRO_WetMud") or bpy.data.materials.new("PRO_WetMud")
WET.use_nodes = True; tn = WET.node_tree; tb = next(n for n in tn.nodes if n.type == 'BSDF_PRINCIPLED')
tb.inputs["Base Color"].default_value = (0.09, 0.07, 0.05, 1); tb.inputs["Roughness"].default_value = 0.35
pud = [c for c in centres if CELL_RAND[c[2]][3] > 0.9 and vm(c[0], c[1]) < 0.05]
def blob(name, x, y, r, z, mat, seed):
    bm = bmesh.new(); n_ = 40; vs = []
    for j in range(n_):
        a = j / n_ * 2 * math.pi; rr = r * (1 + 0.28 * noise.noise(Vector((math.cos(a) * 2 + seed, math.sin(a) * 2, 0.5))))
        vs.append(bm.verts.new((x + rr * math.cos(a), y + rr * 0.8 * math.sin(a), z)))
    bm.faces.new(vs); me_ = bpy.data.meshes.new(name); bm.to_mesh(me_); bm.free()
    o = bpy.data.objects.new(name, me_); props.objects.link(o); me_.materials.append(mat); return o
for k, (x, y, i) in enumerate(pud[:9]):
    r = pr.uniform(3.5, 9.0)
    blob(f"PRO_PuddleRim{k}", x, y, r * 1.35, -0.006, WET, k * 3.1)
    blob(f"PRO_Puddle{k}", x, y, r, 0.0, WATER, k * 3.1)
# a broken irrigation pipeline on trestles, from the village out across the ponds
RUST = bpy.data.materials.get("BR2_Rust")
A, B = Vector((-60.0, 44.0)), Vector((150.0, 128.0)); L_ = (B - A).length; dirv = (B - A).normalized()
yaw = math.atan2(dirv.y, dirv.x)
seg_len, gaps = 9.0, ((60.0, 74.0), (140.0, 150.0))
PR = 0.33
def beam(name, a, b, r):
    """a round bar from point a to point b (the trestle legs and saddles: they touch what they hold)"""
    d = b - a; bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=r * 0.85, depth=d.length, calc_uvs=True)
    me2 = bpy.data.meshes.new(name); bm.to_mesh(me2); bm.free(); o2 = bpy.data.objects.new(name, me2); props.objects.link(o2)
    o2.location = (a + b) / 2; o2.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    if RUST: me2.materials.append(RUST)
    return o2
nrm2 = Vector((-dirv.y, dirv.x)); nrm = Vector((-dirv.y, dirv.x, 0.0))
def zc_at(t0, t1):
    """pipe centre height for a run: at least 0.35 m clear of the highest ground under it, and ~1 m over pond floors"""
    hi = max(gz(*(A + dirv * (t0 + (t1 - t0) * u))) for u in (0.0, 0.25, 0.5, 0.75, 1.0))
    return max(hi + PR + 0.35, 1.33)
t = 0.0; k = 0
while t < L_:
    t1 = min(L_, t + seg_len); mid = (t + t1) / 2
    if not any(a_ < mid < b_ for a_, b_ in gaps):
        P = A + dirv * mid; zc = zc_at(t, t1) + 0.05 * pr.uniform(-1, 1)
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=PR, radius2=PR, depth=t1 - t - 0.15, calc_uvs=True)
        me_ = bpy.data.meshes.new(f"PRO_Pipe{k}"); bm.to_mesh(me_); bm.free()
        o = bpy.data.objects.new(f"PRO_Pipe{k}", me_); props.objects.link(o)
        o.location = (P.x, P.y, zc); o.rotation_euler = (0, math.pi / 2, yaw)
        if RUST: me_.materials.append(RUST)
        for p_ in me_.polygons: p_.use_smooth = True
        for e in (0.08, 0.92):                                    # an A-frame trestle under each end of the run
            Q = A + dirv * (t + e * (t1 - t)); top = Vector((Q.x, Q.y, zc - PR - 0.03))
            for sgn in (-1, 1):
                foot = Q + nrm2 * (0.62 * sgn); fz = gz(foot.x, foot.y) - 0.1
                beam(f"PRO_Leg{k}_{e}_{sgn}", Vector((foot.x, foot.y, fz)), top + nrm * (0.1 * sgn), 0.05)
            beam(f"PRO_Saddle{k}_{e}", top - nrm * 0.34, top + nrm * 0.34, 0.035)
    elif pr.random() < 0.6:                                       # a fallen length lying in the mud
        P = A + dirv * mid + Vector((1.2, -0.8))
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=PR, radius2=PR, depth=seg_len - 1.0, calc_uvs=True)
        me_ = bpy.data.meshes.new(f"PRO_PipeFallen{k}"); bm.to_mesh(me_); bm.free()
        o = bpy.data.objects.new(f"PRO_PipeFallen{k}", me_); props.objects.link(o)
        g0 = max(gz(*(P + Vector((math.cos(yaw + 0.3), math.sin(yaw + 0.3))) * s_)) for s_ in (-4.0, 0.0, 4.0))
        o.location = (P.x, P.y, g0 + PR * 0.85); o.rotation_euler = (0.0, math.pi / 2, yaw + 0.3)
        if RUST: me_.materials.append(RUST)
    t = t1; k += 1
print("prologue props:", len(props.objects), "objects;", len(spots), "huts;", len(pud[:9]), "puddles")
