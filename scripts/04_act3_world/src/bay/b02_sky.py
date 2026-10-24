"""Sky for 彼岸湾: physical sky (multiple scattering) + sun lamp on one solar path + the giant ringed planet.
The moon we stand on is tidally locked to the gas giant, so the giant hangs at a FIXED place in the sky (PLANET_AZ /
PLANET_EL / PLANET_DIAM from src/bay/tod.py: azimuth 85 deg, elevation 19 deg, 16 deg across); only its phase changes as
the sun moves. It is a real sphere 40 km away lit by the same sun lamp, seen through the same atmosphere (its material
mixes in the sky radiance along the view ray as haze).
set_tod(h) (src/bay/tod.py) keys sky, sun, exposure for a time of day; sun path: latitude 35 deg, declination -8 deg
(noon elevation ~47 deg), rotated against the terrain map by SKY_ROT (see tod.py)."""
import bpy, bmesh, math
from mathutils import Vector, Euler, Matrix
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
if bpy.context.window:
    bpy.context.window.scene = sc
CS = bpy.data.collections["BAY_SKY"]
exec(open(f"{R}/src/bay/tod.py").read())          # PLANET_AZ/EL/DIAM/DIST, sun path


def dir_azel(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


def sun_azel(h):
    """solar azimuth (deg from north, clockwise) and elevation for local hour h"""
    phi, dl, H = math.radians(LAT), math.radians(DEC), math.radians(15.0 * (h - 12.0))
    se = math.sin(phi) * math.sin(dl) + math.cos(phi) * math.cos(dl) * math.cos(H)
    el = math.asin(max(-1, min(1, se)))
    az = math.atan2(math.sin(H), math.cos(H) * math.sin(phi) - math.tan(dl) * math.cos(phi)) + math.pi
    return math.degrees(az) % 360.0, math.degrees(el)


for o in [o for o in bpy.data.objects if o.name.startswith(("BAY_Sun", "BAY_Planet", "BAY_Ring"))]:
    bpy.data.objects.remove(o, do_unlink=True)

# ------------------------------------------------------------------ world: physical sky (stars: b33_night_sky.py)
w = sc.world; nt = w.node_tree; nt.nodes.clear()
sky = nt.nodes.new("ShaderNodeTexSky"); sky.name = "BAY_Sky"; sky.sky_type = 'MULTIPLE_SCATTERING'
sky.sun_disc = False; sky.sun_size = math.radians(0.6); sky.altitude = 40.0; sky.air_density = 1.0; sky.aerosol_density = 1.0
bg = nt.nodes.new("ShaderNodeBackground"); bg.name = "BAY_SkyBG"; bg.inputs["Strength"].default_value = 0.04  # sky / sun ratio measured: a white card in sun ~3.5x the sky at 90 deg
out = nt.nodes.new("ShaderNodeOutputWorld")
nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])

# ------------------------------------------------------------------ sun lamp
ld = bpy.data.lights.new("BAY_Sun", 'SUN'); ld.angle = math.radians(0.6); ld.energy = 4.0
sun = bpy.data.objects.new("BAY_Sun", ld); CS.objects.link(sun)
ld2 = bpy.data.lights.new("BAY_SunPlanet", 'SUN'); ld2.angle = math.radians(0.6); ld2.energy = 4.0
sunp = bpy.data.objects.new("BAY_SunPlanet", ld2); CS.objects.link(sunp)
ld3 = bpy.data.lights.new("BAY_Planetshine", 'SUN'); ld3.angle = math.radians(PLANET_DIAM); ld3.energy = 0.0
ld3.color = (1.0, 0.86, 0.68)                      # the giant's banded tan light
pshine = bpy.data.objects.new("BAY_Planetshine", ld3); CS.objects.link(pshine)

# ------------------------------------------------------------------ the giant planet and its rings
pd = dir_azel(PLANET_AZ, PLANET_EL); pc = pd * PLANET_DIST
pr = PLANET_DIST * math.tan(math.radians(PLANET_DIAM / 2))
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=128, v_segments=64, radius=pr)
me = bpy.data.meshes.new("BAY_Planet"); bm.to_mesh(me); bm.free()
for p in me.polygons:
    p.use_smooth = True
planet = bpy.data.objects.new("BAY_Planet", me); CS.objects.link(planet); planet.location = pc
# spin axis = ring normal: tilted so the rings open ~16 deg toward the viewer, axis leaning to the left
to_cam = (-pd).normalized()
side = to_cam.cross(Vector((0, 0, 1))).normalized(); upv = side.cross(to_cam).normalized()
axis = (upv * math.cos(math.radians(16)) + to_cam * math.sin(math.radians(16))).normalized()
axis = (Matrix.Rotation(math.radians(-24), 3, to_cam) @ axis).normalized()
rot = axis.to_track_quat('Z', 'Y').to_euler()
planet.rotation_euler = rot
# ring: annulus in the planet's equatorial plane
bm = bmesh.new(); seg = 256; r_in, r_out = pr * 1.32, pr * 2.25; vin, vout = [], []
for k in range(seg):
    t = 2 * math.pi * k / seg
    vin.append(bm.verts.new((r_in * math.cos(t), r_in * math.sin(t), 0))); vout.append(bm.verts.new((r_out * math.cos(t), r_out * math.sin(t), 0)))
for k in range(seg):
    bm.faces.new((vin[k], vout[k], vout[(k + 1) % seg], vin[(k + 1) % seg]))
me = bpy.data.meshes.new("BAY_Ring"); bm.to_mesh(me); bm.free()
ring = bpy.data.objects.new("BAY_Ring", me); CS.objects.link(ring); ring.location = pc; ring.rotation_euler = rot
for o in (planet, ring):
    o.visible_shadow = True
# light linking: BAY_Sun and the planetshine light the land, not the planet; BAY_SunPlanet lights only the planet + rings
lk = bpy.data.collections.get("BAY_PlanetLink") or bpy.data.collections.new("BAY_PlanetLink")
for o in (planet, ring):
    if o.name not in lk.objects:
        lk.objects.link(o)
sun.light_linking.receiver_collection = lk; pshine.light_linking.receiver_collection = lk
sunp.light_linking.receiver_collection = lk; sunp.light_linking.blocker_collection = lk   # only planet+rings shade each other
for co in lk.collection_objects:
    co.light_linking.link_state = 'INCLUDE'
# the same collection is used with EXCLUDE semantics for the land lights via a second collection
lx = bpy.data.collections.get("BAY_PlanetExclude") or bpy.data.collections.new("BAY_PlanetExclude")
for o in (planet, ring):
    if o.name not in lx.objects:
        lx.objects.link(o)
for co in lx.collection_objects:
    co.light_linking.link_state = 'EXCLUDE'
sun.light_linking.receiver_collection = lx; pshine.light_linking.receiver_collection = lx

# planet material: banded gas giant (domain-warped bands + storms), real diffuse lighting, + the sky in front as haze
m = bpy.data.materials.get("BAY_PlanetMat") or bpy.data.materials.new("BAY_PlanetMat"); m.use_nodes = True
t = m.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new
tc = N("ShaderNodeTexCoord"); sep = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
lat = N("ShaderNodeMath"); lat.operation = 'DIVIDE'; L(sep.outputs["Z"], lat.inputs[0]); lat.inputs[1].default_value = pr
nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 8; nz.inputs["Roughness"].default_value = 0.6
L(tc.outputs["Object"], nz.inputs["Vector"]); nz.inputs["Scale"].default_value = 2.5 / pr
warp = N("ShaderNodeMath"); warp.operation = 'MULTIPLY_ADD'; L(nz.outputs["Fac"], warp.inputs[0]); warp.inputs[1].default_value = 0.10; L(lat.outputs[0], warp.inputs[2])
bands = N("ShaderNodeValToRGB"); L(warp.outputs[0], bands.inputs[0])
cols = [(0.00, (0.55, 0.42, 0.30)), (0.18, (0.78, 0.66, 0.50)), (0.30, (0.62, 0.48, 0.34)), (0.42, (0.86, 0.78, 0.64)),
        (0.50, (0.70, 0.56, 0.40)), (0.58, (0.90, 0.84, 0.72)), (0.70, (0.58, 0.46, 0.34)), (0.82, (0.80, 0.72, 0.58)), (1.0, (0.50, 0.40, 0.30))]
e = bands.color_ramp.elements
while len(e) < len(cols):
    e.new(0.5)
for el_, (p_, c_) in zip(e, cols):
    el_.position = p_; el_.color = (*c_, 1)
mapr = N("ShaderNodeMapRange"); mapr.inputs["From Min"].default_value = -1.0; mapr.inputs["From Max"].default_value = 1.0
L(warp.outputs[0], mapr.inputs["Value"]); L(mapr.outputs[0], bands.inputs[0])
tr = N("ShaderNodeMixRGB"); tr.blend_type = 'MULTIPLY'; tr.inputs[0].default_value = 1.0; tr.inputs[2].default_value = (0.78, 0.80, 0.84, 1)
L(bands.outputs[0], tr.inputs[1])
dif = N("ShaderNodeBsdfDiffuse"); L(tr.outputs[0], dif.inputs["Color"])
# haze: the sky radiance along the view direction, more toward the horizon
ld_ = N("ShaderNodeNewGeometry"); neg = N("ShaderNodeVectorMath"); neg.operation = 'SCALE'; neg.inputs["Scale"].default_value = -1.0
L(ld_.outputs["Incoming"], neg.inputs[0])
sky2 = N("ShaderNodeTexSky"); sky2.name = "BAY_PlanetSky"; sky2.sky_type = 'MULTIPLE_SCATTERING'; sky2.sun_disc = False
sky2.altitude = 40.0; sky2.aerosol_density = 1.6; L(neg.outputs[0], sky2.inputs[0])
em = N("ShaderNodeEmission"); L(sky2.outputs[0], em.inputs[0]); em.inputs["Strength"].default_value = 0.06
add = N("ShaderNodeAddShader"); haze = N("ShaderNodeMixShader"); haze.inputs[0].default_value = 0.0
L(dif.outputs[0], add.inputs[0]); L(em.outputs[0], add.inputs[1])
mo = N("ShaderNodeOutputMaterial"); L(add.outputs[0], mo.inputs[0])
planet.data.materials.clear(); planet.data.materials.append(m)
planet.visible_shadow = False                     # it must not shade the landscape (40 km away, it is below the sun's path)

# ring material: radial bands with gaps, translucent, lit by the sun (diffuse) + forward scatter glow, + sky haze
mr = bpy.data.materials.get("BAY_RingMat") or bpy.data.materials.new("BAY_RingMat"); mr.use_nodes = True
t = mr.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new
tc = N("ShaderNodeTexCoord"); ln = N("ShaderNodeVectorMath"); ln.operation = 'LENGTH'; L(tc.outputs["Object"], ln.inputs[0])
rr = N("ShaderNodeMapRange"); rr.inputs["From Min"].default_value = r_in; rr.inputs["From Max"].default_value = r_out
L(ln.outputs["Value"], rr.inputs["Value"])
wv = N("ShaderNodeTexWave"); wv.wave_type = 'RINGS'; wv.inputs["Scale"].default_value = 0.0
nz = N("ShaderNodeTexNoise"); nz.noise_dimensions = '1D'; nz.inputs["Scale"].default_value = 14.0; nz.inputs["Detail"].default_value = 6
L(rr.outputs[0], nz.inputs["W"])
dens = N("ShaderNodeValToRGB"); L(nz.outputs["Fac"], dens.inputs[0])
dens.color_ramp.elements[0].position = 0.25; dens.color_ramp.elements[0].color = (0, 0, 0, 1)
dens.color_ramp.elements[1].position = 0.70; dens.color_ramp.elements[1].color = (1, 1, 1, 1)
edge = N("ShaderNodeValToRGB"); L(rr.outputs[0], edge.inputs[0])            # Cassini-like gap and soft edges
ee = edge.color_ramp.elements; ee[0].position = 0.0; ee[0].color = (0, 0, 0, 1); ee[1].position = 1.0; ee[1].color = (0, 0, 0, 1)
for p_, v_ in ((0.04, 0.9), (0.55, 1.0), (0.60, 0.05), (0.66, 0.9), (0.93, 0.7)):
    x_ = ee.new(p_); x_.color = (v_, v_, v_, 1)
mul = N("ShaderNodeMath"); mul.operation = 'MULTIPLY'; L(dens.outputs[0], mul.inputs[0]); L(edge.outputs[0], mul.inputs[1])
rcol = N("ShaderNodeValToRGB"); L(rr.outputs[0], rcol.inputs[0])
rcol.color_ramp.elements[0].color = (0.62, 0.55, 0.47, 1); rcol.color_ramp.elements[1].color = (0.85, 0.80, 0.72, 1)
dif = N("ShaderNodeBsdfDiffuse"); L(rcol.outputs[0], dif.inputs["Color"])
trn = N("ShaderNodeBsdfTransparent")
mix = N("ShaderNodeMixShader"); L(mul.outputs[0], mix.inputs[0]); L(trn.outputs[0], mix.inputs[1]); L(dif.outputs[0], mix.inputs[2])
mo = N("ShaderNodeOutputMaterial"); L(mix.outputs[0], mo.inputs[0])
ring.data.materials.clear(); ring.data.materials.append(mr)
ring.visible_shadow = True

exec(open(f"{R}/src/bay/tod.py").read())
az, el = set_tod(10.5)
print("sun at 10:30 az %.1f el %.1f; sunrise/sunset azimuths: %s" % (az, el, [round(sun_azel(h)[0]) for h in (6.4, 17.6)]))
bpy.ops.wm.save_mainfile()
