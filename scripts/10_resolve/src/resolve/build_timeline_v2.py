"""DaVinci Resolve fine cut of NAIWA BEYOND on its own timeline (NAIWA_BEYOND_finecut_v2) in the same project (NAIWA_BEYOND_v1),
built from audio/v8/cut.json (python3 audio/v8/cut.py); the timeline of build_timeline.py stays as it is.
    exec(open("~/Movies/NAIWA_BEYOND/src/resolve/build_timeline_v2.py").read()); result = step_import()
It reuses build_timeline.py (grade, colour groups, shakes, grain) and adds:
  * the cut of cut.json: D2 / D6 / E4b left out, G7 from its source frame 62, black holds (PRO, BLK1 .. BLK5) as gaps on V1
  * re-rendered shots from their own source versions (SRC_OVERRIDE)
  * titles from resolve/titles_v2 (the opening text, the day cards on black, credits on the beat)
  * fades to and from the black holds
  * audio: stereo stems on A1-A4, the 5.1 stems on four 5.1 tracks A5-A8 (muted while the stereo is played), the
    headphone (binaural) master on A9 (muted); with the music split into instrument groups: A1-A10, A11-A14, A15"""
import json, os
R = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R}/src/resolve/build_timeline.py").read())
TL_NAME = "NAIWA_BEYOND_finecut_v2"; TITLES = f"{R}/resolve/titles_v2"
CUTJ = json.load(open(f"{R}/audio/v8/cut.json"))
SRC_OVERRIDE = {"B7b": 3, "B4": 4, "B7": 4, "B8": 4, "E2": 4, "E3": 4, "E4": 4, "G8": 4, "G9": 4}
PICT = [(c["id"], c["n"]) for c in CUTJ["clips"] if c["kind"] != "black"]; SRC_IN = {c["id"]: c["src_in"] for c in CUTJ["clips"]}
START = {c["id"]: c["rec"] for c in CUTJ["clips"]}; BLACK = {c["id"]: (c["rec"], c["n"]) for c in CUTJ["clips"] if c["kind"] == "black"}
FILM_F = CUTJ["film_frames"]; END_F = CUTJ["end_frames"]; CRED_F = END_F - FILM_F
DISSOLVES = {"C1": 16, "D1": 20, "D7": 16, "D8": 16, "E4": 16}                      # cross dissolves at the START of these shots (time jumps)
FADE_IN = {"ACT1": 48, "ACT2": 24, "E1": 16, "G1": 20}                             # out of a black hold (ACT1: a cross dissolve out of the Fusion opening's dusty light)
SKIP_KINDS = {"pro"}                                                                # the opening text is a Fusion composition (opening_fusion.py); the rendered "pro" clip is only a fallback
FADE_OUT = {"D8": 16, "F4": 12, "G1": 16, "G10": 29}                               # into a black hold (ACT1 -> BLK1 is a hard cut: the roar is cut dead)


def key_of(f):
    for k, n in PICT:
        if START[k] <= f < START[k] + n:
            return k
    return None


def step_import(kinds=("picture", "titles", "fx")):
    mp = _mp(); out = {}
    if "picture" in kinds:
        b = _bin("01_Picture"); mp.SetCurrentFolder(b); have = _clips("01_Picture")
        need = [f"{R}/resolve/src_v1/{srcname(k)}" for k, _ in PICT]; miss = [p for p in need if not os.path.exists(p)]
        new = [p for p in need if os.path.exists(p) and os.path.basename(p) not in have]; items = mp.ImportMedia(new) if new else []
        for c in _bin("01_Picture").GetClipList():
            if c.GetClipProperty("Super Scale") != 2:
                c.SetClipProperty("Super Scale", 2)
        out["picture"] = dict(imported=len(items), missing=[os.path.basename(p) for p in miss], total=len(_bin("01_Picture").GetClipList()))
    if "titles" in kinds:
        b = _bin("02_Titles_v2"); mp.SetCurrentFolder(b); have = _clips("02_Titles_v2"); man = json.load(open(f"{TITLES}/manifest.json"))
        new = [m["file"] for m in man if os.path.basename(m["file"]) not in have]; items = mp.ImportMedia(new) if new else []
        for c in _bin("02_Titles_v2").GetClipList():
            if not c.GetName().startswith("credits") and c.GetClipProperty("Alpha mode") != "Premultiplied":
                c.SetClipProperty("Alpha mode", "Premultiplied")
        out["titles"] = dict(imported=len(items), total=len(_bin("02_Titles_v2").GetClipList()))
    if "fx" in kinds:
        b = _bin("03_FX"); mp.SetCurrentFolder(b); have = _clips("03_FX")
        if "grain_v1.mov" not in have:
            mp.ImportMedia([f"{R}/resolve/fx_v1/grain_v1.mov"])
        out["fx"] = len(_bin("03_FX").GetClipList())
    return out


def step_timeline():
    mp = _mp(); tl = _tl()
    if tl is None:
        mp.SetCurrentFolder(mp.GetRootFolder()); tl = mp.CreateEmptyTimeline(TL_NAME); project.SetCurrentTimeline(tl)
    while tl.GetTrackCount("video") < 4:
        tl.AddTrack("video")
    for i, n in enumerate(("Picture", "Text + credits", "Title", "Grain")):
        tl.SetTrackName("video", i + 1, n)
    T0 = tl.GetStartFrame(); pic = _clips("01_Picture"); have = {i.GetStart() for i in (tl.GetItemListInTrack("video", 1) or []) if i.GetType() == "video"}
    info = [{"mediaPoolItem": pic[srcname(k)], "startFrame": HANDLE + SRC_IN[k], "endFrame": HANDLE + SRC_IN[k] + n, "trackIndex": 1, "recordFrame": T0 + START[k], "mediaType": 1}
            for k, n in PICT if srcname(k) in pic and T0 + START[k] not in have]
    its = mp.AppendToTimeline(info) if info else []
    bad = [(i.GetName(), i.GetStart() - T0, i.GetDuration()) for i in its if i.GetDuration() != dict(PICT)[i.GetName().split("_v")[0]] or i.GetStart() - T0 != START[i.GetName().split("_v")[0]]]
    return dict(added=len(its), on_v1=len([i for i in tl.GetItemListInTrack("video", 1) if i.GetType() == "video"]), expected=len(PICT), bad=bad, T0=T0, missing=[srcname(k) for k, _ in PICT if srcname(k) not in pic])


def step_titles():
    mp = _mp(); tl = _tl(); T0 = tl.GetStartFrame(); tit = _clips("02_Titles_v2"); man = json.load(open(f"{TITLES}/manifest.json")); out = {}
    have2 = {i.GetStart() for i in (tl.GetItemListInTrack("video", 2) or [])}; have3 = {i.GetStart() for i in (tl.GetItemListInTrack("video", 3) or [])}; info = []
    for m in man:
        if m["kind"] in SKIP_KINDS:
            continue
        c = tit[os.path.basename(m["file"])]; tr = 3 if m["kind"] in ("title", "open") else 2
        if T0 + m["start_frame"] in (have3 if tr == 3 else have2):
            continue
        info.append({"mediaPoolItem": c, "startFrame": 0, "endFrame": m["frames"], "trackIndex": tr, "recordFrame": T0 + m["start_frame"], "mediaType": 1})
    its = mp.AppendToTimeline(info) if info else []
    out["added"] = len(its); out["bad"] = [(i.GetName(), i.GetStart() - T0, i.GetDuration()) for i in its if i.GetDuration() <= 0]
    out["v2"] = len(tl.GetItemListInTrack("video", 2) or []); out["v3"] = len(tl.GetItemListInTrack("video", 3) or []); return out


def step_opening():
    """the opening: the black plate with the Fusion composition on V1 (0 - 288, see opening_fusion.py: build_opening() fills it) and the dust plate on V3 in
    Screen mode over the text and the first seconds of the picture (0 - 432)"""
    mp = _mp(); tl = _tl(); T0 = tl.GetStartFrame(); b = _bin("03_FX"); mp.SetCurrentFolder(b); have = _clips("03_FX"); out = {}
    new = [f"{R}/resolve/fx_v1/{n}" for n in ("black_plate_v1.mov", "dust_plate_v1.mov") if n not in have]
    if new:
        mp.ImportMedia(new); have = _clips("03_FX")
    v1 = {i.GetStart() - T0: i for i in (tl.GetItemListInTrack("video", 1) or [])}; v3 = {i.GetStart() - T0: i for i in (tl.GetItemListInTrack("video", 3) or [])}
    if 0 not in v1:
        mp.AppendToTimeline([{"mediaPoolItem": have["black_plate_v1.mov"], "startFrame": 0, "endFrame": 288, "trackIndex": 1, "recordFrame": T0, "mediaType": 1}])
    if 0 not in v3:
        its = mp.AppendToTimeline([{"mediaPoolItem": have["dust_plate_v1.mov"], "startFrame": 0, "endFrame": 432, "trackIndex": 3, "recordFrame": T0, "mediaType": 1}])
        out["dust"] = [(i.GetName(), i.GetStart() - T0, i.GetDuration()) for i in its]
    d = {i.GetStart() - T0: i for i in tl.GetItemListInTrack("video", 3)}[0]
    out["screen"] = d.SetProperty("CompositeMode", resolve.COMPOSITE_SCREEN); out["mode"] = d.GetProperty("CompositeMode")
    it = {i.GetStart() - T0: i for i in tl.GetItemListInTrack("video", 1)}[0]; out["fusion_comps"] = it.GetFusionCompCount(); return out


def step_transitions():
    tl = _tl(); T0 = tl.GetStartFrame(); out = {}
    items = {i.GetStart() - T0: i for i in tl.GetItemListInTrack("video", 1) if i.GetType() == "video"}
    trans = [i.GetStart() - T0 for i in tl.GetItemListInTrack("video", 1) if i.GetType() == "transition"]
    def has(f0, f1): return any(f0 <= s <= f1 for s in trans)
    for k, d in DISSOLVES.items():
        f = START[k]
        if f not in items:
            out[k] = "shot not on the timeline yet"; continue
        if not has(f - d, f + 2):
            t = items[f].AddTransition({"type": "Cross Dissolve", "category": "simple", "position": "start", "alignment": "center", "duration": d}); out[k] = (t.GetStart() - T0 - f, t.GetDuration()) if t else None
    for k, d in FADE_IN.items():
        f = START[k]
        if f not in items:
            out["in_" + k] = "shot not on the timeline yet"; continue
        if not has(f - 1, f + 2):
            t = items[f].AddTransition({"type": "Cross Dissolve", "category": "simple", "position": "start", "alignment": "right", "duration": d}); out["in_" + k] = t.GetDuration() if t else None
    for k, d in FADE_OUT.items():
        n = dict(PICT)[k]; f = START[k] + n; last = max((s for s in items if START[k] <= s < f), default=None)
        if last is not None and not has(f - d - 2, f):
            t = items[last].AddTransition({"type": "Cross Dissolve", "category": "simple", "position": "end", "alignment": "left", "duration": d}); out["out_" + k] = t.GetDuration() if t else None
    out["transitions_on_v1"] = len([i for i in tl.GetItemListInTrack("video", 1) if i.GetType() == "transition"]); return out


def step_grade(only=None):
    """as in build_timeline.py, but the wall of prints at the end (black_plate_long: already graded stills) gets no grade"""
    tl = _tl(); T0 = tl.GetStartFrame(); out = {"lut": 0, "cdl": {}}
    for i in tl.GetItemListInTrack("video", 1):
        if i.GetType() != "video" or i.GetName().startswith("black_plate_long"):
            continue
        k = key_of(i.GetStart() - T0)
        if only and k not in only:
            continue
        g = i.GetNodeGraph()
        if g.GetLUT(1) != LUT:
            out["lut"] += 1 if g.SetLUT(1, LUT) else 0
        c = cdl_for(k)
        if c:
            out["cdl"][k] = i.SetCDL(c)
    return out


def step_groups():
    """as in build_timeline.py (colour groups by kind of scene: lens in the pre-clip node, scene colour in the post-clip node); the Fusion opening (no shot key) stays out of the groups"""
    tl = _tl(); T0 = tl.GetStartFrame(); groups = {g.GetName(): g for g in (project.GetColorGroupsList() or [])}; out = {"assigned": {}, "luts": {}}
    for n in GROUPS:
        if n not in groups:
            groups[n] = project.AddColorGroup(n)
    for i in tl.GetItemListInTrack("video", 1):
        k = key_of(i.GetStart() - T0) if i.GetType() == "video" else None
        if k is None:
            continue
        n = group_of(k); cur = i.GetColorGroup()
        if cur is None or cur.GetName() != n:
            i.AssignToColorGroup(groups[n])
        out["assigned"][n] = out["assigned"].get(n, 0) + 1
    for n, (lens, look) in GROUPS.items():
        pre, post = groups[n].GetPreClipNodeGraph(), groups[n].GetPostClipNodeGraph()
        a = pre.SetLUT(1, f"MCP/naiwa_lens_{lens}.dctl") if pre.GetLUT(1) != f"MCP/naiwa_lens_{lens}.dctl" else True
        b = post.SetLUT(1, f"MCP/naiwa_look_{look}.dctl") if post.GetLUT(1) != f"MCP/naiwa_look_{look}.dctl" else True
        out["luts"][n] = (a, b)
    return out


def step_markers():
    tl = _tl(); n = 0; have = tl.GetMarkers() or {}
    for k, f in START.items():
        if f in have:
            continue
        col = "Red" if k in ("ACT1", "ACT2", "A1") else ("Yellow" if k in BLACK else "Blue")
        n += 1 if tl.AddMarker(f, col, {"ACT1": "ACT 1", "ACT2": "ACT 2"}.get(k, k), {"A1": "ACT 3 starts"}.get(k, ""), 1) else 0
    if FILM_F not in have:
        tl.AddMarker(FILM_F, "Green", "credits", "", 1)
    return dict(added=n, total=len(tl.GetMarkers() or {}))


def step_audio(name="final"):
    """audio/v8/out/<name>: stereo stems on A1-A4 (stereo tracks), 5.1 stems on A5-A8 (5.1 tracks), the binaural master on
    A9. The items on the tracks and the media that are not in the plan are removed first (a new mix must come from a new folder name)."""
    mp = _mp(); tl = _tl(); T0 = tl.GetStartFrame(); b = _bin("04_Audio_v2"); mp.SetCurrentFolder(b); out = {}; base = f"{R}/audio/v8/out/{name}"
    GROUPS = (("piano", "piano"), ("strings", "strings"), ("brass", "brass"), ("choir", "chorus"), ("vocal", "song vocals"), ("colour", "harp"), ("percussion", "percussion"))
    music = [("stereo", f"MX_{g}", "stereo", f"Music: {lab}") for g, lab in GROUPS] if os.path.exists(f"{base}/stereo/MX_piano.wav") else [("stereo", "MX", "stereo", "Music (stereo)")]
    # (the music's instrument groups sit on their own tracks so the music can be refined in DaVinci; together they are exactly the MX stem)
    plan = [("stereo", "DX", "stereo", "Dialogue (stereo)")] + music + [("stereo", s, "stereo", f"{lab} (stereo)") for s, lab in (("FX", "Effects"), ("AMB", "Ambience"))] + \
           [("51", s, "5.1", f"{lab} (5.1)") for s, lab in (("DX", "Dialogue"), ("MX", "Music"), ("FX", "Effects"), ("AMB", "Ambience"))] + [("binaural", "master", "stereo", "Headphone spatial master")]
    files = [f"{base}/{d}/{s}.wav" for d, s, _, _ in plan]
    for i in range(1, tl.GetTrackCount("audio") + 1):
        old = tl.GetItemListInTrack("audio", i) or []
        if old:
            tl.DeleteClips(old, False)
    for i, (d, s, kind, lab) in enumerate(plan):
        if tl.GetTrackCount("audio") < i + 1:
            tl.AddTrack("audio", kind)
        elif tl.GetTrackSubType("audio", i + 1) != kind:
            out.setdefault("wrong_type", []).append((i + 1, tl.GetTrackSubType("audio", i + 1), kind))
        tl.SetTrackName("audio", i + 1, lab)
    stale = [c for c in b.GetClipList() if c.GetClipProperty("File Path") not in files]
    if stale:
        mp.DeleteClips(stale)
    have = {c.GetClipProperty("File Path"): c for c in b.GetClipList()}; new = [p for p in files if p not in have and os.path.exists(p)]
    if new:
        mp.ImportMedia(new)
    have = {c.GetClipProperty("File Path"): c for c in b.GetClipList()}
    info = [{"mediaPoolItem": have[p], "startFrame": 0, "endFrame": END_F, "trackIndex": i + 1, "recordFrame": T0, "mediaType": 2} for i, p in enumerate(files) if p in have]
    its = []
    for inf in info:                                                    # one at a time: a clip that cannot be placed must not take the others with it
        its += mp.AppendToTimeline([inf]) or []
    out["items"] = [(i.GetName(), (i.GetStart() or 0) - T0, i.GetDuration()) for i in its]
    for i, (d, s, kind, lab) in enumerate(plan):                         # the stereo stems play; the others are there to be switched to
        tl.SetTrackEnable("audio", i + 1, d == "stereo")
    out["tracks"] = [(i, tl.GetTrackName("audio", i), tl.GetTrackSubType("audio", i), tl.GetIsTrackEnabled("audio", i)) for i in range(1, tl.GetTrackCount("audio") + 1)]
    return out


def step_titles_refresh(prefix="sub"):
    mp = _mp(); tl = _tl(); man = {os.path.basename(m["file"]) for m in json.load(open(f"{TITLES}/manifest.json"))}; out = {}
    old = [i for t in (2, 3) for i in (tl.GetItemListInTrack("video", t) or []) if i.GetName().startswith(prefix) and i.GetName() not in man]
    out["removed_items"] = len(old)
    if old:
        tl.DeleteClips(old, False)
    stale = [c for c in _bin("02_Titles_v2").GetClipList() if c.GetName().startswith(prefix) and c.GetName() not in man]
    out["removed_media"] = len(stale)
    if stale:
        mp.DeleteClips(stale)
    out["import"] = step_import(("titles",)); out["titles"] = step_titles(); return out


def _title_items():
    tl = _tl(); names = set(_clips("02_Titles_v2"))
    return [i for t in (2, 3) for i in (tl.GetItemListInTrack("video", t) or []) if i.GetName() in names]


def step_render(name, textless=False, a=None, b=None):
    """queue and start a ProRes 422 HQ render (3840x1608, video only) of the timeline (or of frames a..b of it) -> resolve/render/<name>.mov.
    textless: every title item at opacity 0 and the opening's words off; call step_render_restore() when it has finished."""
    tl = _tl(); T0 = tl.GetStartFrame(); out = {}
    if textless:
        for i in _title_items():
            i.SetProperty("Opacity", 0.0)
        exec(open(f"{R}/src/resolve/opening_fusion.py").read(), globals()); out["opening"] = opening_text(False)
    resolve.OpenPage("deliver"); out["fmt"] = project.SetCurrentRenderFormatAndCodec("mov", "ProRes422HQ")
    st = {"SelectAllFrames": a is None, "TargetDir": f"{R}/resolve/render", "CustomName": name, "FormatWidth": 3840, "FormatHeight": 1608, "ExportVideo": True, "ExportAudio": False}
    if a is not None:
        st.update({"MarkIn": T0 + a, "MarkOut": T0 + b - 1})
    out["set"] = project.SetRenderSettings(st); jid = project.AddRenderJob(); out["job"] = jid; out["start"] = project.StartRendering([jid], False); return out


def step_render_restore():
    for i in _title_items():
        i.SetProperty("Opacity", 100.0)
    exec(open(f"{R}/src/resolve/opening_fusion.py").read(), globals()); return dict(titles=len(_title_items()), opening=opening_text(True))


def render_status():
    jobs = project.GetRenderJobList() or []
    return [(j.get("OutputFilename"), project.GetRenderJobStatus(j["JobId"])) for j in jobs[-3:]]


DEFLICKER = ["A3", "A4", "A5", "B1", "B2", "B3", "B4", "B5", "B7", "B7b", "B8", "B10", "C1", "C1b", "C2", "C3", "D1", "D3", "D4", "D5", "D7", "D8", "E1", "E2", "E3", "E4", "E4c",
             "E4d", "E5", "E6", "F1", "F2", "F4", "G1", "G2", "G3", "G4", "G5", "G7", "G8", "G9", "G10"]


def step_deflicker(ids=None):
    """ResolveFX Deflicker (default settings) in a Fusion composition on every shot of the moon (water, grass, leaves: the fine
    detail where a path-traced render can shimmer). Idempotent."""
    tl = _tl(); T0 = tl.GetStartFrame(); out = {}
    for i in tl.GetItemListInTrack("video", 1):
        if i.GetType() != "video": continue
        k = key_of(i.GetStart() - T0)
        if k not in (ids or DEFLICKER): continue
        comp = i.GetFusionCompByIndex(1) if i.GetFusionCompCount() else i.AddFusionComp()
        if comp is not None and comp.FindTool("Deflicker1") is not None:
            out[k] = "had"; continue
        comp.Lock(); mi = comp.FindToolByID("MediaIn"); mo = comp.FindToolByID("MediaOut"); src = mo.Input.GetConnectedOutput()
        df = comp.AddTool("ofx.com.blackmagicdesign.resolvefx.Deflicker", -32768, -32768); df.SetAttrs({"TOOLS_Name": "Deflicker1"})
        df.ConnectInput("Source", src.GetTool() if src else mi); mo.ConnectInput("Input", df); comp.Unlock()
        # (a composition built through the API renders black here: write it out and import it, see credits_wall.realize)
        path = f"{R}/resolve/deflicker_v1/{k}.comp"; os.makedirs(os.path.dirname(path), exist_ok=True); i.ExportFusionComp(path, 1)
        for nm in list(i.GetFusionCompNameList() or []): i.DeleteFusionCompByName(nm)
        i.ImportFusionComp(path); nms = list(i.GetFusionCompNameList() or []); i.LoadFusionCompByName(nms[-1]) if nms else None
        c2 = i.GetFusionCompByIndex(1); out[k] = "added" if c2 is not None and c2.FindTool("Deflicker1") is not None else "FAILED"
    return out
