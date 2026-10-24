"""Storyboard stills for Act 3 in the valley scene (shots_v2.py + staging.json): per 'bay' shot set story time (sun, sky
clock, pond stage, mist, bioluminescence), ships, cast and BAY_ShotCam (the flora culls against it), render the first
frame and the end of the move -> work/bay/sb2/SB_<id>_a/_b.png. Not saved. env ONLY=A5,B3 PCT SPP."""
import bpy, json, math, os
from mathutils import Vector, Matrix
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
if bpy.context.window:
    bpy.context.window.scene = sc
exec(open(f"{R}/src/bay/tod.py").read())
exec(open(f"{R}/src/bay/shots_v2.py").read())
ST = json.load(open(f"{R}/work/bay/staging.json"))
OUT = os.environ.get("OUTD", f"{R}/work/bay/sb2"); os.makedirs(OUT, exist_ok=True)
PCT, SPP = int(os.environ.get("PCT", "30")), int(os.environ.get("SPP", "24"))
ONLY = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
exec(open(f"{R}/src/bay/render_profile.py").read()); apply_profile(sc, 'preview')
sc.render.resolution_x, sc.render.resolution_y = 1920, 804
sc.render.resolution_percentage = PCT; sc.cycles.samples = SPP
if os.environ.get("DEVICE"):
    sc.cycles.device = os.environ["DEVICE"]
exec(open(f"{R}/src/bay/stage_lib.py").read())


done = []
for s in SHOTS:
    if s["kind"] != "bay" or (ONLY and s["id"] not in ONLY):
        continue
    set_pond_stage(s.get("pond", 1))
    l3 = s.get("l3"); gp = s.get("gp25"); mo = s.get("mother")
    show_coll("L3_Ship_Closed", l3 == "closed" or isinstance(l3, dict)); show_coll("L3_Ship_Open", l3 == "open")
    park("L3_Ship_Open", ST["L3"]["x"], ST["L3"]["y"]); park("L3_Ship_Closed", ST["L3"]["x"], ST["L3"]["y"])
    if isinstance(l3, dict):
        fly("L3_Ship_Closed", l3["fly"])
    show_coll("GP25_Closed", gp == "closed" or isinstance(gp, dict)); show_coll("GP25_Open", gp == "open")
    park("GP25_Open", ST["GP25"]["x"], ST["GP25"]["y"]); park("GP25_Closed", ST["GP25"]["x"], ST["GP25"]["y"])
    if isinstance(gp, dict):
        fly("GP25_Closed", gp["fly"])
    for ik, spec_ in (("BAY_INT_L3", l3), ("BAY_INT_GP25", gp)):          # downwash when a lander hovers low
        io = bpy.data.objects.get(ik)
        if io:
            low = isinstance(spec_, dict) and spec_["fly"][2] - ground(spec_["fly"][0], spec_["fly"][1]) < 25.0
            io.scale = (18.0, 18.0, 1.0 if low else 0.0)
    sc["bay_flowerglow"] = s.get("glow", 0.0)                            # the first flower's night glow (lotus.py petals)
    fl318 = [o for o in bpy.data.collections["BAY_Lotus_d318"].objects if o.name.startswith("LP_LotusFlower")] if bpy.data.collections.get("BAY_Lotus_d318") else []
    bl = s.get("bloom")
    for fo in fl318:
        if fo.data.shape_keys:
            fo.data.shape_keys.key_blocks["open"].value = bl[0] if bl else 0.0
    wdo = bpy.data.objects.get("BAY_WindDust")                           # blowing sand: day, dry weather only
    if wdo:
        wdo.hide_render = bool(s.get("rain")) or not (6.8 < (s.get("tod") or 12.0) < 18.0)
    rn = bpy.data.objects.get("BAY_Rain")
    if rn:
        rn.hide_render = not s.get("rain")
    show_coll("AR10_Mothership_Owned", bool(mo))
    if mo:
        RIG["AR10_Mothership_Owned"].matrix_world = Matrix.Translation(Vector(mo)) @ Matrix.Translation((-650, 0, 0))
    bpy.context.view_layer.update()
    place_actor(naiwa, "NAIWA", s.get("naiwa")); place_actor(grandpa, "GRANDPA", s.get("grandpa")); sync_interactors()
    place_props(s.get("props"))
    for nm in s.get("hide", []):                                       # per-shot: clear a flora layer that blocks a macro view
        if bpy.data.objects.get(nm):
            bpy.data.objects[nm].hide_render = True; bpy.data.objects[nm].hide_viewport = True   # also out of the focus ray
    show_coll("GLOBE", False)
    bpy.context.view_layer.update()
    for tag, cs, tod in (("a", s.get("cam"), s["tod"]), ("b", s.get("cam2"), s.get("tod2") or s["tod"])):
        if not cs:
            continue
        set_sky_clock(tod, day=s.get("day", 1)); sc["bay_mist"] = s.get("mist", 0.3); set_lotus_day(s.get("day", 1))
        p, t = cam_place(cs, tod); bpy.context.view_layer.update()
        if rn and s.get("rain"):
            rn.location = (p.x, p.y, p.z + 30.0)                        # the rain volume follows the lens
        subj_pt = LAST.get("subject") or t
        ev = s.get("ev", 1.6 if (sun_azel(tod)[1] > 3.0 and in_shadow(subj_pt, tod)) else 0.0)          # expose for the subject (+1.6 EV when it is in shadow and the sun is up)
        set_tod(tod, exposure_bias=ev)
        lz = cs.get("lens") or cs.get("frame", {}).get("lens", 35)
        cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8 if lz >= 65 else (4.0 if lz >= 40 else 8.0)
        cd.dof.focus_distance = LAST["focus"] if LAST.get("focus") else focus(p, t)
        if os.environ.get("SBDEBUG"):
            hd = naiwa.matrix_world @ naiwa.pose.bones["head"].head if "head" in naiwa.pose.bones else naiwa.location
            dg = bpy.context.evaluated_depsgraph_get(); dv = (hd - p); hit, loc, nrm, idx, ob, _ = sc.ray_cast(dg, p, dv.normalized(), distance=dv.length - 0.05)
            print("DIAG", s["id"], tag, "naiwa", tuple(round(v, 2) for v in naiwa.location), "hidden", naiwa.hide_render,
                  "head", tuple(round(v, 2) for v in hd), "cam", tuple(round(v, 2) for v in p), "blocked_by", ob.name if hit else None, flush=True)
            for cn in ("L3_Ship_Closed", "L3_Ship_Open", "GP25_Closed", "GP25_Open", "AR10_Mothership_Owned"):
                vis = [o.name for o in bpy.data.collections[cn].all_objects if not o.hide_render]
                print("VIS", s["id"], cn, len(vis), vis[:3], flush=True)
        sc.render.filepath = f"{OUT}/SB_{s['id']}_{tag}.png"
        bpy.ops.render.render(write_still=True); done.append(f"{s['id']}_{tag}")
        print("SB", s["id"], tag, "tod", tod, "cam", tuple(round(v, 1) for v in p), flush=True)
json.dump(done, open(f"{OUT}/done.json", "w"))
