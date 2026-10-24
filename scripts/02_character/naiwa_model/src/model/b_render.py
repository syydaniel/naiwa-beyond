"""Studio rig (lights, floor, ortho turnaround cameras) + render helper."""
import bpy, math, os
from mathutils import Vector

OUT = globals().get("OUT", "~/naiwa_model_work/renders")
RES = globals().get("RES", (840, 800))
SAMPLES = globals().get("SAMPLES", 32)
VIEWS = globals().get("VIEWS", ["front", "left", "back", "right", "q34", "hero"])
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene

rig = bpy.data.collections.get("Studio") or bpy.data.collections.new("Studio")
if rig.name not in sc.collection.children:
    sc.collection.children.link(rig)


def get_obj(name, data_fn):
    ob = bpy.data.objects.get(name)
    if ob is None:
        ob = bpy.data.objects.new(name, data_fn())
        rig.objects.link(ob)
    return ob


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


# ---- world + colour management
w = sc.world or bpy.data.worlds.new("World")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.93, 0.93, 0.93, 1)
bg.inputs["Strength"].default_value = 0.35
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure = -0.7
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = SAMPLES
try:
    sc.eevee.use_raytracing = True
    sc.eevee.use_shadows = True
except Exception:
    pass

# ---- floor
floor = get_obj("Studio_Floor", lambda: bpy.data.meshes.new("Studio_Floor"))
if len(floor.data.vertices) == 0:
    s = 1.5
    floor.data.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
fm = bpy.data.materials.get("Studio_Floor") or bpy.data.materials.new("Studio_Floor")
fm.use_nodes = True
fb = fm.node_tree.nodes.get("Principled BSDF")
fb.inputs["Base Color"].default_value = (0.85, 0.85, 0.85, 1)
fb.inputs["Roughness"].default_value = 0.9
if not floor.data.materials:
    floor.data.materials.append(fm)


# ---- lights (metres; character is 0.18 m tall, centre ~0.09)
lightrig = bpy.data.objects.get("LightRig")
if lightrig is None:
    lightrig = bpy.data.objects.new("LightRig", None)
    rig.objects.link(lightrig)


def area(name, loc, power, size, color=(1, 1, 1)):
    ob = get_obj(name, lambda: bpy.data.lights.new(name, 'AREA'))
    ob.parent = lightrig
    ob.data.shape = 'DISK'
    ob.data.size = size
    ob.data.energy = power
    ob.data.color = color
    ob.location = loc
    look_at(ob, (0, 0, 0.09))
    return ob


area("Key", (-0.45, -0.55, 0.55), 9.0, 0.45)
area("Fill", (0.55, -0.45, 0.25), 3.5, 0.6, (0.97, 0.98, 1.0))
area("Rim", (0.15, 0.6, 0.45), 6.0, 0.35)
area("Top", (0.0, 0.0, 0.7), 2.5, 0.5)

# ---- cameras
CAMS = {
    "front": ((0, -1.2, 0.09), True),
    "left": ((1.2, 0, 0.09), True),       # sees character's left side, faces screen-left (sheet "LEFT VIEW")
    "back": ((0, 1.2, 0.09), True),
    "right": ((-1.2, 0, 0.09), True),
    "q34": ((0.85, -0.85, 0.09), True),
    "top": ((0, 0, 1.2), True),
    "hero": ((0.30, -0.46, 0.15), False),
    "head": ((0.0, -0.6, 0.155), False),
    "headside": ((0.6, -0.05, 0.155), False),
}


def camera(view):
    loc, ortho = CAMS[view]
    ob = get_obj(f"Cam_{view}", lambda: bpy.data.cameras.new(f"Cam_{view}"))
    ob.location = loc
    cam = ob.data
    cam.clip_start, cam.clip_end = 0.01, 10
    if ortho:
        cam.type = 'ORTHO'
        cam.ortho_scale = 0.205
        if view == "top":
            ob.rotation_euler = (0, 0, 0)
            cam.ortho_scale = 0.16
        else:
            look_at(ob, (loc[0] * 0 , 0, 0.09) if False else (0, 0, 0.09))
            ob.location.z = 0.09
            look_at(ob, (0, 0, 0.09))
    else:
        cam.type = 'PERSP'
        cam.sensor_fit = 'VERTICAL'
        if view.startswith("head"):
            cam.lens = 200
            look_at(ob, (0, -0.02, 0.155))
        else:
            cam.lens = 70
            look_at(ob, (0, -0.005, 0.088))
    return ob


def render(view, path=None):
    sc.camera = camera(view)
    # keep the key light front-left of whatever camera is rendering (even studio lighting per view)
    c = sc.camera.location
    lightrig.rotation_euler = (0, 0, math.atan2(c.x, -c.y) if view != "top" else 0.0)
    bpy.context.view_layer.update()
    sc.render.resolution_x, sc.render.resolution_y = RES if view != "top" else (RES[0], RES[0])
    sc.render.resolution_percentage = 100
    sc.render.filepath = path or os.path.join(OUT, f"{view}.png")
    sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    return sc.render.filepath


for v in VIEWS:
    print("rendered", render(v))
