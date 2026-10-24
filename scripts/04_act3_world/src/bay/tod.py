"""Time of day for 彼岸湾 (exec'd by bay scripts). One solar path for every shot: latitude 35 deg, declination -8 deg.
The giant planet hangs over the waterfall headland (tidally locked moon): azimuth 85, elevation 19, 16 deg across,
40 km away; giant_azel() / place_giant() add a slow libration by story hour."""
import bpy, math
from mathutils import Vector
LAT, DEC = 35.0, -8.0
SKY_ROT = 75.0                 # the solar path is rotated against the terrain map: sunrise due south over the open sea,
                               # afternoon sun in the west/north-west on the basalt cliffs, sunset over the northern hills
PLANET_AZ, PLANET_EL, PLANET_DIAM, PLANET_DIST = 85.0, 19.0, 16.0, 40000.0   # build position, above the waterfall headland
PLANETSHINE = 0.07             # fully lit giant (16 deg, albedo ~0.5): ~1/55 of sunlight, a warm readable night


def dir_azel(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


def sun_azel(h):
    """solar azimuth (deg from north, clockwise) and elevation (deg) for local hour h"""
    phi, dl, H = math.radians(LAT), math.radians(DEC), math.radians(15.0 * (h - 12.0))
    se = math.sin(phi) * math.sin(dl) + math.cos(phi) * math.cos(dl) * math.cos(H)
    el = math.asin(max(-1, min(1, se)))
    az = math.atan2(math.sin(H), math.cos(H) * math.sin(phi) - math.tan(dl) * math.cos(phi)) + math.pi
    return (math.degrees(az) + SKY_ROT) % 360.0, math.degrees(el)


# Blender sky: sun_rotation = azimuth (0 = +Y north, 90 = +X east), checked with an equirect panorama and a cube at +X


KELVIN = [(2000, (1.0, 0.250, 0.006)), (2500, (1.0, 0.356, 0.065)), (3000, (1.0, 0.456, 0.147)), (3500, (1.0, 0.552, 0.250)),
          (4000, (1.0, 0.637, 0.366)), (4500, (1.0, 0.708, 0.491)), (5000, (1.0, 0.776, 0.617)), (5500, (1.0, 0.838, 0.745)),
          (6000, (1.0, 0.896, 0.863))]                             # blackbody in linear Rec.709 (D65 white)


def kelvin_rgb(t):
    t = max(2000.0, min(6000.0, t))
    for (t0, c0), (t1, c1) in zip(KELVIN, KELVIN[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0); return tuple(a + (b - a) * f for a, b in zip(c0, c1))
    return KELVIN[-1][1]


def sun_rgb(el):
    """colour temperature of direct sunlight by elevation (more air, more red): 2400 K at 0, 3500 K at 5, 4300 K at 10,
    5000 K at 20, 5600 K from 40 deg"""
    pts = [(-2, 2200), (0, 2400), (2, 2900), (5, 3500), (10, 4300), (20, 5000), (40, 5600)]
    if el <= pts[0][0]:
        return kelvin_rgb(pts[0][1])
    for (e0, t0), (e1, t1) in zip(pts, pts[1:]):
        if el <= e1:
            return kelvin_rgb(t0 + (t1 - t0) * (el - e0) / (e1 - e0))
    return kelvin_rgb(5600)


def giant_azel(h):
    """where the giant hangs at story hour h. Our moon is not perfectly locked (eccentric, tilted orbit): the giant
    librates. By day it sits over the waterfall headland (85, 19), where the day shots are composed; through the night
    it swings up and north to (67, 32), clear of the treeline."""
    w = max(0.0, math.cos(2 * math.pi * (h % 24.0) / 24.0))
    return 85.0 - 18.0 * w, 19.0 + 13.0 * w


_GIANT0 = {}


def place_giant(az, el):
    """turn the giant system (planet, rings, moons) about the origin from its build position (85, 19) to (az, el) and
    update PLANET_AZ / PLANET_EL (planetshine, phase, look='planet', camera aims all read them)"""
    global PLANET_AZ, PLANET_EL
    objs = [o for o in (bpy.data.objects.get(n) for n in ("BAY_Planet", "BAY_Ring", "BAY_Ring2", "BAY_MoonA", "BAY_MoonB")) if o is not None]
    names = {o.name for o in objs}
    if not _GIANT0:
        for o in objs:
            _GIANT0[o.name] = o.matrix_world.copy()
    q = dir_azel(85.0, 19.0).rotation_difference(dir_azel(az, el)).to_matrix().to_4x4()
    for o in objs:
        if o.parent is not None and o.parent.name in names:
            continue                                                     # children ride along
        o.matrix_world = q @ _GIANT0[o.name]
    PLANET_AZ, PLANET_EL = float(az), float(el)
    return PLANET_AZ, PLANET_EL


def set_sky_clock(h, frame=None, day=0):
    """the giant spins (10 h day: bands and the superstorm cross the disc), the inner moons orbit it in the ring plane
    (we orbit at ~7.1 giant radii, tidally locked, so our day = our orbit; Kepler: 5 R -> 14.2 h, 3 R -> 6.6 h); they
    transit in front of the giant and pass behind it. h = story hour of the day, day = story day number."""
    t = day * 24.0 + h
    pm = bpy.data.materials.get("BAY_PlanetMat")
    if pm and "BAY_PlanetSpin" in pm.node_tree.nodes:
        sp = pm.node_tree.nodes["BAY_PlanetSpin"].inputs["Rotation"]
        sp.default_value = (0.0, 0.0, 2 * math.pi * ((t / 10.0) % 1.0))
        if frame is not None:
            sp.keyframe_insert("default_value", frame=frame)
    ring = bpy.data.objects.get("BAY_Ring"); planet = bpy.data.objects.get("BAY_Planet")
    if ring is None or planet is None:
        return
    pr = max(planet.dimensions) / 2; c = planet.matrix_world.translation
    u = ring.matrix_world.col[0].xyz.normalized(); v = ring.matrix_world.col[1].xyz.normalized()
    for name, k, period, ph0 in (("BAY_MoonA", 5.0, 14.2, 0.31), ("BAY_MoonB", 3.0, 6.6, 0.77)):
        o = bpy.data.objects.get(name)
        if o is None:
            continue
        th = 2 * math.pi * (ph0 + t / period)
        o.location = c + (u * math.cos(th) + v * math.sin(th)) * (k * pr)
        o.rotation_euler = (0.0, 0.0, -th)                           # tidally locked too: the same face to the giant
        if frame is not None:
            o.keyframe_insert("location", frame=frame); o.keyframe_insert("rotation_euler", frame=frame)


def set_pond_stage(stage, frame=None):
    """0 = natural seep pool (arrival), 1 = dug and dammed, 2 = the full lotus pond years later (b20_staging)"""
    bed = bpy.data.objects.get("BAY_PondBed"); water = bpy.data.objects.get("BAY_PondWater")
    if bed is None:
        return
    md = bed.modifiers["stage"]; sk = getattr(md.properties.inputs, bed["stage_socket"]); sk.value = float(stage)
    rw = list(water["stage_radii"]); i = min(int(stage), 1); f = stage - i
    r = rw[i] + (rw[min(i + 1, 2)] - rw[i]) * f
    water.scale = (r, r, 1.0)
    bed.update_tag(); water.update_tag(); bpy.context.view_layer.update()   # Blender 5.2: a properties.inputs write alone does not re-evaluate the bed
    if frame is not None:
        bed.keyframe_insert(data_path=sk.path_from_id("value"), frame=frame); water.keyframe_insert("scale", frame=frame)


LOTUS_DAYS = [(5, "BAY_Lotus_d005"), (12, "BAY_Lotus_d012"), (23, "BAY_Lotus_d023"), (40, "BAY_Lotus_d040"),
              (315, "BAY_Lotus_d318"), (400, "BAY_Lotus_y3")]


def set_lotus_day(day):
    """show the lotus population for a story day (b21_lotus_pond.py); none before day 5"""
    show = None
    for d0, cn in LOTUS_DAYS:
        if day >= d0:
            show = cn
    for _, cn in LOTUS_DAYS:
        c = bpy.data.collections.get(cn)
        if c is not None:
            c.hide_render = cn != show; c.hide_viewport = cn != show
    return show


def set_tod(h, frame=None, exposure_bias=0.0):
    sc = bpy.data.scenes["BAY"]; sun = bpy.data.objects["BAY_Sun"]
    az, el = sun_azel(h); d = dir_azel(az, el)
    nodes = [sc.world.node_tree.nodes["BAY_Sky"]]
    for pm in bpy.data.materials:                                    # the sky in front of the giant, rings and moons
        if pm.node_tree and "BAY_PlanetSky" in pm.node_tree.nodes:
            nodes.append(pm.node_tree.nodes["BAY_PlanetSky"])
    for node in nodes:
        node.sun_elevation = math.radians(el); node.sun_rotation = math.radians(az % 360.0)
    sun.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    day = max(0.0, min(1.0, (el + 2.0) / 8.0))
    am = 1.0 / max(math.sin(math.radians(max(el, 0.0))) + 0.15 * (max(el, 0.0) + 3.885) ** -1.253, 0.03)   # Kasten air mass
    ext = math.exp(-0.12 * (min(am, 38.0) - 1.0))                    # clear-air extinction: ~0.3 at 5 deg, ~0.8 at 20 deg
    sun.data.energy = 4.0 * day * ext
    sp = bpy.data.objects.get("BAY_SunPlanet")                       # lights only the planet + rings (light linking)
    if sp:
        sp.rotation_euler = sun.rotation_euler.copy()
    pdir = dir_azel(PLANET_AZ, PLANET_EL); phase = 0.5 * (1.0 - pdir.dot(d))   # 1 = full planet (sun behind us)
    ps = bpy.data.objects.get("BAY_Planetshine")
    if ps:
        ps.rotation_euler = (-pdir).to_track_quat('-Z', 'Y').to_euler()
        ps.data.energy = PLANETSHINE * phase * (1.0 - day) + 0.0
    if frame is not None and ps:
        ps.data.keyframe_insert("energy", frame=frame)
    sun.data.color = sun_rgb(el)                                     # blackbody: ~2400 K at the horizon .. 5600 K high
    ev = 0.0 if el > 10 else (0.10 * (10 - el) if el > -6 else 1.6 + 0.9 * min(1.0, (-6 - el) / 12.0))
    # low-sun compensation: ~3 EV just above the horizon, faded in over the first 3 deg of elevation (a hard step at
    # el = 0 makes every time-lapse through sunrise / sunset flash) and faded out between 10 and 20 deg
    ev += 0.6 * max(0.0, -math.log2(max(ext, 1e-3))) * min(1.0, max(0.0, el / 3.0)) ** 2 * min(1.0, max(0.0, (20 - el) / 10))
    tw = min(1.0, max(0.0, (5.0 - el) / 5.0)) * (1.0 if el > -6 else max(0.3, 1.0 - (-6.0 - el) / 12.0))
    ev += 1.32 * tw                                                      # sky at 0.04 (b02_sky): twilight +1.32 EV, night stays dark
    sc.view_settings.exposure = ev + exposure_bias
    sc["bay_night"] = max(0.0, min(1.0, (2.0 - el) / 10.0))           # bioluminescence switch (b12, b18): 0 day .. 1 night
    set_sky_clock(h, frame)
    if frame is not None:
        for node in nodes:
            node.keyframe_insert("sun_elevation", frame=frame); node.keyframe_insert("sun_rotation", frame=frame)
        sun.keyframe_insert("rotation_euler", frame=frame); sun.data.keyframe_insert("energy", frame=frame)
        sun.data.keyframe_insert("color", frame=frame); sc.view_settings.keyframe_insert("exposure", frame=frame)
        sc.keyframe_insert('["bay_night"]', frame=frame)
    return az, el
