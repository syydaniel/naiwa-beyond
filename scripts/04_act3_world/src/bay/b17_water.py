"""彼岸谷 water: lagoon / sea surface = clear water (refraction, Fresnel reflection) with wind ripples at two scales and
slick streaks (bump, world space), no absorption volume (keeps shadows/caustics on the bed; the depth colour lives in the
terrain shader). Shoreline pebbles (botaniq Pebble) and small basalt stones along the water line, culled to the shot
camera. Re-runnable."""
import bpy, os
R = "~/Movies/NAIWA_BEYOND"
m = bpy.data.materials.get("BAY_WaterMat") or bpy.data.materials.new("BAY_WaterMat")
nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
geo = N.new("ShaderNodeNewGeometry")
def noise(scale, stretch, detail, w):
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale * stretch, scale)
    L(geo.outputs["Position"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'; nz.inputs["W"].default_value = w
    nz.inputs["Detail"].default_value = detail; nz.inputs["Roughness"].default_value = 0.55; L(mp.outputs[0], nz.inputs["Vector"])
    return nz.outputs["Fac"]
fine = noise(1.6, 2.2, 6, 0.0)                                       # cat's-paw ripples
wave = noise(0.18, 3.0, 3, 5.0)                                      # wind waves
slick = noise(0.012, 2.5, 2, 9.0)                                    # calm slicks where the wind does not touch
sl = N.new("ShaderNodeMapRange"); L(slick, sl.inputs["Value"]); sl.inputs["From Min"].default_value = 0.42; sl.inputs["From Max"].default_value = 0.6
mx = N.new("ShaderNodeMath"); mx.operation = 'MULTIPLY_ADD'; L(fine, mx.inputs[0]); mx.inputs[1].default_value = 0.35; L(wave, mx.inputs[2])
amp = N.new("ShaderNodeMath"); amp.operation = 'MULTIPLY'; L(mx.outputs[0], amp.inputs[0]); L(sl.outputs["Result"], amp.inputs[1])
bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.02
L(amp.outputs[0], bump.inputs["Height"])
bs = N.new("ShaderNodeBsdfPrincipled")
bs.inputs["Base Color"].default_value = (0.86, 0.95, 0.94, 1.0); bs.inputs["Transmission Weight"].default_value = 1.0
bs.inputs["IOR"].default_value = 1.333; bs.inputs["Roughness"].default_value = 0.015
L(bump.outputs[0], bs.inputs["Normal"])
out = N.new("ShaderNodeOutputMaterial"); L(bs.outputs[0], out.inputs["Surface"])
sea = bpy.data.objects["BAY_WSea"]; sea.data.materials.clear(); sea.data.materials.append(m)
# depth tint on the bed: water colour accumulates with depth (teal), added to the terrain shader once
tm = bpy.data.materials["BAY_TerrainMat"]; tn = tm.node_tree
if "BAY_DepthTint" not in tn.nodes:
    bsdf = next(n for n in tn.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    src = bsdf.inputs["Base Color"].links[0].from_socket
    tc = next(n for n in tn.nodes if n.bl_idname == "ShaderNodeTexCoord")
    sp = tn.nodes.new("ShaderNodeSeparateXYZ"); tn.links.new(tc.outputs["Object"], sp.inputs[0])
    da = tn.nodes.new("ShaderNodeAttribute"); da.attribute_type = 'GEOMETRY'; da.attribute_name = "depth"
    nd_ = tn.nodes.new("ShaderNodeMath"); nd_.operation = 'MULTIPLY'; tn.links.new(da.outputs["Fac"], nd_.inputs[0]); nd_.inputs[1].default_value = -1.0
    zm = tn.nodes.new("ShaderNodeMath"); zm.operation = 'MINIMUM'; tn.links.new(sp.outputs["Z"], zm.inputs[0]); tn.links.new(nd_.outputs[0], zm.inputs[1])
    dep = tn.nodes.new("ShaderNodeMath"); dep.operation = 'MULTIPLY'; tn.links.new(zm.outputs[0], dep.inputs[0]); dep.inputs[1].default_value = 0.9
    ex = tn.nodes.new("ShaderNodeMath"); ex.operation = 'EXPONENT'; tn.links.new(dep.outputs[0], ex.inputs[0])
    cl = tn.nodes.new("ShaderNodeClamp"); tn.links.new(ex.outputs[0], cl.inputs[0])
    inv = tn.nodes.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; tn.links.new(cl.outputs[0], inv.inputs[1])
    mixd = tn.nodes.new("ShaderNodeMix"); mixd.name = "BAY_DepthTint"; mixd.data_type = 'RGBA'
    tn.links.new(inv.outputs[0], mixd.inputs[0]); tn.links.new(src, mixd.inputs[6]); mixd.inputs[7].default_value = (0.010, 0.045, 0.045, 1.0)
    tn.links.new(mixd.outputs[2], bsdf.inputs["Base Color"])
print("water + depth tint done")
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
