"""Shared helpers for the BEYOND film scenes (exec'd inside Blender)."""
import bpy, math, os
import numpy as np
from mathutils import Vector, Matrix, Euler

ROOT = "~/Movies/NAIWA_BEYOND"
TEX = f"{ROOT}/tex"


def scene(name, world=None):
    sc = bpy.data.scenes.get(name) or bpy.data.scenes.new(name)
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = 1920, 804
    sc.render.fps = 24
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError:
        pass
    ee = sc.eevee
    ee.taa_render_samples = 96
    ee.use_raytracing = True
    ee.ray_tracing_options.resolution_scale = '1'
    ee.ray_tracing_options.trace_max_roughness = 0.5
    ee.use_shadows = True
    ee.shadow_ray_count = 2
    ee.shadow_step_count = 8
    ee.use_fast_gi = True
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    if world:
        sc.world = world
    return sc


def coll(sc, name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in [x.name for x in sc.collection.children]:
        sc.collection.children.link(c)
    return c


def link(ob, c):
    for u in list(ob.users_collection):
        u.objects.unlink(ob)
    c.objects.link(ob)
    return ob


def img(path, colorspace='Linear Rec.709', extension=None):
    name = os.path.basename(path)
    im = bpy.data.images.get(name) or bpy.data.images.load(path)
    try:
        im.colorspace_settings.name = colorspace
    except TypeError:
        im.colorspace_settings.name = 'Linear'
    if extension:
        pass
    return im


def mat(name):
    m = bpy.data.materials.get(name)
    if m:
        m.node_tree.nodes.clear()
    else:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.node_tree.nodes.clear()
    nt = m.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (900, 0)
    return m, nt, out


def N(nt, typ, loc=(0, 0), **kw):
    n = nt.nodes.new(typ); n.location = loc
    for k, v in kw.items():
        if k.startswith("in_"):
            key = k[3:]
            n.inputs[int(key) if key.isdigit() else key.replace("_", " ")].default_value = v
        else:
            setattr(n, k, v)
    return n


def L(nt, a, b):
    nt.links.new(a, b)


def sky_world(name, exr, strength=1.0, rot_z=0.0, rot_y=0.0):
    w = bpy.data.worlds.get(name) or bpy.data.worlds.new(name)
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = N(nt, "ShaderNodeOutputWorld", (600, 0))
    tc = N(nt, "ShaderNodeTexCoord", (-800, 0))
    mp = N(nt, "ShaderNodeMapping", (-600, 0))
    mp.inputs["Rotation"].default_value = (0, rot_y, rot_z)
    env = N(nt, "ShaderNodeTexEnvironment", (-350, 0))
    env.image = img(exr)
    env.interpolation = 'Cubic'
    bg = N(nt, "ShaderNodeBackground", (300, 0))
    bg.inputs["Strength"].default_value = strength
    L(nt, tc.outputs["Generated"], mp.inputs["Vector"]); L(nt, mp.outputs[0], env.inputs[0])
    L(nt, env.outputs[0], bg.inputs[0]); L(nt, bg.outputs[0], out.inputs[0])
    return w


def camera(sc, name, lens=35, sensor=36.0, fstop=None, focus=None, clip=(0.05, 20000)):
    cd = bpy.data.cameras.get(name) or bpy.data.cameras.new(name)
    cd.lens, cd.sensor_width = lens, sensor
    cd.sensor_fit = 'HORIZONTAL'
    cd.clip_start, cd.clip_end = clip
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.aperture_blades = 7
        cd.dof.aperture_ratio = 1.0
        if focus is not None:
            cd.dof.focus_object = focus
    else:
        cd.dof.use_dof = False
    ob = bpy.data.objects.get(name) or bpy.data.objects.new(name, cd)
    if ob.name not in sc.collection.objects:
        sc.collection.objects.link(ob)
    return ob


def look_at(ob, target, roll=0.0):
    d = Vector(target) - ob.location
    q = d.to_track_quat('-Z', 'Y')
    ob.rotation_mode = 'XYZ'
    ob.rotation_euler = (q @ Matrix.Rotation(roll, 4, 'Z').to_quaternion()).to_euler() if roll else q.to_euler()


def key_cam(ob, frame, loc, target, roll=0.0, lens=None):
    ob.location = loc
    look_at(ob, target, roll)
    ob.keyframe_insert("location", frame=frame)
    ob.keyframe_insert("rotation_euler", frame=frame)
    if lens:
        ob.data.lens = lens
        ob.data.keyframe_insert("lens", frame=frame)


def compositor(sc, bloom=0.5, threshold=1.0, size=0.6, glare='Bloom', lens_dist=0.0, dispersion=0.0):
    """Blender 5.x: scene.compositing_node_group (Group Output instead of Composite)."""
    ng = bpy.data.node_groups.get(f"COMP_{sc.name}")
    if ng:
        bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new(f"COMP_{sc.name}", 'CompositorNodeTree')
    ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new("CompositorNodeRLayers"); rl.location = (-600, 0); rl.scene = sc
    prev = rl.outputs["Image"]
    if bloom > 0:
        gl = ng.nodes.new("CompositorNodeGlare"); gl.location = (-350, 0)
        gl.inputs["Type"].default_value = glare
        gl.inputs["Quality"].default_value = 'High'
        gl.inputs["Threshold"].default_value = threshold
        gl.inputs["Strength"].default_value = bloom
        gl.inputs["Size"].default_value = size
        ng.links.new(prev, gl.inputs["Image"]); prev = gl.outputs["Image"]
    if lens_dist or dispersion:
        ld = ng.nodes.new("CompositorNodeLensdist"); ld.location = (-100, 0)
        for nm, v in (("Distortion", lens_dist), ("Dispersion", dispersion)):
            if nm in ld.inputs:
                ld.inputs[nm].default_value = v
        ng.links.new(prev, ld.inputs["Image"]); prev = ld.outputs["Image"]
    go = ng.nodes.new("NodeGroupOutput"); go.location = (200, 0)
    ng.links.new(prev, go.inputs[0])
    sc.compositing_node_group = ng
    sc.render.use_compositing = True
    return ng
