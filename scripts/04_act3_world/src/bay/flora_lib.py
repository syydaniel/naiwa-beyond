"""Shared scatter toolkit for 彼岸谷 flora (exec'd by b16_flora.py and b18_alien.py): build() = carrier object + GN
scatter on BAY_Terrain (density field -> random points -> optional cull to BAY_ShotCam -> instances with random scale /
yaw / tilt, per-instance attributes bay_hue (-1..1) and bq_brightness (0.82..1.12)), F()/D() density field helpers.
Needs FL (the BAY_FLORA collection) defined by the caller."""
import bpy, math
BEND_LAYERS = ("Sward", "SwardDry", "Grass", "Weed", "BlueGrass", "Sedge", "Rush", "PondRush", "PondSedge", "Fern")   # low plants only
cam = bpy.data.objects.get("BAY_ShotCam")
if cam is None:
    cd = bpy.data.cameras.new("BAY_ShotCam"); cd.clip_end = 200000; cd.clip_start = 0.05
    cam = bpy.data.objects.new("BAY_ShotCam", cd); bpy.data.collections["BAY_CAMS"].objects.link(cam)
terr = bpy.data.objects["BAY_Terrain"]


def build(name, coll, density_fn, scale=(0.8, 1.2), seed=0, cull=None, align_normal=False, zoff=0.0, tilt=0.0, scale_fn=None):
    """carrier object + GN tree; density_fn(nodes) -> socket (instances per m^2)"""
    for o in [o for o in bpy.data.objects if o.name == f"BAY_Flora_{name}"]:
        bpy.data.objects.remove(o, do_unlink=True)
    me = bpy.data.meshes.get(f"BAY_FloraCarrier") or bpy.data.meshes.new("BAY_FloraCarrier")
    ob = bpy.data.objects.new(f"BAY_Flora_{name}", me); FL.objects.link(ob)
    ng = bpy.data.node_groups.new(f"BAY_GN_{name}", 'GeometryNodeTree')
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links.new
    gin = N.new("NodeGroupInput"); gout = N.new("NodeGroupOutput")
    oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = terr; oi.transform_space = 'RELATIVE'
    surf = oi.outputs["Geometry"]
    bed = bpy.data.objects.get("BAY_PondBed")
    if bed is not None:                                              # the pond bed fills a hole in the terrain
        ob_ = N.new("GeometryNodeObjectInfo"); ob_.inputs["Object"].default_value = bed; ob_.transform_space = 'RELATIVE'
        jn = N.new("GeometryNodeJoinGeometry"); L(oi.outputs["Geometry"], jn.inputs[0]); L(ob_.outputs["Geometry"], jn.inputs[0])
        surf = jn.outputs[0]
    dens = density_fn(N, L)
    big = name not in ("Sward", "SwardDry", "Grass", "Weed", "Moss", "Rush", "Sedge", "BlueGrass", "Pebble", "Pebble2", "Litter", "PondRush", "PondSedge")
    def _attr(n_):
        a_ = N.new("GeometryNodeInputNamedAttribute"); a_.data_type = 'FLOAT'; a_.inputs["Name"].default_value = n_; return a_.outputs[0]
    if name not in ("Mangrove", "Pebble", "Stone", "Rush", "PondRush", "CascadeRock"):           # nothing else grows in open water (lagoon, pond)
        keep = N.new("ShaderNodeMath"); keep.operation = 'SUBTRACT'; keep.inputs[0].default_value = 1.0; keep.use_clamp = True
        wsum = N.new("ShaderNodeMath"); wsum.operation = 'ADD'; L(_attr("water"), wsum.inputs[0]); L(_attr("stream"), wsum.inputs[1])
        L(wsum.outputs[0], keep.inputs[1])
        km = N.new("ShaderNodeMath"); km.operation = 'MULTIPLY'; L(dens, km.inputs[0]); L(keep.outputs[0], km.inputs[1]); dens = km.outputs[0]
    if big:
        kc = N.new("ShaderNodeMath"); kc.operation = 'SUBTRACT'; kc.inputs[0].default_value = 1.0; kc.use_clamp = True
        L(_attr("clear"), kc.inputs[1])
        k2 = N.new("ShaderNodeMath"); k2.operation = 'MULTIPLY'; L(dens, k2.inputs[0]); L(kc.outputs[0], k2.inputs[1]); dens = k2.outputs[0]
    dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.distribute_method = 'RANDOM'
    dist.inputs["Seed"].default_value = seed
    L(surf, dist.inputs["Mesh"]); L(dens, dist.inputs["Density"])
    pts = dist.outputs["Points"]
    if cull is not None:                                             # keep points near the shot camera and inside its view cone
        ci = N.new("GeometryNodeObjectInfo"); ci.inputs["Object"].default_value = cam; ci.transform_space = 'RELATIVE'
        pos = N.new("GeometryNodeInputPosition")
        dv = N.new("ShaderNodeVectorMath"); dv.operation = 'SUBTRACT'; L(pos.outputs[0], dv.inputs[0]); L(ci.outputs["Location"], dv.inputs[1])
        ln = N.new("ShaderNodeVectorMath"); ln.operation = 'LENGTH'; L(dv.outputs[0], ln.inputs[0])
        nrm = N.new("ShaderNodeVectorMath"); nrm.operation = 'NORMALIZE'; L(dv.outputs[0], nrm.inputs[0])
        fwd = N.new("FunctionNodeRotateVector"); fwd.inputs["Vector"].default_value = (0, 0, -1)
        L(ci.outputs["Rotation"], fwd.inputs["Rotation"])
        dot = N.new("ShaderNodeVectorMath"); dot.operation = 'DOT_PRODUCT'; L(nrm.outputs[0], dot.inputs[0]); L(fwd.outputs[0], dot.inputs[1])
        far_ = N.new("FunctionNodeCompare"); far_.data_type = 'FLOAT'; far_.operation = 'GREATER_THAN'
        L(ln.outputs["Value"], far_.inputs[0]); far_.inputs[1].default_value = cull[0]
        out_ = N.new("FunctionNodeCompare"); out_.data_type = 'FLOAT'; out_.operation = 'LESS_THAN'
        L(dot.outputs["Value"], out_.inputs[0]); out_.inputs[1].default_value = cull[1]
        near_ = N.new("FunctionNodeCompare"); near_.data_type = 'FLOAT'; near_.operation = 'GREATER_THAN'
        L(ln.outputs["Value"], near_.inputs[0]); near_.inputs[1].default_value = 4.0                  # never cull right at the camera
        both = N.new("FunctionNodeBooleanMath"); both.operation = 'AND'; L(out_.outputs[0], both.inputs[0]); L(near_.outputs[0], both.inputs[1])
        orx = N.new("FunctionNodeBooleanMath"); orx.operation = 'OR'; L(far_.outputs[0], orx.inputs[0]); L(both.outputs[0], orx.inputs[1])
        dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = 'POINT'; L(pts, dl.inputs["Geometry"]); L(orx.outputs[0], dl.inputs["Selection"])
        pts = dl.outputs["Geometry"]
    col = N.new("GeometryNodeCollectionInfo"); col.inputs["Collection"].default_value = coll
    col.inputs["Separate Children"].default_value = True; col.inputs["Reset Children"].default_value = True
    rs = N.new("FunctionNodeRandomValue"); rs.data_type = 'FLOAT'; rs.inputs["Min"].default_value = scale[0]; rs.inputs["Max"].default_value = scale[1]
    rs.inputs["Seed"].default_value = seed + 1
    rr = N.new("FunctionNodeRandomValue"); rr.data_type = 'FLOAT_VECTOR'; rr.inputs["Min"].default_value = (-tilt, -tilt, 0); rr.inputs["Max"].default_value = (tilt, tilt, 6.2832)
    rr.inputs["Seed"].default_value = seed + 2
    ri = N.new("FunctionNodeRandomValue"); ri.data_type = 'INT'; ri.inputs["Min"].default_value = 0; ri.inputs["Max"].default_value = 99; ri.inputs["Seed"].default_value = seed + 3
    inst = N.new("GeometryNodeInstanceOnPoints"); inst.inputs["Pick Instance"].default_value = True
    L(pts, inst.inputs["Points"]); L(col.outputs[0], inst.inputs["Instance"]); L(ri.outputs[0], inst.inputs["Instance Index"])
    if scale_fn is None:
        L(rs.outputs[0], inst.inputs["Scale"])
    else:                                                            # habitat-driven size (e.g. taller in wet hollows)
        sm = N.new("ShaderNodeMath"); sm.operation = 'MULTIPLY'; L(rs.outputs[0], sm.inputs[0]); L(scale_fn(F(N, L)), sm.inputs[1])
        L(sm.outputs[0], inst.inputs["Scale"])
    if align_normal:
        al = N.new("FunctionNodeAlignRotationToVector"); al.axis = 'Z'; L(dist.outputs["Normal"], al.inputs["Vector"])
        rot = N.new("FunctionNodeRotateRotation"); L(al.outputs[0], rot.inputs["Rotation"])
        e2r = N.new("FunctionNodeEulerToRotation"); L(rr.outputs[0], e2r.inputs[0]); L(e2r.outputs[0], rot.inputs["Rotate By"])
        L(rot.outputs[0], inst.inputs["Rotation"])
    else:
        L(rr.outputs[0], inst.inputs["Rotation"])
    g = inst.outputs["Instances"]
    if name in BEND_LAYERS and bpy.data.collections.get("BAY_INTERACT"):  # interaction: bend away from characters / downwash
        pos = N.new("GeometryNodeInputPosition"); best_b = None; best_v = None
        for io in sorted(bpy.data.collections["BAY_INTERACT"].objects, key=lambda o: o.name):
            oi_ = N.new("GeometryNodeObjectInfo"); oi_.inputs["Object"].default_value = io; oi_.transform_space = 'ORIGINAL'
            sc_ = N.new("ShaderNodeSeparateXYZ"); L(oi_.outputs["Scale"], sc_.inputs[0])
            dv_ = N.new("ShaderNodeVectorMath"); dv_.operation = 'SUBTRACT'; L(pos.outputs[0], dv_.inputs[0]); L(oi_.outputs["Location"], dv_.inputs[1])
            fl_ = N.new("ShaderNodeVectorMath"); fl_.operation = 'MULTIPLY'; L(dv_.outputs[0], fl_.inputs[0]); fl_.inputs[1].default_value = (1, 1, 0)
            ln_ = N.new("ShaderNodeVectorMath"); ln_.operation = 'LENGTH'; L(fl_.outputs[0], ln_.inputs[0])
            q_ = N.new("ShaderNodeMath"); q_.operation = 'DIVIDE'; L(ln_.outputs["Value"], q_.inputs[0]); L(sc_.outputs["X"], q_.inputs[1])
            f_ = N.new("ShaderNodeMath"); f_.operation = 'SUBTRACT'; f_.inputs[0].default_value = 1.0; L(q_.outputs[0], f_.inputs[1]); f_.use_clamp = True
            f2 = N.new("ShaderNodeMath"); f2.operation = 'POWER'; L(f_.outputs[0], f2.inputs[0]); f2.inputs[1].default_value = 2.0
            b_ = N.new("ShaderNodeMath"); b_.operation = 'MULTIPLY'; L(f2.outputs[0], b_.inputs[0]); L(sc_.outputs["Z"], b_.inputs[1])
            nv_ = N.new("ShaderNodeVectorMath"); nv_.operation = 'NORMALIZE'; L(fl_.outputs[0], nv_.inputs[0])
            if best_b is None:
                best_b, best_v = b_.outputs[0], nv_.outputs[0]
            else:
                cmp_ = N.new("FunctionNodeCompare"); cmp_.data_type = 'FLOAT'; cmp_.operation = 'GREATER_THAN'
                L(b_.outputs[0], cmp_.inputs[0]); L(best_b, cmp_.inputs[1])
                sb_ = N.new("GeometryNodeSwitch"); sb_.input_type = 'FLOAT'; L(cmp_.outputs[0], sb_.inputs["Switch"]); L(best_b, sb_.inputs["False"]); L(b_.outputs[0], sb_.inputs["True"])
                sv_ = N.new("GeometryNodeSwitch"); sv_.input_type = 'VECTOR'; L(cmp_.outputs[0], sv_.inputs["Switch"]); L(best_v, sv_.inputs["False"]); L(nv_.outputs[0], sv_.inputs["True"])
                best_b, best_v = sb_.outputs[0], sv_.outputs[0]
        tilt = N.new("ShaderNodeVectorMath"); tilt.operation = 'SCALE'; L(best_v, tilt.inputs[0]); L(best_b, tilt.inputs["Scale"])
        tl2 = N.new("ShaderNodeVectorMath"); tl2.operation = 'SCALE'; L(tilt.outputs[0], tl2.inputs[0]); tl2.inputs["Scale"].default_value = 2.1
        upv = N.new("ShaderNodeVectorMath"); upv.operation = 'ADD'; upv.inputs[0].default_value = (0, 0, 1); L(tl2.outputs[0], upv.inputs[1])
        al_ = N.new("FunctionNodeAlignRotationToVector"); al_.axis = 'Z'; L(upv.outputs[0], al_.inputs["Vector"])
        rot_ = N.new("GeometryNodeRotateInstances"); L(g, rot_.inputs["Instances"]); L(al_.outputs[0], rot_.inputs["Rotation"])
        rot_.inputs["Local Space"].default_value = False
        g = rot_.outputs[0]
    for an, lo, hi, sd in (("bay_hue", -1.0, 1.0, 4), ("bq_brightness", 0.82, 1.12, 5)):
        rv = N.new("FunctionNodeRandomValue"); rv.data_type = 'FLOAT'; rv.inputs["Min"].default_value = lo
        rv.inputs["Max"].default_value = hi; rv.inputs["Seed"].default_value = seed + 10 * sd
        st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = 'FLOAT'; st.domain = 'INSTANCE'
        st.inputs["Name"].default_value = an; L(g, st.inputs["Geometry"]); L(rv.outputs[0], st.inputs["Value"]); g = st.outputs["Geometry"]
    if zoff:
        tr = N.new("GeometryNodeTranslateInstances"); tr.inputs["Translation"].default_value = (0, 0, zoff); L(g, tr.inputs["Instances"]); g = tr.outputs[0]
    L(g, gout.inputs[0])
    md = ob.modifiers.new("scatter", 'NODES'); md.node_group = ng
    return ob


# ---- density helpers (fields on the terrain)
def F(N, L):
    class H:
        pass
    h = H()

    def attr(n):
        a = N.new("GeometryNodeInputNamedAttribute"); a.data_type = 'FLOAT'; a.inputs["Name"].default_value = n; return a.outputs[0]

    def ramp(v, a, b):
        m = N.new("ShaderNodeMapRange"); m.interpolation_type = 'SMOOTHSTEP'; L(v, m.inputs["Value"])
        m.inputs["From Min"].default_value = a; m.inputs["From Max"].default_value = b; return m.outputs["Result"]

    def mul(*xs):
        cur = xs[0]
        for x in xs[1:]:
            m = N.new("ShaderNodeMath"); m.operation = 'MULTIPLY'
            L(cur, m.inputs[0]) if not isinstance(cur, (int, float)) else setattr(m.inputs[0], "default_value", cur)
            L(x, m.inputs[1]) if not isinstance(x, (int, float)) else setattr(m.inputs[1], "default_value", x)
            cur = m.outputs[0]
        return cur

    def noise(scale, seed=0.0, lo=0.5, hi=0.62):
        p = N.new("GeometryNodeInputPosition"); nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'
        nz.inputs["Scale"].default_value = scale; nz.inputs["W"].default_value = seed; nz.inputs["Detail"].default_value = 3
        L(p.outputs[0], nz.inputs["Vector"]); return ramp(nz.outputs["Fac"], lo, hi)

    def z():
        p = N.new("GeometryNodeInputPosition"); s_ = N.new("ShaderNodeSeparateXYZ"); L(p.outputs[0], s_.inputs[0]); return s_.outputs["Z"]
    def add(*xs):
        cur = xs[0]
        for x in xs[1:]:
            m = N.new("ShaderNodeMath"); m.operation = 'ADD'
            L(cur, m.inputs[0]) if not isinstance(cur, (int, float)) else setattr(m.inputs[0], "default_value", cur)
            L(x, m.inputs[1]) if not isinstance(x, (int, float)) else setattr(m.inputs[1], "default_value", x)
            cur = m.outputs[0]
        return cur

    def near_trees(layers, far, near):
        """1 under the canopy of the given BAY_Flora_* layers (distance to their instance points), 0 beyond `far` m"""
        j = N.new("GeometryNodeJoinGeometry")
        for ln in layers:
            o = bpy.data.objects.get(f"BAY_Flora_{ln}")
            if o is None:
                continue
            oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = o; oi.transform_space = 'RELATIVE'
            ip = N.new("GeometryNodeInstancesToPoints"); L(oi.outputs["Geometry"], ip.inputs["Instances"]); L(ip.outputs[0], j.inputs[0])
        gp = N.new("GeometryNodeProximity"); gp.target_element = 'POINTS'; L(j.outputs[0], gp.inputs["Target"])
        return ramp(gp.outputs["Distance"], far, near)
    h.attr, h.ramp, h.mul, h.noise, h.z, h.add, h.near_trees = attr, ramp, mul, noise, z, add, near_trees
    return h


def D(fn):
    def f(N, L):
        return fn(F(N, L))
    return f


