"""DaVinci Resolve fine cut of NAIWA BEYOND on a fourth timeline, with the trimmed Act 3: several shots are kept short to save
render time. recut_v3.json keep: D1 3 s, C3 6 s, E1 6 s (its last 6 s), D8 4 s, E4 4 s, G5 5 s; film 8125 frames (finecut_v3: 8413).
finecut_v4 = a DUPLICATE of finecut_v3 (finecut_v3 stays as it is, untrimmed). The cut is the same before C3, so V1 up to C2 is
kept exactly (A1 .. C2 with their deflicker / temporal-NR comps); from C3 on, Act 3's picture is placed again from
audio/v8/cut.json (v5 sources where rendered, else the earlier render as a placeholder), the titles are resolve/titles_v3t (subs from
audio/v8/pre_v9t/cues.json), the audio is mix s24 (score_v12t + pre_v9t, music/v8/run_s24.sh).
Nothing is rendered. Step by step through the Resolve MCP (run_script_unsafe, each call <= 60 s):
    exec(open("~/Movies/NAIWA_BEYOND/src/resolve/build_timeline_v4.py").read()); result = v4_duplicate()
then v4_clear(), v3_import(), v3_picture(), v3_titles(), v3_transitions(), v3_audio(), v3_markers(), v4_deflicker(), v3_check(), v3_save().
After that every helper of build_timeline_v3.py (swap_act3, nr_apply, ...) works on finecut_v4 (TL_NAME)."""
import json, os
R = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R}/src/resolve/build_timeline_v3.py").read())
TL_V3 = "NAIWA_BEYOND_finecut_v3"; TL_NAME = "NAIWA_BEYOND_finecut_v4"; TITLES = f"{R}/resolve/titles_v3t"; MIX = "s24"
BIN_TIT, BIN_AUD = "02_Titles_v3t", "04_Audio_s24"
FROM = START["C3"]                                                               # the first trimmed shot: V1 before it stays as in finecut_v3


def v4_duplicate():
    t4 = _tl_named(TL_NAME)
    if t4 is None:
        t3 = _tl_named(TL_V3); project.SetCurrentTimeline(t3); t4 = t3.DuplicateTimeline(TL_NAME)
    project.SetCurrentTimeline(t4); T0 = t4.GetStartFrame()
    return dict(name=t4.GetName(), T0=T0, end=t4.GetEndFrame() - T0, timelines=[project.GetTimelineByIndex(i).GetName() for i in range(1, project.GetTimelineCount() + 1)])


def v4_clear():
    """on finecut_v4 only: V1 from C3 on, every titles_v3 item (V2, V3; the opening's dust plate stays), every audio item, the markers
    from C3 on"""
    tl = _tl(); assert tl.GetName() == TL_NAME; T0 = tl.GetStartFrame(); out = {}
    v1 = [i for i in (tl.GetItemListInTrack("video", 1) or []) if i.GetStart() - T0 >= FROM and i.GetType() == "video"]
    out["v1"] = [(i.GetName(), i.GetStart() - T0, i.GetDuration()) for i in v1]
    if v1:
        tl.DeleteClips(v1, False)
    tit3 = set(_clips("02_Titles_v3"))
    tit = [i for t in (2, 3) for i in (tl.GetItemListInTrack("video", t) or []) if i.GetName() in tit3]
    out["titles"] = len(tit)
    if tit:
        tl.DeleteClips(tit, False)
    aud = [i for t in range(1, tl.GetTrackCount("audio") + 1) for i in (tl.GetItemListInTrack("audio", t) or [])]
    out["audio"] = len(aud)
    if aud:
        tl.DeleteClips(aud, False)
    mk = [f for f in (tl.GetMarkers() or {}) if f >= FROM]
    out["markers"] = sum(1 for f in mk if tl.DeleteMarkerAtFrame(f))
    out["transitions_left_from_C3"] = [(i.GetStart() - T0, i.GetDuration()) for i in (tl.GetItemListInTrack("video", 1) or []) if i.GetType() == "transition" and i.GetStart() - T0 >= FROM - 20]
    out["left"] = {f"V{t}": [(i.GetName(), i.GetStart() - T0, i.GetDuration()) for i in (tl.GetItemListInTrack("video", t) or [])][-3:] for t in range(1, tl.GetTrackCount("video") + 1)}
    return out


def v4_deflicker():
    """the deflicker comp on the shots placed again (C3 on) whose final source is on the timeline; placeholders get it when swapped"""
    ids = [k for k, rec, _, _ in ACT3 if rec >= FROM and k in DEFLICKER and src_for(k)[1] in ("v5", "final")]
    return v3_deflicker(ids) if ids else {}                                        # (an empty list would mean "all" to v3_deflicker)


def src_for(k):
    """(file, state) as in build_timeline_v3.py, a later re-render first: <id>_v6.mov (D1 at 256 spp; the imported _v5 is never overwritten)"""
    for v in (6, 5):
        f = f"{R}/resolve/src_v1/{k}_v{v}.mov"
        if os.path.exists(f):
            return f, "v5"
    return f"{R}/resolve/src_v1/{k}_v{OLD_SRC.get(k, 2)}.mov", ("final" if k in FINAL_OLD else "old")
