"""DaVinci Resolve fine cut of NAIWA BEYOND. Run step by step through the Resolve MCP (each call <= 60 s):
    exec(open("~/Movies/NAIWA_BEYOND/src/resolve/build_timeline.py").read()); result = step_import()
`resolve` and `project` are injected by the MCP. Project NAIWA_BEYOND_v1, 3840x1608 at 24 fps.
  V1  picture: ACT1, ACT2, the 48 Act 3 shots (1920x804 ProRes 4444 with 30 frozen handle frames, Super Scale 2x)
  V2  subtitles (bilingual, premultiplied ProRes 4444), day captions, and the credits (opaque) after the film
  V3  the title
  V4  the grain plate (Overlay, 55 %), looped
  A1-A4  DX / MX / FX / AMB stems (they sum to the master)
Grade: one node per picture clip = CDL (the preview lifts of the dark shots, resolve/preview_lifts.json) + the film-look DCTL
(halation + print curve) in the node's LUT slot. Cross dissolves at the time jumps of Act 3, fade in / out at the ends."""
import json, os
R = "~/Movies/NAIWA_BEYOND"; FPS = 24; TL_NAME = "NAIWA_BEYOND_finecut_v1"; SRCV = 2; HANDLE = 30
LUT = "MCP/naiwa_film_v1.dctl"; GRAIN_OPACITY = 55.0
SRC_OVERRIDE = {"B7b": 3}                                       # clip -> source version when it differs from SRCV (a re-rendered shot)
def srcname(k): return f"{k}_v{SRC_OVERRIDE.get(k, SRCV)}.mov"
_g = {}; exec(open(f"{R}/src/bay/shots_v2.py").read(), _g)
SHOTS = [(s["id"], int(round(float(s["dur"]) * FPS))) for s in _g["SHOTS"]]
PICT = [("ACT1", 1464), ("ACT2", 1754)] + SHOTS
FILM_F = sum(n for _, n in PICT); CRED_F = 28 * FPS; END_F = FILM_F + CRED_F
START = {}; _t = 0
for _k, _n in PICT:
    START[_k] = _t; _t += _n
DISSOLVES = {"C1": 16, "D1": 20, "D6": 16, "D7": 16, "D8": 16, "E1": 20, "E4": 16, "G1": 24, "G2": 20}      # at the START of these shots
LIFTS = json.load(open(f"{R}/resolve/preview_lifts.json"))


def key_of(f):
    """the clip (ACT1 / ACT2 / shot id) a timeline frame belongs to (clips may be cut into several items)"""
    for k, n in PICT:
        if START[k] <= f < START[k] + n:
            return k
    return None


def _mp(): return project.GetMediaPool()


def _bin(name):
    mp = _mp(); root = mp.GetRootFolder()
    for f in root.GetSubFolderList():
        if f.GetName() == name:
            return f
    return mp.AddSubFolder(root, name)


def _clips(binname):
    return {c.GetName(): c for c in _bin(binname).GetClipList()}


def _tl():
    for i in range(1, project.GetTimelineCount() + 1):
        t = project.GetTimelineByIndex(i)
        if t.GetName() == TL_NAME:
            project.SetCurrentTimeline(t); return t
    return None


def step_import(kinds=("picture", "titles", "fx")):
    mp = _mp(); out = {}
    if "picture" in kinds:
        b = _bin("01_Picture"); mp.SetCurrentFolder(b); have = _clips("01_Picture")
        need = [f"{R}/resolve/src_v1/{srcname(k)}" for k, _ in PICT]; miss = [p for p in need if not os.path.exists(p)]
        new = [p for p in need if os.path.exists(p) and os.path.basename(p) not in have]
        items = mp.ImportMedia(new) if new else []
        for c in _bin("01_Picture").GetClipList():
            if c.GetClipProperty("Super Scale") != 2:
                c.SetClipProperty("Super Scale", 2)
        out["picture"] = dict(imported=len(items), missing=[os.path.basename(p) for p in miss], total=len(_bin("01_Picture").GetClipList()))
    if "titles" in kinds:
        b = _bin("02_Titles"); mp.SetCurrentFolder(b); have = _clips("02_Titles"); man = json.load(open(f"{R}/resolve/titles_v1/manifest.json"))
        new = [m["file"] for m in man if os.path.basename(m["file"]) not in have]; items = mp.ImportMedia(new) if new else []
        for c in _bin("02_Titles").GetClipList():
            if not c.GetName().startswith("credits") and c.GetClipProperty("Alpha mode") != "Premultiplied":
                c.SetClipProperty("Alpha mode", "Premultiplied")
        out["titles"] = dict(imported=len(items), total=len(_bin("02_Titles").GetClipList()))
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
    for i, n in enumerate(("Picture", "Subtitles + credits", "Title", "Grain")):
        tl.SetTrackName("video", i + 1, n)
    T0 = tl.GetStartFrame(); pic = _clips("01_Picture"); have = {i.GetStart() for i in (tl.GetItemListInTrack("video", 1) or []) if i.GetType() == "video"}
    info = [{"mediaPoolItem": pic[srcname(k)], "startFrame": HANDLE, "endFrame": HANDLE + n, "trackIndex": 1, "recordFrame": T0 + START[k], "mediaType": 1}
            for k, n in PICT if srcname(k) in pic and T0 + START[k] not in have]
    its = mp.AppendToTimeline(info) if info else []
    bad = [(i.GetName(), i.GetStart() - T0, i.GetDuration()) for i in its if i.GetDuration() != dict(PICT)[i.GetName().split("_v")[0]] or i.GetStart() - T0 != START[i.GetName().split("_v")[0]]]
    return dict(added=len(its), on_v1=len([i for i in tl.GetItemListInTrack("video", 1) if i.GetType() == "video"]), expected=len(PICT), bad=bad, T0=T0)


def step_titles():
    mp = _mp(); tl = _tl(); T0 = tl.GetStartFrame(); tit = _clips("02_Titles"); man = json.load(open(f"{R}/resolve/titles_v1/manifest.json")); out = {}
    have2 = {i.GetStart() for i in (tl.GetItemListInTrack("video", 2) or [])}; have3 = {i.GetStart() for i in (tl.GetItemListInTrack("video", 3) or [])}
    info = []
    for m in man:
        c = tit[os.path.basename(m["file"])]; tr = 3 if m["kind"] in ("title", "open") else 2
        if T0 + m["start_frame"] in (have3 if tr == 3 else have2):
            continue
        info.append({"mediaPoolItem": c, "startFrame": 0, "endFrame": m["frames"], "trackIndex": tr, "recordFrame": T0 + m["start_frame"], "mediaType": 1})
    its = mp.AppendToTimeline(info) if info else []
    out["added"] = len(its); out["bad"] = [(i.GetName(), i.GetStart() - T0, i.GetDuration()) for i in its if i.GetDuration() <= 0]
    out["v2"] = len(tl.GetItemListInTrack("video", 2) or []); out["v3"] = len(tl.GetItemListInTrack("video", 3) or [])
    return out


def step_grain(a=0, b=None):
    """grain loops for timeline frames a..b (default: to the end), in chunks so one call stays short"""
    mp = _mp(); tl = _tl(); T0 = tl.GetStartFrame(); g = _clips("03_FX")["grain_v1.mov"]; b = END_F if b is None else b
    have = {i.GetStart() for i in (tl.GetItemListInTrack("video", 4) or [])}; info = []; f = a
    while f < b:
        n = min(96, END_F - f)
        if T0 + f not in have:
            info.append({"mediaPoolItem": g, "startFrame": 0, "endFrame": n, "trackIndex": 4, "recordFrame": T0 + f, "mediaType": 1})
        f += 96
    its = mp.AppendToTimeline(info) if info else []
    for i in its:
        i.SetProperty("CompositeMode", resolve.COMPOSITE_OVERLAY); i.SetProperty("Opacity", GRAIN_OPACITY)
    return dict(added=len(its), on_v4=len(tl.GetItemListInTrack("video", 4) or []))


def step_transitions():
    tl = _tl(); T0 = tl.GetStartFrame(); out = {}
    items = {i.GetStart() - T0: i for i in tl.GetItemListInTrack("video", 1) if i.GetType() == "video"}
    trans = {i.GetStart() - T0: i for i in tl.GetItemListInTrack("video", 1) if i.GetType() == "transition"}
    def has(f0, f1):
        return any(f0 <= s <= f1 for s in trans)
    if not has(0, 2):
        t = items[0].AddTransition({"type": "Cross Dissolve", "category": "simple", "position": "start", "alignment": "right", "duration": 38})
        out["fade_in"] = t.GetDuration() if t else None
    for k, d in DISSOLVES.items():
        f = START[k]
        if has(f - d, f + 2):
            continue
        t = items[f].AddTransition({"type": "Cross Dissolve", "category": "simple", "position": "start", "alignment": "center", "duration": d})
        out[k] = (t.GetStart() - T0 - f, t.GetDuration()) if t else None
    last = items[START["G10"]]
    if not has(FILM_F - 40, FILM_F):
        t = last.AddTransition({"type": "Cross Dissolve", "category": "simple", "position": "end", "alignment": "left", "duration": 29})
        out["fade_out"] = t.GetDuration() if t else None
    out["transitions_on_v1"] = len([i for i in tl.GetItemListInTrack("video", 1) if i.GetType() == "transition"])
    return out


TRIM = {"A5": dict(gamma=1.12), "G4": dict(gamma=1.15, sat=1.04), "G5": dict(slope=0.93)}     # exposure continuity across cuts:
# A4 (bright lagoon) -> A5 (dim meadow), G4 (dim dawn wide) -> G5 (bright hull): the neighbours are pulled toward each other


def cdl_for(k):
    """the preview's treatment of dark shots as a CDL: night = black point 0.07 / 0.07 / 0.08 then gamma 1.3, sat 1.1; lift = gamma g,
    sat 1.08; plus the continuity trims of TRIM"""
    L = LIFTS.get(k) or {"mode": "none"}; T = TRIM.get(k, {})
    if L["mode"] == "none" and not T:
        return None
    g = float(L.get("gamma", 1.0)) if L["mode"] != "none" else 1.0
    g *= T.get("gamma", 1.0); p = 1.0 / g; sl = T.get("slope", 1.0)
    if L["mode"] == "night":
        bp = (0.07, 0.07, 0.08); slope = [sl / (1 - b) for b in bp]; off = [-b / (1 - b) for b in bp]; sat = 1.10
    else:
        slope = [sl] * 3; off = [0.0] * 3; sat = 1.08 if L["mode"] == "lift" else T.get("sat", 1.0)
    return {"NodeIndex": "1", "Slope": " ".join("%.5f" % v for v in slope), "Offset": " ".join("%.5f" % v for v in off), "Power": "%.5f %.5f %.5f" % (p, p, p), "Saturation": "%.3f" % sat}


def step_grade(only=None):
    tl = _tl(); T0 = tl.GetStartFrame(); out = {"lut": 0, "cdl": {}}; rev = {v: k for k, v in START.items()}
    for i in tl.GetItemListInTrack("video", 1):
        if i.GetType() != "video":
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


GROUPS = {  # colour group -> (lens DCTL in its pre-clip node, scene colour DCTL in its post-clip node)
    "ACT1 dry world": ("act1", "act1"), "SPACE and cockpit": ("space", "space"), "MOON day": ("day", "day"), "MOON night": ("night", "night"), "MOON storm": ("storm", "storm")}
NIGHT_EXTRA = ("C1", "C3", "D8", "F1", "F2"); STORM = ("D3", "D4", "D5"); SPACE = ("ACT2", "A1", "A2", "F3"); DRY = ("ACT1", "F4")


def group_of(k):
    if k in DRY:
        return "ACT1 dry world"
    if k in SPACE:
        return "SPACE and cockpit"
    if k in STORM:
        return "MOON storm"
    if LIFTS.get(k, {}).get("mode") == "night" or k in NIGHT_EXTRA:
        return "MOON night"
    return "MOON day"


def step_groups():
    """colour groups by kind of scene; each group carries the lens (pre-clip node) and the scene colour (post-clip node)"""
    tl = _tl(); T0 = tl.GetStartFrame(); rev = {v: k for k, v in START.items()}; groups = {g.GetName(): g for g in (project.GetColorGroupsList() or [])}
    out = {"assigned": {}, "luts": {}}
    for n in GROUPS:
        if n not in groups:
            groups[n] = project.AddColorGroup(n)
    for i in tl.GetItemListInTrack("video", 1):
        if i.GetType() != "video":
            continue
        n = group_of(key_of(i.GetStart() - T0)); cur = i.GetColorGroup()
        if cur is None or cur.GetName() != n:
            i.AssignToColorGroup(groups[n])
        out["assigned"][n] = out["assigned"].get(n, 0) + 1
    for n, (lens, look) in GROUPS.items():
        pre, post = groups[n].GetPreClipNodeGraph(), groups[n].GetPostClipNodeGraph()
        a = pre.SetLUT(1, f"MCP/naiwa_lens_{lens}.dctl") if pre.GetLUT(1) != f"MCP/naiwa_lens_{lens}.dctl" else True
        b = post.SetLUT(1, f"MCP/naiwa_look_{look}.dctl") if post.GetLUT(1) != f"MCP/naiwa_look_{look}.dctl" else True
        out["luts"][n] = (a, b)
    out["removed"] = [n for n, g in groups.items() if n not in GROUPS and project.DeleteColorGroup(g)]
    return out


def step_markers():
    tl = _tl(); n = 0; have = tl.GetMarkers() or {}
    for k, f in START.items():
        if f in have:
            continue
        col = "Red" if k in ("ACT1", "ACT2", "A1") else "Blue"
        n += 1 if tl.AddMarker(f, col, {"ACT1": "ACT 1", "ACT2": "ACT 2"}.get(k, k), {"A1": "ACT 3 starts"}.get(k, ""), 1) else 0
    if FILM_F not in have:
        tl.AddMarker(FILM_F, "Green", "credits", "", 1)
    return dict(added=n, total=len(tl.GetMarkers() or {}))


def step_audio(ver="out"):
    """the four stems on A1-A4 (ver = folder under audio/v7). A new mix goes into a NEW folder: the items already on A1-A4 and
    their media are removed first, so Resolve never keeps a stale copy of a file that changed on disk."""
    mp = _mp(); tl = _tl(); T0 = tl.GetStartFrame(); b = _bin("04_Audio"); mp.SetCurrentFolder(b); out = {}
    names = ["DX", "MX", "FX", "AMB"]; files = [f"{R}/audio/v7/{ver}/{n}.wav" for n in names]
    while tl.GetTrackCount("audio") < 4:
        tl.AddTrack("audio", "stereo")
    for i in range(1, 5):
        old = tl.GetItemListInTrack("audio", i) or []
        if old:
            tl.DeleteClips(old, False)
    stale = [c for c in b.GetClipList() if c.GetClipProperty("File Path") not in files]
    if stale:
        mp.DeleteClips(stale)
    have = {c.GetClipProperty("File Path"): c for c in b.GetClipList()}; new = [p for p in files if p not in have]
    if new:
        mp.ImportMedia(new)
    have = {c.GetClipProperty("File Path"): c for c in b.GetClipList()}; info = []
    for i, n in enumerate(names):
        tl.SetTrackName("audio", i + 1, {"DX": "Dialogue", "MX": "Music", "FX": "Effects", "AMB": "Ambience"}[n])
        c = have[files[i]]
        info.append({"mediaPoolItem": c, "startFrame": 0, "endFrame": END_F, "trackIndex": i + 1, "recordFrame": T0, "mediaType": 2})
    its = mp.AppendToTimeline(info)
    out["items"] = [(i.GetName(), i.GetStart() - T0, i.GetDuration()) for i in its]; out["folder"] = ver
    return out


def status():
    tl = _tl(); T0 = tl.GetStartFrame()
    return dict(timeline=tl.GetName(), frames=tl.GetEndFrame() - T0, expected=END_F, video={t: len(tl.GetItemListInTrack("video", t) or []) for t in range(1, tl.GetTrackCount("video") + 1)},
                audio={t: len(tl.GetItemListInTrack("audio", t) or []) for t in range(1, tl.GetTrackCount("audio") + 1)})


def step_titles_refresh(prefix="sub"):
    """after re-rendering a kind of title clip (new version suffix): drop the timeline items and media that are no longer in the
    manifest, place the new ones"""
    mp = _mp(); tl = _tl(); man = {os.path.basename(m["file"]) for m in json.load(open(f"{R}/resolve/titles_v1/manifest.json"))}; out = {}
    old = [i for t in (2, 3) for i in (tl.GetItemListInTrack("video", t) or []) if i.GetName().startswith(prefix) and i.GetName() not in man]
    out["removed_items"] = len(old)
    if old:
        tl.DeleteClips(old, False)
    stale = [c for c in _bin("02_Titles").GetClipList() if c.GetName().startswith(prefix) and c.GetName() not in man]
    out["removed_media"] = len(stale)
    if stale:
        mp.DeleteClips(stale)
    out["import"] = step_import(("titles",)); out["titles"] = step_titles(); return out


# ---------------------------------------------------------------- camera shake at the impacts (Fusion on short segments)
SHAKES = {  # clip -> [(first frame in the clip, frames, amplitude in px at 3840, decay in frames)]
    "ACT1": [(1323, 41, 22.0, 9.0)],                       # the pressure wave of the launch reaches Grandpa, then the ground shot
    "ACT2": [(1222, 18, 12.0, 5.0), (1259, 15, 9.0, 4.5)], # out of the passage; the jolt in the cockpit
}


def step_split(k):
    """cut clip k (one long item) into items at the shake segments, so a Fusion composition sits only on those frames"""
    mp = _mp(); tl = _tl(); T0 = tl.GetStartFrame(); n = dict(PICT)[k]; pic = _clips("01_Picture")[srcname(k)]
    its = [i for i in tl.GetItemListInTrack("video", 1) if i.GetType() == "video" and START[k] <= i.GetStart() - T0 < START[k] + n]
    if len(its) != 1:
        return dict(skipped=f"{k} already has {len(its)} items")
    cuts = sorted({0, n} | {a for a, d, _, _ in SHAKES[k]} | {a + d for a, d, _, _ in SHAKES[k]})
    tr = [i for i in tl.GetItemListInTrack("video", 1) if i.GetType() == "transition" and START[k] - 2 <= i.GetStart() - T0 < START[k] + n]
    tl.DeleteClips(its + tr, False)
    info = [{"mediaPoolItem": pic, "startFrame": HANDLE + a, "endFrame": HANDLE + b, "trackIndex": 1, "recordFrame": T0 + START[k] + a, "mediaType": 1} for a, b in zip(cuts, cuts[1:])]
    new = mp.AppendToTimeline(info)
    return dict(items=[(i.GetStart() - T0 - START[k], i.GetDuration()) for i in new])


def _item_at(f):
    tl = _tl(); T0 = tl.GetStartFrame()
    for i in tl.GetItemListInTrack("video", 1):
        if i.GetType() == "video" and i.GetStart() - T0 == f:
            return i
    return None


def step_shake(k):
    """a decaying camera shake on each shake segment of clip k: Fusion Transform, centre driven by an expression"""
    out = []
    for a, d, amp, tau in SHAKES[k]:
        it = _item_at(START[k] + a)
        if it is None:
            out.append((a, "no item")); continue
        if it.GetFusionCompCount() > 0:
            comp = it.GetFusionCompByIndex(1); xf = comp.FindToolByID("Transform")
        else:
            comp = it.AddFusionComp(); mi = comp.FindToolByID("MediaIn"); mo = comp.FindToolByID("MediaOut"); xf = comp.AddTool("Transform", -32768, -32768)
            xf.ConnectInput("Input", mi); mo.ConnectInput("Input", xf)
        comp.Lock(); xf.SetInput("Edges", 3); xf.SetInput("Size", 1.0)                # mirror the border in: no black edge, no zoom
        ax, ay = amp / 3840.0, amp * 0.8 / 1608.0
        # `time` is the frame inside the segment (0 at its first frame); comp.RenderStart must NOT be used: it follows the
        # frame being rendered in a Deliver render and the shake vanishes
        ex = (f"Point(0.5 + {ax:.6f} * exp(-time / {tau}) * (sin(time * 2.93) + 0.6 * sin(time * 5.31 + 1.3)), "
              f"0.5 + {ay:.6f} * exp(-time / {tau}) * (cos(time * 3.37 + 0.4) + 0.6 * sin(time * 6.11 + 2.1)))")
        xf.Center.SetExpression(ex); comp.Unlock()
        out.append((a, d, "ok", [t_.GetAttrs()["TOOLS_Name"] for t_ in comp.GetToolList().values()]))
    return out
