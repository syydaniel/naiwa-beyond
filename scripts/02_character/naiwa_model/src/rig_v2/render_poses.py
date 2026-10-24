"""Background render of rig test poses.
blender -b file.blend -P render_poses.py -- OUTDIR POSE[,POSE...] [VIEWS] [RES]
POSE: default | abduct_<deg> | elbow_<deg> (arm horizontal, forearm flexed forward) | rest
VIEWS: comma list of front,side,q34,back (default front,side,q34)
"""
import bpy, sys, math, os
from mathutils import Vector, Matrix, Quaternion

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
POSES = argv[1].split(",")
VIEWS = argv[2].split(",") if len(argv) > 2 else ["front", "side", "q34"]
RES = int(argv[3]) if len(argv) > 3 else 900
WIRE = os.environ.get("WIRE") == "1"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
rig = bpy.data.objects["Naiwa_Rig"]
arm, pbs = rig.data, rig.pose.bones
SIDES = (("L", 1), ("R", -1))
has_ik_ctrl_design = "arm_mesh_rest_raise_deg" in rig.keys()

sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 64
sc.render.resolution_x = sc.render.resolution_y = RES
sc.render.resolution_percentage = 100
sc.render.film_transparent = False
cam_data = bpy.data.cameras.new("TestCam"); cam_data.type = 'ORTHO'; cam_data.ortho_scale = 0.25
cam = bpy.data.objects.new("TestCam", cam_data); sc.collection.objects.link(cam)
sc.camera = cam
lightrig = bpy.data.objects.get("LightRig")
for ob in bpy.data.objects:
    if ob.type == 'ARMATURE':
        ob.hide_render = True
CAMS = {"front": Vector((0, -1, 0)), "side": Vector((1, 0, 0)), "q34": Vector((0.7071, -0.7071, 0)),
        "back": Vector((0, 1, 0))}
TARGET = Vector((0, 0, 0.095))


def frontal_angle(v):
    return math.degrees(math.atan2(abs(v.x), -v.z))


def reset(ik):
    for pb in pbs:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    for s, _ in SIDES:
        rig[f"ik_arm.{s}"] = 1.0 if ik else 0.0
    bpy.context.view_layer.update()


def pose_arm(s, sg, theta, elbow=None):
    b = arm.bones[f"upper_arm.{s}"]
    th0 = frontal_angle(b.tail_local - b.head_local)
    R = Matrix.Rotation(math.radians(theta - th0), 4, Vector((0, -sg, 0)))
    pbs[b.name].matrix = Matrix.Translation(b.head_local) @ R @ Matrix.Translation(-b.head_local) @ b.matrix_local
    bpy.context.view_layer.update()
    if elbow is not None:
        ua = pbs[f"upper_arm.{s}"]
        u = (ua.tail - ua.head).normalized()
        ax = u.cross(Vector((0, -1, 0))).normalized()
        dnew = Quaternion(ax, math.radians(elbow)) @ u
        fa = pbs[f"forearm.{s}"]
        cur = fa.matrix.copy()
        q = (fa.tail - fa.head).normalized().rotation_difference(dnew)
        fa.matrix = Matrix.Translation(ua.tail) @ q.to_matrix().to_4x4() @ Matrix.Translation(-cur.translation) @ cur
        bpy.context.view_layer.update()


def apply_pose(name):
    if name == "default":
        reset(ik=True)
    elif name == "rest":
        reset(ik=False)
    elif name.startswith("abduct_"):
        reset(ik=False)
        for s, sg in SIDES:
            pose_arm(s, sg, float(name.split("_")[1]))
    elif name.startswith("elbow_"):
        reset(ik=False)
        for s, sg in SIDES:
            pose_arm(s, sg, 90, elbow=float(name.split("_")[1]))


if WIRE:
    body = bpy.data.objects["Naiwa_Body"]
    wm = body.modifiers.new("TestWire", 'WIREFRAME'); wm.thickness = 0.00018; wm.use_replace = False
    wm.material_offset = len(body.data.materials)
    mat = bpy.data.materials.new("TestWireMat"); mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Base Color"].default_value = (0.05, 0.05, 0.05, 1)
    body.data.materials.append(mat)
    sub = next(m for m in body.modifiers if m.type == 'SUBSURF')
    sub.levels = sub.render_levels = 0

for pose in POSES:
    apply_pose(pose)
    for v in VIEWS:
        d = CAMS[v]
        cam.location = TARGET + d * 1.2
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        if lightrig:
            lightrig.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
        sc.render.filepath = os.path.join(OUT, f"{pose}_{v}.png")
        bpy.ops.render.render(write_still=True)
print("rendered", POSES, VIEWS)
