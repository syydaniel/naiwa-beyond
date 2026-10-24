"""The wind chime (P3 hut), hung for real: a pivot on the curtain rod, a cord down to the ring; five hang points under
the ring, a cord from each to its rod; the rods swing about their hang points, the ring about the rod pivot. Motion:
the same damped, gust-driven pendulum model as hut_fix.py (frames 330-590). Everything is placed in world space, the
view layer is updated, then parented with the parent's inverse (an empty used as a parent before a view-layer update
doubles the child's world position). REST holds the measured rest positions of the ring and the rods. Re-runnable."""
import bpy, math
from mathutils import Vector, Matrix, noise
sc = bpy.data.scenes["Prologue"]; bpy.context.window.scene = sc
F0, F1 = 330, 590
DY = math.radians(152.0); NRM = Vector((math.cos(DY), math.sin(DY), 0.0)); TAN = Vector((-math.sin(DY), math.cos(DY), 0.0))
WDIR = (-NRM + TAN * 0.6).normalized()
def gust(f): return 0.35 + 0.45 * max(0.0, noise.noise(Vector((f * 0.035, 0.7, 0.0))) + 0.3)
def pendulum(L, damp, push, seed, f0=F0, f1=F1):
    g = 9.81; w2 = g / L; dt = 1 / 24.0 / 8; th = [0.0, 0.0]; om = [0.0, 0.0]; out = {}
    for f in range(f0 - 48, f1 + 1):
        for sub in range(8):
            t = f + sub / 8
            for k in range(2):
                drive = push * gust(t) * ((WDIR[k]) + 0.6 * noise.noise(Vector((t * 0.11, seed + 3.1 * k, 0.0))))
                om[k] += (-w2 * th[k] - damp * om[k] + drive) * dt; th[k] += om[k] * dt
        if f >= f0: out[f] = (th[0], th[1])
    return out
ring = bpy.data.objects["BR_ChimeRing"]; rods = [bpy.data.objects[f"BR_ChimeRod{i}"] for i in range(5)]
col = ring.users_collection[0]
for o in [ring] + rods:
    o.animation_data_clear(); mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
for o in [o for o in bpy.data.objects if o.name.startswith(("BR_ChimePivot", "BR_ChimeCord", "BR_ChimeHang"))]:
    bpy.data.objects.remove(o, do_unlink=True)
REST = {"BR_ChimeRing": (-47.998, 14.439, 1.1), "BR_ChimeRod0": (-47.953, 14.431, 0.939), "BR_ChimeRod1": (-47.988, 14.477, 0.917),
        "BR_ChimeRod2": (-48.045, 14.458, 0.9), "BR_ChimeRod3": (-48.045, 14.398, 0.883), "BR_ChimeRod4": (-47.99, 14.379, 0.862)}
for o in [ring] + rods:
    o.rotation_mode = 'XYZ'; o.matrix_world = Matrix.Translation(REST[o.name])
bpy.context.view_layer.update()
def wpts(o):
    M = o.matrix_world; return [M @ v.co for v in o.data.vertices]
def top_of(o):
    vs = wpts(o); z = max(v.z for v in vs); t = [v for v in vs if v.z > z - 0.003]; return sum(t, Vector()) / len(t)
cm = bpy.data.materials.get("BR_ChimeCordM") or bpy.data.materials.new("BR_ChimeCordM"); cm.use_nodes = True
b_ = next(n for n in cm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b_.inputs["Base Color"].default_value = (0.05, 0.035, 0.025, 1); b_.inputs["Roughness"].default_value = 0.8
def empty(name, P):
    e = bpy.data.objects.new(name, None); col.objects.link(e); e.empty_display_size = 0.01; e.location = P; return e
def cord(name, a, b):
    cv = bpy.data.curves.new(name, 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = 0.0009; cv.bevel_resolution = 2
    sp = cv.splines.new('POLY'); sp.points.add(1); sp.points[0].co = (*a, 1); sp.points[1].co = (*b, 1); cv.materials.append(cm)
    o = bpy.data.objects.new(name, cv); col.objects.link(o); return o
def parent_keep(child, parent):
    bpy.context.view_layer.update(); mw = child.matrix_world.copy()
    child.parent = parent; child.matrix_parent_inverse = parent.matrix_world.inverted(); child.matrix_world = mw
rt = top_of(ring); P0 = Vector((rt.x, rt.y, 1.192))
piv = empty("BR_ChimePivot", P0); c0 = cord("BR_ChimeCordRing", P0, rt)
rb = min(v.z for v in wpts(ring)); hangs = []
for i, rd in enumerate(rods):
    t = top_of(rd); H = Vector((t.x, t.y, rb - 0.002))
    h = empty(f"BR_ChimeHang{i}", H); c = cord(f"BR_ChimeCord{i}", H, t); hangs.append((h, rd, c))
bpy.context.view_layer.update()
parent_keep(ring, piv); parent_keep(c0, piv)
for h, rd, c in hangs:
    parent_keep(h, ring); parent_keep(rd, h); parent_keep(c, h)
bpy.context.view_layer.update()
P = pendulum(0.25, 1.6, 0.9, 1.0)
for o in [piv] + [h for h, _, _ in hangs]: o.rotation_mode = 'XYZ'
for f, (ax, ay) in P.items():
    piv.rotation_euler = (ay, -ax, 0.0); piv.keyframe_insert("rotation_euler", frame=f)
for i, (h, rd, c) in enumerate(hangs):
    Pr = pendulum(0.12 + 0.02 * i, 1.0, 1.4, 7.0 + i)
    for f, (ax, ay) in Pr.items():
        h.rotation_euler = (0.6 * ay, -0.6 * ax, 0.0); h.keyframe_insert("rotation_euler", frame=f)
sc.frame_set(470)
print("ring at", tuple(round(v, 3) for v in ring.matrix_world.translation), "rod0 at", tuple(round(v, 3) for v in rods[0].matrix_world.translation))
