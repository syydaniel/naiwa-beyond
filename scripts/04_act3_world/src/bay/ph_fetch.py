"""Download Poly Haven CC0 assets over an unreliable connection: every file is fetched with curl (resume + retries) and
verified against the API's md5. Textures -> assets/ph_tex/<id>/, models (blend + their textures) -> assets/ph_models/<id>/.
usage: python3 src/bay/ph_fetch.py tex 2k id1 id2 ...   |   python3 src/bay/ph_fetch.py model 2k id1 ..."""
import hashlib, json, os, subprocess, sys, time
R = "~/Movies/NAIWA_BEYOND"
kind, res, ids = sys.argv[1], sys.argv[2], sys.argv[3:]


def curl_json(url):
    for k in range(10):
        r = subprocess.run(["curl", "-s", "-m", "60", "-A", "Mozilla/5.0", url], capture_output=True)
        try:
            return json.loads(r.stdout)
        except Exception:
            time.sleep(2 + k)
    raise IOError(url)


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fetch(url, path, size, want_md5):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path) and os.path.getsize(path) == size and md5(path) == want_md5:
        return "cached"
    for k in range(30):
        if os.path.exists(path) and os.path.getsize(path) > size:
            os.remove(path)
        subprocess.run(["curl", "-s", "-m", "300", "-A", "Mozilla/5.0", "-C", "-", "-o", path, url])
        if os.path.exists(path) and os.path.getsize(path) == size:
            if md5(path) == want_md5:
                return "ok"
            os.remove(path)
        time.sleep(min(10, 1 + k))
    raise IOError(f"failed {url}")


for aid in ids:
    files = curl_json(f"https://api.polyhaven.com/files/{aid}")
    if kind == "tex":
        out = f"{R}/assets/ph_tex/{aid}"; got = []
        for mp, byres in files.items():
            if not isinstance(byres, dict) or res not in byres:
                continue
            fmt = byres[res]
            pick = fmt.get("jpg") or fmt.get("png") or fmt.get("exr")
            if mp.lower() in ("displacement",) and "exr" in fmt:
                pick = fmt["exr"]
            if not pick or "url" not in pick:
                continue
            fn = os.path.basename(pick["url"]); st = fetch(pick["url"], f"{out}/{fn}", pick["size"], pick["md5"]); got.append((mp, st))
        print(aid, got, flush=True)
    else:
        out = f"{R}/assets/ph_models/{aid}"
        b = files.get("blend", {}).get(res, {}).get("blend")
        if not b:
            print(aid, "no blend at", res); continue
        st = fetch(b["url"], f"{out}/{os.path.basename(b['url'])}", b["size"], b["md5"])
        inc = b.get("include", {}); n = 0
        for rel, meta in inc.items():
            fetch(meta["url"], f"{out}/{rel}", meta["size"], meta["md5"]); n += 1
        print(aid, st, "+", n, "texture files", flush=True)
