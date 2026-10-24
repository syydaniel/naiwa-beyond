"""Build Naiwa in Blender from the SDF grids: mesh, quad remesh, colour attributes, eyes, mouth, materials."""
import bpy, json, time, math
import numpy as np
import openvdb as vdb
from mathutils import Vector

D = "~/naiwa_model_work"
import os
QF_SEED = int(open(f"{D}/qf_seed.txt").read()) if os.path.exists(f"{D}/qf_seed.txt") else 0
TARGET_FACES = 30000
t0 = time.time()
M = json.load(open(f"{D}/sdf_meta.json"))
VOX, LO = M["vox"], np.array(M["lo"])
LK = M["look"]
MM = 0.001


def log(*a):
    print(f"[{time.time() - t0:6.1f}s]", *a)


def lin(hexstr):
    c = np.array([int(hexstr[i:i + 2], 16) for i in (0, 2, 4)]) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return (*c.tolist(), 1.0)


COL = dict(yellow=lin("FED033"), beige=lin("EACB8B"), olive=lin("6B5E2E"),
           iris=lin("7CC264"), pupil=lin("1F2B1F"), mouth=lin("6B6B6B"))
M0 = json.load(open(f"{D}/sdf_meta.json"))
for _k, _v in M0["look"].get("palette", {}).items():
    COL[_k] = lin(_v)

# ------------------------------------------------------------------ cleanup
sc = bpy.context.scene
for ob in list(bpy.data.objects):
    if ob.name.startswith("Naiwa"):
        bpy.data.objects.remove(ob, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.volumes, bpy.data.curves, bpy.data.materials):
    for blk in list(coll):
        if blk.users == 0:
            coll.remove(blk)
col = bpy.data.collections.get("Naiwa") or bpy.data.collections.new("Naiwa")
if col.name not in sc.collection.children:
    sc.collection.children.link(col)
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = 1.0
sc.unit_settings.length_unit = 'MILLIMETERS'


def link(ob):
    col.objects.link(ob)
    return ob


def activate(ob):
    bpy.context.view_layer.update()
    for o in list(bpy.context.view_layer.objects):
        if o is not None and o.select_get():
            o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)


# ------------------------------------------------------------------ SDF -> mesh
S = np.load(f"{D}/sdf.npy")
dens = (np.clip(-S / VOX, -4.0, 4.0) + 4.0).astype(np.float32)
grid = vdb.FloatGrid(0.0)
grid.copyFromArray(dens)
del dens
grid.name = "density"
v = VOX * MM
grid.transform = vdb.createLinearTransform([[v, 0, 0, 0], [0, v, 0, 0], [0, 0, v, 0],
                                            [LO[0] * MM, LO[1] * MM, LO[2] * MM, 1]])
VDB = f"{D}/naiwa_sdf_{int(time.time())}.vdb"
vdb.write(VDB, grids=[grid])
vol = bpy.data.volumes.new("NaiwaSDF")
vol.filepath = VDB
vob = link(bpy.data.objects.new("NaiwaSDF", vol))
body = link(bpy.data.objects.new("Naiwa_Body", bpy.data.meshes.new("Naiwa_Body")))
mod = body.modifiers.new("VolToMesh", 'VOLUME_TO_MESH')
mod.object, mod.grid_name, mod.resolution_mode = vob, "density", 'GRID'
mod.threshold, mod.adaptivity = 4.0, 0.0
activate(body)
bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.data.objects.remove(vob, do_unlink=True)
bpy.data.volumes.remove(vol)
log("raw mesh", len(body.data.polygons))

# QuadriFlow rejects edges shorter than 1e-4 units: merge near-coincident verts, then work at 1000x
from mathutils import Matrix
import bmesh
_bm = bmesh.new(); _bm.from_mesh(body.data)
bmesh.ops.remove_doubles(_bm, verts=_bm.verts, dist=2e-6)
bmesh.ops.dissolve_degenerate(_bm, dist=2e-6, edges=_bm.edges)
_bm.to_mesh(body.data); _bm.free()
body.data.transform(Matrix.Scale(1000.0, 4))
r = bpy.ops.object.quadriflow_remesh(use_mesh_symmetry=True, use_preserve_sharp=False,
                                     use_preserve_boundary=False, preserve_attributes=False,
                                     smooth_normals=False, mode='FACES', target_faces=TARGET_FACES, seed=QF_SEED)
me = body.data
me.transform(Matrix.Scale(0.001, 4))
log("quadriflow", r, len(me.vertices), "verts", len(me.polygons), "faces")
me.shade_smooth()

# ------------------------------------------------------------------ colour attributes
nv = len(me.vertices)
co = np.empty(nv * 3, np.float32)
me.vertices.foreach_get("co", co)
p = co.reshape(-1, 3).astype(np.float64) / MM  # mm


def sample(G, pts):
    f = (pts - LO) / VOX
    i0 = np.clip(np.floor(f).astype(int), 0, np.array(G.shape) - 2)
    t = np.clip(f - i0, 0, 1)
    out = np.zeros(len(pts))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = ((t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1])
                     * (t[:, 2] if dz else 1 - t[:, 2]))
                out += w * G[i0[:, 0] + dx, i0[:, 1] + dy, i0[:, 2] + dz].astype(np.float64)
    return out


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


dT = sample(np.load(f"{D}/part_torso.npy"), p)
dA = sample(np.load(f"{D}/part_limb.npy"), p)
dL = sample(np.load(f"{D}/part_legs.npy"), p)
tau = 1.0
E = np.exp(-np.stack([dT, dA, dL]) / tau + np.min(np.stack([dT, dA, dL]), 0) / tau)
wT, wA, wL = E / E.sum(0)

# hands: olive past the wrist plane, soft 4.5 mm gradient (sheet: limb transition)
oA = np.zeros(nv)
for arm in M["arms"]:
    W, dW = np.array(arm["W"]), np.array(arm["dW"])
    same = np.sign(p[:, 0]) == np.sign(W[0])
    oA = np.where(same, smoothstep(-3.0, 1.5, (p - W) @ dW), oA)
oA *= wA
# feet: olive below the ankle
oL = smoothstep(20.0, 15.5, p[:, 2]) * wL
olive = np.maximum(oA, oL)

# belly patch: egg-shaped, measured around the torso axis (wraps round the belly like the sheet)
pz = np.array(M["prof"]["z"]); pym = np.array(M["prof"]["ym"])
ym = np.interp(p[:, 2], pz, pym)
phi = np.degrees(np.arctan2(np.abs(p[:, 0]), -(p[:, 1] - ym)))
bl = LK["belly"]
cz, az = bl["cz"], bl["az"]
u = (p[:, 2] - cz) / az
phi0 = (bl["phi_bot"] - (bl["phi_bot"] - bl["phi_top"]) * np.clip(u, 0, 1)) * (1 + bl["asym"] * np.sign(p[:, 0]))
e = (phi / phi0) ** 2 + u ** 2
e = e + bl["wobble"] * np.sin(3.0 * np.arctan2(u, phi / phi0) + 0.7)   # organic, not a perfect disc
belly = wT * smoothstep(1.07, 0.93, e)

for name, val in (("olive", olive), ("belly", belly), ("dT", dT), ("dA", dA), ("dL", dL)):
    a = me.attributes.get(name) or me.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set("value", val.astype(np.float32))
log("attributes: olive>0.5", int((olive > 0.5).sum()), "belly>0.5", int((belly > 0.5).sum()))

# ------------------------------------------------------------------ materials
def principled(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); bs.location = (300, 0)
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bs


skin, nt, bs = principled("Naiwa_Skin")
aB = nt.nodes.new("ShaderNodeAttribute"); aB.attribute_name = "belly"; aB.location = (-700, 150)
aO = nt.nodes.new("ShaderNodeAttribute"); aO.attribute_name = "olive"; aO.location = (-700, -150)
m1 = nt.nodes.new("ShaderNodeMix"); m1.data_type = 'RGBA'; m1.location = (-400, 150)
m1.inputs[6].default_value = COL["yellow"]; m1.inputs[7].default_value = COL["beige"]
nt.links.new(aB.outputs["Fac"], m1.inputs[0])
m2 = nt.nodes.new("ShaderNodeMix"); m2.data_type = 'RGBA'; m2.location = (-150, 100)
nt.links.new(m1.outputs[2], m2.inputs[6]); m2.inputs[7].default_value = COL["olive"]
nt.links.new(aO.outputs["Fac"], m2.inputs[0])
nt.links.new(m2.outputs[2], bs.inputs["Base Color"])
def region_value(base, d_belly, d_olive, y):
    """base + d_belly*belly + d_olive*olive"""
    a = nt.nodes.new("ShaderNodeMath"); a.operation = 'MULTIPLY_ADD'; a.location = (-400, y)
    nt.links.new(aB.outputs["Fac"], a.inputs[0]); a.inputs[1].default_value = d_belly; a.inputs[2].default_value = base
    b = nt.nodes.new("ShaderNodeMath"); b.operation = 'MULTIPLY_ADD'; b.location = (-150, y)
    nt.links.new(aO.outputs["Fac"], b.inputs[0]); b.inputs[1].default_value = d_olive
    nt.links.new(a.outputs[0], b.inputs[2])
    return b.outputs[0]


nt.links.new(region_value(M0["look"].get("rough", 0.55), 0.0, -0.05, -150), bs.inputs["Roughness"])
nt.links.new(region_value(0.15, 0.05, -0.05, -350), bs.inputs["Subsurface Weight"])
bs.inputs["Metallic"].default_value = 0.0
# soft rubber skin: matte base per sheet + soft translucent SSS, velvety sheen, thin satin coat
bs.inputs["Specular IOR Level"].default_value = LK["skin"]["spec"]
bs.inputs["Subsurface Radius"].default_value = (1.0, 0.5, 0.2)
bs.inputs["Subsurface Scale"].default_value = 0.004
bs.inputs["Sheen Weight"].default_value = 0.08
bs.inputs["Sheen Roughness"].default_value = 0.45
bs.inputs["Coat Weight"].default_value = LK["skin"]["coat"]
bs.inputs["Coat Roughness"].default_value = 0.35
body.data.materials.clear(); body.data.materials.append(skin)

eye_m, nt, bs = principled("Naiwa_Eye")
tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-900, 0)
nrm = nt.nodes.new("ShaderNodeVectorMath"); nrm.operation = 'NORMALIZE'; nrm.location = (-700, 0)
sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-520, 0)
ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (-330, 0)
nt.links.new(tc.outputs["Object"], nrm.inputs[0]); nt.links.new(nrm.outputs[0], sep.inputs[0])
nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
cr = ramp.color_ramp
cr.interpolation = 'LINEAR'
stops = [(pos, lin(hx)) for pos, hx in LK["eye_stops"]]
cr.elements[0].position, cr.elements[0].color = stops[0]
cr.elements[1].position, cr.elements[1].color = stops[-1]
for pos, c in stops[1:-1]:
    el = cr.elements.new(pos); el.color = c
nt.links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
bs.inputs["Roughness"].default_value = 0.2
bs.inputs["Coat Weight"].default_value = 1.0
bs.inputs["Coat Roughness"].default_value = 0.03

mouth_m, nt, bs = principled("Naiwa_Mouth")
bs.inputs["Base Color"].default_value = COL["mouth"]
bs.inputs["Roughness"].default_value = 0.8

# ------------------------------------------------------------------ eyes
eg = M["eye"]
for side, suf in ((1, "L"), (-1, "R")):
    Ec = np.array(eg["E"]); g = np.array(eg["g"])
    if side < 0:
        Ec[0] *= -1; g[0] *= -1
    bm_me = bpy.data.meshes.new(f"Naiwa_Eye.{suf}")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=eg["R"] * MM)
    bm.to_mesh(bm_me); bm.free()
    bm_me.shade_smooth()
    eye = link(bpy.data.objects.new(f"Naiwa_Eye.{suf}", bm_me))
    eye.location = Vector(Ec * MM)
    eye.rotation_mode = 'QUATERNION'
    eye.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(g))
    bm_me.materials.append(eye_m)

# ------------------------------------------------------------------ mouth: 18 mm lens slit + shape keys
MO = LK["mouth"]
ZM, HALF = MO["ZM"], MO["HALF"]
ys = np.arange(-70.0, -10.0, 0.02)


def mouth_pts(lift=0.0, rc=MO["rc"], xscale=1.0, sink=MO["sink"]):
    out = []
    for x0 in np.linspace(-HALF, HALF, 31):
        t = abs(x0) / HALF
        x = x0 * xscale
        z = ZM - MO["droop"] * t * t + lift * t * t
        vals = sample(S, np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], 1))
        y0 = ys[np.argmax(vals < 0)]
        out.append((x, y0 + sink, z, rc * (1.0 - 0.72 * t * t)))
    return out


def curve_mesh(name, pts):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 1.0 * MM
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, (x, y, z, r) in enumerate(pts):
        sp.points[i].co = (x * MM, y * MM, z * MM, 1.0)
        sp.points[i].radius = r
    ob = link(bpy.data.objects.new(name, cu))
    activate(ob)
    bpy.ops.object.convert(target='MESH')
    return bpy.data.objects[name]


mouth = curve_mesh("Naiwa_Mouth", mouth_pts())
mouth.data.materials.append(mouth_m)
mouth.data.shade_smooth()
mouth.shape_key_add(name="Basis")
_r = MO["rc"]
for key, kw in (("smile", dict(lift=MO["smile"])), ("frown", dict(lift=-3.2)),
                ("open", dict(rc=2.4 * _r, sink=0.9 * _r)), ("oh", dict(rc=2.1 * _r, xscale=0.42, sink=0.8 * _r, lift=1.8))):
    tmp = curve_mesh("tmp_mouth", mouth_pts(**kw))
    sk = mouth.shape_key_add(name=key)
    cv = np.empty(len(tmp.data.vertices) * 3); tmp.data.vertices.foreach_get("co", cv)
    sk.data.foreach_set("co", cv)
    tmpme = tmp.data
    bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.meshes.remove(tmpme)
for _k in mouth.data.shape_keys.key_blocks[1:]:
    _k.value = 0.0
log("mouth verts", len(mouth.data.vertices), "shape keys", [k.name for k in mouth.data.shape_keys.key_blocks])

# ------------------------------------------------------------------ eyelids (upper lid shells, open at rest)
import bmesh
from mathutils import Matrix
LID_OPEN = -80.0
for side, suf in ((1, "L"), (-1, "R")):
    Ec = np.array(eg["E"]); g = np.array(eg["g"])
    if side < 0:
        Ec[0] *= -1; g[0] *= -1
    gz = Vector(g).normalized()
    up = (Vector((0, 0, 1)) - gz * gz.z).normalized()
    xa = up.cross(gz).normalized()
    frame = Matrix((xa, up, gz)).transposed().to_4x4()
    frame.translation = Vector(Ec * MM)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=(eg["R"] + 0.3) * MM)
    # keep the upper hemisphere (local +Y), sphere poles are on local Z -> rotate so poles sit on Y
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -1e-6], context='VERTS')
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(LID_OPEN), 3, 'X'))
    lme = bpy.data.meshes.new(f"Naiwa_Lid.{suf}")
    bm.to_mesh(lme); bm.free()
    lme.shade_smooth()
    lid = link(bpy.data.objects.new(f"Naiwa_Lid.{suf}", lme))
    lid.matrix_world = frame
    sol = lid.modifiers.new("Solidify", 'SOLIDIFY'); sol.thickness = 0.25 * MM; sol.offset = -1
    lme.materials.append(skin)
del S

# ------------------------------------------------------------------ subdivision + parenting
sub = body.modifiers.new("Subdivision", 'SUBSURF')
sub.levels, sub.render_levels = 1, 2
for ob in col.objects:
    if ob is not body:
        ob.parent = body
        ob.matrix_parent_inverse = body.matrix_world.inverted()
dims = [round(d / MM, 1) for d in body.dimensions]
log("done. body dims mm", dims, "faces", len(body.data.polygons))
