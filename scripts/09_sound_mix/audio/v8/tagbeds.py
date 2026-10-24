import sys, numpy as np
sys.path.insert(0, "~/Movies/NAIWA_BEYOND/audio/v8")
from clap_tool import Clap
from lib_index import dec, probe
import json
M = {m["name"]: m for m in json.load(open("~/Movies/NAIWA_BEYOND/audio/v8/lib_index.json"))}
T = ["birds singing", "insects chirping, crickets", "frogs croaking", "wind blowing", "leaves rustling", "water flowing, stream", "waves lapping", "rain", "thunder", "traffic, cars", "people talking",
     "machine hum", "low rumble", "silence, faint room tone", "farm animals", "an airplane", "dripping water", "waterfall", "fire crackling"]
c = Clap(); tt = c.embed_text(T)
for n in sys.argv[1:]:
    m = M.get(n)
    if not m: print(n, "MISSING"); continue
    d = m["dur"]; wins = [dec(m["path"], a, 8.0) for a in (1.0, d * 0.35, d * 0.7) if a + 8 < d] or [dec(m["path"], 0, d)]
    E = c.embed_audio(wins); S = E @ tt.T
    lv = [round(float(20 * np.log10(np.sqrt(np.mean(w ** 2)) + 1e-9)), 1) for w in wins]
    print(f"{n} [{d:g}s {m['ch']}ch] level {lv}:", " | ".join(", ".join(f"{T[i]} {S[k, i]:.2f}" for i in np.argsort(-S[k])[:3]) for k in range(len(wins))))
