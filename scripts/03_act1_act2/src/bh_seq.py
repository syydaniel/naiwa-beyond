"""Render a black-hole (bh_trace.py) or wormhole (wh_trace.py) plate sequence in parallel processes.
usage: python3 src/bh_seq.py <shot> <f0> <f1>   (keyframed camera below per shot) -> frames/v4/A2/<shot>/bh_####.npy"""
import os, sys, subprocess
from concurrent.futures import ThreadPoolExecutor
R_ = "~/Movies/NAIWA_BEYOND"
shot, F0, F1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
OUT = os.environ.get("OUTDIR", f"{R_}/frames/v4/A2/{shot}"); os.makedirs(OUT, exist_ok=True)
J = int(os.environ.get("JOBS", "6"))


def ease(t):
    return t * t * (3 - 2 * t)


def params(f):
    t = (f - F0) / max(1, F1 - F0)
    if shot == "10b_bh":                 # the ELS slow push on Gargantua: thin bright disk, lensed arcs; the ship a speck
        return dict(MODE="persp", W="1920", H="804", SS="2", R=f"{92 - 12 * ease(t):.4f}", ELEV="4.0", FOV="28",
                    YAW=f"{0.6 - 0.6 * t:.4f}", PITCH="0.4", T=f"{(f - F0) * 0.8:.3f}",
                    STARS=os.environ.get("STARS", f"{R_}/tex/sky_far.npy"))
    if shot == "8a_wh":                  # ELS: the sphere bends the stars, Gargantua's galaxy inside it; the ship a speck closing in
        return dict(TRACER="wh", MODE="persp", W="1920", H="804", SS="2", LC=f"{11.0 - 6.0 * ease(t):.4f}", FOV="40",
                    YAW=f"{-2.0 + 1.5 * t:.4f}", PITCH="0.3", FAR_GAIN="2.0", SKY_FAR=f"{R_}/tex/sky_far_bh.npy")
    if shot == "8c_wh":                  # POV through the window: the throat fills the view, the far side swallows the frame
        tt = min(1.0, (f - F0) / 63.0)                # reaches the throat by the cut at 1600, then holds there
        return dict(TRACER="wh", MODE="persp", W="1920", H="804", SS="2", LC=f"{3.2 - 2.14 * tt ** 1.5:.4f}", FOV="62",
                    ROLL=f"{-4 * t:.4f}", FAR_GAIN="2.0", SKY_FAR=f"{R_}/tex/sky_far_bh.npy")
    raise SystemExit("unknown shot " + shot)


def one(f):
    out = f"{OUT}/p_{f:04d}.npy"
    if os.path.exists(out):
        return f
    pr = params(f); tracer = pr.pop("TRACER", "bh")
    env = dict(os.environ, **pr, OUT=out)
    r = subprocess.run(["python3", f"{R_}/src/{tracer}_trace.py"], env=env, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-500:], flush=True)
    return f


with ThreadPoolExecutor(J) as ex:
    for f in ex.map(one, range(F0, F1 + 1)):
        if f % 10 == 0:
            print("bh", f, flush=True)
print("BH SEQ DONE", shot)
