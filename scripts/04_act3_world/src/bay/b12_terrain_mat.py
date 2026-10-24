"""彼岸谷 terrain shader (Cycles): real Poly Haven scans blended by the terrain's own data (slope, curvature, wetness,
flow, height, depth) so every material sits where nature would put it:
  meadow (aerial_grass_rock) everywhere gentle, greener in hollows and wet ground, browner/sparser high up and on ridges;
  moss (mossy_rock) on wet ground and along channels; scree (rocky_terrain_02) on 24-36 deg concave slopes below cliffs;
  basalt cliff (cliff_side, darkened toward basalt) on steep faces and ridge noses; wet sand / mud (coast_sand_rocks_02,
  brown_mud_rocks_01) along the water line; gravelly sand under water (seen through the lagoon).
Box-projected in object space (metres), macro noise breaks tiling, wetness darkens and smooths. Assigned to BAY_Terrain,
BAY_TFar, BAY_TContext. Re-runnable."""
import bpy, os
R = "~/Movies/NAIWA_BEYOND"; T = f"{R}/assets/ph_tex"
# alien palette (b18_alien.py: K-type sun, native pigments): teal grass, violet heath, crimson stream moss, copper moor
PALETTES = {
    "A": dict(meadow_hue=0.0, meadow_tint=(0.62, 0.95, 0.42), heath=(0.70, 0.46, 0.66), moss=(1.0, 0.36, 0.40),     # Earth green + accents
              moor=(0.95, 0.74, 0.50), glow=(0.05, 0.95, 0.80)),
    "B": dict(meadow_hue=0.17, meadow_tint=(0.55, 0.88, 0.92), heath=(0.66, 0.44, 0.86), moss=(1.0, 0.32, 0.40),    # teal turf
              moor=(0.80, 0.74, 0.62), glow=(0.05, 0.95, 0.80)),
    "C": dict(meadow_hue=-0.24, meadow_tint=(0.95, 0.50, 0.55), heath=(0.50, 0.30, 0.60), moss=(0.35, 0.85, 0.80),   # wine moor
              moor=(0.85, 0.55, 0.45), glow=(0.05, 0.95, 0.80)),
}
PAL = PALETTES[os.environ.get("PALETTE", "B")]
LAYERS = {   # name: (texture id, metres per tile)
    "meadow": ("aerial_grass_rock", 7.0), "moss": ("mossy_rock", 2.6), "scree": ("rocky_terrain_02", 3.2),
    "cliff": ("cliff_side", 5.0), "sand": ("coast_sand_rocks_02", 3.0), "mud": ("brown_mud_rocks_01", 2.6),
    "bed": ("gravelly_sand", 2.2),
}
m = bpy.data.materials.get("BAY_TerrainMat") or bpy.data.materials.new("BAY_TerrainMat")
nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
X = [0]


def nd(t, **kw):
    n = N.new(t); n.location = (X[0], 0); X[0] += 40
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def img(path, nonc):
    im = bpy.data.images.load(path, check_existing=True)
    if nonc:
        im.colorspace_settings.name = 'Non-Color'
    return im


tc = nd("ShaderNodeTexCoord")
def mathn(op, a, b=None, c=None, clamp=False):
    n = nd("ShaderNodeMath", operation=op); n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L(v, n.inputs[i])
    return n.outputs[0]


def attr(name):
    a = nd("ShaderNodeAttribute", attribute_type='GEOMETRY', attribute_name=name); return a.outputs["Fac"]


def ramp(v, a, b):                                                   # smooth 0..1 from a to b (a > b allowed)
    n = nd("ShaderNodeMapRange", interpolation_type='SMOOTHSTEP'); L(v, n.inputs["Value"])
    n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b; return n.outputs["Result"]


cam = nd("ShaderNodeCameraData")
near_w = None


def layer(key):
    tid, size = LAYERS[key]
    out = {}
    samples = []
    for scale, rot in ((size, 0.0), (size * 5.5, 0.6), (size * 23.0, 1.9)):
        mp = nd("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / scale,) * 3
        mp.inputs["Rotation"].default_value = (0.0, 0.0, rot); L(tc.outputs["Object"], mp.inputs["Vector"])
        smp = {}
        for ch, fn, nonc in (("col", f"{tid}_diff_2k.jpg", False), ("rough", f"{tid}_rough_2k.jpg", True), ("nor", f"{tid}_nor_gl_2k.jpg", True)):
            t = nd("ShaderNodeTexImage", image=img(f"{T}/{tid}/{fn}", nonc), projection='BOX', projection_blend=0.25)
            L(mp.outputs[0], t.inputs[0]); smp[ch] = t.outputs["Color"]
        samples.append(smp)
    for ch in ("col", "rough", "nor"):
        fm = nd("ShaderNodeMix", data_type='RGBA'); L(far_mix, fm.inputs[0])                     # two far scales, mixed by
        L(samples[1][ch], fm.inputs[6]); L(samples[2][ch], fm.inputs[7])                        # km-scale noise: no visible period
        mx = nd("ShaderNodeMix", data_type='RGBA'); L(near_w, mx.inputs[0])
        L(fm.outputs[2], mx.inputs[6]); L(samples[0][ch], mx.inputs[7]); out[ch] = mx.outputs[2]
    nm = nd("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.9; L(out["nor"], nm.inputs["Color"]); out["nor"] = nm.outputs[0]
    return out


nwn = nd("ShaderNodeTexNoise"); nwn.inputs["Scale"].default_value = 1 / 25.0; L(tc.outputs["Object"], nwn.inputs["Vector"])
dn = nd("ShaderNodeMath", operation='MULTIPLY_ADD'); L(nwn.outputs["Fac"], dn.inputs[0]); dn.inputs[1].default_value = 60.0
L(cam.outputs["View Distance"], dn.inputs[2])
nmr = nd("ShaderNodeMapRange", interpolation_type='SMOOTHSTEP'); L(dn.outputs[0], nmr.inputs["Value"])
nmr.inputs["From Min"].default_value = 160.0; nmr.inputs["From Max"].default_value = 60.0; near_w = nmr.outputs["Result"]
fmn = nd("ShaderNodeTexNoise"); fmn.inputs["Scale"].default_value = 1 / 380.0; fmn.inputs["Detail"].default_value = 3; L(tc.outputs["Object"], fmn.inputs["Vector"])
fmr = nd("ShaderNodeMapRange", interpolation_type='SMOOTHSTEP'); L(fmn.outputs["Fac"], fmr.inputs["Value"])
fmr.inputs["From Min"].default_value = 0.4; fmr.inputs["From Max"].default_value = 0.6; far_mix = fmr.outputs["Result"]
Ls = {k: layer(k) for k in LAYERS}
slope, curv, wet, flow, depth = attr("slope"), attr("curv"), attr("wet"), attr("flow"), attr("depth")
pos = nd("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], pos.inputs[0]); z = pos.outputs["Z"]
# macro noise (tiling breaker + natural patchiness)
mn = nd("ShaderNodeTexNoise"); mn.inputs["Scale"].default_value = 1 / 60.0; mn.inputs["Detail"].default_value = 5; L(tc.outputs["Object"], mn.inputs["Vector"])
mn2 = nd("ShaderNodeTexNoise"); mn2.inputs["Scale"].default_value = 1 / 9.0; mn2.inputs["Detail"].default_value = 4; L(tc.outputs["Object"], mn2.inputs["Vector"])
patch = mn.outputs["Fac"]; fine = mn2.outputs["Fac"]
# masks (Faroese basalt hillside: grass holds up to ~45 deg, rock shows in the horizontal lava-flow ledges and on true
# faces > 46 deg, talus/scree only in the aprons directly below rock (the "talus" attribute from dem_fields))
talus = attr("talus")
cliff = ramp(mathn('ADD', slope, mathn('MULTIPLY', mathn('SUBTRACT', fine, 0.5), 8.0)), 46.0, 54.0)
ridge = ramp(curv, -0.03, -0.14)                                     # convex noses: thin soil, rock shows
cliff = mathn('MAXIMUM', cliff, mathn('MULTIPLY', ridge, ramp(slope, 36.0, 46.0)), clamp=True)
# trap ledges: the lava flows are 8-25 m thick and almost horizontal; their hard cores crop out as rock bands on steep
# grass (wave bands along z, warped over ~250 m, thickness varies with the patch noise)
lw = nd("ShaderNodeTexWave", wave_type='BANDS', bands_direction='Z', wave_profile='SIN'); L(tc.outputs["Object"], lw.inputs["Vector"])
lw.inputs["Scale"].default_value = 0.0196; lw.inputs["Distortion"].default_value = 2.5; lw.inputs["Detail"].default_value = 3.0
lw.inputs["Detail Scale"].default_value = 0.2; lw.inputs["Detail Roughness"].default_value = 0.6
lthr = mathn('MULTIPLY_ADD', mathn('SUBTRACT', patch, 0.5), 0.35, 0.80)
ledge = ramp(mathn('SUBTRACT', lw.outputs["Fac"], lthr), 0.0, 0.07)
ledge = mathn('MULTIPLY', ledge, mathn('MULTIPLY', ramp(slope, 30.0, 41.0), ramp(z, 25.0, 70.0)))
ledge = mathn('MULTIPLY', ledge, ramp(fine, 0.36, 0.5))               # broken, not continuous stripes
cliff = mathn('MAXIMUM', cliff, ledge, clamp=True)
cliff = mathn('MAXIMUM', cliff, mathn('MULTIPLY', ramp(attr("stream"), 0.0, 0.3), ramp(slope, 22.0, 32.0)), clamp=True)   # the cascade's rock step (b27)
scree = mathn('MULTIPLY', ramp(talus, 0.15, 0.6), ramp(mathn('ADD', fine, mathn('MULTIPLY', patch, 0.6)), 0.55, 0.85))
scree = mathn('MULTIPLY', scree, mathn('SUBTRACT', 1.0, cliff, clamp=True))
mossm = mathn('MULTIPLY', ramp(mathn('ADD', wet, mathn('MULTIPLY', mathn('SUBTRACT', patch, 0.5), 0.5)), 0.45, 0.8), ramp(slope, 40.0, 30.0))
shore = mathn('MULTIPLY', ramp(z, 1.4, 0.35), ramp(slope, 26.0, 14.0))
# sheep terracettes: small contour steps on steep grass (bump + darker risers), only near the camera
tw = nd("ShaderNodeTexWave", wave_type='BANDS', bands_direction='Z', wave_profile='SAW'); L(tc.outputs["Object"], tw.inputs["Vector"])
tw.inputs["Scale"].default_value = 0.35; tw.inputs["Distortion"].default_value = 2.2; tw.inputs["Detail"].default_value = 2.0
tw.inputs["Detail Scale"].default_value = 0.36
terr_m = mathn('MULTIPLY', mathn('MULTIPLY', ramp(slope, 20.0, 28.0), ramp(slope, 46.0, 38.0)), near_w)
terr_m = mathn('MULTIPLY', terr_m, ramp(patch, 0.35, 0.5))
riser = mathn('MULTIPLY', ramp(tw.outputs["Fac"], 0.80, 0.97), terr_m)
under = mathn('MAXIMUM', ramp(z, 0.05, -0.25), ramp(depth, 0.02, 0.15))   # lagoon bed and pond bed (depth attribute)
shore = mathn('MAXIMUM', shore, mathn('MULTIPLY', attr("shore"), 0.9))        # the pond's waterline ring (b20)
under = mathn('MAXIMUM', under, mathn('MULTIPLY', attr("stream"), 0.85))         # creek / river beds: wet gravel and rock (b27)
for _nm, _sk in (("cliff", cliff), ("scree", scree), ("moss", mossm), ("shore", shore), ("under", under), ("ledge", ledge), ("terr", riser)):
    _sk.node.name = f"MASK_{_nm}"                                    # tagged for the mask debug view (b91_masks.py)


def mixc(a, b, f):
    n = nd("ShaderNodeMix", data_type='RGBA'); L(f, n.inputs[0]); L(a, n.inputs[6]); L(b, n.inputs[7]); return n.outputs[2]


def mixf(a, b, f):
    n = nd("ShaderNodeMix", data_type='FLOAT'); L(f, n.inputs[0])
    for i, v in ((2, a), (3, b)):
        (L(v, n.inputs[i]) if not isinstance(v, (int, float)) else setattr(n.inputs[i], "default_value", v))
    return n.outputs[0]


def mixv(a, b, f):
    n = nd("ShaderNodeMix", data_type='VECTOR'); L(f, n.inputs[0]); L(a, n.inputs[4]); L(b, n.inputs[5]); return n.outputs[1]


# meadow colour: greener in hollows/wet, browner and paler high up and on ridges (exposure), patchy
hue = nd("ShaderNodeHueSaturation"); L(Ls["meadow"]["col"], hue.inputs["Color"])
L(mathn('MULTIPLY_ADD', mathn('SUBTRACT', patch, 0.5), 0.06, 0.5 + PAL["meadow_hue"]), hue.inputs["Hue"])
hue.inputs["Saturation"].default_value = 1.05; hue.inputs["Value"].default_value = 0.85
dry = mathn('MAXIMUM', ramp(z, 120.0, 330.0), mathn('MULTIPLY', ridge, 0.6))
drycol = nd("ShaderNodeHueSaturation"); L(hue.outputs[0], drycol.inputs["Color"])
drycol.inputs["Hue"].default_value = 0.47; drycol.inputs["Saturation"].default_value = 0.65; drycol.inputs["Value"].default_value = 1.05
dry.node.name = "MASK_dry"
meadow = mixc(hue.outputs[0], drycol.outputs[0], dry)
tint = nd("ShaderNodeMix", data_type='RGBA', blend_type='MULTIPLY'); tint.inputs[0].default_value = 0.55
L(meadow, tint.inputs[6]); tint.inputs[7].default_value = (*PAL["meadow_tint"], 1.0); meadow = tint.outputs[2]
hn = nd("ShaderNodeTexNoise"); hn.inputs["Scale"].default_value = 1 / 140.0; hn.inputs["Detail"].default_value = 3; L(tc.outputs["Object"], hn.inputs["Vector"])
heath = mathn('MULTIPLY', ramp(hn.outputs["Fac"], 0.56, 0.68), ramp(slope, 8.0, 18.0))
hcol = nd("ShaderNodeMix", data_type='RGBA', blend_type='MULTIPLY'); L(heath, hcol.inputs[0]); L(meadow, hcol.inputs[6])
hcol.inputs[7].default_value = (*PAL["heath"], 1.0); meadow = hcol.outputs[2]                                    # violet heath
heath.node.name = "MASK_heath"; near_w.node.name = "MASK_near"
# basalt: darken and cool the cliff scan toward Faroese basalt
bas = nd("ShaderNodeHueSaturation"); L(Ls["cliff"]["col"], bas.inputs["Color"])
bas.inputs["Saturation"].default_value = 0.35; bas.inputs["Value"].default_value = 0.34; bas.inputs["Hue"].default_value = 0.52
rz = nd("ShaderNodeMix", data_type='RGBA', blend_type='MULTIPLY'); L(mathn('MULTIPLY', riser, 0.45), rz.inputs[0])
L(meadow, rz.inputs[6]); rz.inputs[7].default_value = (0.55, 0.45, 0.32, 1.0); meadow = rz.outputs[2]
col = meadow; rough = Ls["meadow"]["rough"]; nor = Ls["meadow"]["nor"]
scr = nd("ShaderNodeHueSaturation"); L(Ls["scree"]["col"], scr.inputs["Color"]); scr.inputs["Value"].default_value = 0.42; scr.inputs["Saturation"].default_value = 0.55
mz = nd("ShaderNodeMix", data_type='RGBA', blend_type='MULTIPLY'); mz.inputs[0].default_value = 1.0
L(Ls["moss"]["col"], mz.inputs[6]); mz.inputs[7].default_value = (*PAL["moss"], 1.0)                      # crimson stream moss
for key, mask, c in (("moss", mossm, mz.outputs[2]), ("scree", scree, scr.outputs[0]), ("cliff", cliff, bas.outputs[0])):
    col = mixc(col, c, mask); rough = mixf(rough, Ls[key]["rough"], mask); nor = mixv(nor, Ls[key]["nor"], mask)
shore_col = mixc(Ls["mud"]["col"], Ls["sand"]["col"], ramp(z, 0.4, 1.0))
col = mixc(col, shore_col, shore); rough = mixf(rough, Ls["sand"]["rough"], shore); nor = mixv(nor, Ls["sand"]["nor"], shore)
col = mixc(col, Ls["bed"]["col"], under); rough = mixf(rough, Ls["bed"]["rough"], under); nor = mixv(nor, Ls["bed"]["nor"], under)
# wetness: darker and smoother near water and channels, and below the water line
wetall = mathn('MAXIMUM', mathn('MULTIPLY', wet, 0.8), ramp(z, 0.7, 0.05), clamp=True)
dark = nd("ShaderNodeMix", data_type='RGBA', blend_type='MULTIPLY'); L(wetall, dark.inputs[0]); L(col, dark.inputs[6])
dark.inputs[7].default_value = (0.55, 0.55, 0.58, 1.0); col = dark.outputs[2]
rough = mixf(rough, 0.22, mathn('MULTIPLY', wetall, 0.8))
dfar = nd("ShaderNodeMapRange", interpolation_type='SMOOTHSTEP'); L(cam.outputs["View Distance"], dfar.inputs["Value"])
dfar.inputs["From Min"].default_value = 450.0; dfar.inputs["From Max"].default_value = 1600.0
soft = nd("ShaderNodeMix", data_type='RGBA'); L(mathn('MULTIPLY', dfar.outputs["Result"], 0.55), soft.inputs[0]); L(col, soft.inputs[6])
mean_c = nd("ShaderNodeMix", data_type='RGBA', blend_type='MIX'); mean_c.inputs[0].default_value = 0.0
L(meadow, mean_c.inputs[6]); L(meadow, mean_c.inputs[7])
blur = nd("ShaderNodeHueSaturation"); L(col, blur.inputs["Color"]); blur.inputs["Saturation"].default_value = 0.9; blur.inputs["Value"].default_value = 0.92
L(blur.outputs[0], soft.inputs[7]); col = soft.outputs[2]
bs = nd("ShaderNodeBsdfPrincipled"); L(col, bs.inputs["Base Color"]); L(rough, bs.inputs["Roughness"])
nn = nd("ShaderNodeVectorMath", operation='NORMALIZE'); L(nor, nn.inputs[0])
tb = nd("ShaderNodeBump"); tb.inputs["Strength"].default_value = 0.6; tb.inputs["Distance"].default_value = 0.12
L(mathn('MULTIPLY', tw.outputs["Fac"], terr_m), tb.inputs["Height"]); L(nn.outputs[0], tb.inputs["Normal"]); L(tb.outputs[0], bs.inputs["Normal"])
bs.inputs["Specular IOR Level"].default_value = 0.45
# night bioluminescence: speckled glow in the stream moss and on soaked ground (scene property bay_night, tod.py)
ngt = nd("ShaderNodeAttribute", attribute_type='VIEW_LAYER', attribute_name="bay_night")
vo = nd("ShaderNodeTexVoronoi", feature='F1'); vo.inputs["Scale"].default_value = 3.5; vo.inputs["Randomness"].default_value = 1.0
L(tc.outputs["Object"], vo.inputs["Vector"])
dots = ramp(vo.outputs["Distance"], 0.13, 0.04)
gm = mathn('MULTIPLY', mathn('MULTIPLY', mossm, mathn('MULTIPLY', ramp(flow, 2.1, 2.6), ramp(z, 2.0, 4.0))), dots)   # stream moss only, not the lagoon shore
gm = mathn('MULTIPLY', gm, mathn('SUBTRACT', 1.0, under, clamp=True)); gm.node.name = "MASK_glow"
gem = nd("ShaderNodeEmission"); gem.inputs["Color"].default_value = (*PAL["glow"], 1.0)
L(mathn('MULTIPLY', mathn('MULTIPLY', gm, ngt.outputs["Fac"]), 0.14), gem.inputs["Strength"])
sh = nd("ShaderNodeAddShader"); L(bs.outputs[0], sh.inputs[0]); L(gem.outputs[0], sh.inputs[1])
out = nd("ShaderNodeOutputMaterial"); L(sh.outputs[0], out.inputs["Surface"])
for on in ("BAY_Terrain", "BAY_TFar", "BAY_TContext"):
    o = bpy.data.objects.get(on)
    if o:
        o.data.materials.clear(); o.data.materials.append(m)
print("terrain material built:", len(N), "nodes, palette", os.environ.get("PALETTE", "B"))
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
