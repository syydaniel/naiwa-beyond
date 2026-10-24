"""Scene 'Tunnel' (9a/9b): the cinematic wormhole passage.
Principles: mostly darkness with few strong sources; photographic textures (GPT nebulae 101/102/103 smeared along the
tube) rather than procedural noise; depth (two inner veil shells at other speeds, a field of dust at all distances);
atmosphere (a volume of thin haze around the ship that the moving lights carve into shafts); cameras bolted to the hull
that shake with the ship. No visible end (strong bends). 1601-1800 (+12 handles). Run tunnel_impacts.py afterwards.
Re-runnable."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler, noise
R_ = "~/Movies/NAIWA_BEYOND"; GEN = "~/Desktop/奶蛙_生图素材包/生成结果"
F0, F1, HD = 1601, 1800, 12
sc = bpy.data.scenes["Tunnel"]; bpy.context.window.scene = sc
ap = bpy.data.scenes["Approach"]
sc.render.engine = ap.render.engine; sc.render.resolution_x, sc.render.resolution_y = 1920, 804; sc.render.fps = 24
sc.view_settings.view_transform = ap.view_settings.view_transform; sc.view_settings.look = ap.view_settings.look
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5; sc.eevee.taa_render_samples = 64; sc.eevee.use_raytracing = True
sc.eevee.volumetric_tile_size = '4'; sc.eevee.volumetric_samples = 96; sc.eevee.volumetric_start = 0.5; sc.eevee.volumetric_end = 220.0
sc.eevee.use_volumetric_shadows = True
sc.render.film_transparent = False
sc.frame_start, sc.frame_end = F0 - HD, F1 + HD
C = bpy.data.collections["TUNNEL_ENV"]
for o in list(C.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for o in list(sc.collection.objects):
    if o.name.startswith(("SHIP_INST_Tunnel", "CAM_TESTTN")):
        bpy.data.objects.remove(o, do_unlink=True)
w = sc.world
if w:                                                      # black world: all light comes from the tube and the lights
    for n in w.node_tree.nodes:
        if n.type == 'BACKGROUND': n.inputs[0].default_value = (0, 0, 0, 1); n.inputs[1].default_value = 0.0


def new(name, data=None, parent=None):
    o = bpy.data.objects.new(name, data); C.objects.link(o)
    if parent: o.parent = parent
    return o


V = 140.0
DUR = (F1 - F0 + 2 * HD) / 24.0
LEN = V * DUR + 2400.0


def axis(y):
    return Vector((38.0 * math.sin(y * 0.0042), y, 26.0 * math.sin(y * 0.0034 + 1.0)))


def tube(name, RT, mat, seg=128, rings=None):
    rings = rings or int(LEN / 12)
    bm = bmesh.new(); rows = []
    for i in range(rings + 1):
        y = -300.0 + LEN * i / rings; c = axis(y)
        rows.append([bm.verts.new(c + Vector((RT * math.cos(2 * math.pi * k / seg), 0, RT * math.sin(2 * math.pi * k / seg)))) for k in range(seg)])
    uvl = bm.loops.layers.uv.new()
    for i, (a, b) in enumerate(zip(rows[:-1], rows[1:])):
        for k in range(seg):
            f = bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
            for l_, (du, dv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                l_[uvl].uv = ((k + du) / seg, (i + dv) / rings)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat); o = new(name, me); o.visible_shadow = False
    return o


def mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); return m, nt, nt.nodes, nt.links.new


def wall_material(name, layers, stars_gain, base_gain, transparent=False):
    """layers: list of (image, along-scale, around-repeat, scroll speed, gain, tint)"""
    m, nt, N, L = mat(name)
    out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord")
    sp = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["UV"], sp.inputs[0])
    tv = N.new("ShaderNodeValue"); tv.name = "TN_T"
    acc = None
    def mth(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for k_, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[k_].default_value = x
            else: L(x, n.inputs[k_])
        return n.outputs[0]
    for img, along, around, speed, gain, tint in layers:
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(img, check_existing=True); t.extension = 'REPEAT'; t.interpolation = 'Cubic'
        cv = N.new("ShaderNodeCombineXYZ")
        L(mth('MULTIPLY', sp.outputs["X"], around), cv.inputs[0])
        L(mth('ADD', mth('MULTIPLY', sp.outputs["Y"], along), mth('MULTIPLY', tv.outputs[0], speed)), cv.inputs[1])
        L(cv.outputs[0], t.inputs["Vector"])
        # gamma > 1 deepens the darks of the photo: mostly black with bright structures
        hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.35; L(t.outputs["Color"], hs.inputs["Color"])   # restrained palette
        gm = N.new("ShaderNodeGamma"); gm.inputs["Gamma"].default_value = 3.2; L(hs.outputs[0], gm.inputs["Color"])
        sc_ = N.new("ShaderNodeVectorMath"); sc_.operation = 'MULTIPLY'; L(gm.outputs[0], sc_.inputs[0]); sc_.inputs[1].default_value = tuple(x * gain for x in tint)
        if acc is None: acc = sc_.outputs[0]
        else:
            ad = N.new("ShaderNodeVectorMath"); ad.operation = 'ADD'; L(acc, ad.inputs[0]); L(sc_.outputs[0], ad.inputs[1]); acc = ad.outputs[0]
    if stars_gain:
        lon = mth('MULTIPLY', sp.outputs["X"], 2 * math.pi)
        lat = mth('SINE', mth('MULTIPLY', mth('ADD', sp.outputs["Y"], mth('MULTIPLY', tv.outputs[0], -0.35)), LEN / 40.0 / 80.0))
        dv = N.new("ShaderNodeCombineXYZ"); L(mth('COSINE', lon), dv.inputs[0]); L(mth('SINE', lon), dv.inputs[1]); L(mth('MULTIPLY', lat, 0.85), dv.inputs[2])
        e = N.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(f"{R_}/tex/tunnel_far.exr", check_existing=True); L(dv.outputs[0], e.inputs["Vector"])
        sg = N.new("ShaderNodeVectorMath"); sg.operation = 'SCALE'; L(e.outputs["Color"], sg.inputs[0]); sg.inputs["Scale"].default_value = stars_gain
        ad = N.new("ShaderNodeVectorMath"); ad.operation = 'ADD'; L(acc, ad.inputs[0]); L(sg.outputs[0], ad.inputs[1]); acc = ad.outputs[0]
    em = N.new("ShaderNodeEmission"); L(acc, em.inputs["Color"]); em.inputs["Strength"].default_value = base_gain
    if transparent:
        tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L(em.outputs[0], ad.inputs[0]); L(tr.outputs[0], ad.inputs[1])
        L(ad.outputs[0], out.inputs[0]); m.surface_render_method = 'BLENDED'
    else:
        L(em.outputs[0], out.inputs[0])
    for f, t_ in ((F0 - HD, 0.0), (F1 + HD, DUR)):
        tv.outputs[0].default_value = t_; tv.outputs[0].keyframe_insert("default_value", frame=f)
    for l_ in nt.animation_data.action.layers:
        for s_ in l_.strips:
            for cb in s_.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    return m


N101, N102, N103 = (f"{GEN}/{n}.png" for n in ("101_space_nebula_teal", "102_space_dust_gold", "103_space_nebula_magenta"))
STREAK = f"{GEN}/29_light_tunnel.png"
# the outer wall: the far galaxy's nebulae, smeared and racing
wall = tube("TN_Wall", 30.0, wall_material("M_TunWall", [
    (N101, 2.0, 1.0, -0.55, 0.8, (0.85, 0.97, 1.0)),
    (N103, 3.0, 2.0, -0.42, 0.25, (1.0, 0.92, 0.95)),
    (N102, 1.4, 1.0, -0.70, 1.0, (1.0, 0.86, 0.62))], stars_gain=3.0, base_gain=1.0))
# two inner veils (mostly transparent): faster and slower than the wall -> parallax, depth
v1 = tube("TN_Veil1", 18.0, wall_material("M_TunVeil1", [(N102, 6.0, 3.0, -1.6, 0.45, (1.0, 0.85, 0.65))], 0, 1.0, transparent=True), seg=96)
v2 = tube("TN_Veil2", 10.0, wall_material("M_TunVeil2", [(N101, 9.0, 2.0, -2.4, 0.25, (0.7, 0.9, 1.0))], 0, 1.0, transparent=True), seg=96)
# ---------------- rig: everything near the ship rides it
rig = new("TN_Rig")
def rig_at(f):
    y = V * (f - (F0 - HD)) / 24.0; return axis(y), (axis(y + 5) - axis(y - 5)).normalized()
rig.rotation_mode = 'QUATERNION'
for f in range(F0 - HD, F1 + HD + 1, 2):
    p, d = rig_at(f); rig.location = p; rig.rotation_quaternion = d.to_track_quat('Y', 'Z')
    rig.keyframe_insert("location", frame=f); rig.keyframe_insert("rotation_quaternion", frame=f)
ship = new("TN_Ship", None, rig); ship.instance_type = 'COLLECTION'; ship.instance_collection = bpy.data.collections["SHIP2"]
# the ship itself shudders (fine buffeting), cameras bolted to it share every jolt
ship.rotation_mode = 'XYZ'
for f in range(F0 - HD, F1 + HD + 1):
    a = 0.35
    ship.rotation_euler = (math.radians(a * noise.noise(Vector((f * 0.45, 1.0, 0.0)))), math.radians(a * 1.6 * noise.noise(Vector((f * 0.41, 2.0, 0.0)))),
                           math.radians(a * noise.noise(Vector((f * 0.37, 3.0, 0.0)))))
    ship.location = Vector((noise.noise(Vector((f * 0.6, 4.0, 0))), 0, noise.noise(Vector((f * 0.55, 5.0, 0))))) * 0.04
    ship.keyframe_insert("rotation_euler", frame=f); ship.keyframe_insert("location", frame=f)
# ---------------- haze around the ship: thin, streaming, carved into shafts by the moving lights
hz = bmesh.new(); bmesh.ops.create_cone(hz, cap_ends=True, segments=48, radius1=24.0, radius2=24.0, depth=260.0)
hme = bpy.data.meshes.new("TN_Haze"); hz.to_mesh(hme); hz.free()
hm, nt, N, L = mat("M_TunHaze")
out = N.new("ShaderNodeOutputMaterial"); pv = N.new("ShaderNodeVolumePrincipled"); L(pv.outputs[0], out.inputs["Volume"])
tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'; nz.inputs["Scale"].default_value = 0.06; nz.inputs["Detail"].default_value = 4.0
L(tc.outputs["Generated"], nz.inputs["Vector"])
tvh = N.new("ShaderNodeValue"); tvh.name = "TN_HazeT"; L(tvh.outputs[0], nz.inputs["W"])
dr = N.new("ShaderNodeMapRange"); L(nz.outputs["Fac"], dr.inputs["Value"]); dr.inputs["From Min"].default_value = 0.4; dr.inputs["From Max"].default_value = 0.75
dr.inputs["To Min"].default_value = 0.0; dr.inputs["To Max"].default_value = 0.005; L(dr.outputs[0], pv.inputs["Density"])
pv.inputs["Color"].default_value = (0.85, 0.9, 1.0, 1); pv.inputs["Anisotropy"].default_value = 0.55
for f, t_ in ((F0 - HD, 0.0), (F1 + HD, DUR * 3.0)):
    tvh.outputs[0].default_value = t_; tvh.outputs[0].keyframe_insert("default_value", frame=f)
hme.materials.append(hm)
haze = new("TN_Haze", hme, rig); haze.rotation_euler = (math.pi / 2, 0, 0); haze.location = (0, 60.0, 0)
# ---------------- moving light sources (the tunnel's bright structures sweeping by): few, strong, coloured
LCOL = ((1.0, 0.78, 0.45), (0.45, 0.75, 1.0), (1.0, 0.92, 0.8), (0.55, 0.95, 1.0), (1.0, 0.55, 0.75))
rr = random.Random(5)
for k, col in enumerate(LCOL):
    ld = bpy.data.lights.new(f"TN_Sweep{k}", 'SPOT'); ld.color = col; ld.spot_size = math.radians(70); ld.spot_blend = 0.8
    ld.shadow_soft_size = 1.5; ld.use_shadow = True
    lo = new(f"TN_Sweep{k}", ld, rig); lo.rotation_mode = 'QUATERNION'
    ph = rr.random(); ang0 = rr.uniform(0, 2 * math.pi); per = rr.uniform(26, 44)
    for f in range(F0 - HD, F1 + HD + 1, 2):
        t = ((f - F0) / per + ph) % 1.0; ang = ang0 + 0.4 * math.sin((f - F0) / 50.0 + k)
        pos = Vector((math.cos(ang) * 16.0, 70.0 - 150.0 * t, math.sin(ang) * 16.0))
        lo.location = pos; lo.rotation_quaternion = (Vector((0, 0, 0)) - pos).to_track_quat('-Z', 'Y')
        ld.energy = 0.0 if t > 0.98 or t < 0.02 else 6.0e4 * math.sin(math.pi * t) ** 3
        lo.keyframe_insert("location", frame=f); lo.keyframe_insert("rotation_quaternion", frame=f); ld.keyframe_insert("energy", frame=f)
# ---------------- dust: static in the tunnel at every distance from the path (the ship tears through it)
dm = bpy.data.meshes.new("TN_DustPts"); bm = bmesh.new(); rd = random.Random(11)
y0, y1 = V * 0.0 - 50, V * DUR + 300
for i in range(26000):
    y = rd.uniform(y0, y1); r = 2.5 + 22.0 * rd.random() ** 1.6; a = rd.uniform(0, 2 * math.pi)
    bm.verts.new(axis(y) + Vector((r * math.cos(a), 0, r * math.sin(a))))
bm.to_mesh(dm); bm.free()
dust = new("TN_Dust", dm)
mote = bpy.data.objects.get("TN_Mote")
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.03); mm = bpy.data.meshes.new("TN_Mote"); bm.to_mesh(mm); bm.free()
md, nt, N, L = mat("M_TunMote")
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); bs.inputs["Base Color"].default_value = (0.9, 0.9, 0.9, 1)
oi = N.new("ShaderNodeObjectInfo"); mr = N.new("ShaderNodeMapRange"); L(oi.outputs["Random"], mr.inputs["Value"])
mr.inputs["To Min"].default_value = 0.2; mr.inputs["To Max"].default_value = 3.0
bs.inputs["Emission Color"].default_value = (0.8, 0.88, 1.0, 1); L(mr.outputs[0], bs.inputs["Emission Strength"]); L(bs.outputs[0], out.inputs[0])
mm.materials.append(md)
mote = new("TN_Mote", mm); mote.location = (0, 0, -10000)
gn = dust.modifiers.new("inst", 'NODES'); ng = bpy.data.node_groups.get("TN_DustGN") or bpy.data.node_groups.new("TN_DustGN", 'GeometryNodeTree')
ng.nodes.clear()
if not ng.interface.items_tree:
    ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput"); m2p = ng.nodes.new("GeometryNodeMeshToPoints")
oinfo = ng.nodes.new("GeometryNodeObjectInfo"); oinfo.inputs[0].default_value = mote
iop = ng.nodes.new("GeometryNodeInstanceOnPoints"); rv = ng.nodes.new("FunctionNodeRandomValue"); rv.data_type = 'FLOAT'
rv.inputs["Min"].default_value = 0.3; rv.inputs["Max"].default_value = 2.2
ng.links.new(gi.outputs[0], m2p.inputs["Mesh"]); ng.links.new(m2p.outputs[0], iop.inputs["Points"]); ng.links.new(oinfo.outputs["Geometry"], iop.inputs["Instance"])
ng.links.new(rv.outputs["Value"], iop.inputs["Scale"]); ng.links.new(iop.outputs[0], go.inputs[0])
gn.node_group = ng
# ---------------- engines: hot gradient discs + faint plumes (no flat white circles)
burn = bpy.data.materials["M_ShipBurn"]; nt = burn.node_tree; N, L = nt.nodes, nt.links.new
for n in [n for n in N if n.name.startswith("BRN_")]: N.remove(n)
em = N["Emission"]; eg = N["EngineGlow"]
tc = N.new("ShaderNodeTexCoord"); tc.name = "BRN_tc"; sp = N.new("ShaderNodeSeparateXYZ"); sp.name = "BRN_sp"; L(tc.outputs["Object"], sp.inputs[0])
r2 = N.new("ShaderNodeMath"); r2.name = "BRN_r2"; r2.operation = 'SQRT'
xx = N.new("ShaderNodeMath"); xx.name = "BRN_xx"; xx.operation = 'MULTIPLY'; L(sp.outputs["X"], xx.inputs[0]); L(sp.outputs["X"], xx.inputs[1])
zz = N.new("ShaderNodeMath"); zz.name = "BRN_zz"; zz.operation = 'MULTIPLY'; L(sp.outputs["Z"], zz.inputs[0]); L(sp.outputs["Z"], zz.inputs[1])
s2 = N.new("ShaderNodeMath"); s2.name = "BRN_s2"; s2.operation = 'ADD'; L(xx.outputs[0], s2.inputs[0]); L(zz.outputs[0], s2.inputs[1]); L(s2.outputs[0], r2.inputs[0])
fall = N.new("ShaderNodeMapRange"); fall.name = "BRN_fall"; L(r2.outputs[0], fall.inputs["Value"]); fall.inputs["From Min"].default_value = 0.0; fall.inputs["From Max"].default_value = 0.45
fall.inputs["To Min"].default_value = 1.0; fall.inputs["To Max"].default_value = 0.05; fall.interpolation_type = 'SMOOTHSTEP'
cr = N.new("ShaderNodeValToRGB"); cr.name = "BRN_col"; L(fall.outputs[0], cr.inputs[0]); el = cr.color_ramp.elements
el[0].position = 0.0; el[0].color = (0.05, 0.12, 0.6, 1); el[1].position = 1.0; el[1].color = (0.85, 0.93, 1.0, 1)
mu = N.new("ShaderNodeMath"); mu.name = "BRN_mul"; mu.operation = 'MULTIPLY'; L(fall.outputs[0], mu.inputs[0]); L(eg.outputs[0], mu.inputs[1])
L(cr.outputs[0], em.inputs["Color"]); L(mu.outputs[0], em.inputs["Strength"])
eg.outputs[0].default_value = 6.0
if nt.animation_data: nt.animation_data_clear()
# ---------------- cameras bolted to the hull (they shake with the ship) + an exterior chase in the haze
CAMS = {}
def cam(name, parent, loc, tgt, lens, fstop=None, focus_d=None):
    c = new(name, bpy.data.cameras.new(name), parent); d = c.data
    d.lens = lens; d.sensor_width = 36; d.clip_start = 0.05; d.clip_end = 6000.0
    d.dof.use_dof = fstop is not None
    if fstop: d.dof.aperture_fstop = fstop; d.dof.focus_distance = focus_d; d.dof.aperture_blades = 7
    c.location = loc; c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); CAMS[name] = c
    return c
# ship space: +Y forward, cockpit pod at y 3.2..5.2, top deck z ~1.85, nacelles at x +-2.95
cam("CAM_9a1", ship, (0.55, 3.7, 2.62), (0.0, 12.0, -1.6), 20, 8.0, 3.5)          # roof cam: over the windshield brow into the tunnel
cam("CAM_9a2", ship, (-3.3, 1.2, 1.35), (-1.2, -9.0, 0.2), 21, 5.6, 5.0)           # port nacelle cam, looking aft along the hull
cam("CAM_9b", ship, (2.75, 7.6, 1.05), (1.5, -2.5, 0.75), 28, 2.8, 4.0)            # impacts on the starboard flank
cam("CAM_9b2", ship, (2.9, 9.9, 2.7), (0.0, 4.3, 1.5), 40, 4.0, 6.5)               # the windshield, three-quarter from outside
# exterior: a chase that falls back slowly in the haze (not bolted)
c3 = new("CAM_9a3", bpy.data.cameras.new("CAM_9a3"), rig); d = c3.data; d.lens = 32; d.sensor_width = 36; d.clip_start = 0.1; d.clip_end = 6000
d.dof.use_dof = True; d.dof.aperture_fstop = 4.0; d.dof.focus_object = ship
c3.rotation_mode = 'XYZ'
for f in range(F0 - HD, F1 + HD + 1, 2):
    t = (f - (F0 - HD)) / (F1 - F0 + 2 * HD)
    base = Vector((-7.0 + 4.0 * t, -24.0 - 10.0 * t, 4.0 + 2.0 * t))
    sh = Vector((noise.noise(Vector((f * 0.5, 7.0, 0))), 0, noise.noise(Vector((f * 0.5, 8.0, 0))))) * 0.15
    c3.location = base + sh; c3.rotation_euler = (Vector((0.6, 8.0, 0.4)) - c3.location).to_track_quat('-Z', 'Y').to_euler()
    c3.keyframe_insert("location", frame=f); c3.keyframe_insert("rotation_euler", frame=f)
CAMS["CAM_9a3"] = c3
sc.camera = c3
for m_ in list(sc.timeline_markers): sc.timeline_markers.remove(m_)
cg = sc.compositing_node_group
if cg:
    for n in cg.nodes:
        if n.bl_idname == 'CompositorNodeGlare' and n.inputs["Type"].default_value == 'Streaks':
            n.inputs["Strength"].default_value = 0.0                      # no streak here: it is added in the film finish
print("tunnel v2: length", round(LEN), "cams", list(CAMS))
