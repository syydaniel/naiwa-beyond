"""Dried lotus pods: one pod mesh (DU_PodM2, origin at the neck): a thin neck flaring into an inverted cone, a lipped
rim, a slightly domed face with 17 seed cavities in two rings round a centre one (real geometry), fine vertical wrinkles
on the sides (shader); dried colours (face grey-brown, cavities and seeds dark, sides brown-black). Every pod (not the
hero pod) gets this mesh, is put on the tip of its own stalk (name match, else the nearest tip), aligned with the
stalk's tip tangent (so the heads droop with the stems), and parented to it, so the heads follow when broll_v2 scales
and leans the stalks or act1_declip moves them. Re-runnable."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
rnd = random.Random(77)
# ---------------- the pod mesh
def build_pod():
    bm = bmesh.new(); SEG = 40
    prof = [(0.000, 0.011), (0.006, 0.018), (0.016, 0.027), (0.032, 0.037), (0.050, 0.043), (0.066, 0.047), (0.075, 0.048), (0.079, 0.0465)]  # (z, r) neck -> rim: a full, convex inverted cone
    rings = []
    for z, r in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / SEG), r * math.sin(2 * math.pi * i / SEG), z)) for i in range(SEG)])
    for a, b in zip(rings, rings[1:]):
        for i in range(SEG): bm.faces.new((a[i], a[(i + 1) % SEG], b[(i + 1) % SEG], b[i]))
    bm.faces.new(list(reversed(rings[0])))
    # the face: concentric rings of verts (domed), then the cavities punched as inset + push-down
    face_r = [0.047, 0.040, 0.032, 0.024, 0.016, 0.008]
    prev = rings[-1]; fr = []
    for k, r in enumerate(face_r[1:], 1):
        z = 0.079 + 0.0045 * (1 - (r / 0.047) ** 2)
        ring = [bm.verts.new((r * math.cos(2 * math.pi * i / SEG), r * math.sin(2 * math.pi * i / SEG), z)) for i in range(SEG)]
        for i in range(SEG): bm.faces.new((prev[i], prev[(i + 1) % SEG], ring[(i + 1) % SEG], ring[i]))
        prev = ring
    c = bm.verts.new((0, 0, 0.0835))
    for i in range(SEG): bm.faces.new((prev[i], prev[(i + 1) % SEG], c))
    bm.normal_update()
    holes = [(0.0, 0.0)] + [(0.017, 2 * math.pi * i / 6 + 0.3) for i in range(6)] + [(0.033, 2 * math.pi * i / 10) for i in range(10)]
    for (rr, aa) in holes:
        hc = Vector((rr * math.cos(aa), rr * math.sin(aa)))
        sel = [f for f in bm.faces if f.normal.z > 0.6 and (Vector(f.calc_center_median().xy) - hc).length < 0.0058]
        if not sel: continue
        res = bmesh.ops.inset_region(bm, faces=sel, thickness=0.0012, depth=0.0)
        for f in sel:
            for v in f.verts: v.co.z -= 0.0065
    me = bpy.data.meshes.new("DU_PodM2"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return me
old_m = bpy.data.meshes.get("DU_PodM2")
if old_m: old_m.name = "DU_PodM2_old"
pod_me = build_pod()
# ---------------- the dried-pod material: face lighter, cavities dark (by height), sides with fine vertical wrinkles
m = bpy.data.materials.get("DU_DeadPod2") or bpy.data.materials.new("DU_DeadPod2"); m.use_nodes = True
nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
geo = N.new("ShaderNodeNewGeometry")
nrm = N.new("ShaderNodeVectorTransform"); nrm.vector_type = 'NORMAL'; nrm.convert_from = 'WORLD'; nrm.convert_to = 'OBJECT'; L(geo.outputs["Normal"], nrm.inputs[0])
nz = N.new("ShaderNodeSeparateXYZ"); L(nrm.outputs[0], nz.inputs[0])
top = N.new("ShaderNodeMapRange"); L(nz.outputs["Z"], top.inputs["Value"]); top.inputs["From Min"].default_value = 0.45; top.inputs["From Max"].default_value = 0.8
cav = N.new("ShaderNodeMapRange"); L(sp.outputs["Z"], cav.inputs["Value"]); cav.inputs["From Min"].default_value = 0.0745; cav.inputs["From Max"].default_value = 0.0785
wav = N.new("ShaderNodeTexWave"); wav.wave_type = 'BANDS'; wav.bands_direction = 'X'; wav.inputs["Scale"].default_value = 3.0
wav.inputs["Distortion"].default_value = 6.0; wav.inputs["Detail"].default_value = 3.0
gx = N.new("ShaderNodeMath"); gx.operation = 'ARCTAN2'; L(sp.outputs["Y"], gx.inputs[0]); L(sp.outputs["X"], gx.inputs[1])
cw = N.new("ShaderNodeCombineXYZ"); L(gx.outputs[0], cw.inputs[0]); L(sp.outputs["Z"], cw.inputs[1]); L(cw.outputs[0], wav.inputs["Vector"])
nzz = N.new("ShaderNodeTexNoise"); nzz.inputs["Scale"].default_value = 60.0; nzz.inputs["Detail"].default_value = 6.0; L(tc.outputs["Object"], nzz.inputs["Vector"])
side_c = N.new("ShaderNodeMix"); side_c.data_type = 'RGBA'; L(nzz.outputs["Fac"], side_c.inputs[0])
side_c.inputs[6].default_value = (0.045, 0.034, 0.024, 1); side_c.inputs[7].default_value = (0.13, 0.10, 0.068, 1)
face_c = N.new("ShaderNodeMix"); face_c.data_type = 'RGBA'; L(cav.outputs["Result"], face_c.inputs[0])
face_c.inputs[6].default_value = (0.03, 0.024, 0.018, 1); face_c.inputs[7].default_value = (0.24, 0.20, 0.15, 1)       # cavity -> face
cm = N.new("ShaderNodeMix"); cm.data_type = 'RGBA'; L(top.outputs["Result"], cm.inputs[0]); L(side_c.outputs[2], cm.inputs[6]); L(face_c.outputs[2], cm.inputs[7])
L(cm.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.88
hb = N.new("ShaderNodeMath"); hb.operation = 'MULTIPLY_ADD'; L(wav.outputs["Fac"], hb.inputs[0]); hb.inputs[1].default_value = 0.6; L(nzz.outputs["Fac"], hb.inputs[2])
bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.0015; L(hb.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
if not pod_me.materials: pod_me.materials.append(m)
# ---------------- re-seat every pod on its stalk tip
stalks = {o.name: o for o in bpy.data.objects if o.name.startswith("DU_Lotus") and o.type == 'CURVE'}
def tip(st):
    sp_ = st.data.splines[0]
    if sp_.type == 'BEZIER':
        p = sp_.bezier_points[-1]; co = p.co; tan = (p.co - p.handle_left)
    else:
        pts = sp_.points; co = pts[-1].co.xyz; tan = co - pts[-2].co.xyz
    M = st.matrix_world
    return M @ co, (M.to_3x3() @ tan).normalized()
tips = {n: tip(s) for n, s in stalks.items()}
pods = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("DU_Lotus") and "_Pod" in o.name and "Hero" not in o.name]
used = set(); fixed = 0; far = 0
for pd in pods:
    base = pd.name.replace("_Pod", "")
    st = stalks.get(base)
    if st is None or st.name in used:
        here = pd.matrix_world.translation
        cand = sorted((n for n in stalks if n not in used), key=lambda n: (tips[n][0] - here).length)
        st = stalks[cand[0]] if cand else None
    if st is None: continue
    used.add(st.name)
    p, t = tips[st.name]
    if (p - pd.matrix_world.translation).length > 0.05: far += 1
    sc_ = pd.matrix_world.to_scale().x
    s = max(0.7, min(1.3, sc_ if 0.3 < sc_ < 3 else 1.0)) * rnd.uniform(0.9, 1.1)
    pd.data = pod_me
    pd.parent = None
    q = t.to_track_quat('Z', 'Y') @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, 'Z').to_quaternion()
    pd.matrix_world = Matrix.Translation(p - t * 0.004) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((s, s, s, 1.0))
    mw = pd.matrix_world.copy(); pd.parent = st; pd.matrix_parent_inverse = st.matrix_world.inverted(); pd.matrix_world = mw
    fixed += 1
om = bpy.data.meshes.get("DU_PodM2_old")
if om and om.users == 0: bpy.data.meshes.remove(om)
print("pods: re-seated", fixed, "of", len(pods), "; were off their stalk tips:", far)
