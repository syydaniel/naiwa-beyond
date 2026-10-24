"""Far side of the wormhole for the cockpit (Act 2 s7/s8): Gargantua's sky as a flowing sequence. Low-res equirects are
enough (the whole far sky is squeezed into the throat), the disk turns with T (0.8 M per frame, as in the 10b plates).
-> tex/far_seq/fbh_####.npy (global frame numbers). env F0 F1 J (parallel jobs)."""
import os, subprocess, concurrent.futures as cf
R_ = "~/Movies/NAIWA_BEYOND"
F0, F1, J = int(os.environ.get("F0", "1189")), int(os.environ.get("F1", "1452")), int(os.environ.get("J", "8"))


def one(f):
    out = f"{R_}/tex/far_seq/fbh_{f:04d}.npy"
    if os.path.exists(out):
        return f, "skip"
    env = dict(os.environ, MODE="equi", W="2048", H="1024", SS="2", R="70", ELEV="6", AZ="180", STARS=f"{R_}/tex/sky_far_mw.npy",
               T=f"{0.8 * (f - 1201):.3f}", OUT=out + ".tmp.npy")
    r = subprocess.run(["python3", f"{R_}/src/bh_trace.py"], env=env, capture_output=True, text=True)
    if r.returncode == 0:
        os.replace(out + ".tmp.npy", out)
    return f, r.returncode


with cf.ThreadPoolExecutor(J) as ex:
    for f, rc in ex.map(one, range(F0, F1 + 1)):
        if rc not in (0, "skip"):
            print("FAIL", f, rc, flush=True)
print("far_seq done", F0, F1)
