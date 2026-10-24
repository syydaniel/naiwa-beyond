"""Final turnaround renders (transparent, 1000x1000 ortho, same scale) + face close-up."""
import bpy, math, os
from mathutils import Vector

OUT = "~/Desktop/奶蛙3D模型/renders/views"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
exec(open("~/naiwa_model_work/b_render.py").read().split("for v in VIEWS:")[0],
     dict(globals(), VIEWS=[], OUT=OUT))
lightrig = bpy.data.objects["LightRig"]
floor = bpy.data.objects["Studio_Floor"]
sc.eevee.taa_render_samples = 64
sc.render.film_transparent = True
sc.render.image_settings.color_mode = 'RGBA'
floor.hide_render = True

VIEWS = [("01_front", 0), ("02_front34_left", 30), ("03_left45", 45), ("04_left_side", 90),
         ("05_rear34_left", 135), ("06_back", 180), ("07_rear34_right", 225), ("08_right_side", 270),
         ("09_right45", 315), ("10_front34_right", 330)]
cam = bpy.data.objects.get("Cam_turn") or bpy.data.objects.new("Cam_turn", bpy.data.cameras.new("Cam_turn"))
if cam.name not in bpy.data.collections["Studio"].objects:
    bpy.data.collections["Studio"].objects.link(cam)
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 0.205
cam.data.clip_start, cam.data.clip_end = 0.01, 10
sc.camera = cam
sc.render.resolution_x = sc.render.resolution_y = 1000


def shoot(name):
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)


for name, az in VIEWS:
    a = math.radians(az)
    cam.location = (1.2 * math.sin(a), -1.2 * math.cos(a), 0.09)
    cam.rotation_euler = (math.pi / 2, 0, a)
    lightrig.rotation_euler = (0, 0, a)
    shoot(name)

# top: front of the character at the bottom of the frame
cam.location = (0, 0, 1.2); cam.rotation_euler = (0, 0, 0); lightrig.rotation_euler = (0, 0, 0)
shoot("11_top")
# bottom: looking up at the soles
cam.location = (0, 0, -1.0); cam.rotation_euler = (math.pi, 0, 0)
key = bpy.data.objects["Key"]; old_key = key.location.copy()
lightrig.rotation_euler = (math.pi, 0, 0)
shoot("12_bottom")
lightrig.rotation_euler = (0, 0, 0)

# face close-up (3/4, like the sheet)
cam.data.type = 'PERSP'
cam.data.lens = 160
cam.data.sensor_fit = 'VERTICAL'
a = math.radians(38)
cam.location = (0.62 * math.sin(a), -0.62 * math.cos(a), 0.17)
d = Vector((0.0, -0.022, 0.158)) - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
lightrig.rotation_euler = (0, 0, a)
sc.render.resolution_x, sc.render.resolution_y = 1000, 750
shoot("13_face_closeup")

sc.render.film_transparent = False
floor.hide_render = False
cam.data.type = 'ORTHO'
print("done")
