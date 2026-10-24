"""Act 3 animatic and shot renderer: every 'bay' shot of shots_v2.py rendered with its camera move (cam -> cam2,
eased), the sun / sky / exposure / bioluminescence moving for time-lapse shots (tod -> tod2), the giant spinning and the
moons orbiting in story time, pond stage + lotus day, ships, cast (poses, breathing and blinks, walks, scripted
reactions, lip sync), mist. Each shot renders into work/bay/anim/<id>/f####.png (fast settings by default; OUTD, SPP,
PCT for full quality), then src/bay/anim_cut.py joins them (non-bay shots = caption cards).
env ONLY=A5,B3  ENGINE=CYCLES|EEVEE  PCT (default 40)  SPP (default 6)  STEP (render every Nth frame, hold; default 1)."""
import bpy, json, math, os
from mathutils import Vector, Matrix, Quaternion
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
if bpy.context.window:
    bpy.context.window.scene = sc
exec(open(f"{R}/src/bay/tod.py").read())
exec(open(f"{R}/src/bay/shots_v2.py").read())
ST = json.load(open(f"{R}/work/bay/staging.json"))
P = ST["POND"]
OUT = os.environ.get("OUTD", f"{R}/work/bay/anim"); os.makedirs(OUT, exist_ok=True)   # OUTD: dry runs elsewhere
ONLY = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
ENGINE = os.environ.get("ENGINE", "CYCLES"); PCT = int(os.environ.get("PCT", "40")); SPP = int(os.environ.get("SPP", "6"))
STEP = int(os.environ.get("STEP", "1")); FPS = 24
FR = tuple(int(v) for v in os.environ["FRAMES"].split("-")) if os.environ.get("FRAMES") else None   # "a-b": only these frames
exec(open(f"{R}/src/bay/render_profile.py").read()); apply_profile(sc, 'preview')
if os.environ.get("DEVICE"):                                            # dry runs on the CPU next to the GPU queue
    sc.cycles.device = os.environ["DEVICE"]
if ENGINE == "EEVEE":
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = max(8, SPP)
    if hasattr(sc.eevee, "use_volumetric_shadows"):
        sc.eevee.use_volumetric_shadows = True
else:
    sc.cycles.samples = SPP; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(os.environ.get("ADAPT", "0.08"))   # ADAPT: lower for final quality (the 64 spp Act 3 queue sets 0.01)
    sc.cycles.volume_bounces = 2; sc.cycles.max_bounces = 4
    sc.cycles.volume_step_rate = float(os.environ.get("VSTEP", "1.0"))   # the scene's own 1.0 (the preview profile's 2.0 blurs far clouds)
    if os.environ.get("SEED"):                                           # QC: the same frame with another sampling seed (noise moves,
        sc.cycles.seed = int(os.environ["SEED"])                         # the picture does not)
sc.render.resolution_x, sc.render.resolution_y = 1920, 804; sc.render.resolution_percentage = PCT
if os.environ.get("BORDER"):                                             # tests only: render a region "x0,y0,x1,y1" (0..1, y up)
    _bx = [float(v) for v in os.environ["BORDER"].split(",")]
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_min_y, sc.render.border_max_x, sc.render.border_max_y = _bx
sc.render.fps = FPS; sc.render.image_settings.file_format = 'PNG'
sc.render.use_persistent_data = os.environ.get("PERSIST", "1") == "1"
exec(open(f"{R}/src/bay/stage_lib.py").read())
terr = bpy.data.objects["BAY_Terrain"]
LOOK3_ON = os.environ.get("LOOK3", "1") == "1"                          # Act 3 look (src/bay/look_v3.py): bright warm days,
if LOOK3_ON:                                                             # golden sun, bright blue nights, exposure to a target
    exec(open(f"{R}/src/bay/look_v3.py").read())
_HIDE0 = {o.name: o.hide_render for o in bpy.data.objects}               # several shots in one process (lookdev): the cloud culling
#   and the per-shot `hide` lists would hide objects for every later shot, so each shot starts from these states
PICKF = {}                                                               # lookdev: "G1:144/200,B7:96" = only these frames of these shots
for _pk in [x for x in os.environ.get("PICKF", "").split(",") if ":" in x]:
    PICKF[_pk.split(":")[0]] = [int(v) for v in _pk.split(":")[1].split("/")]


def ease(t):
    return t * t * (3 - 2 * t)


def look_quat(p, t):
    return (t - p).normalized().to_track_quat('-Z', 'Y')


def _pick(cam_ob, spec):
    """debugging (env PICK="x,y;x,y" in output pixels): print what each pixel ray hits first, skipping hidden helpers"""
    W = sc.render.resolution_x * PCT / 100.0; Hh = sc.render.resolution_y * PCT / 100.0; cd_ = cam_ob.data
    dg_ = bpy.context.evaluated_depsgraph_get(); R3 = cam_ob.matrix_world.to_3x3().normalized()
    for xy in spec.split(";"):
        px, py = (float(v) for v in xy.split(","))
        dc = Vector((((px + 0.5) / W - 0.5) * 36.0, (0.5 - (py + 0.5) / Hh) * 36.0 * Hh / W, -cd_.lens))
        d_ = (R3 @ dc).normalized(); p_ = cam_ob.matrix_world.translation.copy(); hits = []
        for _ in range(6):
            hit, loc, nrm, ii, ob, mx = sc.ray_cast(dg_, p_, d_, distance=5000)
            if not hit:
                break
            _vol = any(k in ob.name for k in ("Spray", "Mist", "Plume", "Spores"))      # volume shells: look through
            hits.append(f"{ob.name}{'(hidden)' if ob.hide_render else ''}{'(vol)' if _vol else ''}@{(loc - cam_ob.matrix_world.translation).length:.2f}"
                        f" ({loc.x:.2f}, {loc.y:.2f}, {loc.z:.3f})")
            if not ob.hide_render and not _vol:
                break
            p_ = loc + d_ * 0.01
        print("PICK", xy, " -> ", " | ".join(hits) or "sky", flush=True)


for s in SHOTS:
    if s["kind"] != "bay" or (ONLY and s["id"] not in ONLY):
        continue
    for _hn, _hr in _HIDE0.items():                                      # back to the file's visibility (multi-shot runs)
        _ho = bpy.data.objects.get(_hn)
        if _ho is not None and _ho.hide_render != _hr:
            _ho.hide_render = _hr
    if os.environ.get("HIDE_EXTRA"):                                     # hide more objects in every shot (e.g. the floating wind dust and spores)
        s = dict(s, hide=list(s.get("hide", [])) + [x for x in os.environ["HIDE_EXTRA"].split(",") if x]); print("HIDE_EXTRA", s["id"], s["hide"], flush=True)
    if os.environ.get("SPEC_PATCH"):                                     # dry runs only: a dict literal merged into the shot
        import ast; s = dict(s, **ast.literal_eval(os.environ["SPEC_PATCH"])); print("SPEC_PATCH", s["id"], os.environ["SPEC_PATCH"], flush=True)
    n = int(round(s["dur"] * FPS)); d = f"{OUT}/{s['id']}"; os.makedirs(d, exist_ok=True)
    # static state
    set_pond_stage(s.get("pond", 1)); set_lotus_day(s.get("day", 1)); sc["bay_mist"] = s.get("mist", 0.3)
    place_giant(*giant_azel(s["tod"]))                                   # tod.py: the giant librates (higher at night)
    if s.get("roll_up") is not None:                                     # D1: the new rolled leaf stands up out of the water
        for _c in [c for d0, c in LOTUS_DAYS if bpy.data.collections.get(c) and not bpy.data.collections[c].hide_render]:
            for _o in bpy.data.collections[_c].all_objects:
                if "Roll" in _o.name:
                    _o.rotation_euler = (0.0, -math.radians(90.0 - float(s["roll_up"])), _o.rotation_euler.z)   # the tube's axis is local X:
                    #   b21 turns it about X (its own axis), so it lies on the water like a pipe; roll_up = tilt from vertical
                    for _sl in _o.material_slots:                        # thin young leaf: light shines through it
                        _m = _sl.material
                        if _m is not None and not _m.get("roll_sss"):
                            _m = _m.copy(); _sl.link = 'OBJECT'; _sl.material = _m; _m["roll_sss"] = True
                            _pb = next((n for n in _m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
                            if _pb is not None:
                                _pb.inputs["Subsurface Weight"].default_value = 0.45; _pb.inputs["Subsurface Scale"].default_value = 0.01
        bpy.context.view_layer.update()
    if s.get("roll_new"):                                                # D1: a modelled young leaf scroll (scroll_leaf.py)
        _rn = s["roll_new"]; _old = None                                 # replaces the asset's roll (a cut green pipe)
        for _c in [c for d0, c in LOTUS_DAYS if bpy.data.collections.get(c) and not bpy.data.collections[c].hide_render]:
            for _o in bpy.data.collections[_c].all_objects:
                if "Roll" in _o.name:
                    if _old is None:
                        _old = _o.matrix_world.translation.copy()
                    _o.hide_render = True
        _xy = _rn.get("xy") or ((_old.x, _old.y) if _old is not None else (230.2, 172.2))
        _SL = {}; exec(open(f"{R}/src/bay/scroll_leaf.py").read(), _SL)
        _sr = _SL["make"](_xy, P["surface_z"], _rn, sc.collection)
        for _i, _amp in ((0, 0.035), (1, 0.025)):                         # it sways a little on its petiole
            _fc = _sr.driver_add("rotation_euler", _i); _fc.driver.type = 'SCRIPTED'
            _base = _sr.rotation_euler[_i]
            _fc.driver.expression = f"{_base:.5f} + {_amp} * sin(frame / 24.0 * {1.1 + 0.4 * _i:.2f} + {_i * 1.7:.2f})"
        print("SCROLL at", tuple(round(v, 3) for v in _sr.location), flush=True)
        bpy.context.view_layer.update()
    if s.get("tod2") and s.get("tod2") != s.get("tod"):                   # time-lapses: the sky changes every frame and persistent
        sc.render.use_persistent_data = False                            # data leaks GPU memory until Metal dies (E1, C3: ~12 frames)
    _LS = {}; exec(open(f"{R}/src/bay/lotus_sway.py").read(), _LS)          # lotus leaves / flowers sway with the wind
    _lcoll = [cn for d0, cn in LOTUS_DAYS if bpy.data.collections.get(cn) and any(not o.hide_render for o in bpy.data.collections[cn].all_objects)]
    LOTUS_STATE = _LS["setup"](_lcoll[-1]) if _lcoll else []
    l3 = s.get("l3"); gp = s.get("gp25"); mo = s.get("mother")
    show_coll("L3_Ship_Closed", l3 == "closed" or isinstance(l3, dict)); show_coll("L3_Ship_Open", l3 == "open")
    park("L3_Ship_Open", ST["L3"]["x"], ST["L3"]["y"]); park("L3_Ship_Closed", ST["L3"]["x"], ST["L3"]["y"])
    if isinstance(l3, dict):
        fly("L3_Ship_Closed", l3["fly"])
    show_coll("GP25_Closed", gp == "closed" or isinstance(gp, dict)); show_coll("GP25_Open", gp == "open")
    park("GP25_Open", ST["GP25"]["x"], ST["GP25"]["y"]); park("GP25_Closed", ST["GP25"]["x"], ST["GP25"]["y"])
    if isinstance(gp, dict):
        fly("GP25_Closed", gp["fly"])
    if "shipclear_update" in globals():                                  # no grass inside the parked landers (E6 cabin)
        _trail = []                                                      # shot key trail=half width: no plants along his walk
        if s.get("trail") and s.get("walk"):                             # (B5: else rushes sweep through his body)
            _wp = s["walk"]["path"]; _left = float(s["walk"].get("speed", 1.0)) * float(s["dur"]) + 0.8   # only what he walks
            for (_x0, _y0), (_x1, _y1) in zip(_wp[:-1], _wp[1:]):
                _sl = math.hypot(_x1 - _x0, _y1 - _y0)
                if _sl < 1e-3 or _left <= 0:
                    continue
                _ux, _uy = (_x1 - _x0) / _sl, (_y1 - _y0) / _sl; _ln = min(_sl, _left); _left -= _ln
                _trail.append((_x0 + _ux * _ln / 2, _y0 + _uy * _ln / 2, _ux, _uy, _ln / 2 + 0.5, float(s["trail"])))
        if s.get("stand_clear"):                                         # G8: no tall plants rooted
            for _ak in ("naiwa", "grandpa"):                             # inside a standing actor (half size of the square)
                _ap = (s.get(_ak) or {}).get("pos")
                if _ap:
                    _trail.append((float(_ap[0]), float(_ap[1]), 1.0, 0.0, float(s["stand_clear"]), float(s["stand_clear"])))
        shipclear_update(l3, gp, _trail)
    for ik, spec_ in (("BAY_INT_L3", l3), ("BAY_INT_GP25", gp)):          # downwash when a lander hovers low
        io = bpy.data.objects.get(ik)
        if io:
            low = isinstance(spec_, dict) and spec_["fly"][2] - ground(spec_["fly"][0], spec_["fly"][1]) < 25.0
            io.scale = (18.0, 18.0, (1.0 if low else 0.0) if os.environ.get("DOWNWASH_GRASS") == "1" else 0.0)   # A4: torn grass bits and a flattened meadow under
            #   the downwash only with DOWNWASH_GRASS=1 (the spray over the water is separate, downwash_fix)
    sc["bay_flowerglow"] = s.get("glow", 0.0)                            # the first flower's night glow (lotus.py petals)
    fl318 = [o for o in bpy.data.collections["BAY_Lotus_d318"].objects if o.name.startswith("LP_LotusFlower")] if bpy.data.collections.get("BAY_Lotus_d318") else []
    bl = s.get("bloom")
    for fo in fl318:
        if fo.data.shape_keys:
            fo.data.shape_keys.key_blocks["open"].value = bl[0] if bl else 0.0
    BUD = []                                                             # E1 "bud_rise": the first bud, its pod and its stalk
    if s.get("bud_rise") and fl318:
        bpy.context.view_layer.update()
        _P = Vector((230.44, 171.9))
        _fo = min(fl318, key=lambda o: (o.matrix_world.translation.xy - _P).length)
        _coll = bpy.data.collections["BAY_Lotus_d318"].all_objects
        _pods = [o for o in _coll if o.name.startswith("LP_LotusPod")]
        _stk = [o for o in _coll if o.name.startswith("LP_LotusStalk")]
        BUD.append((_fo, "head", None, None, _fo.matrix_world.copy()))
        if _pods:
            _po = min(_pods, key=lambda o: (o.matrix_world.translation.xy - _P).length); BUD.append((_po, "head", None, None, _po.matrix_world.copy()))
        if _stk:
            _so = min(_stk, key=lambda o: (o.matrix_world.translation.xy - _P).length)
            _bb = [_so.matrix_world @ Vector(c_) for c_ in _so.bound_box]; _z0 = min(v.z for v in _bb); _z1 = max(v.z for v in _bb)
            _b0 = Vector((_so.matrix_world.translation.x, _so.matrix_world.translation.y, _z0))
            BUD.append((_so, "stalk", _b0, _z1 - _z0, _so.matrix_world.copy()))
        print("BUD rise", s["bud_rise"], [b_[0].name for b_ in BUD], flush=True)
    GROW = None                                                          # G1 time-lapse (shot key grow): the full pond's
    if s.get("grow"):                                                    # plants come up one by one, spreading out from the
        _gs = s["grow"]; _gc = bpy.data.collections.get(_gs.get("coll", "BAY_Lotus_y3"))   # first year's clump (which stays)
        if _gc is not None:
            _gc.hide_render = False; _gc.hide_viewport = False
            bpy.context.view_layer.update()

            def _gbb(o):
                bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
                return Vector([min(b[i] for b in bb) for i in range(3)]), Vector([max(b[i] for b in bb) for i in range(3)])
            _go = [o for o in _gc.all_objects if o.type == 'MESH']
            _gst = []
            for o in _go:
                if "Stalk" in o.name:
                    mn, mx = _gbb(o); _gst.append([o, Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)), mx.z, []])
            _gfl = []
            for o in _go:
                if "Stalk" in o.name:
                    continue
                mn, mx = _gbb(o); cxy = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2))
                best = min(_gst, key=lambda t: (t[1].xy - cxy).length + abs(t[2] - mn.z) * 0.5) if _gst else None
                if best is not None and (best[1].xy - cxy).length < 0.6 and "coin" not in o.name.lower() and o.name.startswith(("LP_LotusLeaf_stand", "LP_LotusFlower", "LP_LotusPod", "LP_LotusStamens")):
                    best[3].append(o)
                else:
                    _gfl.append((o, Vector((cxy.x, cxy.y, (mn.z + mx.z) / 2))))
            _gc0 = Vector(_gs.get("centre", (230.44, 171.9)))
            _old = []                                                    # the first year's plants (they stay): skip y3 plants
            _c18 = bpy.data.collections.get("BAY_Lotus_d318")           # standing where one of them already stands
            if _c18 is not None:
                for o in _c18.all_objects:
                    if o.type == 'MESH' and "Stalk" in o.name:
                        mn, mx = _gbb(o); _old.append(Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2)))
            import random as _rnd
            _units = []; _skip = 0
            for o, base, top, heads in _gst:
                _units.append(([o] + heads, base, "stand", any(h.name.startswith(("LP_LotusFlower", "LP_LotusPod", "LP_LotusStamens")) for h in heads)))
            for o, c in _gfl:
                _units.append(([o], c, "float", o.name.startswith(("LP_LotusFlower", "LP_LotusPod", "LP_LotusStamens"))))
            _rmax = max((u_[1].xy - _gc0).length for u_ in _units) or 1.0
            GROW = dict(g0=_gs.get("g0", 0.04), g1=_gs.get("g1", 0.9), dg=_gs.get("dg", 0.07), units=[])
            for objs, base, kind, flw in _units:
                if any((base.xy - q).length < 0.35 for q in _old):
                    for o in objs:
                        o.hide_render = True
                    _skip += 1; continue
                _rr = _rnd.Random(objs[0].name)
                b = 0.9 * ((base.xy - _gc0).length / _rmax) ** 0.9 + 0.14 * (_rr.random() - 0.5) + (0.07 if flw else 0.0)
                b = min(max(b, 0.0), 0.93)
                GROW["units"].append((objs, base.copy(), b, kind, [o.matrix_world.copy() for o in objs]))
            print("GROW", _gc.name, len(GROW["units"]), "plants (", _skip, "skipped beside the first year's ), rmax", round(_rmax, 2), flush=True)
    STICK = None                                                         # G5: the stick's tip would hang a few cm above the
    _stk = bpy.data.objects.get("Grandpa_Stick")                         # deck (the open tube end shows): planted per frame
    if _stk is not None and s.get("grandpa") and not _stk.hide_render and os.environ.get("NOSTICKPLANT") != "1":
        STICK = (_stk, _stk.matrix_basis.copy())
    EXB = {}                                                             # exact opening states (src/bay/lotus_exact.py)
    if bl and os.environ.get("NOEXACTBLOOM") != "1":
        _LE = {}; exec(open(f"{R}/src/bay/lotus_exact.py").read(), _LE)
        _vals = [float(bl[0])] if abs(bl[1] - bl[0]) < 1e-6 else [bl[0] + (bl[1] - bl[0]) * k_ / 10.0 for k_ in range(11)]
        for fo in fl318:
            if fo.data.shape_keys and len(fo.data.vertices) == _LE["NV"]:
                EXB[fo.name] = (_LE["exact_keys"](fo, _vals), _vals); _LE["apply"](fo, EXB[fo.name][0], _vals, bl[0])
        EXB_APPLY = _LE["apply"]
        print("EXACT bloom", list(EXB), _vals, flush=True)
    hl = s.get("heart_light")                                            # E4 close: the flower glows from its heart (a small
    if hl and fl318:                                                     # warm light inside the translucent petals; emissive
        bpy.context.view_layer.update()                                  # petals read as a paper lantern up close)
        _fo = min(fl318, key=lambda o: (o.matrix_world.translation.xy - Vector((230.44, 171.9))).length)
        _bb = [_fo.matrix_world @ Vector(c) for c in _fo.bound_box]; _hc = sum(_bb, Vector()) / 8.0
        _hlo = bpy.data.objects.get("BAY_HeartLight")
        if _hlo is None:
            _hlo = bpy.data.objects.new("BAY_HeartLight", bpy.data.lights.new("BAY_HeartLight", 'POINT')); sc.collection.objects.link(_hlo)
        _hlo.data.energy = float(hl); _hlo.data.color = (1.0, 0.78, 0.55); _hlo.data.shadow_soft_size = 0.015
        _hlo.visible_camera = False                                      # a sized point light shows to camera rays
        _hlo.location = _hc + Vector(s.get("heart_off", (0.0, 0.0, 0.0)))
        print("HEART light", float(hl), tuple(round(v, 3) for v in _hlo.location), "flower", _fo.name, flush=True)
    ak = s.get("aurora_key")                                             # the flowering night: the aurora as the key light
    if ak:                                                               # (green, soft, from the curtains in the north; the sky
        _ako = bpy.data.objects.get("BAY_AuroraKey")                     # curtain itself barely lights the scene)
        if _ako is None:
            _ako = bpy.data.objects.new("BAY_AuroraKey", bpy.data.lights.new("BAY_AuroraKey", 'SUN')); sc.collection.objects.link(_ako)
        _ako.data.energy = float(ak); _ako.data.color = tuple(s.get("aurora_key_col", (0.30, 1.0, 0.62))); _ako.data.angle = math.radians(25.0)
        _akd = dir_azel(*s.get("aurora_key_dir", (355.0, 38.0)))
        _ako.rotation_euler = (-_akd).to_track_quat('-Z', 'Y').to_euler()
        print("AURORA key", float(ak), s.get("aurora_key_dir", (355.0, 38.0)), flush=True)
    wdo = bpy.data.objects.get("BAY_WindDust")                           # blowing sand: day, dry weather only
    if wdo:
        wdo.hide_render = bool(s.get("rain")) or not (6.8 < (s.get("tod") or 12.0) < 18.0)
    rn = bpy.data.objects.get("BAY_Rain")
    if rn:
        rn.hide_render = True                                            # b32 aquatiq rain: 528 000 drops stuck at its 75 m emitter
    rl = bpy.data.objects.get("BAY_RainLite")                            # rain_fix: falling streaks around the camera
    if rl:
        rl.hide_render = not s.get("rain")
    if "downwash" in globals():                                          # downwash_fix: mist ring under a low flying lander
        downwash(s.get("spray"))
    show_coll("AR10_Mothership_Owned", bool(mo))
    if mo:
        RIG["AR10_Mothership_Owned"].matrix_world = Matrix.Translation(Vector(mo)) @ Matrix.Translation((-650, 0, 0))
    bpy.context.view_layer.update()
    place_actor(naiwa, "NAIWA", s.get("naiwa")); place_actor(grandpa, "GRANDPA", s.get("grandpa")); sync_interactors()
    place_props(s.get("props")); show_coll("GLOBE", bool(s.get("globe")))       # the seed globe only where the story needs it
    for nm in s.get("hide", []):                                       # per-shot: clear a flora layer that blocks a macro view
        if bpy.data.objects.get(nm):
            bpy.data.objects[nm].hide_render = True; bpy.data.objects[nm].hide_viewport = True   # also out of the focus ray
    if s.get("spp"):                                                     # per-shot spp: dark specks (D1) are
        sc.cycles.samples = int(s["spp"]); sc.cycles.adaptive_threshold = float(s.get("adapt", 0.005))   # static-seed noise in defocus
    sc.render.use_motion_blur = bool(s.get("mblur"))                    # B2: camera motion blur, shutter
    if s.get("mblur"):                                                   # = s["mblur"] frames, against leaf-edge shimmer in a slow move
        sc.render.motion_blur_shutter = float(s["mblur"])
    set_clear(s.get("clear"))                                            # clear_fix: open a wedge in the trees (planet views)
    BEAD_ROLL = None
    bd = s.get("beads")                                                  # water beads on a lotus leaf (the lotus effect): D4
    if bd:
        import bmesh, random as _br
        bme = bpy.data.meshes.get("BAY_BeadMesh")
        if bme is None:
            bme = bpy.data.meshes.new("BAY_BeadMesh"); _bm = bmesh.new(); bmesh.ops.create_icosphere(_bm, subdivisions=3, radius=1.0); _bm.to_mesh(bme); _bm.free()
            for _pp in bme.polygons:
                _pp.use_smooth = True
            bmat = bpy.data.materials.new("BAY_BeadMat"); _pb = bmat.node_tree.nodes.get("Principled BSDF")
            _pb.inputs["Base Color"].default_value = (1, 1, 1, 1); _pb.inputs["Roughness"].default_value = 0.02
            _pb.inputs["IOR"].default_value = 1.333; _pb.inputs["Transmission Weight"].default_value = 1.0; bme.materials.append(bmat)
        _rng = _br.Random(7); _dg = bpy.context.evaluated_depsgraph_get(); cx_, cy_ = bd["center"]; R_ = bd.get("r", 0.12)
        def _leaf_hit(x, y):
            _h = sc.ray_cast(_dg, Vector((x, y, 60.0)), Vector((0, 0, -1)), distance=40.0)
            return (_h[1].z, bpy.data.objects.get(_h[4].name)) if (_h[0] and "Lotus" in _h[4].name) else (None, None)
        _made = []
        for _k in range(int(bd.get("n", 9))):
            _a = _rng.uniform(0, 6.283); _d = R_ * math.sqrt(_rng.uniform(0.04, 0.85)); _x, _y = cx_ + _d * math.cos(_a), cy_ + _d * math.sin(_a)
            _z, _lf = _leaf_hit(_x, _y)
            if _z is None:
                continue
            _r = _rng.uniform(0.0025, 0.008) * (1.6 if _k == 0 else 1.0)
            _o = bpy.data.objects.new(f"BAY_Bead{_k}", bme); sc.collection.objects.link(_o)
            _o.scale = (_r, _r, _r * 0.82); _o.location = (_x, _y, _z + _r * 0.78); bpy.context.view_layer.update()
            if _k > 0 and _lf is not None:                                # ride the leaf as it bobs on the ripples
                _mw = _o.matrix_world.copy(); _o.parent = _lf; _o.matrix_world = _mw
            _made.append((_o, _lf))
        if _made and bd.get("roll", True) and _made[0][1] is not None:  # the biggest bead rolls from the rim toward the middle
            _b0, _lf0 = _made[0]; _a = _rng.uniform(0, 6.283); _p0 = (cx_ + R_ * 0.8 * math.cos(_a), cy_ + R_ * 0.8 * math.sin(_a)); _p1 = (cx_ + R_ * 0.15 * math.cos(_a), cy_ + R_ * 0.15 * math.sin(_a))
            (_z0, _l0), (_z1, _l1) = _leaf_hit(*_p0), _leaf_hit(*_p1)
            if _z0 is not None and _z1 is not None:
                _inv = _lf0.matrix_world.inverted()                          # path in the leaf's own space (it bobs)
                BEAD_ROLL = (_b0, _lf0, _inv @ Vector((_p0[0], _p0[1], _z0 + _b0.scale.z * 0.95)), _inv @ Vector((_p1[0], _p1[1], _z1 + _b0.scale.z * 0.95)), _b0.scale.copy())
        print("BEADS", len(_made), "roll", BEAD_ROLL is not None, flush=True)
    bpy.context.view_layer.update()
    fm = bpy.data.materials.get("BAY_FallMistMat")                       # waterfall shots: denser spray + a warm backlight behind the falls
    if fm and s.get("fall_mist"):
        fm.node_tree.nodes["Math.001"].inputs[1].default_value = 0.5 * s["fall_mist"]
    fall_look(s)                                                         # fall_fix: thinner far mist, creek foam, (mist drifts)
    if s.get("fall_light"):
        fb = bpy.data.objects.get("BAY_FallBacklight")                    # (not "bl": that name is the bloom range below)
        if fb is None:
            fb = bpy.data.objects.new("BAY_FallBacklight", bpy.data.lights.new("BAY_FallBacklight", 'SPOT')); sc.collection.objects.link(fb)
        fb.data.energy = float(s["fall_light"]); fb.data.color = (1.0, 0.84, 0.64); fb.data.spot_size = math.radians(s.get("fall_cone", 38)); fb.data.spot_blend = 0.5
        fb.data.shadow_soft_size = 0.8; fb.location = Vector(s.get("fall_pos", (296.0, 110.0, 42.0)))   # low sun slanting in over a rim
        fb.rotation_euler = (Vector(s.get("fall_aim", (283.5, 124.8, 22.0))) - fb.location).to_track_quat('-Z', 'Y').to_euler()
    sat = s.get("sat")                                                   # the relay probe: a moving point of light in the night sky
    so = None
    if sat:
        import bmesh
        so = bpy.data.objects.get("BAY_SatProbe")
        if so is None:
            me = bpy.data.meshes.new("BAY_SatProbe"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0); bm.to_mesh(me); bm.free()
            sm = bpy.data.materials.new("BAY_SatMat"); sm.node_tree.nodes.clear(); se = sm.node_tree.nodes.new("ShaderNodeEmission")
            se.inputs["Color"].default_value = (1.0, 0.95, 0.85, 1); se.inputs["Strength"].default_value = 400.0
            sm.node_tree.links.new(se.outputs[0], sm.node_tree.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"]); me.materials.append(sm)
            so = bpy.data.objects.new("BAY_SatProbe", me); sc.collection.objects.link(so); so.visible_shadow = False
    wk = s.get("walk")
    if wk:                                                               # only the part he really walks in this shot,
        _pts = [Vector((x, y, 0)) for x, y in wk["path"]]; _left = wk.get("speed", 0.9) * s["dur"] * 1.02; _cut = [_pts[0]]
        for _a, _b in zip(_pts, _pts[1:]):                               # framed on its middle (on a long path he leaves the frame)
            _L = (_b - _a).length
            if _L >= _left:
                _cut.append(_a.lerp(_b, _left / max(_L, 1e-6))); break
            _cut.append(_b); _left -= _L
        wk = dict(wk, path=[(p.x, p.y) for p in _cut])
        _tot = sum((_b - _a).length for _a, _b in zip(_cut, _cut[1:])); _h = _tot / 2
        mid = _cut[-1]
        for _a, _b in zip(_cut, _cut[1:]):
            _L = (_b - _a).length
            if _L >= _h:
                mid = _a.lerp(_b, _h / max(_L, 1e-6)); break
            _h -= _L
        naiwa.location = (mid.x, mid.y, ground(mid.x, mid.y)); bpy.context.view_layer.update()
        TRACK_REF = naiwa.matrix_world.translation.copy()                # track: the camera rides along from here
    # camera path
    c1 = s["cam"]; c2 = s.get("cam2") or c1
    p1, t1 = cam_place(c1, s['tod']); q1 = look_quat(p1, t1); lens1 = c1.get("lens") or c1.get("frame", {}).get("lens", 35)
    _LAST1 = dict(LAST)                                                  # cam_place(c2) below overwrites LAST
    for rk, spec_ in (("L3_Ship_Closed", l3), ("GP25_Closed", gp)):     # end framing on the subject's END position
        if isinstance(spec_, dict) and "fly2" in spec_:
            fly(rk, spec_["fly2"])
    bpy.context.view_layer.update()
    p2, t2 = cam_place(c2, s.get('tod2') or s['tod']); q2 = look_quat(p2, t2); lens2 = c2.get("lens") or c2.get("frame", {}).get("lens", 35)
    if s.get("clear_view") and "shipclear_update" in globals():          # E6 (shot key clear_view): big
        _ca = (p1 + p2) / 2; _cb = (t1 + t2) / 2; _dv = Vector((_cb.x - _ca.x, _cb.y - _ca.y, 0.0))   # Festuca tufts rooted
        _dl = _dv.length                                                 # outside the hatch apron would lay blades over the
        if _dl > 1.0:                                                    # step, the doorway and him: no tall plants in the
            _dv.normalize(); _a0 = 0.6; _a1 = _dl + 1.0                 # corridor from 0.6 m in front of the lens to 1 m past
            _cx = _ca.x + _dv.x * (_a0 + _a1) / 2; _cy = _ca.y + _dv.y * (_a0 + _a1) / 2   # the target
            shipclear_update(l3, gp, list(_trail) + [(_cx, _cy, _dv.x, _dv.y, (_a1 - _a0) / 2, float(s["clear_view"]))])
    if s.get("cam2") is None and s.get("auto_move", True) and not s.get("walk"):      # no static frames: slow push + orbit
        _v = p1 - t1; _sg = 1.0 if __import__("zlib").crc32(s["id"].encode()) % 2 else -1.0
        if _v.length < 20.0:
            _orb = Matrix.Rotation(math.radians(2.5 * _sg), 3, 'Z'); p2 = t1 + (_orb @ _v) * 0.93
        else:                                                            # far target: 7 % of 600 m would fly the camera 44 m into
            _fw = (-_v).normalized(); _sd = _fw.cross(Vector((0, 0, 1))).normalized()     # the bushes (D3), so a short dolly
            p2 = p1 + _fw * 0.8 + _sd * (0.6 * _sg)
        t2 = t1.copy(); q2 = look_quat(p2, t2)
    for rk, spec_ in (("L3_Ship_Closed", l3), ("GP25_Closed", gp)):
        if isinstance(spec_, dict) and "fly2" in spec_:
            fly(rk, spec_["fly"])
    bpy.context.view_layer.update()
    LAST.update(_LAST1)                                                  # the START camera's subject and focus
    fd = LAST["focus"] if LAST.get("focus") else focus(p1, t1)
    if s.get("focus_m"):                                                 # B2: focus forced far (the planet), the near canopy
        fd = float(s["focus_m"])                                         # soft with fstop (its fine leaves twinkle in the push-in)
    try:                                                                 # close-ups: focus on the face surface, not the head bone
        _fr = c1.get("frame")
        if _fr and _fr.get("size") in ("MCU", "CU", "ECU") and LAST.get("subject") is not None:
            _dv = LAST["subject"] - p1; _h = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), p1, _dv.normalized(), distance=_dv.length + 0.5)
            if _h[0] and _h[4] is not None and _h[4].name.startswith(("Naiwa", "Grandpa")):
                fd = (_h[1] - p1).length + 0.01; print("FOCUS face", s["id"], round(fd, 3), flush=True)
    except Exception as _e:
        print("FOCUS face skipped", _e, flush=True)
    fd0 = (p1 - t1).length                                               # focus follows the camera's push / pull
    FOCUS_SUBJ = None                                                    # framed shots: the offset of the measured focus (a face
    if LAST.get("subject") is not None:                                  # surface for close-ups) from the subject point
        FOCUS_SUBJ = fd - (LAST["subject"] - p1).length
    aurora_gain(s.get("aurora", 0.0), s.get("aurora_z", 4000.0), s.get("aurora_detail", False))                                    # night_fix: brighter curtains on the flowering night
    if s.get("clear_sky") and bpy.data.collections.get("BAY_CLOUDS"):     # the clouds sit around the aurora's height: clear night
        for _co in list(bpy.data.collections["BAY_CLOUDS"].all_objects):
            _co.hide_render = True
    # clouds: Cycles rebuilds every volume's octree on every render (~8 s a frame for the cloud VDBs), so keep only the
    # ones the camera sees during the move and the ones on the sun line from the subject (their shadows); hide the rest
    if bpy.data.collections.get("BAY_CLOUDS") and not s.get("clear_sky"):
        _cams = [(p1, t1), (p1.lerp(p2, 0.5), t1.lerp(t2, 0.5)), (p2, t2)]
        _lens = min(lens1, lens2); _half = math.degrees(math.atan(math.hypot(18.0, 7.53) / _lens)) + 12.0
        _subj = (LAST.get("subject") or t1)
        _ta, _tb = s["tod"], (s.get("tod2") or s["tod"])
        _suns = [dir_azel(*sun_azel(_ta + (_tb - _ta) * _k / 4.0)) for _k in range(5)] if _tb != _ta else [dir_azel(*sun_azel(_ta))]
        if LOOK3_ON and look3_sun_guess(s, p1, t1, p2, t2) is not None:   # look_v3 moves the sun off the clock
            _suns.append(look3_sun_guess(s, p1, t1, p2, t2))
        _keep = _drop = 0
        for _co in list(bpy.data.collections["BAY_CLOUDS"].all_objects):
            if _co.hide_render:
                continue
            _bb = [_co.matrix_world @ Vector(_c) for _c in _co.bound_box]; _cc = sum(_bb, Vector()) / 8.0
            _vis = False
            for _cp, _ct in _cams:
                _fw = (_ct - _cp).normalized()
                if any((_q - _cp).normalized().dot(_fw) > math.cos(math.radians(_half)) for _q in _bb + [_cc]):
                    _vis = True; break
            if not _vis:
                _r = max((_q - _cc).length for _q in _bb); _dv = _cc - _subj
                for _sd in _suns:
                    _along = _dv.dot(_sd)
                    if _along > 0 and (_dv - _sd * _along).length < _r * 1.3 + _along * 0.2:   # near the sun line (+ ~11 deg)
                        _vis = True; break
            if _vis:
                _keep += 1
            else:
                _co.hide_render = True; _drop += 1
        print("CLOUDS kept", _keep, "hidden", _drop, flush=True)
    # the flora culls against BAY_ShotCam: park it at the middle of the move (static -> geometry constant within the
    # shot, persistent data reuses it); a separate animated camera renders
    cam.location = p1.lerp(p2, 0.5); cam.rotation_mode = 'QUATERNION'
    _tm = t1.lerp(t2, 0.5); cam.rotation_quaternion = look_quat(cam.location, _tm) if (_tm - cam.location).length > 0.05 else q1.slerp(q2, 0.5)
    if s.get("track") and wk:                                            # a tracking camera sweeps sideways: cull from further back
        cam.location = cam.location - (_tm - cam.location).normalized() * 10.0
    acd = bpy.data.cameras.get("BAY_AnimCam") or bpy.data.cameras.new("BAY_AnimCam")
    acam = bpy.data.objects.get("BAY_AnimCam") or bpy.data.objects.new("BAY_AnimCam", acd)
    if acam.name not in sc.collection.objects:
        sc.collection.objects.link(acam)
    acd.clip_start = 0.05; acd.clip_end = 200000; acd.sensor_width = 36.0; sc.camera = acam; acam.rotation_mode = 'QUATERNION'
    aim_focus = ("tgt_abs" in c1 and "pos_abs" in c1)                    # macro / object shots: focus follows the target distance
    acd.dof.aperture_blades = 0                                          # round bokeh (6 blades draw hexagons: E6 spore)
    acd.dof.use_dof = True; acd.dof.aperture_fstop = s.get("fstop") or (2.8 if lens1 >= 65 else (4.0 if lens1 >= 40 else 8.0))   # macro shots set their own; acd.dof.focus_distance = fd
    subj_pt = LAST.get("subject") or t1
    if LOOK3_ON:
        bpy.context.view_layer.update(); look3_shot(s, p1, t1, p2, t2, subj_pt)
    ev_auto = s.get("ev", 1.6 if (sun_azel(s["tod"])[1] > 3.0 and in_shadow(subj_pt, s["tod"])) else 0.0)
    tod1 = s["tod"]; tod2 = s.get("tod2") or tod1
    import random as _rnd
    import zlib as _zl
    _R = _rnd.Random(_zl.crc32(s["id"].encode()))                        # deterministic across processes (resumed renders)
    hh_amp = math.radians(0.30 if ((s.get("cam") or {}).get("frame", {}).get("size") in ("MCU", "CU", "ECU") or s.get("rain")) else 0.14)
    hh_ph = [_R.uniform(0, 6.28) for _ in range(6)]
    LIFE = []                                                             # (rig, base matrices, phases, blink frames)
    for _rg, _sp in ((naiwa, s.get("naiwa")), (grandpa, s.get("grandpa"))):
        if not _sp or wk:
            continue
        for _ln in ("lid.L", "lid.R"):                                   # the blink drivers write Euler: in quaternion mode the lids freeze
            _rg.pose.bones[_ln].rotation_mode = 'XYZ'
        _base = {_n: _rg.pose.bones[_n].matrix_basis.copy() for _n in ("spine", "head", "body_ctrl")}   # LOCAL: an
        # armature-space restore of the head is computed against the previous frame's (lifted) spine (B4 keeps its head down)
        _bl = []; _t = _R.uniform(0.6, 2.0)
        while _t < s["dur"]:
            _bl.append(int(_t * FPS) + 1); _t += _R.uniform(2.4, 4.6)
        LIFE.append((_rg, _base, [_R.uniform(0, 6.28) for _ in range(4)], _bl))
    # lip sync: the shot's VO lines (a3_audio.VO: shot, key, offset) spoken by a
    # character standing in the shot drive that character's mouth ('open' / 'oh' shape keys) from the take's loudness,
    # one value per frame (as Act 1's actor.lipsync); absolute values every frame
    TALK = []
    try:
        import re as _re, wave as _wv, numpy as _np
        _VO = eval(_re.search(r"VO = (\[.*?\])\n", open(f"{R}/src/bay/a3_audio.py").read(), _re.S).group(1))
        _CH = json.load(open(f"{R}/vo/choice.json"))
        for _sid, _key, _off, _g in _VO:
            if _sid != s["id"] or _key not in _CH:
                continue
            _spk = _CH[_key].get("speaker"); _rg = {"naiwa": naiwa, "grandpa": grandpa}.get(_spk)
            if _rg is None or not s.get(_spk):
                continue
            _w = _wv.open(_CH[_key]["file"]); _sr = _w.getframerate(); _nc = _w.getnchannels(); _sw = _w.getsampwidth()
            _raw = _w.readframes(_w.getnframes()); _w.close()
            _a = _np.frombuffer(_raw, dtype={2: _np.int16, 4: _np.int32}[_sw]).astype(_np.float32)
            if _nc > 1:
                _a = _a.reshape(-1, _nc).mean(axis=1)
            _hop = _sr / FPS; _nf = int(len(_a) / _hop)
            _env = _np.array([_np.sqrt(_np.mean(_a[int(i * _hop):int((i + 1) * _hop)] ** 2) + 1e-12) for i in range(_nf)])
            _env = _np.clip(_env / (_np.percentile(_env, 95) + 1e-9), 0, 1.2); _env = _np.convolve(_env, [0.25, 0.5, 0.25], mode='same')
            _mo = bpy.data.objects.get("Naiwa_Mouth" if _rg is naiwa else "Grandpa_Mouth")
            if _mo is not None and _mo.data.shape_keys:
                _kbs = _mo.data.shape_keys.key_blocks                     # 'open' moves the lips ~1 cm on a 65 cm mouth (it
                if "talk" not in _kbs:                                     # reads as closed in G8): a 'talk' key scales the mouth
                    _tk = _mo.shape_key_add(name="talk", from_mix=False)   # about its OWN centre (the mesh sits 0.15 above the
                    _bd = _kbs["Basis"].data; _cs = sum((v.co for v in _bd), Vector()) / len(_bd)   # object origin)
                    for _vi, _v in enumerate(_bd):
                        _dd = _v.co - _cs; _tk.data[_vi].co = _cs + Vector((_dd.x * 0.9, _dd.y - 0.0006, _dd.z * 2.6))
                TALK.append((_mo, int(round(_off * FPS)) + 1, _env, None))
                print("TALK", _spk, _key, "at frame", int(round(_off * FPS)) + 1, len(_env), "frames", flush=True)
    except Exception as _e:
        print("TALK skipped", _e, flush=True)
    # fetch (D6): Naiwa reaches into the water, grabs a floating object, lifts it out and
    # lays it on the bank beside him. spec fetch = dict(obj, scale, side, times=(reach, grab, lifted, placed, back) s,
    # reach (m ahead), lift (m above his origin), place (m to his side), rx / rz (floating orientation, deg)).
    FETCH = None
    fe = s.get("fetch")
    if fe and s.get("naiwa") and bpy.data.objects.get(fe["obj"]) is not None:
        bpy.context.view_layer.update()
        _sd = fe.get("side", "R"); _rg = naiwa
        _O = _rg.matrix_world.translation.copy(); _R3 = _rg.matrix_world.to_3x3().normalized()
        _fw = (_R3 @ Vector((0, -1, 0))); _fw.z = 0; _fw.normalize(); _rt = _fw.cross(Vector((0, 0, 1))).normalized()
        if _sd == "L":
            _rt = -_rt
        _wo = bpy.data.objects.get("BAY_PondWater"); _wz = _wo.matrix_world.translation.z if _wo else _O.z
        _P0 = _O + _fw * fe.get("reach", 0.40) + _rt * 0.08; _P0.z = _wz + 0.006
        _P1 = _O + _fw * fe.get("lift_fwd", 0.36) + _rt * 0.16; _P1.z = _O.z + fe.get("lift", 0.55)
        _P2 = _O + _rt * fe.get("place", 0.40) + _fw * 0.06; _P2.z = ground(_P2.x, _P2.y) + 0.03
        _hk = _rg.pose.bones[f"hand_ik.{_sd}"]; _ep = _rg.pose.bones[f"elbow_pole.{_sd}"]
        _H0 = (_rg.matrix_world @ _rg.pose.bones[f"hand.{_sd}"].head).copy()
        _src = bpy.data.objects[fe["obj"]]
        _ob = bpy.data.objects.new(f"FETCH_{_src.name}", _src.data); sc.collection.objects.link(_ob)
        _hdg = math.atan2(_fw.y, _fw.x)
        _ob.rotation_euler = (math.radians(fe.get("rx", 0.0)), 0.0, _hdg + math.radians(fe.get("rz", 70.0)))
        _ob.scale = (fe.get("scale", 1.0),) * 3; _ob.location = _P0
        bpy.context.view_layer.update()
        _hk0, _ep0 = _hk.matrix_basis.copy(), _ep.matrix_basis.copy(); _M0 = _ob.matrix_world.copy()
        POSES["reach"](_rg, _sd, _P0 + Vector((0, 0, 0.02))); bpy.context.view_layer.update()      # resume-safe: the grip
        _rel = (_rg.matrix_world @ _rg.pose.bones[f"hand.{_sd}"].matrix).inverted() @ _M0           # and the placed pose
        POSES["reach"](_rg, _sd, _P2 + Vector((0, 0, 0.03))); bpy.context.view_layer.update()      # are computed here
        _last = (_rg.matrix_world @ _rg.pose.bones[f"hand.{_sd}"].matrix) @ _rel
        _hk.matrix_basis = _hk0; _ep.matrix_basis = _ep0; bpy.context.view_layer.update()
        FETCH = dict(side=_sd, times=fe["times"], P=(_H0, _P0, _P1, _P2), hk=_hk0, ep=_ep0, ob=_ob, M0=_M0, rel=_rel, last=_last)
        print("FETCH", _src.name, "float at", tuple(round(v, 2) for v in _P0), "lift", tuple(round(v, 2) for v in _P1),
              "place", tuple(round(v, 2) for v in _P2), flush=True)
    # straw: a filter straw from his mouth down into the water; static in the world, so when the react lifts his
    # head he comes off the straw (held in his right hand with hold=True, else standing in a float collar, see below).
    # spec straw = dict(fwd=m ahead of him for the tip, dip=m below the water, r=radius).
    sw = s.get("straw"); STRAW = None
    if sw and s.get("naiwa"):
        import bmesh as _bm
        bpy.context.view_layer.update()
        _mo = bpy.data.objects["Naiwa_Mouth"]
        _mv = [_mo.matrix_world @ v.co for v in _mo.data.vertices]; _Mc = sum(_mv, Vector()) / len(_mv)
        _R3 = naiwa.matrix_world.to_3x3().normalized(); _fw = _R3 @ Vector((0, -1, 0)); _fw.z = 0; _fw.normalize()
        # the mouth is a thin line under the overhanging snout; a tip 2 cm in FRONT of its centre sits on the snout
        # above the line. So the tip is just inside the lip line (6 mm in, 4 mm down), the mouthpiece is thin, and the
        # mouth rounds itself on it ('oh') while he sips.
        _Mc = _Mc - _fw * 0.006 - Vector((0, 0, 0.004))
        _Wxy = _Mc + _fw * sw.get("fwd", 0.16)                          # the tip a little ahead of the mouth: slanted
        _wz = None; _o_ = Vector((_Wxy.x, _Wxy.y, _Mc.z + 1.0)); _dg = bpy.context.evaluated_depsgraph_get()
        for _ in range(8):
            _h = sc.ray_cast(_dg, _o_, Vector((0, 0, -1)), distance=10.0)
            if not _h[0]:
                break
            if any(k in _h[4].name for k in ("Water", "Lagoon", "Pool", "Creek", "Sea")) and not _h[4].hide_render:
                _wz = _h[1].z; break
            _o_ = _h[1] + Vector((0, 0, -0.002))
        _wz = _wz if _wz is not None else ground(_Wxy.x, _Wxy.y)
        _W = Vector((_Wxy.x, _Wxy.y, _wz - sw.get("dip", 0.04)))
        _ax = (_W - _Mc); _L = _ax.length; _r = sw.get("r", 0.026)
        def _mat(nm, col, rough, tr=0.0):
            m_ = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); m_.use_nodes = True
            b_ = m_.node_tree.nodes["Principled BSDF"]; b_.inputs["Base Color"].default_value = col; b_.inputs["Roughness"].default_value = rough
            b_.inputs["Transmission Weight"].default_value = tr; return m_
        _tq = Vector((0, 0, 1)).rotation_difference(_ax.normalized())
        def _cyl(nm, r1, r2, ln, at, mat):                               # a segment along the straw axis, centred at fraction at
            _b = _bm.new(); _bm.ops.create_cone(_b, cap_ends=True, segments=24, radius1=r1, radius2=r2, depth=ln)
            _m = bpy.data.meshes.new(nm); _b.to_mesh(_m); _b.free(); _m.materials.append(mat)
            for _pp in _m.polygons:
                _pp.use_smooth = True
            _o = bpy.data.objects.new(nm, _m); sc.collection.objects.link(_o)
            _o.matrix_world = Matrix.Translation(_Mc + _ax * at) @ _tq.to_matrix().to_4x4(); return _o
        # a tech filter straw: white segmented shell, a glass window with a glowing filter
        # core, two glowing rings, a metal intake; the core / rings are an indicator: cyan while he sips, then red
        # (salt, B4) or green (fresh, B8) when the react starts
        _shell = _mat("STRAW_ShellMat", (0.86, 0.88, 0.9, 1), 0.22); _shell.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 0.6
        _glass = _mat("STRAW_GlassMat", (0.9, 0.97, 1.0, 1), 0.04, 1.0)
        _metal = _mat("STRAW_MetalMat", (0.62, 0.64, 0.67, 1), 0.28); _metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
        _dark = _mat("STRAW_DarkMat", (0.04, 0.05, 0.06, 1), 0.35)
        _ind = bpy.data.materials.get("STRAW_IndMat") or bpy.data.materials.new("STRAW_IndMat"); _ind.use_nodes = True
        _nt = _ind.node_tree; _nt.nodes.clear(); _em = _nt.nodes.new("ShaderNodeEmission"); _em.inputs["Strength"].default_value = 4.0
        _em.inputs["Color"].default_value = (0.25, 0.9, 1.0, 1); _nt.links.new(_em.outputs[0], _nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
        _parts = [_cyl("STRAW_Mouthpiece", _r * 0.34, _r * 0.72, _L * 0.10, 0.05, _shell),
                  _cyl("STRAW_Ring1", _r * 1.08, _r * 1.08, _L * 0.025, 0.115, _ind),
                  _cyl("STRAW_ShellA", _r, _r, _L * 0.22, 0.24, _shell),
                  _cyl("STRAW_Seam", _r * 1.02, _r * 1.02, _L * 0.012, 0.355, _dark),
                  _cyl("STRAW_Window", _r * 0.96, _r * 0.96, _L * 0.22, 0.47, _glass),
                  _cyl("STRAW_Core", _r * 0.48, _r * 0.48, _L * 0.2, 0.47, _ind),
                  _cyl("STRAW_Seam2", _r * 1.02, _r * 1.02, _L * 0.012, 0.585, _dark),
                  _cyl("STRAW_ShellB", _r, _r * 0.95, _L * 0.16, 0.67, _shell),
                  _cyl("STRAW_Ring2", _r * 1.0, _r * 1.0, _L * 0.022, 0.755, _ind),
                  _cyl("STRAW_Intake", _r * 0.9, _r * 0.55, _L * 0.2, 0.87, _metal)]
        # measured in the drink pose, his shoulder is 0.37 m from his own mouth and the whole arm is 0.27 m: he CANNOT
        # hold a straw at his mouth (the hand only hangs beside it with the fingers through the shell). So the straw stands
        # by itself: a float collar at the water line holds it, he bows and sips, and when he lifts his head it stays in
        # the water with its indicator (hold=True: held in his right hand instead).
        _hold = bool(sw.get("hold", False))
        if not _hold:
            _fr = sw.get("float_r", _r * 2.3); _ft = _r * 0.62; _b = _bm.new()   # the collar: a flattened torus
            _nu, _nv = 40, 14
            _vs = [[_b.verts.new(((_fr + _ft * math.cos(2 * math.pi * j / _nv)) * math.cos(2 * math.pi * i / _nu),
                                  (_fr + _ft * math.cos(2 * math.pi * j / _nv)) * math.sin(2 * math.pi * i / _nu),
                                  _ft * 0.8 * math.sin(2 * math.pi * j / _nv))) for j in range(_nv)] for i in range(_nu)]
            for i in range(_nu):
                for j in range(_nv):
                    _b.faces.new((_vs[i][j], _vs[(i + 1) % _nu][j], _vs[(i + 1) % _nu][(j + 1) % _nv], _vs[i][(j + 1) % _nv]))
            _m = bpy.data.meshes.new("STRAW_Float"); _b.to_mesh(_m); _b.free(); _m.materials.append(_shell)
            for _pp in _m.polygons:
                _pp.use_smooth = True
            _fo = bpy.data.objects.new("STRAW_Float", _m); sc.collection.objects.link(_fo)
            _sz = _wz                                                    # the surface it rests on: the water, or the wet sand where
            for _ in range(4):                                           # the shallows are only a film over the ground (B4)
                _tw = (_sz - _Mc.z) / _ax.z; _fc = _Mc + _ax * _tw; _sz = max(_wz, ground(_fc.x, _fc.y))
            _wzf = _sz; _fo.matrix_world = Matrix.Translation((_fc.x, _fc.y, _wzf + _ft * (0.18 if _sz <= _wz + 1e-4 else 0.62)))
            print("STRAW collar on", "water" if _sz <= _wz + 1e-4 else "ground", "z", round(_wzf, 3), flush=True)
            _parts.append(_fo)
            for _i in range(3):                                          # three short spokes from the collar to the tube
                _a = 2 * math.pi * _i / 3 + 0.4; _sp = _cyl(f"STRAW_Spoke{_i}", _r * 0.16, _r * 0.16, _fr, 0.0, _metal)
                _sp.matrix_world = Matrix.Translation((_fc.x + math.cos(_a) * _fr * 0.5, _fc.y + math.sin(_a) * _fr * 0.5, _fo.matrix_world.translation.z)) @ \
                    Vector((0, 0, 1)).rotation_difference(Vector((math.cos(_a), math.sin(_a), 0))).to_matrix().to_4x4()
                _parts.append(_sp)
        _gp = _Mc + _ax * 0.42                                           # the grip: the palm on the body (the IK target is the
        _bc = naiwa.matrix_world.translation + Vector((0, 0, 0.45))      # wrist: set it back toward his body)
        _gt = _gp + (_bc - _gp).normalized() * 0.045
        if _hold:
            POSES["reach"](naiwa, "R", _gt); bpy.context.view_layer.update()
        _HW0 = naiwa.matrix_world @ naiwa.pose.bones["hand.R"].matrix
        STRAW = dict(hold=_hold, parts=[(_o, _HW0.inverted() @ _o.matrix_world) for _o in _parts], gt=_gt,
                     h0=(naiwa.matrix_world @ naiwa.pose.bones["head"].head).copy(), hk=naiwa.pose.bones["hand_ik.R"].matrix_basis.copy(),
                     ep=naiwa.pose.bones["elbow_pole.R"].matrix_basis.copy(), follow=sw.get("follow", 0.8),
                     em=_em, alert=sw.get("alert"), t_alert=(s.get("react") or {}).get("t0", 0.3) * s["dur"])
        print("STRAW mouth", tuple(round(v, 2) for v in _Mc), "tip", tuple(round(v, 2) for v in _W), "len", round(_L, 2), "water z", round(_wz, 2), flush=True)
        print("STRAW bed depth below the water at fwd 0.00 / 0.05 / 0.10 / tip:", [round(_wz - ground((_Mc + _fw * _c).x, (_Mc + _fw * _c).y), 3) for _c in (0.0, 0.05, 0.10, sw.get("fwd", 0.16))], "hold", _hold, flush=True)
    if wk:
        if naiwa.animation_data and naiwa.animation_data.action:
            naiwa.animation_data.action = None
        POSES["walk"](naiwa, wk["path"], wk.get("speed", 0.9), f0=1, run=wk.get("run", False), ground=ground, fps=FPS)
    import time as _tm
    if os.environ.get("VOLRES"):                                          # Simplify > volume resolution (cloud VDB octrees)
        sc.render.use_simplify = True; sc.render.simplify_volumes = float(os.environ["VOLRES"])
        sc.render.simplify_subdivision_render = 6; sc.render.simplify_child_particles_render = 1.0
        print("VOLRES", sc.render.simplify_volumes, flush=True)
    if os.environ.get("CULLDOT"):                                         # tighter flora view cone (fewer instances to sync)
        _cd = float(os.environ["CULLDOT"]); _nc = 0
        for _ng in bpy.data.node_groups:
            if not _ng.name.startswith("BAY_GN_"):
                continue
            for _nd in _ng.nodes:
                if _nd.bl_idname == 'FunctionNodeCompare' and _nd.operation == 'LESS_THAN' and _nd.data_type == 'FLOAT' and not _nd.inputs[1].is_linked and 0.3 <= _nd.inputs[1].default_value <= 0.5:
                    _nd.inputs[1].default_value = max(_nd.inputs[1].default_value, _cd); _nc += 1
        print("CULLDOT", _cd, _nc, "cones", flush=True)
    if os.environ.get("METALRT"):                                        # 'OFF' / 'ON' / 'AUTO' (in memory only, never saved)
        try:
            bpy.context.preferences.addons["cycles"].preferences.metalrt = os.environ["METALRT"]; print("METALRT", os.environ["METALRT"], flush=True)
        except Exception as _e:
            print("METALRT failed", _e, flush=True)
    if os.environ.get("NOLIGHTTREE") == "1":
        sc.cycles.use_light_tree = False
    if os.environ.get("NOEMSAMPLE") == "1":                               # glowing materials are seen, not sampled as lights
        for _mt in bpy.data.materials:
            try:
                _mt.cycles.emission_sampling = 'NONE'
            except Exception:
                pass
    if os.environ.get("NOWORLDANIM") == "1" and sc.world.node_tree.animation_data:
        sc.world.node_tree.animation_data.action = None
    if os.environ.get("NOSPORES") == "1" and bpy.data.objects.get("BAY_Spores"):
        bpy.data.objects["BAY_Spores"].hide_render = True
    _PR = os.environ.get("PROFILE") == "1"; _TOD_DONE = False
    for f in range(1, n + 1, STEP):
        if PICKF and s["id"] in PICKF and f not in PICKF[s["id"]]:
            continue
        if FR and not (FR[0] <= f <= FR[1]):
            continue
        _t0 = _tm.time()
        u = ease((f - 1) / max(n - 1, 1))
        acam.location = p1.lerp(p2, u); acd.lens = lens1 + (lens2 - lens1) * u
        tu = t1.lerp(t2, u)                                               # aim at the moving target every frame (arcs around a
        acam.rotation_quaternion = look_quat(acam.location, tu) if (tu - acam.location).length > 0.05 else q1.slerp(q2, u)   # close subject stay on it)
        if aim_focus:
            acd.dof.focus_distance = (tu - acam.location).length
        elif FOCUS_SUBJ is not None and c1.get("frame") and c2.get("frame"):
            # framed shots: focus on the subject every frame (from where the camera actually is). The rule below
            # (fd + cam-target distance change) assumes a constant camera-target offset; a framed camera whose
            # start and end frames differ in size (D6: WS -> MS) would drift ~1.6 m off the subject and the whole
            # frame would go soft. Different start / end subjects (B10: him -> the ship) pull focus across.
            bpy.context.view_layer.update()
            _s1, _h1 = subject(c1["frame"]); _s2, _h2 = subject(c2["frame"])
            _same = c1["frame"].get("subj", "naiwa") == c2["frame"].get("subj", "naiwa")
            _off = FOCUS_SUBJ if _same else FOCUS_SUBJ * (1.0 - u)
            acd.dof.focus_distance = max(0.05, (_s1.lerp(_s2, u) - acam.location).length + _off)
        else:
            acd.dof.focus_distance = max(0.05, fd + ((acam.location - tu).length - fd0))
        if mo and s.get("mother2"):                                      # the mothership sinks out of the sky (G2)
            _mp = Vector(mo).lerp(Vector(s["mother2"]), ease((f - 1) / max(n - 1, 1)))
            RIG["AR10_Mothership_Owned"].matrix_world = Matrix.Translation(_mp) @ Matrix.Translation((-650, 0, 0))
        for rk, spec_ in (("L3_Ship_Closed", l3), ("GP25_Closed", gp)):     # flying ships move start -> end
            if isinstance(spec_, dict) and "fly2" in spec_:
                a_, b_ = spec_["fly"], spec_["fly2"]; fu = (f - 1) / max(n - 1, 1)
                fly(rk, tuple(a_[i] + (b_[i] - a_[i]) * fu for i in range(4)))
        if s.get("aim_ship") and RIG.get(s["aim_ship"]) is not None:      # whip-pan with a flying ship (G3)
            bpy.context.view_layer.update(); _sp = RIG[s["aim_ship"]].matrix_world.translation + Vector(s.get("aim_off", (0.0, 0.0, 0.0)))
            acam.rotation_quaternion = look_quat(acam.location, _sp)
            acd.dof.focus_distance = (_sp - acam.location).length
        h = tod1 + (tod2 - tod1) * ((f - 1) / max(n - 1, 1))
        if tod2 != tod1:                                                 # time-lapse: the giant swings through the night
            place_giant(*giant_azel(h))
        _t1 = _tm.time()
        if tod2 != tod1 or not globals().get("_TOD_DONE"):                # static time of day: the sky, sun and the giant are set
            set_tod(h, exposure_bias=ev_auto); set_sky_clock(h + (f - 1) / FPS / 3600.0, day=s.get("day", 1))   # once (rewriting
            _TOD_DONE = True                                              # them every frame makes Cycles re-sync the world)
            _OVC_BASE = (bpy.data.objects["BAY_Sun"].data.energy, sc.view_settings.exposure)   # the storm scales these
        _t2 = _tm.time()
        ovc = s.get("overcast", 0.0)                                         # storm cloud cover: weak, soft sun, darker sky
        if s.get("overcast2") is not None:                                   # the storm rolls in during the shot (D3)
            ovc = ovc + (float(s["overcast2"]) - ovc) * ease((f - 1) / max(n - 1, 1))
        if ovc:
            # ABSOLUTE from the values set_tod left: the sky is set only once per static shot, so relative changes would
            # compound every frame (D3 / D4 would go white within ~20 frames)
            _sun = bpy.data.objects["BAY_Sun"]; _sun.data.energy = _OVC_BASE[0] * (1.0 - 0.88 * ovc); _sun.data.angle = math.radians(0.53 + 25.0 * ovc)
            _bg = sc.world.node_tree.nodes.get("BAY_SkyBG")
            if _bg and _bg.inputs.get("Strength") is not None:
                _v_ = 0.04 * (look3_fill() if LOOK3_ON else 1.0) * (1.0 - 0.45 * ovc)
                if abs(_bg.inputs["Strength"].default_value - _v_) > 1e-7:
                    _bg.inputs["Strength"].default_value = _v_
            if not (LOOK3_ON and L3S.get("ev") is not None):
                sc.view_settings.exposure = _OVC_BASE[1] + 0.9 * ovc
        if LOOK3_ON:
            look3_frame(s, h, ovc)
        if bl:
            _bv = bl[0] + (bl[1] - bl[0]) * ease((f - 1) / max(n - 1, 1))
            for fo in fl318:
                if fo.name in EXB:
                    EXB_APPLY(fo, EXB[fo.name][0], EXB[fo.name][1], _bv)
                elif fo.data.shape_keys:
                    fo.data.shape_keys.key_blocks["open"].value = _bv
        if s.get("segs"):                                                # G1 "year after year": the pond's state jumps (in a
            _sg = [g_ for g_ in s["segs"] if f >= g_[0]][-1]             # night of the time-lapse): (from frame, story day,
            if globals().get("_SEG") != _sg[0]:                          # pond stage, first flower's bloom)
                _SEG = _sg[0]; set_pond_stage(_sg[2]); _shown = set_lotus_day(_sg[1])
                for fo in fl318:
                    if fo.data.shape_keys:
                        fo.data.shape_keys.key_blocks["open"].value = _sg[3]
                bpy.context.view_layer.update(); print("SEG", f, _sg, _shown, flush=True)
        if so is not None:
            fu = (f - 1) / max(n - 1, 1); az_ = sat[0] + (sat[2] - sat[0]) * fu; el_ = sat[1] + (sat[3] - sat[1]) * fu
            so.location = acam.location + dir_azel(az_, el_) * 3000.0; so.scale = (2.5, 2.5, 2.5)
        if os.path.exists(f"{d}/f{f:04d}.png"):                         # resume after a crash
            continue
        _t3 = _tm.time()
        sc.frame_set(f)
        _t4 = _tm.time()
        tt = (f - 1) / FPS
        for _rg, _base, _ph, _bl in (LIFE if os.environ.get("NOLIFE") != "1" else []):   # breathing, a drifting head, blinks
            for _n, _M in _base.items():
                _rg.pose.bones[_n].matrix_basis = _M
            bpy.context.view_layer.update()
            br = math.sin(2 * math.pi * 0.27 * tt + _ph[0])
            _set_rot_ = POSES["_set_rot"] if "_set_rot" in POSES else None
            if _set_rot_:
                _set_rot_(_rg, "spine", (1, 0, 0), math.radians(1.3) * br)
                _set_rot_(_rg, "head", (0, 0, 1), math.radians(3.0) * math.sin(2 * math.pi * 0.11 * tt + _ph[1]))
                _set_rot_(_rg, "head", (1, 0, 0), math.radians(1.8) * math.sin(2 * math.pi * 0.07 * tt + _ph[2]))
            bv = 0.0
            for b0 in _bl:
                if b0 <= f < b0 + 6:
                    bv = math.sin(math.pi * (f - b0 + 0.5) / 6.0)
            _rx = s.get("react") if _rg is naiwa else s.get("react_gp")       # a scripted reaction on top of the life
            if _rx:                                                          # (B4: tastes the salt: recoils, frowns, shakes his head)
                _u = (f - 1) / max(n - 1, 1); _k = min(1.0, max(0.0, (_u - _rx["t0"]) / _rx.get("ramp", 0.1))); _k = _k * _k * (3 - 2 * _k)
                _mo = bpy.data.objects.get("Naiwa_Mouth" if _rg is naiwa else "Grandpa_Mouth")
                if _mo is not None and _mo.data.shape_keys:
                    for _kn, _kv in _rx.get("shape", {}).items():
                        if _kn in _mo.data.shape_keys.key_blocks:
                            _mo.data.shape_keys.key_blocks[_kn].value = _kv * _k
                bv = max(bv, _rx.get("squint", 0.0) * _k)
                if _set_rot_ and _rx.get("lift"):
                    _set_rot_(_rg, "spine", (1, 0, 0), -math.radians(_rx["lift"]) * _k)
                _us = (_u - _rx["t0"]) * s["dur"] - 0.35                         # seconds since the head shake began
                if _set_rot_ and _rx.get("shake") and 0.0 < _us < 1.3:
                    _set_rot_(_rg, "head", (0, 0, 1), math.radians(_rx["shake"]) * math.sin(2 * math.pi * 2.4 * _us) * (1 - _us / 1.3))
            _rg["blink.L"] = bv; _rg["blink.R"] = bv
            _rg.update_tag()
        for _mo, _f0, _env, _sc0 in TALK:                                # lip sync, absolute per frame
            _i = f - _f0; _kb = _mo.data.shape_keys.key_blocks
            _e = float(_env[_i]) if 0 <= _i < len(_env) else 0.0
            _op = float(min(1.0, max(0.0, (_e - 0.10) * 1.8)))
            if "talk" in _kb:
                _kb["talk"].value = _op
            if "open" in _kb:
                _kb["open"].value = _op
            if "oh" in _kb:
                _kb["oh"].value = float(min(0.6, max(0.0, (_e - 0.45) * 1.2)))
        if FETCH:                                                        # absolute every frame: reset, then place the hand
            _t = (f - 1) / FPS; _ta, _tg, _tl, _tp, _tb = FETCH["times"]; _H0, _P0, _P1, _P2 = FETCH["P"]; _sd = FETCH["side"]
            _hkb = naiwa.pose.bones[f"hand_ik.{_sd}"]; _epb = naiwa.pose.bones[f"elbow_pole.{_sd}"]
            _hkb.matrix_basis = FETCH["hk"]; _epb.matrix_basis = FETCH["ep"]
            _seg = lambda a, b, t0_, t1_: a.lerp(b, ease(min(1.0, max(0.0, (_t - t0_) / max(t1_ - t0_, 1e-6)))))
            if _ta <= _t < _tg:
                _wp = _seg(_H0, _P0 + Vector((0, 0, 0.02)), _ta, _tg)
            elif _tg <= _t < _tl:
                _wp = _seg(_P0 + Vector((0, 0, 0.02)), _P1, _tg, _tl)
            elif _tl <= _t < _tp:
                _wp = _seg(_P1, _P2 + Vector((0, 0, 0.03)), _tl, _tp)
            elif _tp <= _t < _tb:
                _wp = _seg(_P2 + Vector((0, 0, 0.03)), _H0, _tp, _tb)
            else:
                _wp = None
            if _wp is not None:
                POSES["reach"](naiwa, _sd, _wp)
            _cl = 70.0 * min(1.0, max(0.0, (_t - _tg) / 0.25)) * (1.0 - min(1.0, max(0.0, (_t - _tp) / 0.25)))
            for _fn, _k in (("f_index", 1.0), ("f_middle", 1.05), ("f_ring", 0.95), ("f_thumb", 0.6)):
                _fb = naiwa.pose.bones.get(f"{_fn}.{_sd}")
                if _fb is not None:
                    _fb.rotation_mode = 'QUATERNION'; _fb.rotation_quaternion = Quaternion(Vector((1, 0, 0)), math.radians(-max(_cl, 18.0) * _k))
            bpy.context.view_layer.update()
            _HW = naiwa.matrix_world @ naiwa.pose.bones[f"hand.{_sd}"].matrix
            if _t < _tg:
                FETCH["ob"].matrix_world = Matrix.Translation((0, 0, 0.004 * math.sin(2 * math.pi * 0.5 * _t))) @ FETCH["M0"]
            elif _t < _tp:
                FETCH["ob"].matrix_world = _HW @ FETCH["rel"]
            else:
                FETCH["ob"].matrix_world = FETCH["last"]
            POSES["look"](naiwa, tuple(FETCH["ob"].matrix_world.translation))
        if STRAW and STRAW["hold"]:                                      # hold=True: the hand comes up with his head (react lift) and
            bpy.context.view_layer.update()                              # brings the straw out of the water (absolute)
            _hb = naiwa.pose.bones["hand_ik.R"]; _eb = naiwa.pose.bones["elbow_pole.R"]
            _hb.matrix_basis = STRAW["hk"]; _eb.matrix_basis = STRAW["ep"]
            _dh = (naiwa.matrix_world @ naiwa.pose.bones["head"].head) - STRAW["h0"]
            POSES["reach"](naiwa, "R", STRAW["gt"] + _dh * STRAW["follow"])
            for _fn, _k in (("f_index", 1.0), ("f_middle", 1.05), ("f_ring", 0.95), ("f_thumb", 0.6)):
                _fb = naiwa.pose.bones.get(f"{_fn}.R")
                if _fb is not None:
                    _fb.rotation_mode = 'QUATERNION'; _fb.rotation_quaternion = Quaternion(Vector((1, 0, 0)), math.radians(-72 * _k))
            bpy.context.view_layer.update()
            _HW = naiwa.matrix_world @ naiwa.pose.bones["hand.R"].matrix
            for _o, _rl in STRAW["parts"]:
                _o.matrix_world = _HW @ _rl
        if STRAW:
            _t = (f - 1) / FPS; _ka = min(1.0, max(0.0, (_t - STRAW["t_alert"]) / 0.35))   # the indicator, absolute per frame
            _mk = bpy.data.objects["Naiwa_Mouth"].data.shape_keys
            if _mk is not None and "oh" in _mk.key_blocks:                # lips round the mouthpiece until he lets go
                _mk.key_blocks["oh"].value = max(_mk.key_blocks["oh"].value, 1.0 - min(1.0, max(0.0, (_t - STRAW["t_alert"] + 0.15) / 0.25)))
            _c0 = (0.25, 0.9, 1.0); _c1 = {"red": (1.0, 0.12, 0.06), "green": (0.25, 1.0, 0.35)}.get(STRAW["alert"], _c0)
            _blink = 1.0 if STRAW["alert"] != "red" else (0.55 + 0.45 * (math.sin(2 * math.pi * 3.0 * _t) > 0))
            STRAW["em"].inputs["Color"].default_value = tuple(_c0[i] + (_c1[i] - _c0[i]) * _ka for i in range(3)) + (1.0,)
            STRAW["em"].inputs["Strength"].default_value = (1.6 + 0.4 * math.sin(2 * math.pi * 1.3 * _t)) * (1.0 - _ka) + 4.0 * _blink * _ka
        if LIFE:
            bpy.context.view_layer.update()
        if STICK is not None:                                            # ABSOLUTE: back to the parented stick, then stretch
            _so, _sb = STICK; _so.matrix_basis = _sb; bpy.context.view_layer.update()   # it along its own axis to the floor
            _dg = bpy.context.evaluated_depsgraph_get(); _ev = _so.evaluated_get(_dg); _me = _ev.to_mesh()
            _pts = sorted((_so.matrix_world @ v.co for v in _me.vertices), key=lambda q: q.z); _ev.to_mesh_clear()
            if len(_pts) > 20:
                _nq = max(3, len(_pts) // 12)
                _T = sum(_pts[:_nq], Vector()) / _nq; _G = sum(_pts[-_nq:], Vector()) / _nq; _tip = _pts[0]
                _d = (_T - _G).normalized(); _o = _tip + Vector((0.0, 0.0, 0.35)); _fz = None
                for _ in range(8):                                       # the first surface under the tip that is not
                    _h, _loc, _n, _i, _ob, _mx = sc.ray_cast(_dg, _o, Vector((0.0, 0.0, -1.0)), distance=2.0)   # the stick or a body
                    if not _h:
                        break
                    if _ob.hide_render or _ob is _so or _ob.name.startswith(("Grandpa", "Naiwa")):
                        _o = _loc + Vector((0.0, 0.0, -0.002)); continue
                    _fz = _loc.z; break
                def _floor_below(_p):                                    # the first surface under _p that is not the stick
                    _o2 = _p + Vector((0.0, 0.0, 0.35))                  # or a body (None if there is none close below)
                    for _ in range(8):
                        _h2, _l2, _n2, _i2, _ob2, _m2 = sc.ray_cast(_dg, _o2, Vector((0.0, 0.0, -1.0)), distance=2.0)
                        if not _h2:
                            return None
                        if _ob2.hide_render or _ob2 is _so or _ob2.name.startswith(("Grandpa", "Naiwa")):
                            _o2 = _l2 + Vector((0.0, 0.0, -0.002)); continue
                        return _l2
                    return None
                _tgt = None
                if _fz is not None and -0.3 < _tip.z - _fz < 0.25:       # a floor right under the tip: reach it
                    _tgt = _tip + _d * ((_tip.z - _fz) / max(-_d.z, 0.3))
                else:                                                    # (G5: the tip can hang 16 cm above the deck, past
                    _rv = (_tip - acam.matrix_world.translation).normalized()   # its front edge): along the camera ray through the
                    _o3 = _tip + _rv * 0.01                              # tip to the deck behind it, so the tip stays where it
                    for _ in range(8):                                   # is on screen but stands on the deck
                        _h3, _l3, _n3, _i3, _ob3, _m3 = sc.ray_cast(_dg, _o3, _rv, distance=1.5)
                        if not _h3:
                            break
                        if _ob3.hide_render or _ob3 is _so or _ob3.name.startswith(("Grandpa", "Naiwa")):
                            _o3 = _l3 + _rv * 0.002; continue
                        if _n3.z > 0.7 and -0.3 < _tip.z - _l3.z < 0.3:
                            _tgt = _l3
                        break
                if _tgt is not None and _d.z < -0.3:
                    _d = (_tip - _G).normalized()                        # the grip -> tip chord (the cane is bent: the mean axis
                    _L0 = (_tip - _G).length; _d1 = (_tgt - _G).normalized(); _k = min(1.4, max(0.8, (_tgt - _G).length / max(_L0, 1e-3)))   # would turn it the wrong way)
                    _S = Matrix.Identity(4)
                    for _a in range(3):
                        for _b in range(3):
                            _S[_a][_b] += (_k - 1.0) * _d[_a] * _d[_b]
                    _Rq = _d.rotation_difference(_d1).to_matrix().to_4x4()
                    _so.matrix_world = Matrix.Translation(_G) @ _Rq @ _S @ Matrix.Translation(-_G) @ _so.matrix_world
                    if f == FR[0] if FR else f == 1:
                        print("STICK grip", tuple(round(v, 3) for v in _G), "tip", tuple(round(v, 3) for v in _tip), flush=True)
                        print("STICK planted: tip", round(_tip.z - (_fz if _fz is not None else _tgt.z), 3), "m above the floor below it; target",
                              tuple(round(v, 3) for v in _tgt), "turn", round(math.degrees(_d.angle(_d1)), 1), "deg, stretch", round(_k, 3), flush=True)
                elif f == FR[0] if FR else f == 1:
                    print("STICK: no deck near the tip, left as it is", flush=True)
        if LOTUS_STATE and os.environ.get("NOSWAY") != "1":
            _LS["apply"](LOTUS_STATE, tt)
        if GROW is not None:                                             # ABSOLUTE from the stored matrices every frame
            _gc_ = bpy.data.collections.get(s["grow"].get("coll", "BAY_Lotus_y3"))
            if _gc_ is not None:
                _gc_.hide_render = False
            _u = (f - 1) / max(n - 1, 1); _g = min(1.0, max(0.0, (_u - GROW["g0"]) / (GROW["g1"] - GROW["g0"])))
            _nv = 0
            for _objs, _base, _b, _kind, _M0s in GROW["units"]:
                _k = min(1.0, max(0.0, (_g - _b) / GROW["dg"])); _k = _k * _k * (3 - 2 * _k)
                for _o, _M0 in zip(_objs, _M0s):
                    _o.hide_render = _k < 0.02
                    if _k >= 0.02:
                        _sc = _k if _kind == "stand" else 0.3 + 0.7 * _k   # stalks grow up out of the water, coin leaves spread
                        _o.matrix_world = Matrix.Translation(_base) @ Matrix.Diagonal((_sc, _sc, _sc, 1.0)) @ Matrix.Translation(-_base) @ _M0
                _nv += _k >= 0.02
            if f % 24 == 1:
                print("GROW f", f, "g", round(_g, 3), "plants up", _nv, flush=True)
        if BUD:                                                          # ABSOLUTE from the stored matrices every frame (no
            _u = ease((f - 1) / max(n - 1, 1)); _dz = s["bud_rise"][0] + (s["bud_rise"][1] - s["bud_rise"][0]) * _u   # compounding)
            for _o, _kind, _b0, _L, _M0 in BUD:
                if _kind == "head":
                    _o.matrix_world = Matrix.Translation((0, 0, _dz)) @ _M0
                else:                                                    # the stalk shortens from its top (scaled about its base)
                    _k = max(0.05, (_L + _dz) / _L)
                    _o.matrix_world = Matrix.Translation(_b0) @ Matrix.Diagonal((1, 1, _k, 1)) @ Matrix.Translation(-_b0) @ _M0
        if BEAD_ROLL is not None:                                        # eased roll toward the leaf centre, riding the leaf
            _bo, _blf, _bl0, _bl1, _bsc = BEAD_ROLL; bpy.context.view_layer.update()
            _bw = _blf.matrix_world @ _bl0.lerp(_bl1, ease((f - 1) / max(n - 1, 1)))
            _bo.matrix_world = Matrix.Translation(_bw) @ Matrix.Diagonal((_bsc.x, _bsc.y, _bsc.z, 1.0))
        tch = s.get("touch")                                             # hand in the water: glowing rings (night_fix)
        if tch:
            sc["bay_touch_x"], sc["bay_touch_y"], sc["bay_touch_age"] = float(tch[0]), float(tch[1]), tt - float(tch[2])
        else:
            sc["bay_touch_age"] = -10.0
        if s.get("track") and wk:                                        # tracking shot: camera and aim ride along with him
            _dn = (naiwa.matrix_world.translation - TRACK_REF) * float(s["track"])
            acam.location = acam.location + _dn; acam.rotation_quaternion = look_quat(acam.location, tu + _dn)
        hy = hh_amp * (0.6 * math.sin(2 * math.pi * 0.31 * tt + hh_ph[0]) + 0.4 * math.sin(2 * math.pi * 0.77 * tt + hh_ph[1]))
        hp = hh_amp * (0.6 * math.sin(2 * math.pi * 0.23 * tt + hh_ph[2]) + 0.4 * math.sin(2 * math.pi * 0.91 * tt + hh_ph[3]))
        acam.rotation_quaternion = acam.rotation_quaternion @ Quaternion((0, 1, 0), hy) @ Quaternion((1, 0, 0), hp)
        sync_interactors()
        if os.environ.get("PICK"):                                        # debugging: what is under these pixels (no render)
            if os.environ.get("PICKDBG"):                                # + the evaluated geometry of the named objects
                _dgx = bpy.context.evaluated_depsgraph_get()
                for _nm in os.environ["PICKDBG"].split(","):
                    _ox = bpy.data.objects.get(_nm)
                    if _ox is None:
                        print("PICKDBG", _nm, "missing", flush=True); continue
                    _mx = _ox.evaluated_get(_dgx).to_mesh(); _vw = [_ox.matrix_world @ v.co for v in _mx.vertices]
                    print("PICKDBG", _nm, "hide", _ox.hide_render, "verts", len(_vw), "colls", [c.name for c in _ox.users_collection],
                          "z", (round(min(v.z for v in _vw), 3), round(max(v.z for v in _vw), 3)) if _vw else None,
                          "r", (round(min(math.hypot(v.x - P["x"], v.y - P["y"]) for v in _vw), 2), round(max(math.hypot(v.x - P["x"], v.y - P["y"]) for v in _vw), 2)) if _vw else None, flush=True)
                    _ox.evaluated_get(_dgx).to_mesh_clear()
            _pick(acam, os.environ["PICK"]); continue
        if s["id"] in os.environ.get("HEAD2SPINE", "").split(",") or s.get("head2spine"):       # G9: the head bone's pitch folds a hard ledge across both
            bpy.context.view_layer.update(); _dgh = bpy.context.evaluated_depsgraph_get()   # backs (its weights reach the shoulders):
            _pairs = [(n_, b_, o_) for n_, b_, o_ in (("Naiwa_Rig", "Naiwa_Body", "Grandpa_Rig"), ("Grandpa_Rig", "Grandpa_Body", "Naiwa_Rig"))
                      if bpy.data.objects.get(n_) and bpy.data.objects.get(b_) and bpy.data.objects.get(o_)]
            _nose = {}                                                   # the head goes back to rest and the spine bends instead so the
            for _rn, _bn, _on in _pairs:                                 # nose (the body point nearest the other's head) stays put
                _bo = bpy.data.objects[_bn]; _ob = bpy.data.objects[_on]; _eb = _bo.evaluated_get(_dgh); _mb = _eb.to_mesh()
                _tg = _ob.matrix_world @ _ob.pose.bones["head"].head; _Mw = _bo.matrix_world
                _nose[_rn] = min((_Mw @ v.co for v in _mb.vertices), key=lambda q: (q - _tg).length); _eb.to_mesh_clear()
            for _rn, _bn, _on in _pairs:
                _rg = bpy.data.objects[_rn]; _hd = _rg.pose.bones["head"]; _sp = _rg.pose.bones["spine"]
                _na = _rg.matrix_world.inverted() @ _nose[_rn]; _pl = _hd.matrix.inverted() @ _na
                _hd.rotation_mode = 'QUATERNION'; _hd.rotation_quaternion = Quaternion((1, 0, 0, 0))
                for _ in range(60):
                    bpy.context.view_layer.update(); _h0 = _sp.head.copy(); _q = ((_hd.matrix @ _pl) - _h0).rotation_difference(_na - _h0)
                    if _q.angle < 1e-5:
                        break
                    _Ms = _sp.matrix.copy(); _sp.matrix = Matrix.Translation(_h0) @ _q.to_matrix().to_4x4() @ Matrix.Translation(-_h0) @ _Ms
                bpy.context.view_layer.update()
                if f % 24 == 1 or f == (FR[0] if FR else 1):
                    print("HEAD2SPINE", s["id"], f, _rn, "spine %.1f deg" % math.degrees(_sp.matrix_basis.to_quaternion().angle),
                          "nose err %.4f" % ((_hd.matrix @ _pl) - _na).length, flush=True)
        sc.render.filepath = f"{d}/f{f:04d}.png"
        _t5 = _tm.time()
        if os.environ.get("PROBE"):                                      # what is at these pixels? "x,y;x,y" in output pixels:
            from bpy_extras.view3d_utils import region_2d_to_vector_3d      # every surface along the ray (object + instance source)
            bpy.context.view_layer.update(); _dgp = bpy.context.evaluated_depsgraph_get(); _cam = sc.camera
            _fr4 = [_cam.matrix_world @ v for v in _cam.data.view_frame(scene=sc)]   # top-right, bottom-right, bottom-left, top-left
            _W_, _H_ = sc.render.resolution_x, sc.render.resolution_y
            for _px in os.environ["PROBE"].split(";"):
                _x, _y = (float(v) for v in _px.split(",")); _u, _v = _x / _W_, _y / _H_
                _top = _fr4[3].lerp(_fr4[0], _u); _bot = _fr4[2].lerp(_fr4[1], _u); _pt = _top.lerp(_bot, _v)
                _o3 = _cam.matrix_world.translation.copy(); _d3 = (_pt - _o3).normalized(); _hits = []
                for _ in range(10):
                    _h = sc.ray_cast(_dgp, _o3, _d3, distance=400.0)
                    if not _h[0]:
                        break
                    _hits.append((_h[4].name, round((_h[1] - _cam.matrix_world.translation).length, 3), tuple(round(v, 2) for v in _h[1]), tuple(round(v, 2) for v in _h[5].translation)))
                    _o3 = _h[1] + _d3 * 0.002
                print("PROBE", f, (_x, _y), _hits[:4], flush=True)
        if LOOK3_ON:
            look3_expose(s, f)
        bpy.ops.render.render(write_still=True)
        if os.environ.get("LOOKVAR"):                                    # lookdev: the same render saved through other AgX looks /
            _vs = sc.view_settings; _keep = (_vs.look, _vs.exposure)     # exposures ("look:ev_offset,look:ev_offset"), no re-render
            for _lv in os.environ["LOOKVAR"].split(","):
                _lk, _eo = _lv.rsplit(":", 1)
                try:
                    _vs.look = _lk; _vs.exposure = _keep[1] + float(_eo)
                    bpy.data.images["Render Result"].save_render(filepath=f"{d}/f{f:04d}_{_lk.replace('AgX - ', '').replace(' ', '')}{_eo}.png", scene=sc)
                except Exception as _e:
                    print("LOOKVAR failed", _lv, _e, flush=True)
            _vs.look, _vs.exposure = _keep
        if _PR:
            _t6 = _tm.time(); print(f"PROF f{f} pre {_t1-_t0:.2f} tod {_t2-_t1:.2f} mid {_t3-_t2:.2f} frame_set {_t4-_t3:.2f} life {_t5-_t4:.2f} render {_t6-_t5:.2f}", flush=True)
            for _k in range(int(os.environ.get("REPEAT", "0"))):          # the same frame again, nothing changed
                _t7 = _tm.time(); bpy.ops.render.render(write_still=False); print(f"PROF repeat {_k} {_tm.time()-_t7:.2f}", flush=True)
    print("ANIM", s["id"], n, "frames", flush=True)
    if wk and naiwa.animation_data:
        naiwa.animation_data.action = None
cam.rotation_mode = 'XYZ'; sc.camera = cam
