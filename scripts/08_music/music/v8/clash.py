"""Clashes in the score, counted: notes a semitone, a major seventh or a minor ninth apart that sound together for 0.45 s or more.
Passing tones of the tune over a chord show up too: read the list.   python3 music/v8/clash.py"""
import json
J = json.load(open("~/Movies/NAIWA_BEYOND/music/v8/score/notes.json")); NAMES = "C C# D Eb E F F# G Ab A Bb B".split()
ev = sorted((t, t + d, k, p) for p in J["notes"] if p not in ("bd", "cym", "timp") for t, d, k, v in J["notes"][p] if d >= 0.35 and v >= 20); seen = {}
for i, (a0, a1, ka, pa) in enumerate(ev):
    for (b0, b1, kb, pb) in ev[i + 1:]:
        if b0 >= a1: break
        ov = min(a1, b1) - max(a0, b0); iv = abs(ka - kb)
        if ov >= 0.45 and iv % 12 in (1, 11) and iv <= 25:
            key = (int(max(a0, b0) // 2), tuple(sorted((ka % 12, kb % 12))))
            if key not in seen or ov > seen[key][1]: seen[key] = (max(a0, b0), ov, NAMES[ka % 12] + str(ka // 12 - 1), pa, NAMES[kb % 12] + str(kb // 12 - 1), pb, iv)
print(len(seen), "places")
for k in sorted(seen): print("%7.1f s  %.2f s  %-4s %-8s x %-4s %-8s (%d semitones)" % seen[k])
