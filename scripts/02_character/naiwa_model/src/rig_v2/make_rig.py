"""Bone layout (mm, left side + centre) derived from the same parameters that built the mesh."""
import json
import numpy as np
import naiwa_sdf as N

m = json.load(open("sdf_meta.json"))
N.EYE["E"] = np.array(m["eye"]["E"]); N.EYE["g"] = np.array(m["eye"]["g"])
root, sh, elbow, wrist = [p for p, r in N.arm_path(1)]
hc, n, u, w = N.hand_frame(1)
L = m["legs"][0]
hip = np.array(L["hip"]) + np.array([0, -1.0, 4.0])
ank = np.array(L["ankle"]); c = np.array(L["foot"]); fwd = np.array(L["fwd"])
knee = 0.5 * (hip + ank); knee[1] -= 2.5          # slight forward bend hint for the IK solver
ball = c + fwd * 12; ball[2] = 5.0
tip = c + fwd * 30; tip[2] = 4.0
elbow_bent = elbow + np.array([0, 1.2, 0])        # slight backward bend hint for arm IK

B = {
    "root": ([0, 0, 0], [0, 30, 0], None),
    "hips": ([0, 4, 40], [0, 2, 80], "root"),
    "spine": ([0, 2, 80], [0, -1, 118], "hips"),
    "head": ([0, -1, 118], [0, -7, 178], "spine"),
    "shoulder.L": ([8, 3, 119], sh.tolist(), "spine"),
    "upper_arm.L": (sh.tolist(), elbow_bent.tolist(), "shoulder.L"),
    "forearm.L": (elbow_bent.tolist(), wrist.tolist(), "upper_arm.L"),
    "hand.L": (wrist.tolist(), (hc + u * 5).tolist(), "forearm.L"),
    "thigh.L": (hip.tolist(), knee.tolist(), "hips"),
    "shin.L": (knee.tolist(), ank.tolist(), "thigh.L"),
    "foot.L": (ank.tolist(), ball.tolist(), "shin.L"),
    "toe.L": (ball.tolist(), tip.tolist(), "foot.L"),
}
for name, p0, p1, r in N.hand_digits(1):
    B[f"f_{name}.L"] = (p0.tolist(), (p1 + (p1 - p0) / np.linalg.norm(p1 - p0) * r * 0.6).tolist(), "hand.L")
json.dump(B, open("rig.json", "w"), indent=1)
for k, v in B.items():
    print(f"{k:14s}", np.round(v[0], 1), "->", np.round(v[1], 1))

geo = dict(arm=[p.tolist() for p, r in N.arm_path(1)], arm_r=[r for p, r in N.arm_path(1)],
           hand=hc.tolist(), u=u.tolist(),
           digits=[(nm, a.tolist(), b.tolist(), r) for nm, a, b, r in N.hand_digits(1)],
           hip=hip.tolist(), knee=knee.tolist(), ankle=ank.tolist(), ball=ball.tolist(), fwd=fwd.tolist())
json.dump(geo, open("rig_geo.json", "w"), indent=1)
