"""The home planet from space (Naiwa's dying world) for the 'leaving home' shots (6a/6c).
Collection HOME_PLANET (object HP_Root at the origin, radius RP = 3000 m in scene units: shots scale the root as they need).
Layers: surface (GPT 111 albedo, or a procedural desert fallback), dust storms (GPT 112, luminance as alpha, drifts east),
night lights (GPT 113, only on the dark side), thin dusty atmosphere (rim glow, tan-blue, stronger toward the terminator).
Sun direction is given by the light the shot uses (shader reads it through the HP_SunDir driver-less vector: set by shots).
Re-runnable."""
import bpy, bmesh, math, os
from mathutils import Vector
R_ = "~/Movies/NAIWA_BEYOND"; G = "~/Desktop/奶蛙_生图素材包/生成结果"
RP = 3000.0
col = bpy.data.collections.get("HOME_PLANET") or bpy.data.collections.new("HOME_PLANET")
for o in list(col.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def new(name, data=None, parent=None):
    o = bpy.data.objects.new(name, data); col.objects.link(o)
    if parent: o.parent = parent
    return o


root = new("HP_Root"); root.empty_display_size = RP


def sphere(name, r, mat, parent=root):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=256, v_segments=128, radius=r)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat); return new(name, me, parent)


def img(path, nonc=False):
    if not os.path.exists(path):
        return None
    im = bpy.data.images.load(path, check_existing=True)
    if nonc: im.colorspace_settings.name = 'Non-Color'
    return im


def eq_coord(nt):
    """object-space direction -> equirect (u, v), u from atan2 like a Blender env lookup"""
    N, L = nt.nodes, nt.links.new
    tc = N.new("ShaderNodeTexCoord"); nv = N.new("ShaderNodeVectorMath"); nv.operation = 'NORMALIZE'; L(tc.outputs["Object"], nv.inputs[0])
    sp = N.new("ShaderNodeSeparateXYZ"); L(nv.outputs[0], sp.inputs[0])
    at = N.new("ShaderNodeMath"); at.operation = 'ARCTAN2'; L(sp.outputs["Y"], at.inputs[0]); L(sp.outputs["X"], at.inputs[1])
    u = N.new("ShaderNodeMath"); u.operation = 'MULTIPLY_ADD'; L(at.outputs[0], u.inputs[0]); u.inputs[1].default_value = 0.5 / math.pi; u.inputs[2].default_value = 0.5
    asn = N.new("ShaderNodeMath"); asn.operation = 'ARCSINE'; L(sp.outputs["Z"], asn.inputs[0])
    v = N.new("ShaderNodeMath"); v.operation = 'MULTIPLY_ADD'; L(asn.outputs[0], v.inputs[0]); v.inputs[1].default_value = 1.0 / math.pi; v.inputs[2].default_value = 0.5
    cm = N.new("ShaderNodeCombineXYZ"); L(u.outputs[0], cm.inputs[0]); L(v.outputs[0], cm.inputs[1])
    return cm.outputs[0], nv.outputs[0]


# ---------------- surface
ms = bpy.data.materials.get("HP_Surface") or bpy.data.materials.new("HP_Surface"); ms.use_nodes = True
nt = ms.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
uv, d = eq_coord(nt)
alb = img(f"{G}/111_planet_home_albedo.png")
if alb:
    t = N.new("ShaderNodeTexImage"); t.image = alb; t.interpolation = 'Cubic'; t.extension = 'EXTEND'; L(uv, t.inputs["Vector"])
    col_out = t.outputs["Color"]
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.9; hs.inputs["Value"].default_value = 0.85
    L(col_out, hs.inputs["Color"]); L(hs.outputs[0], bs.inputs["Base Color"])
else:                                             # fallback: ochre desert with salt pans and dark ranges
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 2.5; n1.inputs["Detail"].default_value = 12; L(d, n1.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); L(n1.outputs["Fac"], cr.inputs[0]); e = cr.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.32, 0.18, 0.09, 1); e[1].position = 0.7; e[1].color = (0.62, 0.44, 0.27, 1)
    s3 = e.new(0.82); s3.color = (0.86, 0.82, 0.74, 1)
    L(cr.outputs[0], bs.inputs["Base Color"])
bs.inputs["Roughness"].default_value = 0.92
bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; nz.inputs["Detail"].default_value = 10; L(d, nz.inputs["Vector"])
L(nz.outputs["Fac"], bump.inputs["Height"]); L(bump.outputs[0], bs.inputs["Normal"])
# night lights: emission where the sun does not reach (shots set HP_Sun's direction on the value node)
lights = img(f"{G}/113_planet_home_lights.png")
if lights:
    tl = N.new("ShaderNodeTexImage"); tl.image = lights; L(uv, tl.inputs["Vector"])
    sd = N.new("ShaderNodeCombineXYZ"); sd.name = "HP_SunDir"; sd.inputs[0].default_value = 0.0; sd.inputs[1].default_value = -1.0
    geo = N.new("ShaderNodeNewGeometry"); dt = N.new("ShaderNodeVectorMath"); dt.operation = 'DOT_PRODUCT'
    L(geo.outputs["Normal"], dt.inputs[0]); L(sd.outputs[0], dt.inputs[1])
    nm = N.new("ShaderNodeMapRange"); L(dt.outputs["Value"], nm.inputs["Value"])
    nm.inputs["From Min"].default_value = 0.05; nm.inputs["From Max"].default_value = -0.15
    em = N.new("ShaderNodeMath"); em.operation = 'MULTIPLY'; L(nm.outputs[0], em.inputs[0]); em.inputs[1].default_value = 3.0
    L(tl.outputs["Color"], bs.inputs["Emission Color"]); L(em.outputs[0], bs.inputs["Emission Strength"])
surf = sphere("HP_Surface", RP, ms)
# ---------------- dust storms (a shell 0.6 % above the ground)
md = bpy.data.materials.get("HP_Dust") or bpy.data.materials.new("HP_Dust"); md.use_nodes = True
nt = md.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); bs.inputs["Roughness"].default_value = 1.0
bs.inputs["Base Color"].default_value = (0.78, 0.62, 0.45, 1)
uv, d = eq_coord(nt)
dust = img(f"{G}/112_planet_home_dust.png")
tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
if dust:
    td = N.new("ShaderNodeTexImage"); td.image = dust; L(uv, td.inputs["Vector"])
    bw = N.new("ShaderNodeRGBToBW"); L(td.outputs["Color"], bw.inputs[0]); fac = bw.outputs[0]
else:
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 3.0; n2.inputs["Detail"].default_value = 8; L(d, n2.inputs["Vector"])
    r2 = N.new("ShaderNodeMapRange"); L(n2.outputs["Fac"], r2.inputs["Value"]); r2.inputs["From Min"].default_value = 0.62; r2.inputs["From Max"].default_value = 0.78
    fac = r2.outputs[0]
L(fac, mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(bs.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
md.surface_render_method = 'BLENDED'
dshell = sphere("HP_Dust", RP * 1.006, md)
# ---------------- atmosphere: a rim shell (Fresnel-weighted emission, lit side only, thin and dusty)
ma = bpy.data.materials.get("HP_Atmo") or bpy.data.materials.new("HP_Atmo"); ma.use_nodes = True
nt = ma.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
pw = N.new("ShaderNodeMath"); pw.operation = 'POWER'; L(lw.outputs["Facing"], pw.inputs[0]); pw.inputs[1].default_value = 3.0
sd = N.new("ShaderNodeCombineXYZ"); sd.name = "HP_SunDirA"; sd.inputs[1].default_value = -1.0
geo = N.new("ShaderNodeNewGeometry"); dt = N.new("ShaderNodeVectorMath"); dt.operation = 'DOT_PRODUCT'
L(geo.outputs["Normal"], dt.inputs[0]); L(sd.outputs[0], dt.inputs[1])
lit = N.new("ShaderNodeMapRange"); L(dt.outputs["Value"], lit.inputs["Value"]); lit.inputs["From Min"].default_value = -0.25; lit.inputs["From Max"].default_value = 0.35
k_ = N.new("ShaderNodeMath"); k_.operation = 'MULTIPLY'; L(pw.outputs[0], k_.inputs[0]); L(lit.outputs[0], k_.inputs[1])
k2 = N.new("ShaderNodeMath"); k2.operation = 'MULTIPLY'; L(k_.outputs[0], k2.inputs[0]); k2.inputs[1].default_value = 2.2
em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.86, 0.72, 0.55, 1); L(k2.outputs[0], em.inputs["Strength"])
tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L(em.outputs[0], ad.inputs[0]); L(tr.outputs[0], ad.inputs[1])
L(ad.outputs[0], out.inputs[0]); ma.surface_render_method = 'BLENDED'; ma.use_backface_culling = True
atmo = sphere("HP_Atmo", RP * 1.012, ma)
for o in (atmo, dshell):
    o.visible_shadow = False
print("home planet built: albedo", bool(alb), "dust", bool(dust), "lights", bool(lights))
