"""Real PBR materials (Poly Haven CC0 scans in tex/ph) for the B-roll sets + geometric weathering: displaced grain on posts
and planks, chipped plank edges, peeling paint on the boat. Re-runnable."""
import bpy, os
R_ = "~/Movies/NAIWA_BEYOND"; PH = f"{R_}/tex/ph"


def tex(nt, path, nonc=False):
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True)
    if nonc:
        t.image.colorspace_settings.name = 'Non-Color'
    return t


def pbr(name, aid, scale=1.0, tint=(1, 1, 1, 1), ao=0.6, normal=1.0, paint=None, box=False):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    L(tc.outputs["Object" if box else "UV"], mp.inputs["Vector"])
    f = lambda k: next(p for p in (f"{PH}/{aid}/{aid}_{k}.jpg", f"{PH}/{aid}/{aid}_{k}.png") if os.path.exists(p))
    d = tex(nt, f("diff")); n = tex(nt, f("nor"), True); r = tex(nt, f("rough"), True); a = tex(nt, f("ao"), True)
    for t in (d, n, r, a):
        L(mp.outputs[0], t.inputs["Vector"])
        if box:                                         # no UVs on the sculpted shapes: blended box projection
            t.projection = 'BOX'; t.projection_blend = 0.35
    aom = N.new("ShaderNodeMix"); aom.data_type = 'RGBA'; aom.blend_type = 'MULTIPLY'; aom.inputs[0].default_value = ao
    L(d.outputs["Color"], aom.inputs[6]); L(a.outputs["Color"], aom.inputs[7])
    tin = N.new("ShaderNodeMix"); tin.data_type = 'RGBA'; tin.blend_type = 'MULTIPLY'; tin.inputs[0].default_value = 1.0
    L(aom.outputs[2], tin.inputs[6]); tin.inputs[7].default_value = tint
    col = tin.outputs[2]; rough = r.outputs["Color"]
    if paint:                                                       # peeling paint: noise-masked flakes over the wood
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 16.0; nz.inputs["Detail"].default_value = 14.0
        nz.inputs["Roughness"].default_value = 0.65; L(mp.outputs[0], nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = 'SMOOTHSTEP'; L(nz.outputs["Fac"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value = 0.47; mr.inputs["From Max"].default_value = 0.53
        pm = N.new("ShaderNodeMix"); pm.data_type = 'RGBA'; L(mr.outputs[0], pm.inputs[0]); L(col, pm.inputs[6])
        pd = N.new("ShaderNodeMix"); pd.data_type = 'RGBA'; pd.blend_type = 'MULTIPLY'; pd.inputs[0].default_value = 0.25
        pd.inputs[6].default_value = paint; L(d.outputs["Color"], pd.inputs[7]); L(pd.outputs[2], pm.inputs[7])
        col = pm.outputs[2]
        rm = N.new("ShaderNodeMix"); rm.data_type = 'FLOAT'; L(mr.outputs[0], rm.inputs[0]); L(r.outputs["Color"], rm.inputs[2]); rm.inputs[3].default_value = 0.62
        rough = rm.outputs[0]
    # dust settles on upward faces (and in the grain), broken up by noise
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sep.inputs[0])
    up = N.new("ShaderNodeMapRange"); up.interpolation_type = 'SMOOTHSTEP'; L(sep.outputs[2], up.inputs["Value"])
    up.inputs["From Min"].default_value = 0.45; up.inputs["From Max"].default_value = 0.95; up.inputs["To Max"].default_value = 0.75
    dn = N.new("ShaderNodeTexNoise"); dn.inputs["Scale"].default_value = 4.0; dn.inputs["Detail"].default_value = 6.0; L(tc.outputs["Object"], dn.inputs["Vector"])
    dm = N.new("ShaderNodeMath"); dm.operation = 'MULTIPLY'; L(up.outputs[0], dm.inputs[0]); L(dn.outputs["Fac"], dm.inputs[1])
    dc = N.new("ShaderNodeMix"); dc.data_type = 'RGBA'; L(dm.outputs[0], dc.inputs[0]); L(col, dc.inputs[6]); dc.inputs[7].default_value = (0.62, 0.50, 0.38, 1)
    dr = N.new("ShaderNodeMix"); dr.data_type = 'FLOAT'; L(dm.outputs[0], dr.inputs[0]); L(rough, dr.inputs[2]); dr.inputs[3].default_value = 0.95
    col, rough = dc.outputs[2], dr.outputs[0]
    L(col, bs.inputs["Base Color"]); L(rough, bs.inputs["Roughness"])
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = normal; L(n.outputs["Color"], nm.inputs["Color"])
    L(nm.outputs[0], bs.inputs["Normal"])
    bs.inputs["Specular IOR Level"].default_value = 0.35
    return m


def disp_mod(o, aid, strength, mid=0.5, levels=2, scale=1.0):
    p = f"{PH}/{aid}/{aid}_disp.png" if os.path.exists(f"{PH}/{aid}/{aid}_disp.png") else f"{PH}/{aid}/{aid}_disp.jpg"
    for nm in ("ph_sub", "ph_disp", "ph_bevel"):
        if o.modifiers.get(nm):
            o.modifiers.remove(o.modifiers[nm])
    s = o.modifiers.new("ph_sub", 'SUBSURF'); s.levels = s.render_levels = levels; s.subdivision_type = 'SIMPLE'
    t = bpy.data.textures.get("PH_" + aid) or bpy.data.textures.new("PH_" + aid, 'IMAGE')
    t.image = bpy.data.images.load(p, check_existing=True); t.image.colorspace_settings.name = 'Non-Color'
    d = o.modifiers.new("ph_disp", 'DISPLACE'); d.texture = t; d.texture_coords = 'UV'; d.strength = strength; d.mid_level = mid


WOOD = pbr("BR_Wood", "rough_wood", scale=1.2, tint=(0.95, 0.88, 0.80, 1))
PLANK = pbr("BR_Planks", "weathered_brown_planks", scale=0.8, tint=(0.92, 0.86, 0.78, 1))
BOAT = pbr("BR_BoatPaint", "wood_planks_grey", scale=0.9, tint=(0.9, 0.86, 0.8, 1), paint=(0.62, 0.78, 0.74, 1))
ADOBE = pbr("BR_Adobe", "brown_mud_dry", scale=0.6, tint=(1.0, 0.86, 0.68, 1), normal=1.4, box=True)
SAND = pbr("BR_Sand", "sand_01", scale=1.5, tint=(1.0, 0.9, 0.76, 1), box=True)

for o in bpy.data.collections["BROLL_A1"].objects:
    if o.type != 'MESH':
        continue
    n = o.name
    if n.startswith("BR_Plank"):
        o.data.materials.clear(); o.data.materials.append(PLANK)
        b = o.modifiers.get("ph_bevel") or o.modifiers.new("ph_bevel", 'BEVEL'); b.width = 0.012; b.segments = 2
        disp_mod(o, "weathered_brown_planks", 0.012, levels=3)
    elif n.startswith(("BR_Post", "BR_Oar", "BR_Thwart", "BR_Lintel", "BR_Hut1_Lintel", "BR_Hut2_Lintel", "BR_Hut3_Lintel", "BR_Chime")) or n.endswith("_Lintel"):
        o.data.materials.clear(); o.data.materials.append(WOOD)
        if n.startswith("BR_Post"):
            disp_mod(o, "rough_wood", 0.018, levels=3)
    elif n == "BR_Boat":
        o.data.materials.clear(); o.data.materials.append(BOAT)
    elif n.startswith("BR_Hut") and not n.endswith(("_Drift", "_DoorCut", "_Lintel")):
        o.data.materials.clear(); o.data.materials.append(ADOBE)
    elif n.endswith("_Drift"):
        o.data.materials.clear(); o.data.materials.append(SAND)
    elif n == "BR_Pot":
        o.data.materials.clear(); o.data.materials.append(ADOBE)
CL = bpy.data.materials.get("BR_Cloth") or bpy.data.materials.new("BR_Cloth")
CL.use_nodes = True; nt = CL.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["UV"], sep.inputs[0])
wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 9.0; L(tc.outputs["UV"], wv.inputs["Vector"])        # faded stripes
cr = N.new("ShaderNodeValToRGB"); L(wv.outputs["Fac"], cr.inputs[0])
cr.color_ramp.elements[0].color = (0.46, 0.17, 0.10, 1); cr.color_ramp.elements[1].color = (0.62, 0.42, 0.26, 1)
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 22.0; nz.inputs["Detail"].default_value = 10.0; L(tc.outputs["UV"], nz.inputs["Vector"])
dirt = N.new("ShaderNodeMix"); dirt.data_type = 'RGBA'; dirt.blend_type = 'MULTIPLY'; L(nz.outputs["Fac"], dirt.inputs[0])
L(cr.outputs[0], dirt.inputs[6]); dirt.inputs[7].default_value = (0.75, 0.62, 0.48, 1); L(dirt.outputs[2], bs.inputs["Base Color"])
bs.inputs["Roughness"].default_value = 0.95; bs.inputs["Sheen Weight"].default_value = 0.4
holes = N.new("ShaderNodeMapRange"); L(nz.outputs["Fac"], holes.inputs["Value"]); holes.inputs["From Min"].default_value = 0.30; holes.inputs["From Max"].default_value = 0.34
fray = N.new("ShaderNodeMath"); fray.operation = 'GREATER_THAN'; L(sep.outputs[1], fray.inputs[0])            # ragged bottom edge
fn = N.new("ShaderNodeMath"); fn.operation = 'MULTIPLY_ADD'; L(nz.outputs["Fac"], fn.inputs[0]); fn.inputs[1].default_value = 0.25; fn.inputs[2].default_value = -0.05
L(fn.outputs[0], fray.inputs[1])
al = N.new("ShaderNodeMath"); al.operation = 'MULTIPLY'; L(holes.outputs[0], al.inputs[0]); L(fray.outputs[0], al.inputs[1])
L(al.outputs[0], bs.inputs["Alpha"])
for o in bpy.data.collections["BROLL_A1"].objects:
    if o.name.startswith("BR_Cloth") and o.type == 'MESH':
        o.data.materials.clear(); o.data.materials.append(CL)
        if not o.data.uv_layers:
            o.data.uv_layers.new()
print("B-roll PBR materials applied")
