"""Downwash spray (runtime, exec'd by stage_lib only for shots with the key spray=<rig key>; the .blend is not changed).
A4: the lander skims the lagoon; its belly thrusters blow a ring of mist off the water that rolls outward under it.
BAY_Downwash: a flat volume disc (r 11 m, 3.5 m high) that rides under the flying rig at the water (Copy Location x/y
only, z stays at the surface), density = a ring (thin at the centre where the jet hits, thick at 3-6 m, fading out by
11 m) x height falloff x noise that streams outward with time (polar coords: radius - speed * t). Backlit forward
scatter so it glows against the sun. downwash(rig_key_or_None) is called by b40 per shot."""
import bpy, bmesh, math


def _downwash_obj():
    o = bpy.data.objects.get("BAY_Downwash")
    if o is not None:
        return o
    me = bpy.data.meshes.new("BAY_Downwash"); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=11.0, radius2=11.0, depth=3.5)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 1.75 - 0.4))          # from 0.4 m under the surface to 3.1 m above
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("BAY_Downwash", me)
    (bpy.data.collections.get("BAY_WATER") or bpy.context.scene.collection).objects.link(o)
    m = bpy.data.materials.new("BAY_DownwashMat"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new

    def mth(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else L(x, n.inputs[i]))
        return n.outputs[0]
    co = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L(co.outputs["Object"], sp.inputs[0])
    tv = N.new("ShaderNodeValue"); tv.name = "DOWNWASH_T"                    # scene seconds (a simple-expression driver)
    fc = tv.outputs[0].driver_add("default_value"); fc.driver.type = 'SCRIPTED'; fc.driver.expression = "frame / 24.0"
    r = mth('SQRT', mth('ADD', mth('MULTIPLY', sp.outputs["X"], sp.outputs["X"]), mth('MULTIPLY', sp.outputs["Y"], sp.outputs["Y"])))
    ang = mth('ARCTAN2', sp.outputs["Y"], sp.outputs["X"])
    ring_in = N.new("ShaderNodeMapRange"); L(r, ring_in.inputs["Value"]); ring_in.inputs["From Min"].default_value = 0.8; ring_in.inputs["From Max"].default_value = 3.5
    ring_in.inputs["To Min"].default_value = 0.25; ring_in.interpolation_type = 'SMOOTHSTEP'
    ring_out = N.new("ShaderNodeMapRange"); L(r, ring_out.inputs["Value"]); ring_out.inputs["From Min"].default_value = 5.5; ring_out.inputs["From Max"].default_value = 11.0
    ring_out.inputs["To Min"].default_value = 1.0; ring_out.inputs["To Max"].default_value = 0.0; ring_out.interpolation_type = 'SMOOTHSTEP'
    hz = N.new("ShaderNodeMapRange"); L(sp.outputs["Z"], hz.inputs["Value"])            # rises with the radius (the roll)
    L(mth('ADD', 0.6, mth('MULTIPLY', r, 0.12)), hz.inputs["From Max"]); hz.inputs["From Min"].default_value = 0.0
    hz.inputs["To Min"].default_value = 1.0; hz.inputs["To Max"].default_value = 0.0; hz.interpolation_type = 'SMOOTHSTEP'
    pc = N.new("ShaderNodeCombineXYZ")                                     # polar: streams outward at 6 m/s, swirls a little
    L(mth('SUBTRACT', mth('MULTIPLY', r, 0.55), mth('MULTIPLY', tv.outputs[0], 3.3)), pc.inputs["X"])
    L(mth('MULTIPLY', mth('ADD', ang, mth('MULTIPLY', tv.outputs[0], 0.15)), 2.4), pc.inputs["Y"])
    L(mth('MULTIPLY', sp.outputs["Z"], 1.2), pc.inputs["Z"])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '3D'; nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 5.0; nz.inputs["Roughness"].default_value = 0.6; L(pc.outputs[0], nz.inputs["Vector"])
    nm = N.new("ShaderNodeMapRange"); L(nz.outputs["Fac"], nm.inputs["Value"]); nm.inputs["From Min"].default_value = 0.46; nm.inputs["From Max"].default_value = 0.66
    dens = mth('MULTIPLY', mth('MULTIPLY', mth('MULTIPLY', ring_in.outputs[0], ring_out.outputs[0]), hz.outputs[0]), nm.outputs[0])
    gain = N.new("ShaderNodeValue"); gain.name = "DOWNWASH_GAIN"; gain.outputs[0].default_value = 0.8
    pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0.92, 0.95, 0.97, 1); pv.inputs["Anisotropy"].default_value = 0.45
    L(mth('MULTIPLY', dens, gain.outputs[0]), pv.inputs["Density"])
    L(pv.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Volume"])
    o.data.materials.append(m); o.visible_shadow = False; o.hide_render = True; o.hide_viewport = True
    return o


def downwash(rig_key):
    """show the spray under the given flying rig (or hide it): x/y follow the rig, z stays at the water"""
    o = _downwash_obj()
    o.constraints.clear()
    if not rig_key or RIG.get(rig_key) is None:
        o.hide_render = True; o.hide_viewport = True; return
    c = o.constraints.new('COPY_LOCATION'); c.target = RIG[rig_key]; c.use_z = False
    o.location = (0.0, 0.0, 0.0); o.hide_render = False; o.hide_viewport = False
    print("downwash: spray under", rig_key, flush=True)


_downwash_obj()
print("downwash_fix: BAY_Downwash ready (shots with spray=<rig>)")
