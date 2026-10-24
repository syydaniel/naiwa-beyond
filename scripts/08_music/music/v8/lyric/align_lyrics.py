"""When is each line of 《留灯》 sung in an ACE-Step take (for the lyrics under the photo wall): mlx-whisper large-v3-turbo with
word timestamps, then the lyric characters matched in order against the heard characters (difflib), a line = its first to its last
matched character. Lines that were not heard get the gap between their neighbours.
  ~/venvs/tts/bin/python music/v8/lyric/align_lyrics.py <take.wav> ...   -> music/v8/lyric/align7/<take>.json"""
import json, os, re, sys, difflib
import mlx_whisper
LINES = [l.strip() for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.environ.get('LYRICS_FILE', 'lyrics_v12.txt'))).read().splitlines() if l.strip() and not l.startswith('[')]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "align7")
cj = lambda s: re.sub(r"[^一-鿿]", "", s)
for f in sys.argv[1:]:
    r = mlx_whisper.transcribe(f, path_or_hf_repo="mlx-community/whisper-large-v3-turbo", language="zh", word_timestamps=True, condition_on_previous_text=False,
                               initial_prompt="，".join(LINES[:8]))
    heard = []                                                            # (char, start, end)
    for s in r["segments"]:
        for w in s.get("words", []):
            ch = cj(w["word"])
            for k, c in enumerate(ch):
                a = w["start"] + (w["end"] - w["start"]) * k / len(ch); b = w["start"] + (w["end"] - w["start"]) * (k + 1) / len(ch); heard.append((c, a, b))
    want = []; owner = []
    for li, ln in enumerate(LINES):
        for c in cj(ln): want.append(c); owner.append(li)
    sm = difflib.SequenceMatcher(None, "".join(want), "".join(h[0] for h in heard), autojunk=False)
    hit = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n): hit[a + k] = b + k
    lines = []
    for li, ln in enumerate(LINES):
        idx = [hit[i] for i in range(len(want)) if owner[i] == li and i in hit]
        n = len([1 for i in range(len(want)) if owner[i] == li])
        lines.append(dict(line=ln, start=round(heard[idx[0]][1], 2) if idx else None, end=round(heard[idx[-1]][2], 2) if idx else None, matched=f"{len(idx)}/{n}"))
    tot = sum(int(l["matched"].split("/")[0]) for l in lines); allc = len(want)
    out = dict(take=os.path.basename(f), words_matched=f"{tot}/{allc}", text=r["text"], lines=lines, heard=[[c, round(a, 3), round(b, 3)] for c, a, b in heard])
    json.dump(out, open(f"{OUT}/{os.environ.get('ALIGN_NAME') or os.path.basename(f)[:8]}.json", "w"), ensure_ascii=False, indent=1)
    print(os.path.basename(f)[:8], "matched", out["words_matched"], " | ".join(f'{l["start"]}-{l["end"]} {l["matched"]}' for l in lines), flush=True)
