# the village on the dry west bank: walled compounds (1-3 adobe domes in a low mud-walled yard, the gate toward the
# ponds, part of the wall fallen), dead trees in some yards and a few lone ones standing on the dikes
BARKM = bpy.data.materials.get("PH_Bark")
ADOBE = bpy.data.materials.get("PRO_AdobeFar")
if ADOBE: bpy.data.materials.remove(ADOBE)
ADOBE = bpy.data.materials["PH_Adobe"].copy(); ADOBE.name = "PRO_AdobeFar"          # the same mud as the ground: lighter
_bs = next(n for n in ADOBE.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); _lk = _bs.inputs["Base Color"].links[0]
_hv = ADOBE.node_tree.nodes.new("ShaderNodeHueSaturation"); _hv.inputs["Value"].default_value = 1.45; _hv.inputs["Saturation"].default_value = 0.85
ADOBE.node_tree.links.new(_lk.from_socket, _hv.inputs["Color"]); ADOBE.node_tree.links.new(_hv.outputs[0], _bs.inputs["Base Color"])
huts = [bpy.data.objects[n] for n in ("BR_Hut1", "BR_Hut2", "BR_Hut3")]
HUT_R = (1.85, 1.52, 1.32)
HC = Vector((-42.0, 18.0))
vr = random.Random(57)
comp = []
for k in range(600):
    y = vr.uniform(-85.0, 130.0); x = vr.uniform(shore_x(y) - 90.0, shore_x(y) - 9.0)
    if vm(x, y) < 0.5 or (Vector((x, y)) - HC).length < 19.0 or any(math.hypot(x - a_, y - b_) < 17.0 for a_, b_ in comp):
        continue
    comp.append((x, y))
    if len(comp) >= 14:
        break
def rot2(yaw, lx, ly):
    c_, s_ = math.cos(yaw), math.sin(yaw); return lx * c_ - ly * s_, lx * s_ + ly * c_
def wall_ring(name, cx, cy, yaw, wx, wy, gate_w=2.4):
    NS = 96; pts = []
    for j in range(NS + 1):
        a_ = j / NS * 2 * math.pi; ca, sa = math.cos(a_), math.sin(a_)
        r = 1.0 / ((abs(ca) / wx) ** 12 + (abs(sa) / wy) ** 12) ** (1 / 12)    # a rectangle, corners just softened
        pts.append((r * ca, r * sa))
    segs, cur = [], []
    for lx, ly in pts:
        if lx > 0 and abs(ly) < gate_w / 2:
            if cur: segs.append(cur); cur = []
        else:
            cur.append((lx, ly))
    if cur: segs.append(cur)
    h0 = vr.uniform(1.05, 1.45); brk = vr.uniform(0, 2 * math.pi); brk_w = vr.uniform(0.0, 0.5)
    bm = bmesh.new()
    for sg in segs:
        prev = None
        for lx, ly in sg:
            wx_, wy_ = rot2(yaw, lx, ly); g = gz(cx + wx_, cy + wy_)
            ang = math.atan2(ly, lx); d_ang = abs((ang - brk + math.pi) % (2 * math.pi) - math.pi)
            h = h0 * (1 + 0.07 * noise.noise(Vector((lx * 0.7 + cx, ly * 0.7, 3.3))))
            if d_ang < brk_w: h *= 0.25 + 0.75 * (d_ang / brk_w) ** 2            # a stretch of the wall has slumped
            v0 = bm.verts.new((lx, ly, g - cz - 0.12)); v1 = bm.verts.new((lx, ly, g - cz + h))
            if prev: bm.faces.new((prev[0], v0, v1, prev[1]))
            prev = (v0, v1)
    me_ = bpy.data.meshes.new(name); bm.to_mesh(me_); bm.free()
    o = bpy.data.objects.new(name, me_); props.objects.link(o)
    o.location = (cx, cy, cz); o.rotation_euler = (0, 0, yaw)
    so = o.modifiers.new("t", 'SOLIDIFY'); so.thickness = 0.36; so.offset = 0.0
    bv = o.modifiers.new("b", 'BEVEL'); bv.width = 0.06; bv.segments = 2
    if ADOBE: me_.materials.append(ADOBE)
    return o
def dead_tree(name, x, y, height, seed):
    """a dead tree: a leaning trunk forking into bare branches (tapered curves, bark)"""
    tr = random.Random(seed); cv = bpy.data.curves.new(name, 'CURVE'); cv.dimensions = '3D'
    cv.bevel_depth = 1.0; cv.bevel_resolution = 2; cv.fill_mode = 'FULL'
    def limb(p0, d, length, r0, depth):
        n = 6; sp = cv.splines.new('POLY'); sp.points.add(n - 1); p = p0.copy(); dd = d.copy()
        for i in range(n):
            t = i / (n - 1); sp.points[i].co = (p.x, p.y, p.z, 1); sp.points[i].radius = r0 * (1 - 0.75 * t)
            dd = (dd + Vector((tr.uniform(-0.25, 0.25), tr.uniform(-0.25, 0.25), tr.uniform(-0.05, 0.12)))).normalized()
            p = p + dd * (length / (n - 1))
        if depth < 3:
            for kk in range(tr.choice((2, 2, 3))):
                pv = sp.points[tr.randint(3, n - 1)].co.xyz
                nd = (dd + Vector((tr.uniform(-1, 1), tr.uniform(-1, 1), tr.uniform(0.1, 0.8)))).normalized()
                limb(pv, nd, length * tr.uniform(0.45, 0.7), r0 * 0.45, depth + 1)
    lean = Vector((tr.uniform(-0.25, 0.25), tr.uniform(-0.25, 0.25), 1)).normalized()
    limb(Vector((0, 0, -0.3)), lean, height * 0.55, height * 0.035, 0)
    if BARKM: cv.materials.append(BARKM)
    o = bpy.data.objects.new(name, cv); props.objects.link(o); o.location = (x, y, gz(x, y)); return o
n_huts = 0; n_trees = 0
for k, (cx, cy) in enumerate(comp):
    cz = gz(cx, cy)
    yaw = math.atan2(18.0 - cy, 60.0 - cx) + vr.uniform(-0.45, 0.45)       # the gate looks out over the ponds
    wx, wy = vr.uniform(5.5, 7.8), vr.uniform(4.6, 6.6)
    wall_ring(f"PRO_Wall{k}", cx, cy, yaw, wx, wy)
    placed = []
    for j in range(vr.choice((1, 2, 2, 3, 3))):
        for tries in range(40):
            hi = vr.choice((0, 0, 1, 1, 2)); s_ = vr.uniform(0.85, 1.12); r = HUT_R[hi] * s_
            lx, ly = vr.uniform(-wx + r + 0.6, wx - r - 0.6), vr.uniform(-wy + r + 0.6, wy - r - 0.6)
            if lx > wx - 4.0 and abs(ly) < 2.2: continue                  # keep the way in from the gate clear
            if abs(lx) + r + 0.5 > wx or abs(ly) + r + 0.5 > wy: continue
            if any(math.hypot(lx - a_, ly - b_) < r + rb + 0.7 for a_, b_, rb in placed): continue
            placed.append((lx, ly, r)); break
        else:
            continue
        wx_, wy_ = rot2(yaw, lx, ly); x, y = cx + wx_, cy + wy_
        tx_, ty_ = rot2(yaw, wx * 0.35, 0.0)
        h = huts[hi].copy(); props.objects.link(h); h.parent = None
        h.location = (x, y, gz(x, y) - 0.04)
        h.rotation_euler = (0, 0, math.atan2(cy + ty_ - y, cx + tx_ - x) + vr.uniform(-0.35, 0.35))   # door (+x) toward the yard
        h.scale = (s_, s_, s_ * vr.uniform(0.92, 1.08)); n_huts += 1
        h.material_slots[0].link = 'OBJECT'; h.material_slots[0].material = ADOBE
    if vr.random() < 0.6:                                                 # a dead tree in a corner of the yard or by the wall
        lx, ly = vr.choice((-1, 1)) * (wx - 1.2), vr.choice((-1, 1)) * (wy - 1.2)
        wx_, wy_ = rot2(yaw, lx, ly)
        dead_tree(f"PRO_Tree{k}", cx + wx_, cy + wy_, vr.uniform(4.0, 6.5), 300 + k); n_trees += 1
for k in range(400):                                                      # lone dead trees on the dikes and the bank
    if n_trees >= 26: break
    x, y = vr.uniform(-160.0, 160.0), vr.uniform(-60.0, 330.0)
    if not VIEW(x, y) or (Vector((x, y)) - PAD).length < 50 or (Vector((x, y)) - HC).length < 25: continue
    if vm(x, y) < 0.5 and edge_dist(x, y)[0] > 0.6: continue
    if any(math.hypot(x - a_, y - b_) < 9.0 for a_, b_ in comp): continue
    dead_tree(f"PRO_LoneTree{k}", x, y, vr.uniform(3.5, 7.0), 700 + k); n_trees += 1
spots = comp
print("village:", len(comp), "compounds,", n_huts, "domes,", n_trees, "dead trees")
