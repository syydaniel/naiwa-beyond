"""Safe edits of shots_v2.py while the render queue is running (each shot process reads it at start): apply text
replacements to a temp copy, exec it (catches repeated keywords that ast.parse misses), check every shot, back up the
original, then swap atomically. Usage from python3:
    exec(open(".../shots_edit.py").read()); edit([(old, new), ...])"""
import os, shutil, time
_P = "~/Movies/NAIWA_BEYOND/src/bay/shots_v2.py"


def edit(reps, path=_P):
    s = open(path).read()
    for a, b in reps:
        if a not in s:
            raise ValueError("not found: " + a[:80])
        s = s.replace(a, b, 1)
    tmp = path + ".tmp"; open(tmp, "w").write(s)
    g = {}; exec(open(tmp).read(), g)
    ids = [x["id"] for x in g["SHOTS"]]
    assert len(ids) == len(set(ids)), "duplicate ids"
    for x in g["SHOTS"]:
        assert {"id", "kind", "dur", "desc"} <= set(x), x.get("id")
    shutil.copy(path, f"{os.path.dirname(path)}/_shots_v2_bak_{time.strftime('%H%M%S')}.py")
    os.replace(tmp, path)
    return g["SHOTS"]
