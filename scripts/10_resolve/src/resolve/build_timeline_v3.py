"""DaVinci Resolve fine cut of NAIWA BEYOND on a third timeline: every Blender shot and every audio stem laid out on one
timeline, ready to be graded by hand in Resolve.
finecut_v3 = a DUPLICATE of finecut_v2 (the Fusion opening, Acts 1-2 with their grades, shakes, transitions and deflicker stay exactly
as they are; finecut_v1 / finecut_v2 are not touched) with Act 3 rebuilt from the recut (audio/v8/cut.json), titles_v3 and mix s23:
  V1  picture. Act 3 = the 64-spp v5 source where it is rendered (resolve/src_v1/<id>_v5.mov, clip colour Teal), the final CPU
      scenes A1 / A2 / C2 (Teal), else the earlier render as a PLACEHOLDER (clip colour Orange, Sand marker "旧画面占位"); swap_act3()
      puts each v5 source in when it exists (it copies the placeholder's grade, in case the placeholder was graded by hand). Act 3 has
      NO grade (Blender output as rendered); its deflicker is in the clip's Fusion composition (deflicker_v2.py), not in the colour nodes.
  V2  subtitles, captions, day cards (titles_v3)    V3  the dust plate of the opening, the Act 1 title, the film title
  A1-A15  the s23 stems on the v2 tracks: stereo DX, music by instrument group, FX, AMB (playing); 5.1 stems + binaural (muted)
The credits (from frame FILM_F) are not placed by this script.
Nothing is rendered. Run step by step through the Resolve MCP (run_script_unsafe, each call <= 60 s):
    exec(open("~/Movies/NAIWA_BEYOND/src/resolve/build_timeline_v3.py").read()); result = v3_duplicate()
then v3_clear(), v3_import(), v3_picture(), v3_titles(), v3_transitions(), v3_audio(), v3_markers(), v3_deflicker(), v3_check(), v3_save()."""
import json, os
R = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R}/src/resolve/build_timeline_v2.py").read())                       # helpers; CUTJ / PICT / START follow the recut (cut.json)
exec(open(f"{R}/src/resolve/deflicker_v2.py").read())
TL_V2 = "NAIWA_BEYOND_finecut_v2"; TL_NAME = "NAIWA_BEYOND_finecut_v3"; TITLES = f"{R}/resolve/titles_v3"; MIX = "s23"
A3 = START["A1"]                                                                 # 3542: Act 3 starts (Acts 1-2 are identical to finecut_v2)
ACT3 = [(c["id"], c["rec"], c["n"], c["src_in"]) for c in CUTJ["clips"] if c["kind"] == "shot" and c["rec"] >= A3]
OLD_SRC = {"B4": 4, "B8": 4, "E2": 4, "E4": 4, "G8": 4, "G9": 4}                  # the newest source of a shot before v5 (SRC_OVERRIDE of build_timeline_v2.py)
FINAL_OLD = {"A1", "A2", "C2"}                                                   # not part of the re-render: their sources are final
NOTE_OLD = {"F1": "旧画面占位：E4 新渲染后由新 E4 重做", "F4": "旧画面占位：E4 新渲染后由新 E4 重做"}
DISSOLVES = {"C2": 16, "D1": 20, "D8": 16, "E4": 16}                             # the time-jump dissolves of build_timeline_v2.py (C2 in the place of C1, which the recut drops)
FADE_IN = {"E1": 16, "G1": 20}; FADE_OUT = {"D8": 16, "F4": 12, "G1": 16, "G10": 29}
DEFLICKER = [k for k, _, _, _ in ACT3 if k not in ("A1", "A2")]                   # as in build_timeline_v2.py: every valley shot + C2 (not space / re-entry)
BIN_PIC, BIN_TIT, BIN_AUD = "01_Picture_v5", "02_Titles_v3", "04_Audio_v3"


def _tl_named(name):
    for i in range(1, project.GetTimelineCount() + 1):
        t = project.GetTimelineByIndex(i)
        if t.GetName() == name:
            return t
    return None


def src_for(k):
    """(file, state): state 'v5' (new render), 'final' (a CPU scene that is not re-rendered) or 'old' (placeholder)"""
    v5 = f"{R}/resolve/src_v1/{k}_v5.mov"
    if os.path.exists(v5):
        return v5, "v5"
    return f"{R}/resolve/src_v1/{k}_v{OLD_SRC.get(k, 2)}.mov", ("final" if k in FINAL_OLD else "old")


def v3_duplicate():
    t3 = _tl_named(TL_NAME)
    if t3 is None:
        t2 = _tl_named(TL_V2); project.SetCurrentTimeline(t2); t3 = t2.DuplicateTimeline(TL_NAME)
    project.SetCurrentTimeline(t3); T0 = t3.GetStartFrame()
    return dict(name=t3.GetName(), T0=T0, end=t3.GetEndFrame() - T0, timelines=[project.GetTimelineByIndex(i).GetName() for i in range(1, project.GetTimelineCount() + 1)],
                settings={k: t3.GetSetting(k) for k in ("timelineResolutionWidth", "timelineResolutionHeight", "timelineFrameRate", "useCustomSettings")})


def v3_clear():
    """on finecut_v3 only: the Act 3 and credits picture copied from finecut_v2 (V1 from A3), every title item of titles_v2 (V2, V3;
    the opening's dust plate stays), every audio item, the timeline markers from A3 on"""
    tl = _tl(); assert tl.GetName() == TL_NAME; T0 = tl.GetStartFrame(); out = {}
    v1 = [i for i in (tl.GetItemListInTrack("video", 1) or []) if i.GetStart() - T0 >= A3 and i.GetType() == "video"]
    out["v1"] = len(v1); tl.DeleteClips(v1, False) if v1 else None
    tit2 = set(_clips("02_Titles_v2"))
    tit = [i for t in (2, 3) for i in (tl.GetItemListInTrack("video", t) or []) if i.GetName() in tit2]
    out["titles"] = len(tit); tl.DeleteClips(tit, False) if tit else None
    aud = [i for t in range(1, tl.GetTrackCount("audio") + 1) for i in (tl.GetItemListInTrack("audio", t) or [])]
    out["audio"] = len(aud); tl.DeleteClips(aud, False) if aud else None
    mk = [f for f in (tl.GetMarkers() or {}) if f >= A3]
    out["markers"] = sum(1 for f in mk if tl.DeleteMarkerAtFrame(f))
    out["left"] = {f"V{t}": [(i.GetName(), i.GetStart() - T0, i.GetDuration()) for i in (tl.GetItemListInTrack("video", t) or [])][-4:] for t in range(1, tl.GetTrackCount("video") + 1)}
    return out


def _bin_v3(name):
    mp = _mp(); root = mp.GetRootFolder()
    for f in root.GetSubFolderList():
        if f.GetName() == name:
            return f
    return mp.AddSubFolder(root, name)


def _import(binname, files):
    mp = _mp(); b = _bin_v3(binname); mp.SetCurrentFolder(b)
    have = {c.GetClipProperty("File Path"): c for c in b.GetClipList()}
    new = [p for p in files if p not in have and os.path.exists(p)]
    if new:
        mp.ImportMedia(new)
    return {c.GetClipProperty("File Path"): c for c in b.GetClipList()}


def _audio_plan():
    base = f"{R}/audio/v8/out/{MIX}"
    G = (("piano", "piano"), ("strings", "strings"), ("brass", "brass"), ("choir", "chorus"), ("vocal", "song vocals"), ("colour", "harp"), ("percussion", "percussion"))
    plan = [("stereo", "DX", "Dialogue (stereo)")] + [("stereo", f"MX_{g}", f"Music: {lab}") for g, lab in G] + [("stereo", "FX", "Effects (stereo)"), ("stereo", "AMB", "Ambience (stereo)")] + \
           [("51", s, f"{lab} (5.1)") for s, lab in (("DX", "Dialogue"), ("MX", "Music"), ("FX", "Effects"), ("AMB", "Ambience"))] + [("binaural", "master", "Headphone spatial master")]
    return [(f"{base}/{d}/{s}.wav", d, lab) for d, s, lab in plan]


def v3_import():
    out = {}
    pics = sorted({src_for(k)[0] for k, _, _, _ in ACT3 if src_for(k)[1] == "v5"})
    have = _import(BIN_PIC, pics); out["picture_v5"] = [os.path.basename(p) for p in pics if p in have]
    for c in have.values():
        if str(c.GetClipProperty("Super Scale")) not in ("1", "None"):
            c.SetClipProperty("Super Scale", 1)
    man = json.load(open(f"{TITLES}/manifest.json"))
    have = _import(BIN_TIT, [m["file"] for m in man if m["kind"] != "pro"])
    for c in have.values():
        if c.GetClipProperty("Alpha mode") != "Premultiplied":
            c.SetClipProperty("Alpha mode", "Premultiplied")
    out["titles"] = len(have)
    have = _import(BIN_AUD, [p for p, _, _ in _audio_plan()]); out["audio"] = len(have)
    old = _clips("01_Picture"); out["old_missing"] = [os.path.basename(src_for(k)[0]) for k, _, _, _ in ACT3 if src_for(k)[1] != "v5" and os.path.basename(src_for(k)[0]) not in old]
    return out


def _mpi(k):
    f, st = src_for(k)
    if st == "v5":
        return {c.GetClipProperty("File Path"): c for c in _bin_v3(BIN_PIC).GetClipList()}.get(f), st
    return _clips("01_Picture").get(os.path.basename(f)), st


def v3_picture(ids=None):
    """place the Act 3 shots that are not on V1 yet (from the cut), coloured by state"""
    mp = _mp(); tl = _tl(); assert tl.GetName() == TL_NAME; T0 = tl.GetStartFrame(); out = {"added": [], "skip": []}
    have = {i.GetStart() - T0 for i in (tl.GetItemListInTrack("video", 1) or []) if i.GetStart() - T0 >= A3}
    for k, rec, n, si in ACT3:
        if (ids and k not in ids) or rec in have:
            continue
        c, st = _mpi(k)
        if c is None:
            out["skip"].append(k); continue
        its = mp.AppendToTimeline([{"mediaPoolItem": c, "startFrame": HANDLE + si, "endFrame": HANDLE + si + n, "trackIndex": 1, "recordFrame": T0 + rec, "mediaType": 1}]) or []
        for i in its:
            i.SetClipColor("Orange" if st == "old" else "Teal")
        out["added"].append((k, st, [(i.GetStart() - T0, i.GetDuration()) for i in its]))
    out["bad"] = [x for x in out["added"] if not x[2] or x[2][0] != (dict((a, (b, c)) for a, b, c, _ in ACT3)[x[0]])]
    return out


def v3_titles():
    mp = _mp(); tl = _tl(); assert tl.GetName() == TL_NAME; T0 = tl.GetStartFrame(); man = json.load(open(f"{TITLES}/manifest.json"))
    tit = {c.GetClipProperty("File Path"): c for c in _bin_v3(BIN_TIT).GetClipList()}; out = {"added": []}
    have = {(t, i.GetStart() - T0) for t in (2, 3) for i in (tl.GetItemListInTrack("video", t) or [])}
    for m in man:
        if m["kind"] in SKIP_KINDS:
            continue
        tr = 3 if m["kind"] in ("title", "open") else 2
        if (tr, m["start_frame"]) in have or m["file"] not in tit:
            continue
        its = mp.AppendToTimeline([{"mediaPoolItem": tit[m["file"]], "startFrame": 0, "endFrame": m["frames"], "trackIndex": tr, "recordFrame": T0 + m["start_frame"], "mediaType": 1}]) or []
        out["added"] += [(os.path.basename(m["file"]), tr, i.GetStart() - T0, i.GetDuration()) for i in its]
    out["v2"] = len(tl.GetItemListInTrack("video", 2) or []); out["v3"] = len(tl.GetItemListInTrack("video", 3) or []); return out


def v3_transitions():
    out = step_transitions()                                                       # step_transitions of build_timeline_v2.py with the dicts above (has() skips existing ones)
    return out


def v3_audio():
    mp = _mp(); tl = _tl(); assert tl.GetName() == TL_NAME; T0 = tl.GetStartFrame(); plan = _audio_plan(); out = {}
    have = {c.GetClipProperty("File Path"): c for c in _bin_v3(BIN_AUD).GetClipList()}
    for t, (p, d, lab) in enumerate(plan, 1):
        if tl.GetTrackCount("audio") < t:
            out.setdefault("missing_track", []).append(t); continue
        tl.SetTrackName("audio", t, lab)
        if tl.GetItemListInTrack("audio", t) or p not in have:
            continue
        its = mp.AppendToTimeline([{"mediaPoolItem": have[p], "startFrame": 0, "endFrame": END_F, "trackIndex": t, "recordFrame": T0, "mediaType": 2}]) or []
        out[lab] = [(i.GetStart() - T0, i.GetDuration()) for i in its]
        tl.SetTrackEnable("audio", t, d == "stereo")
    out["tracks"] = [(t, tl.GetTrackName("audio", t), tl.GetTrackSubType("audio", t), tl.GetIsTrackEnabled("audio", t), len(tl.GetItemListInTrack("audio", t) or [])) for t in range(1, tl.GetTrackCount("audio") + 1)]
    return out


def v3_markers():
    tl = _tl(); assert tl.GetName() == TL_NAME; have = tl.GetMarkers() or {}; n = 0
    for k, rec, nf, si in ACT3:
        if rec in have:
            continue
        st = src_for(k)[1]
        col, note = (("Sand", NOTE_OLD.get(k, "旧画面占位：新渲染完成后自动替换")) if st == "old" else ("Green", "64 spp 新渲染" if st == "v5" else "成片素材"))
        n += 1 if tl.AddMarker(rec, col, k, ("A1 第三幕开始；" if k == "A1" else "") + note, 1) else 0
    for k, (rec, nf) in BLACK.items():
        if rec >= A3 and rec not in have:
            n += 1 if tl.AddMarker(rec, "Yellow", k, "黑场", 1) else 0
    if FILM_F not in have:
        n += 1 if tl.AddMarker(FILM_F, "Purple", "片尾", "片尾照片墙：新渲染完成后重建（字幕与歌曲已在）", 1) else 0
    return dict(added=n, total=len(tl.GetMarkers() or {}))


def v3_deflicker(ids=None):
    """the deflicker (a Fusion composition, see deflicker_v2.py) on the Act 3 shots that have their FINAL source on the timeline"""
    tl = _tl(); assert tl.GetName() == TL_NAME
    ok = [k for k in (ids or DEFLICKER) if src_for(k)[1] in ("v5", "final")]
    return deflicker(ok, save=False) if ok else {}


def swap_act3(ids=None):
    """replace the placeholders whose v5 source exists. The new clip is first parked on V1 after the end of the timeline and the
    placeholder's grade is copied onto it (the placeholder may carry a hand grade), then the placeholder goes, the clip is placed in
    its slot (the grade copied again from the parked one), the parked one goes; then deflicker, colour, marker, transitions. Then v3_save()."""
    mp = _mp(); tl = _tl(); assert tl.GetName() == TL_NAME; T0 = tl.GetStartFrame(); out = {}
    v3_import(); new_items = {}; park = T0 + END_F + 240
    for k, rec, n, si in ACT3:
        if (ids and k not in ids) or src_for(k)[1] != "v5":
            continue
        c, st = _mpi(k)
        old = [i for i in (tl.GetItemListInTrack("video", 1) or []) if i.GetStart() - T0 == rec and i.GetType() == "video"]
        if c is None or (old and old[0].GetName() == c.GetName()):
            continue
        info = {"mediaPoolItem": c, "startFrame": HANDLE + si, "endFrame": HANDLE + si + n, "trackIndex": 1, "mediaType": 1}
        tmp = mp.AppendToTimeline([dict(info, recordFrame=park)]) or []
        g1 = bool(old and tmp and old[0].CopyGrades(tmp))
        if old:
            tl.DeleteClips(old, False)
        its = mp.AppendToTimeline([dict(info, recordFrame=T0 + rec)]) or []
        g2 = bool(tmp and its and tmp[0].CopyGrades(its))
        if tmp:
            tl.DeleteClips(tmp, False)
        for i in its:
            i.SetClipColor("Teal")
        new_items[k] = its; tl.DeleteMarkerAtFrame(rec); tl.AddMarker(rec, "Green", k, "64 spp 新渲染", 1)
        out[k] = dict(placed=[(i.GetStart() - T0, i.GetDuration()) for i in its], grade_copied=(g1, g2))
    if new_items:
        out["deflicker"] = deflicker([k for k in new_items if k in DEFLICKER], save=False)
        out["nr"] = nr_apply([k for k in new_items if k in NR_IDS], save=False)        # temporal NR on trees / clouds (nr_v1.py)
        out["transitions"] = step_transitions()
    out["end"] = tl.GetEndFrame() - T0
    return out


def v3_check():
    tl = _tl(); T0 = tl.GetStartFrame(); v1 = [i for i in (tl.GetItemListInTrack("video", 1) or []) if i.GetStart() - T0 >= A3]
    got = {i.GetStart() - T0: (i.GetName(), i.GetDuration(), i.GetClipColor()) for i in v1}
    exp = {rec: (k, n) for k, rec, n, _ in ACT3}
    wrong = [(k, rec, n, got.get(rec)) for rec, (k, n) in exp.items() if rec not in got or got[rec][1] != n or not got[rec][0].startswith(k + "_v")]
    states = {}
    for k, _, _, _ in ACT3:
        states.setdefault(src_for(k)[1], []).append(k)
    return dict(end=tl.GetEndFrame() - T0, expected_end=END_F, act3_items=len(exp), wrong=wrong, states=states,
                v2=len(tl.GetItemListInTrack("video", 2) or []), v3=len(tl.GetItemListInTrack("video", 3) or []),
                audio=[(t, len(tl.GetItemListInTrack("audio", t) or [])) for t in range(1, tl.GetTrackCount("audio") + 1)],
                transitions=len([i for i in tl.GetItemListInTrack("video", 1) if i.GetType() == "transition"]))


def v3_save():
    return dict(saved=bool(resolve.GetProjectManager().SaveProject()))


exec(open(f"{R}/src/resolve/nr_v1.py").read())                       # nr_apply / NR_IDS (temporal NR)
