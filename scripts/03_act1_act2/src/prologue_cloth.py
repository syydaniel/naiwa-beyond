"""Prologue P3: the door strips as real cloth (a cloth sim, not a wave modifier): pinned along the lintel, pushed by a
gusty wind field, colliding with the hut wall; baked over the Prologue frames of P3 (+handles).
Also removes the foreground flag line. Run in the live Blender; re-runnable."""
import bpy, bmesh, math
from mathutils import Vector
pro = bpy.data.scenes["Prologue"]
# remove the foreground prayer-flag line
for o in bpy.data.objects:
    if o.name.startswith(("BR2_Flag", "BR2_FlagStick", "BR2_FlagRope")):
        o.hide_render = True; o.hide_viewport = True
h1 = bpy.data.objects["BR_Hut1"]
strips = sorted([o for o in bpy.data.objects if o.name.startswith("BR_Cloth") and o.type == 'MESH'], key=lambda o: o.name)
F0, F1 = 330, 590
# wind: a gusting field blowing across the doorway (along the wall), turbulence on top
def effector(name, kind):
    o = bpy.data.objects.get(name)
    if o is not None and o.field is not None:
        return o
    if o is not None:
        bpy.data.objects.remove(o, do_unlink=True)
    win = bpy.context.window; prev = win.scene; win.scene = pro
    with bpy.context.temp_override(window=win, scene=pro):
        bpy.ops.object.effector_add(type=kind, location=(0, 0, 0))
    o = bpy.context.view_layer.objects.active if bpy.context.view_layer.objects.active and bpy.context.view_layer.objects.active.field else \
        [x for x in pro.objects if x.field and x.field.type == kind and x.name not in ("PRO_Wind", "PRO_Turb")][-1]
    o.name = name
    for c in list(o.users_collection):
        c.objects.unlink(o)
    bpy.data.collections["PRO_CAMS"].objects.link(o)
    win.scene = prev
    return o


wind = effector("PRO_Wind", 'WIND')
dd = (h1.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized(); ds = Vector((-dd.y, dd.x, 0))
wind.location = h1.matrix_world @ Vector((2.6, -2.0, 1.0))
wind.rotation_mode = "QUATERNION"; wind.rotation_quaternion = (-dd * 0.85 + ds * 0.5).normalized().to_track_quat("Z", "Y")   # through the doorway: face-on to the strips
wind.field.strength = 2.2; wind.field.noise = 1.6; wind.field.flow = 0.4; wind.field.seed = 7
if wind.animation_data:
    wind.animation_data_clear()
for f, st in ((F0, 0.25), (390, 0.7), (430, 0.3), (470, 0.85), (510, 0.4), (545, 0.8), (F1, 0.45)):   # gusts (light cotton strips, ~20 g each)
    wind.field.strength = st; wind.field.keyframe_insert("strength", frame=f)
turb = effector("PRO_Turb", 'TURBULENCE')
turb.location = wind.location; turb.field.strength = 0.35; turb.field.size = 0.3; turb.field.flow = 0.5
if not any(m.type == 'COLLISION' for m in h1.modifiers):
    h1.modifiers.new("cloth_col", 'COLLISION')
h1.collision.thickness_outer = 0.01
for o in strips:
    for m in [m for m in o.modifiers if m.type in ('WAVE', 'DISPLACE', 'CLOTH')]:
        o.modifiers.remove(m)
    me = o.data
    zs = [v.co.z for v in me.vertices]; ztop = max(zs)
    vg = o.vertex_groups.get("pin") or o.vertex_groups.new(name="pin")
    vg.add([v.index for v in me.vertices if v.co.z > ztop - 1e-4], 1.0, 'REPLACE')
    cl = o.modifiers.new("cloth", 'CLOTH'); s = cl.settings
    s.quality = 12; s.mass = 0.0003; s.air_damping = 0.4; s.tension_stiffness = 12; s.compression_stiffness = 12
    s.shear_stiffness = 4; s.bending_stiffness = 0.15; s.vertex_group_mass = "pin"; s.pin_stiffness = 1.0
    cl.collision_settings.distance_min = 0.004; cl.collision_settings.use_self_collision = False
    cl.point_cache.frame_start = F0; cl.point_cache.frame_end = F1
    sub = o.modifiers.get("sub")
    if sub:                                                     # subdivision after the cloth
        o.modifiers.move(o.modifiers.find("sub"), len(o.modifiers) - 1)
    # the strips get a little more resolution for folds
win = bpy.context.window; prev = win.scene; win.scene = pro
for o in strips:
    for m in o.modifiers:
        if m.type == 'CLOTH':
            m.point_cache.frame_start = F0; m.point_cache.frame_end = F1
with bpy.context.temp_override(scene=pro):
    bpy.ops.ptcache.free_bake_all()
    bpy.ops.ptcache.bake_all(bake=True)
win.scene = prev
print("cloth baked on", [o.name for o in strips], F0, F1)
