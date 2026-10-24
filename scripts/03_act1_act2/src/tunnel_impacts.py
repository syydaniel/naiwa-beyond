"""9a/9b impacts: sparks are points that splatter where something hits the ship. Every spark is simulated analytically
in the SHIP's frame by Geometry Nodes (legacy particles do not inherit the ship's 140 m/s, so their sparks are left
behind at birth): a point cloud parented to the ship carries per-spark birth frame, lifetime and
velocity; GN moves each point (with drag), drops it outside its lifetime and stores its age, the material cools it from
white-hot through orange to dull red. Each impact also flashes (a bead that is transparent when off + a point light).
Run after tunnel_v2.py. Re-runnable."""
import bpy, bmesh, math, random
from mathutils import Vector
sc = bpy.data.scenes["Tunnel"]; bpy.context.window.scene = sc
C = bpy.data.collections["TUNNEL_ENV"]
F0, F1, HD = 1601, 1800, 12
for o in [o for o in C.objects if o.name.startswith(("TN_Imp", "TN_SparkEm", "TN_Spark", "TN_Flash"))]:
    bpy.data.objects.remove(o, do_unlink=True)
ship = bpy.data.objects["TN_Ship"]
hull = bpy.data.objects["SHIP2_Hull"].data
rr = random.Random(2024)
# ---------------- impact sites on leading faces (a third of them inside the 9b / 9a1 views)
bm = bmesh.new(); bm.from_mesh(hull); bm.faces.ensure_lookup_table()
cands = [f for f in bm.faces if (f.normal.y > 0.25 or (f.normal.z > 0.6 and f.calc_center_median().y > -1.0)) and f.calc_area() > 0.002]
star = [f for f in cands if f.calc_center_median().x > 0.6 and 2.5 < f.calc_center_median().y < 7.0]
roof = [f for f in cands if f.normal.z > 0.6 and 2.0 < f.calc_center_median().y < 6.0]
frames = sorted(rr.sample(range(F0 - 6, F1 + 6), 54))
IMP = []
for i, f in enumerate(frames):
    pool = star if i % 3 == 0 else (roof if i % 3 == 1 else cands)
    face = rr.choice(pool)
    # a random point inside the face
    vs = [v.co for v in face.verts]; wts = [rr.random() for _ in vs]; s_ = sum(wts)
    c = sum((v * (w / s_) for v, w in zip(vs, wts)), Vector()) + face.normal * 0.004
    IMP.append((f, c, face.normal.copy()))
bm.free()
# ---------------- the spark cloud: one vertex per spark with its own birth, life and velocity
def rand_unit():
    while True:
        v = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1)))
        if 0.05 < v.length <= 1.0: return v.normalized()
P, BIRTH, LIFE, VEL = [], [], [], []
for f, c, n in IMP:
    big = rr.random() < 0.3
    for j in range(rr.randint(90, 220) if big else rr.randint(30, 90)):
        d = (n * rr.uniform(0.4, 1.4) + rand_unit() * rr.uniform(0.4, 1.3)).normalized()
        if d.dot(n) < 0: d = d - n * 2 * d.dot(n)                       # out of the surface, never into it
        sp = rr.uniform(1.0, 6.0) * (1.3 if big else 1.0)
        v = d * sp + Vector((0, -rr.uniform(1.0, 7.0), 0))              # aft drift: the impactor's momentum
        P.append(c); BIRTH.append(float(f) + rr.uniform(0.0, 1.5)); LIFE.append(rr.uniform(3.0, 22.0) * (1.3 if big else 1.0)); VEL.append(v)
me = bpy.data.meshes.new("TN_SparkCloud"); me.from_pydata([tuple(p) for p in P], [], [])
for name, vals in (("birth", BIRTH), ("life", LIFE)):
    a = me.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set("value", vals)
a = me.attributes.new("vel", 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set("vector", [x for v in VEL for x in v])
cloud = bpy.data.objects.new("TN_SparkCloud", me); C.objects.link(cloud); cloud.parent = ship
# the spark: a point
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.011); sm = bpy.data.meshes.new("TN_Spark"); bm.to_mesh(sm); bm.free()
m = bpy.data.materials.get("M_Spark3") or bpy.data.materials.new("M_Spark3"); m.use_nodes = True
nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); L(e.outputs[0], out.inputs[0])
at = N.new("ShaderNodeAttribute"); at.attribute_type = 'INSTANCER'; at.attribute_name = "age"
cr = N.new("ShaderNodeValToRGB"); L(at.outputs["Fac"], cr.inputs[0]); el = cr.color_ramp.elements
el[0].position = 0.0; el[0].color = (1.0, 0.96, 0.88, 1); el[1].position = 1.0; el[1].color = (0.5, 0.05, 0.01, 1)
el.new(0.3).color = (1.0, 0.62, 0.18, 1)
fd = N.new("ShaderNodeMapRange"); L(at.outputs["Fac"], fd.inputs["Value"]); fd.inputs["To Min"].default_value = 1.0; fd.inputs["To Max"].default_value = 0.03
pw = N.new("ShaderNodeMath"); pw.operation = 'POWER'; L(fd.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 1.8
at2 = N.new("ShaderNodeAttribute"); at2.attribute_type = 'INSTANCER'; at2.attribute_name = "bright"
m1 = N.new("ShaderNodeMath"); m1.operation = 'MULTIPLY'; L(pw.outputs[0], m1.inputs[0]); L(at2.outputs["Fac"], m1.inputs[1])
m2 = N.new("ShaderNodeMath"); m2.operation = 'MULTIPLY'; L(m1.outputs[0], m2.inputs[0]); m2.inputs[1].default_value = 320.0
L(cr.outputs[0], e.inputs["Color"]); L(m2.outputs[0], e.inputs["Strength"])
sm.materials.append(m)
spark = bpy.data.objects.new("TN_Spark", sm); C.objects.link(spark); spark.location = (0, 0, -10000); spark.hide_render = True
# ---------------- GN: move, cull, age, instance
ng = bpy.data.node_groups.get("TN_SparkGN")
if ng: bpy.data.node_groups.remove(ng)
ng = bpy.data.node_groups.new("TN_SparkGN", 'GeometryNodeTree')
ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
G = ng.nodes; GL = ng.links.new
gi = G.new("NodeGroupInput"); go = G.new("NodeGroupOutput")
tm = G.new("GeometryNodeInputSceneTime")
nb = G.new("GeometryNodeInputNamedAttribute"); nb.data_type = 'FLOAT'; nb.inputs["Name"].default_value = "birth"
nl = G.new("GeometryNodeInputNamedAttribute"); nl.data_type = 'FLOAT'; nl.inputs["Name"].default_value = "life"
nv = G.new("GeometryNodeInputNamedAttribute"); nv.data_type = 'FLOAT_VECTOR'; nv.inputs["Name"].default_value = "vel"
def fm(op, a, b=None):
    n = G.new("ShaderNodeMath"); n.operation = op
    for k_, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[k_].default_value = x
        else: GL(x, n.inputs[k_])
    return n.outputs[0]
age_f = fm('SUBTRACT', tm.outputs["Frame"], nb.outputs["Attribute"])                       # frames since birth
frac = fm('DIVIDE', age_f, nl.outputs["Attribute"])
dead = fm('MAXIMUM', fm('LESS_THAN', age_f, 0.0), fm('GREATER_THAN', frac, 1.0))
# drag: distance = v * T * (1 - 0.35 * frac)  (T in seconds)
tsec = fm('MULTIPLY', fm('MAXIMUM', age_f, 0.0), 1.0 / 24.0)
k_ = fm('MULTIPLY', tsec, fm('SUBTRACT', 1.0, fm('MULTIPLY', fm('MINIMUM', frac, 1.0), 0.35)))
off = G.new("ShaderNodeVectorMath"); off.operation = 'SCALE'; GL(nv.outputs["Attribute"], off.inputs[0]); GL(k_, off.inputs["Scale"])
sid = G.new("GeometryNodeStoreNamedAttribute"); sid.data_type = 'INT'; sid.domain = 'POINT'; sid.inputs["Name"].default_value = "id"
idx = G.new("GeometryNodeInputIndex"); GL(gi.outputs[0], sid.inputs["Geometry"]); GL(idx.outputs[0], sid.inputs["Value"])   # stable ids: motion blur matches each spark
setp = G.new("GeometryNodeSetPosition"); GL(sid.outputs[0], setp.inputs["Geometry"]); GL(off.outputs[0], setp.inputs["Offset"])
dl = G.new("GeometryNodeDeleteGeometry"); dl.domain = 'POINT'; GL(setp.outputs[0], dl.inputs["Geometry"]); GL(dead, dl.inputs["Selection"])
m2p = G.new("GeometryNodeMeshToPoints"); GL(dl.outputs[0], m2p.inputs["Mesh"])
oinf = G.new("GeometryNodeObjectInfo"); oinf.inputs["Object"].default_value = spark
rs = G.new("FunctionNodeRandomValue"); rs.data_type = 'FLOAT'; rs.inputs["Min"].default_value = 0.5; rs.inputs["Max"].default_value = 1.6
iop = G.new("GeometryNodeInstanceOnPoints"); GL(m2p.outputs[0], iop.inputs["Points"]); GL(oinf.outputs["Geometry"], iop.inputs["Instance"]); GL(rs.outputs["Value"], iop.inputs["Scale"])
sa = G.new("GeometryNodeStoreNamedAttribute"); sa.data_type = 'FLOAT'; sa.domain = 'INSTANCE'; sa.inputs["Name"].default_value = "age"
GL(iop.outputs[0], sa.inputs["Geometry"]); GL(fm('MINIMUM', fm('MAXIMUM', frac, 0.0), 1.0), sa.inputs["Value"])
rb = G.new("FunctionNodeRandomValue"); rb.data_type = 'FLOAT'; rb.inputs["Min"].default_value = 0.3; rb.inputs["Max"].default_value = 1.0; rb.inputs["Seed"].default_value = 7
sb = G.new("GeometryNodeStoreNamedAttribute"); sb.data_type = 'FLOAT'; sb.domain = 'INSTANCE'; sb.inputs["Name"].default_value = "bright"
GL(sa.outputs[0], sb.inputs["Geometry"]); GL(rb.outputs["Value"], sb.inputs["Value"])
GL(sb.outputs[0], go.inputs[0])
mod = cloud.modifiers.new("sparks", 'NODES'); mod.node_group = ng
# ---------------- flashes: beads that are fully transparent when off, and short point lights
fmat = bpy.data.materials.get("M_Flash2") or bpy.data.materials.new("M_Flash2"); fmat.use_nodes = True
nt = fmat.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
o2 = N.new("ShaderNodeOutputMaterial"); e2 = N.new("ShaderNodeEmission"); e2.inputs["Color"].default_value = (1.0, 0.93, 0.82, 1)
oi = N.new("ShaderNodeObjectInfo"); sep = N.new("ShaderNodeSeparateColor"); L(oi.outputs["Color"], sep.inputs[0])
mm = N.new("ShaderNodeMath"); mm.operation = 'MULTIPLY'; L(sep.outputs[0], mm.inputs[0]); mm.inputs[1].default_value = 900.0; L(mm.outputs[0], e2.inputs["Strength"])
tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); L(sep.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(e2.outputs[0], mx.inputs[2])
L(mx.outputs[0], o2.inputs[0]); fmat.surface_render_method = 'BLENDED'
for k, (f, c, n) in enumerate(IMP):
    fb = bmesh.new(); bmesh.ops.create_icosphere(fb, subdivisions=2, radius=0.05); fme = bpy.data.meshes.new(f"TN_Flash{k}"); fb.to_mesh(fme); fb.free()
    fme.materials.append(fmat); fo = bpy.data.objects.new(f"TN_Flash{k}", fme); C.objects.link(fo); fo.parent = ship; fo.location = c + n * 0.02
    fo.visible_shadow = False
    for ff, v in ((F0 - HD, 0.0), (f - 1, 0.0), (f, 1.0), (f + 1, 0.4), (f + 3, 0.0)):
        fo.color = (v, v, v, 1); fo.keyframe_insert("color", frame=ff)
    for ff, h in ((F0 - HD, True), (f - 1, False), (f + 4, True)):
        fo.hide_render = h; fo.keyframe_insert("hide_render", frame=ff)
    ld = bpy.data.lights.new(f"TN_ImpL{k}", 'POINT'); ld.color = (1.0, 0.8, 0.55); ld.shadow_soft_size = 0.05
    lo = bpy.data.objects.new(f"TN_ImpL{k}", ld); C.objects.link(lo); lo.parent = ship; lo.location = c + n * 0.15
    for ff, v in ((F0 - HD, 0.0), (f - 1, 0.0), (f, 700.0), (f + 1, 260.0), (f + 4, 0.0)):
        ld.energy = v; ld.keyframe_insert("energy", frame=ff)
    for idb in (fo, ld):
        for l_ in idb.animation_data.action.layers:
            for s_ in l_.strips:
                for cb in s_.channelbags:
                    for fc in cb.fcurves:
                        if fc.data_path == "hide_render":
                            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
print("impacts:", len(IMP), "sparks:", len(P))
