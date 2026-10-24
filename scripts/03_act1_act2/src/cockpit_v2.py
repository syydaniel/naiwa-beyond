"""The detailed cockpit (scene 'Cockpit'): the cramped, worn, industrial cockpit of the concept frames (GPT 60/61/62): a wraparound
console with riveted dark panels and hazard stripes (GPT 79), off-white hull panels (GPT 80), a three-pane canopy with heavy
frames, amber / teal screens, an overhead switch panel, side consoles, cable runs, a padded seat, the taped family photo
and the brass globe clamp. Naiwa sits at the origin facing -Y. Collection COCKPIT_V2 (the basic COCKPIT set of b_cockpit.py is hidden).
Re-runnable."""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, Euler
R_ = "~/Movies/NAIWA_BEYOND"; G5 = f"{R_}/tex/gpt5"; G2 = f"{R_}/tex/gpt2"; UI = f"{R_}/tex/ui"
sc = bpy.data.scenes["Cockpit"]; bpy.context.window.scene = sc
old = bpy.data.collections.get("COCKPIT")
if old:
    old.hide_render = True; old.hide_viewport = True
col = bpy.data.collections.get("COCKPIT_V2") or bpy.data.collections.new("COCKPIT_V2")
if col.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(col)
for o in list(col.all_objects):
    bpy.data.objects.remove(o, do_unlink=True)
rnd = random.Random(31)


# ------------------------------------------------------------------ materials
def tex_mat(name, pre, scale=1.0, nstr=1.0, tint=(1, 1, 1, 1), rough_add=0.0, metal=0.0, coords="Object", box=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3
    L(tc.outputs[coords], mp.inputs["Vector"])
    def t(path, nonc):
        x = N.new("ShaderNodeTexImage"); x.image = bpy.data.images.load(path, check_existing=True)
        if nonc: x.image.colorspace_settings.name = 'Non-Color'
        if box: x.projection = 'BOX'; x.projection_blend = 0.25
        L(mp.outputs[0], x.inputs["Vector"]); return x
    d, n, r = t(f"{pre}.png", False), t(f"{pre}_nrm.png", True), t(f"{pre}_rgh.png", True)
    ti = N.new("ShaderNodeMix"); ti.data_type = 'RGBA'; ti.blend_type = 'MULTIPLY'; ti.inputs[0].default_value = 1.0
    L(d.outputs["Color"], ti.inputs[6]); ti.inputs[7].default_value = tint; L(ti.outputs[2], bs.inputs["Base Color"])
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nstr; L(n.outputs["Color"], nm.inputs["Color"]); L(nm.outputs[0], bs.inputs["Normal"])
    ra = N.new("ShaderNodeMath"); ra.operation = 'ADD'; L(r.outputs["Color"], ra.inputs[0]); ra.inputs[1].default_value = rough_add
    L(ra.outputs[0], bs.inputs["Roughness"]); bs.inputs["Metallic"].default_value = metal
    return m


def flat(name, rgb, rough=0.5, metal=0.0, emit=None, estr=0.0, alpha=1.0, trans=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs["Base Color"].default_value = (*rgb, 1); bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = metal
    if emit: bs.inputs["Emission Color"].default_value = (*emit, 1); bs.inputs["Emission Strength"].default_value = estr
    bs.inputs["Alpha"].default_value = alpha; bs.inputs["Transmission Weight"].default_value = trans
    return m


DASH = tex_mat("CP2_Dash", f"{G5}/79_dash", scale=2.2, nstr=1.6, tint=(0.82, 0.8, 0.78, 1), metal=0.55)
HULL = tex_mat("CP2_Hull", f"{G5}/80_hull", scale=1.4, nstr=1.1, tint=(0.78, 0.76, 0.72, 1), rough_add=0.05)
DARK = tex_mat("CP2_DarkPanel", f"{G5}/79_dash", scale=3.0, nstr=1.2, tint=(0.36, 0.35, 0.34, 1), metal=0.4)
FRAME = flat("CP2_Frame", (0.08, 0.08, 0.085), rough=0.42, metal=0.85)
RUBBER = flat("CP2_Rubber", (0.025, 0.025, 0.025), rough=0.75)
# canopy glass: thin (no refraction), see-through, a Fresnel sheen of reflection with faint smudges that catch the sun
GLASS = bpy.data.materials.get("CP2_Glass") or bpy.data.materials.new("CP2_Glass")
GLASS.use_nodes = True; _gn = GLASS.node_tree.nodes; _gl = GLASS.node_tree.links.new
for _n in list(_gn):
    _gn.remove(_n)
_out = _gn.new("ShaderNodeOutputMaterial"); _tr = _gn.new("ShaderNodeBsdfTransparent"); _tr.inputs[0].default_value = (0.97, 0.985, 1.0, 1)
_gy = _gn.new("ShaderNodeBsdfGlossy"); _gy.inputs["Roughness"].default_value = 0.03; _gy.inputs["Color"].default_value = (1, 1, 1, 1)
_fr = _gn.new("ShaderNodeFresnel"); _fr.inputs["IOR"].default_value = 1.5
_nz = _gn.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 9.0; _nz.inputs["Detail"].default_value = 6.0
_mr = _gn.new("ShaderNodeMapRange"); _mr.inputs["From Min"].default_value = 0.45; _mr.inputs["From Max"].default_value = 0.8
_mr.inputs["To Min"].default_value = 0.02; _mr.inputs["To Max"].default_value = 0.11; _gl(_nz.outputs[0], _mr.inputs[0])
_gl(_mr.outputs[0], _gy.inputs["Roughness"])
_ar = _gn.new("ShaderNodeMath"); _ar.operation = 'MULTIPLY'; _ar.inputs[1].default_value = 0.6    # coated glass: the cabin and the screens still mirror in it
_gl(_fr.outputs[0], _ar.inputs[0])
_mx = _gn.new("ShaderNodeMixShader"); _gl(_ar.outputs[0], _mx.inputs[0]); _gl(_tr.outputs[0], _mx.inputs[1]); _gl(_gy.outputs[0], _mx.inputs[2])
_gl(_mx.outputs[0], _out.inputs["Surface"])
GLASS.surface_render_method = 'DITHERED'; GLASS.use_transparent_shadow = True        # dithered: ray-traced reflections of the cabin
LEATHER = flat("CP2_Leather", (0.11, 0.07, 0.045), rough=0.55)


def obj(name, me, mat=None, parent=None):
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    if mat: me.materials.append(mat)
    if parent: o.parent = parent
    return o


def box(name, size, loc, rot=(0, 0, 0), mat=None, bevel=0.006):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free(); o = obj(name, me, mat); o.location = loc; o.rotation_euler = rot
    if bevel: b = o.modifiers.new("bev", 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
    return o


def arc_strip(name, r, a0, a1, z0, z1, mat, seg=48, out=0.0, tilt=0.0, thick=0.0):
    """a curved panel around the seat: radius r, angles a0..a1 (0 = straight ahead, -Y), heights z0..z1;
    tilt leans the top edge outward (positive) by that many metres"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rows = []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg; d = Vector((math.sin(a), -math.cos(a), 0))
        rows.append((bm.verts.new(d * r + Vector((0, 0, z0))), bm.verts.new(d * (r + tilt) + Vector((0, 0, z1)))))
    for i in range(seg):
        bm.faces.new((rows[i][0], rows[i + 1][0], rows[i + 1][1], rows[i][1]))
    bm.to_mesh(me); bm.free(); o = obj(name, me, mat)
    if thick: s = o.modifiers.new("thick", 'SOLIDIFY'); s.thickness = thick; s.offset = 1.0
    for p in me.polygons: p.use_smooth = True
    return o


# ------------------------------------------------------------------ the shell: floor, walls, ceiling (a tight capsule ~2.2 m wide)
box("CP2_Floor", (2.4, 1.95, 0.04), (0, 0.18, -0.02), mat=DARK, bevel=0)                 # stays inside the hull
arc_strip("CP2_WallL", 1.12, math.radians(-150), math.radians(-62), 0.0, 1.85, HULL, tilt=-0.18, thick=0.03)
arc_strip("CP2_WallR", 1.12, math.radians(62), math.radians(150), 0.0, 1.85, HULL, tilt=-0.18, thick=0.03)
box("CP2_RearWall", (2.3, 0.05, 1.9), (0, 1.15, 0.95), mat=HULL)
me = bpy.data.meshes.new("CP2_Ceiling"); bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=16, y_segments=16, size=1.0)
for v in bm.verts: v.co = Vector((v.co.x * 1.1, v.co.y * 0.95 + 0.25, 1.92 - 0.12 * v.co.x ** 2))      # stops at the canopy head frame
bm.to_mesh(me); bm.free(); ce = obj("CP2_Ceiling", me, HULL)
# ------------------------------------------------------------------ the console: a wraparound desk in front of the seat
arc_strip("CP2_DeskTop", 0.52, math.radians(-78), math.radians(78), 0.70, 0.78, DASH, tilt=0.30, thick=0.03)    # sloped top toward the glass
arc_strip("CP2_DeskFace", 0.52, math.radians(-78), math.radians(78), 0.30, 0.70, DARK, thick=0.025)               # face toward the pilot
arc_strip("CP2_DeskBack", 0.83, math.radians(-80), math.radians(80), 0.55, 0.80, DARK, thick=0.02)               # under the glass
# ------------------------------------------------------------------ the canopy: three panes in heavy frames, curved, leaning back
CR = 0.86
for k, (a0, a1) in enumerate(((-72, -26), (-24, 24), (26, 72))):
    p = arc_strip(f"CP2_Pane{k}", CR + 0.02, math.radians(a0), math.radians(a1), 0.80, 1.62, GLASS, seg=24, tilt=0.42)
    p.visible_shadow = False                                                                                         # the sun comes in
for a in (-73, -25, 25, 73):                                                                                       # mullions
    d = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0))
    me = bpy.data.meshes.new("CP2_Mullion"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * 0.075, v.co.y * 0.09, v.co.z))
    bm.to_mesh(me); bm.free(); mu = obj(f"CP2_Mullion{a}", me, FRAME)
    base = d * (CR + 0.02) + Vector((0, 0, 0.80)); top = d * (CR + 0.44) + Vector((0, 0, 1.62))
    mu.location = (base + top) / 2; mu.rotation_mode = 'QUATERNION'
    mu.rotation_quaternion = (top - base).normalized().to_track_quat('Z', 'Y') @ Euler((0, 0, math.radians(-a))).to_quaternion()
    mu.scale = (1, 1, (top - base).length)
    b = mu.modifiers.new("bev", 'BEVEL'); b.width = 0.012; b.segments = 3
arc_strip("CP2_SillFrame", CR, math.radians(-75), math.radians(75), 0.76, 0.84, FRAME, thick=0.06)
arc_strip("CP2_HeadFrame", CR + 0.42, math.radians(-75), math.radians(75), 1.58, 1.70, FRAME, thick=0.08)
# ------------------------------------------------------------------ overhead switch panel (slopes down toward the pilot)
me = bpy.data.meshes.new("CP2_Overhead"); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=4, y_segments=4, size=0.5)
for v in bm.verts: v.co = Vector((v.co.x * 1.3, v.co.y * 0.9 - 0.18, 1.74 - 0.28 * (v.co.y + 0.5)))
bm.to_mesh(me); bm.free(); ov = obj("CP2_Overhead", me, DARK); ov.modifiers.new("thick", 'SOLIDIFY').thickness = 0.03
# ------------------------------------------------------------------ lights: window key (planet / sun), amber practicals, teal screen bounce, rim
def light(name, kind, loc, energy, color, size=0.2, rot=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind in ('AREA',): ld.size = size
    elif kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    o = bpy.data.objects.new(name, ld); col.objects.link(o); o.location = loc
    if rot: o.rotation_euler = rot
    return o
sun = bpy.data.lights.new("CP2_Sun", 'SUN'); sun.energy = 3.2; sun.color = (1.0, 0.88, 0.72); sun.angle = math.radians(1.2)
so = bpy.data.objects.new("CP2_Sun", sun); col.objects.link(so)
so.rotation_euler = (Vector((0.35, 0.85, -0.42)).normalized()).to_track_quat('-Z', 'Y').to_euler()      # low star light through the canopy
light("CP2_Fill", 'AREA', (0.0, -0.55, 1.25), 18, (0.75, 0.82, 0.95), size=0.9, rot=(math.radians(-80), 0, 0))   # soft fill off the glass
light("CP2_AmberL", 'POINT', (-0.55, -0.28, 0.82), 14, (1.0, 0.55, 0.18), size=0.05)
light("CP2_AmberR", 'POINT', (0.58, -0.25, 0.80), 12, (1.0, 0.55, 0.18), size=0.05)
light("CP2_TealDash", 'AREA', (0.0, -0.42, 0.72), 22, (0.35, 0.85, 0.95), size=0.5, rot=(math.radians(-70), 0, 0))
light("CP2_Rim", 'AREA', (-0.7, 0.75, 1.5), 28, (0.75, 0.82, 1.0), size=0.6, rot=(math.radians(-55), 0, math.radians(-135)))
light("CP2_Overhead", 'POINT', (0.0, 0.1, 1.68), 4, (1.0, 0.8, 0.6), size=0.15)
# ------------------------------------------------------------------ test cameras (7a MCU on the pilot, 7c OTS through the canopy)
for n, loc, tgt, lens in (("CP2_TestMCU", (0.42, -0.42, 1.0), (0.0, 0.0, 0.82), 35), ("CP2_TestOTS", (0.32, 0.62, 1.12), (-0.05, -1.4, 1.05), 28)):
    c = bpy.data.objects.new(n, bpy.data.cameras.new(n)); col.objects.link(c); c.data.lens = lens; c.location = loc
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
print("cockpit v2 shell:", len(col.objects), "objects")


# ================================================================== part 2: what makes it lived-in
def img_mat(name, path, emit=0.0, rough=0.4, alpha=False):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
    out = N.new("ShaderNodeOutputMaterial"); bs = N.new("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True)
    L(t.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = rough
    if emit:
        L(t.outputs["Color"], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = emit
    if alpha:
        L(t.outputs["Alpha"], bs.inputs["Alpha"])
    return m


def card(name, w, h, loc, normal, mat, up=Vector((0, 0, 1))):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((x * w / 2, y * h / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.verify()
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = c
    bm.to_mesh(me); bm.free(); o = obj(name, me, mat)
    o.location = loc; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(normal).normalized().to_track_quat('Z', 'Y')
    return o


def on_desk(a_deg, along=0.5):
    """a point on the sloped desk top at angle a (0 = ahead) and fraction along its slope, with its surface normal"""
    a = math.radians(a_deg); d = Vector((math.sin(a), -math.cos(a), 0))
    p = d * (0.52 + 0.30 * along) + Vector((0, 0, 0.70 + 0.08 * along + 0.032))
    n = Vector((0, 0, 0.30)) - d * 0.08; n = (Vector((0, 0, 1)) * 0.30 - d * 0.08).normalized()
    t = (d * 0.30 + Vector((0, 0, 0.08))).normalized(); n = t.cross(Vector((math.cos(a), math.sin(a), 0))).normalized()
    if n.z < 0: n = -n
    return p, n, d


def on_face(a_deg, z):
    a = math.radians(a_deg); d = Vector((math.sin(a), -math.cos(a), 0))
    return d * 0.505 + Vector((0, 0, z)), -d                       # facing the pilot


# screens: the nav (trajectory) centre-left, status right, signal far left, the clock far right, small number readouts
SCR = [("ui_traj", -14, 0.42, 0.22, 2.2), ("ui_status", 22, 0.30, 0.19, 1.8), ("ui_signal", -46, 0.24, 0.17, 1.6),
       ("clock_face", 48, 0.16, 0.16, 1.4)]
for name, a, w, h, e in SCR:
    p, n, d = on_desk(a, 0.55)
    bez = card(f"CP2_Bezel_{name}", w + 0.04, h + 0.04, p + n * 0.004, n, FRAME)
    sc_ = card(f"CP2_Screen_{name}", w, h, p + n * 0.008, n, img_mat(f"CP2_UI_{name}", f"{UI}/{name}.png", emit=e, rough=0.15))
    sc_.rotation_quaternion = sc_.rotation_quaternion @ Euler((0, 0, 0)).to_quaternion()
for k, a in enumerate((-30, -2, 30)):                              # small numeric readouts on the desk face
    p, n = on_face(a, 0.58)
    card(f"CP2_Bezel_num{k}", 0.13, 0.06, p + n * 0.003, n, FRAME)
    card(f"CP2_Num{k}", 0.11, 0.045, p + n * 0.006, n, img_mat(f"CP2_UI_num{k}", f"{UI}/ui_num{k % 3}.png", emit=2.0, rough=0.2))
# switch banks: toggles with metal bats, knobs, indicator lamps (emissive), on the desk face, overhead and side consoles
TOG = flat("CP2_Toggle", (0.72, 0.72, 0.74), rough=0.25, metal=1.0)
CAP = flat("CP2_Cap", (0.05, 0.05, 0.05), rough=0.6)
LAMPS = [flat(f"CP2_Lamp{k}", c, rough=0.3, emit=c, estr=s) for k, (c, s) in enumerate((((1.0, 0.45, 0.1), 6), ((0.2, 1.0, 0.45), 4),
                                                                                       ((1.0, 0.12, 0.08), 5), ((0.3, 0.8, 1.0), 4)))]
def toggle(name, base, normal, mat_bat=TOG):
    n = Vector(normal).normalized(); q = n.to_track_quat('Z', 'Y')
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.009, radius2=0.009, depth=0.008)
    bm.to_mesh(me); bm.free(); o = obj(name, me, CAP); o.location = base + n * 0.004; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q
    me2 = bpy.data.meshes.new(name + "_bat"); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.003, radius2=0.0045, depth=0.028)
    bm.to_mesh(me2); bm.free(); b = obj(name + "_bat", me2, mat_bat)
    tilt = Euler((math.radians(rnd.choice((-22, 22))), 0, 0)).to_quaternion()
    b.location = base + n * 0.02; b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = q @ tilt
def lamp(name, base, normal, kind):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.006)
    bm.to_mesh(me); bm.free(); o = obj(name, me, LAMPS[kind]); o.location = base + Vector(normal).normalized() * 0.003
for a in range(-70, 72, 7):                                        # a row of toggles and lamps along the desk face
    p, n = on_face(a, 0.47)
    toggle(f"CP2_TogF{a}", p, n)
    p2, n2 = on_face(a + 3, 0.40); lamp(f"CP2_LampF{a}", p2, n2, rnd.randrange(4))
for a in range(-66, 70, 11):                                       # knobs along the lower desk face
    p, n = on_face(a, 0.36)
    me = bpy.data.meshes.new("CP2_Knob"); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.016, radius2=0.013, depth=0.018)
    bm.to_mesh(me); bm.free(); kn = obj(f"CP2_Knob{a}", me, CAP); kn.location = p + n * 0.009; kn.rotation_mode = 'QUATERNION'; kn.rotation_quaternion = n.to_track_quat('Z', 'Y')
ovn = Vector((0, 0.28, -1)).normalized()                          # overhead panel normal (faces down / toward the pilot)
for i in range(14):
    for j in range(3):
        x = -0.55 + i * 0.085; y = -0.32 + j * 0.11
        z = 1.74 - 0.28 * ((y + 0.18) / 0.9 + 0.5) - 0.032
        if rnd.random() < 0.75: toggle(f"CP2_TogO{i}_{j}", Vector((x, y, z)), ovn)
        else: lamp(f"CP2_LampO{i}_{j}", Vector((x, y, z)), ovn, rnd.randrange(4))
# side consoles with their own switch plates and a small screen each
for side in (-1, 1):
    bx = box(f"CP2_SideConsole{side}", (0.28, 0.55, 0.55), (side * 0.78, -0.05, 0.42), rot=(0, 0, side * math.radians(-12)), mat=DARK, bevel=0.012)
    top = Vector((side * 0.78, -0.05, 0.70))
    for i in range(4):
        for j in range(3):
            toggle(f"CP2_TogS{side}_{i}_{j}", top + Vector((side * (0.06 * j - 0.06), 0.1 * i - 0.17, 0.0)), (0, 0, 1))
    card(f"CP2_SideScreen{side}", 0.16, 0.11, top + Vector((side * -0.02, 0.22, 0.004)), (0, 0, 1),
         img_mat(f"CP2_UI_side{side}", f"{UI}/ui_signal.png" if side < 0 else f"{UI}/ui_status.png", emit=1.4, rough=0.2))
# cable runs along the walls and ceiling: bundles of bezier tubes
CABLE = [flat("CP2_CableA", (0.03, 0.03, 0.03), rough=0.6), flat("CP2_CableB", (0.22, 0.06, 0.03), rough=0.5),
         flat("CP2_CableC", (0.05, 0.07, 0.1), rough=0.5)]
def cable(name, pts, r, mat):
    cv = bpy.data.curves.new(name, 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = r; cv.bevel_resolution = 3
    sp = cv.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cv); col.objects.link(o); cv.materials.append(mat); return o
for k in range(9):
    side = -1 if k < 5 else 1; off = (k % 5) * 0.025
    pts = [Vector((side * (0.98 - off * 0.3), 0.95, 0.15 + off)), Vector((side * (1.02 - off * 0.2), 0.3, 0.9 + off)),
           Vector((side * (0.9 - off * 0.2), -0.25, 1.6 + off * 0.5)), Vector((side * (0.55 + off), -0.35, 1.82)),
           Vector((side * (0.1 + off), 0.2, 1.86))]
    cable(f"CP2_Cable{k}", pts, 0.008 + 0.004 * (k % 3), CABLE[k % 3])
# the seat: a padded bucket with a headrest and a harness
seat = box("CP2_SeatBase", (0.62, 0.55, 0.16), (0, 0.18, 0.30), mat=LEATHER, bevel=0.05)
box("CP2_SeatBack", (0.66, 0.16, 0.85), (0, 0.50, 0.78), rot=(math.radians(-10), 0, 0), mat=LEATHER, bevel=0.06)
box("CP2_Headrest", (0.36, 0.14, 0.24), (0, 0.58, 1.30), rot=(math.radians(-10), 0, 0), mat=LEATHER, bevel=0.05)
box("CP2_SeatPost", (0.12, 0.12, 0.24), (0, 0.22, 0.11), mat=FRAME)
# arm pods: Naiwa's arms are short (shoulder to wrist 0.27 m, the belly is in the way), so everything he touches lives on
# two padded pods at hand height beside the seat (like a fighter's side consoles). Right pod: the family photo.
# Left pod: the brass globe clamp (7e; it bursts open in 9c).
POD_X0, POD_X1, POD_Y0, POD_Y1, POD_Z = 0.305, 0.445, -0.30, 0.14, 0.775
for side in (-1, 1):
    xc = side * (POD_X0 + POD_X1) / 2
    box(f"CP2_Pod{side}", (POD_X1 - POD_X0, POD_Y1 - POD_Y0, POD_Z - 0.30), (xc, (POD_Y0 + POD_Y1) / 2, (POD_Z + 0.30) / 2), mat=DARK, bevel=0.012)
    box(f"CP2_PodPad{side}", (POD_X1 - POD_X0 + 0.01, 0.14, 0.03), (xc, 0.07, POD_Z + 0.015), mat=LEATHER, bevel=0.012)   # elbow pad at the back
    for i in range(3):                                               # a short row of switches on the pod's outer flank
        toggle(f"CP2_TogP{side}_{i}", Vector((side * (POD_X1 + 0.001), -0.22 + 0.06 * i, 0.66)), (side, 0, 0))
    lamp(f"CP2_LampP{side}", Vector((side * (POD_X1 + 0.001), -0.04, 0.66)), (side, 0, 0), 1 if side > 0 else 0)
PHOTO_C = Vector((-0.368, -0.14, POD_Z + 0.0012)); PHOTO_N = Vector((0.0, 0.0, 1.0))                  # taped flat on the pod top
ph = card("CP2_Photo", 0.10, 0.074, PHOTO_C + PHOTO_N * 0.002, PHOTO_N, img_mat("CP2_PhotoMat", f"{G2}/01_family_photo.png", rough=0.35))
ph.rotation_quaternion = PHOTO_N.to_track_quat('Z', 'Y') @ Euler((0, 0, math.radians(90 - 8))).to_quaternion()   # long side along the pod
TAPE = flat("CP2_Tape", (0.85, 0.8, 0.62), rough=0.6, alpha=0.85)
for k, off in enumerate((Vector((0.0, 0.048, 0.0)), Vector((0.0, -0.048, 0.0)))):
    t_ = card(f"CP2_Tape{k}", 0.034, 0.016, PHOTO_C + PHOTO_N * 0.004 + off, PHOTO_N, TAPE)
    t_.rotation_quaternion = ph.rotation_quaternion @ Euler((0, 0, math.radians(90 + (7 if k else -5)))).to_quaternion()
# the brass globe clamp on the left pod: a ring the globe sits in (r 0.034 < globe r 0.045) and three hinged prongs that
# close over it (keyed in shots_act2_s7.py: CP2_ClampProng{k} rotation_euler.y, open +28 deg, closed solved there)
BRASS = flat("CP2_Brass", (0.75, 0.52, 0.22), rough=0.28, metal=1.0)
CLAMP_C = Vector((0.35, -0.07, POD_Z + 0.0675))                            # cradle on a brass post, inside his reach (wrist y >= -0.10)
POST_H = CLAMP_C.z - POD_Z
me = bpy.data.meshes.new("CP2_ClampPost"); bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.011, radius2=0.009, depth=POST_H)
bm.to_mesh(me); bm.free(); cp_ = obj("CP2_ClampPost", me, BRASS); cp_.location = CLAMP_C - Vector((0, 0, POST_H / 2))
for p_ in me.polygons: p_.use_smooth = True
me = bpy.data.meshes.new("CP2_ClampFoot"); bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.032, radius2=0.026, depth=0.010)
bm.to_mesh(me); bm.free(); cf_ = obj("CP2_ClampFoot", me, FRAME); cf_.location = Vector((CLAMP_C.x, CLAMP_C.y, POD_Z + 0.005))
cf_.modifiers.new("bev", 'BEVEL').width = 0.002
me = bpy.data.meshes.new("CP2_ClampBase"); bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=0.060, radius2=0.057, depth=0.006)
bm.to_mesh(me); bm.free(); cb_ = obj("CP2_ClampBase", me, FRAME); cb_.location = CLAMP_C + Vector((0, 0, 0.003))
cb_.modifiers.new("bev", 'BEVEL').width = 0.0015
me = bpy.data.meshes.new("CP2_ClampRing"); bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=0.036, radius2=0.034, depth=0.012)
bm.to_mesh(me); bm.free(); cr = obj("CP2_ClampRing", me, BRASS); cr.location = CLAMP_C + Vector((0, 0, 0.012))       # ring top at +0.018
cr.modifiers.new("thick", 'SOLIDIFY').thickness = 0.005
for p_ in me.polygons: p_.use_smooth = True
for k in range(3):
    a = k / 3 * 2 * math.pi + math.radians(30)
    me = bpy.data.meshes.new(f"CP2_ClampProng{k}"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * 0.006, v.co.y * 0.011, (v.co.z + 0.5) * 0.052))       # origin at the hinge
    bm.to_mesh(me); bm.free(); pr_ = obj(f"CP2_ClampProng{k}", me, BRASS, parent=cr)
    pr_.location = (math.cos(a) * 0.052, math.sin(a) * 0.052, -0.006); pr_.rotation_euler = (0, math.radians(30), a)   # hinges on the base rim
    b_ = pr_.modifiers.new("bev", 'BEVEL'); b_.width = 0.002; b_.segments = 2
# lap belt over the belly (shrinkwrapped onto Naiwa's body every frame) with a side buckle by his right hand
NWB = bpy.data.objects.get("Naiwa_Body")
STRAP = flat("CP2_Strap", (0.16, 0.13, 0.09), rough=0.7)
me = bpy.data.meshes.new("CP2_Belt"); bm = bmesh.new(); rows = []
for i in range(29):
    t = i / 28; a = math.radians(-100 + 200 * t)                       # from the right seat edge round the front to the left
    c = Vector((0.0, 0.09, 0.0)) + Vector((math.sin(a) * 0.36, -math.cos(a) * 0.36, 0.575 + 0.02 * math.cos(a)))
    rows.append((bm.verts.new(c + Vector((0, 0, -0.024))), bm.verts.new(c + Vector((0, 0, 0.024)))))
for i in range(28):
    bm.faces.new((rows[i][0], rows[i + 1][0], rows[i + 1][1], rows[i][1]))
bm.to_mesh(me); bm.free(); belt = obj("CP2_Belt", me, STRAP)
if NWB:
    sw = belt.modifiers.new("wrap", 'SHRINKWRAP'); sw.target = NWB; sw.wrap_method = 'NEAREST_SURFACEPOINT'; sw.offset = 0.006
sol = belt.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = 0.004; sol.offset = 1.0
belt.modifiers.new("sub", 'SUBSURF').levels = 1
for p_ in me.polygons: p_.use_smooth = True
buckle = box("CP2_Buckle", (0.05, 0.016, 0.05), Vector((-0.20, -0.15, 0.575)), mat=FRAME, bevel=0.004)
if NWB:
    k_ = buckle.constraints.new('SHRINKWRAP'); k_.target = NWB; k_.shrinkwrap_type = 'NEAREST_SURFACE'; k_.distance = 0.012
    k_.use_track_normal = True; k_.track_axis = 'TRACK_NEGATIVE_Y'
# the mission patch on the left wall
card("CP2_Patch", 0.16, 0.16, Vector((-0.97, 0.15, 1.12)), (1, 0.15, 0), img_mat("CP2_PatchMat", f"{G2}/03_mission_patch.png", rough=0.7))
print("cockpit v2 detail:", len(col.objects), "objects")
