"""C2 (6 s) underwater, low angle: ONE seed, the last seed of Act 1, sprouted in the globe (stem + two leaves) and
glowing gold like GL_Seed, sinks like a little shuttlecock (seed down, sprout up) through the shallow seep pool (0.45 m
deep at stage 0), lands in the mud with a small silt puff, and its glow answers with one slow pulse; above, the wavy
surface glows amber with the giant's light (Snell's window). A small separate scene (factory startup,
work/space/c2_seed_v2.blend), CPU, so the GPU queue is untouched. Physical-ish: terminal speed ~0.1 m/s with wobble;
green-brown water absorbs red fast; forward-scattering silt gives the light shafts.
env TEST="1,60,110", STEP (2), PCT, SPP, RENDER=1 -> work/bay/anim/C2/."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Euler
R = "~/Movies/NAIWA_BEYOND"
FPS = 24; DUR = 6.0; N = int(DUR * FPS)
STEP = int(os.environ.get("STEP", "2")); PCT = int(os.environ.get("PCT", "67")); SPP = int(os.environ.get("SPP", "48"))
sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = 'CYCLES'; sc.cycles.device = os.environ.get("DEVICE", "CPU"); sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get("THREADS", "6"))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 804, PCT
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -1.6; sc.cycles.volume_bounces = 1; sc.cycles.volume_step_rate = 2.0
w = bpy.data.worlds.new("C2_World"); sc.world = w; bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.02, 0.03, 0.03, 1); bg.inputs["Strength"].default_value = 1.0     # the pool walls: light only from above
rng = random.Random(4)


def mat(name, build):
    m = bpy.data.materials.new(name); t = m.node_tree; t.nodes.clear(); build(t.nodes, t.links.new, t); return m


# mud: displaced, dark olive-brown, wet sheen, a few pebbles and root threads
def mud_b(N, L, t):
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18.0; nz.inputs["Detail"].default_value = 12
    L(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); L(nz.outputs["Fac"], cr.inputs[0]); e = cr.color_ramp.elements; e[0].color = (0.035, 0.03, 0.018, 1); e[1].color = (0.11, 0.09, 0.05, 1)
    bs = N.new("ShaderNodeBsdfPrincipled"); L(cr.outputs["Color"], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.55
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4; L(nz.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], bs.inputs["Normal"])
    L(bs.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])


bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=220, size=4.0); mud = bpy.context.active_object; mud.name = "C2_Mud"
for v in mud.data.vertices:                                       # a bowl: the pool's bed rises away from the lens, no horizon
    v.co.z += 0.16 * ((v.co.x ** 2 + (v.co.y - 0.2) ** 2) / 1.6) ** 1.2
tx = bpy.data.textures.new("C2_MudDisp", 'CLOUDS'); tx.noise_scale = 0.05; dm = mud.modifiers.new("disp", 'DISPLACE'); dm.texture = tx; dm.strength = 0.012
mud.data.materials.append(mat("C2_MudMat", mud_b))
for p in mud.data.polygons:
    p.use_smooth = True


def peb_b(N, L, t):
    bs = N.new("ShaderNodeBsdfPrincipled"); bs.inputs["Base Color"].default_value = (0.12, 0.11, 0.09, 1); bs.inputs["Roughness"].default_value = 0.4
    L(bs.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])


pm = mat("C2_Pebble", peb_b)
for k in range(26):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rng.uniform(0.004, 0.02)); o = bpy.context.active_object
    o.location = (rng.uniform(-0.35, 0.35), rng.uniform(0.05, 0.7), 0.0); o.scale = (1, rng.uniform(0.6, 1.0), rng.uniform(0.4, 0.7)); o.data.materials.append(pm)
# the water surface seen from below: wavy glass, IOR 1.33 (total internal reflection outside Snell's window)
def surf_b(N, L, t):
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.name = "Drift"; L(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7.0; nz.inputs["Detail"].default_value = 4; L(mp.outputs[0], nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; L(nz.outputs["Fac"], bp.inputs["Height"])
    gl = N.new("ShaderNodeBsdfGlass"); gl.inputs["IOR"].default_value = 1.0 / 1.33; gl.inputs["Roughness"].default_value = 0.04
    gl.inputs["Color"].default_value = (1, 1, 1, 1); L(bp.outputs["Normal"], gl.inputs["Normal"])
    L(gl.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])


bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0, 0, 0.45)); surf = bpy.context.active_object; surf.name = "C2_Surface"
surf.data.materials.append(mat("C2_SurfMat", surf_b)); surf.visible_shadow = False            # glass would block the sun (no caustics)
# caustic gobo above the surface: a hidden plane whose shadow is a shimmering net of light lines (Voronoi edges)
def gobo_b(N, L, t):
    tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = '4D'; vo.feature = 'DISTANCE_TO_EDGE'; vo.name = "VO"
    vo.inputs["Scale"].default_value = 9.0; L(tc.outputs["Object"], vo.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); L(vo.outputs["Distance"], mr.inputs["Value"]); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 0.09
    tr = N.new("ShaderNodeBsdfTransparent"); df = N.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (0, 0, 0, 1)
    mx = N.new("ShaderNodeMixShader"); L(mr.outputs["Result"], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(df.outputs[0], mx.inputs[2])
    tr2 = N.new("ShaderNodeBsdfTransparent"); mx2 = N.new("ShaderNodeMixShader"); mx2.inputs[0].default_value = 0.55; L(tr2.outputs[0], mx2.inputs[1]); L(mx.outputs[0], mx2.inputs[2])
    L(mx2.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])


bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0, 0, 0.62)); gobo = bpy.context.active_object; gobo.name = "C2_Gobo"
gobo.data.materials.append(mat("C2_GoboMat", gobo_b)); gobo.visible_camera = False; gobo.visible_diffuse = False; gobo.visible_glossy = False
gobo.visible_transmission = False; gobo.visible_volume_scatter = False
# the water body: green-brown absorption + fine silt scattering (forward) -> soft shafts
def water_b(N, L, t):
    pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (0.45, 0.58, 0.42, 1); pv.inputs["Density"].default_value = 0.6
    pv.inputs["Anisotropy"].default_value = 0.8; pv.inputs["Absorption Color"].default_value = (0.25, 0.48, 0.30, 1)
    L(pv.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Volume"])


bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.4, 0.22)); wb = bpy.context.active_object; wb.name = "C2_Water"; wb.scale = (2.0, 2.4, 0.448)
wb.data.materials.append(mat("C2_WaterMat", water_b))
# what Snell's window shows: the dusk sky with the giant's amber glow (camera-only emitter above the surface)
def sky_b(N, L, t):
    """dusk sky seen through the rippled surface: violet to amber, cloud streaks, the giant as a warm bright disc"""
    tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sx.inputs[0])
    cr = N.new("ShaderNodeValToRGB"); L(sx.outputs["Y"], cr.inputs[0]); e = cr.color_ramp.elements
    e[0].color = (0.10, 0.09, 0.22, 1); e[1].color = (0.9, 0.50, 0.22, 1)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 8; nz.inputs["Distortion"].default_value = 1.2
    L(tc.outputs["Generated"], nz.inputs["Vector"])
    cl = N.new("ShaderNodeMapRange"); L(nz.outputs["Fac"], cl.inputs["Value"]); cl.inputs["From Min"].default_value = 0.45; cl.inputs["From Max"].default_value = 0.7
    mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; L(cl.outputs["Result"], mx.inputs[0]); L(cr.outputs["Color"], mx.inputs[6]); mx.inputs[7].default_value = (1.0, 0.82, 0.62, 1)
    dv = N.new("ShaderNodeVectorMath"); dv.operation = 'DISTANCE'; L(tc.outputs["Generated"], dv.inputs[0]); dv.inputs[1].default_value = (0.47, 0.62, 0.5)
    disc = N.new("ShaderNodeMapRange"); L(dv.outputs["Value"], disc.inputs["Value"]); disc.inputs["From Min"].default_value = 0.055; disc.inputs["From Max"].default_value = 0.045
    st = N.new("ShaderNodeMath"); st.operation = 'MULTIPLY_ADD'; L(disc.outputs["Result"], st.inputs[0]); st.inputs[1].default_value = 6.0; st.inputs[2].default_value = 1.4
    em = N.new("ShaderNodeEmission"); L(mx.outputs[2], em.inputs["Color"]); L(st.outputs[0], em.inputs["Strength"])
    L(em.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])


bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0, 0.6, 0.9)); skyp = bpy.context.active_object; skyp.name = "C2_SkyCard"
skyp.data.materials.append(mat("C2_SkyMat", sky_b)); skyp.visible_shadow = False; skyp.visible_diffuse = False; skyp.visible_volume_scatter = False
# the giant's light from above (amber) + a little cool sky
sun = bpy.data.objects.new("C2_Key", bpy.data.lights.new("C2_Key", 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 4.0; sun.data.color = (1.0, 0.72, 0.42); sun.data.angle = math.radians(3); sun.rotation_euler = (math.radians(18), math.radians(-12), math.radians(20))
# seeds: dark glossy ovoids with a pale tip
def seed_b(N, L, t):
    tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sx.inputs[0])
    mr = N.new("ShaderNodeMapRange"); L(sx.outputs["Z"], mr.inputs["Value"]); mr.inputs["From Min"].default_value = 0.85; mr.inputs["From Max"].default_value = 1.0
    mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; L(mr.outputs["Result"], mx.inputs[0]); mx.inputs[6].default_value = (0.05, 0.035, 0.025, 1); mx.inputs[7].default_value = (0.45, 0.38, 0.25, 1)
    bs = N.new("ShaderNodeBsdfPrincipled"); L(mx.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.25
    L(bs.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])


sm = mat("C2_SeedMat", seed_b)
def puff_b(N, L, t):
    pv = N.new("ShaderNodeVolumePrincipled"); pv.name = "PV"; pv.inputs["Color"].default_value = (0.42, 0.36, 0.24, 1); pv.inputs["Density"].default_value = 0.0
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 6; L(tc.outputs["Object"], nz.inputs["Vector"])
    gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = 'SPHERICAL'; L(tc.outputs["Object"], gr.inputs["Vector"])
    m1 = N.new("ShaderNodeMath"); m1.operation = 'MULTIPLY'; L(gr.outputs["Fac"], m1.inputs[0]); L(nz.outputs["Fac"], m1.inputs[1])
    vg = N.new("ShaderNodeValue"); vg.name = "Gain"
    m2 = N.new("ShaderNodeMath"); m2.operation = 'MULTIPLY'; L(m1.outputs[0], m2.inputs[0]); L(vg.outputs[0], m2.inputs[1]); L(m2.outputs[0], pv.inputs["Density"])
    L(pv.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Volume"])


# the seedling: the Act 1 seed (2 cm ovoid, dark brown, gold glow on its upper half) with its sprout
def seedg_b(N, L, t):
    tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sx.inputs[0])
    bs = N.new("ShaderNodeBsdfPrincipled"); bs.inputs["Base Color"].default_value = (0.09, 0.06, 0.03, 1); bs.inputs["Roughness"].default_value = 0.38
    mr = N.new("ShaderNodeMapRange"); L(sx.outputs["Z"], mr.inputs["Value"]); mr.inputs["From Min"].default_value = -0.2; mr.inputs["From Max"].default_value = 0.8
    gv = N.new("ShaderNodeValue"); gv.name = "Glow"; gv.outputs[0].default_value = 3.0
    m1 = N.new("ShaderNodeMath"); m1.operation = 'MULTIPLY'; L(mr.outputs[0], m1.inputs[0]); L(gv.outputs[0], m1.inputs[1])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.60, 0.22, 1); L(m1.outputs[0], em.inputs["Strength"])
    ad = N.new("ShaderNodeAddShader"); L(bs.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
    L(ad.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])


def sprout_b(N, L, t):
    bs = N.new("ShaderNodeBsdfPrincipled"); bs.inputs["Base Color"].default_value = (0.30, 0.62, 0.20, 1); bs.inputs["Roughness"].default_value = 0.45
    bs.inputs["Subsurface Weight"].default_value = 0.3; bs.inputs["Subsurface Radius"].default_value = (0.3, 0.6, 0.2)
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.75, 0.9, 0.35, 1); em.inputs["Strength"].default_value = 0.25
    ad = N.new("ShaderNodeAddShader"); L(bs.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
    L(ad.outputs[0], N.new("ShaderNodeOutputMaterial").inputs["Surface"])


SEEDM = mat("C2_SeedGlowMat", seedg_b); SPM = mat("C2_SproutMat", sprout_b)
root = bpy.data.objects.new("C2_Seedling", None); sc.collection.objects.link(root)
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=32, ring_count=16); sd = bpy.context.active_object; sd.name = "C2_Seed"
sd.scale = (0.0085, 0.0085, 0.0105); sd.data.materials.append(SEEDM); sd.parent = root
for p in sd.data.polygons:
    p.use_smooth = True
cu = bpy.data.curves.new("C2_Stem", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0011; cu.bevel_resolution = 3
spl = cu.splines.new('BEZIER'); spl.bezier_points.add(2)
for bp_, co in zip(spl.bezier_points, ((0, 0, 0.009), (0.003, 0.001, 0.020), (-0.002, 0.0, 0.031))):
    bp_.co = co; bp_.handle_left_type = bp_.handle_right_type = 'AUTO'
stem = bpy.data.objects.new("C2_Stem", cu); sc.collection.objects.link(stem); stem.parent = root; cu.materials.append(SPM)
for k, (rz, tilt) in enumerate(((0.0, 0.6), (math.pi, 0.5))):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=20, ring_count=10); lf = bpy.context.active_object; lf.name = f"C2_Leaf{k}"
    lf.scale = (0.0075, 0.0045, 0.0006); lf.rotation_euler = (tilt, 0, rz); lf.location = (-0.002 + 0.006 * math.cos(rz), 0.006 * math.sin(rz), 0.032)
    lf.data.materials.append(SPM); lf.parent = root
    for p in lf.data.polygons:
        p.use_smooth = True
glow = bpy.data.objects.new("C2_SeedLight", bpy.data.lights.new("C2_SeedLight", 'POINT')); sc.collection.objects.link(glow); glow.parent = root
glow.data.color = (1.0, 0.62, 0.25); glow.data.shadow_soft_size = 0.008; glow.data.energy = 0.06; glow.location = (0, 0, 0.004)
glow.visible_camera = False; glow.visible_glossy = False; glow.visible_transmission = False   # (a visible light ball otherwise)
LAND = Vector((0.0, 0.25, 0.010)); START = LAND + Vector((0.03, -0.02, 0.45)); T0, V = 0.5, 0.105
pm_ = mat("C2_Puff0", puff_b); bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=16, ring_count=8); pf = bpy.context.active_object; pf.name = "C2_Puff0"
pf.data.materials.append(pm_); pf.location = LAND; pf.scale = (1e-3,) * 3; pf.visible_shadow = False
cam = bpy.data.objects.new("C2_Cam", bpy.data.cameras.new("C2_Cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 24; cam.data.clip_start = 0.005; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0; cam.rotation_mode = 'QUATERNION'


def pose_frame(f):
    t = (f - 1) / FPS
    cam.location = Vector((0.02 - 0.01 * t / DUR, -0.25 + 0.03 * t / DUR, 0.035))   # on the bed, back far enough to see the
    tgt = Vector((0.0, 0.25, 0.22 - 0.07 * min(1, t / 4.8))); cam.rotation_quaternion = (tgt - cam.location).normalized().to_track_quat('-Z', 'Y')
    cam.data.lens = 20.0                                                               # whole fall, surface to mud
    surf.data.materials[0].node_tree.nodes["Drift"].inputs["Location"].default_value = (0.03 * t, 0.02 * t, 0.15 * t)
    gobo.data.materials[0].node_tree.nodes["VO"].inputs["W"].default_value = 0.35 * t
    dz = START.z - LAND.z; fall = V * max(0.0, t - T0)
    if t < T0:
        root.location = START + Vector((0, 0, 0.1)); root.hide_render = True
        for o_ in root.children:
            o_.hide_render = True
    else:
        root.hide_render = False
        for o_ in root.children:
            o_.hide_render = False
    if fall < dz:                                                   # a slow shuttlecock: seed down, sprout up, swaying
        k = fall / dz; ph = 1.3
        wob = 0.012 * math.sin(ph + 2.6 * (t - T0)) * (1 - 0.6 * k)
        root.location = START.lerp(LAND, k) + Vector((wob, 0.4 * wob, 0))
        root.rotation_euler = (0.35 * math.sin(ph + 2.2 * (t - T0)), 0.25 * math.cos(ph + 1.7 * (t - T0)), 0.6 * (t - T0))
        gl_, pulse = 3.0, 0.0; pm_.node_tree.nodes["Gain"].outputs[0].default_value = 0.0; pf.scale = (1e-3,) * 3
    else:
        root.location = LAND; tl = t - (T0 + dz / V)
        root.rotation_euler = (0.18, 0.12, 0.6 * (dz / V))            # settles, leaning a little
        r = 0.012 + 0.05 * (1 - math.exp(-tl * 1.6)); pf.scale = (r, r, r * 0.6); pf.location = LAND + Vector((0, 0, r * 0.35))
        pm_.node_tree.nodes["Gain"].outputs[0].default_value = 60.0 * math.exp(-tl * 0.9)
        pulse = math.exp(-((tl - 0.7) / 0.35) ** 2)                    # the seed answers: one slow pulse after landing
        gl_ = 3.0 + 9.0 * pulse
    SEEDM.node_tree.nodes["Glow"].outputs[0].default_value = gl_ * 0.4             # (strong emission reads cream under AgX)
    glow.data.energy = 0.06 + 0.5 * (gl_ - 3.0) / 9.0
    cam.data.dof.focus_distance = max(0.05, (root.location - cam.location).length)  # focus rides the seedling


sc.frame_start, sc.frame_end = 1, N
out_dir = os.environ.get("SHOT_OUT") or f"{R}/work/bay/anim/C2"; test_dir = f"{R}/work/space/test_c2"   # SHOT_OUT: the full-frame pass dir
if os.environ.get("TEST"):
    os.makedirs(test_dir, exist_ok=True)
    for f in [int(x) for x in os.environ["TEST"].split(",")]:
        pose_frame(f); sc.frame_set(f); sc.render.filepath = f"{test_dir}/t{f:04d}.png"; bpy.ops.render.render(write_still=True); print("TEST", f, flush=True)
if os.environ.get("RENDER"):
    os.makedirs(out_dir, exist_ok=True)
    for f in range(1, N + 1, STEP):
        if os.path.exists(f"{out_dir}/f{f:04d}.png"):
            continue
        pose_frame(f); sc.frame_set(f); sc.render.filepath = f"{out_dir}/f{f:04d}.png"; bpy.ops.render.render(write_still=True)
    print("ANIM C2", N, "frames", flush=True)
bpy.ops.wm.save_as_mainfile(filepath=f"{R}/work/space/c2_seed_v2.blend")
