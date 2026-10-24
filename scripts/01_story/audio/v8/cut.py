"""The cut of NAIWA BEYOND, shared by the sound design, the score, the titles and the Resolve build.

Built on the shot list of src/bay/shots_v2.py: D2, D6 and E4b are left out (DROP); G7 starts at its source frame 62 (TRIM_IN);
"留白" (pauses in the cut): black holds with text or silence:
    PRO    the opening: text on black with the first notes of the score
    BLK1   after the launch: the roar is cut off, black, silence, then space
    BLK2   before the time-lapse of the bud: "第 315 天"
    BLK3   after Grandpa receives the signal
    BLK4   before the mothership: "第 1311 天"
    BLK5   after the last shot, before the credits
The lengths are in BARS of the score (80 BPM, 4/4: one bar = 3 s = 72 frames) so that the picture can sit on the music.

    from cut import *
    H[id] start (s) of a segment in the film, DUR[id], IN[id] (source in-offset), E(id) end
    at(id, off)  film time of the moment `off` seconds into the SOURCE of that shot (None if cut away)
    a1(t) / a2(t) film time of a moment of the Act 1 master (0-61 s) / of Act 2 on the clock of the assembly (61-134.083 s)
    old_t(t)     a time of the assembly (Acts 1-2 + every shot of shots_v2.py at full length) -> film time (None if cut away)
Running the file writes audio/v8/cut.json (frames) and prints the table."""
import json, os
R = "~/Movies/NAIWA_BEYOND"; FPS = 24.0; BPM = 80.0; BAR = 4 * 60.0 / BPM
A1_LEN, A2_LEN = 61.0, 134.083 - 61.0; OLD_ACT2, OLD_ACT3 = 61.0, 134.083
DROP = ("D2", "D6", "E4b"); TRIM_IN = {"G7": 61}
# the Act 3 recut (to about 3.5 min): audio/v8/recut_v3.json drops 12 more shots and sets (in, duration) per kept shot.
# It applies when the json says "active": true, or with env CUT_V3=1 (then the table goes to cut_v3_preview.json, not cut.json)
RC3 = json.load(open(f"{R}/audio/v8/recut_v3.json")) if os.path.exists(f"{R}/audio/v8/recut_v3.json") else {}
RC3_ON = bool(RC3.get("active")) or os.environ.get("CUT_V3") == "1"
if RC3_ON:
    DROP = tuple(DROP) + tuple(RC3["drop"])
INSERT = json.load(open(f"{R}/audio/v8/inserts.json")) if os.path.exists(f"{R}/audio/v8/inserts.json") else \
    {"PRO": 12.0, "BLK1": 1.5, "BLK2": 3.0, "BLK3": 1.5, "BLK4": 3.0, "BLK5": 2.0, "CREDITS": 36.0}
AFTER = {"BLK2": "D8", "BLK3": "F4", "BLK4": "G1"}                    # a black hold after this shot

_g = {}; exec(open(f"{R}/src/bay/shots_v2.py").read(), _g)
H, DUR, IN, H1 = {}, {}, {}, {}; ORDER = []; SRC = {}                 # SRC[id] = ("act1" | "act2" | "shot" | "black")
_t = 0.0
def _seg(i, d, kind, inn=0.0):
    global _t
    H[i] = _t; DUR[i] = float(d); IN[i] = inn; SRC[i] = kind; ORDER.append(i); _t += float(d)
_seg("PRO", INSERT["PRO"], "black"); _seg("ACT1", A1_LEN, "act1"); _seg("BLK1", INSERT["BLK1"], "black"); _seg("ACT2", A2_LEN, "act2")
_t1 = OLD_ACT3
for _s in _g["SHOTS"]:
    H1[_s["id"]] = _t1; _t1 += float(_s["dur"])
    if _s["id"] in DROP:
        continue
    if RC3_ON and _s["id"] in RC3["keep"]:
        _i, _d = RC3["keep"][_s["id"]]; _seg(_s["id"], float(_d), "shot", float(_i))
    else:
        _i = TRIM_IN.get(_s["id"], 0) / FPS; _seg(_s["id"], float(_s["dur"]) - _i, "shot", _i)
    for _b, _a in AFTER.items():
        if _a == _s["id"]:
            _seg(_b, INSERT[_b], "black")
FILM1 = _t1; _seg("BLK5", INSERT["BLK5"], "black"); FILM = _t; CREDITS = INSERT["CREDITS"]; H["CREDITS"] = FILM; DUR["CREDITS"] = CREDITS; END = FILM + CREDITS
ACT1, ACT2, ACT3 = H["ACT1"], H["ACT2"], H["A1"]
DESC = {_s["id"]: _s.get("desc", "") for _s in _g["SHOTS"]}


def at(i, off=0.0):
    if i not in H or off < IN[i] - 1e-6 or off > IN[i] + DUR[i] + 1e-6:
        return None
    return H[i] + off - IN[i]


def E(i): return H[i] + DUR[i]
def a1(t): return H["ACT1"] + t                                        # t = seconds of the Act 1 master (0 - 61)
def a2(t): return H["ACT2"] + (t - OLD_ACT2)                           # t = seconds of the assembly inside Act 2 (61 - 134.083)


def old_t(t):
    if t < OLD_ACT2: return a1(t)
    if t < OLD_ACT3: return a2(t)
    if t >= FILM1: return FILM + (t - FILM1)
    cur = None
    for k, a in H1.items():
        if a <= t + 1e-6: cur = k
    return at(cur, t - H1[cur])


if __name__ == "__main__":
    fr = lambda t: int(round(t * FPS)); clips = []
    for k in ORDER:
        clips.append(dict(id=k, kind=SRC[k], rec=fr(H[k]), src_in=fr(IN[k]), n=fr(H[k] + DUR[k]) - fr(H[k])))
    for a, b in zip(clips, clips[1:]):
        assert a["rec"] + a["n"] == b["rec"], (a, b)
    _out = f"{R}/audio/v8/cut.json" if (not RC3_ON or RC3.get("active")) else f"{R}/audio/v8/cut_v3_preview.json"
    json.dump(dict(fps=FPS, bpm=BPM, film_frames=fr(FILM), end_frames=fr(END), film=FILM, end=END, credits=CREDITS, clips=clips, H=H, DUR=DUR, IN=IN), open(_out, "w"), indent=1)
    print("wrote", _out)
    print("film %.3f s (%d frames) + credits %.1f s = %.3f s (%d frames); v1 film was %.3f s; %d segments" % (FILM, fr(FILM), CREDITS, END, fr(END), FILM1, len(clips)))
    print(" ".join(f"{k}@{H[k]:.2f}" for k in ORDER))
