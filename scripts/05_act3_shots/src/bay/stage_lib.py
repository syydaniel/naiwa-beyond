"""Shared staging helpers for the storyboard (b30) and the animatic (b40): ground / water heights, ship parking (hatch
toward the pond, gear on the ground), flying ships, hatch frame and ramp steps, cast placement, camera placement
(pos / tgt with heights above ground or water, hatch-relative, look-at presets), focus distance ignoring volumes.
Needs: bpy, json, math, Vector, Matrix, sc, ST (staging.json), tod.py exec'd (dir_azel, PLANET_AZ / EL)."""
terr = bpy.data.objects["BAY_Terrain"]; bed = bpy.data.objects.get("BAY_PondBed"); water = bpy.data.objects.get("BAY_PondWater")
P = ST["POND"]


def ground(x, y):
    dg = bpy.context.evaluated_depsgraph_get(); best = None
    for o in (terr, bed, bpy.data.objects.get("BAY_FallPoolLip"), bpy.data.objects.get("BAY_PondLip")):   # (+ the pool / pond banks)
        if o is None:
            continue
        hit, pos, *_ = o.evaluated_get(dg).ray_cast(Vector((x, y, 900)) - o.location, Vector((0, 0, -1)))
        if hit:
            z = pos.z + o.location.z; best = z if best is None else max(best, z)
    return best if best is not None else 0.0


def surface(x, y):
    """the ground, or the water surface where the ground is under water (the pond disc at its current stage, the lagoon)"""
    g = ground(x, y)
    if water is not None and math.hypot(x - P["x"], y - P["y"]) < water.scale[0] and g < P["surface_z"]:
        g = P["surface_z"]
    return max(g, 0.0)


def pt(p, absolute=False):
    if absolute:
        return Vector(p)
    x, y, h = p
    return Vector((x, y, surface(x, y) + h))


RIG = {k: bpy.data.objects[f"BAY_RIG_{k}"] for k in ("L3_Ship_Closed", "L3_Ship_Open", "GP25_Closed", "GP25_Open", "AR10_Mothership_Owned")}


_HELPERS = ("HatchCut", "CabinBox", "EmblemL", "EmblemR")


def show_coll(cn, vis):
    """show / hide a collection for render; boolean cutters and other helpers (wire display, the hatch cutter box, the
    hidden cabin box, the unused emblem planes) always stay hidden: rendered, they put a box around the doorway"""
    for o in list(bpy.data.collections[cn].all_objects):
        helper = o.display_type in ('WIRE', 'BOUNDS') or o.name.endswith(_HELPERS)
        o.hide_render = (not vis) or helper


def under_rig(o, rig):
    p = o.parent
    while p is not None:
        if p == rig:
            return True
        p = p.parent
    return False


def lowest_offset(cn, rig):
    """rig z minus the lowest point of the ship's meshes (so the gear can be set on the ground)"""
    rig.matrix_world = Matrix.Identity(4); bpy.context.view_layer.update()
    zs = [(o.matrix_world @ Vector(b)).z for o in bpy.data.collections[cn].all_objects if o.type == 'MESH' and under_rig(o, rig) for b in o.bound_box]
    return -min(zs) if zs else 0.0


OFF = {k: lowest_offset(k, RIG[k]) for k in ("L3_Ship_Closed", "L3_Ship_Open", "GP25_Closed", "GP25_Open")}
print("ship ground offsets", {k: round(v, 2) for k, v in OFF.items()})


def hatch_rot(x, y):
    """rotation about z so the hatch (local -X) faces the pond"""
    az = math.atan2(P["x"] - x, P["y"] - y)
    return math.atan2(-math.cos(az), -math.sin(az))


def park(rig_key, x, y):
    rig = RIG[rig_key]; th = hatch_rot(x, y)
    rig.matrix_world = Matrix.Translation(Vector((x, y, ground(x, y) + OFF[rig_key]))) @ Matrix.Rotation(th, 4, 'Z')


def fly(rig_key, spec):
    x, y, z, hd = spec
    RIG[rig_key].matrix_world = Matrix.Translation(Vector((x, y, z))) @ Matrix.Rotation(-math.radians(hd), 4, 'Z')


def hatch_frame(rig):
    M = rig.matrix_world; R3 = M.to_3x3().normalized()
    H = M @ Vector((-1.91, 2.0, 0.7)); u = (R3 @ Vector((-1, 0, 0))).normalized(); v = (R3 @ Vector((0, 1, 0))).normalized()
    return H, u, v, Vector((0, 0, 1))


def step_pos(prefix, k):
    o = bpy.data.objects.get(f"{prefix}{k}")
    if o is None:
        return None
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    c = sum(bb, Vector()) / 8; c.z = max(b.z for b in bb); return c


exec(open(f"{R}/src/bay/rig_fix.py").read())                           # shoulder helper weights + harder joint smoothing
exec(open(f"{R}/src/bay/ship_fix.py").read())                          # emblem only on the hulls, softer airlock spill
exec(open(f"{R}/src/bay/hatchframe_fix.py").read())                    # hatch frames + no flora inside parked landers
_WIND_IDS = {x["id"] for x in SHOTS if x.get("wind")} if "SHOTS" in globals() else set()
if os.environ.get("WIND", "0") == "1" or (os.environ.get("WIND") == "auto" and set((os.environ.get("ONLY") or "").split(",")) & _WIND_IDS):
    exec(open(f"{R}/src/bay/wind_fix.py").read())                       # swaying grass (time-dependent: ~2x slower a frame), only
#                                                                         where it shows (shot key wind=True; WIND=auto)
exec(open(f"{R}/src/bay/clear_fix.py").read())                         # per-shot wedge of tree instances removed (clear=)
exec(open(f"{R}/src/bay/fall_fix.py").read())                          # waterfall look: drifting spray, thin far mist, creek foam
exec(open(f"{R}/src/bay/night_fix.py").read())                         # night key from the giant, glow x2, spores, touch ripples
exec(open(f"{R}/src/bay/nebula_fix.py").read())                        # deep-space nebulae instead of the galactic band
exec(open(f"{R}/src/bay/rain_fix.py").read())                          # rain that falls (the aquatiq generator culls its drops)
_SPRAY_IDS = {x["id"] for x in SHOTS if x.get("spray")} if "SHOTS" in globals() else set()
if os.environ.get("DOWNWASH") == "1" or set((os.environ.get("ONLY") or "").split(",")) & _SPRAY_IDS or "spray" in os.environ.get("SPEC_PATCH", ""):
    exec(open(f"{R}/src/bay/downwash_fix.py").read())                   # lander downwash spray (shot key spray=<rig>)
_FALL_IDS = {x["id"] for x in SHOTS if x.get("fall_mist")} if "SHOTS" in globals() else set()
if os.environ.get("POOLLIP") == "1" or set((os.environ.get("ONLY") or "").split(",")) & _FALL_IDS or "fall_mist" in os.environ.get("SPEC_PATCH", ""):
    exec(open(f"{R}/src/bay/poollip_fix.py").read())                    # a bank round the plunge pool (else it floats over the sand)
_POND_IDS = {x["id"] for x in SHOTS if x.get("pond") is not None} if "SHOTS" in globals() else set()
_LIP_IDS = {x["id"] for x in SHOTS if x.get("pondlip")} if "SHOTS" in globals() else set()   # shot key pondlip=True (B10)
if (os.environ.get("PONDLIP", "0") == "1" and (set((os.environ.get("ONLY") or "").split(",")) & _POND_IDS or "'pond'" in os.environ.get("SPEC_PATCH", ""))) \
        or set((os.environ.get("ONLY") or "").split(",")) & _LIP_IDS:
    os.environ["LIP_TARGET"] = "pond"
    exec(open(f"{R}/src/bay/poollip_fix.py").read())                    # a bank round the lotus pond (its disc floats over the lower SE bank, D2)
    os.environ["LIP_TARGET"] = "fall"
    if os.environ.get("LIPFLORA") == "1" or any(x.get("pondlip") == "flora" for x in SHOTS if x["id"] in set((os.environ.get("ONLY") or "").split(","))):
        lip_flora()                                                      # B10: plants on the bank too
exec(open(f"{R}/src/bay/lotus_stalk_fix.py").read())                   # flowers / buds / pods centred on their stalks
_AC = {}; exec(open(f"{R}/src/bay/arm_clear.py").read(), _AC)        # arms pushed out of the torso after posing
# flora_lib's interaction bend uses Rotate Instances in object space with no pivot, so every bent plant turns about
# the WORLD ORIGIN, not its own base: tufts under a lander's downwash (r 18 m) or beside a character (r 0.75 m) are
# flung tens of metres into the air. Runtime fix: pivot = the instance's own position.
_PVF = 0
for _ng in (bpy.data.node_groups if os.environ.get("NOPIVOTFIX") != "1" else []):   # NOPIVOTFIX=1: no pivot fix (comparison tests)
    for _nd in list(_ng.nodes):
        if _nd.bl_idname == "GeometryNodeRotateInstances" and not _nd.inputs["Local Space"].default_value \
                and not _nd.inputs["Pivot Point"].is_linked:
            _ps = _ng.nodes.new("GeometryNodeInputPosition"); _ng.links.new(_ps.outputs[0], _nd.inputs["Pivot Point"]); _PVF += 1
print("pivot fix: interaction bends now pivot at each plant's base:", _PVF, "nodes", flush=True)
# the lotus flowers' petals read as folded paper in the close-ups (E2 / E4: hard creases where the 'open' shape key
# bends the petals over too few edge loops): a subdivision before the solidify, render level 2 (env NOFLOWERSUB=1: off)
if os.environ.get("NOFLOWERSUB") != "1":
    _nfs = 0
    for _fo in bpy.data.objects:
        if _fo.name.startswith("LP_LotusFlower") and _fo.type == 'MESH' and not any(m.type == 'SUBSURF' for m in _fo.modifiers):
            _ss = _fo.modifiers.new("petal_smooth", 'SUBSURF'); _ss.levels = 1
            _ss.render_levels = 2 if _fo.name == "LP_LotusFlower" else 1          # the hero flower 2, the full pond's 1
            while _fo.modifiers.find("petal_smooth") > 0:
                bpy.ops.object.modifier_move_up({"object": _fo}, modifier="petal_smooth") if False else _fo.modifiers.move(_fo.modifiers.find("petal_smooth"), 0)
            _nfs += 1
    print("flower subsurf:", _nfs, "flowers", flush=True)
# the petal veins (lotus.py: BANDS lines at full strength) read as ribbed paper in the close-ups: softer (x0.45),
# a little irregular (their strength breaks up along the petal); env NOVEINFIX=1: off
_pm = bpy.data.materials.get("BAY_LotusPetalMat")
if _pm is not None and _pm.use_nodes and os.environ.get("NOVEINFIX") != "1" and not _pm.get("veinfix"):
    _nt = _pm.node_tree
    _mx = next((n for n in _nt.nodes if n.bl_idname == "ShaderNodeMix" and getattr(n, "blend_type", "") == 'MULTIPLY' and n.inputs[0].is_linked), None)
    if _mx is not None:
        _src = _mx.inputs[0].links[0].from_socket
        _uv = next((n for n in _nt.nodes if n.bl_idname == "ShaderNodeUVMap"), None)
        _nz = _nt.nodes.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 6.0; _nz.inputs["Detail"].default_value = 2.0
        if _uv is not None:
            _nt.links.new(_uv.outputs[0], _nz.inputs["Vector"])
        _m1 = _nt.nodes.new("ShaderNodeMath"); _m1.operation = 'MULTIPLY'; _nt.links.new(_src, _m1.inputs[0]); _nt.links.new(_nz.outputs["Fac"], _m1.inputs[1])
        _m2 = _nt.nodes.new("ShaderNodeMath"); _m2.operation = 'MULTIPLY'; _nt.links.new(_m1.outputs[0], _m2.inputs[0]); _m2.inputs[1].default_value = 0.9
        _nt.links.new(_m2.outputs[0], _mx.inputs[0]); _pm["veinfix"] = True
        print("vein fix: petal veins softened", flush=True)



naiwa = bpy.data.objects["Naiwa_Rig"]; grandpa = bpy.data.objects["Grandpa_Rig"]
_pz = {}; exec(open(f"{R}/src/bay/poses.py").read(), _pz)
POSES = {k: _pz[k] for k in ("reset", "crouch", "kneel", "sit", "carry", "look", "walk", "reach", "_set_rot", "drink")}
for _rg in (naiwa, grandpa):                                             # stills: no leftover actions on the rigs
    if _rg.animation_data:
        _rg.animation_data.action = None
cam = bpy.data.objects["BAY_ShotCam"]; cd = cam.data; sc.camera = cam
cd.clip_start = 0.05; cd.clip_end = 200000; cd.type = 'PERSP'; cd.sensor_width = 36.0


def sync_interactors():
    """move the interaction empties onto their characters' hips / landers (one depsgraph update, not one per pose step)"""
    for io in bpy.data.collections["BAY_INTERACT"].objects if bpy.data.collections.get("BAY_INTERACT") else []:
        tg = bpy.data.objects.get(io.get("follows", ""))
        if tg is None:
            continue
        b = io.get("bone", "")
        nl = (tg.matrix_world @ tg.pose.bones[b].head) if b and tg.type == 'ARMATURE' else tg.matrix_world.translation
        if (nl - io.location).length > 0.01:                             # only real moves trigger the meadow update
            io.location = nl


def plant_feet(rig):
    """poses assume flat ground at the rig origin: lower the body to the downhill foot and lift each foot's IK target
    onto the real ground under it (the uphill knee bends): no sunk or floating feet on slopes (b35 checks it)"""
    bpy.context.view_layer.update()
    s6 = rig.matrix_world.to_scale()[2]; o = rig.matrix_world.translation.copy(); g0 = ground(o.x, o.y)
    d = {}
    for side in ("L", "R"):
        wp = rig.matrix_world @ rig.pose.bones[f"leg_ik.{side}"].head
        d[side] = ground(wp.x, wp.y) - g0
    low = min(0.0, min(d.values()))
    rig.location.z += low
    bpy.context.view_layer.update()
    for side in ("L", "R"):
        pb = rig.pose.bones[f"leg_ik.{side}"]
        M = pb.matrix.copy(); M.translation.z += (d[side] - low) / s6; pb.matrix = M
    bpy.context.view_layer.update()


def place_actor(rig, coll, spec):
    if not spec:
        show_coll(coll, False); return
    show_coll(coll, True)
    if "pos" in spec:
        x, y = spec["pos"]; rig.location = (x, y, ground(x, y)); yaw = spec.get("yaw", 180)
    elif "hatch" in spec or "gp_hatch" in spec:
        rg = RIG["L3_Ship_Open"] if "hatch" in spec else RIG["GP25_Open"]
        H, u, v, w = hatch_frame(rg); d, sd = spec.get("hatch", spec.get("gp_hatch"))
        st = step_pos("L3_Open_step" if "hatch" in spec else "GP25_Open_L3_Open_step", 0)
        p = H - u * d + v * sd; p.z = st.z if st else H.z - 0.7; rig.location = p
        yaw = math.degrees(math.atan2(u.x, u.y)) % 360
    else:
        k = spec.get("hatch_step", spec.get("gp_step"))
        p = step_pos("L3_Open_step" if "hatch_step" in spec else "GP25_Open_L3_Open_step", k)
        rg = RIG["L3_Ship_Open"] if "hatch_step" in spec else RIG["GP25_Open"]
        H, u, v, w = hatch_frame(rg); rig.location = p if p is not None else H; yaw = math.degrees(math.atan2(u.x, u.y)) % 360
    rig.rotation_euler = (0, 0, math.radians(180.0 - yaw))
    bpy.context.view_layer.update()
    pose = spec.get("pose", "stand")                                     # poses.py: stand / crouch / kneel / sit / carry
    if pose == "crouch":
        POSES["crouch"](rig, spec.get("amt", 1.0), spec.get("hands", "mouth"))
    elif pose == "kneel":
        POSES["kneel"](rig, spec.get("lean", 0.6))
    elif pose == "sit":
        POSES["sit"](rig, *spec.get("seat", (-0.03, -0.02, -0.03)))
    elif pose == "carry":
        POSES["carry"](rig)
    elif pose == "drink":
        POSES["drink"](rig, spec.get("bend", 1.0))
    else:
        POSES["reset"](rig)
    # fingers: Grandpa grips the stick (hand.R, the stick's parent; an open hand has the stick through its palm) and both
    # characters' free hands relax (the rest pose splays them). The Act 1 rig convention (actor.fingers: rotate about
    # local X by -curl * k). Switched on by the flag file work/bay/fingers_on or env FINGERS=1.
    if (os.path.exists(f"{R}/work/bay/fingers_on") or os.environ.get("FINGERS") == "1") and spec.get("fingers", True):
        _isg = rig.name.startswith("Grandpa")
        _curl = dict(spec.get("curl", {"R": 78.0 if _isg else 18.0, "L": 22.0 if _isg else 18.0}))
        for _sd, _c in _curl.items():
            for _fn, _k in (("f_index", 1.0), ("f_middle", 1.05), ("f_ring", 0.95), ("f_thumb", 0.6)):
                _pb = rig.pose.bones.get(f"{_fn}.{_sd}")
                if _pb is not None:
                    _pb.rotation_mode = 'QUATERNION'; _pb.rotation_quaternion = Quaternion(Vector((1, 0, 0)), math.radians(-_c * _k))
        bpy.context.view_layer.update()
    if spec.get("hands_ik"):                                             # (x, y, z) offsets of the hand IK targets, x mirrored
        hx, hy, hz = spec["hands_ik"]                                    # (E6: without them sitting hands sink into the belly
        for s_, sx_ in (("L", 1), ("R", -1)):                            # and clear_arms pushes one arm out into the air)
            _pb = rig.pose.bones.get(f"hand_ik.{s_}")
            if _pb is not None:
                _pb.location = (hx * sx_, hy, hz)
        bpy.context.view_layer.update()
    if spec.get("hands_at") == "seat":                                   # E6: both hands on the step beside the hips
        _bd = bpy.data.objects.get("Naiwa_Body" if rig.name.startswith("Naiwa") else "Grandpa_Body")   # (a hand placed by the pose alone sinks into the chest),
        if _bd is not None:                                              # measured on the evaluated body
            bpy.context.view_layer.update()
            _sv = [(m, m.show_viewport) for m in _bd.modifiers if m.type == 'SUBSURF']
            for m, _ in _sv:
                m.show_viewport = False
            _dgb = bpy.context.evaluated_depsgraph_get(); _evb = _bd.evaluated_get(_dgb); _meb = _evb.to_mesh()
            _W = _bd.matrix_world; _vs = [_W @ v.co for v in _meb.vertices]; _evb.to_mesh_clear()
            for m, v in _sv:
                m.show_viewport = v
            _R3 = rig.matrix_world.to_3x3().normalized(); _C = rig.matrix_world.translation.copy()
            _side = (_R3 @ Vector((1.0, 0.0, 0.0))).normalized(); _fwd = (_R3 @ Vector((0.0, -1.0, 0.0))).normalized()
            _zs = min(v.z for v in _vs); _band = [v for v in _vs if _zs + 0.06 < v.z < _zs + 0.30]
            _hp = spec.get("hands_at_off", (0.05, 0.02, 0.05))           # (out from the body, forward, up from its lowest point)
            for _sd, _sg in (("L", 1.0), ("R", -1.0)):
                _w = max(((v - _C).dot(_side) * _sg for v in _band), default=0.3)
                _pt = _C + _side * (_sg * (_w + _hp[0])) + _fwd * _hp[1]; _pt.z = _zs + _hp[2]
                POSES["reach"](rig, _sd, _pt)
            bpy.context.view_layer.update()
            print("HANDS at the seat: half width", round(_w, 3), "lowest z", round(_zs, 3), flush=True)
    if "pos" in spec:
        plant_feet(rig)
    rc_ = spec.get("reach")                                              # ("R", (x, y, h above ground)) or ("R", "naiwa_head")
    if isinstance(rc_, (tuple, list)):
        side, tgt_ = rc_
        if tgt_ == "naiwa_head":
            wp = naiwa.matrix_world.translation + Vector((0, 0, 1.0))
        else:
            wp = Vector((tgt_[0], tgt_[1], surface(tgt_[0], tgt_[1]) + tgt_[2]))
        bpy.context.view_layer.update(); POSES["reach"](rig, side, wp)
    body = bpy.data.objects.get("Naiwa_Body" if rig.name.startswith("Naiwa") else "Grandpa_Body")
    _ca = spec.get("clear_arms", True)                                   # True / False / "L" / "R" / ("L", "R")
    if body is not None and _ca:
        rep = _AC["clear_arms"](rig, body, margin=spec.get("clear_margin", 0.004),
                                sides=tuple(_ca) if isinstance(_ca, (str, list, tuple)) else ("L", "R"))
        print("ARMS", rig.name, rep, flush=True)
    hd = spec.get("hold")                                                # a held object between the hands (D2: a stone)
    if hd:
        src = bpy.data.objects.get(hd["obj"])
        if src is not None:
            bpy.context.view_layer.update()
            ML = rig.matrix_world @ rig.pose.bones["hand.L"].head; MR = rig.matrix_world @ rig.pose.bones["hand.R"].head
            ho = bpy.data.objects.new(f"HOLD_{src.name}", src.data); sc.collection.objects.link(ho)
            R3 = rig.matrix_world.to_3x3().normalized()
            ho.location = (ML + MR) / 2 + R3 @ Vector(hd.get("off", (0.0, 0.0, 0.0)))
            if hd.get("hand") in ("L", "R"):                                 # one hand (D6: with the hands apart the mid-point
                pb_ = rig.pose.bones[f"hand.{hd['hand']}"]                   # sits in his chest and the twig floats by his face)
                ho.location = rig.matrix_world @ ((pb_.head + pb_.tail) / 2) + R3 @ Vector(hd.get("off", (0.0, 0.0, 0.0)))
            ho.rotation_euler = (math.radians(hd.get("rx", 0.0)), 0, rig.matrix_world.to_euler().z + math.radians(hd.get("rz", 0.0)))
            ho.scale = (hd.get("scale", 0.4),) * 3
            print("HOLD", src.name, "at", tuple(round(v, 2) for v in ho.location), "hands", round((ML - MR).length, 3), flush=True)
    lk = spec.get("look")
    if lk is not None:
        if lk == "planet":
            tgt = rig.matrix_world.translation + dir_azel(PLANET_AZ, PLANET_EL) * 200
        elif isinstance(lk, (tuple, list)) and len(lk) == 3:
            tgt = Vector((lk[0], lk[1], surface(lk[0], lk[1]) + lk[2]))
        else:
            tgt = None
        if tgt is not None:
            POSES["look"](rig, tgt)


SENSOR_H = 36.0 / 2.39                                                    # mm: the 2.39:1 frame on a 36 mm wide sensor
SIZES = {"ECU": 0.14, "CU": 0.34, "MCU": 0.6, "MS": 1.15, "MWS": 1.9, "WS": 3.6, "EWS": 9.0}   # frame height / subject height


def subject(spec):
    """named subjects -> (centre point, height)"""
    s = spec.get("subj", "naiwa")
    if s in ("naiwa", "grandpa"):                                         # close sizes frame the face, wider ones the body
        rg = naiwa if s == "naiwa" else grandpa
        if spec.get("size", "MS") in ("MCU", "CU", "ECU") and "head" in rg.pose.bones:
            return rg.matrix_world @ rg.pose.bones["head"].head + Vector((0, 0, 0.16)), 1.07     # the head bone starts at the neck: eyes ~0.16 m up
        return rg.matrix_world.translation + Vector((0, 0, 0.55 + spec.get("dz", 0.0))), 1.07   # dz: kneeling / sitting
    if s == "both":
        return (naiwa.matrix_world.translation + grandpa.matrix_world.translation) / 2 + Vector((0, 0, 0.55)), 1.6
    if s == "pond":
        return Vector((P["x"], P["y"], P["surface_z"] + 0.3)), 4.0
    if s == "lotus":
        return Vector((P["x"] + 0.2, P["y"] + 0.2, P["surface_z"] + 0.2)), 0.6
    if s == "cascade":                                                    # the waterfall (b28): lip (282,126,36.6), 11 m drop
        return Vector((283.5, 124.5, 31.0)), 13.0
    if s == "l3":
        return RIG["L3_Ship_Open"].matrix_world.translation + Vector((0, 0, 1.5)), 5.0
    if s == "l3fly":
        return RIG["L3_Ship_Closed"].matrix_world.translation + Vector((0, 0, 1.0)), 5.0
    if s == "gp25fly":
        return RIG["GP25_Closed"].matrix_world.translation + Vector((0, 0, 1.0)), 5.0
    x, y, h = s; return pt((x, y, h)), spec.get("hs", 1.07)


def framing(spec, tod):
    """camera from a shot description: subject, size, side (compass azimuth from the subject to the camera, or
    'back' / 'side' / 'front' relative to the sun, + 'turn' degrees), el (camera elevation seen from the subject),
    lens, off = (x, y) where the subject sits in the frame (-0.5..0.5, e.g. (0.17, 0) = on the right third).
    Terrain between camera and subject raises the camera until the view is clear."""
    c, hs = subject(spec); lens = spec.get("lens", 50)
    hf = SIZES[spec.get("size", "MS")] * hs; D = hf * lens / SENSOR_H
    side = spec.get("side", "side")
    if isinstance(side, str):
        saz, sel = sun_azel(tod)
        side = (saz + {"back": 180.0, "side": 90.0, "front": 0.0}[side] + spec.get("turn", 0.0)) % 360.0
    el = spec.get("el", 4.0)
    p = c + dir_azel(side, el) * D
    p.z = max(p.z, surface(p.x, p.y) + spec.get("min_h", 0.35))
    for _ in range(40):                                                    # keep the sightline clear of the terrain
        d = (c - p); hit, hp, *_ = terr.ray_cast(p - terr.location, d.normalized(), distance=max(d.length - hs * 0.6, 0.1))
        if not hit:
            break
        p.z += max(0.25, D * 0.03)
    wf = hf * 2.39; fwd = (c - p).normalized(); right = fwd.cross(Vector((0, 0, 1))).normalized(); up = right.cross(fwd).normalized()
    ox, oy = spec.get("off", (0.0, 0.0))
    t = c - right * (ox * wf) - up * (oy * hf)
    return p, t


LAST = {}


def in_shadow(point, tod):
    """True when the sun is hidden from this point (terrain only): expose for the shadows"""
    az, el = sun_azel(tod)
    if el <= 0.5:
        return True
    d = dir_azel(az, el); hit, *_ = terr.ray_cast(point - terr.location + d * 0.5, d, distance=8000.0)
    return hit


def cam_place(spec, tod=12.0):
    if "frame" in spec:
        p, t = framing(spec["frame"], tod)
        cam.location = p; d = (t - p).normalized(); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cd.lens = spec["frame"].get("lens", 50)
        c, hs = subject(spec["frame"]); LAST["focus"] = (c - p).length; LAST["subject"] = c
        return p, t
    LAST["focus"] = None; LAST["subject"] = None
    if "pos_abs" in spec:
        p = Vector(spec["pos_abs"])
    elif "pos" in spec:
        p = pt(spec["pos"])
    elif "hatch_out" in spec:
        H, u, v, w = hatch_frame(RIG["L3_Ship_Open"]); d, sd, h = spec["hatch_out"]; p = H + u * d + v * sd + w * h
    elif "gp_hatch_out" in spec:
        H, u, v, w = hatch_frame(RIG["GP25_Open"]); d, sd, h = spec["gp_hatch_out"]; p = H + u * d + v * sd + w * h
    look = spec.get("look")
    if "tgt_abs" in spec:
        t = Vector(spec["tgt_abs"])
    elif "tgt" in spec:
        t = pt(spec["tgt"])
    elif look == "planet":                                               # look_el_off: tilt below the giant to keep the actor in frame
        t = p + dir_azel(PLANET_AZ + spec.get("look_az_off", 0.0), PLANET_EL + spec.get("look_el_off", 0.0)) * 100
    elif look == "hatch":
        H, u, v, w = hatch_frame(RIG["L3_Ship_Open"]); t = H + w * 0.1
    elif look == "gp_hatch":
        H, u, v, w = hatch_frame(RIG["GP25_Open"]); t = H + w * 0.2
    elif look == "gp_steps":
        t = step_pos("GP25_Open_L3_Open_step", 4) or hatch_frame(RIG["GP25_Open"])[0]
    else:
        t = p + Vector((0, 1, 0))
    cam.location = p; d = (t - p).normalized(); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cd.lens = spec.get("lens", 35)
    zone = bpy.data.objects.get("BAY_SpriteZone")
    if zone:
        fw = Vector((d.x, d.y, 0)).normalized() if Vector((d.x, d.y)).length > 1e-3 else Vector((0, 1, 0))
        zone.location = Vector((p.x, p.y, 0)) + fw * 22.0; zone.scale = (20, 20, 5)
    return p, t


VOLS = [o for o in sc.objects if o.type == 'VOLUME' or o.name in ("BAY_Mist", "BAY_Atmos")]


def focus(p, t):
    keep = [(o, o.hide_viewport) for o in VOLS]
    for o, _ in keep:
        o.hide_viewport = True
    d = (t - p).normalized(); hit, hp, *_ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), p + d * 0.3, d)
    for o, hv in keep:
        o.hide_viewport = hv
    return min((hp - p).length, 800.0) if hit else (t - p).length





PROP_OBJS = []


def place_props(spec_list):
    """hand-placed hero plants for a shot: [(source object, x, y, scale, yaw deg), ...] at ground height; removed by
    clear_props(). Linked duplicates (no new data)."""
    clear_props()
    for src, x, y, scl, yaw in spec_list or []:
        so = bpy.data.objects.get(src)
        if so is None:
            continue
        po = bpy.data.objects.new(f"SHOTPROP_{src}", so.data); sc.collection.objects.link(po)
        po.location = (x, y, ground(x, y) - 0.04); po.scale = (scl, scl, scl); po.rotation_euler = (0, 0, math.radians(yaw))
        PROP_OBJS.append(po)


def clear_props():
    for po in PROP_OBJS:
        if po.name in bpy.data.objects:
            bpy.data.objects.remove(po, do_unlink=True)
    PROP_OBJS.clear()
