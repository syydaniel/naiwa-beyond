"""Lotus heads on their stalks (runtime, exec'd by stage_lib; the .blend is not changed). b21_lotus_pond.flower() puts
the stalk's BASE under the flower, but the stalk mesh (lotus.stalk, bend 0.06) leans: its top ends 5.4 cm beside the
base, so a flower, bud or seed pod would sit next to the top of its stalk (standing leaves are placed on the top
correctly). Here each stalk that carries a head is moved so that its top is exactly under the head, and the head's axis
continues the stalk's last segment (keeps its own yaw). NOSTALKFIX=1 switches it off."""
import bpy, math, os
from mathutils import Vector, Quaternion

BEND = 0.06                                                              # lotus.stalk(): x offset of the top in mesh units


def lotus_stalk_fix():
    n = 0; worst = 0.0
    for c in bpy.data.collections:
        if not c.name.startswith("BAY_Lotus_"):
            continue
        objs = list(c.all_objects)
        stalks = [o for o in objs if o.name.startswith("LP_LotusStalk")]
        heads = [o for o in objs if o.name.startswith(("LP_LotusFlower", "LP_LotusPod", "LP_LotusStamens"))]
        done = {}
        for h in heads:
            hx, hy = h.location.x, h.location.y
            st = min(stalks, key=lambda s: (s.location.x - hx) ** 2 + (s.location.y - hy) ** 2) if stalks else None
            if st is None or math.hypot(st.location.x - hx, st.location.y - hy) > 0.12:
                continue
            if st.name not in done:
                R3 = st.rotation_euler.to_matrix(); S = Vector(st.scale)
                top = Vector(st.location) + R3 @ Vector((BEND * S.x, 0.0, S.z))        # where the stalk really ends
                d = Vector((hx - top.x, hy - top.y, 0.0)); worst = max(worst, d.length)
                st.location.x += d.x; st.location.y += d.y
                tan = (R3 @ Vector((2 * BEND * S.x, 0.0, S.z))).normalized()        # direction of the stalk at its top
                done[st.name] = tan; n += 1
            tan = done[st.name]
            yaw = h.rotation_euler.z
            q = Vector((0, 0, 1)).rotation_difference(tan) @ Quaternion(Vector((0, 0, 1)), yaw)
            h.rotation_euler = q.to_euler(h.rotation_mode if h.rotation_mode in ('XYZ', 'XZY', 'YXZ', 'YZX', 'ZXY', 'ZYX') else 'XYZ')
    bpy.context.view_layer.update()
    print("lotus stalk fix:", n, "stalks moved under their heads (largest offset %.3f m)" % worst, flush=True)


if os.environ.get("NOSTALKFIX") != "1":
    lotus_stalk_fix()
