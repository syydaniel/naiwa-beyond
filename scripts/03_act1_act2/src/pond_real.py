"""The stranded boat and the broken pier in real materials. Prologue P2 / Act 1 pond.
- pier: the Poly Haven photoscanned modular_wooden_pier replaces the procedural posts and planks (BR_Post*, BR_Plank*),
  laid along their line, tilted a little, its posts sunk into the dried mud
- boat: a clinker-built rowboat (lofted hull with sheer and rocker, 5 overlapping strakes a side, transom, two thwarts,
  gunwale rails, inner frames) in the scanned distressed_painted_planks (faded grey-green paint, rust-orange chips), wood
  parts in brown_planks_08; it replaces the box-like BR_Boat, in the same place and lean. Re-runnable."""
import bpy, bmesh, math, glob, os
from mathutils import Vector, Matrix, Euler
R_ = "~/Movies/NAIWA_BEYOND"; PH = f"{R_}/assets/ph_models"; T = f"{R_}/assets/ph_tex"
exec(open(f"{R_}/src/ph_real_materials.py").read().split("BARK = ph_mat")[0])     # ph_nodes / ph_mat helpers only
col = bpy.data.collections["BROLL_A1_V2"]
bpy.context.window.scene = bpy.data.scenes["Prologue"]; bpy.context.scene.frame_set(300)
for o in [o for o in col.objects if o.name.startswith(("BR4_", "BR4"))]: bpy.data.objects.remove(o, do_unlink=True)
dg = bpy.context.evaluated_depsgraph_get()
def ground_z(x, y):
    best = None
    for n in ("BR_PondBed", "PRO_Bed", "DU_Ground"):
        o = bpy.data.objects.get(n)
        if not o: continue
        inv = o.matrix_world.inverted(); p = inv @ Vector((x, y, 50.0)); d = (inv.to_3x3() @ Vector((0, 0, -1))).normalized()
        try: ok, loc, nrm, idx = o.ray_cast(p, d)
        except Exception: continue
        if ok:
            z = (o.matrix_world @ loc).z; best = z if best is None else max(best, z)
    return best if best is not None else 0.0
# ---------------- pier
old = [o for o in bpy.data.objects if o.name.startswith(("BR_Post", "BR_Plank")) and o.type == 'MESH']
pts = [o.matrix_world.translation for o in old if o.name.startswith("BR_Post")]
cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts)
sxx = sum((p.x - cx) ** 2 for p in pts); syy = sum((p.y - cy) ** 2 for p in pts); sxy = sum((p.x - cx) * (p.y - cy) for p in pts)
ang = 0.5 * math.atan2(2 * sxy, sxx - syy)                              # principal direction of the procedural posts
L_old = max(abs((p.x - cx) * math.cos(ang) + (p.y - cy) * math.sin(ang)) for p in pts) * 2 + 1.0
LIB = bpy.data.collections.get("PH_LIB")
have = [o for o in LIB.objects if o.get("ph_id") == "modular_wooden_pier"]
if not have:
    bl = glob.glob(f"{PH}/modular_wooden_pier/*.blend")[0]
    with bpy.data.libraries.load(bl, link=False) as (src, dst): dst.objects = list(src.objects)
    for o in dst.objects:
        if o is None or o.type != 'MESH': continue
        o.parent = None; LIB.objects.link(o); o["ph_id"] = "modular_wooden_pier"; have.append(o)
    for im in bpy.data.images:
        if im.filepath.startswith("//textures/") and not os.path.exists(bpy.path.abspath(im.filepath)):
            im.filepath = f"{PH}/modular_wooden_pier/{im.filepath[2:]}"
bpy.context.view_layer.update()
bb = [o.matrix_world @ Vector(c) for o in have for c in o.bound_box]
lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb))); hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
ext = hi - lo; long_x = ext.x >= ext.y
s = 1.0                                                                   # real scale (Poly Haven scans are true size)
root = bpy.data.objects.new("BR4_Pier", None); col.objects.link(root)
for o in have:
    c = o.copy(); col.objects.link(c); c.parent = root; c.matrix_parent_inverse = Matrix.Identity(4)
    c.matrix_basis = Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)) @ o.matrix_world
deck = ext.z
gz = ground_z(cx, cy)
root.location = (cx, cy, gz - 0.15)                                      # posts sunk into the mud; the deck stands where the water was
root.rotation_euler = Euler((math.radians(1.8), math.radians(-2.5), ang + (0 if long_x else -math.pi / 2)))
root.scale = (s, s, s)
for o in old: o.hide_render = True; o.hide_viewport = True
# ---------------- boat
B_OLD = bpy.data.objects["BR_Boat"]
L, B, D = 3.3, 1.1, 0.44
PAINT = ph_mat("PH_BoatPaint", "distressed_painted_planks", 1.2, tint=(0.92, 1.0, 1.0, 1), nstr=1.1, bump=0.3)
PAINT.node_tree.nodes["Mapping"].inputs["Rotation"].default_value = (0.0, math.radians(90), 0.0)   # seams along the strakes
WOOD = bpy.data.materials.get("PH_Planks") or ph_mat("PH_Planks", "brown_planks_08", 1.4, nstr=1.0, bump=0.2)
def half_beam(u): return (B / 2) * max(0.0, 1 - ((u - 0.56) / 0.56) ** 2) ** 0.55 + (0.17 if u < 0.06 else 0.0) * (1 - u / 0.06)
def sheer(u): return D + 0.13 * (2 * u - 1) ** 2 + 0.05 * u
def rocker(u): return 0.05 * (2 * u - 1) ** 2
def sec(u, s_):
    """hull surface point at length fraction u (0 transom, 1 stem) and girth fraction s (0 keel, 1 gunwale), one side"""
    b = half_beam(u); zk, zg = rocker(u), sheer(u)
    y = b * math.sin(s_ * math.pi / 2) ** 0.7; z = zk + (zg - zk) * (1 - math.cos(s_ * math.pi / 2)) ** 0.85
    return Vector(((u - 0.5) * L, y, z))
NU, STRAKES, LAP = 40, 5, 0.035
parts = []
for side in (1, -1):
    for k in range(STRAKES):
        s0, s1 = k / STRAKES, min(1.0, (k + 1) / STRAKES + LAP)
        bm = bmesh.new(); vs = []
        for i in range(NU + 1):
            u = i / NU
            a = sec(u, s0); b_ = sec(u, s1)
            out = Vector((0, side * 0.012 * k / STRAKES, 0))          # each strake sits a little proud of the one below (clinker)
            a.y *= side; b_.y *= side
            vs.append((bm.verts.new(a + out), bm.verts.new(b_ + out * 1.6)))
        for i in range(NU):
            (a0, b0), (a1, b1) = vs[i], vs[i + 1]
            bm.faces.new((a0, a1, b1, b0) if side > 0 else (a0, b0, b1, a1))
        me = bpy.data.meshes.new(f"BR4_Strake{side}{k}"); bm.to_mesh(me); bm.free(); me.materials.append(PAINT)
        o = bpy.data.objects.new(me.name, me); col.objects.link(o); sol = o.modifiers.new("t", 'SOLIDIFY'); sol.thickness = 0.016
        for p in me.polygons: p.use_smooth = True
        parts.append(o)
def board(name, verts_quad, th, mat):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new(v) for v in verts_quad]); bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); col.objects.link(o); sol = o.modifiers.new("t", 'SOLIDIFY'); sol.thickness = th; parts.append(o); return o
u0 = 0.0
t_ = [sec(u0, s_) for s_ in (0.0, 0.5, 1.0)]
board("BR4_Transom", [Vector((-L / 2, -half_beam(0) * 0.98, rocker(0) + 0.02)), Vector((-L / 2, half_beam(0) * 0.98, rocker(0) + 0.02)),
                      Vector((-L / 2, half_beam(0) * 1.0, sheer(0))), Vector((-L / 2, -half_beam(0) * 1.0, sheer(0)))], 0.03, PAINT)
for uu in (0.33, 0.62):
    w = half_beam(uu) * 0.93; z = sheer(uu) - 0.13; x = (uu - 0.5) * L
    board(f"BR4_Thwart{uu}", [Vector((x - 0.11, -w, z)), Vector((x + 0.11, -w, z)), Vector((x + 0.11, w, z)), Vector((x - 0.11, w, z))], 0.025, WOOD)
for uu in (0.15, 0.3, 0.45, 0.6, 0.75, 0.88):                         # inner frames (ribs)
    pts_ = [sec(uu, s_ / 10) for s_ in range(11)]
    for side in (1, -1):
        cv = bpy.data.curves.new(f"BR4_Rib{uu}{side}", 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = 0.014; cv.bevel_resolution = 1
        sp = cv.splines.new('POLY'); sp.points.add(len(pts_) - 1)
        for i, p in enumerate(pts_): sp.points[i].co = (p.x, side * (p.y - 0.02), p.z + 0.01, 1)
        cv.materials.append(WOOD); o = bpy.data.objects.new(cv.name, cv); col.objects.link(o); parts.append(o)
for side in (1, -1):                                                   # gunwale rails
    cv = bpy.data.curves.new(f"BR4_Gunwale{side}", 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = 0.022; cv.bevel_resolution = 2
    sp = cv.splines.new('POLY'); sp.points.add(NU)
    for i in range(NU + 1):
        p = sec(i / NU, 1.0); sp.points[i].co = (p.x, side * p.y, p.z + 0.01, 1)
    cv.materials.append(WOOD); o = bpy.data.objects.new(cv.name, cv); col.objects.link(o); parts.append(o)
broot = bpy.data.objects.new("BR4_Boat", None); col.objects.link(broot)
for o in parts: o.parent = broot
broot.matrix_world = B_OLD.matrix_world.copy(); broot.scale = (1, 1, 1)
broot.location.z = ground_z(broot.location.x, broot.location.y) - 0.05
for o in [B_OLD] + [o for o in bpy.data.objects if o.name.startswith("BR_Thwart")]:
    o.hide_render = True; o.hide_viewport = True
print("pier: scale", round(s, 2), "len", round(L_old, 1), "| boat: clinker hull,", len(parts), "parts")
