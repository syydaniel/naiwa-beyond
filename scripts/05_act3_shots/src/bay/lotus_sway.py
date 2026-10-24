"""Lotus in the wind (exec'd by b40): the standing leaves, flowers, pods and their stalks are separate objects, so each
part is paired with the stalk under it and rotated about that stalk's base (leaf and stalk move together). Floating coin
leaves only bob a little. setup(collection) -> state; apply(state, t) per frame (restores the original matrices)."""
import bpy, math
from mathutils import Vector, Matrix

WIND_AZ = 70.0


def _bbox(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector([min(b[i] for b in bb) for i in range(3)]), Vector([max(b[i] for b in bb) for i in range(3)])


def setup(coll_name):
    c = bpy.data.collections.get(coll_name)
    if c is None:
        return []
    objs = [o for o in c.all_objects if o.type == 'MESH']
    stalks = []
    for o in objs:
        if "Stalk" in o.name:
            mn, mx = _bbox(o); stalks.append((o, Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)), mx.z))
    state = []
    for o in objs:
        mn, mx = _bbox(o); cxy = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2))
        if "Stalk" in o.name:
            base = [s for s in stalks if s[0] == o][0][1]; amp = 2.6
        elif "coin" in o.name.lower() or "Roll" in o.name:
            base = None; amp = 0.0
        else:
            best = min(stalks, key=lambda s: (s[1].xy - cxy).length + abs(s[2] - mn.z) * 0.5) if stalks else None
            if best is None or (best[1].xy - cxy).length > 0.6:
                base = None; amp = 0.0
            else:
                base = best[1]; amp = 2.6 if "Leaf" in o.name else 1.6
        ph = (cxy.x * 1.7 + cxy.y * 2.3) % 6.283
        state.append((o, o.matrix_world.copy(), base, amp, ph))
    return state


def apply(state, t):
    wd = math.radians(WIND_AZ); axis = Vector((-math.cos(wd), math.sin(wd), 0.0))
    for o, M0, base, amp, ph in state:
        if base is None:
            dz = 0.006 * math.sin(2 * math.pi * 0.4 * t + ph)                  # floating leaves bob on the ripples
            o.matrix_world = Matrix.Translation((0, 0, dz)) @ M0
            continue
        gust = 0.6 + 0.4 * math.sin(2 * math.pi * 0.33 * t - 0.25 * (base.x * math.sin(wd) + base.y * math.cos(wd)) + ph)
        ang = math.radians(amp) * gust * (1.0 + 0.3 * math.sin(2 * math.pi * 1.7 * t + ph * 3))
        R = Matrix.Rotation(ang, 4, axis)
        o.matrix_world = Matrix.Translation(base) @ R @ Matrix.Translation(-base) @ M0
