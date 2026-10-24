"""Act 2 scene 7 coverage (scene 'Cockpit', 1201-1440). Run after shots_act2_s7.py. Re-runnable.
Round bokeh (7 blades, ratio 1) and moderate stops for a natural defocus (no oval, wide-open bokeh).
7a 1201-1256 MCU 35 mm f/2.8, low front-left: the globe's glow in the foreground, his face looking down at the photo
7b 1257-1296 ECU 100 mm f/4 over the right pod: the photo, his fingertips come in and rest on it
7c 1297-1360 OTS 35 mm f/4 over his left shoulder: he looks up, the wormhole slides into the canopy; focus racks
               from his head to infinity as it arrives
7d 1361-1400 CU 100 mm f/2.8 on his left eye (the canopy and the wormhole in the cornea), a blink
7e 1401-1440 INS 85 mm f/4 on the cradle: the globe is set down, the prongs close"""
import bpy, math
from mathutils import Vector, Matrix
R_ = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())
exec(open(f"{R_}/src/eyelight.py").read())
sc = bpy.data.scenes["Cockpit"]; bpy.context.window.scene = sc
nw = Actor("Naiwa_Rig", "Naiwa_Mouth")
CAMC = bpy.data.collections.get("CAMS_S7") or bpy.data.collections.new("CAMS_S7")
if CAMC.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(CAMC)


def at(f):
    sc.frame_set(f); bpy.context.view_layer.update()


def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.get(name)
    if e is None:
        e = bpy.data.objects.new(name, None); CAMC.objects.link(e)
    e.animation_data_clear(); e.constraints.clear(); e.parent = None
    e.location = loc; e.empty_display_size = 0.03
    return e


def cam(name, lens, fstop, focus):
    c = bpy.data.objects.get(name)
    if c is None:
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); CAMC.objects.link(c)
    c.animation_data_clear(); c.constraints.clear()
    d = c.data; d.lens = lens; d.sensor_width = 36; d.sensor_fit = 'HORIZONTAL'; d.clip_start = 0.01; d.clip_end = 3000
    d.dof.use_dof = True; d.dof.aperture_fstop = fstop; d.dof.focus_object = focus
    d.dof.aperture_ratio = 1.0; d.dof.aperture_blades = 7; d.dof.aperture_rotation = math.radians(12)
    return c


def aim(c, target):
    t = c.constraints.new('TRACK_TO'); t.target = target; t.track_axis = 'TRACK_NEGATIVE_Z'; t.up_axis = 'UP_Y'


def kloc(o, f, loc):
    o.location = loc; o.keyframe_insert("location", frame=f)


def smooth(o):
    if o.animation_data and o.animation_data.action:
        for fc in fcurves_of(o.animation_data.action):
            for k in fc.keyframe_points:
                k.interpolation = 'BEZIER'; k.easing = 'AUTO'
            fc.extrapolation = 'LINEAR'


def bone_follow(name, bone, offset=(0, 0, 0)):
    e = empty(name); k = e.constraints.new('CHILD_OF'); k.target = nw.rig; k.subtarget = bone
    k.set_inverse_pending = False; k.inverse_matrix = Matrix()
    e.location = offset
    return e


def cornea_focus(name, eye_obj):
    e = empty(name); eo = bpy.data.objects[eye_obj]
    e.parent = eo; e.matrix_parent_inverse = Matrix()
    r_local = max(eo.data.vertices[i].co.length for i in range(0, len(eo.data.vertices), 37))
    e.location = (0, 0, r_local * 0.95)
    return e


def focus_pull(name, a_obj, b_obj, f0, f1):
    e = empty(name)
    ca = e.constraints.new('COPY_LOCATION'); ca.target = a_obj
    cb = e.constraints.new('COPY_LOCATION'); cb.target = b_obj; cb.name = "toB"
    cb.influence = 0.0; cb.keyframe_insert("influence", frame=f0)
    cb.influence = 1.0; cb.keyframe_insert("influence", frame=f1)
    return e


EYE_L = next(n for n in ("Naiwa_Eye.L", "Naiwa_Eye.001", "Naiwa_Eye") if n in bpy.data.objects)
FEYE = cornea_focus("FOC7_EyeL", EYE_L)
G = bpy.data.objects["GL_Shell.A2"]; PHOTO = bpy.data.objects["CP2_Photo"]
SH = []
# ---------------- 7a: MCU, low front-left, the glowing globe soft in the foreground, his face looking down to the right
at(1228); E = nw.eyes_mid()
t7a = empty("TGT_7a"); kloc(t7a, 1201, E + Vector((0.03, 0.0, -0.035))); kloc(t7a, 1256, E + Vector((0.03, 0.0, -0.03)))
c7a = cam("CAM_7a", 35, 2.8, FEYE); aim(c7a, t7a)
kloc(c7a, 1201, Vector((-0.45, -0.84, 1.22))); kloc(c7a, 1256, Vector((-0.43, -0.80, 1.22)))      # front-right at eye level, a slow push
smooth(c7a); smooth(t7a); SH.append((1201, 1256, c7a))
# ---------------- 7b: ECU on the photo, from the front-right over the pod
pc = PHOTO.matrix_world.translation.copy()
fph = empty("FOC7_Photo", pc + Vector((0.0, 0.0, 0.003)))
t7b = empty("TGT_7b"); kloc(t7b, 1257, pc + Vector((0.0, 0.012, 0.0))); kloc(t7b, 1296, pc + Vector((0.004, 0.02, 0.004)))
c7b = cam("CAM_7b", 85, 4.0, fph); aim(c7b, t7b)
kloc(c7b, 1257, pc + Vector((-0.29, -0.29, 0.25))); kloc(c7b, 1296, pc + Vector((-0.28, -0.28, 0.24)))      # low front-right over the pod
smooth(c7b); smooth(t7b); SH.append((1257, 1296, c7b))
# ---------------- 7c: OTS over his left shoulder toward the canopy; focus racks from his head to the wormhole
far = empty("FOC7_Far", (0.0, -40.0, 1.6))
f7c = focus_pull("FOC7_Rack", FEYE, far, 1316, 1334)
t7c = empty("TGT_7c"); kloc(t7c, 1297, Vector((-0.02, -1.5, 1.20))); kloc(t7c, 1360, Vector((-0.02, -1.5, 1.23)))
c7c = cam("CAM_7c", 28, 4.0, f7c); aim(c7c, t7c)
kloc(c7c, 1297, Vector((0.17, 0.86, 1.40))); kloc(c7c, 1360, Vector((0.16, 0.78, 1.41)))      # over his head, a slow creep in
hr = bpy.data.objects["CP2_Headrest"]                                                                # wild wall: the headrest goes for this setup
if hr.animation_data:
    hr.animation_data_clear()
for f, h in ((1, False), (1297, True), (1361, False)):
    hr.hide_render = h; hr.keyframe_insert("hide_render", frame=f)
for fc in fcurves_of(hr.animation_data.action):
    for k in fc.keyframe_points:
        k.interpolation = 'CONSTANT'
smooth(c7c); smooth(t7c); SH.append((1297, 1360, c7c))
# ---------------- 7d: CU on his left eye, from the glass side (he looks past the lens at the wormhole)
at(1380); el = bpy.data.objects[EYE_L].matrix_world.translation.copy()
t7d = empty("TGT_7d"); kloc(t7d, 1361, el + Vector((-0.01, 0.0, 0.0))); kloc(t7d, 1400, el + Vector((-0.012, 0.0, 0.002)))
c7d = cam("CAM_7d", 100, 2.8, FEYE); aim(c7d, t7d)
kloc(c7d, 1361, el + Vector((0.13, -0.50, 0.03))); kloc(c7d, 1400, el + Vector((0.125, -0.485, 0.03)))
smooth(c7d); smooth(t7d); SH.append((1361, 1400, c7d))
# ---------------- 7e: INS on the cradle
cr = bpy.data.objects["CP2_ClampRing"].matrix_world.translation.copy()
t7e = empty("TGT_7e"); kloc(t7e, 1401, cr + Vector((0.0, -0.01, 0.07))); kloc(t7e, 1440, cr + Vector((0.0, -0.01, 0.06)))
c7e = cam("CAM_7e", 60, 4.0, G); aim(c7e, t7e)
kloc(c7e, 1401, cr + Vector((0.45, -0.40, 0.25))); kloc(c7e, 1440, cr + Vector((0.43, -0.38, 0.24)))      # front-outboard
smooth(c7e); smooth(t7e); SH.append((1401, 1440, c7e))
# ---------------- markers (only this scene's range), catchlights
for m in [m for m in sc.timeline_markers if 1196 <= m.frame <= 1445]:
    sc.timeline_markers.remove(m)
for f0, f1, c in SH:
    m = sc.timeline_markers.new(f"s7_{f0}", frame=f0); m.camera = c
sc.camera = SH[0][2]
eye_lights(sc, SH, power=4.0)
print("act 2 s7 cams:", [(a, b, c.name) for a, b, c in SH])
