"""finecut_v4: replace the audio of mix s24 with mix s25 (score: S5 as long sentences, the bed runs through the day cards; sound
design: thunder / rain / wind / voices in 3D for the headphone version). Tracks 1-10 (the stereo stems that play) get the s25 stereo stems;
track 15 "Headphone spatial master" gets the s25 3D headphone master (bin, Apple HRTF; the track keeps its disabled state: enable it
instead of 1-10 for headphones). The 5.1 tracks 11 to 14 keep s24 (s25 has no 5.1 render) and stay disabled. The s24 items are deleted
from tracks 1-10 and 15 only.
    exec(open(".../build_timeline_v4.py").read()); exec(open(".../audio_s25.py").read()); result = audio_s25()   then v3_save()"""
S25 = f"{R}/audio/v8/out/s25"
MAP = {1: "stereo/DX.wav", 2: "stereo/MX_piano.wav", 3: "stereo/MX_strings.wav", 4: "stereo/MX_brass.wav", 5: "stereo/MX_choir.wav", 6: "stereo/MX_vocal.wav",
       7: "stereo/MX_colour.wav", 8: "stereo/MX_percussion.wav", 9: "stereo/FX.wav", 10: "stereo/AMB.wav", 15: "bin/master.wav"}


def audio_s25():
    mp = _mp(); tl = _tl(); assert tl.GetName() == TL_NAME; T0 = tl.GetStartFrame(); out = {}
    have = _import("04_Audio_s25", [f"{S25}/{p}" for p in MAP.values()])
    for t, p in MAP.items():
        f = f"{S25}/{p}"; c = have.get(f)
        if c is None:
            out[t] = "missing " + p; continue
        old = tl.GetItemListInTrack("audio", t) or []
        if old and all(i.GetMediaPoolItem() and i.GetMediaPoolItem().GetClipProperty("File Path") == f for i in old):
            out[t] = "already s25"; continue
        en = tl.GetIsTrackEnabled("audio", t)
        if old:
            tl.DeleteClips(old, False)
        its = mp.AppendToTimeline([{"mediaPoolItem": c, "startFrame": 0, "endFrame": END_F, "trackIndex": t, "recordFrame": T0, "mediaType": 2}]) or []
        tl.SetTrackEnable("audio", t, en)
        if t == 15:
            tl.SetTrackName("audio", 15, "Headphone 3D master (s25)")
        out[t] = [(i.GetName(), i.GetStart() - T0, i.GetDuration()) for i in its]
    out["tracks"] = [(t, tl.GetTrackName("audio", t), tl.GetIsTrackEnabled("audio", t), [(i.GetMediaPoolItem().GetClipProperty("File Path").split("/out/")[-1] if i.GetMediaPoolItem() else i.GetName()) for i in (tl.GetItemListInTrack("audio", t) or [])]) for t in range(1, tl.GetTrackCount("audio") + 1)]
    return out
