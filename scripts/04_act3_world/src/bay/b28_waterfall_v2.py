"""The waterfall and its gorge, built to read as a big, powerful fall. The creek leaves the north terrace over a basalt
cap rock and falls free ~22 m into a plunge basin at the head of a 30 m gorge it has cut into the slope (as Faroese /
Icelandic falls do: Gljufrabui, Svartifoss), then runs out of the gorge to the river.
  carve   BAY_Terrain vertices: gorge floor (pool 14.6 m, outlet 13.6 m), half width 9 m at the head -> 5 m at the outlet,
          original heights kept in z_orig (re-runnable), slope attribute recomputed so the shader paints the walls rock.
  rock    BAY_FallGorge: ONE wall mesh down the left side, across the head (behind the water) and up the right side:
          columnar joints, a cap-rock overhang at the lip, a dark undercut recess behind the falling water, irregular
          lava-flow ledges; cliff_side scan material (BAY_FallRockMat from b28_waterfall.py), wet near the spray;
          moss + ferns on ledges.
  water   BAY_FallVeil0..3: main veil + side veils (width / phase / thickness differ), streaking aerated water; the
          creek ribbon ends at the lip; BAY_FallPool + BAY_FallFoam (churning foam on the pool); BAY_FallSpray
          (mist volume, densest at the impact, drifting down the gorge); BAY_FallWhitewater: GN spray droplets thrown
          from the impact in ballistic arcs (endless, scene time).
Run after b26_streams and b27_stream_mask (then re-run b26 so the creek follows the carve). Re-runnable."""
import bpy, bmesh, json, math, os, random
import numpy as np
from mathutils import Vector, noise
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
SS = json.load(open(f"{R}/work/bay/streams.json")); crk = next(s for s in SS if s["name"] == "creek")
X, Y, ZB = crk["x"], crk["y"], crk["zbed"]
I_LIP = 51; DROP = 22.0; GL = 30.0
lip = Vector((X[I_LIP], Y[I_LIP], ZB[I_LIP])); u = Vector((X[I_LIP + 3] - X[I_LIP], Y[I_LIP + 3] - Y[I_LIP], 0)).normalized()
v = Vector((-u.y, u.x, 0)); z_pool = lip.z - DROP
CW = bpy.data.collections["BAY_WATER"]; CT = bpy.data.collections["BAY_TERRAIN"]
for o in [o for o in bpy.data.objects if o.name.startswith(("BAY_Fall", "BAY_PlungePool"))]:
    me = o.data; bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0 and hasattr(me, "vertices"):
        bpy.data.meshes.remove(me)
FD = np.load(f"{R}/assets/dem/valley_fields.npz"); HXd, HYd, HZd = FD["hx"], FD["hy"], FD["h_z"]


def dem_z(x, y):
    c = (x - HXd[0]) / (HXd[1] - HXd[0]); r = (y - HYd[0]) / (HYd[1] - HYd[0]); c0, r0 = int(c), int(r); fc, fr = c - c0, r - r0
    return float((HZd[r0, c0] * (1 - fc) + HZd[r0, c0 + 1] * fc) * (1 - fr) + (HZd[r0 + 1, c0] * (1 - fc) + HZd[r0 + 1, c0 + 1] * fc) * fr)


def half_w(s):
    return 9.0 - 4.0 * min(1.0, max(0.0, s / GL)) ** 1.2


def floor_z(s):
    return z_pool - 1.0 * min(1.0, max(0.0, (s - 10.0) / (GL - 10.0)))


# ---------------------------------------------------------------- carve the gorge
terr = bpy.data.objects["BAY_Terrain"]; me = terr.data
co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
zo = me.attributes.get("z_orig")
if zo is None:
    zo = me.attributes.new("z_orig", 'FLOAT', 'POINT'); zo.data.foreach_set("value", co[:, 2].copy())
z0 = np.zeros(len(co), np.float32); zo.data.foreach_get("value", z0)
dx, dy = co[:, 0] - lip.x, co[:, 1] - lip.y
s = dx * u.x + dy * u.y; t = dx * v.x + dy * v.y
W = 9.0 - 4.0 * np.clip(s / GL, 0, 1) ** 1.2
FZ = z_pool - 1.0 * np.clip((s - 10.0) / (GL - 10.0), 0, 1)
inside = (s > -0.8) & (s < GL + 4) & (np.abs(t) < W + 3.0)
wall = np.clip((np.abs(t) - W) / 3.0, 0, 1)                              # 0 on the floor .. 1 at the rim
head = np.clip((s + 0.8) / 1.6, 0, 1)                                    # vertical step at the lip
tail = np.clip((GL + 4 - s) / 6.0, 0, 1)                                 # the gorge opens into the slope at its outlet
target = FZ + (z0 - FZ) * (1 - (1 - wall) * head * tail)
co[:, 2] = np.where(inside, np.minimum(z0, target), z0); me.vertices.foreach_set("co", co.ravel()); me.update()
# slope / wet attributes from the carved heights (2 m grid): the shader paints the walls rock, the floor wet
hx_, hy_ = FD["hx"], FD["hy"]; nyh, nxh = len(hy_), len(hx_)
if len(co) == nyh * nxh:
    Zg = co[:, 2].reshape(nyh, nxh); gy_, gx_ = np.gradient(Zg, abs(float(hy_[1] - hy_[0])), abs(float(hx_[1] - hx_[0])))
    sl_new = np.degrees(np.arctan(np.hypot(gx_, gy_))).ravel().astype(np.float32)
    sa = me.attributes["slope"]; sv = np.zeros(len(co), np.float32); sa.data.foreach_get("value", sv)
    changed = np.abs(co[:, 2] - z0) > 0.05
    sv = np.where(changed | (inside & (wall > 0)), sl_new, sv); sa.data.foreach_set("value", sv)
    wa = me.attributes["wet"]; wv = np.zeros(len(co), np.float32); wa.data.foreach_get("value", wv)
    wv = np.where(inside & (s < 14) & (np.abs(t) < W + 2), np.maximum(wv, 0.9), wv); wa.data.foreach_set("value", wv)
print("gorge carved: %d vertices, max depth %.1f m" % (int((z0 - co[:, 2] > 0.05).sum()), float((z0 - co[:, 2]).max())))

ROCK = bpy.data.materials.get("BAY_FallRockMat")
FW = bpy.data.materials.get("BAY_FallWaterMat")
assert ROCK is not None and FW is not None, "run b28_waterfall.py once first (materials)"

# ---------------------------------------------------------------- the gorge wall: left side -> head -> right side
path = []                                                                # (point on the floor edge, inward normal, s)
NS = 26
for k in range(NS + 1):                                                  # left side, from the outlet up to the head
    s_ = GL * (1 - k / NS); w_ = half_w(s_)
    path.append((lip + u * s_ - v * w_, v.copy(), s_))
NH = 22
for k in range(1, NH):                                                   # the head: an arc behind the falls
    a = math.pi * k / NH; w_ = half_w(0.0)
    p = lip + u * (1.4 - 1.0 * math.sin(a)) - v * w_ * math.cos(a)       # in front of the carve facets, behind the water
    nrm = (u * math.sin(a) + v * math.cos(a)).normalized()
    path.append((p, nrm, 0.0))
for k in range(NS + 1):                                                  # right side, from the head down to the outlet
    s_ = GL * k / NS; w_ = half_w(s_)
    path.append((lip + u * s_ + v * w_, -v.copy(), s_))
NV = 44
bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); grid = []; wet_l = []
for i, (p, nrm, s_) in enumerate(path):
    top = dem_z(p.x - nrm.x * 2.0, p.y - nrm.y * 2.0) + 0.4
    bot = floor_z(s_) - 1.5
    if top < bot + 1.0:
        top = bot + 1.0
    row = []
    cap_top = (s_ < 1.0)
    for j in range(NV + 1):
        h = j / NV; z = bot + (top - bot) * h
        q = Vector((p.x, p.y, z))
        cols = noise.noise(Vector((i * 0.9, 0.0, 0.3))) * 0.5                      # columnar joints: per-column offsets
        ledge = 0.35 * math.sin(z * 1.1 + 2.0 * noise.noise(Vector((i * 0.2, z * 0.1, 1.0))))
        rough = noise.noise(Vector((i * 0.6, z * 0.45, 2.0))) * 0.7 + noise.noise(Vector((i * 2.1, z * 1.7, 3.0))) * 0.18
        off = cols + ledge + rough
        if cap_top and h > 0.86:                                                    # the cap rock overhangs the lip
            off += 1.4 * ((h - 0.86) / 0.14) ** 0.7
        if cap_top and 0.25 < h < 0.7:                                              # undercut recess behind the falls
            off -= 2.2 * math.sin(math.pi * (h - 0.25) / 0.45) * max(0.0, 1.0 - abs(i - len(path) / 2) / (NH * 0.45))
        row.append(bm.verts.new(q + nrm * off))
        wet_l.append(max(0.0, 1.0 - s_ / 14.0) * (1.0 - 0.5 * h))
    grid.append(row)
for i in range(len(grid) - 1):
    for j in range(NV):
        f = bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
        for lp, (a_, b_) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
            lp[uvl].uv = (a_ / len(grid), b_ / NV)
mg = bpy.data.meshes.new("BAY_FallGorge"); bm.to_mesh(mg); bm.free(); mg.shade_smooth()
at = mg.attributes.new("wet", 'FLOAT', 'POINT'); at.data.foreach_set("value", wet_l); mg.materials.append(ROCK)
gorge = bpy.data.objects.new("BAY_FallGorge", mg); CT.objects.link(gorge)
sub = gorge.modifiers.new("detail", 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
print("gorge wall: %d columns x %d rows" % (len(grid), NV + 1))

# ---------------------------------------------------------------- the veils
def veil(name, t0, w_top, w_bot, z_start, phase, thick):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); NF, NW = 90, 12; rows = []
    drop = z_start - (z_pool + 0.2)
    for j in range(NF + 1):
        tt = j / NF; dz = drop * tt
        throw = 0.85 * math.sqrt(max(dz, 0.0) * 2 / 9.81) * 1.2 + 0.9                # parabolic throw off the cap rock
        width = w_top + (w_bot - w_top) * tt ** 1.2 + 0.4 * math.sin(tt * 5.0 + phase) * tt
        row = []
        for k in range(NW + 1):
            a = k / NW - 0.5
            jit = noise.noise(Vector((a * 3 + phase, tt * 7, 0.5))) * 0.6 * tt + noise.noise(Vector((a * 11, tt * 19, 2.5 + phase))) * 0.14
            bow = 0.5 * (1.0 - (2 * a) ** 2) * (0.4 + tt)                     # a convex curtain, not a flat sheet
            p = lip + u * (throw + jit + bow) + v * (t0 + a * width) + Vector((0, 0, z_start - lip.z - dz))
            row.append(bm.verts.new(p))
        rows.append(row)
    for j in range(NF):
        for k in range(NW):
            f = bm.faces.new((rows[j][k], rows[j][k + 1], rows[j + 1][k + 1], rows[j + 1][k]))
            for lp, (a_, b_) in zip(f.loops, ((k / NW, j / NF), ((k + 1) / NW, j / NF), ((k + 1) / NW, (j + 1) / NF), (k / NW, (j + 1) / NF))):
                lp[uvl].uv = (a_, b_ + phase)
    mv = bpy.data.meshes.new(name); bm.to_mesh(mv); bm.free(); mv.shade_smooth(); mv.materials.append(FW)
    o = bpy.data.objects.new(name, mv); CW.objects.link(o)
    sd = o.modifiers.new("thick", 'SOLIDIFY'); sd.thickness = thick; sd.offset = 0.0
    return o


veil("BAY_FallVeil0", 0.0, 3.4, 7.0, lip.z + 0.1, 0.0, 0.45)                    # the main body, spreading as it falls
veil("BAY_FallVeil1", -1.9, 1.4, 3.2, lip.z - 0.1, 0.37, 0.3)                    # overlapping side veils
veil("BAY_FallVeil2", 1.8, 1.5, 3.4, lip.z, 0.71, 0.3)
veil("BAY_FallVeil3", 3.4, 0.5, 1.6, lip.z - 0.5, 0.13, 0.12)                    # a thin outer strand

# ---------------------------------------------------------------- pool, foam, mist, whitewater
pc = lip + u * 4.0; pc.z = z_pool + 0.25
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, radius=1.0, segments=64); mp_ = bpy.data.meshes.new("BAY_FallPool"); bm.to_mesh(mp_); bm.free()
pool = bpy.data.objects.new("BAY_FallPool", mp_); CW.objects.link(pool); mp_.materials.append(bpy.data.materials["BAY_StreamMat"])
pool.location = pc; pool.scale = (8.5, 7.0, 1.0); pool.rotation_euler = (0, 0, math.atan2(u.y, u.x))
for nm, val in (("steep", 0.35), ("dist", 0.0), ("across", 0.0)):
    a_ = mp_.attributes.new(nm, 'FLOAT', 'POINT'); a_.data.foreach_set("value", [val] * len(mp_.vertices))
fm = bpy.data.materials.get("BAY_FallFoamMat") or bpy.data.materials.new("BAY_FallFoamMat")
nt = fm.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
tc = N.new("ShaderNodeTexCoord"); clk = N.new("ShaderNodeValue"); clk.name = "BAY_FoamClock"
nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'; nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 10
L(tc.outputs["Object"], nz.inputs["Vector"]); L(clk.outputs[0], nz.inputs["W"])
gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = 'SPHERICAL'; L(tc.outputs["Object"], gr.inputs["Vector"])
mm = N.new("ShaderNodeMath"); mm.operation = 'MULTIPLY'; L(nz.outputs["Fac"], mm.inputs[0]); L(gr.outputs["Fac"], mm.inputs[1])
mr = N.new("ShaderNodeMapRange"); L(mm.outputs[0], mr.inputs["Value"]); mr.inputs["From Min"].default_value = 0.12; mr.inputs["From Max"].default_value = 0.3
fb = N.new("ShaderNodeBsdfPrincipled"); fb.inputs["Base Color"].default_value = (0.93, 0.95, 0.96, 1); fb.inputs["Roughness"].default_value = 0.6
fb.inputs["Subsurface Weight"].default_value = 0.6
tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); L(mr.outputs["Result"], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(fb.outputs[0], mx.inputs[2])
o_ = N.new("ShaderNodeOutputMaterial"); L(mx.outputs[0], o_.inputs["Surface"])
clk.outputs[0].default_value = 0.0; clk.outputs[0].keyframe_insert("default_value", frame=1)
clk.outputs[0].default_value = 60.0; clk.outputs[0].keyframe_insert("default_value", frame=2401)
for fc in fm.node_tree.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'
    fc.extrapolation = 'LINEAR'
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, radius=1.0, segments=48); mf_ = bpy.data.meshes.new("BAY_FallFoam"); bm.to_mesh(mf_); bm.free()
foam = bpy.data.objects.new("BAY_FallFoam", mf_); CW.objects.link(foam); mf_.materials.append(fm)
foam.location = pc + Vector((0, 0, 0.02)) - u * 1.2; foam.scale = (6.0, 5.0, 1.0)
mist_m = bpy.data.materials.get("BAY_FallMistMat")
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0); ms_ = bpy.data.meshes.new("BAY_FallSpray"); bm.to_mesh(ms_); bm.free()
spray = bpy.data.objects.new("BAY_FallSpray", ms_); CW.objects.link(spray); spray.visible_shadow = False
spray.location = pc + Vector((0, 0, 4.5)) + u * 2.0; spray.scale = (11.0, 9.0, 9.0); ms_.materials.append(mist_m)
col_m = spray.copy(); col_m.data = ms_; col_m.name = "BAY_FallSprayColumn"; CW.objects.link(col_m)          # mist wrapping the lower fall
col_m.location = lip + u * 2.2 + Vector((0, 0, -DROP * 0.62)); col_m.scale = (4.5, 6.5, DROP * 0.42)
mt = mist_m.node_tree
for n in mt.nodes:
    if n.bl_idname == "ShaderNodeMath" and abs(n.inputs[1].default_value - 0.08) < 1e-6:
        n.inputs[1].default_value = 0.22                                 # denser spray mist
# whitewater droplets thrown from the impact (GN, endless in scene time)
drop_src = bpy.data.objects.get("BAY_DW_Drop")
ng = bpy.data.node_groups.get("BAY_GN_FallWhitewater")
if ng:
    bpy.data.node_groups.remove(ng)
ng = bpy.data.node_groups.new("BAY_GN_FallWhitewater", 'GeometryNodeTree')
ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
G, GL_ = ng.nodes, ng.links.new
go = G.new("NodeGroupOutput"); G.new("NodeGroupInput")


def gm(op, a, b=None):
    n = G.new("ShaderNodeMath"); n.operation = op
    for i_, x_ in enumerate((a, b)):
        if x_ is None:
            continue
        (n.inputs[i_].__setattr__("default_value", x_) if isinstance(x_, (int, float)) else GL_(x_, n.inputs[i_]))
    return n.outputs[0]


pts = G.new("GeometryNodePoints"); pts.inputs["Count"].default_value = 6000
idx = G.new("GeometryNodeInputIndex"); tm = G.new("GeometryNodeInputSceneTime")
rv = G.new("FunctionNodeRandomValue"); rv.data_type = 'FLOAT_VECTOR'; rv.inputs["Min"].default_value = (0, 0, 0); rv.inputs["Max"].default_value = (1, 1, 1)
GL_(idx.outputs[0], rv.inputs["ID"]); rv.inputs["Seed"].default_value = 17
sp = G.new("ShaderNodeSeparateXYZ"); GL_(rv.outputs[0], sp.inputs[0])
life = gm('ADD', 0.8, gm('MULTIPLY', sp.outputs["Y"], 1.4))
age = gm('MULTIPLY', gm('FRACT', gm('ADD', sp.outputs["Z"], gm('DIVIDE', tm.outputs["Seconds"], life))), life)
ang = gm('MULTIPLY', sp.outputs["X"], 6.2832)
v0 = gm('ADD', 2.0, gm('MULTIPLY', sp.outputs["Y"], 5.0))
vz0 = gm('ADD', 2.5, gm('MULTIPLY', sp.outputs["Z"], 5.5))
r_ = gm('MULTIPLY', v0, age)
x_ = gm('MULTIPLY', r_, gm('COSINE', ang)); y_ = gm('MULTIPLY', r_, gm('SINE', ang))
z_ = gm('SUBTRACT', gm('MULTIPLY', vz0, age), gm('MULTIPLY', 4.9, gm('MULTIPLY', age, age)))
cx = G.new("ShaderNodeCombineXYZ"); GL_(x_, cx.inputs["X"]); GL_(y_, cx.inputs["Y"]); GL_(gm('MAXIMUM', z_, 0.0), cx.inputs["Z"])
base = G.new("ShaderNodeVectorMath"); base.operation = 'ADD'; GL_(cx.outputs[0], base.inputs[0]); base.inputs[1].default_value = tuple(pc + u * (-1.2))
setp = G.new("GeometryNodeSetPosition"); GL_(pts.outputs[0], setp.inputs["Geometry"]); GL_(base.outputs[0], setp.inputs["Position"])
di = G.new("GeometryNodeObjectInfo"); di.inputs["Object"].default_value = drop_src; di.inputs["As Instance"].default_value = True
scl = gm('ADD', 0.6, gm('MULTIPLY', sp.outputs["X"], 2.4))
ii = G.new("GeometryNodeInstanceOnPoints"); GL_(setp.outputs[0], ii.inputs["Points"]); GL_(di.outputs["Geometry"], ii.inputs["Instance"]); GL_(scl, ii.inputs["Scale"])
GL_(ii.outputs[0], go.inputs[0])
cm = bpy.data.meshes.get("BAY_FloraCarrier") or bpy.data.meshes.new("BAY_FloraCarrier")
ww = bpy.data.objects.new("BAY_FallWhitewater", cm); CW.objects.link(ww); ww.modifiers.new("ww", 'NODES').node_group = ng
for n in ("BAY_FallMist", "BAY_FallWall", "BAY_FallCurtain"):
    o = bpy.data.objects.get(n)
    if o:
        o.hide_render = True
json.dump(dict(lip=list(lip), u=list(u), v=list(v), drop=DROP, pool=list(pc), gorge_len=GL), open(f"{R}/work/bay/waterfall.json", "w"))
print("waterfall v2: lip", tuple(round(c, 1) for c in lip), "drop %.0f m, pool z %.1f, gorge %.0f m" % (DROP, z_pool, GL))
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
