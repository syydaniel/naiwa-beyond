"""Ship 'LOTUS', built after the concept image (GPT 110_ref_lotus_ship.png): a faceted, armoured hull
(flat panels with chamfered edges), white thermal tiles above and black tiles below, a cockpit whose windows are cut into
the hull's front facets (they show the warm cabin), gold-foil engine nacelles with intake fans, solar fins, a mast, pipes
and equipment boxes. Builds into collection SHIP2 (every scene instances SHIP2). +Y forward, ~13.8 m.
The cockpit interior (scene Cockpit) sits at SHIP2_CK = (0, 3.2, 0) turned half a turn; the window facets are exactly the
hull faces seen from the pilot's eye through the inner canopy, so inside and outside agree.
Textures: GPT only (batch 9 115/116/117/118/119 when present, else batch 7 105/106/107/108/109). Re-runnable."""
import bpy, bmesh, math, random, os, subprocess
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
R_ = "~/Movies/NAIWA_BEYOND"; G7 = f"{R_}/tex/gpt7"; GEN = "~/Desktop/奶蛙_生图素材包/生成结果"; G9 = f"{R_}/tex/gpt9"
os.makedirs(G9, exist_ok=True)
rnd = random.Random(1204)
COL = bpy.data.collections.get("SHIP2") or bpy.data.collections.new("SHIP2")
for o in list(COL.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def new(name, data=None, parent=None):
    o = bpy.data.objects.new(name, data); COL.objects.link(o)
    if parent is not None: o.parent = parent
    return o


root = new("SHIP2_ROOT"); root.empty_display_size = 2.0
P_C = Vector((0.0, 3.2, 0.0))
CK = new("SHIP2_CK", None, root); CK.location = P_C; CK.rotation_euler = (0, 0, math.pi); CK.empty_display_size = 0.5
EYE = Vector((0.0, 3.3, 1.2))


# ------------------------------------------------------------------ textures (GPT; batch 9 preferred)
def gpt(id9, name9, fallback):
    """GPT texture prefix: batch 9 item if generated (maps derived once), else the batch 7 prefix"""
    src = f"{GEN}/{name9}.png"
    if os.path.exists(src):
        pre = f"{G9}/{id9}"
        if not os.path.exists(pre + "_nrm.png") or os.path.getmtime(pre + "_nrm.png") < os.path.getmtime(src):
            subprocess.run(["cp", src, pre + ".png"]); subprocess.run(["python3", f"{R_}/src/tex_derive.py", pre + ".png", pre, "5.0", "1.0"])
        return pre
    return fallback


T_WHITE = gpt("115_tiles_white", "115_tex_ship_tiles_white", f"{G7}/105_hullw")
T_DARK = gpt("116_tiles_dark", "116_tex_ship_tiles_dark", f"{G7}/106_hullb")
T_GREEB = gpt("118_greebles", "118_tex_ship_greebles", f"{G7}/109_frame")
T_SOLAR = gpt("119_solar", "119_tex_solar_panel", f"{G7}/108_rad")


def texmat(name, pre, scale, metal=0.0, rough_mul=0.85, nstr=1.0, tint=(1, 1, 1, 1), grime=True, lift=1.0, flat=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3
    L(tc.outputs["Object"], mp.inputs["Vector"])
    def t(path, nonc):
        x = N.new("ShaderNodeTexImage"); x.image = bpy.data.images.load(path, check_existing=True)
        if nonc: x.image.colorspace_settings.name = 'Non-Color'
        x.projection = 'BOX'; x.projection_blend = 0.15; L(mp.outputs[0], x.inputs["Vector"]); return x
    d, n, r = t(pre + ".png", False), t(pre + "_nrm.png", True), t(pre + "_rgh.png", True)
    c = d.outputs["Color"]
    if lift != 1.0:                                   # lift the darker tiles: the hull reads white from a distance
        gm_ = N.new("ShaderNodeGamma"); gm_.inputs["Gamma"].default_value = lift; L(c, gm_.inputs["Color"]); c = gm_.outputs[0]
    if flat > 0:                                      # pull the odd dark tiles toward the hull white: no 'digital camo' at mid range
        fl = N.new("ShaderNodeMix"); fl.name = "FlatTiles"; fl.data_type = 'RGBA'; fl.inputs[0].default_value = flat
        L(c, fl.inputs[6]); fl.inputs[7].default_value = (0.80, 0.79, 0.76, 1); c = fl.outputs[2]
    if tint != (1, 1, 1, 1) or grime:
        mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
        L(c, mx.inputs[6]); mx.inputs[7].default_value = tint; c = mx.outputs[2]
        if grime:                                     # large soft soot / wear, so the tile sheet never reads as a repeat
            nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.45; nz.inputs["Detail"].default_value = 8.0
            L(tc.outputs["Object"], nz.inputs["Vector"])
            gm = N.new("ShaderNodeMapRange"); L(nz.outputs["Fac"], gm.inputs["Value"])
            gm.inputs["From Min"].default_value = 0.4; gm.inputs["From Max"].default_value = 0.72
            gm.inputs["To Min"].default_value = 1.0; gm.inputs["To Max"].default_value = 0.84
            g2 = N.new("ShaderNodeMix"); g2.data_type = 'RGBA'; g2.blend_type = 'MULTIPLY'; L(gm.outputs[0], g2.inputs[0])
            L(c, g2.inputs[6]); g2.inputs[7].default_value = (0.62, 0.58, 0.53, 1); c = g2.outputs[2]
    L(c, bs.inputs["Base Color"])
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nstr; L(n.outputs["Color"], nm.inputs["Color"]); L(nm.outputs[0], bs.inputs["Normal"])
    ra = N.new("ShaderNodeMath"); ra.operation = 'MULTIPLY'; L(r.outputs["Color"], ra.inputs[0]); ra.inputs[1].default_value = rough_mul
    L(ra.outputs[0], bs.inputs["Roughness"]); bs.inputs["Metallic"].default_value = metal
    return m


WHITE = texmat("M3_TilesWhite", T_WHITE, 0.34, rough_mul=0.8, nstr=1.2, tint=(0.97, 0.96, 0.93, 1), lift=0.62, flat=0.5)
DARKT = texmat("M3_TilesDark", T_DARK, 0.55, rough_mul=0.9, nstr=1.0)
GREEB = texmat("M3_Greebles", T_GREEB, 0.9, metal=0.3, rough_mul=0.8, nstr=1.4)
FRAME = texmat("M3_Frame", f"{G7}/109_frame", 2.0, metal=0.6, rough_mul=0.7, grime=False)
FOIL = texmat("M3_Foil", f"{G7}/107_foil", 2.2, metal=1.0, rough_mul=0.22, nstr=2.2, grime=False)
SOLAR = texmat("M3_Solar", T_SOLAR, 1.4, metal=0.4, rough_mul=0.35, nstr=0.6, tint=(0.18, 0.2, 0.26, 1), grime=False)
RAD = texmat("M3_Radiator", f"{G7}/108_rad", 0.9, metal=0.2, rough_mul=0.6, grime=False)
NOZ = bpy.data.materials.get("M_ShipNozzle")
BURN = bpy.data.materials.get("M_ShipBurn")
# window glass: dark, glossy, reflects the sky; the lit cabin shows as a warm glow rising from the lower edge of each pane
# (opaque: dithered see-through glass over a stand-in interior only gives noise)
GLASS = bpy.data.materials.get("M3_WinGlass") or bpy.data.materials.new("M3_WinGlass"); GLASS.use_nodes = True
_n = GLASS.node_tree.nodes; _l = GLASS.node_tree.links.new
for x in list(_n): _n.remove(x)
_o = _n.new("ShaderNodeOutputMaterial"); _bs = _n.new("ShaderNodeBsdfPrincipled"); _l(_bs.outputs[0], _o.inputs[0])
_bs.inputs["Base Color"].default_value = (0.01, 0.01, 0.012, 1); _bs.inputs["Roughness"].default_value = 0.04
_bs.inputs["Specular IOR Level"].default_value = 0.7; _bs.inputs["Coat Weight"].default_value = 1.0; _bs.inputs["Coat Roughness"].default_value = 0.02
_tc = _n.new("ShaderNodeTexCoord"); _sp = _n.new("ShaderNodeSeparateXYZ"); _l(_tc.outputs["Object"], _sp.inputs[0])
_mr = _n.new("ShaderNodeMapRange"); _l(_sp.outputs["Z"], _mr.inputs["Value"])
_mr.inputs["From Min"].default_value = 1.0; _mr.inputs["From Max"].default_value = 1.7; _mr.inputs["To Min"].default_value = 1.0; _mr.inputs["To Max"].default_value = 0.0
_nz = _n.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 3.0; _l(_tc.outputs["Object"], _nz.inputs["Vector"])
_m2 = _n.new("ShaderNodeMath"); _m2.operation = 'MULTIPLY'; _l(_mr.outputs[0], _m2.inputs[0]); _m2.inputs[1].default_value = 0.5   # smooth glow, no mottling
_m3 = _n.new("ShaderNodeMath"); _m3.operation = "MULTIPLY"; _l(_m2.outputs[0], _m3.inputs[0]); _m3.inputs[1].default_value = 0.12
_bs.inputs["Emission Color"].default_value = (1.0, 0.55, 0.22, 1); _l(_m3.outputs[0], _bs.inputs["Emission Strength"])


# ------------------------------------------------------------------ the faceted hull (lofted polygon sections)
TAB = [  # y,     W,    Zt,   Zc,    Zb
    (-6.6, 1.75, 1.25, 0.05, -0.75), (-5.6, 2.05, 1.55, 0.05, -0.98), (-3.0, 2.15, 1.75, 0.00, -1.08),
    (0.0, 2.15, 1.85, 0.00, -1.08), (1.8, 2.05, 2.05, 0.05, -1.02), (2.8, 1.98, 2.20, 0.12, -0.95),
    (3.6, 1.90, 2.18, 0.20, -0.85), (4.4, 1.72, 1.95, 0.28, -0.70), (5.2, 1.38, 1.55, 0.33, -0.52),
    (6.0, 0.95, 1.05, 0.35, -0.32), (6.7, 0.45, 0.62, 0.33, -0.12), (7.1, 0.10, 0.36, 0.30, 0.10)]


def params(y):
    for (a, b) in zip(TAB[:-1], TAB[1:]):
        if a[0] <= y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0]); return [a[i] + (b[i] - a[i]) * t for i in range(1, 5)]
    return TAB[-1][1:] if y > TAB[-1][0] else TAB[0][1:]


def section(y):
    W, Zt, Zc, Zb = params(y)
    half = [(0.0, Zt), (0.6 * W, Zt), (0.95 * W, Zc + 0.55 * (Zt - Zc)), (W, Zc), (0.8 * W, Zb + 0.35 * (Zc - Zb)), (0.45 * W, Zb), (0.0, Zb - 0.05)]
    ring = half + [(-x, z) for (x, z) in reversed(half[1:-1])]
    return [Vector((x, y, z)) for (x, z) in ring]


YS = [TAB[0][0] + i * 0.46 for i in range(int((TAB[-1][0] - TAB[0][0]) / 0.46) + 1)] + [TAB[-1][0]]
bm = bmesh.new(); rings = [[bm.verts.new(p) for p in section(y)] for y in YS]
K = len(rings[0])
for a, b in zip(rings[:-1], rings[1:]):
    for k in range(K):
        bm.faces.new((a[k], a[(k + 1) % K], b[(k + 1) % K], b[k]))
bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
# window facets (as in the concept): a band on the upper facets wrapping the front of the cabin, below the roof line:
# faces centred between y 3.75 and 5.25 on the top and upper-flank facets. (The cockpit renders never show the outer hull,
# so the band only has to read right from outside.)
bm.faces.ensure_lookup_table()
wfaces = []
for f in bm.faces:
    c = f.calc_center_median(); W_, Zt_, Zc_, Zb_ = params(c.y)
    if 3.75 < c.y < 5.25 and c.z > Zc_ + 0.5 * (Zt_ - Zc_) and f.normal.z > -0.1 and abs(f.normal.y) < 0.995:
        wfaces.append(f)
res = bmesh.ops.inset_individual(bm, faces=wfaces, thickness=0.07, depth=-0.02)
for f in bm.faces:
    f.material_index = 1 if f.normal.z < -0.32 else 0               # white above the chine, black below
for f in wfaces:
    f.material_index = 2                                            # glass
for f in res["faces"]:
    f.material_index = 3                                            # window frames
me = bpy.data.meshes.new("SHIP2_Hull"); bm.to_mesh(me); bm.free()
for m_ in (WHITE, DARKT, GLASS, FRAME): me.materials.append(m_)
hull = new("SHIP2_Hull", me, root)
bv = hull.modifiers.new("chamfer", 'BEVEL'); bv.width = 0.03; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(20)
bv.harden_normals = True
wn = hull.modifiers.new("wnormal", 'WEIGHTED_NORMAL'); wn.keep_sharp = True
print("hull:", len(me.polygons), "faces,", len(wfaces), "window facets")
# the cabin seen through the windows: a warm glow and a dark interior box
cab = new("SHIP2_CabinGlow", bpy.data.lights.new("SHIP2_CabinGlow", 'AREA'), CK)
cab.data.shape = 'DISK'; cab.data.size = 1.4; cab.data.energy = 0; cab.data.color = (1.0, 0.58, 0.25); cab.location = (0, 0.3, 1.75)
cbm = bmesh.new(); bmesh.ops.create_cone(cbm, cap_ends=True, segments=48, radius1=1.15, radius2=1.15, depth=1.9)
for v in cbm.verts: v.co.z += 0.95
cme = bpy.data.meshes.new("SHIP2_CabinBox"); cbm.to_mesh(cme); cbm.free()
CABM = bpy.data.materials.get("M3_Cabin") or bpy.data.materials.new("M3_Cabin"); CABM.use_nodes = True
_b = next(n for n in CABM.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); _b.inputs["Base Color"].default_value = (0.20, 0.12, 0.06, 1)
_b.inputs["Roughness"].default_value = 0.7; _b.inputs["Emission Color"].default_value = (1.0, 0.55, 0.2, 1); _b.inputs["Emission Strength"].default_value = 0.12
cme.materials.append(CABM); cbox = new("SHIP2_CabinBox", cme, CK); cbox.hide_render = True
for p in cbox.data.polygons: p.flip()


# ------------------------------------------------------------------ helpers for parts
def lathe(name, prof, segs=64, mat=WHITE, parent=root, smooth=True):
    bm_ = bmesh.new(); rr = []
    for r, y in prof:
        rr.append([bm_.verts.new((r * math.cos(2 * math.pi * k / segs), y, r * math.sin(2 * math.pi * k / segs))) for k in range(segs)])
    for a, b in zip(rr[:-1], rr[1:]):
        for k in range(segs):
            bm_.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
    me_ = bpy.data.meshes.new(name); bm_.to_mesh(me_); bm_.free()
    for p in me_.polygons: p.use_smooth = smooth
    me_.materials.append(mat); return new(name, me_, parent)


def box(name, size, loc, mat, rot=(0, 0, 0), bev=0.02, parent=root):
    bm_ = bmesh.new(); bmesh.ops.create_cube(bm_, size=1.0)
    for v in bm_.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    me_ = bpy.data.meshes.new(name); bm_.to_mesh(me_); bm_.free(); me_.materials.append(mat)
    o = new(name, me_, parent); o.location = loc; o.rotation_euler = rot
    if bev: b = o.modifiers.new("bev", 'BEVEL'); b.width = bev; b.segments = 2
    return o


def surface_point(x_sign, y, frac_up):
    """a point on the upper flank facet (P2 -> P1) at station y: frac_up 0 at P2, 1 at P1, and its outward normal"""
    W, Zt, Zc, Zb = params(y)
    p2 = Vector((x_sign * 0.95 * W, y, Zc + 0.55 * (Zt - Zc))); p1 = Vector((x_sign * 0.6 * W, y, Zt))
    p = p2.lerp(p1, frac_up); n = Vector((x_sign * (Zt - p2.z), 0, (abs(p2.x) - abs(p1.x)))).normalized()
    return p, n


# ------------------------------------------------------------------ engines: gold-foil nacelles with intake fans
for sg, side in ((1, "R"), (-1, "L")):
    c0 = Vector((sg * 2.95, -3.9, 0.35)); RN, LN = 0.86, 3.6
    # foil body: a dense cylinder crinkled by a displace modifier (real silhouette wrinkles)
    prof = [(RN * 0.92, LN / 2 + 0.05), (RN, LN / 2 - 0.15)] + [(RN, LN / 2 - 0.15 - (LN - 0.4) * i / 24) for i in range(1, 25)] + [(RN * 0.9, -LN / 2)]
    body = lathe(f"SHIP2_Nacelle{side}", prof, 96, FOIL); body.location = c0
    tx = bpy.data.textures.get("SHIP2_Crinkle") or bpy.data.textures.new("SHIP2_Crinkle", 'VORONOI')
    tx.noise_scale = 0.09; tx.distance_metric = 'DISTANCE'
    ds = body.modifiers.new("crinkle", 'DISPLACE'); ds.texture = tx; ds.strength = 0.018; ds.mid_level = 0.5; ds.texture_coords = 'OBJECT'
    body.modifiers.new("sub", 'SUBSURF').levels = 1; body.modifiers.move(1, 0)
    for k, yb in enumerate((LN / 2 - 0.35, 0.2, -LN / 2 + 0.45)):                        # dark straps over the foil
        st = lathe(f"SHIP2_Strap{side}{k}", [(RN + 0.03, yb + 0.07), (RN + 0.045, yb), (RN + 0.03, yb - 0.07)], 96, FRAME); st.location = c0
    lip = lathe(f"SHIP2_IntakeLip{side}", [(RN * 0.97, LN / 2 + 0.05), (RN * 0.86, LN / 2 + 0.12), (RN * 0.74, LN / 2 + 0.02), (RN * 0.74, LN / 2 - 0.35)], 96, FRAME)
    lip.location = c0
    spin = lathe(f"SHIP2_Spinner{side}", [(0.001, LN / 2 + 0.05), (0.12, LN / 2 - 0.02), (0.2, LN / 2 - 0.2), (0.21, LN / 2 - 0.3)], 48, FRAME)
    spin.location = c0
    for b in range(22):                                                                    # fan blades, pitched 35 deg
        a = 2 * math.pi * b / 22
        bl = box(f"SHIP2_Blade{side}{b}", (0.07, 0.012, 0.42), Vector(), FRAME, bev=0)       # root at the spinner, tip inside the lip
        bl.matrix_world = (Matrix.Translation(c0 + Vector((math.cos(a) * 0.41, LN / 2 - 0.28, math.sin(a) * 0.41)))
                           @ Matrix.Rotation(math.pi / 2 - a, 4, 'Y') @ Matrix.Rotation(math.radians(35), 4, 'Z'))
    noz = lathe(f"SHIP2_Nozzle{side}", [(RN * 0.88, -LN / 2), (RN * 0.62, -LN / 2 - 0.35), (RN * 0.66, -LN / 2 - 0.85), (RN * 0.62, -LN / 2 - 0.85), (RN * 0.56, -LN / 2 - 0.4)], 64, NOZ or FRAME)
    noz.location = c0
    bu = lathe(f"SHIP2_Burner{side}", [(0.001, -LN / 2 - 0.45), (RN * 0.55, -LN / 2 - 0.45), (RN * 0.55, -LN / 2 - 0.5), (0.001, -LN / 2 - 0.5)], 32, BURN or FRAME)
    bu.location = c0
    py = box(f"SHIP2_Pylon{side}", (1.1, 2.4, 0.18), Vector((sg * 2.0, -3.7, 0.25)), GREEB, bev=0.04)
# main engines at the tail: three nozzles in a dark boat-tail
for k, (x, z) in enumerate(((0.0, 0.45), (-0.8, -0.25), (0.8, -0.25))):
    o = lathe(f"SHIP2_MainNozzle{k}", [(0.42, -6.55), (0.36, -6.8), (0.48, -7.2), (0.62, -7.6), (0.58, -7.6), (0.44, -7.2), (0.33, -6.8)], 48, NOZ or FRAME)
    o.location = (x, 0, z)
    o = lathe(f"SHIP2_MainBurn{k}", [(0.001, -6.95), (0.34, -6.95), (0.34, -7.0), (0.001, -7.0)], 32, BURN or FRAME); o.location = (x, 0, z)
# ------------------------------------------------------------------ top: solar fins, mast, dish, boxes, portholes, pipes
for sg in (1, -1):
    W, Zt, Zc, Zb = params(-3.4)
    fin = box(f"SHIP2_SolarFin{'R' if sg > 0 else 'L'}", (0.06, 1.7, 1.35), Vector((sg * 1.15, -3.4, Zt + 0.62)), SOLAR, rot=(0, sg * math.radians(-10), 0), bev=0.01)
    fr_ = box(f"SHIP2_SolarFrame{'R' if sg > 0 else 'L'}", (0.09, 1.78, 0.06), Vector((sg * 1.1, -3.4, Zt - 0.02)), FRAME, bev=0.01)
W, Zt, Zc, Zb = params(-0.6)
mast = lathe("SHIP2_Mast", [(0.06, 0.0), (0.05, 1.1), (0.03, 1.6)], 16, FRAME); mast.location = (0.0, -0.6, Zt); mast.rotation_euler = (math.pi / 2, 0, 0)   # lathe runs along +Y: +90 deg about X stands it up
for k, (dz, s) in enumerate(((0.55, (0.32, 0.28, 0.22)), (0.95, (0.22, 0.2, 0.16)), (1.25, (0.14, 0.14, 0.1)))):
    box(f"SHIP2_MastBox{k}", s, Vector((0.0, -0.6, Zt + dz)), GREEB if k else WHITE, bev=0.015)
for k in range(3):
    a = math.radians(120 * k + 20)
    box(f"SHIP2_MastAnt{k}", (0.012, 0.012, 0.5), Vector((math.cos(a) * 0.1, -0.6 + math.sin(a) * 0.1, Zt + 1.55)), FRAME, rot=(math.radians(8) * math.cos(a), math.radians(8) * math.sin(a), 0), bev=0)
dish = lathe("SHIP2_Dish", [(0.001, 0.0), (0.18, 0.015), (0.36, 0.06), (0.5, 0.13), (0.54, 0.155)], 64, WHITE)
dish.location = (-0.9, -1.8, params(-1.8)[1] + 0.35); dish.rotation_euler = (math.radians(65), 0, math.radians(35))
dish.modifiers.new("thick", 'SOLIDIFY').thickness = 0.02
box("SHIP2_DishPost", (0.08, 0.08, 0.35), Vector((-0.9, -1.8, params(-1.8)[1] + 0.17)), FRAME, bev=0.01)
# equipment boxes along the top deck and the upper flanks (rear 2/3)
for k in range(34):
    y = rnd.uniform(-6.0, 1.2); sg = rnd.choice((-1, 1)); W, Zt, Zc, Zb = params(y)
    if rnd.random() < 0.55:
        x = sg * rnd.uniform(0.1, 0.55) * W; loc = Vector((x, y, Zt)); sz = (rnd.uniform(0.15, 0.5), rnd.uniform(0.2, 0.8), rnd.uniform(0.04, 0.14))
        if abs(x) < 0.35 and -1.0 < y < -0.2: continue                      # keep the mast base clear
        box(f"SHIP2_Box{k}", sz, loc + Vector((0, 0, sz[2] / 2 - 0.01)), rnd.choice((WHITE, WHITE, WHITE, GREEB)), bev=0.012)   # mostly hull-coloured covers
    else:
        p, n = surface_point(sg, y, rnd.uniform(0.15, 0.8)); sz = (rnd.uniform(0.05, 0.14), rnd.uniform(0.2, 0.8), rnd.uniform(0.15, 0.45))
        o = box(f"SHIP2_Box{k}", sz, p + n * (sz[0] / 2 - 0.01), GREEB, bev=0.01)
        o.rotation_euler = (0, math.atan2(n.z, abs(n.x)) * -sg + 0.0, 0)
        o.rotation_euler = (n.to_track_quat('X', 'Z') if sg > 0 else (-n).to_track_quat('X', 'Z')).to_euler()
# small dark portholes along the upper flanks, mid-ship
for sg in (1, -1):
    for k, y in enumerate((-2.4, -1.6, -0.8, 0.0, 0.8)):
        p, n = surface_point(sg, y, 0.55)
        o = box(f"SHIP2_Port{'R' if sg > 0 else 'L'}{k}", (0.02, 0.22, 0.14), p + n * 0.005, GLASS, bev=0.004)
        o.rotation_euler = (n.to_track_quat('X', 'Z') if sg > 0 else (-n).to_track_quat('X', 'Z')).to_euler()
        f_ = box(f"SHIP2_PortFr{'R' if sg > 0 else 'L'}{k}", (0.015, 0.28, 0.2), p + n * 0.001, FRAME, bev=0.004)
        f_.rotation_euler = o.rotation_euler
# pipes along the chines
def pipe(name, pts, r, mat):
    cv = bpy.data.curves.new(name, 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = r; cv.bevel_resolution = 3
    sp = cv.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p_, q in zip(sp.points, pts): p_.co = (*q, 1)
    cv.materials.append(mat); return new(name, cv, root)
for sg in (1, -1):
    for j, (dz, r, off) in enumerate(((0.10, 0.035, 0.05), (0.02, 0.025, 0.04), (-0.07, 0.03, 0.05))):
        pts = []
        for y in [-6.2 + i * 0.4 for i in range(int(9.6 / 0.4))]:
            W, Zt, Zc, Zb = params(y); pts.append(Vector((sg * (W + off + r), y, Zc + dz)))
        pipe(f"SHIP2_Pipe{'R' if sg > 0 else 'L'}{j}", pts, r, FRAME if j != 1 else GREEB)
# RCS quads
for (y, sg, zf) in ((5.0, 1, 0.35), (5.0, -1, 0.35), (-5.2, 1, 0.3), (-5.2, -1, 0.3)):
    W, Zt, Zc, Zb = params(y)
    q = box("SHIP2_RCS", (0.3, 0.38, 0.3), Vector((sg * (W + 0.1), y, zf)), FRAME, bev=0.03)
    for dx, dz in ((1, 0), (0, 1), (0, -1)):
        nz_ = lathe("SHIP2_RCSNozzle", [(0.04, 0), (0.07, 0.1)], 16, NOZ or FRAME)
        nz_.location = q.location + Vector((sg * 0.17 * dx, 0, 0.17 * dz))
        nz_.rotation_euler = (0, 0, math.radians(-90 * sg)) if dx else (math.radians(90 if dz < 0 else -90), 0, 0)
# ------------------------------------------------------------------ lotus emblem on both flanks (GPT 117 when it exists)
emb = f"{GEN}/117_cut_lotus_emblem.png"
if os.path.exists(emb):
    rgba_p = f"{G9}/117_emblem_rgba.png"
    if not os.path.exists(rgba_p):                  # white background -> alpha (system python: Blender has no PIL)
        subprocess.run(["python3", "-c", "import numpy as np; from PIL import Image; im=np.asarray(Image.open('%s').convert('RGB')).astype(np.float32)/255; "
                        "a=np.clip((1.0-im.min(-1))*1.8-0.1,0,1); Image.fromarray((np.dstack([im,a])*255).astype(np.uint8)).save('%s')" % (emb, rgba_p)])
    em = bpy.data.materials.get("M3_Emblem") or bpy.data.materials.new("M3_Emblem"); em.use_nodes = True
    nt = em.node_tree; nt.nodes.clear(); o_ = nt.nodes.new("ShaderNodeOutputMaterial"); b_ = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tx_ = nt.nodes.new("ShaderNodeTexImage"); tx_.image = bpy.data.images.load(f"{G9}/117_emblem_rgba.png", check_existing=True)
    nt.links.new(tx_.outputs["Color"], b_.inputs["Base Color"]); nt.links.new(tx_.outputs["Alpha"], b_.inputs["Alpha"])
    b_.inputs["Roughness"].default_value = 0.6; nt.links.new(b_.outputs[0], o_.inputs[0]); em.surface_render_method = 'DITHERED'
    for sg in (1, -1):
        p, n = surface_point(sg, 0.4, 0.5)
        bm_ = bmesh.new(); uvl = bm_.loops.layers.uv.new(); s_ = 1.9                 # big, as in the concept
        vs = [bm_.verts.new((0, x * s_ / 2, z * s_ / 2)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        f_ = bm_.faces.new(vs if sg > 0 else vs[::-1])
        for l_ in f_.loops:                                         # u runs toward the viewer's right on either side
            l_[uvl].uv = (0.5 + sg * l_.vert.co.y / s_, 0.5 + l_.vert.co.z / s_)
        me_ = bpy.data.meshes.new("SHIP2_Emblem"); bm_.to_mesh(me_); bm_.free(); me_.materials.append(em)
        o = new(f"SHIP2_Emblem{'R' if sg > 0 else 'L'}", me_, root); o.location = p + n * 0.012
        o.rotation_euler = (0, -math.atan2(n.z, abs(n.x)) * sg, 0)
# ------------------------------------------------------------------ nav lights (soft 1 s pulses, no flicker)
def navlight(name, loc, rgb, phase):
    m = bpy.data.materials.get(f"M2_{name}") or bpy.data.materials.new(f"M2_{name}")
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); nt.links.new(em.outputs[0], out.inputs[0])
    st = em.inputs["Strength"]
    if nt.animation_data: nt.animation_data_clear()
    for f in range(0, 3400, 24):
        for df, v in ((0, 2.0), (3, 40.0), (8, 40.0), (12, 2.0)):
            st.default_value = v; st.keyframe_insert("default_value", frame=f + phase + df)
    sb = bmesh.new(); bmesh.ops.create_uvsphere(sb, u_segments=12, v_segments=8, radius=0.06)
    sm = bpy.data.meshes.new(name); sb.to_mesh(sm); sb.free(); sm.materials.append(m)
    o = new(name, sm, root); o.location = loc; return o


navlight("SHIP2_NavPort", (-2.95, -3.9 + 1.85, 0.35 + 0.9), (1.0, 0.08, 0.05), 0)
navlight("SHIP2_NavStbd", (2.95, -3.9 + 1.85, 0.35 + 0.9), (0.1, 1.0, 0.25), 0)
navlight("SHIP2_Strobe", (0.0, -0.6, params(-0.6)[1] + 1.65), (1.0, 1.0, 1.0), 12)
print("ship v3:", len(COL.objects), "objects; textures", os.path.basename(T_WHITE), os.path.basename(T_DARK))
