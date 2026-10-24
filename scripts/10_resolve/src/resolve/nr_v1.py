"""Temporal noise reduction for the fine foliage and clouds of Act 3. Per-frame (spatial) OIDN denoising is not
temporally coherent; the fix used in practice is a temporal denoiser on the denoised frames (Resolve Studio temporal NR with
motion estimation, or Neat Video); OptiX temporal is NVIDIA only. Here: ResolveFX Noise Reduction (temporal only, spatial off) in
the clip's Fusion composition after the Deflicker, built and re-imported like deflicker_v2 (API-built comps can render black).
NR = the settings. Nothing is rendered by these functions except nr_test.
    exec(open(".../build_timeline_v3.py").read()); exec(open(".../nr_v1.py").read()); result = nr_apply(["B2"])"""
NR = dict(neighbourhoodWidth="NeighbourhoodWidth5", moEstType="MoEstModeTVL1", motionRange="MotionRangeLarge",        # strongest setting tested: canopy jitter -65 %
          temporalLumaThresh=90.0, temporalChromaThresh=90.0, temporalMotionThresh=70.0, temporalBlend=0.0,
          spatialLumaThresh=0.0, spatialChromaThresh=0.0)
NR_IDS = {"B2", "B3", "B4", "B10", "A4", "G2", "G4", "G7", "G9", "G10"}   # trees / clouds; fine-tune per shot in Resolve
NRDIR = f"{R}/resolve/nr_v1"; os.makedirs(NRDIR, exist_ok=True)
SHARP = dict(XSize=1.5, YSize=1.5, Gain=0.5, Threshold=0.02)   # after NR1: a
#   mild unsharp mask (Sharp1), then a second ResolveFX Deflicker (Deflicker2) last


def _nr_comp(it, tag, nr=None):
    """MediaIn -> [Deflicker1] -> NR1 -> MediaOut in the item's composition, written to a .comp and re-imported as the active one"""
    nr = dict(NR, **(nr or {}))
    comp = it.GetFusionCompByIndex(1) if it.GetFusionCompCount() else it.AddFusionComp()
    comp.Lock(); mi = comp.FindToolByID("MediaIn"); mo = comp.FindToolByID("MediaOut"); df = comp.FindTool("Deflicker1")
    old = comp.FindTool("NR1")
    if old: old.Delete()
    t = comp.AddTool("ofx.com.blackmagicdesign.resolvefx.NoiseReduction", -32768, -32768); t.SetAttrs({"TOOLS_Name": "NR1"})
    for k, v in nr.items(): t.SetInput(k, v)
    t.ConnectInput("Source", df if df else mi); last = t
    for nm in ("Sharp1", "Deflicker2"):
        o = comp.FindTool(nm)
        if o: o.Delete()
    sh = comp.AddTool("UnsharpMask", -32768, -32768); sh.SetAttrs({"TOOLS_Name": "Sharp1"})
    for k, v in SHARP.items(): sh.SetInput(k, v)
    sh.ConnectInput("Input", last); last = sh
    d2 = comp.AddTool("ofx.com.blackmagicdesign.resolvefx.Deflicker", -32768, -32768); d2.SetAttrs({"TOOLS_Name": "Deflicker2"})
    d2.ConnectInput("Source", last); last = d2
    mo.ConnectInput("Input", last); comp.Unlock()
    path = f"{NRDIR}/nr_{tag}.comp"; ok_e = bool(it.ExportFusionComp(path, 1)); ok_i = bool(it.ImportFusionComp(path))
    nms = list(it.GetFusionCompNameList() or []); new = [n for n in nms if n.startswith("nr_")] or nms[-1:]
    ok_l = bool(new and it.LoadFusionCompByName(new[-1])); c2 = it.GetFusionCompByName(new[-1]) if new else None
    return dict(exp=ok_e, imp=ok_i, load=ok_l, comps=nms, nr=bool(c2 and c2.FindTool("NR1")), df=bool(c2 and c2.FindTool("Deflicker1")),
                sharp=bool(c2 and c2.FindTool("Sharp1")), df2=bool(c2 and c2.FindTool("Deflicker2")))


def nr_apply(ids, nr=None, save=True):
    tl = _tl(); assert tl.GetName() == TL_NAME; T0 = tl.GetStartFrame(); out = {}
    for i in tl.GetItemListInTrack("video", 1):
        if i.GetType() != "video": continue
        k = key_of(i.GetStart() - T0)
        if k in ids: out[k] = _nr_comp(i, k, nr)
    if save: out["_saved"] = bool(resolve.GetProjectManager().SaveProject())
    return out


def nr_test(mov, outdir, nr=None, name="NR_TEST"):
    """a scratch timeline with the clip, NR applied, rendered to PNGs (render job, not comp.Render())"""
    mp = _mp(); b = _bin_v3("99_NR_Test"); mp.SetCurrentFolder(b)
    have = {c.GetClipProperty("File Path"): c for c in b.GetClipList()}
    if mov not in have: mp.ImportMedia([mov]); have = {c.GetClipProperty("File Path"): c for c in b.GetClipList()}
    tl = _tl_named(name)
    if tl is None:
        tl = mp.CreateTimelineFromClips(name, [have[mov]])
        for k, v in (("useCustomSettings", "1"), ("timelineResolutionWidth", "1920"), ("timelineResolutionHeight", "804"), ("timelineFrameRate", "24")): tl.SetSetting(k, v)
    project.SetCurrentTimeline(tl); it = tl.GetItemListInTrack("video", 1)[0]
    r = _nr_comp(it, "test", nr)
    resolve.OpenPage("deliver"); project.SetCurrentRenderFormatAndCodec("tif", "RGB16LZW") or project.SetCurrentRenderFormatAndCodec("png", "RGB8")
    project.SetRenderSettings({"SelectAllFrames": True, "TargetDir": outdir, "CustomName": "nr", "FormatWidth": 1920, "FormatHeight": 804, "ExportVideo": True, "ExportAudio": False})
    jid = project.AddRenderJob(); st = project.StartRendering([jid], False)
    return dict(comp=r, job=jid, started=st)
