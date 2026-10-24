"""彼岸谷 aerial perspective: one volume box (24 x 24 x 4 km) around the valley, density = D0 * exp(-z / HS) (z above sea),
slightly blue scattering (air) with forward anisotropy (moist Faroese air), so distance fades and cools the ridges and the
haze brightens toward the sun. D0 gives ~25 km visual range at sea level. Re-runnable."""
import bpy, bmesh
D0, HS = 0.00008, 1200.0
for o in [o for o in bpy.data.objects if o.name == "BAY_Atmos"]:
    me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); me = bpy.data.meshes.new("BAY_Atmos"); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new("BAY_Atmos", me); bpy.data.collections["BAY_SKY"].objects.link(o)
o.scale = (70000, 70000, 6000); o.location = (0, 0, 2990)       # covers the 32 km context and the far clouds
o.visible_shadow = False
m = bpy.data.materials.get("BAY_AtmosMat") or bpy.data.materials.new("BAY_AtmosMat")
nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
# object z runs -0.5..0.5 over 6 km: world z = 2990 + 6000 * oz
wz = N.new("ShaderNodeMath"); wz.operation = 'MULTIPLY_ADD'; L(sep.outputs["Z"], wz.inputs[0]); wz.inputs[1].default_value = 6000.0; wz.inputs[2].default_value = 2990.0
neg = N.new("ShaderNodeMath"); neg.operation = 'DIVIDE'; L(wz.outputs[0], neg.inputs[0]); neg.inputs[1].default_value = -HS
ex = N.new("ShaderNodeMath"); ex.operation = 'EXPONENT'; L(neg.outputs[0], ex.inputs[0])
dn = N.new("ShaderNodeMath"); dn.operation = 'MULTIPLY'; L(ex.outputs[0], dn.inputs[0]); dn.inputs[1].default_value = D0
pv = N.new("ShaderNodeVolumePrincipled"); L(dn.outputs[0], pv.inputs["Density"])
pv.inputs["Color"].default_value = (0.78, 0.86, 1.0, 1.0); pv.inputs["Anisotropy"].default_value = 0.4
pv.inputs["Absorption Color"].default_value = (0.0, 0.0, 0.0, 1.0)
out = N.new("ShaderNodeOutputMaterial"); L(pv.outputs[0], out.inputs["Volume"])
o.data.materials.append(m)
print("atmosphere volume added")
import os
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
