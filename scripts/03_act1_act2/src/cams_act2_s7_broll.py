"""Act 2 scene 7 empty shots (空镜) that show the light: no markers, rendered from
their own ranges by render_shots_cockpit.py (EXTRA list in frames/v4/A2/broll_s7.json) and cut in by the edit.
X1 1288-1372 POV through the canopy, 24 mm: the ship turns, the stars swing, the throat slides to the centre; the
               overhead lamps mirror faintly in the glass
X2 1300-1366 the console, 35 mm, slow slide: the mullion shadows and the wormhole light sweep over switches and screens,
               the nav screen lights the route
X3 1318-1384 at the glass, 50 mm f/2.8: ring ice streams past as bokeh, focus racks out to the throat
X4 1330-1396 the empty brass cradle, 85 mm: the flowing light glides over the brass (the globe waits in his hand above)
Re-runnable."""
import bpy, math, json
from mathutils import Vector, Matrix
R_ = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R_}/src/b_common.py").read())
exec(open(f"{R_}/src/actor.py").read())                  # fcurves_of
sc = bpy.data.scenes["Cockpit"]; bpy.context.window.scene = sc
CAMC = bpy.data.collections.get("CAMS_S7") or bpy.data.collections.new("CAMS_S7")


def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.get(name)
    if e is None:
        e = bpy.data.objects.new(name, None); CAMC.objects.link(e)
    e.animation_data_clear(); e.constraints.clear(); e.parent = None; e.location = loc; e.empty_display_size = 0.03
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


def aim(c, t):
    k = c.constraints.new('TRACK_TO'); k.target = t; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'


def kloc(o, f, loc):
    o.location = loc; o.keyframe_insert("location", frame=f)


def smooth(o):
    for fc in fcurves_of(o.animation_data.action):
        for k in fc.keyframe_points:
            k.interpolation = 'BEZIER'; k.easing = 'AUTO'
        fc.extrapolation = 'LINEAR'


def shot(name, lens, fstop, focus, f0, f1, p0, p1, t0, t1):
    t = empty(f"TGT_{name}"); kloc(t, f0, t0); kloc(t, f1, t1)
    c = cam(name, lens, fstop, focus); aim(c, t); kloc(c, f0, p0); kloc(c, f1, p1)
    smooth(c); smooth(t); return (name, f0, f1)


far = bpy.data.objects.get("FOC7_Far") or empty("FOC7_Far", (0.0, -40.0, 1.6))
L = []
L.append(shot("CAM_7x1_pov", 24, 5.6, far, 1288, 1372, Vector((0.02, -0.33, 1.20)), Vector((0.02, -0.37, 1.20)),
              Vector((0.0, -5.0, 0.98)), Vector((0.0, -5.0, 0.96))))
nav = bpy.data.objects["CP2_Screen_ui_traj"].matrix_world.translation.copy()
fdash = empty("FOC7x_Dash", nav)
L.append(shot("CAM_7x2_dash", 35, 4.0, fdash, 1300, 1366, Vector((0.34, -0.46, 0.90)), Vector((0.22, -0.44, 0.905)),
              nav + Vector((0.02, 0.0, 0.0)), nav + Vector((-0.10, -0.02, 0.0))))
# X3: at the glass, looking out: ring ice streams past (near chunks are bokeh), focus racks out to the throat
fnear = empty("FOC7x_IceNear", (-0.55, -3.6, 1.0))
f7x3 = empty("FOC7x3_Rack"); _ca = f7x3.constraints.new('COPY_LOCATION'); _ca.target = fnear
_cb = f7x3.constraints.new('COPY_LOCATION'); _cb.target = far; _cb.influence = 0.0; _cb.keyframe_insert("influence", frame=1340)
_cb.influence = 1.0; _cb.keyframe_insert("influence", frame=1362)
L.append(shot("CAM_7x3_ice", 50, 2.8, f7x3, 1318, 1384, Vector((0.10, -0.66, 1.16)), Vector((0.08, -0.70, 1.16)),
              Vector((-0.9, -6.0, 0.95)), Vector((-0.6, -6.0, 0.90))))
cr = bpy.data.objects["CP2_ClampRing"]
L.append(shot("CAM_7x4_brass", 85, 2.8, cr, 1330, 1396, cr.matrix_world.translation + Vector((0.22, -0.30, 0.10)),
              cr.matrix_world.translation + Vector((0.20, -0.31, 0.095)), cr.matrix_world.translation + Vector((0, 0, 0.015)),
              cr.matrix_world.translation + Vector((-0.004, 0, 0.012))))
# X5: the seed and the throat in one frame: the globe in his left hand in the foreground; at Lian's "另一边，有水" the
# seed answers (glow swell 1334-1350, shots_act2_s7.py), then focus racks out to the wormhole
gs = bpy.data.objects["GL_Shell.A2"]
f7x5 = empty("FOC7x5_Rack"); _c1 = f7x5.constraints.new('COPY_LOCATION'); _c1.target = gs
_c2 = f7x5.constraints.new('COPY_LOCATION'); _c2.target = far; _c2.influence = 0.0; _c2.keyframe_insert("influence", frame=1348)
_c2.influence = 1.0; _c2.keyframe_insert("influence", frame=1360)
L.append(shot("CAM_7x5_seed", 35, 2.8, f7x5, 1326, 1366, Vector((0.29, 0.21, 1.04)), Vector((0.29, 0.18, 1.035)),
              Vector((0.20, -1.6, 0.88)), Vector((0.20, -1.6, 0.89))))      # over his left shoulder: the globe, the throat behind it
json.dump([dict(cam=n, f0=a, f1=b) for n, a, b in L], open(f"{R_}/frames/v4/A2/broll_s7.json", "w"), indent=1)
print("s7 empty shots:", L)
