"""Running water for 彼岸谷 from the traced channels (stream_paths.py -> work/bay/streams.json):
  BAY_River: the main river from the valley head to the lagoon (3-7 m wide, ~0.35 m deep);
  BAY_Creek: the creek from the pond bend over the terrace edge (the 20 m cascade, 44 deg) down to the river
             (0.7-1.6 m wide); cut where it joins the river.
Each = a ribbon mesh along the channel (5 columns across, a slight crown, surface = bed + depth, never uphill),
attributes: steep (0..1 from the bed slope: white water), dist (metres along the flow), across (-1..1).
BAY_StreamMat: clear water whose ripples flow downstream (noise in (dist - t * speed, across), speed per object via its
colour G) + aerated white water on steep parts and along the edges of the cascade; BAY_FallMist: spray mist volume at
the foot of the cascade. Re-runnable."""
import bpy, bmesh, json, math, os
from mathutils import Vector
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["BAY"]
SS = json.load(open(f"{R}/work/bay/streams.json"))
CW = bpy.data.collections["BAY_WATER"]
for o in [o for o in bpy.data.objects if o.name in ("BAY_River", "BAY_Creek", "BAY_FallMist")]:
    me = o.data; bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

# ---------------------------------------------------------------- material
m = bpy.data.materials.get("BAY_StreamMat") or bpy.data.materials.new("BAY_StreamMat")
nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new


def attr(n):
    a = N.new("ShaderNodeAttribute"); a.attribute_type = 'GEOMETRY'; a.attribute_name = n; return a.outputs["Fac"]


def mth(op, a, b=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        (n.inputs[i].__setattr__("default_value", v) if isinstance(v, (int, float)) else L(v, n.inputs[i]))
    return n.outputs[0]


oi = N.new("ShaderNodeObjectInfo"); spc = N.new("ShaderNodeSeparateColor"); L(oi.outputs["Color"], spc.inputs[0])   # G = flow speed m/s
clock = N.new("ShaderNodeValue"); clock.name = clock.label = "BAY_StreamClock"                                   # seconds, keyed linear
flowd = mth('SUBTRACT', attr("dist"), mth('MULTIPLY', clock.outputs[0], spc.outputs["Green"]))
cx = N.new("ShaderNodeCombineXYZ"); L(flowd, cx.inputs["X"]); L(mth('MULTIPLY', attr("across"), 0.6), cx.inputs["Y"])
def rip(scale_x, scale_y, detail, w):
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale_x, scale_y, 1.0); L(cx.outputs[0], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'; nz.inputs["Detail"].default_value = detail; nz.inputs["Roughness"].default_value = 0.6
    L(mp.outputs[0], nz.inputs["Vector"]); L(mth('MULTIPLY', clock.outputs[0], w), nz.inputs["W"]); return nz.outputs["Fac"]
r1 = rip(1.1, 2.6, 6, 0.35); r2 = rip(4.0, 7.0, 4, 0.8)
h = mth('ADD', r1, mth('MULTIPLY', r2, 0.4))
steep = attr("steep")
bump = N.new("ShaderNodeBump"); L(mth('MULTIPLY', h, mth('ADD', 0.35, mth('MULTIPLY', steep, 2.0))), bump.inputs["Height"])
bump.inputs["Strength"].default_value = 0.5; bump.inputs["Distance"].default_value = 0.03
wat = N.new("ShaderNodeBsdfPrincipled"); wat.inputs["Base Color"].default_value = (0.85, 0.95, 0.93, 1)
wat.inputs["Transmission Weight"].default_value = 1.0; wat.inputs["IOR"].default_value = 1.333; wat.inputs["Roughness"].default_value = 0.04
L(bump.outputs[0], wat.inputs["Normal"])
# white water: steep bed + noise streaks along the flow + the edges of fast water
streak = rip(0.6, 9.0, 5, 1.2)
edge = mth('POWER', mth('ABSOLUTE', attr("across")), 3.0)
foam = mth('MULTIPLY', mth('ADD', mth('MULTIPLY', steep, 1.3), mth('MULTIPLY', edge, mth('MULTIPLY', steep, 0.8))), streak)
fm = N.new("ShaderNodeMapRange"); L(foam, fm.inputs["Value"]); fm.inputs["From Min"].default_value = 0.35; fm.inputs["From Max"].default_value = 0.75
fw = N.new("ShaderNodeBsdfPrincipled"); fw.inputs["Base Color"].default_value = (0.92, 0.95, 0.96, 1); fw.inputs["Roughness"].default_value = 0.45
fw.inputs["Subsurface Weight"].default_value = 0.6; fw.inputs["Subsurface Radius"].default_value = (0.05, 0.06, 0.07); L(bump.outputs[0], fw.inputs["Normal"])
mx = N.new("ShaderNodeMixShader"); L(fm.outputs["Result"], mx.inputs[0]); L(wat.outputs[0], mx.inputs[1]); L(fw.outputs[0], mx.inputs[2])
out = N.new("ShaderNodeOutputMaterial"); L(mx.outputs[0], out.inputs["Surface"])
clock.outputs[0].default_value = 0.0; clock.outputs[0].keyframe_insert("default_value", frame=1)
clock.outputs[0].default_value = 100.0; clock.outputs[0].keyframe_insert("default_value", frame=2401)
for fc in m.node_tree.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'
    fc.extrapolation = 'LINEAR'


# ---------------------------------------------------------------- ribbons
TERR = bpy.data.objects["BAY_Terrain"]
CARVED = TERR.data.attributes.get("z_orig") is not None
I_LIP, I_POOL = 51, 57                                                   # b28: the free fall between them has no ribbon


def ground_z(x, y):
    hit, p, *_ = TERR.ray_cast(Vector((x, y, 900.0)) - TERR.location, Vector((0, 0, -1)))
    return p.z + TERR.location.z if hit else None


def ribbon(s, name, depth, speed, cut_flow=None, skip=None):
    X, Y, ZB, FL, SL, WD = (s[k] for k in ("x", "y", "zbed", "flow", "slope", "width"))
    n = len(X)
    if cut_flow is not None:
        for i in range(n):
            if FL[i] > cut_flow:
                n = i + 3; break
    if CARVED and name == "BAY_Creek":                                    # follow the carved basin below the waterfall
        ZB = list(ZB)
        for i in range(I_LIP + 1, n):
            g = ground_z(X[i], Y[i])
            if g is not None:
                ZB[i] = min(ZB[i], g)
        for i in range(1, n):
            ZB[i] = min(ZB[i], ZB[i - 1])
    bm = bmesh.new(); cols = 5; rows = []
    for i in range(n):
        i0, i1 = max(0, i - 1), min(n - 1, i + 1)
        tx, ty = X[i1] - X[i0], Y[i1] - Y[i0]; ln = math.hypot(tx, ty) or 1.0; tx, ty = tx / ln, ty / ln
        nx_, ny_ = -ty, tx
        st = min(1.0, max(0.0, (SL[i] - 12.0) / 20.0))
        d = depth * (1.0 - 0.75 * st)                                   # thin sheet over the cascade
        w = WD[i] * (1.0 + 1.3 * st)                                     # the cascade spreads over its rock step
        row = []
        for k in range(cols):
            a = k / (cols - 1) * 2 - 1
            z = ZB[i] + d - 0.04 * a * a                                 # crown: lower at the edges (they tuck into the banks)
            row.append(bm.verts.new((X[i] + nx_ * a * w * 0.5, Y[i] + ny_ * a * w * 0.5, z)))
        rows.append((row, st, i * 1.0))
    for i in range(n - 1):
        if skip and skip[0] <= i < skip[1]:
            continue                                                     # the free fall (b28 curtain) has no ribbon
        for k in range(cols - 1):
            bm.faces.new((rows[i][0][k], rows[i][0][k + 1], rows[i + 1][0][k + 1], rows[i + 1][0][k]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth()
    stv, dist, acr = [], [], []
    for i in range(n):
        for k in range(cols):
            stv.append(rows[i][1]); dist.append(rows[i][2]); acr.append(k / (cols - 1) * 2 - 1)
    for an, arr in (("steep", stv), ("dist", dist), ("across", acr)):
        at = me.attributes.new(an, 'FLOAT', 'POINT'); at.data.foreach_set("value", arr)
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); CW.objects.link(o); o.color = (0, speed, 0, 1)
    return o, n


riv = next(s for s in SS if s["name"] == "river"); crk = next(s for s in SS if s["name"] == "creek")
o1, n1 = ribbon(riv, "BAY_River", 0.35, 0.6)
o2, n2 = ribbon(crk, "BAY_Creek", 0.14, 1.2, cut_flow=4.5, skip=(I_LIP, I_POOL) if CARVED else None)
# spray mist at the foot of the cascade
i_fall = max(range(len(crk["slope"])), key=lambda i: crk["slope"][i]); j = min(len(crk["x"]) - 1, i_fall + 10)
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); me = bpy.data.meshes.new("BAY_FallMist"); bm.to_mesh(me); bm.free()
mist = bpy.data.objects.new("BAY_FallMist", me); CW.objects.link(mist)
mist.location = (crk["x"][j], crk["y"][j], crk["zbed"][j] + 3.0); mist.scale = (16, 16, 10); mist.visible_shadow = False
# plunge pool at the foot of the cascade
jp = min(len(crk["x"]) - 1, i_fall + 6)
bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, radius=2.6, segments=48); pm = bpy.data.meshes.new("BAY_PlungePool"); bm.to_mesh(pm); bm.free()
for o in [o for o in bpy.data.objects if o.name == "BAY_PlungePool"]:
    bpy.data.objects.remove(o, do_unlink=True)
pool = bpy.data.objects.new("BAY_PlungePool", pm); CW.objects.link(pool); pm.materials.append(bpy.data.materials["BAY_WaterMat"])
pool.location = (crk["x"][jp], crk["y"][jp], crk["zbed"][jp] + 0.25); pool.scale = (1.0, 0.75, 1.0)
mm = bpy.data.materials.get("BAY_FallMistMat") or bpy.data.materials.new("BAY_FallMistMat")
t = mm.node_tree; t.nodes.clear(); N2, L2 = t.nodes, t.links.new
tc = N2.new("ShaderNodeTexCoord"); gr = N2.new("ShaderNodeTexGradient"); gr.gradient_type = 'SPHERICAL'; L2(tc.outputs["Object"], gr.inputs["Vector"])
nz = N2.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 5; L2(tc.outputs["Object"], nz.inputs["Vector"])
mu = N2.new("ShaderNodeMath"); mu.operation = 'MULTIPLY'; L2(gr.outputs["Fac"], mu.inputs[0]); L2(nz.outputs["Fac"], mu.inputs[1])
mu2 = N2.new("ShaderNodeMath"); mu2.operation = 'MULTIPLY'; L2(mu.outputs[0], mu2.inputs[0]); mu2.inputs[1].default_value = 0.08
pv = N2.new("ShaderNodeVolumePrincipled"); L2(mu2.outputs[0], pv.inputs["Density"]); pv.inputs["Color"].default_value = (0.95, 0.97, 1.0, 1)
pv.inputs["Anisotropy"].default_value = 0.5
o_ = N2.new("ShaderNodeOutputMaterial"); L2(pv.outputs[0], o_.inputs["Volume"])
mist.data.materials.append(mm)
print("streams: river %d rows, creek %d rows, cascade at" % (n1, n2), (round(crk["x"][i_fall]), round(crk["y"][i_fall]), round(crk["zbed"][i_fall], 1)))
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
