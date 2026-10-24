"""8a / 9f: trace the wormhole plate per frame from the Approach camera (frames/v4/A2/8a_plate/cams.json, written by
approach_8a.py) -> frames/v4/A2/8a_plate/p_####.npy (then npy2exr_batch). Far side: tex/far_seq (flowing disk).
env J (parallel jobs), SS."""
import os, json, subprocess, concurrent.futures as cf
R_ = "~/Movies/NAIWA_BEYOND"; D = os.environ.get("PLATE_DIR", f"{R_}/frames/v4/A2/8a_plate")
C = json.load(open(f"{D}/cams.json")); J = int(os.environ.get("J", "8")); SS = os.environ.get("SS", "2")


def one(f):
    out = f"{D}/p_{int(f):04d}.npy"
    if os.path.exists(out) or os.path.exists(out[:-4] + ".exr"):
        return f, "skip"
    c = C["cams"][f]
    env = dict(os.environ, MODE="persp", W="1920", H="804", SS=SS, FOV=f"{C['fov']:.5f}",
               CAM=",".join(f"{x:.7f}" for x in c["cam"]), ROT=",".join(f"{x:.8f}" for x in c["rot"]),
               SKY_NEAR=os.environ.get("NEAR", f"{R_}/tex/sky_home_mw.npy"), SKY_FAR=os.environ.get("FAR", f"{R_}/tex/far_seq/fbh_{int(f):04d}.npy"), FAR_GAIN=os.environ.get("FAR_GAIN", "16"), OUT=out)
    r = subprocess.run(["python3", f"{R_}/src/wh_trace.py"], env=env, capture_output=True, text=True)
    return f, r.returncode if r.returncode else "ok"


with cf.ThreadPoolExecutor(J) as ex:
    for f, rc in ex.map(one, sorted(C["cams"], key=int)):
        if rc not in ("ok", "skip"):
            print("FAIL", f, rc, flush=True)
print("plates_8a done")
