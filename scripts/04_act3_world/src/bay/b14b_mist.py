"""彼岸谷 valley mist (volumetric fog with Tyndall shafts): a volume box over the valley floor and the lagoon (the hero zone +
margin, sea level .. 180 m). Density = MIST * D0 * exp(-z / HM) * patch: layered radiation fog that hugs the water and the
flats and thins upward, broken into banks and holes by a two-scale noise that drifts with the wind (location keyed, linear,
like the clouds). Strong forward scattering (anisotropy 0.65): it glows toward the sun and shows shafts wherever trees,
ridges or clouds cut the sunlight (Tyndall). Strength per shot = scene property "bay_mist" (0 none .. 1 thick morning
mist; read by a View Layer attribute, keyable). Re-runnable."""
import bpy, bmesh, math, json, os
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
D0, HM = 0.0035, 28.0                   # 1/m at the water at full strength (~300 m visibility in the banks), scale height
WIND, WIND_DIR, KF = 1.6, 70.0, 2400    # mist drifts slower than the clouds
ext = json.load(open(f"{R}/work/bay/terrain_extent.json"))["hero"]
x0, x1, y0, y1 = ext[0] - 300, ext[1] + 300, ext[2] - 300, ext[3] + 300
for o in [o for o in bpy.data.objects if o.name == "BAY_Mist"]:
    me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); me = bpy.data.meshes.new("BAY_Mist"); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new("BAY_Mist", me); bpy.data.collections["BAY_SKY"].objects.link(o)
ZB, ZT = -3.0, 180.0
o.scale = (x1 - x0, y1 - y0, ZT - ZB); o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (ZB + ZT) / 2)
o.visible_shadow = False
m = bpy.data.materials.get("BAY_MistMat") or bpy.data.materials.new("BAY_MistMat")
nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new


def mth(op, a, b=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        (n.inputs[i].__setattr__("default_value", v) if isinstance(v, (int, float)) else L(v, n.inputs[i]))
    return n.outputs[0]


geo = N.new("ShaderNodeNewGeometry")                                  # world position
sep = N.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], sep.inputs[0])
falloff = N.new("ShaderNodeMath"); falloff.operation = 'EXPONENT'
L(mth('DIVIDE', mth('MAXIMUM', sep.outputs["Z"], 0.0), -HM), falloff.inputs[0])
drift = N.new("ShaderNodeMapping"); drift.name = "BAY_MistDrift"; L(geo.outputs["Position"], drift.inputs["Vector"])
def nz(scale, detail, rough, lo, hi):
    t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale; t.inputs["Detail"].default_value = detail
    t.inputs["Roughness"].default_value = rough; L(drift.outputs[0], t.inputs["Vector"])
    r = N.new("ShaderNodeMapRange"); r.interpolation_type = 'SMOOTHSTEP'; L(t.outputs["Fac"], r.inputs["Value"])
    r.inputs["From Min"].default_value = lo; r.inputs["From Max"].default_value = hi; return r.outputs["Result"]
banks = nz(1 / 260.0, 3.0, 0.55, 0.38, 0.68)                          # banks and clearings, a few hundred metres
wisps = nz(1 / 35.0, 6.0, 0.6, 0.25, 0.85)                            # torn wisps inside the banks
patch = mth('MULTIPLY', banks, mth('ADD', 0.35, mth('MULTIPLY', wisps, 0.9)))
st = N.new("ShaderNodeAttribute"); st.attribute_type = 'VIEW_LAYER'; st.attribute_name = "bay_mist"
dens = mth('MULTIPLY', mth('MULTIPLY', mth('MULTIPLY', falloff.outputs[0], patch), st.outputs["Fac"]), D0)
pv = N.new("ShaderNodeVolumePrincipled"); L(dens, pv.inputs["Density"])
pv.inputs["Color"].default_value = (0.93, 0.96, 1.0, 1.0); pv.inputs["Anisotropy"].default_value = 0.65
pv.inputs["Absorption Color"].default_value = (0.0, 0.0, 0.0, 1.0)
out = N.new("ShaderNodeOutputMaterial"); L(pv.outputs[0], out.inputs["Volume"])
o.data.materials.append(m)
# wind drift of the noise (the mist moves through the valley; the box itself stays)
dv = [-WIND * math.sin(math.radians(WIND_DIR)) * (KF - 1) / sc.render.fps, -WIND * math.cos(math.radians(WIND_DIR)) * (KF - 1) / sc.render.fps, 0.0]
drift.inputs["Location"].default_value = (0, 0, 0); drift.inputs["Location"].keyframe_insert("default_value", frame=1)
drift.inputs["Location"].default_value = dv; drift.inputs["Location"].keyframe_insert("default_value", frame=KF)
for fc in m.node_tree.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'
    fc.extrapolation = 'LINEAR'
if "bay_mist" not in sc:
    sc["bay_mist"] = 0.4
print("mist volume: x %.0f..%.0f y %.0f..%.0f z %.0f..%.0f" % (x0, x1, y0, y1, ZB, ZT))
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
