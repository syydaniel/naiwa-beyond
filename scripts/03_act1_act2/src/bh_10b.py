"""10b ELS (scene 'BH10b', 1857-1960 story frames; the traced plates are 1833-1984): Gargantua, the slow push, and the
Lotus a lit speck crossing below the disk. The plate (frames/v4/A2/10b_bh_v2, traced from bh_seq.py 10b_bh) is the
background; this scene renders only the ship (film transparent) and lays it over the plate in the compositor.
The ship is lit from the disk (warm, from above-ahead) and by the lensed light under it. Re-runnable."""
import bpy, math, os
from mathutils import Vector
R_ = "~/Movies/NAIWA_BEYOND"
F0, F1 = 1833, 1984
sc = bpy.data.scenes.get("BH10b") or bpy.data.scenes.new("BH10b")
bpy.context.window.scene = sc
ap = bpy.data.scenes["Approach"]
sc.render.engine = ap.render.engine; sc.render.resolution_x, sc.render.resolution_y = 1920, 804; sc.render.fps = 24
sc.view_settings.view_transform = ap.view_settings.view_transform; sc.view_settings.look = ap.view_settings.look
sc.render.use_motion_blur = True; sc.eevee.taa_render_samples = 64; sc.render.film_transparent = True
sc.frame_start, sc.frame_end = F0, F1
col = bpy.data.collections.get("BH10B") or bpy.data.collections.new("BH10B")
if col.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(col)
for o in list(col.objects):
    bpy.data.objects.remove(o, do_unlink=True)
w = bpy.data.worlds.get("W_Black") or bpy.data.worlds.new("W_Black"); sc.world = w


def new(name, data=None, parent=None):
    o = bpy.data.objects.new(name, data); col.objects.link(o)
    if parent: o.parent = parent
    return o


cam = new("CAM_10b", bpy.data.cameras.new("CAM_10b")); cam.data.lens = 18.0 / math.tan(math.radians(14.0)); cam.data.sensor_width = 36
cam.data.clip_end = 100000; cam.location = (0, 0, 0); cam.rotation_euler = (math.pi / 2, 0, 0)          # looking +Y
sc.camera = cam
ship = new("BH_Ship"); ship.instance_type = 'COLLECTION'; ship.instance_collection = bpy.data.collections["SHIP2"]
ship.rotation_euler = (0, 0, math.radians(-90))                                                       # crossing left to right
for f, x in ((F0, -60.0), (F1, 55.0)):
    ship.location = (x * 1.6, 1100.0, -62.0); ship.keyframe_insert("location", frame=f)          # a speck under the lower arc
for fc in ship.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
k1 = new("BH_DiskLight", bpy.data.lights.new("BH_DiskLight", 'SUN')); k1.data.energy = 4.0; k1.data.color = (1.0, 0.78, 0.48)
k1.rotation_euler = (Vector((0.0, -0.5, -0.85))).to_track_quat('-Z', 'Y').to_euler()
k2 = new("BH_Under", bpy.data.lights.new("BH_Under", 'SUN')); k2.data.energy = 1.2; k2.data.color = (1.0, 0.7, 0.4)
k2.rotation_euler = (Vector((0.0, -0.4, 0.9))).to_track_quat('-Z', 'Y').to_euler()
burn = bpy.data.materials.get("M_ShipBurn")
cg = bpy.data.node_groups.get("COMP_BH10b") or bpy.data.node_groups.new("COMP_BH10b", 'CompositorNodeTree')
cg.nodes.clear()
if not any(s_.name == "Image" and s_.in_out == 'OUTPUT' for s_ in cg.interface.items_tree):
    cg.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
sc.compositing_node_group = cg; N, L = cg.nodes, cg.links.new
rl = N.new("CompositorNodeRLayers"); rl.scene = sc
pim = N.new("CompositorNodeImage")
first = f"{R_}/frames/v4/A2/10b_bh_v2/p_{F0:04d}.exr"
im = bpy.data.images.get("BH10B_PLATE") or bpy.data.images.load(first); im.name = "BH10B_PLATE"; im.filepath = first
im.source = 'SEQUENCE'; im.colorspace_settings.name = 'Linear Rec.709'; pim.image = im
pim.frame_start = F0; pim.frame_offset = F0 - 1; pim.frame_duration = F1 - F0 + 1
scl = N.new("CompositorNodeScale"); L(pim.outputs["Image"], scl.inputs["Image"])
try:
    scl.inputs["Type"].default_value = 'Render Size'
except Exception:
    scl.space = 'RENDER_SIZE'
ex = N.new("CompositorNodeExposure"); ex.inputs["Exposure"].default_value = -0.8; L(scl.outputs[0], ex.inputs["Image"])
ao = N.new("CompositorNodeAlphaOver"); L(ex.outputs[0], ao.inputs["Background"]); L(rl.outputs["Image"], ao.inputs["Foreground"])
gl = N.new("CompositorNodeGlare"); gl.inputs["Type"].default_value = 'Bloom'; gl.inputs["Threshold"].default_value = 1.0
gl.inputs["Strength"].default_value = 0.5; gl.inputs["Size"].default_value = 0.8; L(ao.outputs[0], gl.inputs["Image"])
go = N.new("NodeGroupOutput"); L(gl.outputs[0], go.inputs[0])
print("10b scene ready")
