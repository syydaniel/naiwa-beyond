"""Alien flora sources for 彼岸谷 (Avatar-like, but built to read as real): hidden source objects for the scatters in
b18_alien.py. Night glow everywhere comes from the scene custom property "bay_night" (0 day .. 1 night, set and keyed by
tod.py) read with a View Layer attribute node, so one value switches all bioluminescence.
  BAY_Helico_0..5  (BAY_SRC_helico): "helicoradian" spiral plants. One leaf coils 1.3-2 turns around a slender stalk as a
                   fan-shaped helicoid (outer edge lifting and rippling), crimson at the stalk -> orange -> gold rim, radial
                   veins, thin and translucent (glows when backlit), rim + veins faintly bioluminescent at night.
  BAY_Tube_0..4    (BAY_SRC_tube): clusters of 7-26 waxy tubes (0.3-2.4 m) with flared, rolled lips, lilac-white with
                   violet growth bands; the open mouths and the bands glow cyan at night.
  BAY_Sprite       (BAY_SRC_sprite): a drifting seed (5 cm): a pale core with 22 fine filaments in a jellyfish/dandelion
                   crown, white fluff by day, cyan-white glow at night (instanced by the BAY_Sprites particle field).
Re-runnable."""
import bpy, bmesh, math, random
SRC = bpy.data.collections.get("BAY_FLORA_SRC")


def src_coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if SRC and c.name not in [x.name for x in SRC.children]:
        SRC.children.link(c)
    for o in list(c.objects):
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    return c


def new_mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = m.node_tree; nt.nodes.clear()
    return m, nt.nodes, nt.links.new


def night(N):
    a = N.new("ShaderNodeAttribute"); a.attribute_type = 'VIEW_LAYER'; a.attribute_name = "bay_night"; return a.outputs["Fac"]


def mathn(N, L, op, a, b):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b)):
        (n.inputs[i].__setattr__("default_value", v) if isinstance(v, (int, float)) else L(v, n.inputs[i]))
    return n.outputs[0]


# ---------------------------------------------------------------- helicoradian
mh, N, L = new_mat("BAY_HelicoMat")
uv = N.new("ShaderNodeUVMap"); sep = N.new("ShaderNodeSeparateXYZ"); L(uv.outputs[0], sep.inputs[0])
ramp = N.new("ShaderNodeValToRGB"); L(sep.outputs["X"], ramp.inputs[0])            # across: stalk (0) -> rim (1)
e = ramp.color_ramp.elements
e[0].position = 0.0; e[0].color = (0.16, 0.025, 0.02, 1); e[1].position = 1.0; e[1].color = (0.62, 0.48, 0.16, 1)
x = e.new(0.40); x.color = (0.45, 0.09, 0.03, 1); x = e.new(0.78); x.color = (0.68, 0.26, 0.06, 1)
vein = N.new("ShaderNodeTexWave"); vein.wave_type = 'BANDS'; vein.bands_direction = 'Y'; vein.inputs["Scale"].default_value = 26.0
vein.inputs["Distortion"].default_value = 3.0; vein.inputs["Detail"].default_value = 4.0; vein.inputs["Detail Scale"].default_value = 1.5
L(uv.outputs[0], vein.inputs["Vector"])
vr = N.new("ShaderNodeMapRange"); L(vein.outputs["Fac"], vr.inputs["Value"]); vr.inputs["From Min"].default_value = 0.80; vr.inputs["From Max"].default_value = 0.97
dark = N.new("ShaderNodeMix"); dark.data_type = 'RGBA'; dark.blend_type = 'MULTIPLY'; L(vr.outputs["Result"], dark.inputs[0])
L(ramp.outputs["Color"], dark.inputs[6]); dark.inputs[7].default_value = (0.62, 0.30, 0.22, 1)
hj = N.new("ShaderNodeAttribute"); hj.attribute_type = 'INSTANCER'; hj.attribute_name = "bay_hue"
hm = N.new("ShaderNodeMath"); hm.operation = 'MULTIPLY_ADD'; L(hj.outputs["Fac"], hm.inputs[0]); hm.inputs[1].default_value = 0.03; hm.inputs[2].default_value = 0.5
hs = N.new("ShaderNodeHueSaturation"); L(dark.outputs[2], hs.inputs["Color"]); L(hm.outputs[0], hs.inputs["Hue"]); hs.inputs["Saturation"].default_value = 0.85
dry = N.new("ShaderNodeTexNoise"); dry.inputs["Scale"].default_value = 7.0; dry.inputs["Detail"].default_value = 5.0; L(uv.outputs[0], dry.inputs["Vector"])
dm = N.new("ShaderNodeMapRange"); L(sep.outputs["X"], dm.inputs["Value"]); dm.inputs["From Min"].default_value = 0.8; dm.inputs["From Max"].default_value = 1.0
dn = N.new("ShaderNodeMath"); dn.operation = 'MULTIPLY'; L(dm.outputs["Result"], dn.inputs[0]); L(dry.outputs["Fac"], dn.inputs[1])
dc = N.new("ShaderNodeMix"); dc.data_type = 'RGBA'; L(dn.outputs[0], dc.inputs[0]); L(hs.outputs[0], dc.inputs[6]); dc.inputs[7].default_value = (0.20, 0.12, 0.06, 1)   # dried, torn rims
bs = N.new("ShaderNodeBsdfPrincipled"); L(dc.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.55
bs.inputs["Sheen Weight"].default_value = 0.35; bs.inputs["Sheen Roughness"].default_value = 0.6
bs.inputs["Subsurface Weight"].default_value = 0.25; bs.inputs["Subsurface Radius"].default_value = (0.06, 0.02, 0.01); bs.inputs["Subsurface Scale"].default_value = 0.2
wr = N.new("ShaderNodeTexNoise"); wr.inputs["Scale"].default_value = 60.0; wr.inputs["Detail"].default_value = 6.0; L(uv.outputs[0], wr.inputs["Vector"])
bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.002
L(wr.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
bs.inputs["Specular IOR Level"].default_value = 0.35
tr = N.new("ShaderNodeBsdfTranslucent"); L(dc.outputs[2], tr.inputs["Color"])
mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.3; L(bs.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
rim = N.new("ShaderNodeMapRange"); L(sep.outputs["X"], rim.inputs["Value"]); rim.inputs["From Min"].default_value = 0.92; rim.inputs["From Max"].default_value = 1.0
spots = N.new("ShaderNodeTexVoronoi"); spots.inputs["Scale"].default_value = 18.0; L(uv.outputs[0], spots.inputs["Vector"])
spm = N.new("ShaderNodeMapRange"); L(spots.outputs["Distance"], spm.inputs["Value"]); spm.inputs["From Min"].default_value = 0.12; spm.inputs["From Max"].default_value = 0.04
pat = mathn(N, L, 'MAXIMUM', rim.outputs["Result"], mathn(N, L, 'MULTIPLY', spm.outputs["Result"], 0.7))
em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.04, 0.75, 1.0, 1)
L(mathn(N, L, 'MULTIPLY', mathn(N, L, 'MULTIPLY', pat, night(N)), 0.35), em.inputs["Strength"])
ad = N.new("ShaderNodeAddShader"); L(mx.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
out = N.new("ShaderNodeOutputMaterial"); L(ad.outputs[0], out.inputs["Surface"])


def helico(c, name, H, turns, Rmax, lean):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    M, K = 140, 10
    grid = []
    for i in range(M + 1):
        t = i / M; z = H * (0.10 + 0.88 * t); th = t * turns * 2 * math.pi
        ro = 0.025 + Rmax * (math.sin(math.pi * min(1.0, t ** 0.85)) ** 0.7)
        row = []
        for k in range(K + 1):
            u = k / K; r = 0.018 + (ro - 0.018) * u * (1.0 + 0.08 * math.sin(17 * th + 1.3) * u)
            zz = z + 0.10 * (r - 0.018) * (1.0 + 0.6 * math.sin(3 * th))          # the outer edge lifts and ripples
            zz += 0.035 * (u ** 3) * math.sin(23 * th) - 0.05 * (u ** 4) * ro       # ruffles, the rim curls down
            bend = lean * (z / H) ** 2                                            # the whole plant leans a little
            row.append(bm.verts.new((r * math.cos(th) + bend, r * math.sin(th), zz)))
        grid.append(row)
    for i in range(M):
        for k in range(K):
            f = bm.faces.new((grid[i][k], grid[i][k + 1], grid[i + 1][k + 1], grid[i + 1][k]))
            for lp, (uu, vv) in zip(f.loops, ((k / K, i / M), ((k + 1) / K, i / M), ((k + 1) / K, (i + 1) / M), (k / K, (i + 1) / M))):
                lp[uvl].uv = (uu, vv)
    ring_prev = None                                                             # the stalk
    for i in range(25):
        t = i / 24; z = H * t; rr = 0.03 * (1 - 0.6 * t); bend = lean * t ** 2
        ring = [bm.verts.new((rr * math.cos(a) + bend, rr * math.sin(a), z)) for a in [j * 2 * math.pi / 8 for j in range(8)]]
        if ring_prev:
            for j in range(8):
                f = bm.faces.new((ring_prev[j], ring_prev[(j + 1) % 8], ring[(j + 1) % 8], ring[j]))
                for lp in f.loops:
                    lp[uvl].uv = (0.0, t)
        ring_prev = ring
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mh)
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    return o


ch = src_coll("BAY_SRC_helico"); rnd = random.Random(5)
for k in range(6):
    helico(ch, f"BAY_Helico_{k}", H=rnd.uniform(1.4, 2.8), turns=rnd.uniform(1.3, 2.0), Rmax=rnd.uniform(0.28, 0.45), lean=rnd.uniform(-0.15, 0.15))

# ---------------------------------------------------------------- tube clusters
mt, N, L = new_mat("BAY_TubeMat")
uv = N.new("ShaderNodeUVMap"); sep = N.new("ShaderNodeSeparateXYZ"); L(uv.outputs[0], sep.inputs[0])
v = sep.outputs["Y"]                                                           # 0 base .. 1 lip, > 1 inside the mouth
band = N.new("ShaderNodeTexWave"); band.wave_type = 'BANDS'; band.bands_direction = 'Y'; band.inputs["Scale"].default_value = 2.2
band.inputs["Distortion"].default_value = 2.0; band.inputs["Detail"].default_value = 3.0; L(uv.outputs[0], band.inputs["Vector"])
bandm = N.new("ShaderNodeMapRange"); L(band.outputs["Fac"], bandm.inputs["Value"]); bandm.inputs["From Min"].default_value = 0.72; bandm.inputs["From Max"].default_value = 0.92
cr = N.new("ShaderNodeValToRGB"); L(v, cr.inputs[0]); e = cr.color_ramp.elements
e[0].position = 0.0; e[0].color = (0.16, 0.07, 0.16, 1); e[1].position = 1.0; e[1].color = (0.80, 0.74, 0.86, 1)
x = e.new(0.35); x.color = (0.46, 0.30, 0.50, 1); x = e.new(0.85); x.color = (0.86, 0.80, 0.90, 1)
bm_ = N.new("ShaderNodeMix"); bm_.data_type = 'RGBA'; bm_.blend_type = 'MULTIPLY'; L(bandm.outputs["Result"], bm_.inputs[0])
L(cr.outputs["Color"], bm_.inputs[6]); bm_.inputs[7].default_value = (0.42, 0.22, 0.52, 1)
bs = N.new("ShaderNodeBsdfPrincipled"); L(bm_.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.38
bs.inputs["Subsurface Weight"].default_value = 0.35; bs.inputs["Subsurface Radius"].default_value = (0.05, 0.03, 0.06)
bs.inputs["Subsurface Scale"].default_value = 0.4; bs.inputs["Specular IOR Level"].default_value = 0.45
mouth = N.new("ShaderNodeMapRange"); L(v, mouth.inputs["Value"]); mouth.inputs["From Min"].default_value = 0.93; mouth.inputs["From Max"].default_value = 1.08
glowp = mathn(N, L, 'MAXIMUM', mouth.outputs["Result"], mathn(N, L, 'MULTIPLY', bandm.outputs["Result"], 0.35))
em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.05, 0.55, 1.0, 1)
L(mathn(N, L, 'MULTIPLY', mathn(N, L, 'MULTIPLY', glowp, night(N)), 0.6), em.inputs["Strength"])
ad = N.new("ShaderNodeAddShader"); L(bs.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
out = N.new("ShaderNodeOutputMaterial"); L(ad.outputs[0], out.inputs["Surface"])


def tube_cluster(c, name, n, hmax, spread, seed):
    rnd = random.Random(seed)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); K = 12
    for i in range(n):
        d = abs(rnd.gauss(0, spread * 0.45)); a = rnd.uniform(0, 2 * math.pi)
        cx, cy = d * math.cos(a), d * math.sin(a)
        h = hmax * rnd.uniform(0.25, 1.0) * (1.0 - 0.55 * min(1.0, d / spread))       # tallest in the middle
        r0 = 0.018 + 0.05 * (h / hmax) ** 0.6 * rnd.uniform(0.7, 1.2)
        out_x, out_y = math.cos(a) * 0.18 * h * min(1.0, d / spread + 0.2), math.sin(a) * 0.18 * h * min(1.0, d / spread + 0.2)
        rings = []
        prof = [(t / 14.0) for t in range(15)]
        for t in prof:                                                            # outer wall
            rr = r0 * (1.0 + 0.18 * math.sin(math.pi * t)) + r0 * 0.9 * max(0.0, (t - 0.86) / 0.14) ** 2
            rings.append((t, t * h, rr, t))
        rings.append((1.0, h + r0 * 0.15, r0 * 1.75, 1.03))                      # rolled lip
        rings.append((1.0, h - r0 * 0.1, r0 * 1.35, 1.06))                       # inner wall going down
        rings.append((1.0, h - r0 * 2.5, r0 * 0.75, 1.10))
        prev = None
        for (t, z, rr, vv) in rings:
            bend = (t ** 2)
            ring = [bm.verts.new((cx + out_x * bend + rr * math.cos(2 * math.pi * j / K), cy + out_y * bend + rr * math.sin(2 * math.pi * j / K), z))
                    for j in range(K)]
            if prev:
                pr, pv = prev
                for j in range(K):
                    f = bm.faces.new((pr[j], pr[(j + 1) % K], ring[(j + 1) % K], ring[j]))
                    for lp, (uu, vvv) in zip(f.loops, ((j / K, pv), ((j + 1) / K, pv), ((j + 1) / K, vv), (j / K, vv))):
                        lp[uvl].uv = (uu, vvv)
            prev = (ring, vv)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mt)
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    return o


ct = src_coll("BAY_SRC_tube"); rnd = random.Random(9)
for k in range(5):
    tube_cluster(ct, f"BAY_Tube_{k}", n=rnd.randint(7, 26), hmax=rnd.uniform(1.0, 2.4), spread=rnd.uniform(0.5, 1.2), seed=40 + k)

# ---------------------------------------------------------------- drifting seed (woodsprite-like)
ms, N, L = new_mat("BAY_SpriteMat")
bs = N.new("ShaderNodeBsdfPrincipled"); bs.inputs["Base Color"].default_value = (0.92, 0.95, 1.0, 1)
bs.inputs["Roughness"].default_value = 0.5; bs.inputs["Transmission Weight"].default_value = 0.6
em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.25, 0.85, 1.0, 1)
pa = N.new("ShaderNodeAttribute"); pa.attribute_type = 'INSTANCER'; pa.attribute_name = "bay_glow"   # slow per-seed pulse (b18)
L(mathn(N, L, 'MULTIPLY', mathn(N, L, 'MULTIPLY', night(N), pa.outputs["Fac"]), 0.7), em.inputs["Strength"])
ad = N.new("ShaderNodeAddShader"); L(bs.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
out = N.new("ShaderNodeOutputMaterial"); L(ad.outputs[0], out.inputs["Surface"])
cs = src_coll("BAY_SRC_sprite"); rnd = random.Random(3)
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.006)
for i in range(22):                                                           # filaments: thin tapered blades in a crown
    th = 2 * math.pi * i / 22 + rnd.uniform(-0.1, 0.1); el = math.radians(rnd.uniform(25, 75)); ln = rnd.uniform(0.035, 0.055)
    dx, dy, dz = math.cos(th) * math.cos(el), math.sin(th) * math.cos(el), math.sin(el)
    w = 0.0009; px, py = -math.sin(th) * w, math.cos(th) * w
    a = bm.verts.new((px, py, 0.0)); b = bm.verts.new((-px, -py, 0.0))
    tip = (dx * ln, dy * ln, dz * ln - 0.25 * ln * (1 - dz))                 # drooping tips
    c2 = bm.verts.new((tip[0] + px * 0.3, tip[1] + py * 0.3, tip[2])); d2 = bm.verts.new((tip[0] - px * 0.3, tip[1] - py * 0.3, tip[2]))
    bm.faces.new((a, b, d2, c2))
me = bpy.data.meshes.new("BAY_Sprite"); bm.to_mesh(me); bm.free(); me.materials.append(ms)
o = bpy.data.objects.new("BAY_Sprite", me); cs.objects.link(o)
print("alien sources:", [o.name for o in ch.objects], [o.name for o in ct.objects], [o.name for o in cs.objects])
