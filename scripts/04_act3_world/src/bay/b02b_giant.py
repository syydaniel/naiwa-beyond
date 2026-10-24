"""The 彼岸 giant, a fictional gas giant (not a Saturn copy). Replaces the procedural planet / ring shading of
b02 with: the custom giant map (src/bay/planet_tex.py: real cloud turbulence, own bands and chemistry, superstorm),
limb haze, faint polar aurora ovals on the night side; the main rings from the re-gapped real ring profile (icy, dusty
rose inner ring, translucent glow when backlit); a faint outer dust ring (BAY_Ring2); two moons (BAY_MoonA icy with
cracks, BAY_MoonB sulphur-volcanic). Moons and rings are lit only by BAY_SunPlanet (light linking, like the giant), so
the rings shade the giant and the giant shades the rings and moons for real. Re-runnable."""
import bpy, bmesh, math, os
from mathutils import Vector
R = "~/Movies/NAIWA_BEYOND"; PT = f"{R}/assets/planet_tex"
sc = bpy.data.scenes["BAY"]
exec(open(f"{R}/src/bay/tod.py").read())
planet = bpy.data.objects["BAY_Planet"]; ring = bpy.data.objects["BAY_Ring"]
CS = bpy.data.collections["BAY_SKY"]
pr = max(planet.dimensions) / 2
lk = bpy.data.collections["BAY_PlanetLink"]; lx = bpy.data.collections["BAY_PlanetExclude"]


def link_sky(o):
    """lit only by BAY_SunPlanet (the land lights exclude it), shades / is shaded by the giant system"""
    for c, state in ((lk, 'INCLUDE'), (lx, 'EXCLUDE')):
        if o.name not in c.objects:
            c.objects.link(o)
        for co in c.collection_objects:
            co.light_linking.link_state = state


def nodes(m):
    m.use_nodes = True; t = m.node_tree; t.nodes.clear(); return t.nodes, t.links.new


def mth(N, L, op, a, b=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        (n.inputs[i].__setattr__("default_value", v) if isinstance(v, (int, float)) else L(v, n.inputs[i]))
    return n.outputs[0]


def sky_haze(N, L, strength):
    """the sky radiance along the view ray (our own atmosphere in front of the body)"""
    g = N.new("ShaderNodeNewGeometry"); neg = N.new("ShaderNodeVectorMath"); neg.operation = 'SCALE'
    neg.inputs["Scale"].default_value = -1.0; L(g.outputs["Incoming"], neg.inputs[0])
    sk = N.new("ShaderNodeTexSky"); sk.name = "BAY_PlanetSky"; sk.sky_type = 'MULTIPLE_SCATTERING'; sk.sun_disc = False
    sk.altitude = 40.0; sk.aerosol_density = 1.0; L(neg.outputs[0], sk.inputs[0])
    em = N.new("ShaderNodeEmission"); L(sk.outputs[0], em.inputs[0]); em.inputs["Strength"].default_value = strength
    return em.outputs[0]


# ---------------------------------------------------------------- the giant
m = bpy.data.materials["BAY_PlanetMat"]; N, L = nodes(m)
tc = N.new("ShaderNodeTexCoord")
tex = N.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(f"{PT}/giant_albedo_v1.png", check_existing=True)
tex.projection = 'SPHERE'; tex.interpolation = 'Cubic'
spin = N.new("ShaderNodeMapping"); spin.name = "BAY_PlanetSpin"; L(tc.outputs["Object"], spin.inputs["Vector"])   # tod.set_sky_clock
L(spin.outputs[0], tex.inputs["Vector"])
lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
limb = mth(N, L, 'POWER', lw.outputs["Facing"], 2.6)
hz = N.new("ShaderNodeMix"); hz.data_type = 'RGBA'; L(mth(N, L, 'MULTIPLY', limb, 0.25), hz.inputs[0])
L(tex.outputs["Color"], hz.inputs[6]); hz.inputs[7].default_value = (0.60, 0.50, 0.42, 1)        # limb darkening (deep haze)
bs = N.new("ShaderNodeBsdfPrincipled"); L(hz.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 1.0
bs.inputs["Specular IOR Level"].default_value = 0.0
bs.inputs["Diffuse Roughness"].default_value = 0.0 if "Diffuse Roughness" in bs.inputs else 0.0
# polar aurora ovals (night side only shows them; emission is tiny against the lit disc)
sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
lat = mth(N, L, 'DIVIDE', sep.outputs["Z"], pr)
oval = N.new("ShaderNodeMapRange"); L(mth(N, L, 'ABSOLUTE', lat, None), oval.inputs["Value"])
oval.interpolation_type = 'SMOOTHSTEP'; oval.inputs["From Min"].default_value = 0.90; oval.inputs["From Max"].default_value = 0.955
oval2 = N.new("ShaderNodeMapRange"); L(mth(N, L, 'ABSOLUTE', lat, None), oval2.inputs["Value"])
oval2.interpolation_type = 'SMOOTHSTEP'; oval2.inputs["From Min"].default_value = 0.99; oval2.inputs["From Max"].default_value = 0.965
curt = N.new("ShaderNodeTexNoise"); curt.inputs["Scale"].default_value = 6.0 / pr; curt.inputs["Detail"].default_value = 6.0
L(tc.outputs["Object"], curt.inputs["Vector"])
au = mth(N, L, 'MULTIPLY', mth(N, L, 'MULTIPLY', oval.outputs["Result"], oval2.outputs["Result"]), curt.outputs["Fac"])
aem = N.new("ShaderNodeEmission"); aem.inputs["Color"].default_value = (0.25, 1.0, 0.55, 1); L(mth(N, L, 'MULTIPLY', au, 0.35), aem.inputs["Strength"])
a1 = N.new("ShaderNodeAddShader"); L(bs.outputs[0], a1.inputs[0]); L(aem.outputs[0], a1.inputs[1])
a2 = N.new("ShaderNodeAddShader"); L(a1.outputs[0], a2.inputs[0]); L(sky_haze(N, L, 0.012), a2.inputs[1])
out = N.new("ShaderNodeOutputMaterial"); L(a2.outputs[0], out.inputs["Surface"])

# ---------------------------------------------------------------- main rings
r_in, r_out = pr * 1.32, pr * 2.25
mr = bpy.data.materials["BAY_RingMat"]; N, L = nodes(mr)
tc = N.new("ShaderNodeTexCoord"); ln = N.new("ShaderNodeVectorMath"); ln.operation = 'LENGTH'; L(tc.outputs["Object"], ln.inputs[0])
uu = N.new("ShaderNodeMapRange"); uu.inputs["From Min"].default_value = r_in; uu.inputs["From Max"].default_value = r_out
L(ln.outputs["Value"], uu.inputs["Value"])
cx = N.new("ShaderNodeCombineXYZ"); L(uu.outputs["Result"], cx.inputs["X"]); cx.inputs["Y"].default_value = 0.5
rt = N.new("ShaderNodeTexImage"); rt.image = bpy.data.images.load(f"{PT}/giant_ring_v1.png", check_existing=True)
rt.extension = 'EXTEND'; rt.interpolation = 'Linear'; L(cx.outputs[0], rt.inputs["Vector"])
rt.image.alpha_mode = 'STRAIGHT'
dif = N.new("ShaderNodeBsdfDiffuse"); L(rt.outputs["Color"], dif.inputs["Color"])
trl = N.new("ShaderNodeBsdfTranslucent"); L(rt.outputs["Color"], trl.inputs["Color"])        # glow when backlit
mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.35; L(dif.outputs[0], mx.inputs[1]); L(trl.outputs[0], mx.inputs[2])
ad = N.new("ShaderNodeAddShader"); L(mx.outputs[0], ad.inputs[0]); L(sky_haze(N, L, 0.012), ad.inputs[1])
trn = N.new("ShaderNodeBsdfTransparent")
op = N.new("ShaderNodeMixShader"); L(rt.outputs["Alpha"], op.inputs[0]); L(trn.outputs[0], op.inputs[1]); L(ad.outputs[0], op.inputs[2])
out = N.new("ShaderNodeOutputMaterial"); L(op.outputs[0], out.inputs["Surface"])

# ---------------------------------------------------------------- faint outer dust ring
for o in [o for o in bpy.data.objects if o.name in ("BAY_Ring2", "BAY_MoonA", "BAY_MoonB")]:
    me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
bm = bmesh.new(); seg = 256; q_in, q_out = pr * 2.42, pr * 3.4; vin, vout = [], []
for k in range(seg):
    t = 2 * math.pi * k / seg
    vin.append(bm.verts.new((q_in * math.cos(t), q_in * math.sin(t), 0))); vout.append(bm.verts.new((q_out * math.cos(t), q_out * math.sin(t), 0)))
for k in range(seg):
    bm.faces.new((vin[k], vout[k], vout[(k + 1) % seg], vin[(k + 1) % seg]))
me = bpy.data.meshes.new("BAY_Ring2"); bm.to_mesh(me); bm.free()
ring2 = bpy.data.objects.new("BAY_Ring2", me); CS.objects.link(ring2)
ring2.location = ring.location; ring2.rotation_euler = ring.rotation_euler; ring2.visible_shadow = True
m2 = bpy.data.materials.get("BAY_Ring2Mat") or bpy.data.materials.new("BAY_Ring2Mat"); N, L = nodes(m2)
tc = N.new("ShaderNodeTexCoord"); ln = N.new("ShaderNodeVectorMath"); ln.operation = 'LENGTH'; L(tc.outputs["Object"], ln.inputs[0])
u2 = N.new("ShaderNodeMapRange"); u2.inputs["From Min"].default_value = q_in; u2.inputs["From Max"].default_value = q_out
L(ln.outputs["Value"], u2.inputs["Value"])
bump = mth(N, L, 'MULTIPLY', mth(N, L, 'SINE', mth(N, L, 'MULTIPLY', u2.outputs["Result"], math.pi)), 0.10)   # thin, soft-edged
nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '1D'; nz.inputs["Scale"].default_value = 40.0; L(u2.outputs["Result"], nz.inputs["W"])
alpha = mth(N, L, 'MULTIPLY', bump, mth(N, L, 'ADD', 0.4, nz.outputs["Fac"]))
d2 = N.new("ShaderNodeBsdfTranslucent"); d2.inputs["Color"].default_value = (0.85, 0.62, 0.55, 1)
df = N.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (0.70, 0.55, 0.50, 1)
mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.6; L(df.outputs[0], mx.inputs[1]); L(d2.outputs[0], mx.inputs[2])
trn = N.new("ShaderNodeBsdfTransparent")
op = N.new("ShaderNodeMixShader"); L(alpha, op.inputs[0]); L(trn.outputs[0], op.inputs[1]); L(mx.outputs[0], op.inputs[2])
out = N.new("ShaderNodeOutputMaterial"); L(op.outputs[0], out.inputs["Surface"])
ring2.data.materials.append(m2); link_sky(ring2)


# ---------------------------------------------------------------- moons
def moon(name, az, el, diam, dist, kind):
    d = dir_azel(az, el); r = diam * pr                              # diam = radius in giant radii (orbit set by tod.set_sky_clock)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me); CS.objects.link(o); o.location = d * dist; o.visible_shadow = True
    o.rotation_euler = (0.3, 0.2, az / 57.3)
    mm = bpy.data.materials.get(name + "Mat") or bpy.data.materials.new(name + "Mat"); N, L = nodes(mm)
    tc = N.new("ShaderNodeTexCoord")
    if kind == "ice":                                                  # Europa-like: white-blue ice crossed by rusty lineae
        vo = N.new("ShaderNodeTexVoronoi"); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value = 3.0 / r
        wp = N.new("ShaderNodeTexNoise"); wp.inputs["Scale"].default_value = 2.0 / r; wp.inputs["Detail"].default_value = 6
        L(tc.outputs["Object"], wp.inputs["Vector"])
        mv = N.new("ShaderNodeVectorMath"); mv.operation = 'MULTIPLY_ADD'; L(wp.outputs["Color"], mv.inputs[0])
        mv.inputs[1].default_value = (r * 0.5,) * 3; L(tc.outputs["Object"], mv.inputs[2]); L(mv.outputs[0], vo.inputs["Vector"])
        cr = N.new("ShaderNodeMapRange"); L(vo.outputs["Distance"], cr.inputs["Value"]); cr.inputs["From Min"].default_value = 0.0
        cr.inputs["From Max"].default_value = 0.03
        c = N.new("ShaderNodeMix"); c.data_type = 'RGBA'; L(cr.outputs["Result"], c.inputs[0])
        c.inputs[6].default_value = (0.45, 0.25, 0.15, 1); c.inputs[7].default_value = (0.86, 0.90, 0.95, 1)
        col = c.outputs[2]
    else:                                                              # Io-like: sulphur yellows, white frost, dark calderas
        n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 3.0 / r; n1.inputs["Detail"].default_value = 8
        L(tc.outputs["Object"], n1.inputs["Vector"])
        cr = N.new("ShaderNodeValToRGB"); L(n1.outputs["Fac"], cr.inputs[0]); e = cr.color_ramp.elements
        e[0].position = 0.3; e[0].color = (0.55, 0.35, 0.08, 1); e[1].position = 0.75; e[1].color = (0.95, 0.92, 0.70, 1)
        x = e.new(0.5); x.color = (0.90, 0.72, 0.20, 1)
        vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 5.0 / r; L(tc.outputs["Object"], vo.inputs["Vector"])
        sp = N.new("ShaderNodeMapRange"); L(vo.outputs["Distance"], sp.inputs["Value"]); sp.inputs["From Min"].default_value = 0.12
        sp.inputs["From Max"].default_value = 0.05
        c = N.new("ShaderNodeMix"); c.data_type = 'RGBA'; L(sp.outputs["Result"], c.inputs[0]); L(cr.outputs["Color"], c.inputs[6])
        c.inputs[7].default_value = (0.08, 0.05, 0.03, 1); col = c.outputs[2]
    bs = N.new("ShaderNodeBsdfPrincipled"); L(col, bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.9
    bs.inputs["Specular IOR Level"].default_value = 0.1
    ad = N.new("ShaderNodeAddShader"); L(bs.outputs[0], ad.inputs[0]); L(sky_haze(N, L, 0.02), ad.inputs[1])
    out = N.new("ShaderNodeOutputMaterial"); L(ad.outputs[0], out.inputs["Surface"])
    o.data.materials.append(mm); link_sky(o)
    return o


moon("BAY_MoonA", PLANET_AZ - 26.0, PLANET_EL + 17.0, 0.085, 90000.0, "ice")
moon("BAY_MoonB", PLANET_AZ + 15.0, PLANET_EL - 9.5, 0.055, 85000.0, "volcanic")
set_sky_clock(10.5)
for o in (ring, ring2):
    o.visible_shadow = True
print("giant v2: planet r %.0f m, rings %.0f-%.0f, dust ring %.0f-%.0f, moons A/B" % (pr, r_in, r_out, q_in, q_out))
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
