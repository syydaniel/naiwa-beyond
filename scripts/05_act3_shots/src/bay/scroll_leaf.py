"""A young lotus leaf scroll (D1): the asset's rolled leaf reads as a cut green pipe with a beige end. A real
young Nelumbo leaf rises out of the water rolled from both margins toward the midrib: a spindle 10 to 16 cm long, pointed
at the tip, the margin a fine spiral seam, often a little reddish at the tip, waxy (water beads on it), on a thin
prickly petiole. make(xy, water_z, spec) builds it (lathe mesh + seam/tip shader), dew drops and the petiole, and
returns the root empty (sway it about the water line). spec: length, radius, above (how much of it is out of the
water), tilt (deg), az (deg), drops (count)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix


def _mat_scroll():
    m = bpy.data.materials.get("SCROLL_LeafMat")
    if m is not None:
        return m
    m = bpy.data.materials.new("SCROLL_LeafMat"); nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    co = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L(co.outputs["Object"], sp.inputs[0])

    def mm(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else L(x, n.inputs[i]))
        return n.outputs[0]
    ang = mm('DIVIDE', mm('ARCTAN2', sp.outputs["Y"], sp.outputs["X"]), 2 * math.pi)       # -0.5 .. 0.5 around the axis
    zt = N.new("ShaderNodeAttribute"); zt.attribute_name = "t"                              # 0 at the base .. 1 at the tip
    seam = mm('FRACT', mm('ADD', ang, mm('MULTIPLY', zt.outputs["Fac"], 1.35)))            # the margin spirals up the scroll
    line = N.new("ShaderNodeMapRange"); L(seam, line.inputs["Value"]); line.inputs["From Min"].default_value = 0.0
    line.inputs["From Max"].default_value = 0.035; line.inputs["To Min"].default_value = 1.0; line.inputs["To Max"].default_value = 0.0
    tip = N.new("ShaderNodeMapRange"); L(zt.outputs["Fac"], tip.inputs["Value"]); tip.inputs["From Min"].default_value = 0.78; tip.inputs["From Max"].default_value = 1.0
    tip.interpolation_type = 'SMOOTHSTEP'
    vn = N.new("ShaderNodeTexWave"); vn.wave_type = 'BANDS'; vn.bands_direction = 'Z'; vn.inputs["Scale"].default_value = 90.0   # fine veins
    vn.inputs["Distortion"].default_value = 2.0; L(co.outputs["Object"], vn.inputs["Vector"])
    base = N.new("ShaderNodeMix"); base.data_type = 'RGBA'; L(tip.outputs[0], base.inputs[0])
    base.inputs[6].default_value = (0.16, 0.33, 0.09, 1); base.inputs[7].default_value = (0.42, 0.22, 0.10, 1)   # green -> reddish tip
    dark = N.new("ShaderNodeMix"); dark.data_type = 'RGBA'; L(line.outputs[0], dark.inputs[0]); L(base.outputs[2], dark.inputs[6])
    dark.inputs[7].default_value = (0.05, 0.13, 0.03, 1)                                      # the seam: a dark fine line
    bs = N.new("ShaderNodeBsdfPrincipled"); L(dark.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.42
    bs.inputs["Subsurface Weight"].default_value = 0.5; bs.inputs["Subsurface Radius"].default_value = (0.35, 0.8, 0.2)
    bs.inputs["Subsurface Scale"].default_value = 0.004; bs.inputs["Coat Weight"].default_value = 0.35; bs.inputs["Coat Roughness"].default_value = 0.25
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15; bp.inputs["Distance"].default_value = 0.0004
    L(mm('ADD', mm('MULTIPLY', line.outputs[0], 2.0), vn.outputs["Fac"]), bp.inputs["Height"]); L(bp.outputs["Normal"], bs.inputs["Normal"])
    L(bs.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])
    return m


def _mat_petiole():
    m = bpy.data.materials.get("SCROLL_PetioleMat")
    if m is None:
        m = bpy.data.materials.new("SCROLL_PetioleMat"); b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.22, 0.30, 0.10, 1); b.inputs["Roughness"].default_value = 0.5
        b.inputs["Subsurface Weight"].default_value = 0.3; b.inputs["Subsurface Scale"].default_value = 0.003
    return m


def _mat_drop():
    m = bpy.data.materials.get("SCROLL_DropMat")
    if m is None:
        m = bpy.data.materials.new("SCROLL_DropMat"); b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (1, 1, 1, 1); b.inputs["Roughness"].default_value = 0.0
        b.inputs["IOR"].default_value = 1.333; b.inputs["Transmission Weight"].default_value = 1.0
    return m


def make(xy, water_z, spec, coll):
    L_ = spec.get("length", 0.14); R_ = spec.get("radius", 0.0085); above = spec.get("above", 0.11)
    rng = random.Random(5)
    root = bpy.data.objects.new("SCROLL_Root", None); coll.objects.link(root)
    root.location = (xy[0], xy[1], water_z)
    root.rotation_euler = (math.radians(spec.get("tilt", 6.0)), 0.0, math.radians(spec.get("az", 30.0)))
    # the scroll: a lathe of a spindle profile, attribute t = 0 (base) .. 1 (tip)
    bm = bmesh.new(); SEG, RINGS = 32, 48; rings = []
    base_r = 0.0032
    for k in range(RINGS + 1):
        t = k / RINGS; z = t * L_
        r = base_r + (R_ - base_r) * math.sin(math.pi * min(1.0, t / 0.55) * 0.5) ** 0.8          # widens over the lower half
        r *= (1.0 - max(0.0, (t - 0.55) / 0.45) ** 1.6) ** 0.7                                    # tapers to a point
        r = max(r, 0.0002)
        ring = []
        for j in range(SEG):
            a = 2 * math.pi * j / SEG
            wob = 1.0 + 0.04 * math.sin(3 * a + 7 * t)                                           # not a perfect cylinder
            ring.append(bm.verts.new((r * wob * math.cos(a), r * wob * math.sin(a), z)))
        rings.append(ring)
    for k in range(RINGS):
        for j in range(SEG):
            bm.faces.new((rings[k][j], rings[k][(j + 1) % SEG], rings[k + 1][(j + 1) % SEG], rings[k + 1][j]))
    bmesh.ops.contextual_create(bm, geom=rings[0])
    me = bpy.data.meshes.new("SCROLL_Leaf"); bm.to_mesh(me); bm.free()
    att = me.attributes.new("t", 'FLOAT', 'POINT')
    for v in me.vertices:
        att.data[v.index].value = v.co.z / L_
    for p in me.polygons:
        p.use_smooth = True
    leaf = bpy.data.objects.new("SCROLL_Leaf", me); coll.objects.link(leaf); leaf.parent = root
    leaf.location = (0, 0, above - L_ + L_ * 0.0)                                                 # its base sits under the water
    me.materials.append(_mat_scroll())
    # the petiole: from the mud up into the scroll's base, a slight curve
    cu = bpy.data.curves.new("SCROLL_Petiole", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0028; cu.bevel_resolution = 3
    spl = cu.splines.new('BEZIER'); spl.bezier_points.add(2)
    for bp_, co_ in zip(spl.bezier_points, ((0.012, -0.006, -0.40), (0.004, 0.0, -0.18), (0.0, 0.0, above - L_ + 0.004))):
        bp_.co = co_; bp_.handle_left_type = bp_.handle_right_type = 'AUTO'
    pet = bpy.data.objects.new("SCROLL_Petiole", cu); coll.objects.link(pet); pet.parent = root; cu.materials.append(_mat_petiole())
    # dew: a few beads on the waxy scroll (above the water only)
    for k in range(spec.get("drops", 4)):
        t = rng.uniform(0.25, 0.8); a = math.radians(spec.get("drop_face", 30.0) + rng.uniform(-50, 50)); rr = rng.uniform(0.0012, 0.0026)
        z = above - L_ + t * L_
        if z < 0.01:
            continue
        rad = R_ * (0.9 if t < 0.6 else 0.6)
        bpy_m = bpy.data.meshes.new(f"SCROLL_Drop{k}"); b2 = bmesh.new(); bmesh.ops.create_uvsphere(b2, u_segments=16, v_segments=10, radius=rr)
        for v in b2.verts:
            v.co.z *= 0.75
        b2.to_mesh(bpy_m); b2.free()
        for p in bpy_m.polygons:
            p.use_smooth = True
        d = bpy.data.objects.new(f"SCROLL_Drop{k}", bpy_m); coll.objects.link(d); d.parent = root
        d.location = ((rad + rr * 0.5) * math.cos(a), (rad + rr * 0.5) * math.sin(a), z)
        bpy_m.materials.append(_mat_drop())
    return root
