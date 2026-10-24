"""Resolve sources of the final Act 3 render (look_v3, 64 spp, work/bay/full64/<id>), same format and frame mapping as
make_sources.py: ProRes 4444 1920x804, HANDLE frozen frames at head and tail, mov frame HANDLE + (shot frame - 1). Only the frames the
recut uses (+ 6-frame handles) are rendered: shot frames outside the rendered range are the nearest rendered frame (frozen), so
cut.json's src_in still points at the right frame. Written as resolve/src_v1/<id>_v5.mov (never over a file Resolve imported).
  python3 src/resolve/make_sources_v5.py B7 [G1 ...]      (SRC_VER=6: written as <id>_v6.mov, for a shot whose _v5 is already imported)"""
import os, sys, glob, json
R = "~/Movies/NAIWA_BEYOND"
os.environ["VER"] = os.environ.get("SRC_VER", "5")                                   # SRC_VER=6 for a second re-render of a shot (D1 at 256 spp)
src = open(f"{R}/src/resolve/make_sources.py").read()
src = src[: src.index("os.makedirs(OUT, exist_ok=True); want = sys.argv[1:]")]          # the helpers (encode) only
g = {"__name__": "make_sources_v5"}; exec(src, g)
SH = {s["id"]: s for s in g["SHOTS"]}; FPS = 24; out = {}
for sid in sys.argv[1:]:
    n = int(round(float(SH[sid]["dur"]) * FPS)); have = sorted(int(os.path.basename(p)[1:5]) for p in glob.glob(f"{R}/work/bay/full64/{sid}/f????.png"))
    if not have:
        print("no frames", sid); continue
    a, b = have[0], have[-1]; gaps = [f for f in range(a, b + 1) if f not in set(have)]
    if gaps:
        print("SKIP", sid, "missing frames inside the rendered range:", gaps[:10]); continue
    files = [f"{R}/work/bay/full64/{sid}/f{min(max(f, a), b):04d}.png" for f in range(1, n + 1)]
    out[sid] = dict(file=g["encode"](sid, files, 0), frames=n, rendered=[a, b], handle=g["HANDLE"])
mp = f"{R}/resolve/src_v1/manifest.json"; old = json.load(open(mp)) if os.path.exists(mp) else {}
old.update({f"{k}_v{os.environ['VER']}": v for k, v in out.items()}); json.dump(old, open(mp, "w"), indent=1); print("v5 sources:", list(out))
