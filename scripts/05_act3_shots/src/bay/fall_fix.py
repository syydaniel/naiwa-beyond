"""Waterfall look (runtime, exec'd by stage_lib; fall_look(s) is called by b40 for shots with fall_mist / fall_light).
Keeps the falls from reading as a flat warm haze (a dense, static spray volume, a mist sphere that swallows the camera,
a uniform white creek and a spot that lights everything evenly from the camera side):
- the spray noise drifts up and churns (4D noise on a clock: 1 unit per second, like BAY_FallClock);
- the downstream mist sphere (BAY_FallMist, which the camera stands in) gets its own, much thinner copy of the material;
- the creek / pool foam only where it is really steep (fewer, broken white streaks on dark water) in the fall shots;
- the warm spot can be aimed per shot (fall_aim, fall_cone) so the gorge floor stays in cool shadow and only the upper
  spray glows (b40 reads those two keys)."""
import bpy


def _clock(nt, name):
    clk = nt.nodes.new("ShaderNodeValue"); clk.name = name
    clk.outputs[0].default_value = 0.0; clk.outputs[0].keyframe_insert("default_value", frame=1)
    clk.outputs[0].default_value = 100.0; clk.outputs[0].keyframe_insert("default_value", frame=2401)
    act = nt.animation_data.action
    for lay in act.layers:
        for stp in lay.strips:
            for cb in stp.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'LINEAR'
                    fc.extrapolation = 'LINEAR'
    return clk


def _mist_anim(m):
    if m is None or m.get("mist_anim_v1"):
        return False
    nt = m.node_tree; N, L = nt.nodes, nt.links.new
    nz = N.get("Noise Texture"); tc = N.get("Texture Coordinate")
    if nz is None or tc is None:
        return False
    clk = _clock(nt, "BAY_MistClock")
    mp = N.new("ShaderNodeMapping"); L(tc.outputs["Object"], mp.inputs["Vector"])
    cz = N.new("ShaderNodeCombineXYZ"); up = N.new("ShaderNodeMath"); up.operation = 'MULTIPLY'
    L(clk.outputs[0], up.inputs[0]); up.inputs[1].default_value = -0.07                  # pattern rises ~0.7 m/s
    L(up.outputs[0], cz.inputs["Z"]); L(cz.outputs[0], mp.inputs["Location"]); L(mp.outputs[0], nz.inputs["Vector"])
    nz.noise_dimensions = '4D'; ww = N.new("ShaderNodeMath"); ww.operation = 'MULTIPLY'
    L(clk.outputs[0], ww.inputs[0]); ww.inputs[1].default_value = 0.15; L(ww.outputs[0], nz.inputs["W"])   # and churns
    m["mist_anim_v1"] = True
    return True


MIST = bpy.data.materials.get("BAY_FallMistMat")
_mist_anim(MIST)
MIST_LOW = bpy.data.materials.get("BAY_FallMistLowMat")
if MIST is not None and MIST_LOW is None:
    MIST_LOW = MIST.copy(); MIST_LOW.name = "BAY_FallMistLowMat"
_fm = bpy.data.objects.get("BAY_FallMist")
if _fm is not None and MIST_LOW is not None and _fm.material_slots:
    _fm.material_slots[0].link = 'OBJECT'; _fm.material_slots[0].material = MIST_LOW
STREAM = bpy.data.materials.get("BAY_StreamMat")
_STREAM_FOAM = (0.35, 0.75)


def _plume():
    """spray rising above the lip, where the real sun (NW, behind the falls at 16 h) can reach it: a glowing haze over
    the top of the falls (forward scattering toward the gorge floor) that also softens the carved rim"""
    o = bpy.data.objects.get("BAY_FallPlume")
    if o is not None:
        return o
    import bmesh
    me = bpy.data.meshes.new("BAY_FallPlume"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new("BAY_FallPlumeMat"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    tc = N.new("ShaderNodeTexCoord"); clk = _clock(nt, "BAY_PlumeClock")
    mp = N.new("ShaderNodeMapping"); L(tc.outputs["Object"], mp.inputs["Vector"])
    cz = N.new("ShaderNodeCombineXYZ"); up = N.new("ShaderNodeMath"); up.operation = 'MULTIPLY'; L(clk.outputs[0], up.inputs[0]); up.inputs[1].default_value = -0.05
    L(up.outputs[0], cz.inputs["Z"]); L(cz.outputs[0], mp.inputs["Location"])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'; nz.inputs["Scale"].default_value = 1.8; nz.inputs["Detail"].default_value = 4.0
    L(mp.outputs[0], nz.inputs["Vector"]); ww = N.new("ShaderNodeMath"); ww.operation = 'MULTIPLY'; L(clk.outputs[0], ww.inputs[0]); ww.inputs[1].default_value = 0.1; L(ww.outputs[0], nz.inputs["W"])
    gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = 'SPHERICAL'; L(tc.outputs["Object"], gr.inputs["Vector"])
    a = N.new("ShaderNodeMath"); a.operation = 'MULTIPLY'; L(gr.outputs["Fac"], a.inputs[0]); L(nz.outputs["Fac"], a.inputs[1])
    k = N.new("ShaderNodeMath"); k.operation = 'MULTIPLY'; k.name = "PlumeDensity"; L(a.outputs[0], k.inputs[0]); k.inputs[1].default_value = 0.0
    pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (1.0, 0.97, 0.92, 1); pv.inputs["Anisotropy"].default_value = 0.6
    L(k.outputs[0], pv.inputs["Density"]); L(pv.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Volume"]); me.materials.append(m)
    o = bpy.data.objects.new("BAY_FallPlume", me); (bpy.data.collections.get("BAY_WATER") or bpy.context.scene.collection).objects.link(o)
    o.location = (283.2, 125.2, 39.0); o.scale = (11.0, 9.0, 7.0); o.visible_shadow = False
    return o


def fall_look(s):
    k = float(s.get("fall_mist", 0.0) or 0.0)
    if MIST is not None and k:
        MIST.node_tree.nodes["Math.001"].inputs[1].default_value = 0.5 * k
        if MIST_LOW is not None:
            MIST_LOW.node_tree.nodes["Math.001"].inputs[1].default_value = 0.5 * k * s.get("fall_mist_far", 0.3)
    pk = float(s.get("fall_plume", 0.0) or 0.0)                          # glowing spray over the lip (0 = none)
    if pk or bpy.data.objects.get("BAY_FallPlume"):
        po = _plume(); po.hide_render = not pk
        po.active_material.node_tree.nodes["PlumeDensity"].inputs[1].default_value = 0.06 * pk
    if STREAM is not None:
        mr = STREAM.node_tree.nodes.get("Map Range")
        if mr is not None:
            lo, hi = (0.58, 1.1) if (k or s.get("fall_light")) else _STREAM_FOAM
            mr.inputs["From Min"].default_value = lo; mr.inputs["From Max"].default_value = hi


print("fall_fix: mist drifts, far mist thinner, creek foam, plume per shot")
