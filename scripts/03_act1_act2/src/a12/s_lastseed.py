"""Act 1 'the last seed', a PRE script for src/a12/render_a1.py (in memory only, nothing is saved).
The audience sees where the seed comes from: the pod (close-up shot 08, under "莲子能睡一千年") is empty but for ONE real
seed set into the hole next to its centre (texture: tex_pod_empty.py; seeds painted into the GPT texture read as dark
holes). It rides in the pod; when Grandpa tips the pod over the globe the seed hangs in its hole, slips out and falls
out of the bottom of frame toward the globe (the globe is closed glass, so the entry itself stays off screen: the next
shot finds the seed inside). Shot 12 is framed on the pod's tipped face (Grandpa's fingers would hide the seed
otherwise): the seed in its hole, the slip, the fall, the empty pod.
env LS_U / LS_D / LS_LENS / LS_F / LS_AIM override the camera for tests."""
import bpy, math, os
from mathutils import Vector, Matrix, Euler
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
pod = bpy.data.objects["DU_HeroLotus_Pod"]; hs = bpy.data.objects["HERO_Seed"]; env = bpy.data.collections["DUST_ENV"]


def upd(f):
    sc.frame_set(f); bpy.context.view_layer.update()


def fcurves_of(idb):
    ad = idb.animation_data; out = []
    if ad and ad.action:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    return out


def constant_hide(o):
    for fc in fcurves_of(o):
        if fc.data_path.startswith("hide"):
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT'


# ---- 1. the pod is empty: a texture without the painted seeds (the dropped pod shares the material: it is empty too)
img = bpy.data.images.load(f"{R}/tex/a12/18_dried_lotus_pod_empty.png", check_existing=True)
for n in bpy.data.materials["DU_HeroPod"].node_tree.nodes:
    if n.type == 'TEX_IMAGE':
        n.image = img

# ---- 2. the last seed, in the hole next to the centre (texture px (480, 584) of 1024; u = x * 5.8824 + 0.5)
HOLE = Vector(((480 / 1024 - 0.5) / 5.8824, ((1 - 584 / 1024) - 0.5) / 5.8824, 0.0375))
S = 0.70                                         # 1.5 cm: fills one of this pod's holes
import bmesh                                    # a dry lotus seed: the hero seed's mesh with the little pointed apex
me = bpy.data.meshes.get("A1_SeedDryMesh")
if me is None:
    me = hs.data.copy(); me.name = "A1_SeedDryMesh"; bm = bmesh.new(); bm.from_mesh(me)
    zmax = max(v.co.z for v in bm.verts)
    for v in bm.verts:
        c = v.co.normalized().z
        if c > 0.92:
            v.co.z += 0.0009 * ((c - 0.92) / 0.08) ** 2          # a small blunt point at the top (a bigger one reads as a tooth)
    bm.to_mesh(me); bm.free()
hs.data = me
ps = bpy.data.objects.get("A1_PodSeed") or bpy.data.objects.new("A1_PodSeed", me)
if ps.name not in env.objects:
    env.objects.link(ps)
ps.animation_data_clear(); ps.parent = pod; ps.matrix_parent_inverse = Matrix.Identity(4)
upd(400); PW = pod.matrix_world.to_scale().x      # the pod's world scale (its local scale is bone-relative)
k = S / PW
ps.rotation_euler = Euler((math.radians(7), math.radians(-5), math.radians(30)))
ps.scale = (k, k, k * 1.25); ps.location = HOLE
upd(400)
nrm = (pod.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
face = pod.matrix_world @ Vector((0, 0, 0.0375))
top = max(((ps.matrix_world @ Vector(c)) - face).dot(nrm) for c in ps.bound_box)
SHOW = float(os.environ.get("LS_SHOW", "0.008"))   # half the seed stands out of the hole's mouth (a lower cap reads as a flat disc)
ps.location = HOLE - Vector((0, 0, (top - SHOW) / PW))
upd(400)
_w = [ps.matrix_world @ Vector(c) for c in ps.bound_box]
print("lastseed: seed %.1f mm across (world), stands %.1f mm out of the face" % (
    max((a - b).length for a in _w for b in _w) / math.sqrt(3) * 1000, max((w - face).dot(nrm) for w in _w) * 1000))
# a dry seed: dark brown-grey with a dull sheen, like the ones painted in the GPT pod (a pale one reads as a hole)
dry = bpy.data.materials.get("A1_SeedDry") or bpy.data.materials["GL_Seed"].copy()
dry.name = "A1_SeedDry"
if dry.node_tree.animation_data:
    dry.node_tree.animation_data_clear()
_b = dry.node_tree.nodes["Principled BSDF"]
_b.inputs["Base Color"].default_value = tuple(float(x) for x in os.environ.get("LS_COL", "0.15,0.11,0.075").split(",")) + (1.0,)
_b.inputs["Roughness"].default_value = float(os.environ.get("LS_ROUGH", "0.34"))
dry.node_tree.nodes["SeedGlow"].outputs[0].default_value = 0.0
for o_ in (ps, hs):
    o_.material_slots[0].link = 'OBJECT'; o_.material_slots[0].material = dry
FOC = bpy.data.objects.get("FOC_LastSeed") or bpy.data.objects.new("FOC_LastSeed", None)
if FOC.name not in env.objects:
    env.objects.link(FOC)
FOC.parent = pod; FOC.matrix_parent_inverse = Matrix.Identity(4); FOC.location = HOLE
FOC.constraints.clear()

# ---- 3. it hangs on after the pod is tipped (522) for a third of a second, slips out over 5 frames, then falls free
REL, SLIP = 529, 5
OUT_MM = 0.0175 - SHOW + 0.001                   # slips until it is clear of its hole (17 mm seed)
G_EFF = 9.81 * 0.65                              # a touch slower than free fall so the eye can follow it
upd(REL - 1)
M0 = ps.matrix_world.copy()
n0 = (pod.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
key = lambda o, f: (o.keyframe_insert("hide_render", frame=f), o.keyframe_insert("hide_viewport", frame=f))
ps.hide_render = ps.hide_viewport = False; key(ps, 1); key(ps, REL - 1)
r0 = ps.rotation_euler.copy()                    # it rocks in its hole as he lifts the pod (shot 08): the eye finds it
for f, a, b in ((398, 0, 0), (403, 6, -2), (407, -5, 2), (411, 3.5, -1), (415, -2, 0.5), (419, 0, 0)):
    ps.rotation_euler = (r0.x + math.radians(a), r0.y + math.radians(b), r0.z); ps.keyframe_insert("rotation_euler", frame=f)
ps.hide_render = ps.hide_viewport = True; key(ps, REL)
constant_hide(ps)
hs.animation_data_clear(); hs.parent = None; hs.rotation_mode = 'XYZ'
hs.hide_render = hs.hide_viewport = True; key(hs, 1); key(hs, REL - 1)
hs.hide_render = hs.hide_viewport = False; key(hs, REL)
GTOP = bpy.data.objects["GL_Shell"].matrix_world.translation.z + 0.045
loc0, rot0, scl0 = M0.to_translation(), M0.to_euler('XYZ'), M0.to_scale()
hs.scale = scl0; hs.keyframe_insert("scale", frame=REL)
end = REL
for f in range(REL, REL + 14):
    t = f - REL
    if t <= SLIP:                                # sliding out along the hole's axis, easing in
        u = t / SLIP; p = loc0 + n0 * (OUT_MM * u * u)
    else:                                        # free: keeps the slip's drift, gravity takes it
        tt = (t - SLIP) / 24.0
        p = loc0 + n0 * OUT_MM + n0 * (OUT_MM * 2 / SLIP * 24.0) * tt * 0.5 + Vector((0, 0, -0.5 * G_EFF * tt * tt))
    hs.location = p; hs.rotation_euler = (rot0.x + 0.06 * max(0, t - 1), rot0.y - 0.04 * max(0, t - 1), rot0.z)
    hs.keyframe_insert("location", frame=f); hs.keyframe_insert("rotation_euler", frame=f)
    end = f
    if p.z < GTOP + 0.004:                       # reaches the globe (closed glass): it is inside from here on
        break
hs.hide_render = hs.hide_viewport = True; key(hs, end + 1)
constant_hide(hs)
for fc in fcurves_of(hs):
    if fc.data_path in ("location", "rotation_euler"):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
gs = bpy.data.objects["GL_Seed"]                  # the seed in the globe appears as the falling one reaches it
for fc in fcurves_of(gs):
    if fc.data_path in ("hide_render", "hide_viewport"):
        for kp in fc.keyframe_points:
            if 520 <= kp.co[0] <= 540 and kp.co[1] < 0.5:
                kp.co[0] = end + 1; kp.handle_left[0] = kp.handle_right[0] = end + 1
cl = FOC.constraints.new('COPY_LOCATION'); cl.target = hs          # the focus follows the seed once it leaves
cl.influence = 0.0; cl.keyframe_insert("influence", frame=REL - 1); cl.influence = 1.0; cl.keyframe_insert("influence", frame=REL)
cl.influence = 1.0; cl.keyframe_insert("influence", frame=end); cl.influence = 0.0; cl.keyframe_insert("influence", frame=end + 2)
print("lastseed: slips %d-%d, falls to the globe top by %d, globe seed from %d" % (REL, REL + SLIP, end, end + 1))

# ---- 4. shot 12 framing: the pod's tipped face, the seed in its hole; the fall leaves frame at the bottom
cam = bpy.data.objects["CAM_A1_seed"]
cam.constraints.clear(); cam.animation_data_clear()
upd(REL - 1)
P = pod.matrix_world @ HOLE
U = Vector([float(x) for x in os.environ.get("LS_U", "0.302,-0.876,-0.381").split(",")]).normalized()
D = float(os.environ.get("LS_D", "0.30")); LENS = float(os.environ.get("LS_LENS", "85"))
AIM = Vector([float(x) for x in os.environ.get("LS_AIM", "0,0,-0.008").split(",")])
cam.data.lens = LENS; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = float(os.environ.get("LS_F", "5.6"))
cam.data.dof.focus_object = FOC; cam.data.clip_start = 0.01
for f, d in ((521, D), (545, D - 0.012)):                                     # a slow 1 cm push through the shot
    c = P + U * d; q = (P + AIM - c).to_track_quat('-Z', 'Y')
    cam.location = c; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
for fc in fcurves_of(cam):
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'
print("lastseed: CAM_A1_seed at", tuple(round(x, 3) for x in (P + U * D)), "lens", LENS)

# ---- 5. light bounced up from the sunlit ground onto the pod's underside (shot 12 only; the face points down)
bl = bpy.data.objects.get("A1_GroundBounce")
if bl is None:
    bl = bpy.data.objects.new("A1_GroundBounce", bpy.data.lights.new("A1_GroundBounce", 'AREA')); env.objects.link(bl)
bl.data.shape = 'DISK'; bl.data.size = 0.25; bl.data.color = (1.0, 0.78, 0.55); bl.data.use_shadow = True
upd(REL - 1)
bl.location = pod.matrix_world @ HOLE + Vector((0.05, -0.08, -0.22)); bl.rotation_mode = 'QUATERNION'
bl.rotation_quaternion = ((pod.matrix_world @ HOLE) - bl.location).to_track_quat('-Z', 'Y')
E = float(os.environ.get("LS_BOUNCE", "0.35"))
for f, e in ((1, 0.0), (520, 0.0), (521, E), (545, E), (546, 0.0)):
    bl.data.energy = e; bl.data.keyframe_insert("energy", frame=f)
for fc in fcurves_of(bl.data):
    for kp in fc.keyframe_points:
        kp.interpolation = 'CONSTANT'

# ---- 6. shot 08: the camera keeps its angle (down onto the pod from the front: clear of both bodies) but comes twice as
# close, riding with the pod as he lifts it and pushing slowly toward the last seed (a true POV would sit inside his head)
if os.environ.get("LS_POD", "1") == "1":
    c8 = bpy.data.objects["CAM_A1_pod"]
    OLD = {}
    for f in (395, 403, 411, 420):
        upd(f); OLD[f] = (c8.matrix_world.translation.copy(), pod.matrix_world @ HOLE)
    c8.constraints.clear(); c8.animation_data_clear()
    D8a = float(os.environ.get("LS_D8", "0.30")); D8b = D8a * 0.88
    c8.data.lens = float(os.environ.get("LS_LENS8", "60")); c8.data.dof.use_dof = True
    c8.data.dof.aperture_fstop = 5.6; c8.data.dof.focus_object = FOC; c8.data.clip_start = 0.01
    for f, (co, Ps) in OLD.items():
        U8 = (co - Ps).normalized(); d = D8a + (D8b - D8a) * (f - 395) / 25.0
        c = Ps + U8 * d; c8.location = c; c8.rotation_mode = 'QUATERNION'
        c8.rotation_quaternion = (Ps - c).to_track_quat('-Z', 'Y')
        c8.keyframe_insert("location", frame=f); c8.keyframe_insert("rotation_quaternion", frame=f)
    print("lastseed: CAM_A1_pod lens", c8.data.lens, "d", D8a, "->", round(D8b, 3))

# ---- 7. shot 08 is tight on the pod: EEVEE's screen-space bounce does not see the sunlit ground and the yellow
# bodies, so the face goes dull. A soft warm fill from the front-left-low (where that bounce comes from), 395-420 only.
fl = bpy.data.objects.get("A1_PodFill")
if fl is None:
    fl = bpy.data.objects.new("A1_PodFill", bpy.data.lights.new("A1_PodFill", 'AREA')); env.objects.link(fl)
fl.data.shape = 'DISK'; fl.data.size = 0.45; fl.data.color = (1.0, 0.80, 0.58); fl.data.use_shadow = True
upd(405)
Pf = pod.matrix_world @ HOLE
fl.location = Pf + Vector([float(x) for x in os.environ.get("LS_FILLDIR", "-0.35,-0.55,0.25").split(",")]).normalized() * 0.55
fl.rotation_mode = 'QUATERNION'; fl.rotation_quaternion = (Pf - fl.location).to_track_quat('-Z', 'Y')
EF = float(os.environ.get("LS_FILL", "3.0"))
for f, e in ((1, 0.0), (394, 0.0), (395, EF), (420, EF), (421, 0.0)):
    fl.data.energy = e; fl.data.keyframe_insert("energy", frame=f)
for fc in fcurves_of(fl.data):
    for kp in fc.keyframe_points:
        kp.interpolation = 'CONSTANT'
