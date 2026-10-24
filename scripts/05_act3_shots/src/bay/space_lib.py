"""Shared builders for the Act 3 space shots (A1 arrival, F3 relay probe). Factory-startup Blender, own .blend files in
work/space/ (never the valley file). Same giant as the valley sky (planet_tex.py map + ring strip), a vacuum look: hard
sun, black shadows, planet-shine fill, thin lit-limb atmosphere rims, sparse stars (exposure is set for the planet, so
stars stay faint, as in real orbital photography). Renders RAW (no glare / grain: DaVinci). CPU by default so the GPU
animatic queue is never disturbed (env DEVICE=GPU to override)."""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Euler
R = "~/Movies/NAIWA_BEYOND"; PT = f"{R}/assets/planet_tex"


def setup_scene(spp=32, pct=40, threads=8):
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc.render.engine = 'CYCLES'; sc.cycles.device = os.environ.get("DEVICE", "CPU"); sc.cycles.samples = spp
    sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
    sc.render.threads_mode = 'FIXED'; sc.render.threads = threads
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 804, pct
    sc.render.fps = 24; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'
    sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 16; sc.render.film_transparent = False
    return sc


def _mth(N, L, op, a, b=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else L(x, n.inputs[i]))
    return n.outputs[0]


def stars(sc, gain=1.0):
    """Sparse point stars (pixel-sized at the final resolution), random colour temperature, a faint galactic band."""
    w = bpy.data.worlds.new("SPACE_World"); sc.world = w; nt = w.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    dirv = N.new("ShaderNodeTexCoord").outputs["Generated"]
    acc = None
    for k, (scale, size, g) in enumerate(((140.0, 0.045, 40.0), (330.0, 0.035, 14.0), (800.0, 0.028, 5.0))):
        vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = scale; L(dirv, vo.inputs["Vector"])
        pt = N.new("ShaderNodeMapRange"); L(vo.outputs["Distance"], pt.inputs["Value"]); pt.inputs["From Min"].default_value = size; pt.inputs["From Max"].default_value = 0.0
        sp = N.new("ShaderNodeSeparateColor"); L(vo.outputs["Color"], sp.inputs[0])
        s_ = _mth(N, L, 'MULTIPLY', _mth(N, L, 'MULTIPLY', pt.outputs["Result"], _mth(N, L, 'POWER', sp.outputs[0], 10.0)), g * gain)
        acc = s_ if acc is None else _mth(N, L, 'ADD', acc, s_)
        if k == 0:
            temp = N.new("ShaderNodeValToRGB"); L(sp.outputs[1], temp.inputs[0]); e = temp.color_ramp.elements
            e[0].color = (0.62, 0.74, 1.0, 1); e[1].color = (1.0, 0.70, 0.45, 1); e.new(0.5).color = (1.0, 0.97, 0.92, 1)
    band_axis = Vector((0.30, -0.25, 0.92)).normalized()
    dp = N.new("ShaderNodeVectorMath"); dp.operation = 'DOT_PRODUCT'; L(dirv, dp.inputs[0]); dp.inputs[1].default_value = band_axis
    bd = N.new("ShaderNodeMapRange"); bd.interpolation_type = 'SMOOTHSTEP'; L(_mth(N, L, 'ABSOLUTE', dp.outputs["Value"]), bd.inputs["Value"])
    bd.inputs["From Min"].default_value = 0.25; bd.inputs["From Max"].default_value = 0.0
    bn = N.new("ShaderNodeTexNoise"); bn.inputs["Scale"].default_value = 6.0; bn.inputs["Detail"].default_value = 10; L(dirv, bn.inputs["Vector"])
    se = N.new("ShaderNodeEmission"); L(temp.outputs["Color"], se.inputs["Color"]); L(acc, se.inputs["Strength"])
    be = N.new("ShaderNodeEmission"); be.inputs["Color"].default_value = (0.55, 0.60, 0.85, 1)
    L(_mth(N, L, 'MULTIPLY', _mth(N, L, 'MULTIPLY', bd.outputs["Result"], bn.outputs["Fac"]), 0.004 * gain), be.inputs["Strength"])
    ad = N.new("ShaderNodeAddShader"); L(se.outputs[0], ad.inputs[0]); L(be.outputs[0], ad.inputs[1])
    L(ad.outputs[0], N.new("ShaderNodeOutputWorld").inputs["Surface"])
    return w


def sphere(name, r, mat, seg=160, loc=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = loc
    return o


def rim_shell(name, body, r, color, sun_dir, width=0.012, strength=1.0):
    """Thin lit-limb atmosphere: a slightly larger transparent shell glowing at grazing angles on the sun side only."""
    m = bpy.data.materials.new(name + "Mat"); t = m.node_tree; t.nodes.clear(); N, L = t.nodes, t.links.new
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    graze = _mth(N, L, 'POWER', lw.outputs["Facing"], 3.0)
    geo = N.new("ShaderNodeNewGeometry")
    dp = N.new("ShaderNodeVectorMath"); dp.operation = 'DOT_PRODUCT'; L(geo.outputs["Normal"], dp.inputs[0]); dp.inputs[1].default_value = Vector(sun_dir).normalized()
    lit = N.new("ShaderNodeMapRange"); L(dp.outputs["Value"], lit.inputs["Value"]); lit.inputs["From Min"].default_value = -0.25; lit.inputs["From Max"].default_value = 0.35
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
    L(_mth(N, L, 'MULTIPLY', _mth(N, L, 'MULTIPLY', graze, lit.outputs["Result"]), strength), em.inputs["Strength"])
    tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L(tr.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
    L(ad.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])
    o = sphere(name, r * (1 + width), m, 160, body.location); o.visible_shadow = False
    return o


def giant(loc, r, rot_deg, spin_deg=0.0, sun_dir=(1, 0, 0)):
    """The valley sky's giant (giant_albedo_v1.png, same Mapping name SPACE_Spin) + ring strip + dust ring + rim."""
    gm = bpy.data.materials.new("SPACE_GiantMat"); t = gm.node_tree; t.nodes.clear(); M, LL = t.nodes, t.links.new
    tco = M.new("ShaderNodeTexCoord"); spin = M.new("ShaderNodeMapping"); spin.name = "SPACE_Spin"; LL(tco.outputs["Object"], spin.inputs["Vector"])
    spin.inputs["Rotation"].default_value = (0, 0, math.radians(spin_deg))
    tex = M.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(f"{PT}/giant_albedo_v1.png", check_existing=True)
    tex.projection = 'SPHERE'; tex.interpolation = 'Cubic'; LL(spin.outputs[0], tex.inputs["Vector"])
    lw = M.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    mx = M.new("ShaderNodeMix"); mx.data_type = 'RGBA'; LL(_mth(M, LL, 'POWER', lw.outputs["Facing"], 4.0), mx.inputs[0])
    LL(tex.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (0.30, 0.25, 0.22, 1)
    bs = M.new("ShaderNodeBsdfPrincipled"); LL(mx.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 1.0
    bs.inputs["Specular IOR Level"].default_value = 0.0
    # storms on the night side: rare lightning flashes (emission keyed by the shot)
    ln = M.new("ShaderNodeTexVoronoi"); ln.inputs["Scale"].default_value = 9.0; LL(tco.outputs["Object"], ln.inputs["Vector"]); ln.name = "SPACE_Lightning"
    lp = M.new("ShaderNodeMapRange"); LL(ln.outputs["Distance"], lp.inputs["Value"]); lp.inputs["From Min"].default_value = 0.06; lp.inputs["From Max"].default_value = 0.0
    lsc = M.new("ShaderNodeSeparateColor"); LL(ln.outputs["Color"], lsc.inputs[0])
    lk = M.new("ShaderNodeValue"); lk.name = "SPACE_LightningGain"; lk.outputs[0].default_value = 0.0
    lstr = _mth(M, LL, 'MULTIPLY', _mth(M, LL, 'MULTIPLY', lp.outputs["Result"], _mth(M, LL, 'GREATER_THAN', lsc.outputs[0], 0.93)), lk.outputs[0])
    le = M.new("ShaderNodeEmission"); le.inputs["Color"].default_value = (0.75, 0.82, 1.0, 1); LL(lstr, le.inputs["Strength"])
    ad = M.new("ShaderNodeAddShader"); LL(bs.outputs[0], ad.inputs[0]); LL(le.outputs[0], ad.inputs[1])
    LL(ad.outputs[0], M.new("ShaderNodeOutputMaterial").inputs["Surface"])
    g = sphere("SPACE_Giant", r, gm, 256, loc); g.rotation_euler = Euler([math.radians(a) for a in rot_deg])
    # main rings from the strip (radius 1.32 .. 2.25 R), lit face diffuse + forward-scattering translucency
    rm = bpy.data.materials.new("SPACE_RingMat"); t = rm.node_tree; t.nodes.clear(); M, LL = t.nodes, t.links.new
    tco = M.new("ShaderNodeTexCoord"); vl = M.new("ShaderNodeVectorMath"); vl.operation = 'LENGTH'; LL(tco.outputs["Object"], vl.inputs[0])
    uu = M.new("ShaderNodeMapRange"); uu.inputs["From Min"].default_value = 1.32 * r; uu.inputs["From Max"].default_value = 2.25 * r; LL(vl.outputs["Value"], uu.inputs["Value"])
    cx = M.new("ShaderNodeCombineXYZ"); LL(uu.outputs["Result"], cx.inputs["X"]); cx.inputs["Y"].default_value = 0.5
    rt = M.new("ShaderNodeTexImage"); rt.image = bpy.data.images.load(f"{PT}/giant_ring_v1.png", check_existing=True); rt.extension = 'EXTEND'
    rt.interpolation = 'Cubic'; LL(cx.outputs[0], rt.inputs["Vector"])
    tint = M.new("ShaderNodeMix"); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1.0
    LL(rt.outputs["Color"], tint.inputs[6]); tint.inputs[7].default_value = (1.0, 0.93, 0.82, 1)
    boost = M.new("ShaderNodeVectorMath"); boost.operation = 'SCALE'; LL(tint.outputs[2], boost.inputs[0]); boost.inputs["Scale"].default_value = 3.2
    df = M.new("ShaderNodeBsdfDiffuse"); LL(boost.outputs[0], df.inputs["Color"])
    tl = M.new("ShaderNodeBsdfTranslucent"); LL(boost.outputs[0], tl.inputs["Color"])
    m1 = M.new("ShaderNodeMixShader"); m1.inputs[0].default_value = 0.4; LL(df.outputs[0], m1.inputs[1]); LL(tl.outputs[0], m1.inputs[2])
    tr = M.new("ShaderNodeBsdfTransparent"); m2 = M.new("ShaderNodeMixShader")
    LL(_mth(M, LL, 'MINIMUM', _mth(M, LL, 'POWER', rt.outputs["Alpha"], 0.7), 0.95), m2.inputs[0]); LL(tr.outputs[0], m2.inputs[1]); LL(m1.outputs[0], m2.inputs[2])
    LL(m2.outputs[0], M.new("ShaderNodeOutputMaterial").inputs["Surface"])
    bm = bmesh.new(); seg = 720; vin, vout = [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        vin.append(bm.verts.new((1.32 * r * math.cos(a), 1.32 * r * math.sin(a), 0))); vout.append(bm.verts.new((2.25 * r * math.cos(a), 2.25 * r * math.sin(a), 0)))
    for k in range(seg):
        bm.faces.new((vin[k], vout[k], vout[(k + 1) % seg], vin[(k + 1) % seg]))
    me = bpy.data.meshes.new("SPACE_Ring"); bm.to_mesh(me); bm.free(); me.materials.append(rm)
    ring = bpy.data.objects.new("SPACE_Ring", me); bpy.context.scene.collection.objects.link(ring)
    ring.location = loc; ring.rotation_euler = g.rotation_euler
    return g, ring, None, spin


def ocean_moon(loc, r, sun_dir, rot_deg=(20, 0, 30)):
    """Our destination: a mostly-ocean moon, teal-green / violet-brown land (the valley palette from orbit), white cloud
    swirls, a thin blue atmosphere rim, sun glint on the sea."""
    mm = bpy.data.materials.new("SPACE_MoonMat"); t = mm.node_tree; t.nodes.clear(); M, LL = t.nodes, t.links.new
    tco = M.new("ShaderNodeTexCoord")
    land = M.new("ShaderNodeTexNoise"); land.inputs["Scale"].default_value = 1.6 / r * 4; land.inputs["Detail"].default_value = 14
    land.inputs["Roughness"].default_value = 0.62; LL(tco.outputs["Object"], land.inputs["Vector"])
    lm = M.new("ShaderNodeMapRange"); LL(land.outputs["Fac"], lm.inputs["Value"]); lm.inputs["From Min"].default_value = 0.585; lm.inputs["From Max"].default_value = 0.6
    lt = M.new("ShaderNodeTexNoise"); lt.inputs["Scale"].default_value = 9.0 / r * 4; lt.inputs["Detail"].default_value = 8; LL(tco.outputs["Object"], lt.inputs["Vector"])
    lc = M.new("ShaderNodeMix"); lc.data_type = 'RGBA'; LL(lt.outputs["Fac"], lc.inputs[0]); lc.inputs[6].default_value = (0.05, 0.13, 0.11, 1); lc.inputs[7].default_value = (0.16, 0.10, 0.13, 1)
    sea = M.new("ShaderNodeMix"); sea.data_type = 'RGBA'; LL(lm.outputs["Result"], sea.inputs[0]); sea.inputs[6].default_value = (0.006, 0.03, 0.08, 1); LL(lc.outputs[2], sea.inputs[7])
    cl = M.new("ShaderNodeTexNoise"); cl.inputs["Scale"].default_value = 3.0 / r * 4; cl.inputs["Detail"].default_value = 12; cl.inputs["Distortion"].default_value = 2.2
    LL(tco.outputs["Object"], cl.inputs["Vector"])
    cm = M.new("ShaderNodeMapRange"); LL(cl.outputs["Fac"], cm.inputs["Value"]); cm.inputs["From Min"].default_value = 0.52; cm.inputs["From Max"].default_value = 0.72
    cc = M.new("ShaderNodeMix"); cc.data_type = 'RGBA'; LL(cm.outputs["Result"], cc.inputs[0]); LL(sea.outputs[2], cc.inputs[6]); cc.inputs[7].default_value = (0.9, 0.92, 0.95, 1)
    rough = M.new("ShaderNodeMix"); rough.data_type = 'FLOAT'; LL(_mth(M, LL, 'MAXIMUM', lm.outputs["Result"], cm.outputs["Result"]), rough.inputs[0])
    rough.inputs[2].default_value = 0.18; rough.inputs[3].default_value = 0.95
    bs = M.new("ShaderNodeBsdfPrincipled"); LL(cc.outputs[2], bs.inputs["Base Color"]); LL(rough.outputs[0], bs.inputs["Roughness"])
    LL(bs.outputs[0], M.new("ShaderNodeOutputMaterial").inputs["Surface"])
    mo = sphere("SPACE_Moon", r, mm, 160, loc); mo.rotation_euler = Euler([math.radians(a) for a in rot_deg])
    rim = rim_shell("SPACE_MoonRim", mo, r, (0.35, 0.62, 1.0), sun_dir, 0.035, 0.6)
    return mo, rim


def sun(direction, energy=4.0, angle_deg=0.53):
    """direction = where the light travels TO (from the sun toward the scene)."""
    s = bpy.data.objects.new("SPACE_Sun", bpy.data.lights.new("SPACE_Sun", 'SUN')); bpy.context.scene.collection.objects.link(s)
    s.data.energy = energy; s.data.angle = math.radians(angle_deg); s.data.color = (1.0, 0.97, 0.92)
    s.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()
    return s


def fill(direction, energy, color, name="SPACE_PlanetShine"):
    f = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN')); bpy.context.scene.collection.objects.link(f)
    f.data.energy = energy; f.data.angle = math.radians(12); f.data.color = color
    f.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler(); f.visible_shadow = False
    return f


def link_light_to(light_obj, objs, cname):
    c = bpy.data.collections.get(cname) or bpy.data.collections.new(cname)
    for o in objs:
        if o.name not in c.objects:
            c.objects.link(o)
    light_obj.light_linking.receiver_collection = c


def ship():
    """Append the closed Lotus lander (b41a_ship_lib.py). Returns (root, glow value node). Root forward = +Y, up = +Z,
    15 m long. Its burner glow animation is cleared; the shot keys EngineGlow itself."""
    p = f"{R}/work/space/lotus_ship.blend"
    with bpy.data.libraries.load(p) as (df, dt):
        dt.objects = df.objects
    for o in dt.objects:
        bpy.context.scene.collection.objects.link(o)
    root = bpy.data.objects["BAY_RIG_L3_Ship_Closed"]; root.animation_data_clear()
    for o in dt.objects:
        o.animation_data_clear()
    for m in bpy.data.materials:
        if m.node_tree and m.node_tree.animation_data:
            m.node_tree.animation_data_clear()
    burn = bpy.data.materials["M_ShipBurn"].node_tree.nodes["EngineGlow"]
    return root, burn
