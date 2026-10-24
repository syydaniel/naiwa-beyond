"""彼岸谷 story staging in the REAL valley (Saksun terrain). Locations (work/bay/staging.json, used by every shot script):
  POND   the lotus pond on the sunny north terrace (z ~43), beside the creek that comes down the north slope: a natural
         seep pool when Naiwa arrives (stage 0), dug out and dammed with stones over many days (stage 1), the full lotus
         pond years later (stage 2). One detailed bed mesh (0.2 m grid, irregular shore, mud ripples) fills a hole cut
         into the 2 m terrain; it stores the three stage shapes as attributes, a Geometry Nodes input "Stage" (0..2,
         keyed per shot by tod.set_pond_stage) blends them, and one water disc scales with the stage.
  L3     Naiwa's lander, 60 m west of the pond on the same terrace (long axis east-west, nose toward the pond).
  GP25   Grandpa's lander, years later, next to L3.
  CAMP   the foot of L3's ramp. TASTE  the lagoon shore at the river mouth (salt water). CREEK  the creek bend by the pond.
Clearing: attribute "clear" on BAY_Terrain (1 inside the camp / pond / landing circles) removes trees, shrubs, alien
plants and boulders there (flora_lib.build multiplies their density by 1 - clear); grass stays.
Re-runnable."""
import bpy, bmesh, math, json, os, random
import numpy as np
from mathutils import Vector
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
F = np.load(f"{R}/assets/dem/valley_fields.npz")
HX, HY, HZ = F["hx"], F["hy"], F["h_z"]


def ground(x, y):
    """bilinear height of the 2 m hero terrain"""
    c = (x - HX[0]) / (HX[1] - HX[0]); r = (y - HY[0]) / (HY[1] - HY[0])
    c0, r0 = int(math.floor(c)), int(math.floor(r)); fc, fr = c - c0, r - r0
    z00, z01, z10, z11 = HZ[r0, c0], HZ[r0, c0 + 1], HZ[r0 + 1, c0], HZ[r0 + 1, c0 + 1]
    return float((z00 * (1 - fc) + z01 * fc) * (1 - fr) + (z10 * (1 - fc) + z11 * fc) * fr)


P = (230.0, 172.0)
ST = dict(
    POND=dict(x=P[0], y=P[1], z=ground(*P), stages=[dict(r=3.6, depth=0.45), dict(r=8.5, depth=0.95), dict(r=12.5, depth=1.1)]),
    L3=dict(x=168.0, y=186.0, z=ground(168.0, 186.0), heading=-8.0),
    GP25=dict(x=150.0, y=212.0, z=ground(150.0, 212.0), heading=15.0),
    CAMP=dict(x=184.0, y=181.0, z=ground(184.0, 181.0)),
    TASTE=dict(x=6.0, y=6.0, z=0.0),
    CREEK=dict(x=254.0, y=156.0, z=ground(254.0, 156.0)),
    CLEAR=[(P[0], P[1], 20.0), (168.0, 186.0, 22.0), (150.0, 212.0, 18.0), (200.0, 180.0, 12.0)],
)
json.dump(ST, open(f"{R}/work/bay/staging.json", "w"), indent=1)

# ---------------------------------------------------------------- clearing attribute on the terrain
terr = bpy.data.objects["BAY_Terrain"]; me = terr.data
co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
clear = np.zeros(len(co), np.float32)
for cx, cy, rr in ST["CLEAR"]:
    d = np.hypot(co[:, 0] - cx, co[:, 1] - cy)
    clear = np.maximum(clear, np.clip((rr - d) / 6.0, 0, 1))
at = me.attributes.get("clear") or me.attributes.new("clear", 'FLOAT', 'POINT'); at.data.foreach_set("value", clear)

# ---------------------------------------------------------------- pond bed: ONE detailed mesh in a hole of the terrain,
# stage 0/1/2 shapes stored as attributes and mixed by a GN modifier input "Stage" (keyable per shot: set_pond_stage)
CP = bpy.data.collections.get("BAY_POND") or bpy.data.collections.new("BAY_POND")
if CP.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(CP)
for o in list(CP.objects):
    m_ = o.data; bpy.data.objects.remove(o, do_unlink=True)
    if m_ is not None and m_.users == 0:
        bpy.data.meshes.remove(m_)
gs = float(HX[1] - HX[0])
x0 = float(HX[0] + gs * math.floor((P[0] - 20.0 - HX[0]) / gs)); x1 = float(HX[0] + gs * math.ceil((P[0] + 20.0 - HX[0]) / gs))
y0 = float(HY[-1] + gs * math.floor((P[1] - 20.0 - HY[-1]) / gs)); y1 = float(HY[-1] + gs * math.ceil((P[1] + 20.0 - HY[-1]) / gs))
if "pond_hole" not in me:                                            # delete the terrain faces over the bed (vertices kept)
    bm = bmesh.new(); bm.from_mesh(me)
    dead = [f for f in bm.faces if all(x0 - 1e-3 <= v.co.x <= x1 + 1e-3 and y0 - 1e-3 <= v.co.y <= y1 + 1e-3 for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY'); bm.to_mesh(me); bm.free(); me["pond_hole"] = [x0, x1, y0, y1]
    print("terrain hole: %d faces" % len(dead))
me.update()
STEP = 0.2
nx, ny = int(round((x1 - x0) / STEP)) + 1, int(round((y1 - y0) / STEP)) + 1
xs = np.linspace(x0, x1, nx); ys = np.linspace(y0, y1, ny)
G = np.array([[ground(x, y) for x in xs] for y in ys], np.float32)
X, Y = np.meshgrid(xs, ys); TH = np.arctan2(Y - P[1], X - P[0]); RAD = np.hypot(X - P[0], Y - P[1])
z_surf = ST["POND"]["z"] - 0.18
rnd = random.Random(4)
harm = [(rnd.uniform(0, 6.28), rnd.uniform(0.04, 0.10)) for _ in range(6)]   # irregular shoreline


def blur(a, r):
    for _ in range(3):                                              # 3 box passes ~ gaussian
        k = np.ones(2 * r + 1) / (2 * r + 1)
        a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode='edge'), k, 'valid'), 0, a)
        a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode='edge'), k, 'valid'), 1, a)
    return a


rng = np.random.default_rng(7)
fine = blur(rng.normal(0, 1, (ny, nx)), 2) * 0.5 + blur(rng.normal(0, 1, (ny, nx)), 6) * 1.2
fine = fine / (np.abs(fine).max() + 1e-6) * 0.06
edge = np.clip(np.minimum.reduce([X - x0, x1 - X, Y - y0, y1 - Y]) / 3.0, 0, 1)   # exact terrain heights on the border
shore_r = lambda base: base * (1.0 + sum(a_ * np.sin((k + 2) * TH + p_) for k, (p_, a_) in enumerate(harm)))
stg_attrs = []
for si, stg in enumerate(ST["POND"]["stages"]):
    rs = shore_r(stg["r"])
    t = np.clip((rs + 1.6 - RAD) / 1.6, 0, 1); t = t * t * (3 - 2 * t)
    inner = np.clip((rs - RAD) / max(stg["r"], 1.0), 0, 1) ** 0.6
    Z = G - edge * (t * np.maximum(G - z_surf, 0) + t * stg["depth"] * (0.35 + 0.65 * inner)) + fine * edge * np.clip(t, 0.3, 1)
    gy_, gx_ = np.gradient(Z, STEP); slope = np.degrees(np.arctan(np.hypot(gx_, gy_)))
    depth = np.clip(z_surf - Z, 0, None)
    shore = np.exp(-((RAD - rs) / 0.9) ** 2)                         # the waterline ring: mud, rushes
    wet = np.clip(np.maximum(shore, (depth > 0) * 1.0) + 0.5 * np.clip((rs + 4 - RAD) / 4, 0, 1), 0, 1)
    stg_attrs.append(dict(z=Z, slope=slope, depth=depth, wet=wet, shore=shore, water=(depth > 0.01).astype(np.float32)))
bm = bmesh.new()
vs = [[bm.verts.new((float(X[r, c]), float(Y[r, c]), float(stg_attrs[1]["z"][r, c]))) for c in range(nx)] for r in range(ny)]
for r in range(ny - 1):
    for c in range(nx - 1):
        bm.faces.new((vs[r][c], vs[r][c + 1], vs[r + 1][c + 1], vs[r + 1][c]))
mb = bpy.data.meshes.new("BAY_PondBed"); bm.to_mesh(mb); bm.free(); mb.shade_smooth()
for si, A in enumerate(stg_attrs):
    for an, arr in A.items():
        a_ = mb.attributes.new(f"{an}{si}", 'FLOAT', 'POINT'); a_.data.foreach_set("value", arr.ravel().astype(np.float32))
for an, val in (("flow", 1.5), ("curv", 0.02), ("talus", 0.0)):
    a_ = mb.attributes.new(an, 'FLOAT', 'POINT'); a_.data.foreach_set("value", np.full(nx * ny, val, np.float32))
cl = np.zeros(nx * ny, np.float32)
for cx, cy, rr in ST["CLEAR"]:
    cl = np.maximum(cl, np.clip((rr - np.hypot(X.ravel() - cx, Y.ravel() - cy)) / 6.0, 0, 1))
a_ = mb.attributes.new("clear", 'FLOAT', 'POINT'); a_.data.foreach_set("value", cl)
mb.materials.append(bpy.data.materials["BAY_TerrainMat"])
bed = bpy.data.objects.new("BAY_PondBed", mb); CP.objects.link(bed)
# GN: Stage (0..2) -> position z and the shader attributes, piecewise linear between the stored stages
ng = bpy.data.node_groups.get("BAY_GN_PondStage")
if ng:
    bpy.data.node_groups.remove(ng)
ng = bpy.data.node_groups.new("BAY_GN_PondStage", 'GeometryNodeTree')
ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
sk = ng.interface.new_socket("Stage", in_out='INPUT', socket_type='NodeSocketFloat'); sk.min_value, sk.max_value = 0.0, 2.0
ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
N, L = ng.nodes, ng.links.new
gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
w1 = N.new("ShaderNodeMath"); w1.operation = 'MINIMUM'; L(gi.outputs["Stage"], w1.inputs[0]); w1.inputs[1].default_value = 1.0       # 0..1
w2 = N.new("ShaderNodeMath"); w2.operation = 'MAXIMUM'; s2 = N.new("ShaderNodeMath"); s2.operation = 'SUBTRACT'
L(gi.outputs["Stage"], s2.inputs[0]); s2.inputs[1].default_value = 1.0; L(s2.outputs[0], w2.inputs[0]); w2.inputs[1].default_value = 0.0  # 0..1


def staged(name):
    a0 = N.new("GeometryNodeInputNamedAttribute"); a0.data_type = 'FLOAT'; a0.inputs["Name"].default_value = f"{name}0"
    a1 = N.new("GeometryNodeInputNamedAttribute"); a1.data_type = 'FLOAT'; a1.inputs["Name"].default_value = f"{name}1"
    a2 = N.new("GeometryNodeInputNamedAttribute"); a2.data_type = 'FLOAT'; a2.inputs["Name"].default_value = f"{name}2"
    m1 = N.new("ShaderNodeMix"); m1.data_type = 'FLOAT'; L(w1.outputs[0], m1.inputs[0]); L(a0.outputs[0], m1.inputs[2]); L(a1.outputs[0], m1.inputs[3])
    m2 = N.new("ShaderNodeMix"); m2.data_type = 'FLOAT'; L(w2.outputs[0], m2.inputs[0]); L(m1.outputs[0], m2.inputs[2]); L(a2.outputs[0], m2.inputs[3])
    return m2.outputs[0]


geo = gi.outputs["Geometry"]
pos = N.new("GeometryNodeInputPosition"); sep = N.new("ShaderNodeSeparateXYZ"); L(pos.outputs[0], sep.inputs[0])
cmb = N.new("ShaderNodeCombineXYZ"); L(sep.outputs["X"], cmb.inputs["X"]); L(sep.outputs["Y"], cmb.inputs["Y"]); L(staged("z"), cmb.inputs["Z"])
sp = N.new("GeometryNodeSetPosition"); L(geo, sp.inputs["Geometry"]); L(cmb.outputs[0], sp.inputs["Position"]); geo = sp.outputs[0]
for an in ("slope", "depth", "wet", "shore", "water"):
    st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = 'FLOAT'; st.domain = 'POINT'; st.inputs["Name"].default_value = an
    L(geo, st.inputs["Geometry"]); L(staged(an), st.inputs["Value"]); geo = st.outputs[0]
L(geo, go.inputs["Geometry"])
md = bed.modifiers.new("stage", 'NODES'); md.node_group = ng
SOCK = next(i.identifier for i in ng.interface.items_tree if getattr(i, "name", "") == "Stage")
getattr(md.properties.inputs, SOCK).value = 1.0                     # Blender 5.2: modifier inputs live in properties.inputs
bed["stage_socket"] = SOCK
# water: one disc, its radius follows the stage (set_pond_stage keys its scale)
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, radius=1.0, segments=128)
mw = bpy.data.meshes.new("BAY_PondWater"); bm.to_mesh(mw); bm.free(); mw.materials.append(bpy.data.materials["BAY_WaterMat"])
water = bpy.data.objects.new("BAY_PondWater", mw); CP.objects.link(water); water.location = (P[0], P[1], z_surf)
RW = [stg["r"] * 1.3 + 1.2 for stg in ST["POND"]["stages"]]
water.scale = (RW[1], RW[1], 1.0); water["stage_radii"] = RW
ST["POND"]["surface_z"] = z_surf; ST["POND"]["hole"] = [x0, x1, y0, y1]
json.dump(ST, open(f"{R}/work/bay/staging.json", "w"), indent=1)
print("pond bed %dx%d at" % (nx, ny), P, "surface z %.2f" % z_surf)

# ---------------------------------------------------------------- landers and cast to their places
for rig, key in (("BAY_RIG_L3_Ship_Closed", "L3"), ("BAY_RIG_L3_Ship_Open", "L3"), ("BAY_RIG_GP25_Closed", "GP25"), ("BAY_RIG_GP25_Open", "GP25")):
    o = bpy.data.objects.get(rig)
    if o:
        s_ = ST[key]; o.location = (s_["x"], s_["y"], s_["z"]); o.rotation_euler = (0, 0, math.radians(s_["heading"]))
print("staging:", {k: (round(v["x"]), round(v["y"]), round(v["z"], 1)) for k, v in ST.items() if isinstance(v, dict) and "x" in v})
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
