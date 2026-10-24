"""Fetch Poly Haven (CC0) photoscanned models as .blend (+ their textures) with curl (the API refuses urllib).
-> assets/ph_models/<id>/... usage: python3 src/ph_models_fetch.py id1 id2 ... (env PH_RES=2k)"""
import json, os, subprocess, sys
R_ = "~/Movies/NAIWA_BEYOND"; OUT = f"{R_}/assets/ph_models"; RES = os.environ.get("PH_RES", "2k")


def curl(url, dst=None):
    cmd = ["curl", "-sL", "--http1.1", "--retry", "5", "--retry-all-errors", "-A", "Mozilla/5.0", url]
    if dst:
        os.makedirs(os.path.dirname(dst), exist_ok=True); cmd += ["-o", dst]
        subprocess.run(cmd, check=True); return None
    return subprocess.run(cmd, check=True, capture_output=True).stdout


def fetch(aid):
    d = f"{OUT}/{aid}"
    if os.path.exists(f"{d}/.done"):
        print("have", aid); return
    files = json.loads(curl(f"https://api.polyhaven.com/files/{aid}"))
    bl = files.get("blend", {})
    res = RES if RES in bl else sorted(bl.keys())[0]
    ent = bl[res]["blend"]
    curl(ent["url"], f"{d}/{os.path.basename(ent['url'])}")
    for rel, inc in ent.get("include", {}).items():
        curl(inc["url"], f"{d}/{rel}")
    open(f"{d}/.done", "w").write(res)
    print("got", aid, res, len(ent.get("include", {})), "textures", flush=True)


for aid in sys.argv[1:]:
    try:
        fetch(aid)
    except Exception as e:
        print("FAILED", aid, e, flush=True)
