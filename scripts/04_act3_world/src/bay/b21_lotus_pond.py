"""Lotus populations of the pond by story day (lotus.py sources, linked duplicates, collection per day so shots toggle
them; tod.set_lotus_day(day) shows the right one):
  d005  one rolled leaf breaking the surface (D1, dew)            d012  the first coin leaf floating (D4 rain)
  d023  coin leaves + 4 standing leaves in the wind (D7)          d040  ~10 leaves (D8 evening)
  d318  ~18 leaves, one bud rising then the first flower (E)      y3    the full pond years later (G): ~260 leaves,
        30 flowers at different opening, 18 seed heads, 25 buds, coin leaves on the water between them.
Growth follows the real plant: rhizomes spread from the planting point, so older / bigger leaves sit near the centre and
the young ones at the spreading front; aerial leaves 0.3-1.4 m above the water, flowers held above the leaves.
Re-runnable."""
import bpy, math, random, json, os
from mathutils import Vector, Euler
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
ST = json.load(open(f"{R}/work/bay/staging.json"))
P = ST["POND"]; CX, CY, ZW = P["x"], P["y"], P["surface_z"]
SEED = (CX + 0.2, CY + 0.2)                                            # where the seed went in (C1/C2)
SRC = {n: bpy.data.objects[n] for n in ("BAY_LotusLeaf_coin", "BAY_LotusLeaf_stand_a", "BAY_LotusLeaf_stand_b", "BAY_LotusLeafRoll",
                                        "BAY_LotusStalk", "BAY_LotusFlower", "BAY_LotusPod", "BAY_LotusStamens")}
root = bpy.data.collections.get("BAY_LOTUS") or bpy.data.collections.new("BAY_LOTUS")
if root.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(root)


def coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name); root.children.link(c)
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    return c


def dup(c, src, loc, rot=(0, 0, 0), scale=1.0, single_user_key=False):
    me = src.data.copy() if single_user_key else src.data
    o = bpy.data.objects.new(src.name.replace("BAY_", "LP_"), me); c.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.scale = (scale, scale, scale) if not isinstance(scale, tuple) else scale
    for m in src.modifiers:
        if m.type == 'SOLIDIFY':
            md = o.modifiers.new(m.name, 'SOLIDIFY'); md.thickness = m.thickness; md.offset = m.offset
    return o


def standing_leaf(c, rnd, x, y, h, size, kind=None):
    """petiole from the bed up to height h above the water, leaf blade on top, tilted toward the light / wind"""
    zbed = ZW - 0.7
    st = dup(c, SRC["BAY_LotusStalk"], (x, y, zbed), (rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06), rnd.uniform(0, 6.28)), (1.0, 1.0, (ZW + h) - zbed))
    top = st.matrix_world @ Vector((0.06, 0, 1.0)) if False else Vector((x + 0.06 * math.cos(st.rotation_euler.z), y + 0.06 * math.sin(st.rotation_euler.z), ZW + h))
    src = SRC[kind or rnd.choice(("BAY_LotusLeaf_stand_a", "BAY_LotusLeaf_stand_b"))]
    lf = dup(c, src, top, (rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), rnd.uniform(0, 6.28)), size)
    return st, lf


def coin(c, rnd, x, y, size):
    return dup(c, SRC["BAY_LotusLeaf_coin"], (x, y, ZW + 0.004), (0, 0, rnd.uniform(0, 6.28)), size)


def flower(c, rnd, x, y, h, opening, ripe=None):
    zbed = ZW - 0.7
    dup(c, SRC["BAY_LotusStalk"], (x, y, zbed), (0, 0, rnd.uniform(0, 6.28)), (0.9, 0.9, (ZW + h) - zbed))
    top = Vector((x, y, ZW + h + 0.0))
    if ripe is None:
        f = dup(c, SRC["BAY_LotusFlower"], top, (rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12), rnd.uniform(0, 6.28)), rnd.uniform(0.9, 1.15), single_user_key=True)
        f.data.shape_keys.key_blocks["open"].value = opening
        if opening > 0.3:
            dup(c, SRC["BAY_LotusStamens"], top, f.rotation_euler, f.scale[0])
    p = dup(c, SRC["BAY_LotusPod"], top, (rnd.uniform(-0.2, 0.2) if ripe else 0, rnd.uniform(-0.2, 0.2) if ripe else 0, 0),
            (1.0 + 1.8 * (ripe or 0.0)))
    p.color = ((ripe or 0.0), 0, 0, 1)


def in_pond(x, y, rmax):
    return math.hypot(x - CX, y - CY) < rmax


rnd = random.Random(31)
# day 5: one rolled leaf breaking the surface
c = coll("BAY_Lotus_d005")
o = dup(c, SRC["BAY_LotusLeafRoll"], (SEED[0], SEED[1], ZW + 0.03), (math.radians(80), 0, 0.6), 0.45, single_user_key=True)
o.data.shape_keys.key_blocks["unroll"].value = 0.0
# day 12: the first coin leaf
c = coll("BAY_Lotus_d012"); coin(c, rnd, SEED[0] + 0.1, SEED[1] - 0.15, 1.1)
o = dup(c, SRC["BAY_LotusLeafRoll"], (SEED[0] - 0.25, SEED[1] + 0.1, ZW + 0.05), (math.radians(80), 0, 2.0), 0.5, single_user_key=True)
o.data.shape_keys.key_blocks["unroll"].value = 0.15
# day 23: coins + 4 standing leaves
c = coll("BAY_Lotus_d023")
for k in range(3):
    coin(c, rnd, SEED[0] + rnd.uniform(-0.6, 0.6), SEED[1] + rnd.uniform(-0.6, 0.6), rnd.uniform(0.9, 1.3))
for k in range(4):
    a = rnd.uniform(0, 6.28); d = rnd.uniform(0.1, 0.7)
    standing_leaf(c, rnd, SEED[0] + d * math.cos(a), SEED[1] + d * math.sin(a), rnd.uniform(0.25, 0.5), rnd.uniform(0.6, 0.9))
# day 40: ~10 leaves
c = coll("BAY_Lotus_d040")
for k in range(4):
    coin(c, rnd, SEED[0] + rnd.uniform(-1.0, 1.0), SEED[1] + rnd.uniform(-1.0, 1.0), rnd.uniform(0.9, 1.4))
for k in range(9):
    a = rnd.uniform(0, 6.28); d = rnd.uniform(0.1, 1.2)
    standing_leaf(c, rnd, SEED[0] + d * math.cos(a), SEED[1] + d * math.sin(a), rnd.uniform(0.3, 0.75), rnd.uniform(0.7, 1.1))
# day 318: ~18 leaves, one bud / the first flower (its opening is keyed by the shot: object LP_LotusFlower in this collection)
c = coll("BAY_Lotus_d318")
for k in range(6):
    coin(c, rnd, SEED[0] + rnd.uniform(-1.6, 1.6), SEED[1] + rnd.uniform(-1.6, 1.6), rnd.uniform(0.9, 1.5))
for k in range(16):
    a = rnd.uniform(0, 6.28); d = rnd.uniform(0.15, 1.9)
    standing_leaf(c, rnd, SEED[0] + d * math.cos(a), SEED[1] + d * math.sin(a), rnd.uniform(0.35, 1.0), rnd.uniform(0.8, 1.3))
flower(c, rnd, SEED[0] + 0.25, SEED[1] - 0.3, 0.95, 0.0)
# years later: the full pond (inside ~85 % of the stage-2 shore)
c = coll("BAY_Lotus_y3")
rmax = ST["POND"]["stages"][2]["r"] * 0.85
pts = []
while len(pts) < 330:
    x, y = CX + rnd.uniform(-rmax, rmax), CY + rnd.uniform(-rmax, rmax)
    if in_pond(x, y, rmax) and all((x - p) ** 2 + (y - q) ** 2 > 0.33 ** 2 for p, q in pts):
        pts.append((x, y))
for k, (x, y) in enumerate(pts):
    d = math.hypot(x - SEED[0], y - SEED[1]) / rmax                    # older and taller near the planting point
    r_ = rnd.random()
    if r_ < 0.18:
        coin(c, rnd, x, y, rnd.uniform(1.0, 1.8))
    elif r_ < 0.27:
        flower(c, rnd, x, y, rnd.uniform(0.9, 1.5) * (1.1 - 0.4 * d), rnd.choice((0.0, 0.2, 0.55, 0.85, 1.0, 1.0)))
    elif r_ < 0.32:
        flower(c, rnd, x, y, rnd.uniform(0.8, 1.3), 0.0, ripe=rnd.uniform(0.3, 1.0))
    else:
        standing_leaf(c, rnd, x, y, rnd.uniform(0.35, 1.35) * (1.15 - 0.45 * d), rnd.uniform(0.85, 1.6) * (1.1 - 0.3 * d))
for cn in ("BAY_Lotus_d005", "BAY_Lotus_d012", "BAY_Lotus_d023", "BAY_Lotus_d040", "BAY_Lotus_d318", "BAY_Lotus_y3"):
    print(cn, len(bpy.data.collections[cn].objects), "objects")
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
