"""Titles for the recut (Act 3 at 3:23): make_titles_v2.py with the spoken lines' times from the sound design
(audio/v8/pre_v9/cues.json), without the day count of D7 ("第 23 天": its shot is not in the recut), everything written to resolve/titles_v3.
The credits are the wall comp in Resolve (credits_wall.py), not these clips.
Usage: python3 src/resolve/make_titles_v3.py [sub cap card pro title open]
PRE_NAME (default pre_v9) and TITLES_NAME (default titles_v3) pick the cues dir and the output dir (the trimmed cut: pre_v9t, titles_v3t)."""
import os, sys
R = "~/Movies/NAIWA_BEYOND"
src = open(f"{R}/src/resolve/make_titles_v2.py").read()
PRE_NAME = os.environ.get("PRE_NAME", "pre_v9"); TITLES_NAME = os.environ.get("TITLES_NAME", "titles_v3")
for a, b in (('.replace("audio/v7/pre/cues.json", "audio/v8/pre/cues.json")', '.replace("audio/v7/pre/cues.json", "audio/v8/' + PRE_NAME + '/cues.json")'),
             ("'OUT = f\"{R}/resolve/titles_v2\"'", "'OUT = f\"{R}/resolve/" + TITLES_NAME + "\"'"), ('replace("_tmp_titles", "_tmp_titles_v2")', 'replace("_tmp_titles", "_tmp_titles_' + TITLES_NAME.replace("titles_", "") + '")'),
             ('(("D1", "第 5 天", "DAY 5"), ("D7", "第 23 天", "DAY 23"), ("E2", "第 318 天", "DAY 318"))', '(("D1", "第 5 天", "DAY 5"), ("E2", "第 318 天", "DAY 318"))'),
             # a day count stays inside its shot (in the trimmed cut D1 is 3 s, and 3.4 s would run 0.85 s into D4): it ends at most 0.15 s before the cut
             ('n = int(3.4 * FPS); f0', 'n = int(round(min(3.4, min(v for v in HS.values() if v > HS[sid] + 1e-3) - HS[sid] - 0.6) * FPS)); f0'),
             ('fader(im, n, 14, 18), n)', 'fader(im, n, 14 if n > 70 else 12, 18 if n > 70 else 14), n)')):
    assert src.count(a) == 1, a; src = src.replace(a, b)
if len(sys.argv) == 1:
    sys.argv += ["sub", "cap", "card", "pro", "title", "open"]
exec(compile(src, "make_titles_v2.py (v3)", "exec"))
