"""The waterfall Naiwa hears (story B5-B9): the creek leaves the north terrace over a basalt lava-flow ledge and falls
free ~11 m into a plunge basin, then cascades on to the river (Faroese falls drop off such ledges).
  - carve: BAY_Terrain vertices below the lip are lowered into an amphitheatre basin (original heights kept in the
    attribute z_orig so the carve is re-runnable and reversible); the creek is masked there (attribute stream).
  - BAY_FallWall: the curved headwall, layered basalt (horizontal flow bands, columnar cracks), wet and dark where the
    spray reaches, moss above; BAY_FallLip: the ledge the water slides over.
  - BAY_FallCurtain: the falling sheet (slightly parabolic, widening, turbulent), BAY_FallWaterMat: aerated white water
    streaking downward with time, glassy at the lip; BAY_FallPool: the plunge pool; BAY_FallSpray: the mist volume.
  - the creek ribbon splits in two parts (to the lip, from the pool on) when b26_streams runs on the carved terrain.
Run after b26_streams. Re-runnable. b28_waterfall_v2.py replaces these objects with the gorge version and reuses the
materials made here (BAY_FallRockMat, BAY_FallWaterMat)."""
import bpy, bmesh, json, math, os, random
import numpy as np
from mathutils import Vector, noise
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
SS = json.load(open(f"{R}/work/bay/streams.json")); crk = next(s for s in SS if s["name"] == "creek")
X, Y, ZB = crk["x"], crk["y"], crk["zbed"]
I_LIP = 51; DROP = 11.0
lip = Vector((X[I_LIP], Y[I_LIP], ZB[I_LIP])); u = Vector((X[I_LIP + 3] - X[I_LIP], Y[I_LIP + 3] - Y[I_LIP], 0)).normalized()
v = Vector((-u.y, u.x, 0)); z_pool = lip.z - DROP
CW = bpy.data.collections["BAY_WATER"]
for n in ("BAY_FallWall", "BAY_FallLip", "BAY_FallCurtain", "BAY_FallPool", "BAY_FallSpray"):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)

# ---------------------------------------------------------------- carve the basin into the terrain
terr = bpy.data.objects["BAY_Terrain"]; me = terr.data
co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
zo = me.attributes.get("z_orig")
if zo is None:
    zo = me.attributes.new("z_orig", 'FLOAT', 'POINT'); zo.data.foreach_set("value", co[:, 2].copy())
z0 = np.zeros(len(co), np.float32); zo.data.foreach_get("value", z0)
dx, dy = co[:, 0] - lip.x, co[:, 1] - lip.y
s = dx * u.x + dy * u.y; t = dx * v.x + dy * v.y                       # along the flow / across
L_B, W_B = 20.0, 11.0                                                   # basin length downstream of the lip, half width
inb = (s > -1.0) & (s < L_B + 6) & (np.abs(t) < W_B + 6)
floor = z_pool + 0.6 * np.clip(s / L_B, 0, 1) ** 2 * 0 + np.clip((s - 6.0) / L_B, 0, 1) * 4.0   # pool floor, rising downstream
wl = np.clip((W_B + 5 - np.abs(t)) / 6.0, 0, 1); wl = wl * wl * (3 - 2 * wl)                  # lateral fade
ws = np.clip((L_B + 5 - s) / 6.0, 0, 1); ws = ws * ws * (3 - 2 * ws)                            # downstream fade
wb = np.clip((s + 0.5) / 1.5, 0, 1)                                                                # vertical headwall at the lip
target = np.where(inb, np.minimum(z0, floor + (1 - wl * ws * wb) * (z0 - floor).clip(0, None)), z0)
co[:, 2] = np.where(inb, target, z0); me.vertices.foreach_set("co", co.ravel()); me.update()
st = me.attributes.get("stream")
if st is not None:                                                      # no grass in the basin floor / pool
    sv = np.zeros(len(co), np.float32); st.data.foreach_get("value", sv)
    pool_m = inb & (np.hypot(s - 4.0, t / 1.3) < 6.0)
    sv = np.maximum(sv, pool_m.astype(np.float32)); st.data.foreach_set("value", sv)
print("basin carved: %d vertices lowered, max %.1f m" % (int((z0 - co[:, 2] > 0.05).sum()), float((z0 - co[:, 2]).max())))

# ---------------------------------------------------------------- materials
def basalt_mat():
    """the cliff_side scan (Poly Haven) box-projected in metres, darkened toward wet Faroese basalt, horizontal flow bands
    in the bump, crimson alien moss on the ledges away from the spray"""
    T = f"{R}/assets/ph_tex/cliff_side"
    m = bpy.data.materials.get("BAY_FallRockMat") or bpy.data.materials.new("BAY_FallRockMat")
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / 4.5,) * 3; L(tc.outputs["Object"], mp.inputs["Vector"])
    def img(fn, nonc):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f"{T}/{fn}", check_existing=True)
        if nonc:
            t.image.colorspace_settings.name = 'Non-Color'
        t.projection = 'BOX'; t.projection_blend = 0.3; L(mp.outputs[0], t.inputs["Vector"]); return t.outputs["Color"]
    col = img("cliff_side_diff_2k.jpg", False); rough = img("cliff_side_rough_2k.jpg", True); nor = img("cliff_side_nor_gl_2k.jpg", True)
    hs = N.new("ShaderNodeHueSaturation"); L(col, hs.inputs["Color"]); hs.inputs["Saturation"].default_value = 0.35; hs.inputs["Value"].default_value = 0.36; hs.inputs["Hue"].default_value = 0.52
    wet = N.new("ShaderNodeAttribute"); wet.attribute_type = 'GEOMETRY'; wet.attribute_name = "wet"
    dk = N.new("ShaderNodeMix"); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; L(wet.outputs["Fac"], dk.inputs[0]); L(hs.outputs[0], dk.inputs[6]); dk.inputs[7].default_value = (0.5, 0.5, 0.52, 1)
    mn = N.new("ShaderNodeTexNoise"); mn.inputs["Scale"].default_value = 0.6; mn.inputs["Detail"].default_value = 6.0; L(tc.outputs["Object"], mn.inputs["Vector"])
    mm = N.new("ShaderNodeMapRange"); L(mn.outputs["Fac"], mm.inputs["Value"]); mm.inputs["From Min"].default_value = 0.6; mm.inputs["From Max"].default_value = 0.72
    nw = N.new("ShaderNodeMath"); nw.operation = 'SUBTRACT'; nw.inputs[0].default_value = 1.0; L(wet.outputs["Fac"], nw.inputs[1])
    mk = N.new("ShaderNodeMath"); mk.operation = 'MULTIPLY'; L(mm.outputs["Result"], mk.inputs[0]); L(nw.outputs[0], mk.inputs[1])
    moss = N.new("ShaderNodeMix"); moss.data_type = 'RGBA'; L(mk.outputs[0], moss.inputs[0]); L(dk.outputs[2], moss.inputs[6]); moss.inputs[7].default_value = (0.13, 0.055, 0.05, 1)
    bs = N.new("ShaderNodeBsdfPrincipled"); L(moss.outputs[2], bs.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange"); L(wet.outputs["Fac"], rr.inputs["Value"]); rr.inputs["To Min"].default_value = 1.0; rr.inputs["To Max"].default_value = 0.25
    rm = N.new("ShaderNodeMath"); rm.operation = 'MULTIPLY'; L(rough, rm.inputs[0]); L(rr.outputs["Result"], rm.inputs[1]); L(rm.outputs[0], bs.inputs["Roughness"])
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.2; L(nor, nm.inputs["Color"]); L(nm.outputs[0], bs.inputs["Normal"])
    out = N.new("ShaderNodeOutputMaterial"); L(bs.outputs[0], out.inputs["Surface"])
    return m


def fall_water_mat():
    m = bpy.data.materials.get("BAY_FallWaterMat") or bpy.data.materials.new("BAY_FallWaterMat")
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    uv = N.new("ShaderNodeUVMap"); clock = N.new("ShaderNodeValue"); clock.name = "BAY_FallClock"
    mp = N.new("ShaderNodeMapping"); L(uv.outputs[0], mp.inputs["Vector"]); mp.inputs["Scale"].default_value = (6.0, 1.2, 1.0)
    cm = N.new("ShaderNodeCombineXYZ"); mul = N.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; L(clock.outputs[0], mul.inputs[0]); mul.inputs[1].default_value = 0.9
    L(mul.outputs[0], cm.inputs["Y"]); L(cm.outputs[0], mp.inputs["Location"])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'; nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 8
    L(mp.outputs[0], nz.inputs["Vector"]); L(clock.outputs[0], nz.inputs["W"])
    mp2 = N.new("ShaderNodeMapping"); L(uv.outputs[0], mp2.inputs["Vector"]); mp2.inputs["Scale"].default_value = (38.0, 0.9, 1.0)   # thin strands
    cm2 = N.new("ShaderNodeCombineXYZ"); mu2 = N.new("ShaderNodeMath"); mu2.operation = 'MULTIPLY'; L(clock.outputs[0], mu2.inputs[0]); mu2.inputs[1].default_value = 1.4
    L(mu2.outputs[0], cm2.inputs["Y"]); L(cm2.outputs[0], mp2.inputs["Location"])
    strands = N.new("ShaderNodeTexNoise"); strands.noise_dimensions = '4D'; strands.inputs["Scale"].default_value = 1.0; strands.inputs["Detail"].default_value = 6
    strands.inputs["Roughness"].default_value = 0.7; L(mp2.outputs[0], strands.inputs["Vector"]); L(clock.outputs[0], strands.inputs["W"])
    sp = N.new("ShaderNodeSeparateXYZ"); L(uv.outputs[0], sp.inputs[0])
    aer = N.new("ShaderNodeMapRange"); L(sp.outputs["Y"], aer.inputs["Value"]); aer.inputs["From Min"].default_value = 0.0; aer.inputs["From Max"].default_value = 0.08
    split = N.new("ShaderNodeTexNoise"); split.inputs["Scale"].default_value = 4.5; split.inputs["Detail"].default_value = 3      # the column breaks into 2-3 ropes
    sx = N.new("ShaderNodeCombineXYZ"); L(sp.outputs["X"], sx.inputs["X"]); sx.inputs["Y"].default_value = 0.3; L(sx.outputs[0], split.inputs["Vector"])
    ropes = N.new("ShaderNodeMapRange"); L(split.outputs["Fac"], ropes.inputs["Value"]); ropes.inputs["From Min"].default_value = 0.33; ropes.inputs["From Max"].default_value = 0.47
    edge = N.new("ShaderNodeMath"); edge.operation = 'ABSOLUTE'; e0 = N.new("ShaderNodeMath"); e0.operation = 'SUBTRACT'; L(sp.outputs["X"], e0.inputs[0]); e0.inputs[1].default_value = 0.5
    L(e0.outputs[0], edge.inputs[0])
    edm = N.new("ShaderNodeMapRange"); L(edge.outputs[0], edm.inputs["Value"]); edm.inputs["From Min"].default_value = 0.5; edm.inputs["From Max"].default_value = 0.3
    body = N.new("ShaderNodeMath"); body.operation = 'MULTIPLY'; L(edm.outputs["Result"], body.inputs[0]); L(ropes.outputs["Result"], body.inputs[1])
    fz = N.new("ShaderNodeMath"); fz.operation = 'MULTIPLY'; L(strands.outputs["Fac"], fz.inputs[0]); L(aer.outputs["Result"], fz.inputs[1])
    wm = N.new("ShaderNodeMapRange"); L(fz.outputs[0], wm.inputs["Value"]); wm.inputs["From Min"].default_value = 0.4; wm.inputs["From Max"].default_value = 0.58
    foam = N.new("ShaderNodeBsdfPrincipled"); foam.inputs["Base Color"].default_value = (0.93, 0.96, 0.97, 1); foam.inputs["Roughness"].default_value = 0.5
    foam.inputs["Subsurface Weight"].default_value = 0.7; foam.inputs["Subsurface Radius"].default_value = (0.06, 0.07, 0.08)
    glass = N.new("ShaderNodeBsdfPrincipled"); glass.inputs["Transmission Weight"].default_value = 1.0; glass.inputs["IOR"].default_value = 1.333; glass.inputs["Roughness"].default_value = 0.15
    mx = N.new("ShaderNodeMixShader"); L(wm.outputs["Result"], mx.inputs[0]); L(glass.outputs[0], mx.inputs[1]); L(foam.outputs[0], mx.inputs[2])
    tr = N.new("ShaderNodeBsdfTransparent")
    vis = N.new("ShaderNodeMath"); vis.operation = 'MULTIPLY'; L(body.outputs[0], vis.inputs[0]); L(nz.outputs["Fac"], vis.inputs[1])
    yy = N.new("ShaderNodeMath"); yy.operation = 'POWER'; L(sp.outputs["Y"], yy.inputs[0]); yy.inputs[1].default_value = 1.6
    brk = N.new("ShaderNodeMath"); brk.operation = 'MULTIPLY_ADD'; L(yy.outputs[0], brk.inputs[0]); brk.inputs[1].default_value = -0.55; brk.inputs[2].default_value = 1.0
    vis2 = N.new("ShaderNodeMath"); vis2.operation = 'MULTIPLY'; L(vis.outputs[0], vis2.inputs[0]); L(brk.outputs[0], vis2.inputs[1]); vis = vis2   # breaks up as it falls
    am = N.new("ShaderNodeMapRange"); L(vis.outputs[0], am.inputs["Value"]); am.inputs["From Min"].default_value = 0.14; am.inputs["From Max"].default_value = 0.3
    mx2 = N.new("ShaderNodeMixShader"); L(am.outputs["Result"], mx2.inputs[0]); L(tr.outputs[0], mx2.inputs[1]); L(mx.outputs[0], mx2.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); L(mx2.outputs[0], out.inputs["Surface"])
    clock.outputs[0].default_value = 0.0; clock.outputs[0].keyframe_insert("default_value", frame=1)
    clock.outputs[0].default_value = 100.0; clock.outputs[0].keyframe_insert("default_value", frame=2401)
    for fc in m.node_tree.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
        fc.extrapolation = 'LINEAR'
    return m


ROCK = basalt_mat(); FW = fall_water_mat()
rnd = random.Random(8)

FD = np.load(f"{R}/assets/dem/valley_fields.npz"); HXd, HYd, HZd = FD["hx"], FD["hy"], FD["h_z"]


def dem_z(x, y):
    """original (uncarved) ground height, bilinear"""
    c = (x - HXd[0]) / (HXd[1] - HXd[0]); r = (y - HYd[0]) / (HYd[1] - HYd[0]); c0, r0 = int(c), int(r); fc, fr = c - c0, r - r0
    return float((HZd[r0, c0] * (1 - fc) + HZd[r0, c0 + 1] * fc) * (1 - fr) + (HZd[r0 + 1, c0] * (1 - fc) + HZd[r0 + 1, c0 + 1] * fc) * fr)


# ---------------------------------------------------------------- headwall: a concave arc of layered basalt
bm = bmesh.new(); wet_l = []
NA, NV = 64, 40; RAD = 9.0; ARC = math.radians(150)
centre = lip + u * (RAD + 0.6)                                         # the arc's middle sits just in front of the carve face
grid = []
for i in range(NA + 1):
    a = -ARC / 2 + ARC * i / NA
    dirv = (-u * math.cos(a) + v * math.sin(a))                       # from the arc centre back toward the wall
    row = []
    edge_fade = min(1.0, (ARC / 2 - abs(a)) / 0.35)                    # the arc ends sink into the slope
    pc = centre + dirv * RAD
    top = min(dem_z(pc.x, pc.y) - 0.25, lip.z + 0.4) if abs(a) > 0.12 else lip.z + 0.1
    bot = z_pool - 1.5
    top = bot + (top - bot) * (0.35 + 0.65 * edge_fade)
    for j in range(NV + 1):
        h = (j / NV)                                                    # 0 = foot, 1 = top
        z = bot + (top - bot) * h
        layer = 0.35 * math.sin(z * 2.2 + 0.7 * math.sin(a * 5)) + 0.25 * (1 if int(z * 1.3) % 2 else -1)   # lava-flow steps
        nn = noise.noise(Vector((a * 4.0, z * 0.35, 0.3))) * 0.9 + noise.noise(Vector((a * 14, z * 1.4, 1.7))) * 0.25
        r = RAD + layer + nn + 1.2 * (h ** 3)                            # the top leans back a little
        p = centre + dirv * r; p.z = z
        row.append(bm.verts.new(p))
        wet_l.append(max(0.0, 1.0 - abs(a) / 0.45) * (1.0 - 0.6 * h))
    grid.append(row)
for i in range(NA):
    for j in range(NV):
        bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
mw = bpy.data.meshes.new("BAY_FallWall"); bm.to_mesh(mw); bm.free(); mw.shade_smooth()
at = mw.attributes.new("wet", 'FLOAT', 'POINT'); at.data.foreach_set("value", wet_l); mw.materials.append(ROCK)
wall = bpy.data.objects.new("BAY_FallWall", mw); bpy.data.collections["BAY_TERRAIN"].objects.link(wall)
# no solidify modifier: it would extrude toward the viewer and swallow the falling water; the back is buried in the hillside

# ---------------------------------------------------------------- the falling sheet
bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); NF, NW = 60, 10
rows = []
for j in range(NF + 1):
    t_ = j / NF; drop = DROP * t_
    fwd = 0.9 * math.sqrt(max(drop, 0.0) * 2 / 9.81) * 1.1              # horizontal throw from the lip
    width = 1.5 + 2.4 * t_ ** 1.3 + 0.5 * math.sin(t_ * 7.0) * t_          # spreads and wavers as it falls
    row = []
    for k in range(NW + 1):
        a = k / NW - 0.5
        jit = noise.noise(Vector((a * 3, t_ * 6, 0.5))) * 0.5 * t_ + noise.noise(Vector((a * 9, t_ * 14, 2.5))) * 0.12
        p = lip + u * (fwd + 2.4) + v * (a * width) + Vector((0, 0, -drop + 0.05)) + u * jit
        row.append(bm.verts.new(p))
    rows.append(row)
for j in range(NF):
    for k in range(NW):
        f = bm.faces.new((rows[j][k], rows[j][k + 1], rows[j + 1][k + 1], rows[j + 1][k]))
        for lp, (a, b) in zip(f.loops, ((k / NW, j / NF), ((k + 1) / NW, j / NF), ((k + 1) / NW, (j + 1) / NF), (k / NW, (j + 1) / NF))):
            lp[uvl].uv = (a, b)
mc = bpy.data.meshes.new("BAY_FallCurtain"); bm.to_mesh(mc); bm.free(); mc.shade_smooth(); mc.materials.append(FW)
curtain = bpy.data.objects.new("BAY_FallCurtain", mc); CW.objects.link(curtain)
sd = curtain.modifiers.new("thick", 'SOLIDIFY'); sd.thickness = 0.25; sd.offset = 0.0

# ---------------------------------------------------------------- plunge pool + spray
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, radius=4.2, segments=64); mp_ = bpy.data.meshes.new("BAY_FallPool"); bm.to_mesh(mp_); bm.free()
pool = bpy.data.objects.new("BAY_FallPool", mp_); CW.objects.link(pool); mp_.materials.append(bpy.data.materials["BAY_StreamMat"])
pool.location = lip + u * 3.5 + Vector((0, 0, -DROP + 0.45)); pool.scale = (1.0, 1.35, 1.0)
pool.rotation_euler = (0, 0, math.atan2(u.y, u.x))
for nm, vals in (("steep", 0.6), ("dist", 0.0), ("across", 0.0)):
    a_ = mp_.attributes.new(nm, 'FLOAT', 'POINT'); a_.data.foreach_set("value", [vals] * len(mp_.vertices))
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0); ms_ = bpy.data.meshes.new("BAY_FallSpray"); bm.to_mesh(ms_); bm.free()
spray = bpy.data.objects.new("BAY_FallSpray", ms_); CW.objects.link(spray); spray.visible_shadow = False
spray.location = lip + u * 3.8 + Vector((0, 0, -DROP + 2.0)); spray.scale = (5.5, 5.5, 4.0)
ms_.materials.append(bpy.data.materials["BAY_FallMistMat"])
AQ = f"{R}/assets/aquatiq_full/blends"
for o in [o for o in bpy.data.objects if o.name.startswith("BAY_FallAQ")]:
    bpy.data.objects.remove(o, do_unlink=True)
def aq_get(path, name):
    o = bpy.data.objects.get(name)
    if o is None:
        with bpy.data.libraries.load(f"{AQ}/{path}", link=False) as (src_, dst_):
            dst_.objects = [n for n in src_.objects if n == name]
        o = dst_.objects[0]
    return o
mist_up = aq_get("models/effects/aq_Effect_Mist-up-1_A.blend", "aq_Effect_Mist-up-1_A")
spray_src = aq_get("models/effects/aq_Effect_Spray-single-1_A.blend", "aq_Effect_Spray-single-1_A")
for k, (off_s, off_t, sc_) in enumerate(((3.2, 0.0, 2.6), (4.5, -1.6, 2.0), (4.2, 1.7, 2.2))):
    o = bpy.data.objects.new(f"BAY_FallAQMist{k}", mist_up.data); CW.objects.link(o)
    o.location = lip + u * off_s + v * off_t + Vector((0, 0, -DROP + 0.5)); o.scale = (sc_, sc_, sc_); o.rotation_euler = (0, 0, math.atan2(u.y, u.x) + k)
for k, off_t in enumerate(()):                                          # spray cards read as wires edge-on: not used
    o = bpy.data.objects.new(f"BAY_FallAQSpray{k}", spray_src.data); CW.objects.link(o)
    o.location = lip + u * 2.6 + v * off_t + Vector((0, 0, -DROP * 0.5)); o.scale = (1.5, 1.5, 2.2); o.rotation_euler = (0, 0, math.atan2(v.y, v.x))
old = bpy.data.objects.get("BAY_FallMist")
if old:
    old.hide_render = True                                              # b26's generic mist gives way to BAY_FallSpray
print("waterfall: lip", tuple(round(c, 1) for c in lip), "drop %.1f m, pool z %.1f" % (DROP, z_pool))
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
