import sys, os
sys.path.insert(0, "~/Movies/NAIWA_BEYOND/audio/v8")
from lib_index import find
Q = [l.strip() for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]
for q in Q:
    kw = {}
    if "|" in q:
        q, opt = q.split("|", 1)
        for o in opt.split(","):
            k, v = o.split("="); kw[k.strip()] = float(v) if k.strip() in ("maxdur", "mindur") else v.strip()
    r = find(q.strip(), 7, **kw)
    print(q.strip(), "->", "; ".join(f"{n}[{d:g}s,{c}ch,{s:.2f}]" for s, n, d, c, cat, lib in r))
