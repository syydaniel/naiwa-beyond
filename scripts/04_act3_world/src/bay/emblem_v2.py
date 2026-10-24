"""Hull emblem as paint, not a decal (a raised decal plane casts its own shadow and shows a lighter square around it).
The emblem is painted into the hull's own Cycles material: projected sideways in the hull's object coordinates (so it
follows the ship anywhere), inserted after the tile colour and BEFORE the panel seams / scorch / salt / wet layers (seams
run through it, weathering sits on top), chipped mostly along the petal edges, a hair of paint thickness by bump only,
no geometry, no shadow. The shrinkwrapped emblem planes (SHIP2_Emblem*) are hidden but kept: their positions give
the projection centres.
Applies to every material whose name ends with "M3_TilesWhite" in the open file. Re-runnable (removes its own nodes)."""
import bpy, math
from mathutils import Vector
R = "~/Movies/NAIWA_BEYOND"; TEX = f"{R}/tex/emblem/lotus_emblem_v2.png"
S = 1.2                                                              # projected size of the emblem square (m)


def centres(hull, eL, eR):
    inv = hull.matrix_world.inverted()
    return [inv @ e.matrix_world.translation for e in (eL, eR)]


fam = []
for hn in [o.name for o in bpy.data.objects if o.name.endswith("SHIP2_Hull") and o.type == 'MESH']:
    pre = hn[:-len("SHIP2_Hull")]
    eL, eR = bpy.data.objects.get(pre + "SHIP2_EmblemL"), bpy.data.objects.get(pre + "SHIP2_EmblemR")
    if eL and eR:
        fam.append((bpy.data.objects[hn], eL, eR))
print("hulls with emblems:", [(h.name, [tuple(round(v, 3) for v in c) for c in centres(h, l, r)]) for h, l, r in fam])
cL, cR = centres(*fam[0])
img = bpy.data.images.load(TEX, check_existing=True); img.colorspace_settings.name = 'Non-Color'

for m in [m for m in bpy.data.materials if m.name.endswith("M3_TilesWhite") and m.node_tree]:
    nt = m.node_tree; N, L = nt.nodes, nt.links.new
    for n in [n for n in N if n.name.startswith("EMB2_")]:
        N.remove(n)
    if "CYW_sep" not in N:
        print("skip", m.name, "(no Cycles branch)"); continue
    sep, nobj = N["CYW_sep"], N["CYW_nobj"]

    def node(t, name, **kw):
        n = N.new(t); n.name = n.label = "EMB2_" + name
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def math_(op, name, a=None, b=None, c=None, clamp=False):
        n = node("ShaderNodeMath", name, operation=op); n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n

    def uv(cen, flip, tag):
        du = math_('SUBTRACT', f"dy{tag}", sep.outputs["Y"], cen.y)
        u = math_('MULTIPLY_ADD', f"u{tag}", du.outputs[0], flip / S, 0.5)
        dv = math_('SUBTRACT', f"dz{tag}", sep.outputs["Z"], cen.z)
        v = math_('MULTIPLY_ADD', f"v{tag}", dv.outputs[0], 1.0 / S, 0.5)
        cmb = node("ShaderNodeCombineXYZ", f"uv{tag}"); L(u.outputs[0], cmb.inputs[0]); L(v.outputs[0], cmb.inputs[1])
        tx = node("ShaderNodeTexImage", f"img{tag}", image=img, extension='CLIP', interpolation='Cubic'); L(cmb.outputs[0], tx.inputs[0])
        return tx
    txL, txR = uv(cL, -1.0, "L"), uv(cR, 1.0, "R")               # viewer's right is -Y on the left side, +Y on the right
    left = math_('LESS_THAN', "isleft", sep.outputs["X"], 0.0)
    selC = node("ShaderNodeMix", "selC", data_type='RGBA'); L(left.outputs[0], selC.inputs[0])
    L(txR.outputs["Color"], selC.inputs[6]); L(txL.outputs["Color"], selC.inputs[7])
    ch = node("ShaderNodeSeparateColor", "ch"); L(selC.outputs[2], ch.inputs[0])
    # only the outward-facing side skin: |x| > 1.2 m and the object-space normal pointing out on that side
    nsep = node("ShaderNodeSeparateXYZ", "nsep"); L(nobj.outputs[0], nsep.inputs[0])
    out_ = math_('MULTIPLY', "nx_x", nsep.outputs["X"], sep.outputs["X"])
    face = node("ShaderNodeMapRange", "face"); L(out_.outputs[0], face.inputs["Value"])
    face.inputs["From Min"].default_value = 0.6; face.inputs["From Max"].default_value = 1.2
    ax = math_('ABSOLUTE', "absx", sep.outputs["X"])
    reg = math_('GREATER_THAN', "reg", ax.outputs[0], 1.2)
    m1 = math_('MULTIPLY', "m1", ch.outputs["Red"], face.outputs["Result"])
    mask = math_('MULTIPLY', "mask", m1.outputs[0], reg.outputs[0])
    # wear: fine chips concentrated near the petal edges (soft mask G below ~0.9), a few inside, sun fading
    tc = N["CYW_tc"]
    nf = node("ShaderNodeTexNoise", "nfine"); nf.inputs["Scale"].default_value = 70.0; nf.inputs["Detail"].default_value = 6.0
    nf.inputs["Roughness"].default_value = 0.7; L(tc.outputs["Object"], nf.inputs["Vector"])
    nc = node("ShaderNodeTexNoise", "ncoarse"); nc.inputs["Scale"].default_value = 9.0; nc.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], nc.inputs["Vector"])
    edge = node("ShaderNodeMapRange", "edge"); L(ch.outputs["Green"], edge.inputs["Value"])
    edge.inputs["From Min"].default_value = 0.95; edge.inputs["From Max"].default_value = 0.55   # 0 inside -> 1 near the edge
    chipE = node("ShaderNodeMapRange", "chipE"); L(nf.outputs["Fac"], chipE.inputs["Value"])
    chipE.inputs["From Min"].default_value = 0.55; chipE.inputs["From Max"].default_value = 0.62
    ce = math_('MULTIPLY', "ce", chipE.outputs["Result"], edge.outputs["Result"])
    chipI = node("ShaderNodeMapRange", "chipI"); L(nf.outputs["Fac"], chipI.inputs["Value"])
    chipI.inputs["From Min"].default_value = 0.66; chipI.inputs["From Max"].default_value = 0.70
    big = node("ShaderNodeMapRange", "big"); L(nc.outputs["Fac"], big.inputs["Value"])
    big.inputs["From Min"].default_value = 0.60; big.inputs["From Max"].default_value = 0.70
    ci = math_('MULTIPLY', "ci", chipI.outputs["Result"], big.outputs["Result"])
    wear = math_('MAXIMUM', "wear", ce.outputs[0], ci.outputs[0])
    keep = math_('SUBTRACT', "keep", 1.0, wear.outputs[0], clamp=True)
    paint = math_('MULTIPLY', "paint", mask.outputs[0], keep.outputs[0])
    # paint colour: deep cinnabar, faded a little where the sun and salt bleached it
    pc = node("ShaderNodeMix", "pcol", data_type='RGBA'); L(nc.outputs["Fac"], pc.inputs[0])
    pc.inputs[6].default_value = (0.36, 0.040, 0.030, 1.0); pc.inputs[7].default_value = (0.47, 0.105, 0.080, 1.0)
    # insert between the tile colour and the panel seams (CYW_gap.A)
    gap = N["CYW_gap"]; src = gap.inputs[6].links[0].from_socket
    mix = node("ShaderNodeMix", "base", data_type='RGBA'); L(paint.outputs[0], mix.inputs[0])
    L(src, mix.inputs[6]); L(pc.outputs[2], mix.inputs[7]); L(mix.outputs[2], gap.inputs[6])
    # roughness: paint a little smoother than the tiles, inserted before the salt layer
    rs = N["CYW_roughsalt"]; ai = 2 if rs.data_type == 'FLOAT' else 6
    if rs.inputs[ai].is_linked:
        rsrc = rs.inputs[ai].links[0].from_socket
        rmix = node("ShaderNodeMix", "rough", data_type='FLOAT'); L(paint.outputs[0], rmix.inputs[0])
        L(rsrc, rmix.inputs[2]); rmix.inputs[3].default_value = 0.42; L(rmix.outputs[0], rs.inputs[ai])
    # a hair of paint thickness: bump only
    bsdf = N["CYW_bsdf"]; nsrc = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    bump = node("ShaderNodeBump", "bump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.0004
    L(paint.outputs[0], bump.inputs["Height"])
    if nsrc is not None:
        L(nsrc, bump.inputs["Normal"])
    L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    print("emblem v2 painted into", m.name)

for o in bpy.data.objects:
    if "SHIP2_Emblem" in o.name:
        o.hide_render = True; o.hide_viewport = True
print("old emblem planes hidden")
