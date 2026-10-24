"""Catchlights: one small specular-only area light per scene that rides with whichever camera is live,
light-linked to the EYES collection only (skin and set never see it). exec after b_common/actor."""
import bpy
from mathutils import Vector


def eye_lights(sc, shots, offset=(0.20, 0.26, 0.0), power=6.0, size=0.07, color=(1.0, 0.97, 0.92)):
    nm = f"EYE_RIG_{sc.name}"
    rig = bpy.data.objects.get(nm) or bpy.data.objects.new(nm, None)
    if rig.name not in sc.collection.objects:
        sc.collection.objects.link(rig)
    rig.animation_data_clear(); rig.constraints.clear()
    for i, (f0, f1, cam) in enumerate(shots):
        c = rig.constraints.new('COPY_TRANSFORMS'); c.name = f"cam{i}"; c.target = cam
        for f, v in ((1, 0.0), (f0, 1.0), (f1 + 1, 0.0)):
            c.influence = v; c.keyframe_insert("influence", frame=f)
    for fc in fcurves_of(rig.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'
    ln = f"EYE_LIGHT_{sc.name}"
    ld = bpy.data.lights.get(ln) or bpy.data.lights.new(ln, 'AREA')
    ld.shape = 'DISK'; ld.size = size; ld.energy = power; ld.color = color
    ld.diffuse_factor = 0.0; ld.specular_factor = 1.0; ld.volume_factor = 0.0
    lo = bpy.data.objects.get(ln) or bpy.data.objects.new(ln, ld)
    if lo.name not in sc.collection.objects:
        sc.collection.objects.link(lo)
    lo.parent = rig; lo.location = offset; lo.rotation_euler = (0, 0, 0)
    lo.light_linking.receiver_collection = bpy.data.collections["EYES"]
    return lo
