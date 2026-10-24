"""Act 3 F4, second part: Grandpa at home receives the photo of the first flower. A real close-up from the Dust scene
of the WORK COPY (in memory only; without it inserts.py falls back to a stand-in made from his sad Act 1 close-up):
the storm light behind him, his face lit from below by the receiver screen (a dark photo with the glowing lotus, its
tiny reflection in his eyes); he reads, blinks, the smile comes (mouth 'smile' + squinting lids), then he lifts his
eyes and head to the sky, where the child is. 106 frames (4.4 s) at Dust frames 1000-1105 (after Act 1's range: the
launch light, smoke and rocket are switched off).
env OUT (default work/bay/full/F4_face), PCT, TAA, FRAMES (test list of output frame numbers)."""
import bpy, math, os, json, random
from mathutils import Vector, Matrix
R_ = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["Dust"]; bpy.context.window.scene = sc
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
for m in list(sc.timeline_markers):
    m.camera = None
OUT = os.environ.get("OUT", f"{R_}/work/bay/full/F4_face"); os.makedirs(OUT, exist_ok=True)
sc.render.resolution_percentage = int(os.environ.get("PCT", "100"))
if os.environ.get("TAA"):
    sc.eevee.taa_render_samples = int(os.environ["TAA"])
F0, N = 1000, 106; F1 = F0 + N - 1
TESTF = [int(x) for x in os.environ["FRAMES"].split(",")] if os.environ.get("FRAMES") else None


def fc_of(idb):
    ad = idb.animation_data; out = []
    if ad and ad.action:
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
    return out


def force(o, vis):
    for fc in fc_of(o):
        if fc.data_path.startswith("hide"):
            fc.mute = True
    o.hide_render = not vis; o.hide_viewport = not vis


# ---- the launch is long over: no rocket, flame light, smoke or launch volumes; no Naiwa; the cane is set aside
fl = bpy.data.objects.get("LA_FlameLight")
if fl:
    fl.data.animation_data_clear(); fl.data.energy = 0.0
for o in bpy.data.collections["LAUNCH"].all_objects:
    if not o.name.startswith(("LA_Leg", "LA_Rung", "LA_X", "LA_Pad", "LA_Tower", "LA_Arm")):
        force(o, False)
for n in ("LA_Smoke", "LA_SimDomain", "Grandpa_Stick", "DU_MotesGN"):
    if bpy.data.objects.get(n):
        force(bpy.data.objects[n], False)
for cn in ("NAIWA", "GLOBE", "BROLL_A1", "BROLL_A1_V2", "BROLL_A1_SIM"):
    c = bpy.data.collections.get(cn)
    if c:
        for o in c.all_objects:
            force(o, False)
for o in bpy.data.objects:
    if o.name.startswith("DU_Plate_"):
        force(o, False)
pod = bpy.data.objects.get("DU_HeroLotus_PodDrop")
if pod:
    force(pod, False)

for o in bpy.data.collections["GRANDPA"].all_objects:                   # (hidden 961-4029 in the main file: Acts 2-3)
    if o.name != "Grandpa_Stick":
        force(o, True)
for o in bpy.data.collections["EYES"].all_objects:
    if o.name.startswith("Grandpa"):
        force(o, True)

# ---- Grandpa: standing where he saw the child off, the receiver in both hands at his chest
gp = Actor("Grandpa_Rig", "Grandpa_Mouth"); gp.clear_range(F0 - 5, F1 + 5)
GPOS = Vector((-0.40, 14.2, 0.0)); YAW = 10.0
gp.place(F0, GPOS, YAW); sc.frame_set(F0); gp.upd()
DEV = gp.cw((0.0, -0.24, 0.50))                                        # the receiver, tilted up toward his face
eyes0 = gp.eyes_mid()
dev_n = (eyes0 - DEV).normalized()
for f in (F0, F1):
    gp.hand("L", f, gp.cw((0.105, -0.22, 0.50)), gp.cd((-0.35, -0.6, 0.35)), gp.cd((-1.0, 0.0, 0.15)), curl=30)
    gp.hand("R", f, gp.cw((-0.105, -0.22, 0.50)), gp.cd((0.35, -0.6, 0.35)), gp.cd((1.0, 0.0, 0.15)), curl=30)
dev = bpy.data.objects.get("F4_Receiver")
if dev is None:
    import bmesh
    me = bpy.data.meshes.new("F4_Receiver"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    dev = bpy.data.objects.new("F4_Receiver", me); bpy.data.collections["DUST_ENV"].objects.link(dev)
    dm = bpy.data.materials.new("F4_ReceiverBody"); dm.diffuse_color = (0.08, 0.08, 0.09, 1)
    dm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.05, 0.05, 0.055, 1)
    dm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.45; me.materials.append(dm)
dev.scale = (0.17, 0.11, 0.012)
dev.matrix_world = Matrix.Translation(DEV) @ dev_n.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((0.17, 0.11, 0.012, 1.0))
scr = bpy.data.objects.get("F4_Screen")                               # the screen: the photo of the glowing flower
if scr is None:
    me = bpy.data.meshes.new("F4_Screen")
    me.from_pydata([(-0.5, -0.5, 0), (0.5, -0.5, 0), (0.5, 0.5, 0), (-0.5, 0.5, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for j, co in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[j].uv = co
    scr = bpy.data.objects.new("F4_Screen", me); bpy.data.collections["DUST_ENV"].objects.link(scr)
    sm = bpy.data.materials.new("F4_ScreenM"); nt = sm.node_tree; nt.nodes.clear()
    ti = nt.nodes.new("ShaderNodeTexImage")
    _ui = sorted(__import__("glob").glob(f"{R_}/work/bay/anim/F1/f*.png"))
    ti.image = bpy.data.images.load(_ui[-1] if _ui else f"{R_}/tex/a12/18_dried_lotus_pod_empty.png")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 3.0
    nt.links.new(ti.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
    me.materials.append(sm)
scr.matrix_world = Matrix.Translation(DEV + dev_n * 0.0065) @ dev_n.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((0.155, 0.095, 1.0, 1.0))
sl = bpy.data.objects.get("F4_ScreenLight")
if sl is None:
    sl = bpy.data.objects.new("F4_ScreenLight", bpy.data.lights.new("F4_ScreenLight", 'AREA')); bpy.data.collections["DUST_ENV"].objects.link(sl)
sl.data.shape = 'RECTANGLE'; sl.data.size = 0.155; sl.data.size_y = 0.095; sl.data.color = (0.74, 0.84, 1.0)
sl.data.energy = float(os.environ.get("F4_SCREEN_W", "14")); sl.data.use_shadow = True
sl.matrix_world = Matrix.Translation(DEV + dev_n * 0.012) @ (-dev_n).to_track_quat('Z', 'Y').to_matrix().to_4x4()

# ---- the performance
SKY = gp.cw((0.0, -2.5, 3.2))                                          # up and out, over the storm: where the child went
gp.lids(F0, 0.42); gp.look(F0, DEV); gp.face(F0, DEV, share=0.6, spine_x=6, xmax=10)
gp.shape("smile", 0.0, F0); gp.shape("frown", 0.25, F0)
gp.blink(F0 + 16, rest=0.42)
gp.look(F0 + 34, DEV + gp.cd((0.03, 0, 0.01)))                       # reads across the photo
gp.shape("frown", 0.0, F0 + 40); gp.shape("smile", 0.0, F0 + 38)
gp.shape("smile", 0.8, F0 + 58); gp.lids(F0 + 38, 0.42); gp.lids(F0 + 58, 0.5)      # the smile comes, the eyes crinkle
gp.shape("smile", 1.0, F0 + 74)
gp.glance(F0 + 72, SKY, dur=4); gp.face(F0 + 86, SKY, share=0.55, spine_x=8, xmax=12)
gp.lids(F0 + 74, 0.40); gp.lids(F0 + 86, 0.36)
gp.blink(F0 + 95, rest=0.36)
gp.face(F1, SKY, share=0.58, spine_x=8, xmax=12)

# ---- camera: in front of his face, a little below (the screen's side), 70 mm; the storm light behind him
sc.frame_set(F0 + 50); gp.upd(); eyes = gp.eyes_mid()
cam = bpy.data.objects.get("CAM_F4_face") or bpy.data.objects.new("CAM_F4_face", bpy.data.cameras.new("CAM_F4_face"))
if cam.name not in sc.collection.objects:
    sc.collection.objects.link(cam)
cam.data.lens = float(os.environ.get("F4_LENS", "70")); cam.data.clip_start = 0.02; cam.data.clip_end = 2000
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
foc = bpy.data.objects.get("FOC_F4") or bpy.data.objects.new("FOC_F4", None)
if foc.name not in sc.collection.objects:
    sc.collection.objects.link(foc)
foc.location = eyes; cam.data.dof.focus_object = foc
C0 = eyes + gp.cd((0.0, -1.0, 0.0)) * float(os.environ.get('F4_DIST', '1.4')) + Vector((0, 0, -0.13))
for f, push in ((F0, 0.0), (F0 + 60, 0.02), (F0 + 88, 0.04), (F1, 0.05)):      # holds on him, tilts up as he looks up
    sc.frame_set(f); gp.upd(); tgt = gp.eyes_mid() + Vector((0, 0, -0.08))
    c = C0 + (tgt - C0).normalized() * push
    cam.location = c; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (tgt - c).to_track_quat('-Z', 'Y')
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
    if f == F0 + 60:
        foc.location = gp.eyes_mid()
sc.camera = cam
rig = bpy.data.objects.get("EYE_RIG_Dust")                            # the catchlight rig rides with this camera
if rig:
    for fc in fc_of(rig):
        fc.mute = True
    for c_ in rig.constraints:
        c_.influence = 0.0
    k = rig.constraints.new('COPY_TRANSFORMS'); k.target = cam

# ---- the storm plate behind him, re-aimed for this view (cams_act1.py rule)
pl = bpy.data.objects["DU_Plate_19_CAM_A1_face"]; force(pl, True)
pl.data.materials[0] = bpy.data.materials["DU_PlateM"] if pl.data.materials else None
img = next(n for n in bpy.data.materials["DU_PlateM"].node_tree.nodes if n.type == "TEX_IMAGE").image
sc.frame_set(F0 + 50); bpy.context.view_layer.update()
cpos = cam.matrix_world.translation.copy(); fwd = cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
hd = Vector((fwd.x, fwd.y, 0)).normalized(); ASPECT, DIST, HOR = img.size[0] / img.size[1], 900.0, 0.47
top = math.asin(max(-1.0, min(1.0, fwd.z))) + cam.data.angle_y / 2
w_ = 2 * DIST * math.tan(cam.data.angle_x / 2) * 2.0; h_ = max(w_ / ASPECT, DIST * math.tan(max(0.0, top)) / HOR * 1.08); w_ = h_ * ASPECT
pl.location = cpos + hd * DIST + Vector((0, 0, -(0.5 - HOR) * h_)); pl.rotation_euler = (math.pi / 2, 0, math.atan2(hd.y, hd.x) - math.pi / 2)
pl.scale = (w_, h_, 1)
print("F4: camera", tuple(round(x, 2) for x in C0), "looking", tuple(round(x, 2) for x in hd), flush=True)

for i in range(N):
    if TESTF and (i + 1) not in TESTF:
        continue
    p = f"{OUT}/f{i + 1:04d}.png"
    if os.path.exists(p) and not TESTF:
        continue
    sc.frame_set(F0 + i); sc.render.filepath = p; bpy.ops.render.render(write_still=True, scene=sc.name)
    print("F4 frame", i + 1, flush=True)
print("F4 FACE DONE", flush=True)
