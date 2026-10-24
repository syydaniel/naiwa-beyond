"""Sacred lotus (Nelumbo nucifera) for 彼岸谷, built from real morphology (infoflora / PROSEA / UF-IFAS):
  leaves peltate (stalk at the centre), 10-60 cm, a shallow bowl with a wavy entire margin, ~20 radial veins forking
  toward the rim, waxy (water beads), fresh EARTH green (the only Earth-green plant in the valley); first leaves float
  flat on the water ("coin leaves"), later leaves emerge rolled like a scroll (both halves rolled inward to the
  midrib) and unroll 0.3-1.5 m above the water on prickly petioles;
  flower 15-25 cm, ~20 concave boat-shaped petals in 3 whorls, white at the base flushing pink to the tips, a ring of
  yellow stamens with white tips, an obconical receptacle with a flat top and ~18 carpel pits (2-4 cm, green-yellow);
  bud ovoid and pointed; it opens over three mornings; the seed head grows to 6-11 cm and turns brown.
Objects (collection BAY_LOTUS_SRC, hidden): BAY_LotusLeaf_{coin,stand_a,stand_b}, BAY_LotusLeafRoll (shape key "unroll"),
BAY_LotusFlower (shape key "open": bud -> fully open), BAY_LotusPod, BAY_LotusStalk (unit petiole, scaled per instance).
Materials: BAY_LotusLeafMat, BAY_LotusPetalMat (SSS, translucent), BAY_LotusStamenMat, BAY_LotusPodMat.
Re-runnable; NOSAVE for tests."""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix
R = "~/Movies/NAIWA_BEYOND"
C = bpy.data.collections.get("BAY_LOTUS_SRC") or bpy.data.collections.new("BAY_LOTUS_SRC")
sc = bpy.data.scenes["BAY"]
if C.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(C)
C.hide_render = True; C.hide_viewport = True
for o in list(C.objects):
    me = o.data; bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)
rnd = random.Random(17)


def mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt.nodes, nt.links.new


# ---------------------------------------------------------------- materials
ml, N, L = mat("BAY_LotusLeafMat")
uv = N.new("ShaderNodeUVMap"); sp = N.new("ShaderNodeSeparateXYZ"); L(uv.outputs[0], sp.inputs[0])       # u = radius 0..1, v = angle 0..1
vein = N.new("ShaderNodeTexWave"); vein.wave_type = 'BANDS'; vein.bands_direction = 'Y'; vein.inputs["Scale"].default_value = 10.0
vein.inputs["Distortion"].default_value = 0.4; L(uv.outputs[0], vein.inputs["Vector"])
vm = N.new("ShaderNodeMapRange"); L(vein.outputs["Fac"], vm.inputs["Value"]); vm.inputs["From Min"].default_value = 0.93; vm.inputs["From Max"].default_value = 1.0
cr = N.new("ShaderNodeValToRGB"); L(sp.outputs["X"], cr.inputs[0]); e = cr.color_ramp.elements
e[0].position = 0.0; e[0].color = (0.30, 0.42, 0.10, 1); e[1].position = 1.0; e[1].color = (0.10, 0.30, 0.08, 1)
x = e.new(0.12); x.color = (0.22, 0.40, 0.09, 1)
mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; L(vm.outputs["Result"], mx.inputs[0]); L(cr.outputs["Color"], mx.inputs[6])
mx.inputs[7].default_value = (0.42, 0.55, 0.20, 1)
mott = N.new("ShaderNodeTexNoise"); mott.inputs["Scale"].default_value = 9.0; mott.inputs["Detail"].default_value = 6; L(uv.outputs[0], mott.inputs["Vector"])
mm = N.new("ShaderNodeMix"); mm.data_type = 'RGBA'; mm.blend_type = 'OVERLAY'; mm.inputs[0].default_value = 0.25
L(mx.outputs[2], mm.inputs[6]); L(mott.outputs["Color"], mm.inputs[7])
bs = N.new("ShaderNodeBsdfPrincipled"); L(mm.outputs[2], bs.inputs["Base Color"])
bs.inputs["Roughness"].default_value = 0.42; bs.inputs["Specular IOR Level"].default_value = 0.35
bs.inputs["Coat Weight"].default_value = 0.35; bs.inputs["Coat Roughness"].default_value = 0.55       # the waxy bloom (sheen-like)
bs.inputs["Sheen Weight"].default_value = 0.12; bs.inputs["Sheen Tint"].default_value = (0.75, 0.85, 0.9, 1)
bmp = N.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = 0.25; bmp.inputs["Distance"].default_value = 0.002
L(vm.outputs["Result"], bmp.inputs["Height"]); L(bmp.outputs[0], bs.inputs["Normal"])
tr = N.new("ShaderNodeBsdfTranslucent"); L(mm.outputs[2], tr.inputs["Color"])
ms = N.new("ShaderNodeMixShader"); ms.inputs[0].default_value = 0.22; L(bs.outputs[0], ms.inputs[1]); L(tr.outputs[0], ms.inputs[2])
out = N.new("ShaderNodeOutputMaterial"); L(ms.outputs[0], out.inputs["Surface"])

mk, N, L = mat("BAY_LotusStalkMat")                                       # petiole: green, fine prickles (bump)
nz = N.new("ShaderNodeTexVoronoi"); nz.inputs["Scale"].default_value = 260.0
pk = N.new("ShaderNodeMapRange"); L(nz.outputs["Distance"], pk.inputs["Value"]); pk.inputs["From Min"].default_value = 0.12; pk.inputs["From Max"].default_value = 0.0
gc = N.new("ShaderNodeTexNoise"); gc.inputs["Scale"].default_value = 30.0
cm = N.new("ShaderNodeMix"); cm.data_type = 'RGBA'; L(gc.outputs["Fac"], cm.inputs[0]); cm.inputs[6].default_value = (0.16, 0.32, 0.08, 1); cm.inputs[7].default_value = (0.24, 0.36, 0.10, 1)
bs = N.new("ShaderNodeBsdfPrincipled"); L(cm.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.4
bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.0008; L(pk.outputs["Result"], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
out = N.new("ShaderNodeOutputMaterial"); L(bs.outputs[0], out.inputs["Surface"])

mp, N, L = mat("BAY_LotusPetalMat")
uv = N.new("ShaderNodeUVMap"); sp = N.new("ShaderNodeSeparateXYZ"); L(uv.outputs[0], sp.inputs[0])        # v = base 0 .. tip 1
cr = N.new("ShaderNodeValToRGB"); L(sp.outputs["Y"], cr.inputs[0]); e = cr.color_ramp.elements
e[0].position = 0.0; e[0].color = (0.92, 0.88, 0.80, 1); e[1].position = 1.0; e[1].color = (0.86, 0.22, 0.42, 1)
x = e.new(0.45); x.color = (0.97, 0.80, 0.84, 1); x = e.new(0.8); x.color = (0.93, 0.48, 0.62, 1)
vein = N.new("ShaderNodeTexWave"); vein.wave_type = 'BANDS'; vein.bands_direction = 'X'; vein.inputs["Scale"].default_value = 14.0
vein.inputs["Distortion"].default_value = 1.2; L(uv.outputs[0], vein.inputs["Vector"])
vm = N.new("ShaderNodeMapRange"); L(vein.outputs["Fac"], vm.inputs["Value"]); vm.inputs["From Min"].default_value = 0.85; vm.inputs["From Max"].default_value = 1.0
vk = N.new("ShaderNodeMath"); vk.operation = 'MULTIPLY'; L(vm.outputs["Result"], vk.inputs[0]); L(sp.outputs["Y"], vk.inputs[1])
mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; L(vk.outputs[0], mx.inputs[0]); L(cr.outputs["Color"], mx.inputs[6])
mx.inputs[7].default_value = (0.85, 0.45, 0.55, 1)
bs = N.new("ShaderNodeBsdfPrincipled"); L(mx.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.45
bs.inputs["Subsurface Weight"].default_value = 0.45; bs.inputs["Subsurface Radius"].default_value = (0.012, 0.004, 0.004)
bs.inputs["Subsurface Scale"].default_value = 0.6; bs.inputs["Sheen Weight"].default_value = 0.3
tr = N.new("ShaderNodeBsdfTranslucent"); L(mx.outputs[2], tr.inputs["Color"])
ms = N.new("ShaderNodeMixShader"); ms.inputs[0].default_value = 0.3; L(bs.outputs[0], ms.inputs[1]); L(tr.outputs[0], ms.inputs[2])
# night: a faint glow from the heart of the flower (story E4), scene property bay_flowerglow (0..1)
ga = N.new("ShaderNodeAttribute"); ga.attribute_type = 'VIEW_LAYER'; ga.attribute_name = "bay_flowerglow"
inv = N.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L(sp.outputs["Y"], inv.inputs[1])
gp = N.new("ShaderNodeMath"); gp.operation = 'MULTIPLY'; L(inv.outputs[0], gp.inputs[0]); L(ga.outputs["Fac"], gp.inputs[1])
gs = N.new("ShaderNodeMath"); gs.operation = 'MULTIPLY'; L(gp.outputs[0], gs.inputs[0]); gs.inputs[1].default_value = 1.2
em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.72, 0.62, 1); L(gs.outputs[0], em.inputs["Strength"])
ad = N.new("ShaderNodeAddShader"); L(ms.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
out = N.new("ShaderNodeOutputMaterial"); L(ad.outputs[0], out.inputs["Surface"])

mst, N, L = mat("BAY_LotusStamenMat")
uv = N.new("ShaderNodeUVMap"); sp = N.new("ShaderNodeSeparateXYZ"); L(uv.outputs[0], sp.inputs[0])
cr = N.new("ShaderNodeValToRGB"); L(sp.outputs["Y"], cr.inputs[0]); e = cr.color_ramp.elements
e[0].position = 0.0; e[0].color = (0.95, 0.75, 0.15, 1); e[1].position = 1.0; e[1].color = (0.97, 0.95, 0.88, 1)
x = e.new(0.82); x.color = (0.98, 0.82, 0.25, 1)
bs = N.new("ShaderNodeBsdfPrincipled"); L(cr.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.5
bs.inputs["Subsurface Weight"].default_value = 0.3; bs.inputs["Subsurface Radius"].default_value = (0.004, 0.003, 0.001)
out = N.new("ShaderNodeOutputMaterial"); L(bs.outputs[0], out.inputs["Surface"])

mpod, N, L = mat("BAY_LotusPodMat")
oi = N.new("ShaderNodeObjectInfo")                                     # object colour R: 0 fresh green-yellow .. 1 ripe brown
cr = N.new("ShaderNodeValToRGB"); sp = N.new("ShaderNodeSeparateColor"); L(oi.outputs["Color"], sp.inputs[0]); L(sp.outputs["Red"], cr.inputs[0])
e = cr.color_ramp.elements; e[0].color = (0.55, 0.65, 0.18, 1); e[1].color = (0.22, 0.13, 0.07, 1)
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60.0
mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs[0].default_value = 0.3
L(cr.outputs["Color"], mx.inputs[6]); L(nz.outputs["Color"], mx.inputs[7])
bs = N.new("ShaderNodeBsdfPrincipled"); L(mx.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.6
out = N.new("ShaderNodeOutputMaterial"); L(bs.outputs[0], out.inputs["Surface"])


# ---------------------------------------------------------------- geometry helpers
def finish(bm, name, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me); C.objects.link(o)
    return o


def leaf_pts(radius, cup, wave_n, wave_a, roll=0.0, rings=24, segs=96, seed=0):
    """peltate leaf: polar grid (r, theta), centre depressed (bowl), wavy rim; roll 1 = scroll (both halves rolled
    inward to the midrib along the x axis), 0 = open. Returns [[Vector]] rings x segs (ring 0 = centre)."""
    rr = random.Random(seed); ph = [rr.uniform(0, 6.28) for _ in range(3)]
    pts = []
    for i in range(rings + 1):
        t = i / rings; r = radius * t
        row = []
        for j in range(segs):
            th = 2 * math.pi * j / segs
            wav = wave_a * radius * (t ** 3) * (math.sin(wave_n * th + ph[0]) * 0.7 + 0.3 * math.sin((wave_n + 3) * th + ph[1]))
            z = cup * radius * (t ** 1.6) + wav                                    # bowl: rim higher than the centre
            x, y = r * math.cos(th), r * math.sin(th)
            if roll > 0:                                                          # roll each half around a line parallel to x
                side = 1 if y >= 0 else -1; d = abs(y)
                rad = max(radius * 0.06, radius * (1.0 - roll) * 1.4 + 0.02)      # roll radius shrinks as roll -> 1
                ang = d / rad
                if ang > 0:
                    y = side * rad * math.sin(min(ang, 2.6 * math.pi))
                    z = z * (1 - roll) + rad * (1 - math.cos(min(ang, 2.6 * math.pi)))
            row.append(Vector((x, y, z)))
        pts.append(row)
    return pts


def leaf_mesh(name, pts_list, keys=()):
    """pts_list[0] = basis; extra point sets become shape keys (same topology)"""
    pts = pts_list[0]; rings = len(pts) - 1; segs = len(pts[0])
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    centre = bm.verts.new(pts[0][0]); grid = [[centre] * segs]
    for i in range(1, rings + 1):
        grid.append([bm.verts.new(pts[i][j]) for j in range(segs)])
    for j in range(segs):
        j2 = (j + 1) % segs
        f = bm.faces.new((centre, grid[1][j], grid[1][j2]))
        for lp, (u, v) in zip(f.loops, ((0, j / segs), (1 / rings, j / segs), (1 / rings, (j + 1) / segs))):
            lp[uvl].uv = (u, v)
    for i in range(1, rings):
        for j in range(segs):
            j2 = (j + 1) % segs
            f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j2], grid[i][j2]))
            for lp, (u, v) in zip(f.loops, ((i / rings, j / segs), ((i + 1) / rings, j / segs), ((i + 1) / rings, (j + 1) / segs), (i / rings, (j + 1) / segs))):
                lp[uvl].uv = (u, v)
    o = finish(bm, name, [ml])
    sd = o.modifiers.new("thickness", 'SOLIDIFY'); sd.thickness = 0.0012; sd.offset = -1.0
    if len(pts_list) > 1:
        o.shape_key_add(name="Basis")
        for kn, kp in zip(keys, pts_list[1:]):
            sk = o.shape_key_add(name=kn, from_mix=False)
            flat = [kp[0][0]] + [kp[i][j] for i in range(1, rings + 1) for j in range(segs)]
            for k, v in enumerate(flat):
                sk.data[k].co = v
    return o


leaf_mesh("BAY_LotusLeaf_coin", [leaf_pts(0.11, 0.02, 7, 0.01, seed=1)])
leaf_mesh("BAY_LotusLeaf_stand_a", [leaf_pts(0.26, 0.22, 9, 0.05, seed=2)])
leaf_mesh("BAY_LotusLeaf_stand_b", [leaf_pts(0.34, 0.28, 11, 0.06, seed=3)])
leaf_mesh("BAY_LotusLeafRoll", [leaf_pts(0.22, 0.18, 9, 0.04, roll=1.0, seed=4), leaf_pts(0.22, 0.18, 9, 0.04, roll=0.0, seed=4)], keys=("unroll",))


# ---------------------------------------------------------------- petiole / flower stalk (unit length 1 m, scaled per instance)
def stalk(name, r0, r1, bend):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); K = 10; M = 24; prev = None
    for i in range(M + 1):
        t = i / M; r = r0 + (r1 - r0) * t; off = bend * (t ** 2)
        ring = [bm.verts.new((off + r * math.cos(2 * math.pi * k / K), r * math.sin(2 * math.pi * k / K), t)) for k in range(K)]
        if prev:
            for k in range(K):
                f = bm.faces.new((prev[k], prev[(k + 1) % K], ring[(k + 1) % K], ring[k]))
                for lp in f.loops:
                    lp[uvl].uv = (k / K, t)
        prev = ring
    return finish(bm, name, [mk])


stalk("BAY_LotusStalk", 0.009, 0.007, 0.06)


# ---------------------------------------------------------------- flower with an opening shape key
def petal(bm, uvl, length, width, cup, base_r, yaw, tilt, z0):
    """a concave obovate shell: rows along the petal (0 base .. 1 tip), columns across; rotated to yaw, tilted out"""
    rows, cols = 16, 10; vs = []
    Rz = Matrix.Rotation(yaw, 3, 'Z'); Rx = Matrix.Rotation(tilt, 3, 'Y')
    for i in range(rows + 1):
        t = i / rows
        w = width * (0.22 + 0.78 * math.sin(math.pi * 0.5 * min(t / 0.65, 1.0)) ** 0.8)      # narrow claw -> widest at 65 %
        if t > 0.65:
            w *= math.sqrt(max(0.0, 1.0 - ((t - 0.65) / 0.35) ** 2.2))                 # rounded shoulders
        row = []
        for j in range(cols + 1):
            s = j / cols * 2 - 1
            x = s * w * 0.5
            y = -cup * width * (1 - s * s) * (0.5 + 0.5 * t) - 0.03 * length * t * t   # concave (boat-shaped), tip leans in
            z = t * length - 0.10 * length * (t ** 3) + (0.012 * length if t > 0.97 and abs(s) < 0.2 else 0.0)
            p = Rz @ (Rx @ Vector((x, y + 0.0, z))) + Rz @ Vector((0, base_r, 0)) + Vector((0, 0, z0))
            row.append(p)
        vs.append(row)
    return vs


def flower_geom(open_amt, seed=5):
    """returns lists of point-rows for all petals at an opening amount (0 bud .. 1 open), + stamen tips"""
    rr = random.Random(seed); out = []
    whorls = [(6, 0.105, 0.075, 0.0), (7, 0.115, 0.08, 0.45), (7, 0.12, 0.085, 0.9)]   # inner .. outer
    for wi, (n, ln, wd, ph) in enumerate(whorls[::-1]):                                  # outer first
        for k in range(n):
            yaw = 2 * math.pi * (k + ph) / n + rr.uniform(-0.05, 0.05)
            bud_tilt = 0.05 + 0.04 * wi; open_tilt = (1.05 - 0.22 * wi) + rr.uniform(-0.08, 0.08)
            tilt = bud_tilt + (open_tilt - bud_tilt) * open_amt
            out.append(petal(None, None, ln * rr.uniform(0.92, 1.05), wd, 0.42 + 0.12 * (1 - open_amt), 0.012 + 0.006 * wi, yaw, tilt, 0.02 * wi))
    return out


def flower(name, opens):
    geoms = [flower_geom(a) for a in opens]
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    base = geoms[0]; vmap = []
    for pts in base:
        rows = len(pts) - 1; cols = len(pts[0]) - 1
        g = [[bm.verts.new(pts[i][j]) for j in range(cols + 1)] for i in range(rows + 1)]; vmap.append(g)
        for i in range(rows):
            for j in range(cols):
                f = bm.faces.new((g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j]))
                for lp, (u, v) in zip(f.loops, ((j / cols, i / rows), ((j + 1) / cols, i / rows), ((j + 1) / cols, (i + 1) / rows), (j / cols, (i + 1) / rows))):
                    lp[uvl].uv = (u, v)
    o = finish(bm, name, [mp])
    sd = o.modifiers.new("thickness", 'SOLIDIFY'); sd.thickness = 0.0015; sd.offset = 0.0
    o.shape_key_add(name="Basis")
    for kn, g2 in zip(["open"], geoms[1:]):
        sk = o.shape_key_add(name=kn, from_mix=False)
        flat = [p for pts in g2 for row in pts for p in row]
        for idx, p in enumerate(flat):
            sk.data[idx].co = p
    return o


fl = flower("BAY_LotusFlower", [0.0, 1.0])
# receptacle (obconical, flat top with carpel pits) + stamens, separate so they can scale with ripening
bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=0.006, radius2=0.017, depth=0.022,
                      matrix=Matrix.Translation((0, 0, 0.03)))
pod = finish(bm, "BAY_LotusPod", [mpod])
bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
for k in range(70):                                                            # stamens: thin curved filaments with anthers
    a = 2 * math.pi * k / 70 + rnd.uniform(-0.04, 0.04); r0 = 0.016; h = rnd.uniform(0.02, 0.03)
    prev = None
    for i in range(6):
        t = i / 5; rr_ = r0 + 0.012 * t; z = 0.02 + h * t
        c = Vector((rr_ * math.cos(a), rr_ * math.sin(a), z)); w = 0.0007 if t < 0.7 else 0.0015
        pa = bm.verts.new(c + Vector((-math.sin(a) * w, math.cos(a) * w, 0))); pb = bm.verts.new(c + Vector((math.sin(a) * w, -math.cos(a) * w, 0)))
        if prev:
            f = bm.faces.new((prev[0], prev[1], pb, pa))
            for lp, v in zip(f.loops, (t - 0.2, t - 0.2, t, t)):
                lp[uvl].uv = (0.5, v)
        prev = (pa, pb)
finish(bm, "BAY_LotusStamens", [mst])
print("lotus sources:", [o.name for o in C.objects])
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
