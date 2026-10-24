"""Scene 'Cockpit': interior set at actor scale. Naiwa faces -Y; window plane y = -0.36 m.
exec inside Blender."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
exec(open("~/Movies/NAIWA_BEYOND/src/b_common.py").read())
random.seed(11)

UI = f"{TEX}/ui"
w = sky_world("W_HomeSky", f"{TEX}/sky_home.exr", strength=1.0, rot_z=math.radians(35))
w.sun_threshold = 1e6
sc = scene("Cockpit", w)
bpy.context.window.scene = sc
C = coll(sc, "COCKPIT")
for ob in list(C.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
if "NAIWA" not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(bpy.data.collections["NAIWA"])

WY, WZ0, WZ1 = -0.36, 0.55, 1.65            # window plane y, bottom, top


# ------------------------------------------------------------------ materials
def pbr(name, base, rough, metal=0.0, noise=0.0):
    m, nt, out = mat(name)
    bs = N(nt, "ShaderNodeBsdfPrincipled", (400, 0))
    bs.inputs["Base Color"].default_value = (*base, 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if noise:
        tc = N(nt, "ShaderNodeTexCoord", (-700, 0))
        nz = N(nt, "ShaderNodeTexNoise", (-500, 0), in_Scale=14.0, in_Detail=6.0)
        L(nt, tc.outputs["Object"], nz.inputs["Vector"])
        mr = N(nt, "ShaderNodeMapRange", (-250, 0), in_1=0.35, in_2=0.65, in_3=rough - noise, in_4=rough + noise)
        L(nt, nz.outputs["Fac"], mr.inputs[0]); L(nt, mr.outputs[0], bs.inputs["Roughness"])
    L(nt, bs.outputs[0], out.inputs[0])
    return m


M = dict(panel=pbr("CP_Panel", (0.055, 0.058, 0.062), 0.5, noise=0.12),
         panel2=pbr("CP_Panel2", (0.11, 0.115, 0.12), 0.45, noise=0.1),
         rubber=pbr("CP_Rubber", (0.018, 0.018, 0.02), 0.85),
         alu=pbr("CP_Alu", (0.55, 0.55, 0.56), 0.28, 1.0, noise=0.08),
         brass=pbr("CP_Brass", (0.85, 0.62, 0.32), 0.3, 1.0))


def emissive(name, color, strength):
    m, nt, out = mat(name)
    em = N(nt, "ShaderNodeEmission", (300, 0), in_Color=(*color, 1), in_Strength=strength)
    L(nt, em.outputs[0], out.inputs[0])
    return m


def screen_mat(name, image, strength=1.6):
    m, nt, out = mat(name)
    tc = N(nt, "ShaderNodeTexCoord", (-700, 0))
    tx = N(nt, "ShaderNodeTexImage", (-450, 0)); tx.image = img(image, 'sRGB')
    L(nt, tc.outputs["UV"], tx.inputs[0])
    em = N(nt, "ShaderNodeEmission", (-100, 100)); em.inputs["Strength"].default_value = strength
    L(nt, tx.outputs["Color"], em.inputs["Color"])
    gl = N(nt, "ShaderNodeBsdfGlossy", (-100, -100), in_Roughness=0.08)
    gl.inputs["Color"].default_value = (0.04, 0.04, 0.04, 1)
    ad = N(nt, "ShaderNodeAddShader", (200, 0)); L(nt, em.outputs[0], ad.inputs[0]); L(nt, gl.outputs[0], ad.inputs[1])
    L(nt, ad.outputs[0], out.inputs[0])
    return m


def glass_mat(name, smudge=True):
    m, nt, out = mat(name)
    bs = N(nt, "ShaderNodeBsdfPrincipled", (300, 0))
    bs.inputs["Base Color"].default_value = (0.9, 0.95, 1.0, 1)
    bs.inputs["Transmission Weight"].default_value = 1.0
    bs.inputs["IOR"].default_value = 1.5
    bs.inputs["Roughness"].default_value = 0.0
    if smudge:
        tc = N(nt, "ShaderNodeTexCoord", (-700, 0))
        nz = N(nt, "ShaderNodeTexNoise", (-500, 0), in_Scale=3.0, in_Detail=10.0, in_Roughness=0.65)
        L(nt, tc.outputs["Object"], nz.inputs["Vector"])
        mr = N(nt, "ShaderNodeMapRange", (-250, 0), in_1=0.55, in_2=0.8, in_3=0.0, in_4=0.025)
        L(nt, nz.outputs["Fac"], mr.inputs[0]); L(nt, mr.outputs[0], bs.inputs["Roughness"])
    L(nt, bs.outputs[0], out.inputs[0])
    m.use_raytrace_refraction = True
    m.thickness_mode = 'SLAB'
    return m


M["glass"] = glass_mat("CP_Glass")


# ------------------------------------------------------------------ geometry helpers
def box(name, size, loc, rot=(0, 0, 0), m="panel", bevel=0.01, parent=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); C.objects.link(ob)
    ob.location, ob.rotation_euler, ob.scale = loc, rot, size
    if bevel:
        b = ob.modifiers.new("Bevel", 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'NONE'
        ob.modifiers.new("WN", 'WEIGHTED_NORMAL')
    ob.data.materials.append(M[m] if isinstance(m, str) else m)
    if parent:
        ob.parent = parent
    return ob


def plane(name, size, loc, rot, m):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.uv_layers.new()
    uv = me.uv_layers[0].data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co.x + 0.5, co.y + 0.5)
    ob = bpy.data.objects.new(name, me); C.objects.link(ob)
    ob.location, ob.rotation_euler, ob.scale = loc, rot, (size[0], size[1], 1)
    ob.data.materials.append(m)
    return ob


def cyl(name, r, depth, loc, rot=(0, 0, 0), m="alu", segs=48):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=depth)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me); C.objects.link(ob)
    ob.location, ob.rotation_euler = loc, rot
    b = ob.modifiers.new("Bevel", 'BEVEL'); b.width = min(0.004, r * 0.2); b.segments = 2; b.limit_method = 'ANGLE'
    ob.data.materials.append(M[m] if isinstance(m, str) else m)
    return ob


# ------------------------------------------------------------------ window: centre pane + two angled side panes
panes = []
cw = 0.52                                                 # half width of the centre pane
side_ang = math.radians(32)
side_len = 0.62
for k, (cx, cy, ang, half) in enumerate(((0.0, WY, 0.0, cw),
                                         (cw + math.cos(side_ang) * side_len / 2, WY + math.sin(side_ang) * side_len / 2, side_ang, side_len / 2),
                                         (-(cw + math.cos(side_ang) * side_len / 2), WY + math.sin(side_ang) * side_len / 2, -side_ang, side_len / 2))):
    h = (WZ1 - WZ0)
    g = box(f"CP_Pane{k}", (half * 2, 0.012, h), (cx, cy, (WZ0 + WZ1) / 2), (0, 0, ang), m="glass", bevel=0)
    panes.append(g)
    # frame bars around each pane
    rot = (0, 0, ang)
    R = Matrix.Rotation(ang, 3, 'Z')
    for (dx, dz, sx, sz) in ((0, h / 2 + 0.03, half * 2 + 0.12, 0.06), (0, -h / 2 - 0.03, half * 2 + 0.12, 0.06),
                             (half + 0.03, 0, 0.06, h + 0.12), (-half - 0.03, 0, 0.06, h + 0.12)):
        off = R @ Vector((dx, 0, 0))
        box(f"CP_Frame{k}", (sx, 0.09, sz), (cx + off.x, cy + off.y, (WZ0 + WZ1) / 2 + dz), rot, m="panel2", bevel=0.012)
    # bolts along the frame
    for i in range(9):
        t = (i + 0.5) / 9
        for zz in (WZ0 - 0.03, WZ1 + 0.03):
            off = R @ Vector((-half + 2 * half * t, -0.05, 0))
            cyl(f"CP_Bolt{k}", 0.008, 0.012, (cx + off.x, cy + off.y, zz), (math.radians(90), 0, ang), m="alu", segs=12)

# wall above / below the window, ceiling, floor, side walls, back wall
box("CP_Sill", (2.6, 0.30, WZ0), (0, WY - 0.12, WZ0 / 2), m="panel")
box("CP_SillTop", (1.16, 0.12, 0.03), (0, WY + 0.02, WZ0 - 0.015), m="panel2", bevel=0.008)
box("CP_Header", (2.6, 0.3, 0.3), (0, WY - 0.1, WZ1 + 0.21), m="panel")
box("CP_Ceiling", (2.6, 2.2, 0.06), (0, 0.55, 1.92), m="panel")
box("CP_Floor", (2.6, 2.2, 0.04), (0, 0.55, -0.02), m="rubber", bevel=0)
for sg in (1, -1):
    box(f"CP_Wall{sg}", (0.06, 2.0, 1.95), (sg * 1.18, 0.65, 0.97), m="panel")
    for i in range(8):                                     # ribs
        box(f"CP_Rib{sg}", (0.05, 0.035, 1.7), (sg * 1.14, -0.05 + i * 0.22, 0.95), m="panel2", bevel=0.008)
box("CP_Back", (2.4, 0.06, 1.95), (0, 1.55, 0.97), m="panel")

# side consoles with screens
screens = [("ui_traj", (-0.80, -0.06, 0.88), 0.55), ("ui_status", (0.80, -0.06, 0.88), -0.55),
           ("ui_signal", (-0.86, 0.42, 0.86), 0.9), ("ui_num0", (0.86, 0.42, 0.86), -0.9)]
for sg in (1, -1):
    box(f"CP_Console{sg}", (0.42, 1.1, 0.66), (sg * 0.92, 0.12, 0.33), m="panel", bevel=0.015)
    box(f"CP_ConsoleTop{sg}", (0.44, 1.12, 0.03), (sg * 0.92, 0.12, 0.675), m="panel2", bevel=0.01)
scr_lights = []
for i, (img_name, loc, yaw) in enumerate(screens):
    pivot = Vector(loc)
    bez = box(f"CP_Bezel{i}", (0.50, 0.035, 0.33), pivot, (math.radians(-18), 0, yaw), m="panel2", bevel=0.01)
    pm = screen_mat(f"CP_Screen_{img_name}", f"{UI}/{img_name}.png", 1.4)
    R = Euler((math.radians(-18), 0, yaw)).to_matrix()
    s_ob = plane(f"CP_Screen{i}", (0.46, 0.29), pivot + R @ Vector((0, -0.019, 0)), (math.radians(90 - 18), 0, yaw), pm)
    la = bpy.data.objects.new(f"CP_ScreenLight{i}", bpy.data.lights.new(f"CP_ScreenLight{i}", 'AREA'))
    C.objects.link(la)
    la.data.shape = 'RECTANGLE'; la.data.size, la.data.size_y = 0.46, 0.29
    la.data.energy = 6.0
    la.data.color = (0.55, 0.95, 0.9) if i % 2 else (1.0, 0.75, 0.45)
    la.location = pivot + R @ Vector((0, -0.04, 0))
    la.rotation_euler = (math.radians(90 - 18), 0, yaw)
    la.data.use_shadow = True
    scr_lights.append(la)

# small sill screens + rows of switches / LEDs
for i, nm in enumerate(("ui_num1", "ui_num2")):
    sx = -0.32 + i * 0.64
    pm = screen_mat(f"CP_Screen_{nm}", f"{UI}/{nm}.png", 1.2)
    plane(f"CP_SillScreen{i}", (0.22, 0.14), (sx, WY + 0.035, WZ0 + 0.001), (0, 0, 0), pm)
LED = [emissive("CP_LED_r", (1.0, 0.12, 0.08), 6.0), emissive("CP_LED_g", (0.2, 1.0, 0.4), 4.0),
       emissive("CP_LED_a", (1.0, 0.6, 0.15), 5.0), emissive("CP_LED_w", (0.9, 0.95, 1.0), 3.0)]
for sg in (1, -1):
    for r in range(3):
        for c in range(7):
            x = sg * (0.78 + 0.05 * c); y = 0.35 + 0.1 * r
            box("CP_Switch", (0.018, 0.03, 0.02), (x, y, 0.70), (math.radians(20), 0, 0), m="alu", bevel=0.003)
            if random.random() < 0.6:
                box("CP_LEDb", (0.008, 0.008, 0.004), (x, y - 0.03, 0.692), m=random.choice(LED), bevel=0)
# overhead panel + light strip
box("CP_Overhead", (0.9, 0.7, 0.05), (0, 0.15, 1.87), m="panel2", bevel=0.01)
for r in range(4):
    for c in range(10):
        box("CP_OSwitch", (0.018, 0.018, 0.03), (-0.36 + c * 0.08, -0.05 + r * 0.12, 1.84), m="alu", bevel=0.003)
        if random.random() < 0.4:
            box("CP_OLED", (0.008, 0.008, 0.003), (-0.36 + c * 0.08 + 0.025, -0.05 + r * 0.12, 1.844), m=random.choice(LED), bevel=0)
strip_m = emissive("CP_Strip", (1.0, 0.78, 0.55), 3.0)
for sg in (1, -1):
    box(f"CP_StripL{sg}", (0.025, 1.6, 0.012), (sg * 0.55, 0.65, 1.885), m=strip_m, bevel=0)
# back wall: hatch + indicator lights (bokeh in close-ups)
cyl("CP_Hatch", 0.42, 0.05, (0, 1.51, 0.85), (math.radians(90), 0, 0), m="panel2")
cyl("CP_HatchRing", 0.46, 0.03, (0, 1.53, 0.85), (math.radians(90), 0, 0), m="alu")
cyl("CP_HatchWheel", 0.12, 0.04, (0, 1.47, 0.85), (math.radians(90), 0, 0), m="alu")
for i in range(26):
    x = random.uniform(-1.0, 1.0); z = random.uniform(0.3, 1.7)
    if abs(x) < 0.5 and 0.38 < z < 1.32:
        continue
    box("CP_BackLED", (0.012, 0.006, 0.012), (x, 1.515, z), m=random.choice(LED), bevel=0)

# chronometer on the left console: housing, face, hands (second hand ticks once per second)
clock_root = bpy.data.objects.new("CP_Clock", None); C.objects.link(clock_root)
clock_root.location = (-0.70, 0.30, 0.86); clock_root.rotation_euler = (math.radians(70), 0, math.radians(35))
h_ = cyl("CP_ClockBody", 0.075, 0.03, (0, 0, 0), m="brass"); h_.parent = clock_root
fm = screen_mat("CP_ClockFace", f"{UI}/clock_face.png", 0.08)
face = plane("CP_ClockFaceP", (0.13, 0.13), (0, 0, 0.0155), (0, 0, 0), fm); face.parent = clock_root
for nm, (L_, W_), z in (("Hour", (0.035, 0.006), 0.017), ("Minute", (0.052, 0.004), 0.018), ("Second", (0.058, 0.0016), 0.019)):
    piv = bpy.data.objects.new(f"CP_Clock{nm}Pivot", None); C.objects.link(piv); piv.parent = clock_root
    piv.location = (0, 0, z)
    hand = box(f"CP_Clock{nm}", (W_, L_, 0.0012), (0, L_ / 2 - 0.006, 0), m="alu" if nm != "Second" else LED[0], bevel=0)
    hand.parent = piv
    if nm == "Second":
        fc = piv.driver_add("rotation_euler", 2)
        fc.driver.expression = "-floor(frame/24)*0.1047198"
    elif nm == "Minute":
        piv.rotation_euler = (0, 0, -math.radians(140))
    else:
        piv.rotation_euler = (0, 0, -math.radians(250))

# ------------------------------------------------------------------ lights: ceiling fill, window light (per shot)
def area(name, loc, target, energy, size, color, shape='RECTANGLE', size_y=None):
    lo = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA')); C.objects.link(lo)
    lo.data.energy, lo.data.color, lo.data.shape = energy, color, shape
    lo.data.size = size; lo.data.size_y = size_y or size
    lo.location = loc; look_at(lo, target)
    return lo


area("CP_CeilFill", (0, 0.5, 1.84), (0, 0.5, 0), 12.0, 0.8, (1.0, 0.82, 0.62), size_y=1.4)
area("CP_WindowLight", (0.3, -1.6, 1.4), (0, 0.3, 0.9), 25.0, 2.2, (0.62, 0.72, 1.0))
area("CP_BackRim", (0.6, 1.3, 1.6), (0, 0.2, 1.0), 10.0, 0.6, (0.8, 0.85, 1.0))

compositor(sc, bloom=0.4, threshold=1.2, size=0.55)
sc.render.film_transparent = False
print("cockpit ok", len(C.objects))
