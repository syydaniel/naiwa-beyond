"""Runtime skin fixes for Naiwa / Grandpa (exec'd by b40 / b30 / the test scripts; the .blend is not changed).
In the saved weights the shoulder helper bone (shoulder_deform.*, Copy Rotation 50 % of upper_arm) reaches far over
the body side (up to 15 cm behind the arm root): when an arm swings forward the helper twists that patch of body and
its back half sinks into the torso (holes, the arm looks as if it were inside the body). This pass limits the helper
to the arm tube near its root: its weight fades to zero behind the root (t < 0.12 of the upper arm) and away from the
arm axis, the removed weight goes to the spine, and the joint smoothing runs harder (JointSmooth factor 1.0,
40 iterations). The arm tube bends at the body and the body stays whole."""
import bpy
from mathutils import Vector


def _smooth(x, a, b):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


def fix_shoulders(body_name, rig_name):
    body = bpy.data.objects.get(body_name); rig = bpy.data.objects.get(rig_name)
    if body is None or rig is None or body.get("rig_fix_v1"):
        return 0
    Mo = rig.matrix_world.inverted() @ body.matrix_world
    sp = body.vertex_groups["spine"]; changed = 0
    for side in ("L", "R"):
        ua = rig.data.bones[f"upper_arm.{side}"]; h = ua.head_local; ax = (ua.tail_local - h).normalized(); L = (ua.tail_local - h).length
        gd = body.vertex_groups[f"shoulder_deform.{side}"]
        for v in body.data.vertices:
            w = None
            for g in v.groups:
                if g.group == gd.index:
                    w = g.weight; break
            if not w:
                continue
            p = Mo @ v.co; d = p - h; t = d.dot(ax) / L; r = (d - ax * d.dot(ax)).length / L
            keep = _smooth(t, -0.05, 0.12) * (1.0 - _smooth(r, 0.55, 0.85))
            nw = w * keep
            if w - nw > 1e-4:
                gd.add([v.index], nw, 'REPLACE'); sp.add([v.index], w - nw, 'ADD'); changed += 1
    cs = body.modifiers.get("JointSmooth")
    if cs:
        cs.factor = 1.0; cs.iterations = 40
    body["rig_fix_v1"] = True
    return changed


for _b, _r in (("Naiwa_Body", "Naiwa_Rig"), ("Grandpa_Body", "Grandpa_Rig")):
    print("rig_fix", _b, fix_shoulders(_b, _r), "verts re-weighted")
