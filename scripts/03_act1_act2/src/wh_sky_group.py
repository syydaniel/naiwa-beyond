"""Shader node group WH_SKY: the cockpit sky looked up along a direction already in the sky's lookup frame (rotated by
pi - ship yaw). The static 16k equirect (tex/sky_cockpit_wh.exr) everywhere, the living window around the throat
(tex/wh_patch/p_####.exr: approach, flowing far side, swirl; src/wh_patch_seq.py) blended in with a feathered edge.
exec() this file; it defines wh_sky_group() (re-runnable, rebuilds the group)."""
import bpy, math
R_ = "~/Movies/NAIWA_BEYOND"
WF, HF, P, PX0, PY0 = 16384, 8192, 1400, 4096 - 700, 4232 - 700
PF0, PF1 = 1189, 1452


def wh_sky_group():
    ng = bpy.data.node_groups.get("WH_SKY")
    if ng is None:
        ng = bpy.data.node_groups.new("WH_SKY", 'ShaderNodeTree')
        ng.interface.new_socket("Vector", in_out='INPUT', socket_type='NodeSocketVector')
        ng.interface.new_socket("Color", in_out='OUTPUT', socket_type='NodeSocketColor')
    N, L = ng.nodes, ng.links.new
    N.clear()
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")

    def mth(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, s in enumerate((a, b, c)):
            if s is None:
                continue
            if isinstance(s, (int, float)):
                n.inputs[i].default_value = s
            else:
                L(s, n.inputs[i])
        return n.outputs[0]

    nv = N.new("ShaderNodeVectorMath"); nv.operation = 'NORMALIZE'; L(gi.outputs["Vector"], nv.inputs[0])
    env = N.new("ShaderNodeTexEnvironment"); env.interpolation = 'Cubic'
    env.image = bpy.data.images.load(f"{R_}/tex/sky_cockpit_wh.exr", check_existing=True); L(nv.outputs[0], env.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateXYZ"); L(nv.outputs[0], sep.inputs[0])
    # Blender's equirect: u = 0.5 - atan2(y, x) / 2pi, v = 0.5 + asin(z) / pi (bottom-up)
    u = mth('MULTIPLY_ADD', mth('ARCTAN2', sep.outputs["Y"], sep.outputs["X"]), -1.0 / (2 * math.pi), 0.5)
    v = mth('MULTIPLY_ADD', mth('ARCSINE', sep.outputs["Z"]), 1.0 / math.pi, 0.5)
    pu = mth('MULTIPLY_ADD', u, WF / P, -PX0 / P)                                 # (u * WF - X0) / P
    row = mth('MULTIPLY_ADD', v, -HF, HF)                                          # rows from the top
    pv = mth('MULTIPLY_ADD', row, -1.0 / P, 1.0 + PY0 / P)                         # 1 - (row - Y0) / P
    cmb = N.new("ShaderNodeCombineXYZ"); L(pu, cmb.inputs[0]); L(pv, cmb.inputs[1])
    tx = N.new("ShaderNodeTexImage"); tx.extension = 'CLIP'; tx.interpolation = 'Cubic'
    first = f"{R_}/tex/wh_patch/p_{PF0:04d}.exr"
    im = bpy.data.images.get("WH_PATCH")
    if im is None:
        im = bpy.data.images.load(first); im.name = "WH_PATCH"
    im.filepath = first; im.source = 'SEQUENCE'; im.colorspace_settings.name = 'Linear Rec.709'
    tx.image = im; iu = tx.image_user
    iu.frame_start = PF0; iu.frame_offset = PF0 - 1; iu.frame_duration = PF1 - PF0 + 1; iu.use_auto_refresh = True; iu.use_cyclic = False
    L(cmb.outputs[0], tx.inputs["Vector"])
    # feathered window: 0 at the edge, 1 inside 8 % of the window
    def ramp(x):
        r = N.new("ShaderNodeMapRange"); r.interpolation_type = 'SMOOTHSTEP'; L(x, r.inputs["Value"])
        r.inputs["From Min"].default_value = 0.0; r.inputs["From Max"].default_value = 0.08; return r.outputs[0]
    m = mth('MULTIPLY', mth('MULTIPLY', ramp(pu), ramp(mth('SUBTRACT', 1.0, pu))), mth('MULTIPLY', ramp(pv), ramp(mth('SUBTRACT', 1.0, pv))))
    mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'; L(m, mix.inputs[0])
    L(env.outputs["Color"], mix.inputs[6]); L(tx.outputs["Color"], mix.inputs[7])
    L(mix.outputs[2], go.inputs["Color"])
    return ng
