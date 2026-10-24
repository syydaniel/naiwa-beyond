"""彼岸谷 alien ecology layer: strange plants and drifting particles, Avatar-like but built to read as real.
Design: the moon's sun is a K-type orange star, so the native vegetation evolved other pigments. Cool family (dominant):
teal / blue-green grasses, acacias, willows; violet family: ghost-gum and mangrove canopies, heath; warm accents along the
water: crimson mosses and ferns, amber giant horsetails, orange fire-stick euphorbias and the helicoradian spirals. Only
the Earth plants the travellers bring (the lotus pond) are Earth-green: that patch of green grows through the story.
Night: bioluminescence (scene property "bay_night", see tod.py) in the spirals, the tube clusters, stream moss (b12) and
drifting woodsprite-like seeds.
Steps: alien_flora.py sources -> botaniq palette (Hue/Sat/Value of every bq_Vegetation / bq_Grass node + per-instance
hue jitter from the instancer attribute bay_hue) -> scatters (Helico, Tube) -> BAY_Sprites particle field around the
empty BAY_SpriteZone (scale x/y = half extents, z = top height above ground). Run after b16. Re-runnable."""
import bpy, math
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
if bpy.context.window:
    bpy.context.window.scene = sc
exec(open(f"{R}/src/bay/alien_flora.py").read())
FL = bpy.data.collections["BAY_FLORA"]
exec(open(f"{R}/src/bay/flora_lib.py").read())

# ---------------------------------------------------------------- palette: (hue shift, saturation x, value x) relative to the
# untouched botaniq Hue / Saturation / Value per material (work/bay/botaniq_orig_hsv.json), selectable by env PALETTE (b12 too)
import json, os
ORIG = json.load(open(f"{R}/work/bay/botaniq_orig_hsv.json"))
TREES = {
    "A": {"ghostgum": (0.52, 0.75, 1.1), "euphorbia": (-0.12, 1.3, 1.2), "kapok": (-0.27, 1.3, 0.8)},
    "B": {"acacia": (0.20, 0.85, 1.0), "strelitzia": (0.18, 0.9, 1.0), "willow": (0.16, 0.55, 1.1), "rush": (0.12, 0.8, 1.0),
          "ponytail": (0.30, 0.8, 0.95), "ghostgum": (0.56, 0.75, 1.15), "mangrove": (0.45, 0.8, 0.6),
          "kapok": (-0.27, 1.3, 0.8), "fern": (-0.22, 1.05, 0.8), "horsetail": (-0.15, 1.0, 0.9), "euphorbia": (-0.12, 1.3, 1.2)},
    "C": {"acacia": (0.22, 0.6, 1.1), "strelitzia": (0.2, 0.8, 1.0), "willow": (0.18, 0.4, 1.2), "rush": (0.1, 0.8, 1.0),
          "ponytail": (0.3, 0.7, 1.0), "ghostgum": (0.25, 0.5, 1.2), "mangrove": (0.2, 0.7, 0.8), "kapok": (0.2, 0.7, 1.0),
          "fern": (0.15, 0.8, 1.0), "horsetail": (-0.15, 1.0, 0.9), "euphorbia": (-0.12, 1.3, 1.2)},
}
GRASS = {"A": (0.0, 1.0, 1.0), "B": (0.17, 0.85, 1.0), "C": (-0.24, 0.9, 0.9)}
MOSS = {"A": (-0.25, 1.0, 0.9), "B": (-0.25, 1.0, 0.9), "C": (0.2, 0.8, 1.0)}          # cushions match the stream moss tint
PK = os.environ.get("PALETTE", "B")
JITTER = 0.035


def hue_hook(m, node, sock, base):
    """hue input <- base + bay_hue * JITTER (instancer attribute from flora_lib, 0 when missing)"""
    nt = m.node_tree
    for l in list(node.inputs[sock].links):
        nt.links.remove(l)
    at = nt.nodes.get("BAY_HueAttr") or nt.nodes.new("ShaderNodeAttribute")
    at.name = "BAY_HueAttr"; at.attribute_type = 'INSTANCER'; at.attribute_name = "bay_hue"
    ma = nt.nodes.get("BAY_HueAdd" + sock) or nt.nodes.new("ShaderNodeMath")
    ma.name = "BAY_HueAdd" + sock; ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = JITTER; ma.inputs[2].default_value = base % 1.0
    nt.links.new(at.outputs["Fac"], ma.inputs[0]); nt.links.new(ma.outputs[0], node.inputs[sock])


def paint(m, dh, sm, vm_):
    o = ORIG.get(m.name)
    if o is None:                                                    # first time: record the untouched botaniq values
        if any(n.name.startswith("BAY_HueAdd") for n in m.node_tree.nodes):
            return False
        o = {}
        for n in m.node_tree.nodes:
            if n.type == 'GROUP' and n.node_tree and n.node_tree.name.startswith(("bq_Vegetation", "bq_Grass")):
                for i in n.inputs:
                    if i.name in ("Hue", "Saturation", "Value", "Fresh Hue", "Fresh Saturation", "Fresh Value", "Dry Hue",
                                  "Dry Saturation", "Dry Value") and not i.is_linked:
                        o[i.name] = float(i.default_value)
        if not o:
            return False
        ORIG[m.name] = o; json.dump(ORIG, open(f"{R}/work/bay/botaniq_orig_hsv.json", "w"), indent=1)
    for n in m.node_tree.nodes:
        if n.type == 'GROUP' and n.node_tree and n.node_tree.name.startswith("bq_Vegetation"):
            n.inputs["Saturation"].default_value = o["Saturation"] * sm; n.inputs["Value"].default_value = o["Value"] * vm_
            hue_hook(m, n, "Hue", o["Hue"] + dh)
        if n.type == 'GROUP' and n.node_tree and n.node_tree.name.startswith("bq_Grass"):
            for pre in ("Fresh ", "Dry "):
                n.inputs[pre + "Saturation"].default_value = o[pre + "Saturation"] * sm; n.inputs[pre + "Value"].default_value = o[pre + "Value"] * vm_
                hue_hook(m, n, pre + "Hue", o[pre + "Hue"] + dh)
    return True


groups = ["mangrove", "horsetail", "willow", "fern", "strelitzia", "ghostgum", "kapok", "acacia", "ponytail", "euphorbia", "rush",
          "grass", "sward", "swarddry", "weed", "moss", "bluegrass", "sedge"]
done = set()
for g in groups:
    dh, sm, vm_ = (GRASS[PK] if g in ("grass", "sward", "swarddry", "weed") else MOSS[PK] if g == "moss"
                   else TREES[PK].get(g, (0.0, 1.0, 1.0)))
    for o in list(bpy.data.collections[f"BAY_SRC_{g}"].all_objects):
        for slot in o.material_slots:
            m = slot.material
            if m is None or m.name in done or "Bark" in m.name:
                continue
            done.add(m.name)
            if paint(m, dh, sm, vm_):
                print("palette", PK, g, m.name, dh, sm, vm_)
# blue fescue: no golden flower panicles (they read as a wheat field); the alien turf does not flower like Earth grass
import bmesh
for o in list(bpy.data.collections["BAY_SRC_bluegrass"].all_objects):
    fl = [i for i, s_ in enumerate(o.material_slots) if s_.material and "Flower" in s_.material.name]
    if fl and o.type == 'MESH':
        bm = bmesh.new(); bm.from_mesh(o.data)
        dead = [f for f in bm.faces if f.material_index in fl]
        if dead:
            bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(o.data); print("fescue flowers removed:", o.name, len(dead))
        bm.free()

# ---------------------------------------------------------------- scatters
lay = []
lay.append(build("Helico", bpy.data.collections["BAY_SRC_helico"],
                 D(lambda h: h.mul(h.ramp(h.attr("flow"), 2.1, 2.7), h.ramp(h.attr("slope"), 28, 14), h.ramp(h.z(), 0.8, 1.6),
                                   h.ramp(h.z(), 140, 90), h.noise(1 / 22, 21.0, 0.52, 0.62), 0.35)),
                 scale=(0.7, 1.5), seed=201, tilt=0.08, cull=(260, 0.3)))
lay.append(build("Tube", bpy.data.collections["BAY_SRC_tube"],
                 D(lambda h: h.mul(h.ramp(h.attr("wet"), 0.15, 0.5), h.ramp(h.attr("curv"), -0.005, 0.03), h.ramp(h.attr("slope"), 32, 18),
                                   h.ramp(h.z(), 0.8, 1.5), h.noise(1 / 35, 22.0, 0.55, 0.64), 0.06)),
                 scale=(0.7, 1.4), seed=211, tilt=0.05, cull=(260, 0.3), zoff=-0.05))

# ---------------------------------------------------------------- drifting seeds (particle field)
zone = bpy.data.objects.get("BAY_SpriteZone")
if zone is None:
    zone = bpy.data.objects.new("BAY_SpriteZone", None); zone.empty_display_type = 'CUBE'; FL.objects.link(zone)
    zone.location = (60, 60, 0); zone.scale = (30, 30, 7)
for o in [o for o in bpy.data.objects if o.name == "BAY_Sprites"]:
    bpy.data.objects.remove(o, do_unlink=True)
ng = bpy.data.node_groups.get("BAY_GN_Sprites")
if ng:
    bpy.data.node_groups.remove(ng)
ng = bpy.data.node_groups.new("BAY_GN_Sprites", 'GeometryNodeTree')
ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
N, L = ng.nodes, ng.links.new
gout = N.new("NodeGroupOutput"); N.new("NodeGroupInput")


def vm(op, a, b=None, c=None):
    n = N.new("ShaderNodeVectorMath"); n.operation = op
    for i, x in enumerate((a, b, c)):
        if x is None:
            continue
        (n.inputs[i].__setattr__("default_value", x) if isinstance(x, tuple) else L(x, n.inputs[i]))
    return n.outputs[0]


def fm(op, a, b=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else L(x, n.inputs[i]))
    return n.outputs[0]


pts = N.new("GeometryNodePoints"); pts.inputs["Count"].default_value = 140; pts.inputs["Radius"].default_value = 0.02
idx = N.new("GeometryNodeInputIndex")
r0 = N.new("FunctionNodeRandomValue"); r0.data_type = 'FLOAT_VECTOR'; r0.inputs["Min"].default_value = (0, 0, 0)
r0.inputs["Max"].default_value = (1, 1, 1); r0.inputs["Seed"].default_value = 7; L(idx.outputs[0], r0.inputs["ID"])
rs = N.new("FunctionNodeRandomValue"); rs.data_type = 'FLOAT'; rs.inputs["Min"].default_value = 0.6; rs.inputs["Max"].default_value = 1.4
rs.inputs["Seed"].default_value = 8; L(idx.outputs[0], rs.inputs["ID"])
tm = N.new("GeometryNodeInputSceneTime")
zi = N.new("GeometryNodeObjectInfo"); zi.inputs["Object"].default_value = zone; zi.transform_space = 'ORIGINAL'
ext = vm('MULTIPLY', zi.outputs["Scale"], (2.0, 2.0, 1.0))                       # full extents (x, y) and top height (z)
WD = math.radians(70.0)
vsc = N.new("ShaderNodeVectorMath"); vsc.operation = 'SCALE'                    # m/s: light breeze + slow rise
vsc.inputs[0].default_value = (0.22 * math.sin(WD), 0.22 * math.cos(WD), 0.035)
L(fm('MULTIPLY', tm.outputs["Seconds"], rs.outputs[0]), vsc.inputs["Scale"])
pu = vm('ADD', r0.outputs[0], vm('DIVIDE', vsc.outputs[0], ext))
pw = vm('WRAP', pu, (1.0, 1.0, 1.0), (0.0, 0.0, 0.0))                             # endless field: wrap inside the zone
sp = N.new("ShaderNodeSeparateXYZ"); L(pw, sp.inputs[0])
cx = N.new("ShaderNodeSeparateXYZ"); L(zi.outputs["Location"], cx.inputs[0])
ce = N.new("ShaderNodeSeparateXYZ"); L(ext, ce.inputs[0])
wx = fm('ADD', cx.outputs["X"], fm('MULTIPLY', fm('SUBTRACT', sp.outputs["X"], 0.5), ce.outputs["X"]))
wy = fm('ADD', cx.outputs["Y"], fm('MULTIPLY', fm('SUBTRACT', sp.outputs["Y"], 0.5), ce.outputs["Y"]))
hh = fm('ADD', 0.25, fm('MULTIPLY', sp.outputs["Z"], fm('SUBTRACT', ce.outputs["Z"], 0.25)))
src = N.new("ShaderNodeCombineXYZ"); L(wx, src.inputs["X"]); L(wy, src.inputs["Y"]); src.inputs["Z"].default_value = 2000.0
ti = N.new("GeometryNodeObjectInfo"); ti.inputs["Object"].default_value = bpy.data.objects["BAY_Terrain"]; ti.transform_space = 'ORIGINAL'
rc = N.new("GeometryNodeRaycast"); L(ti.outputs["Geometry"], rc.inputs["Target Geometry"]); L(src.outputs[0], rc.inputs["Source Position"])
rc.inputs["Ray Direction"].default_value = (0, 0, -1); rc.inputs["Ray Length"].default_value = 5000.0
gz = N.new("ShaderNodeSeparateXYZ"); L(rc.outputs["Hit Position"], gz.inputs[0])
pos = N.new("ShaderNodeCombineXYZ"); L(wx, pos.inputs["X"]); L(wy, pos.inputs["Y"])
L(fm('ADD', fm('MAXIMUM', gz.outputs["Z"], 0.0), hh), pos.inputs["Z"])           # above the ground or the water
nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'; nz.inputs["Scale"].default_value = 0.12; nz.inputs["Detail"].default_value = 1.0
L(pos.outputs[0], nz.inputs["Vector"]); L(fm('MULTIPLY', tm.outputs["Seconds"], 0.07), nz.inputs["W"])
wob = vm('SCALE', vm('SUBTRACT', nz.outputs["Color"], (0.5, 0.5, 0.5)))
wsc = wob.node; wsc.inputs["Scale"].default_value = 2.4
setp = N.new("GeometryNodeSetPosition"); L(pts.outputs[0], setp.inputs["Geometry"]); L(vm('ADD', pos.outputs[0], wob), setp.inputs["Position"])
spr = N.new("GeometryNodeObjectInfo"); spr.inputs["Object"].default_value = bpy.data.objects["BAY_Sprite"]; spr.transform_space = 'ORIGINAL'
spr.inputs["As Instance"].default_value = True
rr = N.new("FunctionNodeRandomValue"); rr.data_type = 'FLOAT_VECTOR'; rr.inputs["Min"].default_value = (-0.35, -0.35, 0)
rr.inputs["Max"].default_value = (0.35, 0.35, 6.2832); rr.inputs["Seed"].default_value = 9; L(idx.outputs[0], rr.inputs["ID"])
spin = N.new("ShaderNodeCombineXYZ"); L(fm('MULTIPLY', tm.outputs["Seconds"], 0.3), spin.inputs["Z"])
inst = N.new("GeometryNodeInstanceOnPoints"); L(setp.outputs[0], inst.inputs["Points"]); L(spr.outputs["Geometry"], inst.inputs["Instance"])
L(vm('ADD', rr.outputs[0], spin.outputs[0]), inst.inputs["Rotation"]); L(rs.outputs[0], inst.inputs["Scale"])
rp = N.new("FunctionNodeRandomValue"); rp.data_type = 'FLOAT'; rp.inputs["Min"].default_value = 0.0; rp.inputs["Max"].default_value = 6.2832
rp.inputs["Seed"].default_value = 10; L(idx.outputs[0], rp.inputs["ID"])
pulse = fm('ADD', 0.25, fm('MULTIPLY', 0.75, fm('POWER', fm('ADD', 0.5, fm('MULTIPLY', 0.5, fm('SINE', fm('ADD', rp.outputs[0],
            fm('MULTIPLY', tm.outputs["Seconds"], fm('MULTIPLY', rs.outputs[0], 0.9)))))), 3.0)))
stg = N.new("GeometryNodeStoreNamedAttribute"); stg.data_type = 'FLOAT'; stg.domain = 'INSTANCE'; stg.inputs["Name"].default_value = "bay_glow"
L(inst.outputs[0], stg.inputs["Geometry"]); L(pulse, stg.inputs["Value"])
L(stg.outputs[0], gout.inputs[0])
me = bpy.data.meshes.get("BAY_FloraCarrier") or bpy.data.meshes.new("BAY_FloraCarrier")
so = bpy.data.objects.new("BAY_Sprites", me); FL.objects.link(so)
so.modifiers.new("sprites", 'NODES').node_group = ng
if "bay_night" not in sc:
    sc["bay_night"] = 0.0
print("alien layer:", [o.name for o in lay], "+ BAY_Sprites")
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
