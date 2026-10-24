"""Real scanned materials for the village set. Poly Haven CC0 photogrammetry textures in
assets/ph_tex (diff / nor / rough / disp, 2K), box-projected in object space at real-world tile sizes (no UVs needed):
  poles + curtain rod  chinese_cedar_bark   (the lean-to poles are rebuilt as real wooden poles: tapered, a little bent,
                                             irregular section)
  lintels              brown_planks_08      (+ a bevel)
  lean-to sheet        rusty_corrugated_iron
  hut walls (outside)  clay_block_wall under eroded clay_plaster (noise-masked: a mud render worn off the blocks)
  lean-to canvas       hessian_230
  door curtains        the GPT folk print over rough_linen's weave (normal + roughness)
Re-runnable."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
R_ = "~/Movies/NAIWA_BEYOND"; T = f"{R_}/assets/ph_tex"
rnd = random.Random(31)
def img(path, nonc=False):
    im = bpy.data.images.load(path, check_existing=True)
    if nonc: im.colorspace_settings.name = 'Non-Color'
    return im
def ph_nodes(nt, aid, tile, tc_socket, blend=0.25):
    """box-projected PBR maps of a Poly Haven texture: returns (color, roughness, height, normal-map node)"""
    N, L = nt.nodes, nt.links.new
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0 / tile,) * 3; L(tc_socket, mp.inputs["Vector"])
    def t(k, nonc):
        x = N.new("ShaderNodeTexImage"); x.image = img(f"{T}/{aid}/{k}.jpg", nonc); x.projection = 'BOX'; x.projection_blend = blend
        L(mp.outputs[0], x.inputs["Vector"]); return x
    d, n, r, h = t("diff", False), t("nor", True), t("rough", True), t("disp", True)
    nm = N.new("ShaderNodeNormalMap"); L(n.outputs["Color"], nm.inputs["Color"])
    return d.outputs["Color"], r.outputs["Color"], h.outputs["Color"], nm
def ph_mat(name, aid, tile, tint=(1, 1, 1, 1), nstr=1.0, rough_mul=1.0, metal=0.0, bump=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
    tc = N.new("ShaderNodeTexCoord")
    c, r, h, nm = ph_nodes(nt, aid, tile, tc.outputs["Object"])
    mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    L(c, mx.inputs[6]); mx.inputs[7].default_value = tint; L(mx.outputs[2], bs.inputs["Base Color"])
    rm = N.new("ShaderNodeMath"); rm.operation = 'MULTIPLY'; rm.inputs[1].default_value = rough_mul; L(r, rm.inputs[0]); L(rm.outputs[0], bs.inputs["Roughness"])
    nm.inputs["Strength"].default_value = nstr
    if bump > 0:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.01
        L(h, bp.inputs["Height"]); L(nm.outputs[0], bp.inputs["Normal"]); L(bp.outputs[0], bs.inputs["Normal"])
    else:
        L(nm.outputs[0], bs.inputs["Normal"])
    bs.inputs["Metallic"].default_value = metal
    return m
BARK = ph_mat("PH_Bark", "chinese_cedar_bark", 0.45, tint=(1.15, 1.08, 1.0, 1), nstr=1.2, bump=0.3)
PLANK = ph_mat("PH_Planks", "brown_planks_08", 1.4, nstr=1.0, bump=0.2)
RUST = ph_mat("PH_RustIron", "rusty_corrugated_iron", 1.8, nstr=1.3, rough_mul=1.0, metal=0.35, bump=0.4)
HESS = ph_mat("PH_Hessian", "hessian_230", 0.6, tint=(0.95, 0.88, 0.78, 1), nstr=0.8)
# ---------------- adobe: blocks under a worn mud render
def adobe():
    m = bpy.data.materials.get("PH_Adobe") or bpy.data.materials.new("PH_Adobe"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
    tc = N.new("ShaderNodeTexCoord")
    cb, rb, hb, nb = ph_nodes(nt, "clay_block_wall", 2.2, tc.outputs["Object"])
    cp, rp, hp, np_ = ph_nodes(nt, "clay_plaster", 1.6, tc.outputs["Object"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.9; nz.inputs["Detail"].default_value = 8.0; nz.inputs["Roughness"].default_value = 0.62
    L(tc.outputs["Object"], nz.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    hz = N.new("ShaderNodeMapRange"); L(sep.outputs["Z"], hz.inputs["Value"]); hz.inputs["From Min"].default_value = 0.0; hz.inputs["From Max"].default_value = 2.5
    hz.inputs["To Min"].default_value = 0.15; hz.inputs["To Max"].default_value = -0.12      # the render wears off low down (splash, wind)
    ad = N.new("ShaderNodeMath"); ad.operation = 'ADD'; L(nz.outputs["Fac"], ad.inputs[0]); L(hz.outputs[0], ad.inputs[1])
    mk = N.new("ShaderNodeMapRange"); mk.interpolation_type = 'SMOOTHSTEP'; L(ad.outputs[0], mk.inputs["Value"]); mk.inputs["From Min"].default_value = 0.47; mk.inputs["From Max"].default_value = 0.56
    cm = N.new("ShaderNodeMix"); cm.data_type = 'RGBA'; L(mk.outputs["Result"], cm.inputs[0]); L(cb, cm.inputs[6]); L(cp, cm.inputs[7])
    tint = N.new("ShaderNodeMix"); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1.0; L(cm.outputs[2], tint.inputs[6])
    tint.inputs[7].default_value = (1.08, 1.0, 0.9, 1); L(tint.outputs[2], bs.inputs["Base Color"])
    rmx = N.new("ShaderNodeMix"); rmx.data_type = 'FLOAT'; L(mk.outputs["Result"], rmx.inputs[0]); L(rb, rmx.inputs[2]); L(rp, rmx.inputs[3]); L(rmx.outputs[0], bs.inputs["Roughness"])
    hmx = N.new("ShaderNodeMix"); hmx.data_type = 'FLOAT'; L(mk.outputs["Result"], hmx.inputs[0]); L(hb, hmx.inputs[2]); L(hp, hmx.inputs[3])
    # the render sits proud of the blocks: a step at the mask edge
    st = N.new("ShaderNodeMath"); st.operation = 'MULTIPLY_ADD'; L(mk.outputs["Result"], st.inputs[0]); st.inputs[1].default_value = 0.6; L(hmx.outputs["Result"], st.inputs[2])
    nmix = N.new("ShaderNodeMix"); nmix.data_type = 'VECTOR'; L(mk.outputs["Result"], nmix.inputs[0]); L(nb.outputs[0], nmix.inputs[4]); L(np_.outputs[0], nmix.inputs[5])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.02
    L(st.outputs[0], bp.inputs["Height"]); L(nmix.outputs[1], bp.inputs["Normal"]); L(bp.outputs[0], bs.inputs["Normal"])
    return m
ADOBE = adobe()
for n in ("BR_Hut1", "BR_Hut2", "BR_Hut3"):
    o = bpy.data.objects.get(n)
    if o and o.material_slots: o.material_slots[0].material = ADOBE
# ---------------- real wooden poles (rebuilt) and the rod
def pole_from(o):
    me = o.data; M = o.matrix_world
    vs = [M @ v.co for v in me.vertices]
    lo = min(vs, key=lambda v: v.z); hi = max(vs, key=lambda v: v.z)
    a = Vector((sum(v.x for v in vs if v.z < lo.z + 0.05) / max(1, sum(1 for v in vs if v.z < lo.z + 0.05)),
                sum(v.y for v in vs if v.z < lo.z + 0.05) / max(1, sum(1 for v in vs if v.z < lo.z + 0.05)), lo.z - 0.25))
    b = Vector((sum(v.x for v in vs if v.z > hi.z - 0.05) / max(1, sum(1 for v in vs if v.z > hi.z - 0.05)),
                sum(v.y for v in vs if v.z > hi.z - 0.05) / max(1, sum(1 for v in vs if v.z > hi.z - 0.05)), hi.z + 0.03))
    r0 = max(0.03, 0.5 * max((v - Vector((a.x, a.y, v.z))).length for v in vs if v.z < lo.z + 0.05) * 2.0)
    axis = (b - a); L_ = axis.length; d = axis.normalized()
    side = d.orthogonal().normalized(); side2 = d.cross(side)
    bm = bmesh.new(); SEG, RING = 14, 18; rings = []; ph = rnd.uniform(0, 9)
    bend = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)).normalized() * 0.035
    for j in range(RING + 1):
        t = j / RING; c = a + axis * t + bend * math.sin(math.pi * t)
        rr = r0 * (1.15 - 0.3 * t) * (1 + 0.06 * noise.noise(Vector((t * 6, ph, 0))))
        ring = []
        for i in range(SEG):
            th = 2 * math.pi * i / SEG
            k = 1 + 0.07 * noise.noise(Vector((math.cos(th) * 2, math.sin(th) * 2, t * 3 + ph)))
            ring.append(bm.verts.new(c + (side * math.cos(th) + side2 * math.sin(th)) * rr * k))
        rings.append(ring)
    for r1, r2 in zip(rings, rings[1:]):
        for i in range(SEG): bm.faces.new((r1[i], r1[(i + 1) % SEG], r2[(i + 1) % SEG], r2[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    nme = bpy.data.meshes.new(o.name + "_real"); bm.to_mesh(nme); bm.free()
    for p in nme.polygons: p.use_smooth = True
    nme.materials.append(BARK)
    o.matrix_world = Matrix.Identity(4); o.data = nme
for n in ("BR2_LeanPole0", "BR2_LeanPole1"):
    o = bpy.data.objects.get(n)
    if o and not o.data.name.endswith("_real"): pole_from(o)
rod = bpy.data.objects.get("BR3_CurtainRod")
if rod: rod.data.materials.clear(); rod.data.materials.append(BARK); [setattr(p, "use_smooth", True) for p in rod.data.polygons]
for n in ("BR_Hut1_Lintel", "BR_Hut2_Lintel", "BR_Hut3_Lintel"):
    o = bpy.data.objects.get(n)
    if o:
        o.data.materials.clear(); o.data.materials.append(PLANK)
        if not o.modifiers.get("bev"): bv = o.modifiers.new("bev", 'BEVEL'); bv.width = 0.012; bv.segments = 2
sh = bpy.data.objects.get("BR2_LeanSheet")
if sh: sh.data.materials.clear(); sh.data.materials.append(RUST)
cv = bpy.data.objects.get("BR2_LeanCanvas")
if cv: cv.data.materials.clear(); cv.data.materials.append(HESS)
# ---------------- curtains: folk print over a real linen weave
src = bpy.data.materials.get("BR2_Cloth")
if src:
    cc = bpy.data.materials.get("PH_CurtainCloth")
    if cc: bpy.data.materials.remove(cc)
    cc = src.copy(); cc.name = "PH_CurtainCloth"; nt = cc.node_tree; N, L = nt.nodes, nt.links.new
    bs = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); tc = N.new("ShaderNodeTexCoord")
    c, r, h, nm = ph_nodes(nt, "rough_linen", 0.25, tc.outputs["Object"], blend=0.3)
    nm.inputs["Strength"].default_value = 0.8; L(nm.outputs[0], bs.inputs["Normal"]); L(r, bs.inputs["Roughness"])
    base = bs.inputs["Base Color"].links[0].from_socket if bs.inputs["Base Color"].links else None
    if base is not None:
        mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 0.35
        L(base, mx.inputs[6]); L(c, mx.inputs[7]); L(mx.outputs[2], bs.inputs["Base Color"])
    bs.inputs["Sheen Weight"].default_value = 0.35
    for n in ("BR3_CurtainL", "BR3_CurtainR", "BR3_CurtainL.001"):
        o = bpy.data.objects.get(n)
        if o: o.data.materials.clear(); o.data.materials.append(cc)
print("real materials on the village set")
