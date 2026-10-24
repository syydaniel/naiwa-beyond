"""Hut 1 doorway fixes (Prologue P3 385-560; same set in Act 1).
1 wind: PRO_Wind turned horizontal, from the storm, gusting (strength keyed), the turbulence weaker (a wind field pushes
  along its local Z, so an unrotated one blows straight up)
2 the door leaf: the swing angle is searched (BVH) for the nearest angle that clears the hut shell
3 door curtain (门帘): two cotton panels on a wooden rod replace the four twisted 13 cm ribbons, pinned along the
  top, heavier and stiffer cloth (quilted cotton), a gap in the middle; collisions with the hut
4 the lean-to canvas: a pinned cloth sim (in place of its WAVE modifier) with the poles and the sheet as colliders
5 wind chime + hanging lamp: damped pendulums driven by the same gusts (each chime rod its own pendulum hanging from the
  ring; the lamp heavy and slow), integrated per frame and keyed
6 the mural decal's edge blends wider into the plaster; the sand drift gets wind-ripple displacement and feathered edges
Then bake the Prologue cloth caches (frames 330-590). Re-runnable."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree
R_ = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R_}/src/actor.py").read())
sc = bpy.data.scenes["Prologue"]; bpy.context.window.scene = sc
F0, F1 = 330, 590
col = bpy.data.collections["BROLL_A1_V2"]
for o in [o for o in bpy.data.objects if o.name.startswith("BR3_")]: bpy.data.objects.remove(o, do_unlink=True)
hut = bpy.data.objects["BR_Hut1"]; cut = bpy.data.objects["BR_Hut1_DoorCut"]
DY = math.radians(152.0)                                         # hut 1's door yaw (broll_act1)
NRM = Vector((math.cos(DY), math.sin(DY), 0.0)); TAN = Vector((-math.sin(DY), math.cos(DY), 0.0))
DC = cut.matrix_world.translation.copy(); DC.z = 0.0
# ---------------- 1 wind: horizontal, gusting
wind = bpy.data.objects["PRO_Wind"]; turb = bpy.data.objects["PRO_Turb"]
WDIR = (-NRM + TAN * 0.6).normalized()                           # from outside, across the doorway
wind.rotation_euler = WDIR.to_track_quat('Z', 'Y').to_euler()
if wind.animation_data and wind.animation_data.action:
    for fc in [fc for fc in fcurves_of(wind.animation_data.action) if fc.data_path == "field.strength"]:
        for k in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(k)
for f in range(F0, F1 + 1, 4):
    g = 0.35 + 0.45 * max(0.0, noise.noise(Vector((f * 0.035, 0.7, 0.0))) + 0.3)
    wind.field.strength = g; wind.keyframe_insert("field.strength", frame=f)
turb.field.strength = 0.18; turb.field.size = 0.6
# ---------------- 2 door swing that clears the shell
dg = bpy.context.evaluated_depsgraph_get()
def bvh_of(o):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); M = o.matrix_world
    b = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); ev.to_mesh_clear(); return b
hb = bvh_of(hut)
door = bpy.data.objects["BR2_Door"]; planks = [o for o in bpy.data.objects if o.name.startswith(("BR2_DoorPlank", "BR2_DoorBatten")) and o.parent == door]
z0 = door.rotation_euler.z; best = None
for k in range(0, 61):
    for sgn in (1, -1):
        a = z0 + sgn * math.radians(1.5 * k)
        door.rotation_euler.z = a; bpy.context.view_layer.update(); dg.update()
        if sum(len(hb.overlap(bvh_of(p))) for p in planks) == 0: best = a; break
    if best is not None: break
door.rotation_euler.z = best if best is not None else z0
print("door swing", round(math.degrees(z0), 1), "->", round(math.degrees(door.rotation_euler.z), 1))
# ---------------- 3 the curtain: rod + two pinned cotton panels
for o in [o for o in bpy.data.objects if o.name.startswith("BR_Cloth") and o.type == 'MESH']:
    o.hide_render = True; o.hide_viewport = True
W_DOOR = cut.dimensions.y if cut.dimensions.y > 0.5 else 0.9
ROD_Z = 1.21; OUT = 0.13
rod_c = DC + NRM * (1.8 + OUT) * 0 + NRM * 0.0
# the doorway sits on the hut's wall: find the outer wall surface along the normal from the hut centre
hc = hut.matrix_world.translation.copy(); hc.z = 0
lin = bpy.data.objects["BR_Hut1_Lintel"].matrix_world.translation       # (a ray at rod height would fly in through the doorway)
rod_c = Vector((lin.x, lin.y, ROD_Z)) + NRM * (0.08 + OUT * 0.5)
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.016, radius2=0.016, depth=W_DOOR + 0.3)
rm = bpy.data.meshes.new("BR3_CurtainRod"); bm.to_mesh(rm); bm.free()
wood = bpy.data.materials.get("BR_Wood") or bpy.data.materials.get("BR2_Wood")
if wood: rm.materials.append(wood)
rod = bpy.data.objects.new("BR3_CurtainRod", rm); col.objects.link(rod); rod.location = rod_c
rod.rotation_euler = TAN.to_track_quat('Z', 'Y').to_euler()
cmat = bpy.data.materials.get("BR2_Cloth") or bpy.data.materials.get("BR_Cloth")
PW, PH, NX, NY = W_DOOR / 2 - 0.06, 1.08, 14, 32
for side in (-1, 1):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); vs = {}
    for j in range(NY + 1):
        for i in range(NX + 1):
            u = i / NX; v = j / NY
            x = (0.09 + u * PW) * side                               # 9 cm gap each side of the middle
            vs[i, j] = bm.verts.new((x, 0.0, -v * PH + 0.012 * math.sin(u * math.pi * 5) * (1 - v)))   # a few top gathers
    for j in range(NY):
        for i in range(NX):
            f = bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]) if side > 0 else (vs[i, j], vs[i, j + 1], vs[i + 1, j + 1], vs[i + 1, j]))
            for l in f.loops:
                ii, jj = next(k for k, vv in vs.items() if vv == l.vert); l[uv].uv = (ii / NX * 0.5 + (0.5 if side > 0 else 0.0), 1 - jj / NY)
    bm.verts.index_update(); top = [vs[i, 0].index for i in range(NX + 1)]
    me = bpy.data.meshes.new(f"BR3_Curtain{'R' if side > 0 else 'L'}"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    if cmat: me.materials.append(cmat)
    o = bpy.data.objects.new(me.name, me); col.objects.link(o)
    o.location = rod_c + Vector((0, 0, -0.02)); o.rotation_euler = (0.0, 0.0, DY + math.pi / 2)
    vg = o.vertex_groups.new(name="pin"); vg.add(top, 1.0, 'REPLACE')
    sol = o.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = 0.004
    cl = o.modifiers.new("cloth", 'CLOTH'); s = cl.settings
    s.quality = 10; s.mass = 0.004; s.air_damping = 1.2; s.bending_stiffness = 2.5; s.tension_stiffness = 25; s.compression_stiffness = 25
    s.shear_stiffness = 8; s.vertex_group_mass = "pin"; s.use_internal_springs = False
    cl.collision_settings.use_self_collision = False; cl.collision_settings.distance_min = 0.006
    cl.point_cache.frame_start, cl.point_cache.frame_end = F0, F1
    bpy.context.view_layer.objects.active = o
    with bpy.context.temp_override(object=o):
        bpy.ops.object.modifier_move_to_index(modifier="cloth", index=0)
    o.modifiers.new("sub", 'SUBSURF').levels = 1
# ---------------- 4 lean-to canvas: pinned cloth, the poles and the sheet collide
cv = bpy.data.objects["BR2_LeanCanvas"]
for m in [m for m in cv.modifiers if m.type in ('WAVE', 'DISPLACE', 'CLOTH')]: cv.modifiers.remove(m)
me = cv.data
if "pin" not in cv.vertex_groups:
    zs = [v.co.z for v in me.vertices]; ztop = max(zs)
    vg = cv.vertex_groups.new(name="pin"); vg.add([v.index for v in me.vertices if v.co.z > ztop - 0.03], 1.0, 'REPLACE')
if len(me.polygons) < 200:                                       # make it fine enough to drape
    sub = cv.modifiers.new("presub", 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = 3
cl = cv.modifiers.new("cloth", 'CLOTH'); s = cl.settings
s.quality = 10; s.mass = 0.006; s.air_damping = 1.0; s.bending_stiffness = 4.0; s.tension_stiffness = 30; s.vertex_group_mass = "pin"
cl.point_cache.frame_start, cl.point_cache.frame_end = F0, F1
for n in ("BR2_LeanPole0", "BR2_LeanPole1", "BR2_LeanSheet"):
    p = bpy.data.objects[n]
    if not any(m.type == 'COLLISION' for m in p.modifiers): p.modifiers.new("collide", 'COLLISION')
if not any(m.type == 'COLLISION' for m in hut.modifiers): hut.modifiers.new("collide", 'COLLISION')
# ---------------- 5 pendulums (wind chime rods, the ring, the lamp) driven by the gusts
def gust(f): return 0.35 + 0.45 * max(0.0, noise.noise(Vector((f * 0.035, 0.7, 0.0))) + 0.3)
def pendulum(L, damp, push, seed, f0=F0, f1=F1):
    """small-angle pendulum, 2 axes: th'' = -(g/L) th - c th' + push * wind(t) * (1 + noise); returns {frame: (ax, ay)}"""
    g = 9.81; w2 = g / L; dt = 1 / 24.0 / 8; th = [0.0, 0.0]; om = [0.0, 0.0]; out = {}
    for f in range(f0 - 48, f1 + 1):
        for sub in range(8):
            t = f + sub / 8
            for k in range(2):
                drive = push * gust(t) * ((WDIR[k]) + 0.6 * noise.noise(Vector((t * 0.11, seed + 3.1 * k, 0.0))))
                acc = -w2 * th[k] - damp * om[k] + drive
                om[k] += acc * dt; th[k] += om[k] * dt
        if f >= f0: out[f] = (th[0], th[1])
    return out
ring = bpy.data.objects.get("BR_ChimeRing")
if ring:
    for ob in [ring] + list(ring.children):
        if ob.animation_data: ob.animation_data_clear()
        ob.rotation_mode = 'XYZ'
    base = ring.rotation_euler.copy(); P = pendulum(0.25, 1.6, 0.9, 1.0)
    for f, (ax, ay) in P.items():
        ring.rotation_euler = (base.x + ay, base.y - ax, base.z); ring.keyframe_insert("rotation_euler", frame=f)
    for i, rd in enumerate(sorted(ring.children, key=lambda o: o.name)):
        b0 = rd.rotation_euler.copy(); Pr = pendulum(0.12 + 0.02 * i, 1.0, 1.4, 7.0 + i)
        for f, (ax, ay) in Pr.items():
            rd.rotation_euler = (b0.x + 0.6 * ay, b0.y - 0.6 * ax, b0.z); rd.keyframe_insert("rotation_euler", frame=f)
lamp = bpy.data.objects.get("BR2_DoorLamp")
if lamp:
    if lamp.animation_data: lamp.animation_data_clear()
    lamp.rotation_mode = 'XYZ'; b0 = lamp.rotation_euler.copy(); Pl = pendulum(0.45, 2.5, 0.25, 21.0)
    for f, (ax, ay) in Pl.items():
        lamp.rotation_euler = (b0.x + ay, b0.y - ax, b0.z); lamp.keyframe_insert("rotation_euler", frame=f)
# ---------------- 6 the mural's edge and the sand drift
mu = bpy.data.materials.get("BR2_Mural")
if mu:
    for n in mu.node_tree.nodes:
        if n.type == 'MAP_RANGE' and n.inputs["From Max"].default_value < 0.2: n.inputs["From Max"].default_value = 0.3
dr = bpy.data.objects.get("BR_Hut1_Drift")
if dr and not dr.modifiers.get("ripple"):
    t = bpy.data.textures.get("BR3_SandRipple") or bpy.data.textures.new("BR3_SandRipple", 'WOOD'); t.wood_type = 'BANDNOISE'; t.noise_scale = 0.08; t.turbulence = 4.0
    if len(dr.data.polygons) < 2000:
        sub = dr.modifiers.new("rsub", 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = 3
    d = dr.modifiers.new("ripple", 'DISPLACE'); d.texture = t; d.strength = 0.025; d.texture_coords = 'GLOBAL'
# stalks that the de-clip pass (act1_declip.py) pushes toward the lens in this shot: hidden
for n in ("DU_Lotus1.006", "DU_Lotus101.006", "DU_Lotus1.005"):
    o = bpy.data.objects.get(n)
    if o:
        o.hide_render = True
        for k_ in o.children: k_.hide_render = True
# the sand drift: the soil's colour, not saturated orange
sm = bpy.data.materials.get("BR2_SandRipple")
if sm:
    for n in sm.node_tree.nodes:
        if n.type == 'MIX' and n.data_type == 'RGBA' and n.blend_type == 'MULTIPLY': n.inputs[7].default_value = (0.52, 0.46, 0.40, 1)
    bsd = next(n for n in sm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); src_ = bsd.inputs["Base Color"].links[0].from_socket
    if src_.node.type != 'HUE_SAT':
        hs = sm.node_tree.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.45; hs.inputs["Value"].default_value = 0.85
        sm.node_tree.links.new(src_, hs.inputs["Color"]); sm.node_tree.links.new(hs.outputs[0], bsd.inputs["Base Color"])
print("hut fix ok")
