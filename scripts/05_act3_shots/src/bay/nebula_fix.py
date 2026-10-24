"""Deep-space nebulae instead of the galactic band. Runtime patch of the BAY world (exec'd by stage_lib after night_fix;
the .blend is not changed).
Technique as in the usual procedural-nebula recipes (Creative Shrimp nebula course, Nebula Nodes / Nebula Forge docs):
on the view direction, a domain-warped fBm for the cloud body, ridged noise for the filaments, a third noise carved into
dark dust lanes, colour by emission lines (H-alpha rose-red, O III teal, a warm core), emission only, masked to a soft
patch of sky and faded with the night (BAY_Star_k = bay_night x horizon). Nebulae:
  Rose  (az 282, el 57, r 13 deg): rose / magenta with a teal heart, high in the west-north-west (F2's sky, away from the aurora and the giant);
  Veil  (az 330, el 52, r 18 deg, stretched): teal and rose filaments in the north-west (F2's sky, C3's first night);
  High  (az 10, el 58, r 16 deg, stretched): a faint violet / blue patch high in the north.
The galactic band (BAY_Star_bandem) is switched off. The same pass adds the aurora as a sky curtain (BAY_AuroraSky)."""
import bpy, math
from mathutils import Vector


def _dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


def _nebulae():
    w = bpy.data.scenes["BAY"].world; nt = w.node_tree
    if nt.get("nebula_v1") or "BAY_Star_tc" not in nt.nodes:
        return False
    N, L = nt.nodes, nt.links.new
    kb2 = N.get("BAY_Star_kb2")
    if kb2 is not None:
        kb2.inputs[1].default_value = 0.0                               # galactic band off
    kk = N.get("BAY_Star_kk")
    if kk is not None:
        kk.inputs[1].default_value = 1.4                                # stars x2.3: the deep layer must read behind the aurora
    for i, (rad, gain) in enumerate(((0.12, 1.2), (0.075, 0.55), (0.045, 0.28), (0.028, 0.14))):   # b33 builds 1/8 px stars,
        pt, sg = N.get(f"BAY_Star_pt{i}"), N.get(f"BAY_Star_s{i}")                                   # which average away: ~1-2 px here
        if pt is not None and sg is not None:
            pt.inputs["From Min"].default_value = rad; sg.inputs[1].default_value = gain
    out = next(n for n in N if n.bl_idname == 'ShaderNodeOutputWorld' and n.is_active_output)
    prev = out.inputs["Surface"].links[0].from_socket
    dv = N["BAY_Star_tc"].outputs["Generated"]; k = N["BAY_Star_k"].outputs[0]

    def M(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b, c)):
            if x is None:
                continue
            (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else L(x, n.inputs[i]))
        return n.outputs[0]

    def V(op, a, b):
        n = N.new("ShaderNodeVectorMath"); n.operation = op
        for i, x in enumerate((a, b)):
            (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (tuple, Vector)) else L(x, n.inputs[i]))
        return n.outputs["Vector"] if op != 'DOT_PRODUCT' else n.outputs["Value"]

    def noise(vec, scale, detail, rough, dist=0.0, dims='3D'):
        n = N.new("ShaderNodeTexNoise"); n.noise_dimensions = dims; L(vec, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough; n.inputs["Distortion"].default_value = dist
        return n

    def ramp(fac, stops):
        r = N.new("ShaderNodeValToRGB"); L(fac, r.inputs[0]); e = r.color_ramp.elements
        e[0].position, e[0].color = stops[0]; e[1].position, e[1].color = stops[-1]
        for p, c in stops[1:-1]:
            x = e.new(p); x.color = c
        return r.outputs["Color"]

    total = None
    for name, az, el, rad, stretch, off, pal, gain in (
            ("Rose", 282.0, 57.0, 13.0, (1.0, 1.0, 1.0), (3.1, -7.4, 5.2),
             [(0.0, (0.02, 0.0, 0.03, 1)), (0.35, (0.55, 0.05, 0.28, 1)), (0.62, (0.95, 0.30, 0.45, 1)), (0.82, (0.30, 0.85, 0.85, 1)), (1.0, (1.0, 0.92, 0.80, 1))], 0.050),
            ("Veil", 330.0, 52.0, 18.0, (1.0, 2.6, 1.0), (-8.3, 2.2, 11.9),
             [(0.0, (0.0, 0.01, 0.02, 1)), (0.4, (0.05, 0.40, 0.48, 1)), (0.7, (0.25, 0.85, 0.80, 1)), (0.88, (0.85, 0.30, 0.50, 1)), (1.0, (1.0, 0.85, 0.85, 1))], 0.040),
            ("High", 10.0, 58.0, 16.0, (1.6, 1.0, 1.0), (5.7, 9.1, -3.3),
             [(0.0, (0.0, 0.0, 0.02, 1)), (0.45, (0.18, 0.10, 0.45, 1)), (0.72, (0.55, 0.25, 0.70, 1)), (0.9, (0.35, 0.70, 0.90, 1)), (1.0, (0.95, 0.90, 1.0, 1))], 0.022)):
        c = _dir(az, el)
        d = V('DOT_PRODUCT', dv, c)
        mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = 'SMOOTHSTEP'; L(d, mr.inputs["Value"])
        mr.inputs["From Min"].default_value = math.cos(math.radians(rad)); mr.inputs["From Max"].default_value = math.cos(math.radians(rad * 0.25))
        mask = mr.outputs["Result"]
        p = V('ADD', V('MULTIPLY', dv, stretch), off)                     # this nebula's own region of noise space
        wn = noise(p, 2.2, 4.0, 0.5)                                      # domain warp: wisps and swirls
        warp = V('ADD', p, V('MULTIPLY', V('SUBTRACT', wn.outputs["Color"], (0.5, 0.5, 0.5)), (0.55, 0.55, 0.55)))
        body = noise(warp, 3.0, 8.0, 0.58, 0.6).outputs["Fac"]
        fil = noise(warp, 11.0, 10.0, 0.62).outputs["Fac"]
        ridge = M('POWER', M('SUBTRACT', 1.0, M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', fil, 2.0), 1.0))), 4.0)
        dust = noise(V('MULTIPLY', warp, (1.3, 1.3, 1.3)), 6.0, 8.0, 0.55).outputs["Fac"]
        dmr = N.new("ShaderNodeMapRange"); L(dust, dmr.inputs["Value"]); dmr.inputs["From Min"].default_value = 0.52; dmr.inputs["From Max"].default_value = 0.64
        lanes = M('SUBTRACT', 1.0, M('MULTIPLY', dmr.outputs["Result"], 0.85))
        bmr = N.new("ShaderNodeMapRange"); L(body, bmr.inputs["Value"]); bmr.inputs["From Min"].default_value = 0.42; bmr.inputs["From Max"].default_value = 0.78
        shape = M('MULTIPLY', M('POWER', bmr.outputs["Result"], 1.6), M('ADD', 0.35, M('MULTIPLY', ridge, 0.9)))
        dens = M('MULTIPLY', M('MULTIPLY', shape, lanes), mask)
        col = ramp(M('ADD', M('MULTIPLY', dens, 0.75), M('MULTIPLY', ridge, M('MULTIPLY', mask, 0.25))), pal)
        em = N.new("ShaderNodeEmission"); em.name = f"BAY_Nebula_{name}"; L(col, em.inputs["Color"])
        L(M('MULTIPLY', M('MULTIPLY', dens, k), gain), em.inputs["Strength"])
        if total is None:
            total = em.outputs[0]
        else:
            ad = N.new("ShaderNodeAddShader"); L(total, ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); total = ad.outputs[0]
    ad = N.new("ShaderNodeAddShader"); L(prev, ad.inputs[0]); L(total, ad.inputs[1]); L(ad.outputs[0], out.inputs["Surface"])
    # ---- the aurora as a sky curtain (the VDB volumes read as columns or fog sheets from the valley): an arc across the
    # northern sky, base el(az) = 24 + 8 sin(1.3 az + 0.7) deg with a slow wander, a sharp lower edge, vertical rays, green
    # at the edge -> magenta high up, a pink fringe under the edge; strength node BAY_AuroraSky (set per shot by aurora_gain)
    sep = N.new("ShaderNodeSeparateXYZ"); L(dv, sep.inputs[0])
    az = M('ARCTAN2', sep.outputs["X"], sep.outputs["Y"])                 # radians, 0 = north, clockwise
    el = M('ARCSINE', M('MINIMUM', M('MAXIMUM', sep.outputs["Z"], -1.0), 1.0))
    clk = N.get("BAY_SkyAuroraClock")
    if clk is None:
        clk = N.new("ShaderNodeValue"); clk.name = "BAY_SkyAuroraClock"
        clk.outputs[0].default_value = 0.0; clk.outputs[0].keyframe_insert("default_value", frame=1)
        clk.outputs[0].default_value = 100.0; clk.outputs[0].keyframe_insert("default_value", frame=2401)
        for lay in nt.animation_data.action.layers:
            for stp in lay.strips:
                for cb in stp.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = 'LINEAR'
                        fc.extrapolation = 'LINEAR'
    t = clk.outputs[0]
    cz = N.new("ShaderNodeCombineXYZ"); L(M('MULTIPLY', az, 1.3), cz.inputs["X"]); L(M('MULTIPLY', t, 0.02), cz.inputs["Y"])
    wn2 = noise(cz.outputs[0], 1.0, 2.0, 0.5).outputs["Fac"]
    base = M('ADD', M('ADD', M('ADD', 0.42, M('MULTIPLY', 0.12, M('SINE', M('ADD', M('MULTIPLY', az, 1.3), 0.7)))), M('MULTIPLY', 0.045, M('SINE', M('ADD', M('MULTIPLY', az, 5.1), M('MULTIPLY', t, 0.04))))), M('MULTIPLY', M('SUBTRACT', wn2, 0.5), 0.16))
    h = M('SUBTRACT', el, base)                                           # radians above the lower edge
    edge = N.new("ShaderNodeMapRange"); edge.interpolation_type = 'SMOOTHSTEP'; L(h, edge.inputs["Value"])
    edge.inputs["From Min"].default_value = -0.012; edge.inputs["From Max"].default_value = 0.006
    fade = M('EXPONENT', M('MULTIPLY', M('MAXIMUM', h, 0.0), -11.0))      # e-fold ~5 deg up the curtain
    cr = N.new("ShaderNodeCombineXYZ"); L(M('MULTIPLY', az, 55.0), cr.inputs["X"]); L(M('MULTIPLY', t, 0.15), cr.inputs["Y"])
    rays = noise(cr.outputs[0], 1.0, 3.0, 0.6).outputs["Fac"]
    rmr = N.new("ShaderNodeMapRange"); L(rays, rmr.inputs["Value"]); rmr.inputs["From Min"].default_value = 0.40; rmr.inputs["From Max"].default_value = 0.68
    cf = N.new("ShaderNodeCombineXYZ"); L(M('ADD', M('MULTIPLY', az, 4.0), M('MULTIPLY', el, 2.5)), cf.inputs["X"]); L(M('MULTIPLY', t, 0.05), cf.inputs["Y"])   # drapes lean and curve
    folds = noise(cf.outputs[0], 1.0, 2.0, 0.5).outputs["Fac"]
    fmr = N.new("ShaderNodeMapRange"); L(folds, fmr.inputs["Value"]); fmr.inputs["From Min"].default_value = 0.30; fmr.inputs["From Max"].default_value = 0.70; fmr.interpolation_type = 'SMOOTHSTEP'
    span = N.new("ShaderNodeMapRange"); span.interpolation_type = 'SMOOTHSTEP'; L(M('ABSOLUTE', M('SUBTRACT', az, 0.10)), span.inputs["Value"])
    span.inputs["From Min"].default_value = 1.15; span.inputs["From Max"].default_value = 0.55; span.inputs["To Min"].default_value = 0.0; span.inputs["To Max"].default_value = 1.0
    inten = M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', edge.outputs["Result"], fade), M('ADD', 0.15, M('MULTIPLY', rmr.outputs["Result"], 0.85))),
              M('MULTIPLY', M('ADD', 0.08, M('MULTIPLY', fmr.outputs["Result"], 0.92)), span.outputs["Result"]))
    hc = N.new("ShaderNodeMapRange"); L(h, hc.inputs["Value"]); hc.inputs["From Min"].default_value = -0.01; hc.inputs["From Max"].default_value = 0.30
    acol = ramp(hc.outputs["Result"], [(0.0, (0.85, 0.25, 0.65, 1)), (0.05, (0.25, 1.0, 0.45, 1)), (0.45, (0.18, 0.95, 0.55, 1)), (0.75, (0.55, 0.35, 0.75, 1)), (1.0, (0.75, 0.10, 0.35, 1))])
    gain = N.new("ShaderNodeValue"); gain.name = "BAY_AuroraSky"; gain.outputs[0].default_value = 0.0
    aem = N.new("ShaderNodeEmission"); aem.name = "BAY_AuroraSkyEm"; L(acol, aem.inputs["Color"])
    L(M('MULTIPLY', M('MULTIPLY', inten, N["BAY_Star_night"].outputs["Fac"]), gain.outputs[0]), aem.inputs["Strength"])
    ad2 = N.new("ShaderNodeAddShader"); L(out.inputs["Surface"].links[0].from_socket, ad2.inputs[0]); L(aem.outputs[0], ad2.inputs[1]); L(ad2.outputs[0], out.inputs["Surface"])
    bg = N.get("BAY_SkyBG")                                              # a deeper night: the sky glow down to 30 % at full night
    if bg is not None and not bg.inputs["Strength"].is_linked:            # (stars, nebulae, aurora keep their own emission)
        base = bg.inputs["Strength"].default_value
        L(M('MULTIPLY', M('SUBTRACT', 1.0, M('MULTIPLY', N["BAY_Star_night"].outputs["Fac"], 0.7)), base), bg.inputs["Strength"])
    nt["nebula_v1"] = True
    return True


print("nebula_fix:", "band off, nebulae Rose + Veil" if _nebulae() else "skipped")
