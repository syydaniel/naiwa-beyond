"""Act 1 'the last water', a PRE script for src/a12/render_a1.py (in memory only, nothing is saved).
Why they must go now: shot 04 (241-280) is a low look across the last puddle at their feet toward the storm wall:
the gust front reaches the puddle first, sand streams over it and buries the water from the far edge to the near one;
when the wall itself arrives in shot 05 there is nothing left. The edit, VO and music are timed to these cut points.
 - camera CAM_A1_hand (its plate 04 is the storm plate, re-aimed for this view like cams_act1.py does)
 - DU_PuddleWater gets a keyed sand front (noise fingers, a dark wet band at the front, damp rippled sand behind)
 - two ground-hugging sand-sheet layers (streaks along the wind, backlit, density rising with the gust; only with
   LP_SHEET=1) + grains + a low veil of sand haze
env LP_CAM="x,y,z", LP_AIM="x,y,z", LP_LENS override the camera for tests."""
import bpy, math, os
from mathutils import Vector
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
F0, F1 = 241, 280
env = bpy.data.collections["DUST_ENV"]
vec = lambda k, d: Vector([float(x) for x in os.environ.get(k, d).split(",")])


def fcurves_of(idb):
    ad = idb.animation_data; out = []
    if ad and ad.action:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    return out


def linear(idb):
    for fc in fcurves_of(idb):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'


# ---- 1. camera: low between their feet, across the puddle, toward the storm
cam = bpy.data.objects["CAM_A1_hand"]
cam.constraints.clear(); cam.animation_data_clear()
C0 = vec("LP_CAM", "0.0,13.75,0.12"); AIM = vec("LP_AIM", "0.12,14.90,0.02")
cam.data.lens = float(os.environ.get("LP_LENS", "24"))
cam.data.clip_start = float(os.environ.get("LP_CLIP0", "0.06")); cam.data.clip_end = float(os.environ.get("LP_CLIP1", "1500"))   # depth precision for the screen-traced mirror
foc = bpy.data.objects.get("FOC_LastPuddle") or bpy.data.objects.new("FOC_LastPuddle", None)
if foc.name not in env.objects:
    env.objects.link(foc)
foc.location = (0.15, 14.50, 0.02)
cam.data.dof.use_dof = True; cam.data.dof.focus_object = foc; cam.data.dof.aperture_fstop = 2.8
for f, c in ((F0, C0), (F1, C0 + Vector((0.0, 0.05, -0.006)))):             # a slow creep toward the water
    cam.location = c; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (AIM - c).to_track_quat('-Z', 'Y')
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
linear(cam)

# ---- 2. the storm plate re-aimed for this view (same rule as cams_act1.py: 900 m, 2x the view, horizon-locked)
pl = bpy.data.objects["DU_Plate_04_CAM_A1_hand"]
img = next(n for n in pl.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE").image
ASPECT, DIST, HOR = img.size[0] / img.size[1], 900.0, 0.47
sc.frame_set((F0 + F1) // 2); bpy.context.view_layer.update()
cpos = cam.matrix_world.translation.copy(); fwd = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
hd = Vector((fwd.x, fwd.y, 0)).normalized()
top = math.asin(max(-1.0, min(1.0, fwd.z))) + cam.data.angle_y / 2
w_ = 2 * DIST * math.tan(cam.data.angle_x / 2) * 2.0; h_ = w_ / ASPECT
h_ = max(h_, DIST * math.tan(max(0.0, top)) / HOR * 1.08); w_ = h_ * ASPECT
pl.location = cpos + hd * DIST + Vector((0, 0, -(0.5 - HOR) * h_))
pl.rotation_euler = (math.pi / 2, 0, math.atan2(hd.y, hd.x) - math.pi / 2); pl.scale = (w_, h_, 1)

# ---- 3. the puddle is buried: a sand front sweeps it from the far edge (storm side) to the near edge
m = bpy.data.materials["DU_PuddleWater"]; nt = m.node_tree; N, L = nt.nodes, nt.links.new
bs = N["Principled BSDF"]; tc = N["Texture Coordinate"]


def node(t, **kw):
    n = N.new(t)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def math_(op, a, b=None, c=None):
    n = node("ShaderNodeMath", operation=op)
    for i, x in enumerate((a, b, c)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            L(x, n.inputs[i])
    return n.outputs[0]


sep = node("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sep.inputs[0])
nz = node("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 5.0; nz.inputs["Detail"].default_value = 4.0
L(tc.outputs["Generated"], nz.inputs["Vector"])
s = math_('ADD', math_('SUBTRACT', 1.0, sep.outputs["Y"]), math_('MULTIPLY_ADD', nz.outputs["Fac"], 0.34, -0.17))   # front coordinate with fingers
# (this mesh's generated y runs from the far, storm side = 0 to the near side = 1: flipped so the far side goes first)
front = node("ShaderNodeValue"); front.name = front.label = "PUDDLE_FRONT"
for f, v in ((1, 1.30), (F0 + 3, 1.30), (F0 + 31, -0.30), (F1, -0.30)):
    front.outputs[0].default_value = v; front.outputs[0].keyframe_insert("default_value", frame=f)
fo = front.outputs[0]
cov = node("ShaderNodeMapRange", interpolation_type='SMOOTHSTEP')                 # 1 = buried
L(s, cov.inputs["Value"]); L(math_('SUBTRACT', fo, 0.035), cov.inputs["From Min"]); L(math_('ADD', fo, 0.035), cov.inputs["From Max"])
band = math_('SUBTRACT', 1.0, math_('MINIMUM', 1.0, math_('DIVIDE', math_('ABSOLUTE', math_('SUBTRACT', s, fo)), 0.07)))   # wet line at the front
damp = node("ShaderNodeMix", data_type='RGBA'); damp.inputs["A"].default_value = (0.30, 0.215, 0.135, 1); damp.inputs["B"].default_value = (0.13, 0.092, 0.06, 1)
L(band, damp.inputs["Factor"])
oc = bs.inputs["Base Color"].links[0].from_socket
col = node("ShaderNodeMix", data_type='RGBA'); L(cov.outputs[0], col.inputs["Factor"]); L(oc, col.inputs["A"]); L(damp.outputs["Result"], col.inputs["B"])
L(col.outputs["Result"], bs.inputs["Base Color"])
orr = bs.inputs["Roughness"].links[0].from_socket
rmix = node("ShaderNodeMix", data_type='FLOAT'); L(cov.outputs[0], rmix.inputs["Factor"]); L(orr, rmix.inputs["A"])
L(math_('MULTIPLY_ADD', band, -0.35, 0.88), rmix.inputs["B"]); L(rmix.outputs["Result"], bs.inputs["Roughness"])
N["Map Range.003"].inputs["To Max"].default_value = 0.025          # open water is a mirror here: it shows the storm until it is buried
pl.visible_glossy = True                                            # (the card is hidden from reflections in the other shots)
if os.environ.get("LP_PROBE") == "1":                               # (off by default: a planar probe here renders the world only)
    pr = bpy.data.objects.get("A1_PuddleMirror")
    if pr is None:
        pr = bpy.data.objects.new("A1_PuddleMirror", bpy.data.lightprobes.new("A1_PuddleMirror", 'PLANE')); env.objects.link(pr)
    pz = bpy.data.objects["DU_Puddle"]
    pr.location = pz.matrix_world.translation + Vector((0, 0, 0.0005)); pr.scale = (pz.dimensions.x * 0.55, pz.dimensions.y * 0.55, 1.0)
rto = sc.eevee.ray_tracing_options                                  # the mirror looks 900 m out to the storm card: screen
rto.screen_trace_thickness = float(os.environ.get("LP_THICK", "60")); rto.screen_trace_quality = 1.0   # trace must accept a far hit
wv = node("ShaderNodeTexWave", wave_type='BANDS', bands_direction='Y')            # ripples across the wind
wv.inputs["Scale"].default_value = 24.0; wv.inputs["Distortion"].default_value = 6.0; wv.inputs["Detail"].default_value = 2.0
L(tc.outputs["Generated"], wv.inputs["Vector"])
ob = bs.inputs["Normal"].links[0].from_socket
bp = node("ShaderNodeBump"); bp.inputs["Distance"].default_value = 0.002
L(math_('MULTIPLY', cov.outputs[0], 0.45), bp.inputs["Strength"]); L(wv.outputs["Fac"], bp.inputs["Height"]); L(ob, bp.inputs["Normal"])
L(bp.outputs["Normal"], bs.inputs["Normal"])

# ---- 4. sand sheets: two ground-hugging layers of streaks running with the wind (toward the camera), backlit
tval = None


def sand_sheet(name, z, speed, seed, amax, sx, sy):
    o = bpy.data.objects.get(name)
    if o is None:
        me = bpy.data.meshes.new(name)
        me.from_pydata([(-1.7, -2.2, 0), (1.7, -2.2, 0), (1.7, 2.6, 0), (-1.7, 2.6, 0)], [], [(0, 1, 2, 3)])
        o = bpy.data.objects.new(name, me); env.objects.link(o)
    o.location = (0.15, 15.0, z); o.visible_shadow = False
    mt = bpy.data.materials.new(name + "_M"); mt.surface_render_method = 'DITHERED'
    t2 = mt.node_tree; t2.nodes.clear(); NN, LL = t2.nodes, t2.links.new
    co = NN.new("ShaderNodeTexCoord"); sp = NN.new("ShaderNodeSeparateXYZ"); LL(co.outputs["Object"], sp.inputs[0])
    tv = NN.new("ShaderNodeValue"); tv.name = "T"
    for f, v in ((F0, 0.0), (F1 + 1, (F1 + 1 - F0) / 24.0)):
        tv.outputs[0].default_value = v; tv.outputs[0].keyframe_insert("default_value", frame=f)
    for fc in fcurves_of(t2):
        fc.extrapolation = 'LINEAR'
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'

    def mth(op, a, b=None):
        n = NN.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else LL(x, n.inputs[i]))
        return n.outputs[0]
    yy = mth('ADD', sp.outputs["Y"], mth('MULTIPLY', tv.outputs[0], speed))         # pattern runs toward -y
    cx = NN.new("ShaderNodeCombineXYZ"); LL(mth('MULTIPLY', sp.outputs["X"], sx), cx.inputs["X"]); LL(mth('MULTIPLY', yy, sy), cx.inputs["Y"])
    cx.inputs["Z"].default_value = seed
    nz2 = NN.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 1.0; nz2.inputs["Detail"].default_value = 5.0
    nz2.inputs["Roughness"].default_value = 0.62; LL(cx.outputs[0], nz2.inputs["Vector"])
    gust = NN.new("ShaderNodeValue"); gust.name = "GUST"                           # the gust thickens through the shot
    for f, v in ((F0, 0.50), (F0 + 14, 0.42), (F1, 0.36)):
        gust.outputs[0].default_value = v; gust.outputs[0].keyframe_insert("default_value", frame=f)
    mr = NN.new("ShaderNodeMapRange"); LL(nz2.outputs["Fac"], mr.inputs["Value"]); LL(gust.outputs[0], mr.inputs["From Min"])
    LL(mth('ADD', gust.outputs[0], 0.2), mr.inputs["From Max"])
    edge = NN.new("ShaderNodeMapRange"); LL(mth('ABSOLUTE', sp.outputs["X"]), edge.inputs["Value"])  # fades at the sides
    edge.inputs["From Min"].default_value = 1.1; edge.inputs["From Max"].default_value = 1.7; edge.inputs["To Min"].default_value = 1.0; edge.inputs["To Max"].default_value = 0.0
    a = mth('MULTIPLY', mth('MULTIPLY', mr.outputs[0], edge.outputs[0]), amax)
    df = NN.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (0.60, 0.44, 0.28, 1)
    tl = NN.new("ShaderNodeBsdfTranslucent"); tl.inputs["Color"].default_value = (0.85, 0.62, 0.38, 1)
    mx = NN.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.45; LL(df.outputs[0], mx.inputs[1]); LL(tl.outputs[0], mx.inputs[2])
    tr = NN.new("ShaderNodeBsdfTransparent"); mx2 = NN.new("ShaderNodeMixShader")
    LL(a, mx2.inputs[0]); LL(tr.outputs[0], mx2.inputs[1]); LL(mx.outputs[0], mx2.inputs[2])
    LL(mx2.outputs[0], NN.new("ShaderNodeOutputMaterial").inputs["Surface"])
    o.data.materials.clear(); o.data.materials.append(mt)
    o.hide_render = True; o.keyframe_insert("hide_render", frame=1); o.keyframe_insert("hide_render", frame=F1 + 1)
    o.hide_render = False; o.keyframe_insert("hide_render", frame=F0)
    for fc in fcurves_of(o):
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
    return o


if os.environ.get("LP_SHEET") == "1":            # (seen from 12 cm the sheets read as raked lines: off)
    sand_sheet("A1_SandSheet0", 0.013, 1.9, 0.0, 0.78, 30.0, 1.6)
    sand_sheet("A1_SandSheet1", 0.032, 2.6, 7.3, 0.38, 16.0, 0.9)

# ---- 5. grains: a few thousand hopping along the ground toward the camera (saltation), motion-blurred
gr = bpy.data.objects.get("A1_SandGrains")
if gr is None:
    gr = bpy.data.objects.new("A1_SandGrains", bpy.data.meshes.new("A1_SandGrainsCarrier")); env.objects.link(gr)
ng = bpy.data.node_groups.new("A1_GN_SandGrains", 'GeometryNodeTree')
ng.interface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
G, LG = ng.nodes, ng.links.new; gout = G.new("NodeGroupOutput"); G.new("NodeGroupInput")


def gm(op, a, b=None):
    n = G.new("ShaderNodeMath"); n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else LG(x, n.inputs[i]))
    return n.outputs[0]


pts = G.new("GeometryNodePoints"); pts.inputs["Count"].default_value = 9000
idx = G.new("GeometryNodeInputIndex"); tm = G.new("GeometryNodeInputSceneTime")
rv = G.new("FunctionNodeRandomValue"); rv.data_type = 'FLOAT_VECTOR'; LG(idx.outputs[0], rv.inputs["ID"]); rv.inputs["Seed"].default_value = 11
rs = G.new("ShaderNodeSeparateXYZ"); LG(rv.outputs[0], rs.inputs[0])
tsec = gm('SUBTRACT', tm.outputs["Seconds"], F0 / 24.0)
spd = gm('ADD', 1.4, gm('MULTIPLY', rs.outputs["Z"], 2.2))
yw = G.new("ShaderNodeMath"); yw.operation = 'WRAP'
LG(gm('SUBTRACT', gm('MULTIPLY', rs.outputs["Y"], 3.4), gm('MULTIPLY', tsec, spd)), yw.inputs[0]); yw.inputs[1].default_value = 3.4; yw.inputs[2].default_value = 0.0
hop = gm('MULTIPLY', gm('ABSOLUTE', gm('SINE', gm('ADD', gm('MULTIPLY', tsec, gm('ADD', 9.0, gm('MULTIPLY', rs.outputs["X"], 7.0))), gm('MULTIPLY', rs.outputs["Z"], 6.28)))),
         gm('ADD', 0.006, gm('MULTIPLY', rs.outputs["X"], 0.03)))
pos = G.new("ShaderNodeCombineXYZ")
LG(gm('ADD', -1.1, gm('MULTIPLY', rs.outputs["X"], 2.5)), pos.inputs["X"]); LG(gm('ADD', 13.45, yw.outputs[0]), pos.inputs["Y"]); LG(gm('ADD', 0.012, hop), pos.inputs["Z"])
sp_ = G.new("GeometryNodeSetPosition"); LG(pts.outputs[0], sp_.inputs["Geometry"]); LG(pos.outputs[0], sp_.inputs["Position"])
ico = G.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 0.0019; ico.inputs["Subdivisions"].default_value = 1
iop = G.new("GeometryNodeInstanceOnPoints"); LG(sp_.outputs[0], iop.inputs["Points"]); LG(ico.outputs["Mesh"], iop.inputs["Instance"])
smat = G.new("GeometryNodeSetMaterial"); LG(iop.outputs[0], smat.inputs["Geometry"])
gmat = bpy.data.materials.new("A1_SandGrainM"); gmat.diffuse_color = (0.5, 0.36, 0.22, 1)
gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.5, 0.36, 0.22, 1)
gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.55   # quartz: backlit grains glint
gmat.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.4
smat.inputs["Material"].default_value = gmat
LG(smat.outputs[0], gout.inputs[0])
gr.modifiers.clear(); gr.modifiers.new("grains", 'NODES').node_group = ng; gr.visible_shadow = False
gr.hide_render = True; gr.keyframe_insert("hide_render", frame=1); gr.keyframe_insert("hide_render", frame=F1 + 1)
gr.hide_render = False; gr.keyframe_insert("hide_render", frame=F0)
for fc in fcurves_of(gr):
    for kp in fc.keyframe_points:
        kp.interpolation = 'CONSTANT'
# ---- 6. the gust itself: a low drifting veil of sand haze (volume) streaming toward the camera, thickening
vb = bpy.data.objects.get("A1_SandHaze")
if vb is None:
    import bmesh
    me = bpy.data.meshes.new("A1_SandHaze"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    vb = bpy.data.objects.new("A1_SandHaze", me); env.objects.link(vb)
vb.location = (0.1, 15.4, 0.10); vb.scale = (3.4, 4.6, 0.20); vb.visible_shadow = False
vm = bpy.data.materials.new("A1_SandHazeM"); vt = vm.node_tree; vt.nodes.clear(); VN, VL = vt.nodes, vt.links.new
vco = VN.new("ShaderNodeTexCoord"); vsp = VN.new("ShaderNodeSeparateXYZ"); VL(vco.outputs["Object"], vsp.inputs[0])
vtv = VN.new("ShaderNodeValue")
for f, v in ((F0, 0.0), (F1 + 1, (F1 + 1 - F0) / 24.0)):
    vtv.outputs[0].default_value = v; vtv.outputs[0].keyframe_insert("default_value", frame=f)


def vm_(op, a, b=None):
    n = VN.new("ShaderNodeMath"); n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else VL(x, n.inputs[i]))
    return n.outputs[0]


vcx = VN.new("ShaderNodeCombineXYZ")                                   # object space: x across, y along the wind (2.3 m/s)
VL(vm_('MULTIPLY', vsp.outputs["X"], 9.0), vcx.inputs["X"]); VL(vm_('MULTIPLY', vm_('ADD', vsp.outputs["Y"], vm_('MULTIPLY', vtv.outputs[0], 0.5)), 2.2), vcx.inputs["Y"])
VL(vm_('MULTIPLY', vsp.outputs["Z"], 3.0), vcx.inputs["Z"])
vnz = VN.new("ShaderNodeTexNoise"); vnz.inputs["Scale"].default_value = 1.6; vnz.inputs["Detail"].default_value = 6.0; vnz.inputs["Roughness"].default_value = 0.6
VL(vcx.outputs[0], vnz.inputs["Vector"])
vgust = VN.new("ShaderNodeValue")
for f, v in ((F0, 0.72), (F0 + 12, 0.64), (F0 + 26, 0.54), (F1, 0.48)):
    vgust.outputs[0].default_value = v; vgust.outputs[0].keyframe_insert("default_value", frame=f)
vmr = VN.new("ShaderNodeMapRange"); VL(vnz.outputs["Fac"], vmr.inputs["Value"]); VL(vgust.outputs[0], vmr.inputs["From Min"])
VL(vm_('ADD', vgust.outputs[0], 0.22), vmr.inputs["From Max"])
vfall = VN.new("ShaderNodeMapRange"); VL(vsp.outputs["Z"], vfall.inputs["Value"])         # densest at the ground
vfall.inputs["From Min"].default_value = -0.5; vfall.inputs["From Max"].default_value = 0.5; vfall.inputs["To Min"].default_value = 1.0; vfall.inputs["To Max"].default_value = 0.0
pv = VN.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0.78, 0.58, 0.38, 1); pv.inputs["Anisotropy"].default_value = 0.55
VL(vm_('MULTIPLY', vm_('MULTIPLY', vmr.outputs[0], vfall.outputs[0]), float(os.environ.get("LP_HAZE", "7.0"))), pv.inputs["Density"])
VL(pv.outputs[0], VN.new("ShaderNodeOutputMaterial").inputs["Volume"])
vb.data.materials.clear(); vb.data.materials.append(vm)
vb.hide_render = True; vb.keyframe_insert("hide_render", frame=1); vb.keyframe_insert("hide_render", frame=F1 + 1)
vb.hide_render = False; vb.keyframe_insert("hide_render", frame=F0)
for idb in (vb, vt):
    for fc in fcurves_of(idb):
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT' if fc.data_path.startswith("hide") else 'LINEAR'
print("lastpuddle: camera", tuple(round(x, 3) for x in C0), "lens", cam.data.lens, "| plate", tuple(round(x) for x in pl.location),
      "| front 1.3 -> -0.3 over", F0 + 3, "-", F0 + 31)
