"""Full rough cut (system python3 + ffmpeg): the Act 1 and Act 2 preview masters + the Act 3 animatic (work/bay/anim/<id>
frames, every STEP-th frame, motion-interpolated to 24 fps; non-bay shots = caption cards; a small corner label per shot)
with audio/act3_rough_mix.wav. -> previews/奶蛙彼岸_全片粗剪v3_手机.mp4 (1280x536, 24 fps, <= 30 MB) and
previews/奶蛙彼岸_第三幕_动态分镜v1_手机.mp4; PC=1: full frames, previews/奶蛙彼岸_全片粗剪<TAG>_电脑.mp4."""
import glob, os, subprocess, json
from PIL import Image, ImageDraw, ImageFont
R = "~/Movies/NAIWA_BEYOND"; A = f"{R}/" + os.environ.get("ANIMDIR", "work/bay/anim"); T = f"{A}/_cut"; FPS = 24
PC = os.environ.get("PC") == "1"                                       # computer version: full frames, no phone squeeze
W, H = (1920, 804) if PC else (1280, 536)
TAG = os.environ.get("TAG", "v4")
exec(open(f"{R}/src/bay/shots_v2.py").read())
os.makedirs(T, exist_ok=True)
FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"
F1, F2, F3 = ImageFont.truetype(FONT, 18), ImageFont.truetype(FONT, 34), ImageFont.truetype(FONT, 22)


def run(cmd):
    subprocess.run(cmd, check=True)


def label_png(text, path):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    tw = d.textlength(text, font=F1); d.rectangle((W - tw - 26, H - 34, W - 6, H - 8), fill=(0, 0, 0, 110))
    d.text((W - tw - 16, H - 31), text, font=F1, fill=(235, 225, 190, 230)); im.save(path)


def card(text, sub, path):
    im = Image.new("RGB", (W, H), (12, 14, 20)); d = ImageDraw.Draw(im)
    lines, cur = [], ""
    for ch in text:
        if d.textlength(cur + ch, font=F2) > W - 200:
            lines.append(cur); cur = ch
        else:
            cur += ch
    lines.append(cur); y = H // 2 - 26 * len(lines)
    for ln in lines:
        d.text(((W - d.textlength(ln, font=F2)) / 2, y), ln, font=F2, fill=(215, 218, 226)); y += 52
    d.text(((W - d.textlength(sub, font=F3)) / 2, y + 16), sub, font=F3, fill=(150, 160, 175)); im.save(path)


# the 2D inserts (A2 / F1 / F4, inserts.py) show the flower photo: refresh them once the E4 animatic exists
if glob.glob(f"{A}/E4/f*.png") and (not glob.glob(f"{A}/F1/f*.png") or
                                     os.path.getmtime(sorted(glob.glob(f"{A}/E4/f*.png"))[-1]) > os.path.getmtime(f"{A}/F1/f0001.png")):
    run(["python3", f"{R}/src/bay/inserts.py", "F1,F4"])
TEMP_NOTE = {"F1": "（临时界面）", "F4": "（临时：第一幕素材合成）"}   # A2 is a full render (no note)
TEMP_NOTE.update(json.loads(os.environ.get("EXTRA_NOTES", "{}")))          # interim cuts: e.g. {"B7": "（旧版，正在重渲）"}
# burned-in Chinese subtitles for the VO (this ffmpeg has no libass / drawtext): PIL PNGs at the cue times of a3_audio.VO,
# composited INTO the shot frames below (ffmpeg overlays with time windows show only the first line, and looped
# stills duplicate frames)
import re
CHV = json.load(open(f"{R}/vo/choice.json"))
VO = eval(re.search(r"VO = (\[.*?\])\n", open(f"{R}/src/bay/a3_audio.py").read(), re.S).group(1))
starts, tt = {}, 0.0
for s_ in SHOTS:
    starts[s_["id"]] = tt; tt += float(s_["dur"])
FS = ImageFont.truetype(FONT, 30)
SUBW = []                                                                # (t0, t1, PIL image) in Act 3 time
for k, (sid_, key, off, gain) in enumerate(VO):
    if sid_ not in starts or key not in CHV:
        continue
    c = CHV[key]; t0 = starts[sid_] + off; t1 = t0 + float(c.get("dur", 2.0)) + 0.7
    col = (150, 225, 232) if c["speaker"] == "lian" else ((214, 206, 190) if key == "L02" else (242, 238, 228))
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); txt = c["text"]
    x = (W - dr.textlength(txt, font=FS)) / 2; y = H - 84
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)):
        dr.text((x + dx, y + dy), txt, font=FS, fill=(0, 0, 0, 170))
    dr.text((x, y), txt, font=FS, fill=col + (255,)); SUBW.append((t0, t1, im))
parts = []
ONLY_SHOTS = os.environ.get("ONLY_SHOTS", "").split(",") if os.environ.get("ONLY_SHOTS") else None   # test a few shots only
for s in SHOTS:
    sid, dur = s["id"], float(s["dur"]); out = f"{T}/{sid}.mp4"
    if ONLY_SHOTS and sid not in ONLY_SHOTS:
        continue
    frames = sorted(glob.glob(f"{A}/{sid}/f*.png"))
    lab = f"{T}/{sid}_label.png"; label_png((f"第三幕 粗剪 {TAG} · {sid}" if PC else f"第三幕 动态分镜 v1 · {sid}") + TEMP_NOTE.get(sid, ""), lab)
    if len(frames) >= 2:
        nums = [int(os.path.basename(f)[1:5]) for f in frames]; step = max(1, nums[1] - nums[0])
        seq = f"{T}/{sid}_seq"; os.makedirs(seq, exist_ok=True)
        for f in glob.glob(f"{seq}/*.png"):
            os.remove(f)
        for i, f in enumerate(frames):
            os.symlink(f, f"{seq}/{i:04d}.png")
        # hold the last frame so the interpolated clip really lasts dur (minterpolate drops the tail; tpad before an
        # overlay does not extend it)
        extra = max(2, int((dur - len(frames) * step / FPS) * FPS / step) + 3)
        for k in range(extra):
            os.symlink(frames[-1], f"{seq}/{len(frames) + k:04d}.png")
        # one pixel format per clip: A2 mixes renders (RGBA) with generated white-out frames (RGB); every
        # format change re-initialises ffmpeg's filter graph and drops frames (measured on A2: 108 of 120 frames left)
        _modes = {}
        for i_ in range(len(frames) + extra):
            _modes.setdefault(Image.open(f"{seq}/{i_:04d}.png").mode, []).append(i_)
        if len(_modes) > 1:
            _main = max(_modes, key=lambda k_: len(_modes[k_]))
            for _md, _ids in _modes.items():
                if _md == _main:
                    continue
                for i_ in _ids:
                    _fp = f"{seq}/{i_:04d}.png"; _im = Image.open(_fp).convert(_main); os.unlink(_fp); _im.save(_fp)
            print("clip", sid, "pixel formats unified to", _main, {k_: len(v_) for k_, v_ in _modes.items()}, flush=True)
        ns_ = 0
        for i_ in range(len(frames) + extra):                            # this shot's subtitle frames (Act 3 time)
            t_ = starts.get(sid, 0.0) + i_ * step / FPS
            hit = [im_ for (a_, b_, im_) in SUBW if a_ <= t_ <= b_]
            if not hit or t_ > starts.get(sid, 0.0) + dur:
                continue
            fp_ = f"{seq}/{i_:04d}.png"; src_ = Image.open(fp_); mode_ = src_.mode; base = src_.convert("RGBA")
            if base.size != (W, H):
                base = base.resize((W, H), Image.LANCZOS)
            for im_ in hit:
                base = Image.alpha_composite(base, im_)
            os.unlink(fp_); base.convert(mode_).save(fp_); ns_ += 1      # same PNG format as the render (RGBA): a format
                                                                        # change mid-clip re-inits ffmpeg's graph and drops frames
        if ns_:
            print("subtitles", sid, ns_, "frames", flush=True)
        interp = f",minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" if step > 1 else ""
        # preview-only lift for very dark shots (renders stay raw; the real grade happens in DaVinci)
        from PIL import ImageStat
        mean = sum(ImageStat.Stat(Image.open(f).convert("L").resize((64, 27))).mean[0] for f in frames[::max(1, len(frames) // 6)]) / len(frames[::max(1, len(frames) // 6)])
        lift = 1.75 if mean < 14 else (1.45 if mean < 24 else (1.2 if mean < 34 else 1.0))
        if s["kind"] != "bay":                                          # space blacks and the 2D inserts stay as they are
            lift = 1.0
        night = s["kind"] == "bay" and not s.get("tod2") and (s.get("tod", 12.0) > 19.5 or s.get("tod", 12.0) < 5.5)
        if night:                                                        # night: set the black point first, so the sky stays black
            interp += ",colorlevels=rimin=0.07:gimin=0.07:bimin=0.08,eq=gamma=1.3:saturation=1.1"
            print("preview night", sid, round(mean, 1))
        elif lift > 1.0:
            interp += f",eq=gamma={lift}:saturation=1.08"
            print("preview lift", sid, round(mean, 1), lift)
        title_in, title_fc = [], ""
        if sid == "G10":                                                 # the title over the last seconds of the film
            tp = f"{T}/title.png"; im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
            ft = ImageFont.truetype("/System/Library/Fonts/Supplemental/Songti.ttc", 64); txt = "奶蛙 · 彼岸"
            tw = dr.textlength(txt, font=ft); dr.text(((W - tw) / 2 + 2, H * 0.40 + 2), txt, font=ft, fill=(0, 0, 0, 120))
            dr.text(((W - tw) / 2, H * 0.40), txt, font=ft, fill=(246, 240, 226, 255)); im.save(tp)
            t0 = max(0.0, dur - 6.0)
            title_in = ["-loop", "1", "-t", f"{dur}", "-i", tp]
            title_fc = f"[2:v]format=rgba,fade=in:st={t0}:d=1.5:alpha=1,fade=out:st={dur - 1.2}:d=1.0:alpha=1[ti];[o0][ti]overlay=0:0[o]"
        run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{FPS / step:.6f}", "-i", f"{seq}/%04d.png", "-i", lab] + title_in +
            ["-filter_complex", f"[0:v]scale={W}:{H}:flags=lanczos{interp},"
                                f"tpad=stop_mode=clone:stop_duration=2[v];[v][1:v]overlay=0:0,trim=duration={dur},setpts=PTS-STARTPTS" +
                                ("[o0];" + title_fc if title_fc else "[o]"),
             "-map", "[o]", "-r", str(FPS), "-frames:v", str(int(round(dur * FPS))), "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", out])
    else:
        sub = {"space": "太空镜头（另建场景，待做）", "insert": "插入镜头（待做）", "home": "故乡土屋（第一幕场景，待做）"}.get(s["kind"], "该镜头渲染中")
        cp = f"{T}/{sid}_card.png"; card(s["desc"], sub, cp)
        run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", f"{dur}", "-i", cp, "-i", lab, "-filter_complex",
             "[0:v][1:v]overlay=0:0,format=yuv420p[o]", "-map", "[o]", "-r", str(FPS), "-frames:v", str(int(round(dur * FPS))), "-c:v", "libx264", "-crf", "18", out])
    parts.append(out)
if ONLY_SHOTS:
    print("test parts", parts); raise SystemExit
lst = f"{T}/list.txt"; open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
a3v = f"{T}/act3_video.mp4"
run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", a3v])
a3 = f"{R}/previews/奶蛙彼岸_第三幕_粗剪{TAG}_电脑.mp4" if PC else f"{R}/previews/奶蛙彼岸_第三幕_动态分镜v1_手机.mp4"
sub_in, last = [], "w0"                                                # subtitles are in the frames already (see above)
fc = "[0:v]fade=t=in:st=0:d=0.8:color=0xFFFBF4[w0];[1:a]loudnorm=I=-16:TP=-1.5:LRA=11[a]"   # Act 2 burns out to white
_d3 = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a3v], capture_output=True, text=True).stdout)
run(["ffmpeg", "-y", "-loglevel", "error", "-i", a3v, "-i", f"{R}/audio/act3_rough_mix.wav"] + sub_in +
    ["-filter_complex", fc, "-map", f"[{last}]" if last != "0:v" else "0:v", "-map", "[a]", "-c:v", "libx264", "-crf", "17" if PC else "27", "-preset", "medium",
     "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-t", f"{_d3:.4f}", "-movflags", "+faststart", a3])   # -t: an exact length, as for
# Act 1 (no -shortest); the Act 3 video is one uniform stream, so the filter graph never resets
# full film: normalise each act's picture / sound format, then concatenate
def _latest(*names):                                                     # the first master in the list that exists (newest first)
    for n in names:
        if os.path.exists(f"{R}/previews/{n}"):
            return f"{R}/previews/{n}"
    raise SystemExit(f"no master among {names}")


acts = ([os.environ.get("ACT1_MASTER") or _latest("奶蛙彼岸_第一幕_预览v11.mp4", "奶蛙彼岸_第一幕_预览v10.mp4", "奶蛙彼岸_第一幕_预览v9e.mp4", "奶蛙彼岸_第一幕_预览v9d.mp4", "奶蛙彼岸_第一幕_预览v9c.mp4", "奶蛙彼岸_第一幕_预览v9b.mp4", "奶蛙彼岸_第一幕_预览v9.mp4", "奶蛙彼岸_第一幕_预览v8.mp4"),
         os.environ.get("ACT2_MASTER") or _latest("奶蛙彼岸_第二幕_粗剪v5.mp4", "奶蛙彼岸_第二幕_粗剪v4.mp4", "奶蛙彼岸_第二幕_粗剪v3.mp4", "奶蛙彼岸_第二幕_粗剪v2.mp4", "奶蛙彼岸_第二幕_粗剪.mp4"), a3] if PC else
        [f"{R}/previews/奶蛙彼岸_第一幕_预览v8_手机.mp4", f"{R}/previews/奶蛙彼岸_第二幕_粗剪_手机.mp4", a3])
norm_parts = []
for i, f in enumerate(acts):
    o = f"{T}/act{i + 1}_norm.mp4"
    dur_f = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
    # the Act 2 -> 3 bridge: the black hole's light flares to white, Act 3 opens out of the white (A1 rhymes the black hole)
    # (PC: the Act 2 master already burns out to white and the Act 3 file opens from white, so no second fade)
    bridge = "" if PC else (f",fade=out:st={dur_f - 0.45:.3f}:d=0.45:color=white" if i == 1 else (",fade=in:st=0:d=0.7:color=white" if i == 2 else ""))
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", f, "-vf", f"scale={W}:{H}:flags=lanczos,fps={FPS},format=yuv420p{bridge}",
         "-af", "aresample=48000,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000", "-ar", "48000", "-ac", "2", "-c:v", "libx264", "-crf", "18", "-c:a", "aac", "-b:a", "160k", o])
    norm_parts.append(o)
lst2 = f"{T}/full_list.txt"; open(lst2, "w").write("".join(f"file '{p}'\n" for p in norm_parts))
full = f"{R}/previews/奶蛙彼岸_全片粗剪{TAG}_电脑.mp4" if PC else f"{R}/previews/奶蛙彼岸_全片粗剪v3_手机.mp4"
if PC:                                                                   # computer: plain concat of the normalised acts
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst2, "-c", "copy", "-movflags", "+faststart", full])
else:
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst2, "-c:v", "libx264", "-crf", "29", "-maxrate", "520k",
         "-bufsize", "1040k", "-preset", "slow", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", full])
for f in (a3, full):
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
    print("wrote", f, "%.1f s, %.1f MB" % (d, os.path.getsize(f) / 1e6))
