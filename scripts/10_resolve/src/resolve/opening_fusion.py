"""The opening of the film, built natively in Fusion.
It lives on the black plate at the head of V1 of NAIWA_BEYOND_finecut_v2 (resolve/fx_v1/black_plate_v1.mov, 288 frames
used, handles behind it for the dissolve into the first shot). Everything is Fusion tools, so it can be edited by hand:
  text      six Text+ lines. Each character arrives on its own out of a soft blur (Follower modifier, a few frames apart).
            The credit before the first piano note; then one entrance per note of the score's opening (3.0 / 4.5 / 6.0 /
            7.5 s): 莲子能睡一千年。 / its English / 找到水，它就会醒。 / its English
  light     on the fourth note ("it will wake") a small warm light wakes under the words and grows into a wide dusty
            glow: the sky of the first shot, which the cross dissolve then turns into
  dust      NOT in this comp: resolve/fx_v1/dust_plate_v1.mov (src/resolve/make_dust.py) on V3 in Screen mode, over the text and the
            first seconds of the picture (Fusion particles do not pre-roll on out-of-order frames)
  a slow push-in on the words
NEVER call comp.Render() here: in Resolve it ends with a modal "render completed" box that blocks every scripting call until someone clicks it.
Run through the Resolve MCP:   exec(open(".../opening_fusion.py").read()); result = build_opening()
            stills for checking: result = opening_stills([40, 100, 150, 200, 250, 287])"""
R = "~/Movies/NAIWA_BEYOND"; FPS = 24
INK, INK2, WARM = (0.969, 0.945, 0.886), (0.910, 0.886, 0.831), (1.0, 0.80, 0.52)
T_CRED, T_N1, T_N2, T_N3, T_N4, T_OUT = 13, 71, 107, 143, 179, 247           # frames: credit in; the four piano notes (a frame early); words out
LINES = [  # name, text, font, style, size, tracking, y, colour, first frame, frames between characters, group
    ("Credit_zh", "syydaniel 作品", "Songti SC", "Regular", 0.0300, 1.22, 0.5 + 62 / 1608, INK, T_CRED, 1.6, "credit"),
    ("Credit_en", "A FILM BY SYYDANIEL", "Baskerville", "SemiBold", 0.0155, 1.50, 0.5 - 52 / 1608, INK2, T_CRED + 6, 0.8, "credit"),
    ("Line1_zh", "莲子能睡一千年。", "Songti SC", "Regular", 0.0425, 1.20, 0.5 + 196 / 1608, INK, T_N1, 2.6, "epi"),
    ("Line1_en", "A lotus seed can sleep a thousand years.", "Baskerville", "SemiBold Italic", 0.0188, 1.05, 0.5 - 132 / 1608, INK2, T_N2, 0.55, "epi"),
    ("Line2_zh", "找到水，它就会醒。", "Songti SC", "Regular", 0.0425, 1.20, 0.5 + 40 / 1608, INK, T_N3, 2.6, "epi"),
    ("Line2_en", "Find water, and it will wake.", "Baskerville", "SemiBold Italic", 0.0188, 1.05, 0.5 - 200 / 1608, INK2, T_N4, 0.55, "epi"),
]


def ss(a, d):
    """smoothstep from frame a over d frames, as a Fusion expression"""
    x = f"min(1,max(0,(time-({a}))/({d})))"; return f"({x}*{x}*(3-2*{x}))"


def _item():
    tl = project.GetCurrentTimeline(); T0 = tl.GetStartFrame()
    assert tl.GetName() == "NAIWA_BEYOND_finecut_v2", tl.GetName()
    return tl, [i for i in tl.GetItemListInTrack("video", 1) if i.GetStart() == T0 and i.GetName().startswith("black_plate")][0]


def build_opening(dust=False):
    tl, it = _item(); comp = it.GetFusionCompByIndex(1) if it.GetFusionCompCount() else it.AddFusionComp(); log = {}
    comp.Lock(); comp.CurrentTime = 0                                         # a new spline gets its first key at the comp's current time: keep that at 0
    for k, t in list(comp.GetToolList(False).items()):
        if t.ID not in ("MediaIn", "MediaOut"):
            t.Delete()
    mo = comp.FindTool("MediaOut1")

    def add(tid, name, x, y, **inp):
        t = comp.AddTool(tid, x, y); t.SetAttrs({"TOOLS_Name": name})
        for k, v in inp.items():
            t.SetInput(k.replace("__", "."), v, 0)
        return t

    def keys(tool, iid, kf):
        tool.AddModifier(iid, "BezierSpline"); kf = dict(kf); kf.setdefault(0, kf[min(kf)])       # (a new spline starts with a key of the default value at frame 0)
        for f, v in sorted(kf.items()):
            tool.SetInput(iid, v, f)

    def ease(f0, d, v0, v1, n=6):
        return {round(f0 + d * i / n, 2): v0 + (v1 - v0) * ((i / n) ** 2 * (3 - 2 * i / n)) for i in range(n + 1)}

    # ---- the ground: black, a breath of haze, the light
    bg = add("Background", "Black", 0, 0, TopLeftRed=0.0, TopLeftGreen=0.0, TopLeftBlue=0.0, TopLeftAlpha=1.0, Width=3840, Height=1608, UseFrameFormatSettings=1)
    haze = add("FastNoise", "Haze", 0, 2, Width=3840, Height=1608, UseFrameFormatSettings=1, Detail=3.0, Contrast=1.1, Brightness=-0.15, XScale=1.6, SeetheRate=0.035,
               Color1Red=0.0, Color1Green=0.0, Color1Blue=0.0, Color1Alpha=0.0, Color2Red=WARM[0], Color2Green=WARM[1] * 0.92, Color2Blue=WARM[2] * 0.8, Color2Alpha=1.0)
    haze.Center.SetExpression("Point(0.5 - time*0.00035, 0.5)")                         # the air drifts slowly to the left
    hmask = add("EllipseMask", "HazeShape", -1, 3, Width=1.5, Height=0.42, SoftEdge=0.30, Level=1.0)
    hmask.SetInput("Center", {1: 0.5, 2: 0.40}, 0)
    m_h = add("Merge", "AddHaze", 1, 1, ApplyMode="Screen")
    m_h.ConnectInput("Background", bg); m_h.ConnectInput("Foreground", haze); m_h.ConnectInput("EffectMask", hmask)
    m_h.Blend.SetExpression(f"0.05*{ss(10, 70)} + 0.10*{ss(T_N4, 150)} + 0.16*{ss(T_OUT - 10, 90)}")
    # the seed's light: a small ember under the words on the fourth note; before the picture it opens into a low wide band of dusty light
    light = add("FastNoise", "Light", 2, 2, Width=3840, Height=1608, UseFrameFormatSettings=1, Detail=4.0, Contrast=0.75, Brightness=0.28, XScale=2.6, SeetheRate=0.05,
                Color1Red=0.42, Color1Green=0.33, Color1Blue=0.21, Color1Alpha=1.0, Color2Red=1.0, Color2Green=0.84, Color2Blue=0.58, Color2Alpha=1.0)      # light with the grain of drifting dust in it
    light.Center.SetExpression("Point(0.5 - time*0.0006, 0.5)")
    lmask = add("EllipseMask", "LightShape", 2, 3, Level=1.0)
    lmask.SoftEdge.SetExpression(f"0.035 + 0.02*{ss(T_N4, 110)} + 0.20*{ss(T_OUT - 10, 90)}")
    lmask.Width.SetExpression(f"0.012 + 0.07*{ss(T_N4, 110)} + 1.25*{ss(T_OUT - 10, 90)}")
    lmask.Height.SetExpression(f"0.012 + 0.012*{ss(T_N4, 110)} + 0.05*{ss(T_OUT - 10, 90)}")
    lmask.Center.SetExpression(f"Point(0.5, 0.255 + 0.33*{ss(T_OUT - 10, 90)})")           # it rises to where the sky of the first shot is
    m_l = add("Merge", "AddLight", 3, 1, ApplyMode="Screen")
    m_l.ConnectInput("Background", m_h); m_l.ConnectInput("Foreground", light); m_l.ConnectInput("EffectMask", lmask)
    m_l.Blend.SetExpression(f"0.95*{ss(T_N4, 60)}*(0.92 + 0.08*sin(time*0.21)) - 0.42*{ss(T_OUT - 10, 90)}")
    last = m_l
    # ---- the dust
    if dust:
        em = add("pEmitter", "Motes", 4, 3, Number=0.9, NumberVariance=0.5, Lifespan=260, LifespanVariance=120, Velocity=0.00045, VelocityVariance=0.0004, Angle=180, AngleVariance=50)
        em.SetInput("Region", "CubeRgn", 0)
        for k, v in (("CubeRgn.Width", 1.25), ("CubeRgn.Height", 0.55), ("CubeRgn.Depth", 0.4)):
            em.SetInput(k, v, 0)
        em.SetInput("Style", "ParticleStyleBlob", 0)
        for k, v in (("ParticleStyle.Red", 1.0), ("ParticleStyle.Green", 0.90), ("ParticleStyle.Blue", 0.74), ("ParticleStyle.Size", 0.0026), ("ParticleStyle.SizeVariance", 0.0030),
                     ("ParticleStyle.FadeIn", 0.25), ("ParticleStyle.FadeOut", 0.35), ("ParticleStyle.AlphaLow", 0.25), ("ParticleStyle.AlphaHigh", 1.0)):
            em.SetInput(k, v, 0)
        tu = add("pTurbulence", "Air", 5, 3, XStrength=0.012, YStrength=0.012, ZStrength=0.012, Density=6.0); tu.ConnectInput("Input", em)
        pr = add("pRender", "MotesRender", 6, 3, Width=3840, Height=1608, UseFrameFormatSettings=1, PreGenerateFrames=260, KillParticlesThatLeaveTheView=0)
        pr.SetInput("OutputMode", "TwoD", 0); pr.ConnectInput("Input", tu)
        log["render_mode"] = pr.GetInput("OutputMode", 0)
        bl = add("Blur", "MotesSoft", 6, 2, XBlurSize=1.6); bl.ConnectInput("Input", pr)
        dmask = add("EllipseMask", "MotesLit", 5, 2, SoftEdge=0.30, Level=1.0)
        dmask.SetInput("Center", {1: 0.5, 2: 0.42}, 0)
        dmask.Width.SetExpression(f"0.85 + 0.6*{ss(T_N4, 150)}"); dmask.Height.SetExpression(f"0.36 + 0.3*{ss(T_N4, 150)}")
        m_d = add("Merge", "AddMotes", 5, 1, ApplyMode="Screen")
        m_d.ConnectInput("Background", last); m_d.ConnectInput("Foreground", bl); m_d.ConnectInput("EffectMask", dmask)
        m_d.Blend.SetExpression(f"0.22*{ss(6, 60)} + 0.55*{ss(T_N4, 120)}")
        last = m_d
    # ---- the words
    chain = {"credit": None, "epi": None}
    for i, (name, text, font, style, size, track, y, col, f0, gap, grp) in enumerate(LINES):
        t = add("TextPlus", name, -6 + i, 5, Width=3840, Height=1608, UseFrameFormatSettings=1, Font=font, Style=style, Size=size, CharacterSpacing=track,
                Red1=col[0], Green1=col[1], Blue1=col[2], VerticalJustificationNew=3, HorizontalJustificationNew=3, SoftnessOnFillColorToo1=1)
        t.SetInput("Center", {1: 0.5, 2: y}, 0)
        t.AddModifier("StyledText", "StyledTextFollower"); fo = t.StyledText.GetConnectedOutput().GetTool(); fo.SetAttrs({"TOOLS_Name": name + "_chars"})
        fo.SetInput("Text", text, 0); fo.SetInput("Order", 0, 0); fo.SetInput("DelayType", 0, 0); fo.SetInput("Delay", gap, 0)
        d_in = 22 if "zh" in name else 18
        keys(fo, "Opacity1", ease(f0, d_in, 0.0, 1.0)); fo.SetInput("SoftnessOnFillColorToo1", 1, 0)
        keys(fo, "SoftnessX1", ease(f0, d_in + 4, 7.0, 0.0)); keys(fo, "SoftnessY1", ease(f0, d_in + 4, 7.0, 0.0))
        if i == 0:
            log["font"] = (t.GetInput("Font", 0), t.GetInput("Style", 0)); log["follower_text"] = fo.GetInput("Text", 0)
        if chain[grp] is None:
            chain[grp] = t
        else:
            m = add("Merge", f"{grp}_{i}", -6 + i, 6); m.ConnectInput("Background", chain[grp]); m.ConnectInput("Foreground", t); chain[grp] = m
    # the credit leaves before the first note; the epigraph leaves together before the picture
    words = add("Merge", "Words", -2, 8); words.ConnectInput("Background", chain["epi"]); words.ConnectInput("Foreground", chain["credit"])
    words.Blend.SetExpression(f"1 - {ss(50, 15)}")
    glow = add("SoftGlow", "WordsHalation", -2, 9, Gain=0.55, XGlowSize=9.0, Threshold=0.0); glow.ConnectInput("Input", words)
    push = add("Transform", "PushIn", -2, 10); push.ConnectInput("Input", glow); push.Size.SetExpression("1 + 0.035*time/336")
    m_w = add("Merge", "AddWords", 7, 1); m_w.ConnectInput("Background", last); m_w.ConnectInput("Foreground", push)
    m_w.Blend.SetExpression(f"1 - {ss(T_OUT, 26)}*(time > 100 and 1 or 0)")
    mo.ConnectInput("Input", m_w)
    comp.Unlock()
    log["tools"] = len(comp.GetToolList(False)); return log


def opening_text(on=True):
    """the words of the opening on / off (off for the TEXTLESS master: the vertical version sets them itself, larger). The dust and the light stay."""
    tl, it = _item(); comp = it.GetFusionCompByIndex(1); m = comp.FindTool("AddWords")
    m.Blend.SetExpression(f"1 - {ss(T_OUT, 26)}*(time > 100 and 1 or 0)" if on else "0")
    return dict(on=on, blend_at_150=m.GetInput("Blend", 150))


def opening_stills(frames, out=None, wait=2.5):
    """timeline frames -> PNG stills (the timeline's own output, as it will render)"""
    import os, time
    tl, it = _item(); T0 = tl.GetStartFrame(); out = out or f"{R}/resolve/opening_v2/_stills"; os.makedirs(out, exist_ok=True); done = []
    for f in frames:
        n = T0 + f; tc = "%02d:%02d:%02d:%02d" % (n // (3600 * FPS), n // (60 * FPS) % 60, n // FPS % 60, n % FPS)
        tl.SetCurrentTimecode(tc); time.sleep(wait); p = f"{out}/f{f:04d}.png"            # (without the wait the still is the PREVIOUS frame: Fusion has not rendered yet)
        done.append((f, tc, bool(project.ExportCurrentFrameAsStill(p))))
    return done
