"""The end of the film on finecut_v2: a wall of photographs from the film, in Fusion, like a look back: each print comes with a short
story of how that scene was made, then the credits and the thanks.
It sits on resolve/fx_v1/black_plate_long_v1.mov on V1 from the end of the last shot (timeline frame START = 11029) to the end
(START + LENGTH), under the song 《留灯》:
  0 - 2.8 s      black: the song comes first
  2.8 s          the ground and its warm haze come up
  T1 + k * DT    print k comes up large with its story on the right, then goes to its place on the wall (the prints already on the
                 wall go soft and dim while another one is in front); the first print is the last shot of the film (G10)
  T_ALL          every print on the wall, all sharp again; then the wall darkens
  T_CARDS        the credits: four cards over the dark wall; T_THANKS: 谢谢观看; to black at the end
The words of the song run at the foot of the frame (LYRICS_T), on a soft dark band until the wall is dark.
Prints: resolve/wall_v1/photos/<id>_print.png (graded stills of the v2 timeline, titles off, with a warm border and a shadow).
Run through the Resolve MCP:  exec(open(".../credits_wall.py").read()); result = build_wall()   stills: wall_stills([..comp frames..])
NEVER comp.Render() (modal box)."""
R = "~/Movies/NAIWA_BEYOND"; FPS = 24; START = 11029
LENGTH = __import__("json").load(open(f"{R}/audio/v8/cut.json"))["end_frames"] - START      # as long as the song (audio/v8/inserts.json CREDITS)
PH = f"{R}/resolve/wall_v1/photos"
INK, INK2, DIM = (0.969, 0.945, 0.886), (0.84, 0.81, 0.75), (0.62, 0.60, 0.56)
# id, how that scene was made (zh, en). Every line is from the project's own records (the production notes, the render logs, the scripts).
PRINTS = [
    ("G10", "全片 11077 帧，每一帧都是单独渲染的，没有一帧是插出来的", "11,077 frames, every one rendered; not one interpolated"),
    ("ACT1a", "第一幕只有一种风：低、干，里面听不到一点水声", "Act One has a single wind: low, dry, with no sound of water in it"),
    ("ACT1b", "爷爷递出莲子时，大提琴第一次唱出“承诺”那一句", "As Grandpa hands over the seed, the cello sings the promise for the first time"),
    ("ACT1c", "发射的冲击波：声音先抽空半秒，再整个炸开", "The launch: the sound drops out for half a second, then everything hits"),
    ("ACT2a", "太空里的银河全景来自 ESO 的天文照片", "The Milky Way out here is a panorama by ESO / S. Brunier"),
    ("ACT2b", "黑洞前，是全片唯一一段完全的寂静：四秒", "Before the black hole: the film's only total silence, four seconds"),
    ("ACT2c", "莲子发芽的那一刻，主旋律第一次变成了大调", "When the seed sprouts, the theme turns major for the first time"),
    ("A1", "第三幕的每个像素只采样 8 次，剩下的交给降噪", "Act Three takes only 8 samples per pixel; the denoiser does the rest"),
    ("A4", "降落在潟湖边：主题第一次在大调里完整地出现", "Landing by the lagoon: the first full statement of the theme in major"),
    ("B2", "第一眼看到新世界时，“承诺”那一句在大调里回来了", "At his first look at the new world, the promise returns in major"),
    ("B4", "这根吸管改了 4 次：胳膊比到嘴的距离短 10 厘米，只好让吸管自己站着", "This straw was redone 4 times: his arm was 10 cm too short, so it stands on its own"),
    ("B7b", "瀑布这几镜，每一帧要渲染半分钟左右", "The waterfall shots took about half a minute per frame"),
    ("C1", "莲子落水的那一下，竖琴跟着刮了一串", "As the seed drops into the water, the harp runs up with it"),
    ("C3", "第一夜，草丛里的点点光，每一盏都有自己的一个音，从四周亮起", "The first night: every small light in the grass has its own note, all around you"),
    ("D4", "雨声分三层：远处的，近处的，打在船壳上的", "The rain is three layers: far away, close by, and on the ship's hull"),
    ("E2", "莲花开放这一镜 192 帧，花瓣一片一片地打开", "The flower opening is 192 frames, petal by petal"),
    ("E4", "46 根莲茎，被一根一根挪回到花头的正下方", "46 lotus stalks were moved, one by one, back under their flowers"),
    ("E4d", "极光下，主题转到了降 B 大调", "Under the aurora the theme moves to B flat major"),
    ("G2", "母舰到来，铜管和合唱一起唱主题：全片最响的地方", "The mothership: brass and chorus sing the theme, the loudest moment of the film"),
    ("G8", "胳膊前那片草，是 0.8 米外的一棵荠菜：找到它，清掉，重渲", "The blade by his arm was a weed 0.8 m away: found, cleared, rendered again"),
]
COLS, ROWS = 5, 4
SLOT = [(0.095 + 0.142 * (k % COLS), 0.845 - 0.20 * (k // COLS)) for k in range(COLS * ROWS)]      # (clear of the words at the foot)
TILT = [((k * 37) % 9 - 4) * 0.8 for k in range(COLS * ROWS)]                       # a few degrees, this way and that
S_SLOT, S_FEAT, S_FULL = 0.29, 1.18, 3840 / 1600.0                              # sizes of a print: on the wall, featured, filling the frame
FEAT = (0.385, 0.60); T1, HOLD = 5.0, 4.6; END_S = LENGTH / FPS; T_THANKS = END_S - 13.5; CARD_S = 6.5; T_CARDS = T_THANKS - 0.5 - 4 * CARD_S
DT = (T_CARDS - 3.0 - 1.0 - HOLD - T1) / 19.0          # FEAT the featured place, T1 when the first print comes, DT the gap, HOLD how long one stays in front


T_ALL = T1 + (len(PRINTS) - 1) * DT + HOLD + 1.0                                    # every print on the wall, all sharp again (= T_CARDS - 3)
# the story of each print on the right, the words of the song at the foot, and the credits only at the end, in four
# cards over the darkened wall, then the thanks
CARDS = [
    "主创\nCREDITS\n\n导演 · 故事 · 制作  syydaniel\n\n奶蛙  Naiwa\n爷爷  Grandpa\n莲 · 飞船智能  Lian, the ship\n三个角色的声音由 Qwen3-TTS 合成",
    "人工智能协作\nMADE WITH\n\nClaude Code · Claude Opus (Anthropic)\n场景  动画  渲染  剪辑  配乐  声音  歌词\n\nCodex (OpenAI)  前期搭建\nGPT Image (OpenAI)  贴图与参考图\nWhisper  对白与歌词检查",
    "音乐\nMUSIC\n\n片尾曲《留灯》  演唱与钢琴由 ACE-Step 1.5 生成\nACE Studio · StepFun\n\n配乐  Sonatina Symphonic Orchestra\nMattias Westlund · CC Sampling Plus 1.0\nSalamander Grand Piano · Alexander Holm · CC BY 3.0\nFluidSynth",
    "软件与素材\nSOFTWARE AND ASSETS\n\nBlender · DaVinci Resolve · FFmpeg · Python\nbotaniq · aquatiq · KitBash3D\nCloudscapes · Space Opera Textures · Poly Haven\nArcticDEM · ESO / S. Brunier · Solar System Scope\nApple IR · Apple HRTF · LAION CLAP\nFinal Cut Pro / Fairlight sound libraries",
]
CREDITS = [(T_CARDS + k * CARD_S, T_CARDS + (k + 1) * CARD_S - 0.6, c) for k, c in enumerate(CARDS)]
# the words of the song (zh, en), timed on the chosen take by music/v8/lyric/align_lyrics.py (Whisper), wall time = time in the take
LYR = [  # 《留灯》 (a story in every verse, the hook only in the first half of each chorus; music/v8/lyric/lyrics_v12.txt)
    ("泥土裂成一张旧网", "The soil has cracked into an old net"), ("池塘里只剩月光", "only moonlight is left in the pond"),
    ("风把干草吹得很响", "the wind rattles the dry grass"), ("夜里听不见蛙唱", "and no frog sings at night"),
    ("爷爷把种子放我掌上", "Grandpa put a seed in my palm"), ("说等它开花就会亮", "and said: when it flowers, it will glow"),
    ("所谓彼岸不是远方", "The other shore is not a faraway place"), ("是有人替你守着光", "it is someone keeping the light for you"),
    ("走得再远也别心慌", "however far you go, do not be afraid"), ("留一盏灯  照你回乡", "a lamp is left on to light your way home"),
    ("我把脸贴着舷窗", "I pressed my face against the window"), ("看星星一颗颗退场", "and watched the stars leave one by one"),
    ("最黑的地方没声响", "in the darkest place there was no sound"), ("只有心跳在胸膛", "only my heart, beating in my chest"),
    ("直到一滴雨落在脸上", "until a drop of rain fell on my face"), ("我把种子放进池塘", "and I laid the seed in a pond"),
    ("所谓彼岸不是远方", "The other shore is not a faraway place"), ("是有人替你守着光", "it is someone keeping the light for you"),
    ("看水底慢慢发亮", "see the water slowly begin to glow"), ("那是我给你的方向", "that is the way I am showing you"),
    ("一千年像一次呼吸", "A thousand years are like a single breath"), ("种子从没怀疑过雨", "the seed never doubted the rain"),
    ("等待原来不是距离", "waiting was never distance"), ("是我们在同一个梦里", "it was us, inside the same dream"),
    ("我跑过湿湿的草场", "I run across the wet meadow"), ("你就在灯下张望", "and there you are, looking out beneath the lamp"),
    ("所谓彼岸不是远方", "The other shore is not a faraway place"), ("是我们替彼此守着光", "it is us, keeping the light for each other"),
    ("以后换我为你点亮", "from now on, I will light it for you"), ("留一盏灯  照你回乡", "a lamp is left on to light your way home"),
    ("灯还亮着  在池塘旁", "the lamp is still burning, beside the pond")]


STORY_ZH = {  # the stories broken by hand for the narrow column on the right
    "G10": "全片 11077 帧，\n每一帧都是单独渲染的，\n没有一帧是插出来的", "ACT1a": "第一幕只有一种风：\n低、干，\n里面听不到一点水声",
    "ACT1b": "爷爷递出莲子时，\n大提琴第一次唱出\n“承诺”那一句", "ACT1c": "发射的冲击波：\n声音先抽空半秒，\n再整个炸开", "ACT2a": "太空里的银河全景\n来自 ESO 的天文照片",
    "ACT2b": "黑洞前，\n是全片唯一一段完全的寂静：\n四秒", "ACT2c": "莲子发芽的那一刻，\n主旋律第一次变成了大调", "A1": "第三幕的每个像素\n只采样 8 次，\n剩下的交给降噪",
    "A4": "降落在潟湖边：\n主题第一次在大调里\n完整地出现", "B2": "第一眼看到新世界时，\n“承诺”那一句\n在大调里回来了",
    "B4": "这根吸管改了 4 次：\n胳膊比到嘴的距离短 10 厘米，\n只好让吸管自己站着", "B7b": "瀑布这几镜，\n每一帧要渲染半分钟左右", "C1": "莲子落水的那一下，\n竖琴跟着刮了一串",
    "C3": "第一夜，草丛里的点点光，\n每一盏都有自己的一个音，\n从四周亮起", "D4": "雨声分三层：\n远处的，近处的，\n打在船壳上的", "E2": "莲花开放这一镜 192 帧，\n花瓣一片一片地打开",
    "E4": "46 根莲茎，\n被一根一根挪回到\n花头的正下方", "E4d": "极光下，\n主题转到了降 B 大调", "G2": "母舰到来，\n铜管和合唱一起唱主题：\n全片最响的地方",
    "G8": "胳膊前那片草，\n是 0.8 米外的一棵荠菜：\n找到它，清掉，重渲"}


def lyric_times():
    """[(zh, en, start s, end s)] on the wall's clock, or [] while no take is chosen. From music/v8/lyric/align_lyrics.py: each lyric line matched in
    order against what Whisper heard (its "text" can repeat a passage: that is Whisper, not the singer; the ordered match is used). A line
    matched over more than 9 s keeps only its last 5 s; lines not heard share the gap between their neighbours; a line never runs into the next."""
    import json, os
    tk = f"{R}/music/v8/score/dry/song_take.txt"
    if not os.path.exists(tk): return []
    j = json.load(open(f"{R}/music/v8/lyric/align7/" + os.path.basename(open(tk).read().strip())[:8] + ".json")); L = j["lines"]; n = len(L)
    st = [l["start"] for l in L]; en = [l["end"] for l in L]
    for i in range(n):
        if st[i] is not None and en[i] - st[i] > 9.0: st[i] = en[i] - 5.0
    i = 0
    while i < n:
        if st[i] is None:
            k = i
            while k < n and st[k] is None: k += 1
            a = en[i - 1] if i > 0 else 0.0; b = st[k] if k < n else a + 4.0 * (k - i); step = (b - a) / (k - i)
            for m in range(k - i): st[i + m], en[i + m] = a + m * step + 0.2, a + (m + 1) * step - 0.2
            i = k
        else:
            i += 1
    out = []
    for i in range(n):
        e = en[i] + 0.9 if i == n - 1 else min(en[i] + 0.9, st[i + 1] - 0.15)
        out.append((LYR[i][0], LYR[i][1], max(0.0, st[i] - 0.25), max(e, st[i] + 1.2)))
    return out


LYRICS_T = lyric_times()


def wrap_zh(t, n):
    """lines at most n wide (a Chinese character 1, a Latin letter, digit or space 0.5), broken after a punctuation mark when one is near;
    a punctuation mark never begins a line"""
    w = lambda c: 1.0 if ord(c) > 0x2E80 else 0.5
    out = []; cur = ""
    for c in t.strip():
        if cur and c not in "，。：；、”」）" and sum(map(w, cur + c)) > n:
            cut = max((j + 1 for j, x in enumerate(cur) if x in "，。：；、" and j >= len(cur) - 8), default=len(cur))
            out.append(cur[:cut].strip()); cur = cur[cut:]
        cur += c
    return "\n".join(out + [cur.strip()])


def wrap_en(t, n):
    out, cur = [], ""
    for w in t.split(" "):
        if cur and len(cur) + 1 + len(w) > n: out.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    return "\n".join(out + [cur])


def ss(a, d):
    x = f"min(1,max(0,(time-({a}))/({d})))"; return f"({x}*{x}*(3-2*{x}))"


def _item():
    tl = project.GetCurrentTimeline(); T0 = tl.GetStartFrame()
    assert tl.GetName() == "NAIWA_BEYOND_finecut_v2", tl.GetName()
    return tl, [i for i in tl.GetItemListInTrack("video", 1) if i.GetStart() == T0 + START and i.GetName().startswith("black_plate_long")][0]


def new_comp(it):
    """a new composition on the item, made the active one; the item's other compositions deleted (the active one cannot be deleted, so this order) -> (comp, name)"""
    before = list(it.GetFusionCompNameList() or []); comp = it.AddFusionComp(); after = list(it.GetFusionCompNameList() or [])
    name = [n for n in after if n not in before][0]; it.LoadFusionCompByName(name)
    for nm in before: it.DeleteFusionCompByName(nm)
    return comp, name


def realize(it, path, name):
    """Resolve 21 here: a composition built tool by tool through the API renders BLACK on the timeline (and in Deliver); the same composition written
    to a .comp file and imported renders. So: export what was built, import it, make the import the active one, delete the built one."""
    names = list(it.GetFusionCompNameList() or []); ok = it.ExportFusionComp(path, names.index(name) + 1)
    it.ImportFusionComp(path); after = list(it.GetFusionCompNameList() or []); new = [n for n in after if n not in names][0]
    loaded = bool(it.LoadFusionCompByName(new)); it.DeleteFusionCompByName(name)
    return dict(exported=ok, names=list(it.GetFusionCompNameList() or []), active=new, loaded=loaded)


def build_wall():
    """build into the item's composition through the API, export it to a file, import that file onto the item and make
    it the active one (a composition only built through the API renders black).
    The last shot fades to black on the timeline, the song begins on black, the wall comes up from 2.8 s; every print on
    the wall goes soft and dim while another one is in front."""
    tl, it = _item(); comp = it.GetFusionCompByIndex(1) if it.GetFusionCompCount() else it.AddFusionComp(); log = {}
    K = 1.0; log["K"] = K                                                                   # Fusion sizes are relative to the frame: the same at 1920 as at 3840
    comp.Lock(); comp.CurrentTime = 0
    for k, t in list(comp.GetToolList(False).items()):
        if t.ID not in ("MediaIn", "MediaOut"): t.Delete()
    mo = comp.FindTool("MediaOut1")

    def add(tid, name, x, y, **inp):
        t = comp.AddTool(tid, x, y); t.SetAttrs({"TOOLS_Name": name})
        for k, v in inp.items(): t.SetInput(k.replace("__", "."), v, 0)
        return t

    def text(name, x, y, s, size, col, cx, cy, font="Songti SC", style="Regular", track=1.05, just=1, spacing=1.0):
        t = add("TextPlus", name, x, y, Width=3840, Height=1608, UseFrameFormatSettings=1, Font=font, Style=style, Size=size, CharacterSpacing=track, LineSpacing=spacing,
                Red1=col[0], Green1=col[1], Blue1=col[2], HorizontalJustificationNew=just, VerticalJustificationNew=3)
        t.SetInput("StyledText", s, 0); t.SetInput("Center", {1: cx, 2: cy}, 0); return t

    # black, then the ground comes up: near black and a breath of the warm haze of the opening
    bg = add("Background", "Ground", 0, 0, TopLeftRed=0.012, TopLeftGreen=0.010, TopLeftBlue=0.008, TopLeftAlpha=1.0, Width=3840, Height=1608, UseFrameFormatSettings=1)
    hz = add("FastNoise", "Haze", 0, 1, Width=3840, Height=1608, UseFrameFormatSettings=1, Detail=3.0, Contrast=1.0, Brightness=-0.2, XScale=1.8, SeetheRate=0.03,
             Color1Red=0, Color1Green=0, Color1Blue=0, Color1Alpha=0, Color2Red=0.55, Color2Green=0.42, Color2Blue=0.28, Color2Alpha=1)
    mh = add("Merge", "AddHaze", 1, 0, ApplyMode="Screen"); mh.ConnectInput("Background", bg); mh.ConnectInput("Foreground", hz); mh.Blend.SetExpression(f"0.10*{ss(2.8 * FPS, 60)}")
    wall = add("Background", "WallBase", 2, 2, TopLeftAlpha=0.0, Width=3840, Height=1608, UseFrameFormatSettings=1); last = wall
    for k, (pid, zh, en) in enumerate(PRINTS):
        ld = add("Loader", f"Print_{pid}", 2 + k, 4); ld.SetInput("Clip", f"{PH}/{pid}_print.png", 0)        # (no digits before the extension: Fusion would read "G10.png" as frame 10 of a sequence)
        try: ld.SetInput("Loop", 1, 0); ld.SetInput("HoldLastFrame", 9999, 0)
        except Exception: pass
        bl = add("Blur", f"Soft_{pid}", 2 + k, 3); bl.ConnectInput("Input", ld)
        m = add("Merge", f"Place_{pid}", 2 + k, 2); m.ConnectInput("Background", last); m.ConnectInput("Foreground", bl); last = m
        sx, sy = SLOT[k]; a_ = TILT[k]
        ta = (T1 + k * DT) * FPS; th = ta + HOLD * FPS; ap = ss(ta, 16); mv = ss(th, 24); settle = th + 26
        m.Blend.SetExpression(ap); m.Center.SetExpression(f"Point({FEAT[0]} + ({sx} - {FEAT[0]})*{mv}, {FEAT[1]} + ({sy} - {FEAT[1]})*{mv})")
        m.Size.SetExpression(f"({S_FEAT * K}*(0.94 + 0.06*{ap}))*(1 - {mv}) + {S_SLOT * K}*{mv}"); m.Angle.SetExpression(f"{a_}*{mv}")
        # on the wall and another print in front: dim and soft; all sharp again for the end
        m.Gain.SetExpression(f"1 - 0.42*{ss(settle, 12)}*(1 - {ss(T_ALL * FPS, 30)})")
        bl.XBlurSize.SetExpression(f"{26 * K}*{ss(settle, 14)}*(1 - {ss(T_ALL * FPS, 30)})")
    zoom = add("Transform", "WallStepsBack", 2 + len(PRINTS), 1); zoom.ConnectInput("Input", last); zoom.Size.SetExpression("1")
    zoom.Center.SetExpression("Point(0.5, 0.5)")                                                          # no stepping back: the wall goes to black
    mw = add("Merge", "WallOnGround", 3 + len(PRINTS), 0); mw.ConnectInput("Background", mh); mw.ConnectInput("Foreground", zoom); top = mw
    # the words at the foot of the frame sit on a soft dark band, never on a busy picture
    band = add("Background", "WordsBand", 3 + len(PRINTS), -2, TopLeftRed=0.0, TopLeftGreen=0.0, TopLeftBlue=0.0, TopLeftAlpha=1.0, Width=3840, Height=1608, UseFrameFormatSettings=1)
    bmask = add("RectangleMask", "WordsBandShape", 4 + len(PRINTS), -2, Width=0.62, Height=0.14, SoftEdge=0.06); bmask.SetInput("Center", {1: 0.5, 2: 0.082}, 0)
    mb = add("Merge", "UnderTheWords", 4 + len(PRINTS), 0); mb.ConnectInput("Background", top); mb.ConnectInput("Foreground", band); mb.ConnectInput("EffectMask", bmask)
    mb.Blend.SetExpression(f"0.65*{ss(T1 * FPS, 12)}*(1 - {ss((T_ALL + 3) * FPS, 24)})"); top = mb        # (under the words of the song until the wall is dark)
    # the story of each print, on the right, while it is in front
    for k, (pid, zh, en) in enumerate(PRINTS):
        ta = (T1 + k * DT) * FPS; a0, a1 = ta + 10, ta + (DT - 0.35) * FPS
        z = STORY_ZH.get(pid) or wrap_zh(zh, 15); e = wrap_en(en, 34); nz, ne = z.count("\n") + 1, e.count("\n") + 1
        hz, he, gap = nz * 0.036, ne * 0.025, 0.028; ytop = 0.60 + (hz + gap + he) / 2
        t1 = text(f"Story_{pid}_zh", 2 + k, 6, z, 0.0150, INK, 0.865, ytop - hz / 2, spacing=1.2)
        t2 = text(f"Story_{pid}_en", 2 + k, 7, e, 0.0100, INK2, 0.865, ytop - hz - gap - he / 2, font="Baskerville", style="Italic", track=1.02, spacing=1.15)
        for t in (t1, t2):
            mm = add("Merge", f"Over_{t.Name}", 2 + k, 5 if t is t1 else 8); mm.ConnectInput("Background", top); mm.ConnectInput("Foreground", t); mm.Blend.SetExpression(f"{ss(a0, 12)}*(1 - {ss(a1, 12)})"); top = mm
    # the wall darkens and softens for the credits
    dark = add("BrightnessContrast", "WallDarkens", 34, 4); dark.ConnectInput("Input", top); dark.Gain.SetExpression(f"1 - {ss((T_ALL + 1) * FPS, 48)}")
    blur = add("Blur", "WallSoftens", 35, 4); blur.ConnectInput("Input", dark); blur.XBlurSize.SetExpression("0")
    top = blur
    # the words of the song at the foot, as they are sung (never darkened)
    for k, (zh, en, s0, s1) in enumerate(LYRICS_T):
        t1 = text(f"Lyric_{k}_zh", 40 + k, 6, zh, 0.0170, INK, 0.5, 0.108, track=1.08); t2 = text(f"Lyric_{k}_en", 40 + k, 7, en, 0.0106, INK2, 0.5, 0.060, font="Baskerville", style="Italic", track=1.02)
        for t in (t1, t2):
            mm = add("Merge", f"Over_{t.Name}", 40 + k, 5 if t is t1 else 8); mm.ConnectInput("Background", top); mm.ConnectInput("Foreground", t); mm.Blend.SetExpression(f"{ss(s0 * FPS, 6)}*(1 - {ss(s1 * FPS, 8)})"); top = mm
    # the credits at the end, one card after another over the dark wall
    for k, (s0, s1, s) in enumerate(CREDITS):
        t = text(f"Credits_{k}", 26 + k, 6, s, 0.0135, INK, 0.5, 0.57, spacing=1.2)
        mm = add("Merge", f"Over_Credits_{k}", 26 + k, 5); mm.ConnectInput("Background", top); mm.ConnectInput("Foreground", t); mm.Blend.SetExpression(f"{ss(s0 * FPS, 18)}*(1 - {ss(s1 * FPS, 18)})"); top = mm
    # thank you
    for name, s, size, font, style, cy, t0 in (("Thanks_zh", "谢谢观看", 0.040, "Songti SC", "Regular", 0.53, T_THANKS), ("Thanks_en", "THANK YOU FOR WATCHING", 0.0115, "Baskerville", "SemiBold", 0.425, T_THANKS + 1),
                                                ("Copyright", "© 2026 syydaniel", 0.0095, "Baskerville", "Regular", 0.375, T_THANKS + 2)):
        t = text(name, 36, 6, s, size, INK, 0.5, cy, font=font, style=style, track=1.25 if name == "Thanks_zh" else 1.4)
        mm = add("Merge", f"Over_{name}", 36, 5); mm.ConnectInput("Background", top); mm.ConnectInput("Foreground", t); mm.Blend.SetExpression(f"{ss(t0 * FPS, 30)}"); top = mm
    fade = add("BrightnessContrast", "ToBlack", 38, 4); fade.ConnectInput("Input", top); fade.Gain.SetExpression(f"{ss(2.8 * FPS, 30)}*(1 - {ss(LENGTH - 72, 60)})")       # black at the start (the song comes first) and at the end
    mo.ConnectInput("Input", fade)
    comp.Unlock(); log["tools"] = len(comp.GetToolList(False))
    path = f"{R}/resolve/wall_v1/wall_v1.comp"; log["exported"] = bool(it.ExportFusionComp(path, 1)); log["imported"] = bool(it.ImportFusionComp(path))
    nms = list(it.GetFusionCompNameList() or []); log["loaded"] = bool(nms and it.LoadFusionCompByName(nms[-1])); log["names"] = nms; return log


def wall_text(on=True):
    """the words of the wall on / off (off for the TEXTLESS master: the vertical version sets them itself, larger, around the picture).
    Pass-through on the merges that lay words (and the dark band under them); the prints, the haze and the fades stay."""
    tl, it = _item(); comp = it.GetFusionCompByName(list(it.GetFusionCompNameList() or [])[-1]); n = 0
    for t in comp.GetToolList(False).values():
        nm = t.GetAttrs("TOOLS_Name")
        if nm.startswith("Over_") or nm == "UnderTheWords":
            t.SetAttrs({"TOOLB_PassThrough": not on}); n += 1
    return dict(on=on, merges=n)


def wall_stills(frames, out=None, wait=5.0):
    import os, time
    tl, it = _item(); T0 = tl.GetStartFrame(); out = out or f"{R}/resolve/wall_v1/_stills"; os.makedirs(out, exist_ok=True); done = []
    for f in frames:
        n = T0 + START + f; tc = "%02d:%02d:%02d:%02d" % (n // (3600 * FPS), n // (60 * FPS) % 60, n // FPS % 60, n % FPS)
        tl.SetCurrentTimecode(tc); time.sleep(wait); p = f"{out}/w{f:05d}.png"; done.append((f, bool(project.ExportCurrentFrameAsStill(p))))
    return done
