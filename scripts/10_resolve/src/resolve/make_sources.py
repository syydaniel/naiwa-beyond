"""Clean picture sources for the DaVinci fine cut: every frame of the locked cut WITHOUT burned-in subtitles,
corner labels, preview lifts or fades, as ProRes 4444 (1920x804, 24 fps, Rec.709 tags), one file per Act 3 shot and one
each for Acts 1 and 2. Each file carries HANDLE frozen frames at head and tail (the first / last frame repeated) so real
cross dissolves can be placed in Resolve although the renders have no handles.
  Act 1  the edit of work/a12/act1_seq_v11 rebuilt from shots.json + edit.json (its subtitled frames are replaced by
         their clean sources; every other frame is checked against the symlinks of that sequence)
  Act 2  assemble_act2_v5's EDL, clean frames (the white-out frames are the generated frames/v5/A2/flash)
  Act 3  work/bay/full100/<id>; A1 opens out of the same white (first 19 frames blended from 255,251,244)
Files are versioned (never re-encode a file Resolve has imported): resolve/src_v1/<name>_v<N>.mov
Usage: python3 src/resolve/make_sources.py [ids ...]   (ids: ACT1 ACT2 or Act 3 shot ids; default = everything missing)"""
import glob, json, os, re, shutil, subprocess, sys
from PIL import Image
R = "~/Movies/NAIWA_BEYOND"; OUT = f"{R}/resolve/src_v1"; TMP = f"{R}/resolve/_tmp"; FPS = 24; W, H = 1920, 804; HANDLE = 30
VER = int(os.environ.get("VER", "1"))
exec(open(f"{R}/src/bay/shots_v2.py").read())


def act1_list():
    V4, PRO = f"{R}/frames/v5/A1_edit", f"{R}/frames/v5/PRO"; shots = json.load(open(f"{V4}/shots.json")); EDIT = json.load(open(f"{V4}/edit.json"))
    pro = sorted(d for d in os.listdir(PRO) if d[:2].isdigit()); L = []
    for f0, f1, d in ((1, 216, pro[0]), (217, 384, pro[1]), (385, 560, pro[2])):
        L += [f"{PRO}/{d}/f_{f:04d}.png" for f in range(f0, f1 + 1)]
    for sh in shots:
        if sh["f1"] < 113:
            continue
        k = str(sh["i"]); a, b = max(113, sh["f0"]), sh["f1"]; d = f"{V4}/{sh['i']:02d}_{sh['cam']}"
        if k in EDIT.get("trim", {}):
            a, b = EDIT["trim"][k]
        if k in EDIT.get("replace", {}):
            rp = EDIT["replace"][k]; d, a, b = rp["dir"], rp["f0"], rp["f1"]
        L += [f"{d}/f_{f:04d}.png" for f in range(a, b + 1)]
    seq = f"{R}/work/a12/act1_seq_v11"; bad = 0
    for i, p in enumerate(L):                                            # every non-subtitled frame must be the very file act1_seq_v11 uses
        q = f"{seq}/f_{i + 1:04d}.png"
        if os.path.islink(q) and os.path.realpath(q) != os.path.realpath(p) and "/frames/v7/A1/16b_CAM_S05a_depart/" not in p:   # the de-clipped departure shot (frames/v7) differs on purpose
            bad += 1
    assert len(L) == 1464 and bad == 0, (len(L), bad)
    return L


def act2_list():
    src = open(f"{R}/src/a12/assemble_act2_v5.py").read(); EDL = eval(re.search(r"EDL = (\[.*?\n\])", src, re.S).group(1)); A2 = f"{R}/frames/v4/A2"; L = []
    for d, a, b, tag in EDL:
        L += [os.path.normpath(f"{A2}/{d}/f_{f:04d}.png") for f in range(a, b + 1)]
    seq = f"{R}/work/a12/act2_seq"; bad = 0
    for i, p in enumerate(L):
        q = f"{seq}/s_{i:05d}.png"
        if os.path.islink(q) and os.path.realpath(q) != os.path.realpath(p) and "/frames/v7/A1/16b_CAM_S05a_depart/" not in p:   # the de-clipped departure shot (frames/v7) differs on purpose
            bad += 1
    assert len(L) == 1754 and bad == 0, (len(L), bad)
    return L


def encode(name, files, white_in=0):
    out = f"{OUT}/{name}_v{VER}.mov"
    if os.path.exists(out):
        print("exists", out); return out
    miss = [p for p in files if not os.path.exists(p)]
    assert not miss, (name, miss[:3])
    d = f"{TMP}/{name}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    seq = [files[0]] * HANDLE + list(files) + [files[-1]] * HANDLE; conv = 0
    modes = {}
    for p in files:
        with Image.open(p) as probe:
            modes.setdefault((probe.mode, probe.size), []).append(p)
    main = max(modes, key=lambda k: len(modes[k])); odd = {p for k, v in modes.items() if k != main for p in v}
    if main[1] != (W, H):
        odd = set(files); main = ("RGB", (W, H))
    for i, p in enumerate(seq):                                          # one pixel format / size per clip (a change mid-sequence
        k = i - HANDLE                                                   # re-initialises ffmpeg's graph and drops frames), and the white-in
        if p in odd or (white_in and k < white_in):
            im = Image.open(p).convert("RGB")
            if im.size != (W, H):
                im = im.resize((W, H), Image.LANCZOS)
            if white_in and k < white_in:
                im = Image.blend(Image.new("RGB", (W, H), (255, 251, 244)), im, max(0.0, k / white_in) ** 1.4 if k > 0 else 0.0)
            im.convert(main[0]).save(f"{d}/{i:05d}.png", compress_level=1); conv += 1
        else:
            os.symlink(p, f"{d}/{i:05d}.png")
    subprocess.run(["nice", "-n", "10", "ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{d}/%05d.png", "-vf",
                    "scale=out_color_matrix=bt709:out_range=limited:flags=accurate_rnd+full_chroma_int,format=yuv444p10le", "-c:v", "prores_ks", "-profile:v", "4444",
                    "-vendor", "apl0", "-qscale:v", "3", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
                    "-threads", "6", "-timecode", "00:00:00:00", out + ".tmp.mov"], check=True)
    n = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", out + ".tmp.mov"],
                           capture_output=True, text=True).stdout.strip())
    assert n == len(seq), (name, n, len(seq))
    os.rename(out + ".tmp.mov", out); shutil.rmtree(d, ignore_errors=True)
    print(f"{name}: {len(files)} frames (+{2 * HANDLE} handle), {conv} converted, {os.path.getsize(out) / 1e6:.0f} MB", flush=True); return out


os.makedirs(OUT, exist_ok=True); want = sys.argv[1:]
JOBS = [("ACT1", act1_list, 0), ("ACT2", act2_list, 0)]
for s in SHOTS:
    sid = s["id"]; n = int(round(float(s["dur"]) * FPS))
    JOBS.append((sid, (lambda sid=sid, n=n: [f"{R}/work/bay/full100/{sid}/f{f:04d}.png" for f in range(1, n + 1)]), 19 if sid == "A1" else 0))
man = {}
for name, fn, wi in JOBS:
    if want and name not in want:
        continue
    files = fn()
    if not all(os.path.exists(p) for p in files):
        print("SKIP (frames missing)", name, sum(os.path.exists(p) for p in files), "of", len(files)); continue
    man[name] = dict(file=encode(name, files, wi), frames=len(files), handle=HANDLE)
mp = f"{OUT}/manifest.json"; old = json.load(open(mp)) if os.path.exists(mp) else {}; old.update(man); json.dump(old, open(mp, "w"), indent=1)
print("manifest", len(old), "clips")
