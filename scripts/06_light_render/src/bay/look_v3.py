"""Act 3 look: bright days, a low golden sun, nights designed brighter than a physical night; light and colour are chosen
for the picture, not for physical accuracy. exec'd by b40 after tod.py and stage_lib (uses sc, terr, dir_azel, sun_azel,
kelvin_rgb, PLANET_AZ / PLANET_EL). One mode per shot (LOOK3):
  warm      a bright warm morning / late-afternoon sun (~4000 K)
  day       a high sun placed for the picture: rel = angle from the camera's view direction to the sun (0 = into the lens,
            backlight; 180 = from behind the camera), side = +1 clockwise / -1; a stronger sky fill (bright shadows)
  gold      a low golden sun (el 3-9 deg, ~3500 K): rim light, glowing mist, warm against the blue sky fill
  dawn      the sun on the horizon, pink sky (G2)
  overcast  the storm block's soft sun (b40 ovc), a doubled sky fill
  night     the giant's light x4 and a deep blue night sky / ambient (day for night) under the stars and the aurora
  lapse     time-lapses (C3, E1, G1): the clock's sun, a day boost, the same night light, smooth in the sun elevation
Still shots: the sun is moved off the clock to (cam azimuth + side * rel, el); if the subject is in a shadow (terrain, trees,
ships) the nearest lit direction is taken. Exposure: measured once per shot (25 % / 8 spp probes of its first rendered
frame, display-referred mean luma, secant steps to the mode's target), stored in work/bay/look3/expo.json under the look's
key, so a resumed or re-queued render reuses it. Everything is absolute and only written when it changes (a light or world
write makes Cycles re-sync)."""
import json as _lk3_json, math as _lk3_math, os as _lk3_os, struct as _lk3_struct, hashlib as _lk3_hash
from mathutils import Vector as _lk3_V          # unique names: b40's stick code assigns _o3 = Vector(...) in the same namespace

LOOK3_VERSION = "v3f"
SKYCAM3 = 0.70                                                           # night: the camera sees the sky darker by this x bay_night
AUR3 = 1.8                                                               # night: aurora x this (more washes the curtains out, E4c)
#   SKYCAM3: a bright twilight sky reads as evening, not night; light rays still get the full sky and light the scene
# NIGHT, from the night-lighting references (day for night; CG night lighting): night is CONTRAST, not darkness:
# one clear key (the moon = the giant), weak fill, shadows filled with deep blue instead of black; the SKY stays dark (a
# bright sky is what gives a fake night away); a moon RIM from behind draws the silhouettes; warm / glowing practicals
# (lotus, spores, airlock lamps, aurora) carry the colour; 1-2 stops under the day, highlights kept.
MOON_COL3 = (0.80, 0.88, 1.0)                                            # the giant's light read as moonlight (cool white)
NRIM3 = dict(rel=25.0, el=25.0, disp=4.5, col=(0.66, 0.80, 1.0), angle=3.0)   # cool moon rim on the characters, on-screen strength
#   (disp 9 draws a white band down his back, C1)
LOOK3_VIEW = "AgX - Punchy"                                              # stronger contrast and saturation for the whole act
MIST3 = dict(day=0.10, warm=0.12, overcast=None, gold=None, dawn=None, night=None, lapse=None)   # cap on the shot's mist (None: as set)
RIM3 = dict(rel=25.0, el=16.0, k=1.6, kelvin=3100, angle=2.0)          # golden rim on the characters only (light linking)
CFILL3 = dict(el=8.0, k=0.22, kelvin=3900, angle=8.0)                   # soft warm fill on the characters from the camera side
EV_REF3 = 1.5                                                            # the exposure the rim / fill strengths are meant for
P98MAX3 = 0.90                                                           # highlight guard of the exposure probes (display luma)
MODES3 = dict(                                                           # per mode: target = mean display luma for the
    day=dict(target=0.42, sun=5.0, kelvin=5400, fill=1.8, angle=0.6),   # exposure, sun strength, kelvin, fill = x sky light, angle = sun disc (deg)
    warm=dict(target=0.42, sun=5.0, kelvin=4000, fill=1.4, angle=0.8),  # bright warm morning / late-afternoon sun, el 15-20
    gold=dict(target=0.40, sun=5.0, kelvin=3400, fill=1.3, angle=1.2),
    dawn=dict(target=0.33, sun=3.5, kelvin=2900, fill=1.8, angle=1.2),
    overcast=dict(target=0.34, fill=2.0),
    night=dict(target=0.115, planet=0.30, amb=0.16),                    # night must read as night
    lapse=dict(day_sun=1.25, fill=1.6, planet=0.30, amb=0.16, ev_day=0.35, ev_night=-0.45),  # nights: the same light as night
)
NIGHT_COL3 = (0.07, 0.15, 0.42)                                          # the night sky / ambient (linear)
LOOK3 = dict(                                                            # per-shot look (shots not listed: lapse / overcast / night / day, see look3_spec)
    A4=dict(mode="gold", rel=130, side=-1, el=8, sun_through=True),     # morning arrival, low golden sun behind-left
    #   (226.6/8), steady over the pan (f25/97/150 mean .45/.40/.38)
    B1=dict(mode="gold", rel=125, el=8),                                 # golden side light (85.5/8, unblocked without
    #   sun_through too: identical light; sun_through costs ~4 min a frame (A4), so it is off where it changes nothing)
    B2=dict(mode="gold", rel=105, el=8),                                 # sun at 235/8 (golden, trunks lit)
    B3=dict(mode="gold", rel=70, el=10, mist=0.1, sun_through=True),     # less mist (a low sun lights it white)
    B4=dict(mode="gold", rel=115, el=8, target=0.33, p98max=0.80, sun_through=True),   # lower target and highlight guard: at the defaults
    #   his body reads cream-white instead of yellow; golden like B1-B3
    B7=dict(mode="gold", rel=10, el=45, fall_gain=3.0, fall_kelvin=3000, target=0.38),   # a low sun never reaches the gorge
    #   floor (the walls block every direction below ~25 deg): the sun high behind the falls, the gorge backlight x3 and golden
    B8=dict(mode="gold", rel=30, el=45, fall_gain=3.0, fall_kelvin=3000, target=0.38),   # in the gorge too; sun behind him
    B10=dict(mode="gold", rel=50, el=5),
    C1=dict(mode="night"),                                               # blue hour by the clock (17.85), the first glow: lit as night
    C3=dict(mode="lapse"),
    D1=dict(mode="gold", rel=30, el=7),
    D4=dict(mode="overcast"),
    D5=dict(mode="overcast"),
    D8=dict(mode="night"),                                               # dusk on the step (18.2): night, not gold
    E1=dict(mode="lapse"),
    E2=dict(mode="gold", rel=20, el=6),
    E4=dict(mode="night"), E4c=dict(mode="night"), F2=dict(mode="night"),
    E5=dict(mode="night", planet=0.12), E6=dict(mode="night", planet=0.12),   # a stronger moon greys the hull (E6); the aurora is the key
    G1=dict(mode="lapse"),
    G2=dict(mode="dawn", rel=60, el=1.5),
    G4=dict(mode="gold", rel=40, el=6),
    G5=dict(mode="gold", rel=70, side=1, el=8, sun_through=True),        # side light (sun 43.5/15), modelled hull + Grandpa
    G7=dict(mode="gold", rel=40, el=7, sun_through=True),               # low sun (267.7/7): the grass glows
    G8=dict(mode="gold", rel=90, el=8, sun_through=True),               # low sun (192.4/10)
    G9=dict(mode="gold", rel=30, el=8),
    G10=dict(mode="gold", rel=110, side=1, el=7, sun_through=True),     # sun at 221.5/9: the valley gold, the giant
    #   vivid (at rel 20 the sun sits beside the giant and washes it out)
)
EXPO3 = _lk3_os.environ.get("EXPO3", f"{R}/work/bay/look3/expo.json")
LAPSE3 = f"{R}/work/bay/look3/lapse_curve.json"                         # time-lapses: measured exposure offset per story hour (a smooth
#   curve through dense 25 % probes, like a time-lapse photographer's exposure ramp): one ev_day / ev_night pair
#   cannot follow the pond going in and out of the ridge's shadow (it needs offsets of 1.7 .. 4.6 EV in daylight)
EXPO_LOCK3 = _lk3_os.environ.get("EXPO_LOCK") == "1"                        # final queue: once a shot has an exposure it keeps it (a
#   resumed / retried shot must not re-probe on another frame and jump); delete the shot's entry to re-measure
L3S = {}                                                                 # this shot's state


def _w3(owner, attr, val, tol=1e-6):
    """write only when the value changes (RNA writes tag a re-sync even when equal)"""
    cur = getattr(owner, attr)
    try:
        same = all(abs(a - b) <= tol for a, b in zip(cur, val)) if hasattr(cur, "__len__") else abs(cur - val) <= tol
    except TypeError:
        same = cur == val
    if not same:
        setattr(owner, attr, val)


def look3_spec(s):
    sp = dict(LOOK3.get(s["id"]) or {})
    if not sp:
        sp["mode"] = "lapse" if (s.get("tod2") and s.get("tod2") != s.get("tod")) else ("overcast" if s.get("overcast") else
                                                                                          ("night" if sun_azel(s["tod"])[1] < -4 else "day"))
    if o3_patch := _lk3_os.environ.get("LOOK3_PATCH"):                       # lookdev: "{'G1': {...}}" merged per shot
        import ast as _ast3
        sp.update(_ast3.literal_eval(o3_patch).get(s["id"], {}))
    return sp


def _world3():
    """night ambient: Background(NIGHT_COL3, bay_night * amb) added to the world output (runtime only, never saved)"""
    nt = sc.world.node_tree; N = nt.nodes
    if "L3_AmbBG" in N:
        return N["L3_AmbMul"]
    out = next(n for n in N if n.bl_idname == "ShaderNodeOutputWorld" and n.is_active_output)
    src = out.inputs["Surface"].links[0].from_socket
    at = N.new("ShaderNodeAttribute"); at.name = "L3_AmbNight"; at.attribute_type = 'VIEW_LAYER'; at.attribute_name = "bay_night"
    mu = N.new("ShaderNodeMath"); mu.name = "L3_AmbMul"; mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 0.0
    nt.links.new(at.outputs["Fac"], mu.inputs[0])
    lp = N.new("ShaderNodeLightPath"); lp.name = "L3_AmbLP"
    cm = N.new("ShaderNodeMath"); cm.name = "L3_AmbCam"; cm.operation = 'MULTIPLY_ADD'      # 1 - 0.78 * is_camera_ray
    nt.links.new(lp.outputs["Is Camera Ray"], cm.inputs[0]); cm.inputs[1].default_value = -0.78; cm.inputs[2].default_value = 1.0
    m2 = N.new("ShaderNodeMath"); m2.name = "L3_AmbMul2"; m2.operation = 'MULTIPLY'
    nt.links.new(mu.outputs[0], m2.inputs[0]); nt.links.new(cm.outputs[0], m2.inputs[1])
    bg = N.new("ShaderNodeBackground"); bg.name = "L3_AmbBG"; bg.inputs["Color"].default_value = NIGHT_COL3 + (1.0,)
    nt.links.new(m2.outputs[0], bg.inputs["Strength"])
    ad = N.new("ShaderNodeAddShader"); ad.name = "L3_AmbAdd"
    nt.links.new(src, ad.inputs[0]); nt.links.new(bg.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs["Surface"])
    # the sky as the camera sees it at night: base x (1 - SKYCAM3 x is_camera_ray x bay_night); light rays get the full sky
    sb = N.new("ShaderNodeValue"); sb.name = "L3_SkyBase"; sb.outputs[0].default_value = N["BAY_SkyBG"].inputs["Strength"].default_value
    cn = N.new("ShaderNodeMath"); cn.name = "L3_SkyCamN"; cn.operation = 'MULTIPLY'
    nt.links.new(lp.outputs["Is Camera Ray"], cn.inputs[0]); nt.links.new(at.outputs["Fac"], cn.inputs[1])
    ck = N.new("ShaderNodeMath"); ck.name = "L3_SkyCamK"; ck.operation = 'MULTIPLY_ADD'; ck.inputs[1].default_value = -SKYCAM3; ck.inputs[2].default_value = 1.0
    nt.links.new(cn.outputs[0], ck.inputs[0])
    st = N.new("ShaderNodeMath"); st.name = "L3_SkyStr"; st.operation = 'MULTIPLY'
    nt.links.new(sb.outputs[0], st.inputs[0]); nt.links.new(ck.outputs[0], st.inputs[1])
    return mu


def _skycam3(on):
    """link / unlink the night sky darkening into BAY_SkyBG's strength (unlinked for day shots: b40's storm block writes the socket)"""
    nt = sc.world.node_tree; N = nt.nodes; sock = N["BAY_SkyBG"].inputs["Strength"]
    linked = sock.is_linked and sock.links[0].from_node.name == "L3_SkyStr"
    if on and not linked:
        N["L3_SkyBase"].outputs[0].default_value = sock.default_value; nt.links.new(N["L3_SkyStr"].outputs[0], sock)
    elif not on and linked:
        v = N["L3_SkyBase"].outputs[0].default_value; nt.links.remove(sock.links[0]); sock.default_value = v


def _dust3():
    """wind dust that can only ADD light (tan translucent grains are darker than bright water / sky and read as black
    specks, B4): fully transparent plus a warm diffuse / translucent sheen that only shows where the sun catches a grain"""
    g = bpy.data.objects.get("BAY_DustGrain")
    if g is None or g.data is None:
        return
    m = bpy.data.materials.get("BAY_DustMat3")
    if m is None:
        m = bpy.data.materials.new("BAY_DustMat3"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
        c = (0.95, 0.80, 0.56); k = 0.45
        tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1, 1, 1, 1)
        df = N.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = tuple(v * k for v in c) + (1,)
        tl = N.new("ShaderNodeBsdfTranslucent"); tl.inputs["Color"].default_value = tuple(v * k for v in c) + (1,)
        mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.6; L(df.outputs[0], mx.inputs[1]); L(tl.outputs[0], mx.inputs[2])
        ad = N.new("ShaderNodeAddShader"); L(tr.outputs[0], ad.inputs[0]); L(mx.outputs[0], ad.inputs[1])
        L(ad.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])
    if len(g.data.materials) == 0:
        g.data.materials.append(m)
    elif g.data.materials[0] != m:
        g.data.materials[0] = m
    for sl in g.material_slots:
        if sl.link == 'OBJECT' and sl.material != m:
            sl.material = m


def _rain3():
    """rain streaks that can only ADD light (in a glossy / transparent MIX a streak whose reflection is darker than the sky
    behind it darkens it): fully transparent + the glossy sheen + the faint glow"""
    g = bpy.data.objects.get("BAY_RainStreak")
    if g is None or g.data is None:
        return
    m = bpy.data.materials.get("BAY_RainLiteMat3")
    if m is None:
        m = bpy.data.materials.new("BAY_RainLiteMat3"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
        tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1, 1, 1, 1)
        gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.15; gl.inputs["Color"].default_value = (0.34, 0.36, 0.40, 1)
        em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.8, 0.88, 1.0, 1); em.inputs["Strength"].default_value = 0.05
        a1 = N.new("ShaderNodeAddShader"); L(tr.outputs[0], a1.inputs[0]); L(gl.outputs[0], a1.inputs[1])
        a2 = N.new("ShaderNodeAddShader"); L(a1.outputs[0], a2.inputs[0]); L(em.outputs[0], a2.inputs[1])
        L(a2.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])
    if len(g.data.materials) == 0:
        g.data.materials.append(m)
    elif g.data.materials[0] != m:
        g.data.materials[0] = m


def _charlight3(name, az, el, energy, kelvin, angle, chars):
    """a SUN lamp that lights (and is shadowed by) only the characters in `chars` (collections NAIWA / GRANDPA)"""
    o = bpy.data.objects.get(name)
    if o is None:
        o = bpy.data.objects.new(name, bpy.data.lights.new(name, 'SUN')); sc.collection.objects.link(o)
        o.visible_camera = False
    rc = bpy.data.collections.get(name + "_Recv") or bpy.data.collections.new(name + "_Recv")
    want = [c for c in chars if bpy.data.collections.get(c) is not None]
    for ch in list(rc.children):
        if ch.name not in want:
            rc.children.unlink(ch)
    for c in want:
        if c not in [x.name for x in rc.children]:
            rc.children.link(bpy.data.collections[c])
    if o.light_linking.receiver_collection != rc:
        o.light_linking.receiver_collection = rc
    if o.light_linking.blocker_collection != rc:
        o.light_linking.blocker_collection = rc
    on = bool(want) and energy > 0
    _w3(o, "hide_render", not on)
    if on:
        d = dir_azel(az, el); _w3(o, "rotation_euler", tuple((-d).to_track_quat('-Z', 'Y').to_euler()))
        _w3(o.data, "energy", float(energy)); _w3(o.data, "color", tuple(kelvin) if hasattr(kelvin, "__len__") else tuple(kelvin_rgb(kelvin)))
        _w3(o.data, "angle", _lk3_math.radians(angle))
    return on


def _additive3(obj_name, mat_name, build):
    """give a particle source object a material that can only ADD light (a mote 1 m from the lens reads as a dark dot, B7)"""
    g = bpy.data.objects.get(obj_name)
    if g is None or g.data is None:
        return
    m = bpy.data.materials.get(mat_name)
    if m is None:
        m = bpy.data.materials.new(mat_name); build(m)
    if len(g.data.materials) == 0:
        g.data.materials.append(m)
    for i in range(len(g.data.materials)):
        if g.data.materials[i] != m:
            g.data.materials[i] = m
    for sl in g.material_slots:
        if sl.link == 'OBJECT' and sl.material != m:
            sl.material = m


def _mote_mat(m):                                                        # airborne motes: glint in backlight, invisible otherwise
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1, 1, 1, 1)
    tl = N.new("ShaderNodeBsdfTranslucent"); tl.inputs["Color"].default_value = (0.50, 0.48, 0.44, 1)
    ad = N.new("ShaderNodeAddShader"); L(tr.outputs[0], ad.inputs[0]); L(tl.outputs[0], ad.inputs[1]); L(ad.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])


def _drop_mat(m):                                                        # spray drops: a highlight, no dark refraction
    nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1, 1, 1, 1)
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.06; gl.inputs["Color"].default_value = (0.30, 0.32, 0.34, 1)
    ad = N.new("ShaderNodeAddShader"); L(tr.outputs[0], ad.inputs[0]); L(gl.outputs[0], ad.inputs[1]); L(ad.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])


def _sprite_fix3():
    """woodsprite seeds: keep their night glow (the original emission chain), replace the white Principled body by a faint
    translucent sheen added on a fully transparent surface"""
    m = bpy.data.materials.get("BAY_SpriteMat")
    if m is None or m.get("additive3"):
        return
    nt = m.node_tree; N, L = nt.nodes, nt.links.new
    pb = next((n for n in N if n.bl_idname == "ShaderNodeBsdfPrincipled"), None); ad = next((n for n in N if n.bl_idname == "ShaderNodeAddShader"), None)
    if pb is None or ad is None:
        return
    slot = next(i for i in ad.inputs if i.is_linked and i.links[0].from_node == pb)
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1, 1, 1, 1)
    tl = N.new("ShaderNodeBsdfTranslucent"); tl.inputs["Color"].default_value = (0.28, 0.30, 0.32, 1)
    a2 = N.new("ShaderNodeAddShader"); L(tr.outputs[0], a2.inputs[0]); L(tl.outputs[0], a2.inputs[1])
    nt.links.remove(slot.links[0]); L(a2.outputs[0], slot); m["additive3"] = True


def _particles3():
    _dust3(); _rain3(); _sprite_fix3()
    _additive3("BAY_MoteSpeck", "BAY_MoteMat3", _mote_mat)
    _additive3("BAY_DW_Drop", "BAY_DW_DropMat3", _drop_mat)


def _blocked3(pt, az, el, through=()):
    d = dir_azel(az, el); o = pt + _lk3_V((0.0, 0.0, 0.8)) + d * 1.0; dg = bpy.context.evaluated_depsgraph_get()   # (above the meadow)
    for _ in range(12):
        h = sc.ray_cast(dg, o, d, distance=8000.0)
        if not h[0]:
            return None
        ob = h[4]
        if ob.hide_render or ob.type == 'VOLUME' or ob.name in through or any(k in ob.name for k in ("Mist", "Spray", "Plume", "Fog", "Downwash", "Spores", "Dust", "Rain", "Aurora", "Cloud", "Sky", "Veil", "Whitewater", "Foam")):
            o = h[1] + d * 0.02; continue
        return ob.name
    return None


SUNTHRU3 = ("BAY_Terrain", "BAY_TFar", "BAY_TContext", "BAY_TStack")     # what a shot's sun_through=True lets the sun through
#   (a ray from the ship in A4 at el 6-7 west / north-west hits BAY_TContext 2.5-4 km away)


def _sunblock3(on):
    """golden-hour light in A4 / B1-B3 / G10: the valley's mountains block every sun below ~10 deg, so at el 7-8 nothing in
    A4 is lit from any side. Spec key sun_through=True = the TERRAIN does not shadow the sun (shadow linking: the sun's
    blocker collection holds the SUNTHRU3 terrain objects EXCLUDED, so everything else (trees, ships, props, characters)
    still casts its shadow). Runtime only, reset for every shot."""
    sun = bpy.data.objects.get("BAY_Sun")
    if sun is None:
        return False
    bc = bpy.data.collections.get("L3_SunBlock")
    if not on:
        if bc is not None and sun.light_linking.blocker_collection == bc:
            sun.light_linking.blocker_collection = None
        return False
    bc = bc or bpy.data.collections.new("L3_SunBlock")
    for n in SUNTHRU3:
        o = bpy.data.objects.get(n)
        if o is not None and bc.objects.get(n) is None:
            bc.objects.link(o)
    for co in bc.collection_objects:
        if co.light_linking.link_state != 'EXCLUDE':
            co.light_linking.link_state = 'EXCLUDE'
    if sun.light_linking.blocker_collection != bc:
        sun.light_linking.blocker_collection = bc
    return True


def _caz3(p1, t1, p2, t2):
    fw = ((t1 - p1).normalized() + (t2 - p2).normalized()); fw.z = 0.0
    return _lk3_math.degrees(_lk3_math.atan2(fw.x, fw.y)) % 360.0


def look3_sun_guess(s, p1, t1, p2, t2):
    """the wanted sun direction (no shadow search) for b40's cloud culling, or None"""
    sp = look3_spec(s)
    if sp["mode"] not in ("day", "warm", "gold", "dawn"):
        return None
    return dir_azel((_caz3(p1, t1, p2, t2) + float(sp.get("side", 1)) * float(sp["rel"])) % 360.0, float(sp["el"]))


def look3_fill():
    """b40's storm block: the overcast sky fill factor"""
    return float(L3S["p"].get("fill", 1.0)) if L3S and L3S.get("mode") == "overcast" else 1.0


def look3_shot(s, p1, t1, p2, t2, subj):
    """per shot, before the frames: the mode, the sun direction for still shots, the night ambient, the dust material"""
    global L3S
    sp = look3_spec(s); md = sp["mode"]; base = dict(MODES3[md]); base.update({k: v for k, v in sp.items() if k in base})
    L3S = dict(id=s["id"], mode=md, p=base, sp=sp, az=None, el=None, ev=None)
    _particles3(); amb = _world3(); thru = SUNTHRU3 if _sunblock3(bool(sp.get("sun_through"))) else ()
    fb = bpy.data.objects.get("BAY_FallBacklight")                     # b40 set it from the shot (absolute) just before
    if fb is not None and s.get("fall_light") and sp.get("fall_gain"):
        fb.data.energy = float(s["fall_light"]) * float(sp["fall_gain"]); fb.data.color = tuple(kelvin_rgb(float(sp.get("fall_kelvin", 3200))))
    cap = MIST3.get(md)
    if cap is not None and float(sc.get("bay_mist", 0.3)) > cap:
        sc["bay_mist"] = float(sp.get("mist", cap))
    elif "mist" in sp:
        sc["bay_mist"] = float(sp["mist"])
    _w3(sc.view_settings, "look", sp.get("view", LOOK3_VIEW))
    _w3(amb.inputs[1], "default_value", float(base.get("amb", 0.0)))
    _skycam3(md in ("night", "lapse"))
    if md == "night" and s.get("aurora") and "aurora_gain" in globals():
        aurora_gain(float(s["aurora"]) * float(sp.get("aur", AUR3)), s.get("aurora_z", 4000.0), s.get("aurora_detail", False))
    if md in ("day", "warm", "gold", "dawn"):
        caz = _caz3(p1, t1, p2, t2)
        az0 = (caz + float(sp.get("side", 1)) * float(sp["rel"])) % 360.0; el0 = float(sp["el"])
        cands = sorted(((da, de) for da in (0, 10, -10, 20, -20, 30, -30, 45, -45, 60, -60, 90, -90) for de in (0, 2, 4, 7, 11, 16)),
                       key=lambda t: abs(t[0]) + 3.0 * t[1])
        pick = None; tried = []
        for da, de in cands:
            b = _blocked3(subj, az0 + da, el0 + de, thru)
            if b is None:
                pick = (az0 + da, el0 + de); break
            tried.append(b)
        if pick is None:
            pick = (az0, el0)
        L3S["az"], L3S["el"] = pick[0] % 360.0, pick[1]
        chars = [c for c, k in (("NAIWA", "naiwa"), ("GRANDPA", "grandpa")) if s.get(k)]
        side = float(sp.get("side", 1)); rel = float(sp["rel"])
        rim = dict(RIM3); rim.update(sp.get("rim") or {}); cf = dict(CFILL3); cf.update(sp.get("cfill") or {})
        if rel > 60 and sp.get("rim", True) is not False:              # the key is not behind them: a golden rim from behind
            L3S["rim"] = (((caz - side * rim["rel"]) % 360.0), rim["el"], rim["k"] * base.get("sun", 5.0), rim["kelvin"], rim["angle"], chars)
        else:
            L3S["rim"] = None
        if rel <= 60 and sp.get("cfill", True) is not False:           # backlit by the sun: lift their faces a little
            L3S["cfill"] = (((caz + 180.0) % 360.0), cf["el"], cf["k"] * base.get("sun", 5.0), cf["kelvin"], cf["angle"], chars)
        else:
            L3S["cfill"] = None
        print("LOOK3", s["id"], md, "camera az", round(caz, 1), "wanted sun", (round(az0, 1), el0), "-> sun", (round(L3S["az"], 1), L3S["el"]),
              "(blocked by", sorted(set(tried))[:4], ")" if tried else ")", "subject", tuple(round(v, 2) for v in subj), flush=True)
    else:
        print("LOOK3", s["id"], md, base, flush=True)
        if md in ("night", "lapse"):
            chars = [c for c, k in (("NAIWA", "naiwa"), ("GRANDPA", "grandpa")) if s.get(k)]
            caz = _caz3(p1, t1, p2, t2); nr = dict(NRIM3); nr.update(sp.get("nrim") or {})
            L3S["rim"] = ((caz - float(sp.get("side", 1)) * nr["rel"]) % 360.0, nr["el"], ("disp", nr["disp"]), nr["col"], nr["angle"], chars) if chars else None
            L3S["cfill"] = None
    if md != "lapse":
        L3S["ev"] = _expo3_get()
    return L3S


def _key3():
    return _lk3_hash.md5(_lk3_json.dumps([LOOK3_VERSION, L3S["sp"], L3S["p"], NIGHT_COL3, LOOK3_VIEW, MIST3, RIM3, CFILL3, EV_REF3, P98MAX3, MOON_COL3, NRIM3, SKYCAM3, AUR3], sort_keys=True).encode()).hexdigest()[:10]


def _expo3_get():
    try:
        d = _lk3_json.load(open(EXPO3))
    except Exception:
        return None
    e = d.get(L3S["id"])
    if e and EXPO_LOCK3:
        if e.get("key") != _key3():
            print("LOOK3 exposure LOCKED for", L3S["id"], "(stored under another look key)", flush=True)
        return e["ev"]
    return e["ev"] if e and e.get("key") == _key3() else None


def _sun3(az, el, energy, col, angle_deg):
    sun = bpy.data.objects["BAY_Sun"]; d = dir_azel(az, el); rot = (-d).to_track_quat('-Z', 'Y').to_euler()
    _w3(sun, "rotation_euler", tuple(rot)); _w3(sun.data, "energy", float(energy)); _w3(sun.data, "color", tuple(col))
    _w3(sun.data, "angle", _lk3_math.radians(angle_deg))
    sp = bpy.data.objects.get("BAY_SunPlanet")
    if sp:
        _w3(sp, "rotation_euler", tuple(rot))
    nodes = [sc.world.node_tree.nodes["BAY_Sky"]] + [m.node_tree.nodes["BAY_PlanetSky"] for m in bpy.data.materials if m.node_tree and "BAY_PlanetSky" in m.node_tree.nodes]
    for n in nodes:
        _w3(n, "sun_elevation", _lk3_math.radians(el)); _w3(n, "sun_rotation", _lk3_math.radians(az % 360.0))


def _fill3(k):
    bg = sc.world.node_tree.nodes.get("BAY_SkyBG")
    if bg is None:
        return
    if bg.inputs["Strength"].is_linked and "L3_SkyBase" in sc.world.node_tree.nodes:
        _w3(sc.world.node_tree.nodes["L3_SkyBase"].outputs[0], "default_value", float(k))
    else:
        _w3(bg.inputs["Strength"], "default_value", float(k))


_LC3 = {}


def _lapse_curve3(sid):
    if _lk3_os.environ.get("LAPSE_CURVE") == "0":                            # calibration runs measure without the ramp
        return None
    if sid not in _LC3:
        try:
            d = _lk3_json.load(open(LAPSE3)).get(sid)
            _LC3[sid] = (d["h"], d["off"]) if d and d.get("key") == _lapse_key3() else None
            if d and _LC3[sid] is None:
                print("LOOK3 lapse curve for", sid, "is stale (look changed): falling back to ev_day / ev_night", flush=True)
        except Exception:
            _LC3[sid] = None
    return _LC3[sid]


def _lapse_key3():
    return _lk3_hash.md5(_lk3_json.dumps([MODES3["lapse"], NIGHT_COL3, LOOK3_VIEW, SKYCAM3, MOON_COL3], sort_keys=True).encode()).hexdigest()[:10]


def _np_interp3(x, xs, ys):
    import numpy as _np3
    return _np3.interp(x, xs, ys)


def _charlights3():
    """rim / character fill: their energy follows the shot's exposure (at +4.8 EV in the gorge, B8, a sun-strength rim burns
    white), i.e. the same on-screen strength as in a sunlit shot exposed at EV_REF3"""
    k = 2.0 ** (-(float(L3S["ev"]) - EV_REF3)) if L3S.get("ev") is not None else 1.0
    evn = float(L3S["ev"]) if L3S.get("ev") is not None else float(sc.view_settings.exposure)
    for nm, key in (("L3_Rim", "rim"), ("L3_CharFill", "cfill")):
        v = L3S.get(key)
        if v:
            az, el, en, kel, ang, chars = v
            en = en[1] * 2.0 ** (-evn) if isinstance(en, tuple) else en * min(k, 1.5)   # ("disp", x): x on screen whatever the exposure
            if L3S["mode"] == "lapse":                                   # the moon rim only as the night comes (C3)
                en *= float(sc.get("bay_night", 0.0))
            _charlight3(nm, az, el, en, kel, ang, chars)
        elif bpy.data.objects.get(nm) is not None:
            _w3(bpy.data.objects[nm], "hide_render", True)


def look3_frame(s, h, ovc):
    """per frame, after set_tod and the storm block: absolute"""
    if not L3S or L3S.get("id") != s["id"]:
        return
    md, p = L3S["mode"], L3S["p"]
    ps = bpy.data.objects.get("BAY_Planetshine")
    sky = sc.world.node_tree.nodes["BAY_Sky"]
    air, aer = (1.35, 1.8) if md in ("gold", "dawn") else (1.0, 1.0)  # richer sunset / sunrise colours in the sky
    _w3(sky, "air_density", float(L3S["sp"].get("air", air))); _w3(sky, "aerosol_density", float(L3S["sp"].get("aerosol", aer)))
    _charlights3()
    if md in ("day", "warm", "gold", "dawn"):
        _sun3(L3S["az"], L3S["el"], p["sun"], kelvin_rgb(p["kelvin"]), p["angle"]); _fill3(0.04 * p["fill"])
        nv = min(float(sc.get("bay_night", 0.0)), float(L3S["sp"].get("night", 0.0)))   # no stars / glow in the sun unless asked
        if abs(float(sc.get("bay_night", 0.0)) - nv) > 1e-6:
            sc["bay_night"] = nv
        if ps:
            _w3(ps.data, "energy", 0.0)
    elif md == "overcast":
        pass                                                             # the fill: b40's storm block (one write, not two)
    elif md == "night":
        az, el = sun_azel(h); day = max(0.0, min(1.0, (el + 2.0) / 8.0))
        if ps:
            _w3(ps.data, "energy", float(p["planet"]) * (1.0 - day)); _w3(ps.data, "color", MOON_COL3)
    elif md == "lapse":
        az, el = sun_azel(h); day = max(0.0, min(1.0, (el + 2.0) / 8.0))
        am = 1.0 / max(_lk3_math.sin(_lk3_math.radians(max(el, 0.0))) + 0.15 * (max(el, 0.0) + 3.885) ** -1.253, 0.03)
        ext = _lk3_math.exp(-0.12 * (min(am, 38.0) - 1.0))
        _w3(bpy.data.objects["BAY_Sun"].data, "energy", 4.0 * day * ext * p["day_sun"]); _fill3(0.04 * p["fill"])
        if ps:
            pdir = dir_azel(PLANET_AZ, PLANET_EL); phase = 0.5 * (1.0 - pdir.dot(dir_azel(az, el)))
            _w3(ps.data, "energy", float(p["planet"]) * max(phase, 0.35) * (1.0 - day)); _w3(ps.data, "color", MOON_COL3)
        ev = 0.0 if el > 10 else (0.10 * (10 - el) if el > -6 else 1.6 + 0.9 * min(1.0, (-6 - el) / 12.0))   # set_tod's curve
        ev += 0.6 * max(0.0, -_lk3_math.log2(max(ext, 1e-3))) * min(1.0, max(0.0, el / 3.0)) ** 2 * min(1.0, max(0.0, (20 - el) / 10))
        tw = min(1.0, max(0.0, (5.0 - el) / 5.0)) * (1.0 if el > -6 else max(0.3, 1.0 - (-6.0 - el) / 12.0)); ev += 1.32 * tw
        nt = float(sc.get("bay_night", 0.0)); cv = _lapse_curve3(s["id"])
        if cv:                                                           # the measured ramp (story hour -> offset)
            off = float(_np_interp3(h, cv[0], cv[1]))
        else:
            off = p["ev_day"] * (1.0 - nt) + p["ev_night"] * nt
        _w3(sc.view_settings, "exposure", ev + float(s.get("ev", 0.0) or 0.0) + off)
        _charlights3()                                                   # after this frame's exposure
        return
    if L3S.get("ev") is not None:
        _w3(sc.view_settings, "exposure", float(L3S["ev"]))


def _probe3():
    r = sc.render; keep = (r.resolution_percentage, sc.cycles.samples, sc.cycles.use_adaptive_sampling, r.filepath, r.image_settings.file_format,
                           r.image_settings.color_mode, r.image_settings.color_depth, r.image_settings.compression)
    tmp = f"{R}/work/bay/look3/_probe_{_lk3_os.getpid()}.bmp"
    try:
        r.resolution_percentage = 25; sc.cycles.samples = 8; sc.cycles.use_adaptive_sampling = False
        r.image_settings.file_format = 'BMP'; r.image_settings.color_mode = 'RGB'; r.filepath = tmp
        bpy.ops.render.render(write_still=True)
    finally:
        (r.resolution_percentage, sc.cycles.samples, sc.cycles.use_adaptive_sampling, r.filepath) = keep[:4]
        r.image_settings.file_format = keep[4]; r.image_settings.color_mode = keep[5]; r.image_settings.color_depth = keep[6]
        r.image_settings.compression = keep[7]
    b = open(tmp, "rb").read(); off = _lk3_struct.unpack_from("<I", b, 10)[0]; W, H = _lk3_struct.unpack_from("<ii", b, 18); bpp = _lk3_struct.unpack_from("<H", b, 28)[0] // 8
    import numpy as _np3
    row = (W * bpp + 3) & ~3; a = _np3.frombuffer(b, _np3.uint8, count=row * abs(H), offset=off).reshape(abs(H), row)[:, :W * bpp].reshape(abs(H), W, bpp)
    a = a[..., :3].astype(_np3.float32) / 255.0                         # BGR
    Lm = 0.0722 * a[..., 0] + 0.7152 * a[..., 1] + 0.2126 * a[..., 2]
    return float(Lm.mean()), float(_np3.percentile(Lm, 98))


def look3_expose(s, f):
    """before the first frame this process renders: measure and set the exposure (still shots), once, stored"""
    if not L3S or L3S.get("id") != s["id"] or L3S["mode"] == "lapse" or L3S.get("ev") is not None:
        return
    tgt = float(L3S["p"]["target"]); vs = sc.view_settings; HI = float(L3S["sp"].get("p98max", P98MAX3))
    e0 = float(vs.exposure); m0, h0 = _probe3(); hist = [(e0, m0, h0)]
    e1 = max(e0 - 4, min(e0 + 4, e0 + (tgt - m0) / 0.08)); vs.exposure = e1; m1, h1 = _probe3(); hist.append((e1, m1, h1))
    for _ in range(2):                                                   # the mean to the target (secant)
        (ea, ma, _a), (eb, mb, _b) = hist[-2], hist[-1]
        if abs(mb - tgt) < 0.012:
            break
        sl = (mb - ma) / (eb - ea) if abs(eb - ea) > 1e-4 and abs(mb - ma) > 1e-4 else 0.08
        en = max(e0 - 5, min(e0 + 5, eb + (tgt - mb) / max(sl, 0.02))); vs.exposure = en; hist.append((en,) + _probe3())
    best = min(hist, key=lambda t: abs(t[1] - tgt)); ev = best[0]
    if best[2] > HI:                                                     # a bright subject on a dark ground burns white (C1):
        for _ in range(3):                                               # the brightest 2 % must stay under HI: step down until a
            bad = min((t for t in hist if t[2] > HI), key=lambda t: t[0])  # probe is under it, then halve the gap once
            ok = [t for t in hist if t[2] <= HI and t[0] < bad[0]]
            if ok:
                break
            en = bad[0] - max(0.3, (bad[2] - (HI - 0.02)) / 0.05)
            vs.exposure = en; hist.append((en,) + _probe3())
        for _ in range(2):                                               # bisect the gap between the last bad and the first good
            bad = min((t for t in hist if t[2] > HI), key=lambda t: t[0]); ok = [t for t in hist if t[2] <= HI and t[0] < bad[0]]
            if not ok or bad[0] - max(ok, key=lambda t: t[0])[0] <= 0.3:
                break
            en = 0.5 * (bad[0] + max(ok, key=lambda t: t[0])[0]); vs.exposure = en; hist.append((en,) + _probe3())
        ok = [t for t in hist if t[2] <= HI and t[0] <= ev]
        ev = max(ok, key=lambda t: t[0])[0] if ok else min(hist, key=lambda t: t[2])[0]
    vs.exposure = ev; L3S["ev"] = ev; _charlights3()
    try:
        d = _lk3_json.load(open(EXPO3))
    except Exception:
        d = {}
    d[s["id"]] = dict(key=_key3(), ev=ev, frame=f, probes=[(round(a, 3), round(b, 4), round(c, 4)) for a, b, c in hist], mode=L3S["mode"], sun=(L3S["az"], L3S["el"]))
    _lk3_os.makedirs(_lk3_os.path.dirname(EXPO3), exist_ok=True); _lk3_json.dump(d, open(EXPO3, "w"), indent=1)
    print("LOOK3 exposure", s["id"], "target", tgt, "probes (ev, mean, p98)", [(round(a, 2), round(b, 3), round(c, 3)) for a, b, c in hist], "->", round(ev, 3), flush=True)
