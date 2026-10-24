"""PRE for Act 1 Dust shots: the storm wall and the distant blowing sand are a STILL backdrop image (DU_PlateM:
tex/gpt/gpt_dustworld_plate.png, DU_PlateRevM: tex/gpt3/23_dust_plate_reverse.png) on a 3 km plane, so on its own the
storm never moves. In memory only, both materials get a FLOW-MAP: two samples of the plate,
each displaced along a slowly changing flow field by a phase that runs 0 -> 1 every PERIOD frames, half a cycle
apart, cross-faded so neither reset is ever visible. Flow: the wall churns up and toward the left (rolling forward),
a band at the horizon streams sideways (sand blowing along the ground); below the horizon nothing moves (the 3D
ground covers it anyway). The whole plate also grows ~5 % over the act (the storm closing in).
env: SF_STRENGTH (UV units per cycle, default 0.009), SF_PERIOD (frames, default 96), SF_GROW (default 0.05)."""
import bpy, os
S = float(os.environ.get("SF_STRENGTH", "0.009")); P = float(os.environ.get("SF_PERIOD", "96")); G = float(os.environ.get("SF_GROW", "0.05"))
F0, F1 = 113.0, 960.0
SPEC = {"DU_PlateM": dict(h0=0.53, h1=0.60, band=(0.50, 0.57), bias=(-0.20, 0.45), centre=(0.62, 0.53)),     # wall on the right
        "DU_PlateRevM": dict(h0=0.40, h1=0.48, band=(0.36, 0.43), bias=(-0.35, 0.15), centre=(0.5, 0.38))}   # haze / horizon


def build(m, sp):
    nt = m.node_tree; N, L = nt.nodes, nt.links.new
    img = next(n for n in N if n.type == 'TEX_IMAGE'); emi = next(n for n in N if n.type == 'EMISSION')
    tc = next(n for n in N if n.type == 'TEX_COORD')
    if nt.get("storm_flow"):
        return
    fr = N.new("ShaderNodeValue"); fr.name = "SF_FRAME"
    d = fr.outputs[0].driver_add("default_value"); d.driver.type = 'SCRIPTED'; d.driver.expression = "frame"

    def m_(op, a, b=None, clamp=False):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L(x, n.inputs[i])
        return n.outputs[0]

    def v_(op, a, b=None, sc=None):
        n = N.new("ShaderNodeVectorMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, tuple):
                n.inputs[i].default_value = x
            else:
                L(x, n.inputs[i])
        if sc is not None:
            if isinstance(sc, (int, float)):
                n.inputs["Scale"].default_value = sc
            else:
                L(sc, n.inputs["Scale"])
        return n.outputs[0] if op != 'DOT_PRODUCT' else n.outputs[1]

    uv = tc.outputs["UV"]
    # the storm closes in: scale about the wall's foot over the act
    k = m_('ADD', 1.0, m_('MULTIPLY', m_('DIVIDE', m_('SUBTRACT', fr.outputs[0], F0), F1 - F0, ), G))
    cen = sp["centre"] + (0.0,)
    uvz = v_('ADD', v_('SCALE', v_('SUBTRACT', uv, cen), None, m_('DIVIDE', 1.0, k)), cen)
    sep = N.new("ShaderNodeSeparateXYZ"); L(uvz, sep.inputs[0]); y = sep.outputs["Y"]
    # the flow field: turbulent 4D noise drifting in time + the rolling bias, masked above the horizon
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'; nz.inputs["Scale"].default_value = 3.2
    nz.inputs["Detail"].default_value = 2.0; nz.inputs["Roughness"].default_value = 0.55
    L(v_('MULTIPLY', uvz, (2.4, 1.0, 1.0)), nz.inputs["Vector"]); L(m_('DIVIDE', fr.outputs[0], P * 6.0), nz.inputs["W"])
    turb = v_('SCALE', v_('SUBTRACT', nz.outputs["Color"], (0.5, 0.5, 0.5)), None, 1.6)
    bx, by = sp["bias"]
    wall = v_('ADD', turb, (bx, by, 0.0))
    hm = N.new("ShaderNodeMapRange"); hm.interpolation_type = 'SMOOTHSTEP'; L(y, hm.inputs["Value"])
    hm.inputs["From Min"].default_value = sp["h0"]; hm.inputs["From Max"].default_value = sp["h1"]
    b0, b1 = sp["band"]                                                  # the horizon band: sand streaming sideways
    bm = N.new("ShaderNodeMapRange"); bm.interpolation_type = 'SMOOTHSTEP'; L(y, bm.inputs["Value"])
    bm.inputs["From Min"].default_value = b0; bm.inputs["From Max"].default_value = (b0 + b1) / 2
    bm2 = N.new("ShaderNodeMapRange"); bm2.interpolation_type = 'SMOOTHSTEP'; L(y, bm2.inputs["Value"])
    bm2.inputs["From Min"].default_value = b1; bm2.inputs["From Max"].default_value = (b0 + b1) / 2
    band = m_('MULTIPLY', bm.outputs[0], bm2.outputs[0])
    side = v_('ADD', v_('SCALE', turb, None, 0.4), (-1.0, 0.0, 0.0))
    flow = v_('ADD', v_('SCALE', wall, None, hm.outputs[0]), v_('SCALE', side, None, band))
    pn = N.new("ShaderNodeTexNoise"); pn.inputs["Scale"].default_value = 1.7; pn.inputs["Detail"].default_value = 0.0   # a STATIC
    L(uvz, pn.inputs["Vector"])                                          # phase offset per region: the cross-fade pulse is
    tph = m_('ADD', m_('DIVIDE', fr.outputs[0], P), m_('MULTIPLY', pn.outputs["Fac"], 3.0))   # never in sync over the wall
    ph0 = m_('FRACT', tph); ph1 = m_('FRACT', m_('ADD', tph, 0.5))
    uv0 = v_('SUBTRACT', uvz, v_('SCALE', flow, None, m_('MULTIPLY', ph0, S)))
    uv1 = v_('SUBTRACT', uvz, v_('SCALE', flow, None, m_('MULTIPLY', ph1, S)))
    img2 = N.new("ShaderNodeTexImage"); img2.image = img.image; img2.extension = img.extension; img2.interpolation = img.interpolation
    L(uv0, img.inputs["Vector"]); L(uv1, img2.inputs["Vector"])
    w = m_('ABSOLUTE', m_('DIVIDE', m_('SUBTRACT', 0.5, ph0), 0.5))     # 1 at ph0 = 0 / 1 (layer 0 resetting), 0 at 0.5
    mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; L(w, mx.inputs[0]); L(img.outputs["Color"], mx.inputs[6]); L(img2.outputs["Color"], mx.inputs[7])
    L(mx.outputs[2], emi.inputs["Color"])
    nt["storm_flow"] = True


for mn, sp in SPEC.items():
    m = bpy.data.materials.get(mn)
    if m is not None and m.use_nodes:
        build(m, sp)
print("storm flow: plates animated", list(SPEC), "S", S, "P", P, "G", G, flush=True)
