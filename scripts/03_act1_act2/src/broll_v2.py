"""Opening B-roll detail pass (rich, real detail for large-aperture depth of field): real photoscanned
Poly Haven (CC0) props dressed onto the dried pond and the mud-hut village, GPT textures (adobe wall etc.) with derived
normal / height maps. Runs after broll_act1.py + broll_materials.py; everything lives in collection BROLL_A1_V2 and is
rebuilt on every run. Human-scale props are scaled by PROP_S to the characters' world (they are ~1.1 m tall)."""
import bpy, bmesh, math, random, os, glob
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree
R_ = "~/Movies/NAIWA_BEYOND"; PH = f"{R_}/assets/ph_models"
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
PROP_S = 0.65
POND = Vector((46.0, 30.0, 0.0)); HUTS = Vector((-46.0, 14.0, 0.0))
col = bpy.data.collections.get("BROLL_A1_V2") or bpy.data.collections.new("BROLL_A1_V2")
if col.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(col)
for o in list(col.objects):
    bpy.data.objects.remove(o, do_unlink=True)
rnd = random.Random(11)


# ------------------------------------------------------------------ open the pond: cut the sunk basin out of the flat far ground (which would cover it)
cut = bpy.data.objects.get("BR2_PondCut")
if cut is None:
    me = bpy.data.meshes.new("BR2_PondCut"); bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=1.0); f = list(bm.faces)
    ext = bmesh.ops.extrude_face_region(bm, geom=f)
    bmesh.ops.translate(bm, vec=(0, 0, 2.0), verts=[e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); cut = bpy.data.objects.new("BR2_PondCut", me)
    bpy.data.collections["BROLL_A1"].objects.link(cut)
cut.location = POND + Vector((0, 0, -1.0)); cut.scale = (7.7, 5.75, 1.0)
cut.hide_render = True; cut.display_type = 'WIRE'
gf = bpy.data.objects["DU_GroundFar"]
bo = gf.modifiers.get("pond_hole") or gf.modifiers.new("pond_hole", 'BOOLEAN')
bo.operation = 'DIFFERENCE'; bo.object = cut; bo.solver = 'EXACT'


# ------------------------------------------------------------------ ground height (what is really visible: pond bed inside the hole, far ground outside)
def ground_tree():
    dg = bpy.context.evaluated_depsgraph_get(); V, P = [], []
    for n in ("BR_PondBed", "DU_Ground", "DU_GroundFar"):
        o = bpy.data.objects.get(n)
        if not o:
            continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); off = len(V)
        V += [o.matrix_world @ v.co for v in me.vertices]; P += [tuple(off + i for i in p.vertices) for p in me.polygons]
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(V, P)


bpy.context.view_layer.update()
GT = ground_tree()


def ground_z(x, y):
    hit = GT.ray_cast(Vector((x, y, 20.0)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] is not None else 0.0


# ------------------------------------------------------------------ Poly Haven model import (append once into a hidden library collection, then instance)
LIB = bpy.data.collections.get("PH_LIB") or bpy.data.collections.new("PH_LIB")
if LIB.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(LIB)
LIB.hide_render = True; LIB.hide_viewport = True


def ph(aid, only=None):
    """meshes of a Poly Haven asset (appended once), as a list of library objects"""
    have = [o for o in LIB.objects if o.get("ph_id") == aid]
    if have:
        return have
    bl = glob.glob(f"{PH}/{aid}/*.blend")
    if not bl:
        print("missing asset", aid); return []
    with bpy.data.libraries.load(bl[0], link=False) as (src, dst):
        dst.objects = [n for n in src.objects if (only is None or any(k in n for k in only))]
    out = []
    for o in dst.objects:
        if o is None or o.type != 'MESH':
            continue
        o.parent = None; LIB.objects.link(o); o["ph_id"] = aid; o.matrix_world = Matrix.Identity(4) @ o.matrix_world
        out.append(o)
    for im in bpy.data.images:                       # appended textures carry paths relative to the asset's .blend
        if im.filepath.startswith("//textures/") and not os.path.exists(bpy.path.abspath(im.filepath)):
            im.filepath = f"{PH}/{aid}/{im.filepath[2:]}"
    return out


def settle(root, sink=0.0):
    """drop a placed group so its lowest point meets the ground under it (minus `sink`, half-buried in the mud)"""
    bpy.context.view_layer.update()
    kids = [c for c in root.children if c.type == 'MESH']
    pts = [c.matrix_world @ Vector(b) for c in kids for b in c.bound_box]
    lo = min(pts, key=lambda p: p.z)
    root.location.z += ground_z(lo.x, lo.y) - lo.z - sink


def place(aid, xy, yaw=0.0, s=PROP_S, tilt=(0.0, 0.0), sink=0.0, only=None, name=None, z=None):
    """instance an asset (its meshes share data) at xy; on the ground (settled after rotation) unless z is given"""
    parts = ph(aid, only)
    if not parts:
        return None
    root = bpy.data.objects.new(name or f"BR2_{aid}", None); col.objects.link(root)
    lo = min((o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box)
    cx = sum((o.matrix_world @ Vector(c)).x for o in parts for c in o.bound_box) / (8 * len(parts))
    cy = sum((o.matrix_world @ Vector(c)).y for o in parts for c in o.bound_box) / (8 * len(parts))
    for o in parts:
        c = o.copy(); col.objects.link(c); c.parent = root
        c.matrix_parent_inverse = Matrix.Identity(4)
        c.matrix_basis = Matrix.Translation((-cx, -cy, -lo)) @ o.matrix_world
    root.location = (xy.x, xy.y, z if z is not None else ground_z(xy.x, xy.y))
    root.rotation_euler = Euler((tilt[0], tilt[1], yaw)); root.scale = (s, s, s)
    if z is None:
        settle(root, sink)
    return root


# ------------------------------------------------------------------ GPT albedo + derived maps (src/tex_derive.py) -> PBR materials
def gpt_mat(name, pre, scale=1.0, nstr=1.0, rough_add=0.0, coords="UV", tint=(1, 1, 1, 1), box=False):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    L(tc.outputs[coords], mp.inputs["Vector"])
    def t(path, nonc):
        x = N.new("ShaderNodeTexImage"); x.image = bpy.data.images.load(path, check_existing=True)
        if nonc: x.image.colorspace_settings.name = 'Non-Color'
        if box: x.projection = 'BOX'; x.projection_blend = 0.3
        L(mp.outputs[0], x.inputs["Vector"]); return x
    d = t(f"{pre}.png", False); n = t(f"{pre}_nrm.png", True); r = t(f"{pre}_rgh.png", True)
    ti = N.new("ShaderNodeMix"); ti.data_type = 'RGBA'; ti.blend_type = 'MULTIPLY'; ti.inputs[0].default_value = 1.0
    L(d.outputs["Color"], ti.inputs[6]); ti.inputs[7].default_value = tint; L(ti.outputs[2], bs.inputs["Base Color"])
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nstr; L(n.outputs["Color"], nm.inputs["Color"]); L(nm.outputs[0], bs.inputs["Normal"])
    ra = N.new("ShaderNodeMath"); ra.operation = 'ADD'; L(r.outputs["Color"], ra.inputs[0]); ra.inputs[1].default_value = rough_add
    L(ra.outputs[0], bs.inputs["Roughness"]); bs.inputs["Specular IOR Level"].default_value = 0.35
    return m


G5 = f"{R_}/tex/gpt5"
if os.path.exists(f"{G5}/84_boat_nrm.png"):                      # peeling teal paint over grey weathered planks, nail holes
    bm_ = gpt_mat("BR2_BoatPaint", f"{G5}/84_boat", scale=0.9, nstr=1.3)
    b_ = bpy.data.objects["BR_Boat"]; b_.data.materials.clear(); b_.data.materials.append(bm_)
if os.path.exists(f"{G5}/83_cloth_nrm.png"):                     # faded red folk-pattern cloth strips
    cm_ = gpt_mat("BR2_Cloth", f"{G5}/83_cloth", scale=1.6, nstr=0.6, rough_add=0.15)
    for o in bpy.data.objects:
        if o.name.startswith("BR_Cloth") and o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(cm_)


# ------------------------------------------------------------------ the dried pond
pier0 = POND + Vector((2.6, 3.4, 0.0)); pdir = Vector((-0.42, -0.91, 0)).normalized(); side = Vector((-pdir.y, pdir.x, 0))
for o in bpy.data.objects:
    if o.name.startswith(("BR_Post", "BR_Plank")):
        o.hide_render = False; o.hide_viewport = False
# the boat lies on the basin floor (keel 4 cm into the silt), heeled over
boat = bpy.data.objects["BR_Boat"]
bl = boat.matrix_world.translation.copy(); bl.z = ground_z(bl.x, bl.y) + 0.44
boat.location = bl; boat.rotation_euler = (math.radians(9), math.radians(-5), math.radians(28))
bpy.context.view_layer.update()
bdir = (boat.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized(); bside = Vector((-bdir.y, bdir.x, 0))
floor_z = bl.z - 0.40                                                    # inside, on the bottom boards
place("wooden_bucket_01", bl - bdir * 1.95 + bside * 0.75, yaw=0.6, tilt=(math.radians(84), 0.0), sink=0.05, name="BR2_BucketTipped")
place("wicker_basket_01", bl + bdir * 0.25 + bside * 0.08, yaw=0.3, s=PROP_S * 0.9, z=floor_z, name="BR2_BasketInBoat")
place("wooden_bucket_02", pier0 + pdir * 0.6 + side * 0.25, yaw=1.1, sink=0.02, name="BR2_TubOnBed")
place("planter_pot_clay", bl + bside * 1.7 + bdir * 0.9, yaw=0.0, tilt=(math.radians(70), 0.3), sink=0.04, name="BR2_PotInMud")
place("wicker_basket_02", pier0 - side * 0.9 + pdir * 1.7, yaw=2.2, tilt=(0.0, math.radians(12)), sink=0.03, name="BR2_LidBasket")
for k, aid in enumerate(("jug_01", "ceramic_pot", "antique_ceramic_vase_01")):
    a_ = rnd.uniform(0, 6.28); r_ = rnd.uniform(2.4, 4.0)
    place(aid, bl + Vector((math.cos(a_) * r_, math.sin(a_) * r_ * 0.7, 0)), yaw=rnd.uniform(0, 6.28),
          tilt=(math.radians(rnd.choice((0, 75, 90))), 0.0), sink=0.04, name=f"BR2_Pottery{k}")


# ------------------------------------------------------------------ curled mud flakes (the signature of a pond that dried): Voronoi plates
def voronoi_cells(center, sx, sy, n, seed):
    r = random.Random(seed)
    P = [Vector((center.x + r.uniform(-sx, sx), center.y + r.uniform(-sy, sy), 0)) for _ in range(n)]
    cells = []
    for i, p in enumerate(P):
        poly = [Vector((p.x - 0.5, p.y - 0.5, 0)), Vector((p.x + 0.5, p.y - 0.5, 0)), Vector((p.x + 0.5, p.y + 0.5, 0)), Vector((p.x - 0.5, p.y + 0.5, 0))]
        near = sorted(P, key=lambda q: (q - p).length)[1:16]
        for q in near:
            m = (p + q) / 2; nrm = (q - p).normalized(); out = []
            for k in range(len(poly)):
                a, b = poly[k], poly[(k + 1) % len(poly)]
                da, db = (a - m).dot(nrm), (b - m).dot(nrm)
                if da <= 0:
                    out.append(a)
                if da * db < 0:
                    out.append(a + (b - a) * (da / (da - db)))
            poly = out
            if len(poly) < 3:
                break
        if len(poly) >= 3 and abs(p.x - center.x) < sx * 0.97 and abs(p.y - center.y) < sy * 0.97:
            cells.append((p, poly))
    return cells


def mud_flakes(name, center, sx, sy, n, yaw, seed, curl=0.035, gap=0.9, thick=0.016):
    rot = Matrix.Rotation(yaw, 3, 'Z'); bm = bmesh.new(); r = random.Random(seed + 1)
    for c, poly in voronoi_cells(Vector((0, 0, 0)), sx, sy, n, seed):
        cw = sum(poly, Vector()) / len(poly); k_curl = curl * r.uniform(0.5, 1.4)
        tip = Vector((r.uniform(-0.08, 0.08), r.uniform(-0.08, 0.08), 0))      # each plate tilts a little
        rings = []
        for t in (0.0, 0.45, 0.75, 1.0):
            ring = []
            for v in poly:
                q = cw + (v - cw) * gap * t
                w = center + rot @ q
                z = ground_z(w.x, w.y) + 0.004 + k_curl * t ** 2.6 + (q - cw).dot(tip)
                ring.append(bm.verts.new((w.x, w.y, z)))
            rings.append(ring)
        L = len(poly)
        for j in range(L):
            bm.faces.new((rings[0][j], rings[1][j], rings[1][(j + 1) % L]))
        for a_, b_ in zip(rings[1:], rings[2:]):
            for j in range(L):
                bm.faces.new((a_[j], b_[j], b_[(j + 1) % L], a_[(j + 1) % L]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    sol = o.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = thick; sol.offset = -1.0
    for p in me.polygons:
        p.use_smooth = True
    uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (co.x * 0.7, co.y * 0.7)
    return o


FLAKE = bpy.data.materials.get("BR2_Flake") or bpy.data.materials.new("BR2_Flake")      # dried silt plates: pale crust, darker cracked edges
FLAKE.use_nodes = True; nt = FLAKE.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
tc = N.new("ShaderNodeTexCoord"); ph_ = f"{R_}/tex/ph/brown_mud_dry"
def _t(k, nonc=True):
    t = N.new("ShaderNodeTexImage"); f_ = [f for f in glob.glob(f"{ph_}/*_{k}.*")][0]; t.image = bpy.data.images.load(f_, check_existing=True)
    if nonc: t.image.colorspace_settings.name = 'Non-Color'
    L(tc.outputs["UV"], t.inputs["Vector"]); return t
d_, n_, r_ = _t("diff", False), _t("nor"), _t("rough")
geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sep.inputs[0])
top = N.new("ShaderNodeMapRange"); L(sep.outputs[2], top.inputs["Value"]); top.inputs["From Min"].default_value = 0.55; top.inputs["From Max"].default_value = 0.9
mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; L(top.outputs[0], mx.inputs[0])
mx.inputs[6].default_value = (0.16, 0.13, 0.10, 1); L(d_.outputs["Color"], mx.inputs[7])            # flake sides: dark silt
tint = N.new("ShaderNodeMix"); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1.0
L(mx.outputs[2], tint.inputs[6]); tint.inputs[7].default_value = (0.92, 0.88, 0.84, 1)
sat = N.new("ShaderNodeHueSaturation"); sat.inputs["Saturation"].default_value = 0.55; sat.inputs["Value"].default_value = 1.25
L(tint.outputs[2], sat.inputs["Color"]); L(sat.outputs[0], bs.inputs["Base Color"])          # pale grey-beige sun-baked crust
nm = N.new("ShaderNodeNormalMap"); L(n_.outputs["Color"], nm.inputs["Color"]); nm.inputs["Strength"].default_value = 1.2; L(nm.outputs[0], bs.inputs["Normal"])
L(r_.outputs["Color"], bs.inputs["Roughness"])

# ------------------------------------------------------------------ the hero composition: low at the bank, across curled flakes to the boat
vdir = Vector((0.55, 0.835, 0)).normalized(); right = Vector((vdir.y, -vdir.x, 0))
CAM0 = bl - vdir * 5.6 + right * 0.35; CAM0.z = ground_z(CAM0.x, CAM0.y) + 0.24
CAM1 = CAM0 + vdir * 0.45 - right * 0.12; CAM1.z = ground_z(CAM1.x, CAM1.y) + 0.26
for nm_, v_ in (("BR2_PondCam0", CAM0), ("BR2_PondCam1", CAM1)):
    e = bpy.data.objects.new(nm_, None); col.objects.link(e); e.location = v_
fg = CAM0 + vdir * 1.8 - right * 0.05                              # in frame from 0.24 m up (depression ~6 deg)
o = mud_flakes("BR2_FlakesFG", fg, 1.0, 0.75, 70, math.atan2(vdir.y, vdir.x), 3, curl=0.045, gap=0.95, thick=0.009); o.data.materials.append(FLAKE)
o = mud_flakes("BR2_FlakesMid", CAM0 + vdir * 3.2, 2.2, 1.4, 160, math.atan2(vdir.y, vdir.x), 4, curl=0.035, gap=0.94, thick=0.01); o.data.materials.append(FLAKE)
o = mud_flakes("BR2_FlakesBoat", bl - vdir * 0.3, 2.4, 1.6, 130, 0.4, 5, curl=0.03, gap=0.94, thick=0.01); o.data.materials.append(FLAKE)
e = bpy.data.objects.new("BR2_PondFG", None); col.objects.link(e); e.location = (fg.x, fg.y, ground_z(fg.x, fg.y) + 0.04)
# a fallen, dried lotus pod on the flakes in the foreground (the village's lost harvest)
src_pod = bpy.data.objects.get("DU_HeroLotus_PodDrop") or bpy.data.objects.get("DU_HeroLotus_Pod")   # the detailed pod (seed holes)
if src_pod:
    lp = bpy.data.objects.new("BR2_FallenPod", src_pod.data); col.objects.link(lp)          # plain copy: no keys, no constraints
    q = fg - right * 0.32 - vdir * 0.05                                     # lower-left third, on the focus plane
    lp.location = (q.x, q.y, ground_z(q.x, q.y) + 0.05); lp.scale = (0.95, 0.95, 0.95)          # ~16 cm across
    face = (CAM0 - lp.location).normalized(); face = (face + Vector((0, 0, 0.35))).normalized()       # seed-head toward the lens, tipped up
    lp.rotation_mode = 'QUATERNION'; lp.rotation_quaternion = face.to_track_quat('Z', 'Y') @ Euler((0, 0, 0.4)).to_quaternion()
# pond bed: dark cracked silt with snail shells and lotus fibres (GPT 85) between the flakes
if os.path.exists(f"{G5}/85_pondbed_nrm.png"):
    pbm = gpt_mat("BR2_PondBed", f"{G5}/85_pondbed", scale=1.7, nstr=1.4, coords="Object", tint=(0.85, 0.8, 0.75, 1))
    pb_ = bpy.data.objects["BR_PondBed"]; pb_.data.materials.clear(); pb_.data.materials.append(pbm)
# mooring rope (GPT 86): from the bow ring, sagging onto the mud, dragged a metre, then up to the nearest pier post
if os.path.exists(f"{G5}/86_rope_nrm.png"):
    rm_ = gpt_mat("BR2_Rope", f"{G5}/86_rope", scale=1.0, nstr=1.6)
    mp_ = next(n for n in rm_.node_tree.nodes if n.type == 'MAPPING')
    bow = boat.matrix_world @ Vector((1.52, 0.0, 0.06))
    post = min((o for o in bpy.data.objects if o.name.startswith("BR_Post") and not o.hide_render),
               key=lambda o: (o.matrix_world.translation - bow).length)
    pt = post.matrix_world.translation; top = Vector((pt.x, pt.y, pt.z + 0.18))
    g1 = bow.lerp(top, 0.3); g2 = bow.lerp(top, 0.62)
    pts = [bow, Vector((g1.x, g1.y, ground_z(g1.x, g1.y) + 0.02)), Vector((g2.x, g2.y, ground_z(g2.x, g2.y) + 0.02)),
           top + (bow - top).normalized() * 0.09, top]
    cv = bpy.data.curves.new("BR2_Rope", 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = 0.016; cv.bevel_resolution = 4
    cv.use_fill_caps = True; cv.resolution_u = 24
    sp = cv.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp_, P in zip(sp.bezier_points, pts):
        bp_.co = P; bp_.handle_left_type = bp_.handle_right_type = 'AUTO'
    ro = bpy.data.objects.new("BR2_Rope", cv); col.objects.link(ro); cv.materials.append(rm_)
    length = sum((a - b).length for a, b in zip(pts, pts[1:]))
    mp_.inputs["Scale"].default_value = (length * 9.0, 1.0, 1.0)            # ~11 cm per twist repeat along the rope
    for k in range(3):                                              # a few turns lashed round the post
        r_ = bpy.data.objects.new(f"BR2_RopeLash{k}", None); col.objects.link(r_)
        tc_ = bpy.data.curves.new(f"BR2_RopeLash{k}", 'CURVE'); tc_.dimensions = '3D'; tc_.bevel_depth = 0.015; tc_.bevel_resolution = 3
        sp2 = tc_.splines.new('NURBS'); n_ = 12; sp2.points.add(n_ - 1); rad = 0.085
        for j in range(n_):
            a_ = j / (n_ - 1) * 2 * math.pi
            sp2.points[j].co = (pt.x + math.cos(a_) * rad, pt.y + math.sin(a_) * rad, top.z - 0.035 * k + 0.012 * j / n_, 1)
        sp2.use_endpoint_u = True; sp2.order_u = 4
        lo_ = bpy.data.objects.new(f"BR2_RopeLash{k}", tc_); col.objects.link(lo_); tc_.materials.append(rm_)
        bpy.data.objects.remove(r_)
print("broll_v2: pond dressed")


# ------------------------------------------------------------------ the mud-hut village: GPT adobe walls, a painted plank door ajar, a lived-in doorstep
h1, h2, h3 = (bpy.data.objects[n] for n in ("BR_Hut1", "BR_Hut2", "BR_Hut3"))
if os.path.exists(f"{G5}/82_adobe_nrm.png"):
    ad = gpt_mat("BR2_Adobe", f"{G5}/82_adobe", scale=1.33, nstr=1.8, coords="Object", box=True, tint=(0.82, 0.78, 0.68, 1))
    _hs = ad.node_tree.nodes.new("ShaderNodeHueSaturation"); _hs.inputs["Saturation"].default_value = 0.78; _hs.inputs["Hue"].default_value = 0.518
    _bsdf = next(n for n in ad.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); _src = _bsdf.inputs["Base Color"].links[0].from_socket
    ad.node_tree.links.new(_src, _hs.inputs["Color"]); ad.node_tree.links.new(_hs.outputs[0], _bsdf.inputs["Base Color"])
    adin = gpt_mat("BR2_AdobeIn", f"{G5}/82_adobe", scale=1.33, nstr=1.0, coords="Object", box=True, tint=(0.30, 0.27, 0.24, 1), rough_add=0.1)
    for h in (h1, h2, h3):                                         # outer skin: sun-baked brick; inner shell: soot-darkened plaster
        h.data.materials.clear(); h.data.materials.append(ad); h.data.materials.append(adin)
        so = h.modifiers.get("wall")
        if so: so.material_offset = 1; so.material_offset_rim = 0
        # the door: no boolean (the dome is a closed solid: a cut only makes a shallow niche, and EXACT fails on the shell):
        # delete the wall faces in the doorway, then the solidify gives the jambs their thickness
        bmd = bmesh.new(); bmd.from_mesh(h.data); bmd.normal_update()
        kill = [f for f in bmd.faces if f.calc_center_median().x > 0.5 and abs(f.calc_center_median().y) < 0.43
                and 0.0 < f.calc_center_median().z < 1.22 and abs(f.normal.z) < 0.7]
        if kill:
            bmesh.ops.delete(bmd, geom=kill, context='FACES'); bmd.to_mesh(h.data)
        bmd.free()
        if h.modifiers.get("door"):
            h.modifiers.remove(h.modifiers["door"])
for n in ("BR_Pot",):
    if bpy.data.objects.get(n):
        bpy.data.objects[n].hide_render = True; bpy.data.objects[n].hide_viewport = True
H1 = h1.matrix_world.copy(); R1 = 1.8
def hw(x, y, z=0.0, h=h1):
    return h.matrix_world @ Vector((x, y, z))
def hyaw(a, h=h1):
    return h.rotation_euler.z + a
# the door: five planks on two battens, teal paint flaking (same paint as the boat: one village), hinged and left ajar
door = bpy.data.objects.new("BR2_Door", None); col.objects.link(door)
door.location = hw(R1 - 0.17, -0.45, 0.02); door.rotation_euler = (0, 0, hyaw(math.radians(62)))   # swung in: the empty doorway shows
dm = bpy.data.materials.get("BR2_BoatPaint")
for k in range(5):
    me = bpy.data.meshes.new(f"BR2_DoorPlank{k}"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    w_ = 0.172 + rnd.uniform(-0.01, 0.01); h_ = 1.2 + rnd.uniform(-0.04, 0.01)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.035, v.co.y * w_, v.co.z * h_)) + Vector((0, 0.09 + k * 0.178, h_ / 2))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(me.name, me); col.objects.link(o); o.parent = door
    me.uv_layers.new(); 
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co; uv = me.uv_layers[0].data[li]; uv.uv = (co.z * 0.8 + k * 0.37, co.y * 0.8)
    bv = o.modifiers.new("bev", 'BEVEL'); bv.width = 0.006; bv.segments = 2
    if dm: me.materials.append(dm)
for z_ in (0.22, 0.95):
    me = bpy.data.meshes.new("BR2_DoorBatten"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.03, v.co.y * 0.86, v.co.z * 0.09)) + Vector((-0.033, 0.45, z_))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("BR2_DoorBatten", me); col.objects.link(o); o.parent = door
    me.uv_layers.new(); o.modifiers.new("bev", 'BEVEL').width = 0.005
    w_mat = bpy.data.materials.get("BR_Wood")
    if w_mat: me.materials.append(w_mat)
# inside: a sandy floor, a few things left behind, a faint warm bounce so the doorway has depth
me = bpy.data.meshes.new("BR2_HutFloor"); bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=R1 - 0.12)
bm.to_mesh(me); bm.free(); fl = bpy.data.objects.new("BR2_HutFloor", me); col.objects.link(fl)
fl.location = hw(0, 0, 0.012); fl.rotation_euler = (0, 0, h1.rotation_euler.z)
sm = bpy.data.materials.get("BR_Sand")
if sm: me.materials.append(sm)
lt = bpy.data.lights.new("BR2_HutBounce", 'POINT'); lt.energy = 1.5; lt.color = (1.0, 0.72, 0.45); lt.shadow_soft_size = 0.6
lo = bpy.data.objects.new("BR2_HutBounce", lt); col.objects.link(lo); lo.location = hw(0.4, 0.2, 0.9)
place("chinese_stool", hw(-0.3, 0.5), yaw=hyaw(0.4), name="BR2_InStool")
place("pot_enamel_01", hw(0.1, -0.6), yaw=1.0, name="BR2_InPot")
place("Lantern_01", hw(0.2, 0.0), yaw=0.3, z=hw(0, 0, 1.55).z, name="BR2_InLantern")
# the doorstep
place("chinese_stool", hw(R1 + 0.55, 0.75), yaw=hyaw(0.25), name="BR2_Stool")
st = bpy.data.objects["BR2_Stool"]; bpy.context.view_layer.update()
top_z = max((c.matrix_world @ Vector(b)).z for c in st.children for b in c.bound_box)
place("sungka_board", hw(R1 + 0.55, 0.75), yaw=hyaw(0.25), s=PROP_S * 0.8, z=top_z, name="BR2_Sungka")
place("wicker_basket_02", hw(R1 + 0.35, -0.85), yaw=0.7, sink=0.01, name="BR2_DoorBasket")
place("ceramic_pot", hw(R1 + 0.25, 1.15), yaw=0.2, sink=0.02, name="BR2_DoorPot")
place("jug_01", hw(R1 + 0.6, 1.3), yaw=2.0, tilt=(math.radians(88), 0.0), sink=0.02, name="BR2_JugFallen")
place("wooden_bucket_01", hw(R1 + 0.15, -1.25), yaw=0.4, sink=0.01, name="BR2_DoorBucket")
place("rusted_spade_01", hw(R1 + 0.06, -0.62), yaw=hyaw(math.pi / 2), tilt=(0.0, math.radians(-14)), sink=0.02, name="BR2_Spade")
place("vintage_oil_lamp", hw(R1 + 0.1, 0.62), yaw=hyaw(0), z=hw(0, 0, 1.18).z, s=PROP_S * 0.9, name="BR2_DoorLamp")
place("fishermans_hat", hw(R1 + 0.08, -0.62), yaw=hyaw(math.pi / 2), tilt=(math.radians(70), 0.0), z=hw(0, 0, 1.05).z, name="BR2_Hat")
place("dry_branches_medium_01", hw(R1 + 0.4, -1.7), yaw=hyaw(1.2), s=0.5, name="BR2_Branches")
# the neighbours: rust and scrap (the colony ran on salvage), and plain wood
place("old_tyre", hw(1.9, 0.9, h=h2), yaw=0.8, tilt=(math.radians(80), 0.0), sink=0.12, name="BR2_Tyre")
place("metal_jerrycan", hw(1.7, -0.6, h=h2), yaw=hyaw(0.3, h2), name="BR2_Jerrycan")
place("barrel_stove", hw(2.0, -1.4, h=h2), yaw=0.2, name="BR2_Stove")
place("can_rusted", hw(2.4, 0.2, h=h2), yaw=0.2, tilt=(math.radians(90), 0.0), name="BR2_Can")
place("wooden_barrels_01", hw(1.6, 0.8, h=h3), yaw=0.9, name="BR2_Barrels")
place("wooden_crate_02", hw(1.7, -0.7, h=h3), yaw=0.3, tilt=(0.0, math.radians(6)), sink=0.05, name="BR2_Crate")
place("dead_tree_trunk", (hw(0, 0) + hw(0, 0, h=h2)) / 2 + Vector((1.5, -1.0, 0)), yaw=1.1, s=0.45, sink=0.05, name="BR2_DeadTree")
for k in range(10):                                               # stones and bark scraps scattered in the sand
    a_ = rnd.uniform(0, 6.28); r_ = rnd.uniform(2.2, 4.5)
    aid = rnd.choice(("sand_rocks_small_01", "namaqualand_stones_01", "bark_debris_01"))
    place(aid, hw(R1 + 1.4 + math.cos(a_) * r_ * 0.6, math.sin(a_) * r_), yaw=rnd.uniform(0, 6.28), s=0.5, sink=0.02, name=f"BR2_Debris{k}")
e = bpy.data.objects.new("BR2_HutDoorFocus", None); col.objects.link(e); e.location = hw(R1 + 0.3, 0.0, 0.7)
e = bpy.data.objects.new("BR2_HutStoolFocus", None); col.objects.link(e); e.location = hw(R1 + 0.55, 0.75, 0.45)
# cloth: UVs along each strip so the folk pattern shows
def strip_uv(o, sx=1.0, sy=1.0, off=0.0):
    me = o.data
    if not me.uv_layers:
        me.uv_layers.new()
    uv = me.uv_layers[0]
    xs = [v.co.x for v in me.vertices] + [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = ((co.x + co.y) * sx + off, co.z * sy)
for k, o in enumerate([o for o in bpy.data.objects if o.name.startswith("BR_Cloth") and o.type == 'MESH']):
    strip_uv(o, 1.6, 1.6, k * 0.31)
# a line of faded cloth strips across the foreground (prayer-flag style, the village's last decoration), out of focus at first
dd_ = (h1.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized(); ds_ = Vector((-dd_.y, dd_.x, 0)); d0_ = hw(R1, 0, 0)
A = d0_ + dd_ * 2.55 - ds_ * 2.05; B = d0_ + dd_ * 3.0 + ds_ * 0.2          # both sticks just outside the frame
for k_, P in enumerate((A, B)):                                   # two leaning sticks
    me = bpy.data.meshes.new("BR2_FlagStick"); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.022, radius2=0.016, depth=1.45)
    bm.to_mesh(me); bm.free(); st_ = bpy.data.objects.new(f"BR2_FlagStick{k_}", me); col.objects.link(st_)
    st_.location = (P.x, P.y, ground_z(P.x, P.y) + 0.62); st_.rotation_euler = (0.05 * (1 - 2 * k_), 0.08, 0)
    wm = bpy.data.materials.get("BR_Wood")
    if wm: me.materials.append(wm)
ta, tb_ = Vector((A.x, A.y, ground_z(A.x, A.y) + 1.30)), Vector((B.x, B.y, ground_z(B.x, B.y) + 1.30))
cv = bpy.data.curves.new("BR2_FlagRope", 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = 0.006; cv.bevel_resolution = 2
sp = cv.splines.new('BEZIER'); sp.bezier_points.add(1)
for bp_, P in zip(sp.bezier_points, (ta, tb_)):
    bp_.co = P; bp_.handle_left_type = bp_.handle_right_type = 'AUTO'
sp.bezier_points[0].handle_right = ta.lerp(tb_, 0.33) + Vector((0, 0, -0.16)); sp.bezier_points[1].handle_left = ta.lerp(tb_, 0.66) + Vector((0, 0, -0.16))
sp.bezier_points[0].handle_right_type = sp.bezier_points[1].handle_left_type = 'FREE'
ro = bpy.data.objects.new("BR2_FlagRope", cv); col.objects.link(ro)
if bpy.data.materials.get("BR_Wood"): cv.materials.append(bpy.data.materials["BR_Wood"])
cm2 = bpy.data.materials.get("BR2_Cloth")
tex_g = bpy.data.textures.get("BR_ClothNoise")
for k in range(4):
    t_ = (k + 0.6) / 4.3; P = ta.lerp(tb_, t_) + Vector((0, 0, -0.16 * 4 * t_ * (1 - t_) * 0.75 - 0.01))
    me = bpy.data.meshes.new(f"BR2_Flag{k}"); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=3, y_segments=16, size=0.5)
    L_ = 0.30 + rnd.uniform(-0.05, 0.08)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.11, 0.0, -(v.co.y + 0.5) * L_))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(f"BR2_Flag{k}", me); col.objects.link(o)
    o.location = P; o.rotation_euler = (0, 0, math.atan2((tb_ - ta).y, (tb_ - ta).x) + rnd.uniform(-0.15, 0.15))
    strip_uv(o, 1.6, 1.6, k * 0.23)
    o.visible_shadow = False                                      # thin cloth: its sun shadow is faint, not black slots on the door
    if cm2: me.materials.append(cm2)
    w = o.modifiers.new("flutter", 'WAVE'); w.use_normal = True; w.use_x = False; w.use_y = True
    w.height = 0.035; w.width = 0.22; w.speed = 0.3 + 0.05 * k; w.time_offset = -k * 5
    if tex_g:
        dp = o.modifiers.new("gust", 'DISPLACE'); dp.texture = tex_g; dp.strength = 0.05; dp.texture_coords = 'GLOBAL'
    o.modifiers.new("sub", 'SUBSURF').levels = 1
    for poly in me.polygons:
        poly.use_smooth = True
e = bpy.data.objects.new("BR2_HutFlagFocus", None); col.objects.link(e); e.location = ta.lerp(tb_, 0.55) + Vector((0, 0, -0.2))
print("broll_v2: village dressed")


# ================================================================== more real detail (GPT textures 87-99)
def cutout_mat(name, png, rough=0.9):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(png, check_existing=True)
    L(t.outputs["Color"], bs.inputs["Base Color"]); L(t.outputs["Alpha"], bs.inputs["Alpha"])
    bs.inputs["Roughness"].default_value = rough; bs.inputs["Specular IOR Level"].default_value = 0.3
    return m


# -- pond: curled dried lotus leaves on the mud (GPT 95), cupped upward like real dead leaves
LEAF = cutout_mat("BR2_Leaf", f"{G5}/95_leaf.png")
for k in range(7):
    a_ = rnd.uniform(-0.9, 0.9); d_ = rnd.uniform(2.2, 6.0)
    q = CAM0 + Matrix.Rotation(a_ * 0.5, 3, 'Z') @ (vdir * d_) + right * rnd.uniform(-1.4, 1.4)
    me = bpy.data.meshes.new(f"BR2_Leaf{k}"); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=16, y_segments=16, size=0.5)
    uvl = bm.loops.layers.uv.verify(); cr = rnd.uniform(0.25, 0.55)
    for f in bm.faces:
        for l in f.loops:
            l[uvl].uv = (l.vert.co.x + 0.5, l.vert.co.y + 0.5)
    for v in bm.verts:
        rr = math.hypot(v.co.x, v.co.y) * 2
        v.co.z = cr * 0.12 * rr ** 2.2 + 0.01 * noise.noise(v.co * 9)             # edges curl up
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(me.name, me); col.objects.link(o); me.materials.append(LEAF)
    sz = rnd.uniform(0.28, 0.45); o.scale = (sz, sz, sz)
    o.location = (q.x, q.y, ground_z(q.x, q.y) + 0.004); o.rotation_euler = (rnd.uniform(-0.15, 0.15), rnd.uniform(-0.15, 0.15), rnd.uniform(0, 6.28))
    for p_ in me.polygons:
        p_.use_smooth = True
# -- pond: the dead lotus stalks vary in height, some broken, some leaning (no row of identical lamp-shade heads)
for o in bpy.data.collections["BROLL_A1"].objects:
    if o.type == 'CURVE' and o.name.startswith("DU_Lotus") and (o.matrix_world.translation - POND).length < 12:
        rr_ = random.Random(hash(o.name) & 0xffff)
        sc_ = rr_.uniform(0.55, 1.15); o.scale = (sc_, sc_, sc_ * rr_.uniform(0.8, 1.1))
        o.rotation_euler = (rr_.uniform(-0.25, 0.25), rr_.uniform(-0.25, 0.25), o.rotation_euler.z)
for o in bpy.data.collections["BROLL_A1"].objects:
    if o.name.startswith("DU_Lotus") and o.type == 'MESH' and (o.matrix_world.translation - POND).length < 12:
        rr_ = random.Random(hash(o.name) & 0xfff)
        if rr_.random() < 0.35:                                      # broken: the head has fallen off
            o.hide_render = True; o.hide_viewport = True

# -- huts: sand drifts as low wind-built wedges against the wall, rippled sand (GPT 98)
SAND2 = gpt_mat("BR2_SandRipple", f"{G5}/98_sand", scale=1.4, nstr=1.6, coords="Object", tint=(0.74, 0.70, 0.64, 1))
for h in (h1, h2, h3):
    dr = bpy.data.objects.get(h.name + "_Drift")
    if not dr:
        continue
    Rh = 1.8 if h == h1 else (1.5 if h == h2 else 1.3)
    me = bpy.data.meshes.new(h.name + "_Drift2"); bm = bmesh.new(); nu, nv = 36, 12; a0_, a1_ = math.radians(-150), math.radians(-60)
    vs = []
    for i in range(nu + 1):
        a = a0_ + (a1_ - a0_) * i / nu; along = math.sin(math.pi * i / nu)
        row = []
        for j in range(nv + 1):
            d = 0.9 * along * j / nv                                         # distance out from the wall
            hgt = (0.32 * along ** 0.8) * (1 - j / nv) ** 1.6 + 0.012 * noise.noise(Vector((a * 3, d * 4, 0)))
            row.append(bm.verts.new(((Rh - 0.05 + d) * math.cos(a), (Rh - 0.05 + d) * math.sin(a), hgt - 0.02)))
        vs.append(row)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    bm.to_mesh(me); bm.free(); dr.data = me
    dr.parent = h; dr.matrix_parent_inverse.identity(); dr.location = (0, 0, 0); dr.rotation_euler = (0, 0, 0); dr.scale = (1, 1, 1)
    dr.data.materials.clear(); dr.data.materials.append(SAND2)
    for p_ in me.polygons:
        p_.use_smooth = True
# -- hut 1 door: the GPT door (blue paint, iron straps, carved lotus) mapped across the planks
DOOR = gpt_mat("BR2_DoorFront", f"{G5}/90_door", scale=1.0, nstr=1.4)
for o in [o for o in col.objects if o.name.startswith("BR2_DoorPlank")]:
    me = o.data; me.materials.clear(); me.materials.append(DOOR)
    uvl = me.uv_layers[0]
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (co.y / 0.9, co.z / 1.2)
# -- wall decals that follow the lumpy wall (shrinkwrapped patches): the folk mural left of the door, the old launch poster right
def wall_patch(name, h, ang0, ang1, z0, z1, mat, lift_corner=0.0, fade=0.12):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); nu, nv = 24, 16; Rr = 1.8 + 0.12
    vs = [[bm.verts.new((Rr * math.cos(ang0 + (ang1 - ang0) * i / nu), Rr * math.sin(ang0 + (ang1 - ang0) * i / nu), z0 + (z1 - z0) * j / nv))
           for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops:
            co = l.vert.co; a = math.atan2(co.y, co.x)
            l[uvl].uv = ((ang1 - a) / (ang1 - ang0), (co.z - z0) / (z1 - z0))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); col.objects.link(o)
    o.matrix_world = h.matrix_world.copy(); me.materials.append(mat)
    sw = o.modifiers.new("onwall", 'SHRINKWRAP'); sw.target = h; sw.wrap_method = 'NEAREST_SURFACEPOINT'; sw.offset = 0.004
    if lift_corner:
        vg = o.vertex_groups.new(name="corner")
        for v in me.vertices:
            a = math.atan2(v.co.y, v.co.x); u_ = (ang1 - a) / (ang1 - ang0); w_ = (v.co.z - z0) / (z1 - z0)
            wgt = max(0.0, (u_ - 0.7) / 0.3) * max(0.0, (w_ - 0.7) / 0.3)
            if wgt > 0: vg.add([v.index], wgt, 'REPLACE')
        dp = o.modifiers.new("curl", 'DISPLACE'); dp.vertex_group = "corner"; dp.strength = lift_corner; dp.direction = 'NORMAL'; dp.mid_level = 0.0
    for p_ in me.polygons:
        p_.use_smooth = True
    return o


def decal_mat(name, png, fade=0.1, rough=0.85):
    m = gpt_mat(name, png[:-4], scale=1.0, nstr=0.8, rough_add=0.05)
    nt = m.node_tree; N, L = nt.nodes, nt.links.new; bs = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = next(n for n in N if n.type == 'TEX_COORD'); sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["UV"], sep.inputs[0])
    def edge(sock):
        a = N.new("ShaderNodeMapRange"); a.interpolation_type = 'SMOOTHSTEP'; L(sock, a.inputs["Value"])
        a.inputs["From Min"].default_value = 0.0; a.inputs["From Max"].default_value = fade
        b = N.new("ShaderNodeMapRange"); b.interpolation_type = 'SMOOTHSTEP'; L(sock, b.inputs["Value"])
        b.inputs["From Min"].default_value = 1.0; b.inputs["From Max"].default_value = 1.0 - fade
        mm = N.new("ShaderNodeMath"); mm.operation = 'MULTIPLY'; L(a.outputs[0], mm.inputs[0]); L(b.outputs[0], mm.inputs[1]); return mm
    ex, ey = edge(sep.outputs[0]), edge(sep.outputs[1])
    al = N.new("ShaderNodeMath"); al.operation = 'MULTIPLY'; L(ex.outputs[0], al.inputs[0]); L(ey.outputs[0], al.inputs[1])
    L(al.outputs[0], bs.inputs["Alpha"])
    return m


MURAL = decal_mat("BR2_Mural", f"{G5}/93_mural.png", fade=0.14)
POSTER = decal_mat("BR2_Poster", f"{G5}/94_poster.png", fade=0.015)
wall_patch("BR2_MuralPatch", h1, math.radians(-46), math.radians(-17), 0.30, 1.05, MURAL)
wall_patch("BR2_PosterPatch", h1, math.radians(21), math.radians(33), 0.55, 1.12, POSTER, lift_corner=0.035)
# -- foreground flags: half of them the indigo / madder lotus print (GPT 92)
LC = gpt_mat("BR2_LotusCloth", f"{G5}/92_lotuscloth", scale=1.6, nstr=0.6, rough_add=0.15)
for k, o in enumerate(sorted([o for o in col.objects if o.name.startswith("BR2_Flag") and o.type == 'MESH'], key=lambda o: o.name)):
    if k % 2 == 1:
        o.data.materials.clear(); o.data.materials.append(LC)
# -- a lean-to by the door: a rusted corrugated sheet (GPT 91) on two poles, a patched canvas (GPT 99) hanging off its edge
RUST = gpt_mat("BR2_Rust", f"{G5}/91_rust", scale=1.0, nstr=1.5)
CANVAS = gpt_mat("BR2_Canvas", f"{G5}/99_canvas", scale=1.2, nstr=0.8, rough_add=0.1)
a0, a1 = math.radians(24), math.radians(52)                         # along the wall, right of the door
me = bpy.data.meshes.new("BR2_LeanSheet"); bm = bmesh.new(); nu, nv = 40, 10
vs = []
for i in range(nu + 1):
    row = []
    for j in range(nv + 1):
        a = a0 + (a1 - a0) * i / nu; out_ = 0.08 + 0.95 * j / nv
        rr = 1.8 + out_; z = 1.52 - 0.34 * j / nv + 0.018 * math.sin(i / nu * 2 * math.pi * 9)      # corrugation
        row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
    vs.append(row)
for i in range(nu):
    for j in range(nv):
        bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
uvl = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        co = l.vert.co; l[uvl].uv = (math.atan2(co.y, co.x) * 1.9, (math.hypot(co.x, co.y) - 1.8))
bm.to_mesh(me); bm.free(); ls_ = bpy.data.objects.new("BR2_LeanSheet", me); col.objects.link(ls_)
ls_.matrix_world = h1.matrix_world.copy(); me.materials.append(RUST); ls_.modifiers.new("thick", 'SOLIDIFY').thickness = 0.006
for p_ in me.polygons:
    p_.use_smooth = True
for k, a in enumerate((a0 + 0.02, a1 - 0.02)):                     # the two poles under the outer edge
    P = h1.matrix_world @ Vector(((1.8 + 1.0) * math.cos(a), (1.8 + 1.0) * math.sin(a), 0))
    me = bpy.data.meshes.new("BR2_LeanPole"); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.03, radius2=0.025, depth=1.2)
    bm.to_mesh(me); bm.free(); po = bpy.data.objects.new(f"BR2_LeanPole{k}", me); col.objects.link(po)
    po.location = (P.x, P.y, ground_z(P.x, P.y) + 0.58); po.rotation_euler = (rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), 0)
    if bpy.data.materials.get("BR_Wood"): me.materials.append(bpy.data.materials["BR_Wood"])
me = bpy.data.meshes.new("BR2_LeanCanvas"); bm = bmesh.new(); nu, nv = 18, 14                  # canvas hanging from the outer edge
vs = []
for i in range(nu + 1):
    row = []
    for j in range(nv + 1):
        a = a1 - 0.03 - (a1 - a0) * 0.45 * i / nu; rr = 1.8 + 1.02 + 0.03 * math.sin(i * 0.9 + j * 0.4)
        z = 1.17 - 0.75 * j / nv
        row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
    vs.append(row)
for i in range(nu):
    for j in range(nv):
        bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
uvl = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        co = l.vert.co; l[uvl].uv = (math.atan2(co.y, co.x) * 2.8, co.z * 1.3)
bm.to_mesh(me); bm.free(); lc_ = bpy.data.objects.new("BR2_LeanCanvas", me); col.objects.link(lc_)
lc_.matrix_world = h1.matrix_world.copy(); me.materials.append(CANVAS)
w = lc_.modifiers.new("flutter", 'WAVE'); w.use_normal = True; w.height = 0.02; w.width = 0.35; w.speed = 0.2
for p_ in me.polygons:
    p_.use_smooth = True
print("broll_v2: batch 6 dressing")