# This is the version of arrival_9f.py the final 9f frames were rendered with.
"""9f '杀停' (the hard stop): the Lotus is spat out of the wormhole and stops dead in new, silent space.
Scene 'Arrival': the camera waits in the far universe, looking back at the throat (a ring of light that collapses behind
the ship). The ship bursts through at full speed, its forward thrusters flare, it stops hard 24 m from the lens with a
small overshoot; its sparks keep flying (inertia) and stream past the camera, then everything goes still. The far sky
(stars, the teal galaxy band) with GPT nebula 101 hanging in it. 1721-1792 (3 s) + 12-frame handles. Re-runnable."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
R_ = "~/Movies/NAIWA_BEYOND"; GEN = "~/Desktop/奶蛙_生图素材包/生成结果"
F0, F1, HD = 1721, 1792, 12
FS = 1736                                                     # the stop
sc = bpy.data.scenes.get("Arrival") or bpy.data.scenes.new("Arrival")
bpy.context.window.scene = sc
ap = bpy.data.scenes["Approach"]
sc.render.engine = ap.render.engine; sc.render.resolution_x, sc.render.resolution_y = 1920, 804; sc.render.fps = 24
sc.view_settings.view_transform = ap.view_settings.view_transform; sc.view_settings.look = ap.view_settings.look
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5; sc.eevee.taa_render_samples = 64; sc.eevee.use_raytracing = True
sc.frame_start, sc.frame_end = F0 - HD, F1 + HD
col = bpy.data.collections.get("ARRIVAL") or bpy.data.collections.new("ARRIVAL")
if col.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(col)
for o in list(col.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def new(name, data=None, parent=None):
    o = bpy.data.objects.new(name, data); col.objects.link(o)
    if parent: o.parent = parent
    return o


# far sky
w = bpy.data.worlds.get("W_Arrival") or bpy.data.worlds.new("W_Arrival"); w.use_nodes = True
nt = w.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links.new
tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.pi + 0.6)
import os
far_exr = f"{R_}/tex/sky_far_mw.exr"                                  # made with src/npy2exr.py from sky_far_mw.npy
env = N.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(far_exr, check_existing=True)
bg = N.new("ShaderNodeBackground"); out = N.new("ShaderNodeOutputWorld")
lp = N.new("ShaderNodeLightPath"); gm = N.new("ShaderNodeMapRange"); gm.inputs["To Min"].default_value = 0.4; gm.inputs["To Max"].default_value = 3.0
L(tc.outputs["Generated"], mp.inputs[0]); L(mp.outputs[0], env.inputs[0]); L(env.outputs[0], bg.inputs[0])
L(lp.outputs["Is Camera Ray"], gm.inputs[0]); L(gm.outputs[0], bg.inputs["Strength"]); L(bg.outputs[0], out.inputs[0])
sc.world = w
# the nebula (GPT 101) as a vast additive card 60 km away, up and to the left of the frame
neb = f"{GEN}/101_space_nebula_teal.png"
if os.path.exists(neb):
    me = bpy.data.meshes.new("AR_Nebula"); bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
    vs = [bm.verts.new((x * 0.5, 0, z * 0.5 * 2 / 3)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs)
    for l_, c_ in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l_[uvl].uv = c_
    bm.to_mesh(me); bm.free()
    mn = bpy.data.materials.get("AR_Nebula") or bpy.data.materials.new("AR_Nebula"); mn.use_nodes = True
    n2 = mn.node_tree; n2.nodes.clear(); o2 = n2.nodes.new("ShaderNodeOutputMaterial"); t2 = n2.nodes.new("ShaderNodeTexImage")
    t2.image = bpy.data.images.load(neb, check_existing=True); e2 = n2.nodes.new("ShaderNodeEmission"); tr = n2.nodes.new("ShaderNodeBsdfTransparent")
    ad = n2.nodes.new("ShaderNodeAddShader"); n2.links.new(t2.outputs["Color"], e2.inputs["Color"])
    tcn = n2.nodes.new("ShaderNodeTexCoord"); grd = n2.nodes.new("ShaderNodeTexGradient"); grd.gradient_type = 'SPHERICAL'
    mpn = n2.nodes.new("ShaderNodeMapping"); mpn.inputs["Location"].default_value = (-1.0, -1.0, 0); mpn.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    n2.links.new(tcn.outputs["UV"], mpn.inputs[0]); n2.links.new(mpn.outputs[0], grd.inputs[0])
    pwn = n2.nodes.new("ShaderNodeMath"); pwn.operation = 'POWER'; n2.links.new(grd.outputs["Fac"], pwn.inputs[0]); pwn.inputs[1].default_value = 1.5
    sgn = n2.nodes.new("ShaderNodeMath"); sgn.operation = 'MULTIPLY'; n2.links.new(pwn.outputs[0], sgn.inputs[0]); sgn.inputs[1].default_value = 0.55
    n2.links.new(sgn.outputs[0], e2.inputs["Strength"])                          # soft edges: no card border
    n2.links.new(e2.outputs[0], ad.inputs[0]); n2.links.new(tr.outputs[0], ad.inputs[1]); n2.links.new(ad.outputs[0], o2.inputs[0])
    mn.surface_render_method = 'BLENDED'; me.materials.append(mn)
    nb = new("AR_Nebula", me); nb.scale = (60000, 1, 60000); nb.location = (-26000, -52000, 14000)
    nb.rotation_euler = (0, 0, math.atan2(26000, 52000)); nb.visible_shadow = False
# sun-like key from the galaxy side, cool fill
key = new("AR_Key", bpy.data.lights.new("AR_Key", 'SUN')); key.data.energy = 2.4; key.data.color = (0.75, 0.88, 1.0)
key.rotation_euler = (Vector((0.5, 0.6, -0.62))).to_track_quat('-Z', 'Y').to_euler()
fill = new("AR_Fill", bpy.data.lights.new("AR_Fill", 'SUN')); fill.data.energy = 0.35; fill.data.color = (1.0, 0.8, 0.6)
fill.rotation_euler = (Vector((-0.6, -0.3, 0.4))).to_track_quat('-Z', 'Y').to_euler()
# the throat behind the ship: a ring of light collapsing to nothing
tor = bmesh.new(); bmesh.ops.create_circle(tor, cap_ends=False, segments=128, radius=1.0)
tme = bpy.data.meshes.new("AR_Ring"); tor.to_mesh(tme); tor.free()
rm = bpy.data.materials.get("AR_Ring") or bpy.data.materials.new("AR_Ring"); rm.use_nodes = True
n3 = rm.node_tree; n3.nodes.clear(); o3 = n3.nodes.new("ShaderNodeOutputMaterial"); e3 = n3.nodes.new("ShaderNodeEmission")
e3.inputs["Color"].default_value = (0.85, 0.9, 1.0, 1); n3.links.new(e3.outputs[0], o3.inputs[0]); tme.materials.append(rm)
ring = new("AR_Ring", tme); ring.rotation_euler = (math.pi / 2, 0, 0); ring.location = (0, -300.0, 0)
cv = ring.modifiers.new("skin", 'SKIN')
ring.modifiers.new("sub", 'SUBSURF').levels = 2
for sv in ring.data.skin_vertices[0].data: sv.radius = (0.04, 0.04)
for f, r, e in ((F0 - HD, 46.0, 9.0), (FS - 2, 40.0, 14.0), (FS + 6, 14.0, 45.0), (FS + 14, 0.5, 8.0), (FS + 16, 0.01, 0.0)):
    ring.scale = (r, r, r); ring.keyframe_insert("scale", frame=f)
    e3.inputs["Strength"].default_value = e; e3.inputs["Strength"].keyframe_insert("default_value", frame=f)
# the ship: +Y toward the camera (camera on +Y looking back); arrives at speed, stops dead with an overshoot
ship = new("AR_Ship"); ship.instance_type = 'COLLECTION'; ship.instance_collection = bpy.data.collections["SHIP2"]
V = 140.0 / 24.0
STOP = Vector((0.0, -6.0, -1.6))                                 # 24 m from the lens
for f in range(F0 - HD, F1 + HD + 1):
    if f <= FS - 3:
        p = STOP + Vector((0, -(FS - 3 - f) * V - 9.0, 0.0))
    elif f <= FS + 3:                                           # the brake: a sharp exponential stop
        t = (f - (FS - 3)) / 6.0; p = STOP + Vector((0, -9.0 * (1 - t) ** 3, 0))
    else:                                                       # overshoot and settle (the crew is thrown forward)
        t = f - (FS + 3); p = STOP + Vector((0, 0.9 * math.exp(-t / 5.0) * math.sin(t / 2.2), -0.25 * math.exp(-t / 6.0) * math.sin(t / 3.0)))
    ship.location = p; ship.keyframe_insert("location", frame=f)
    ship.rotation_euler = (math.radians(-2.0 + (3.0 * math.exp(-(f - FS) / 6.0) if f > FS else 0.0)), 0, math.radians(1.5))
    ship.keyframe_insert("rotation_euler", frame=f)
# forward thrusters at the brake: two jets of blue-white points spraying ahead from the nose RCS, and a flash of light
bs = bpy.data.objects.get("AR_RetroSpark")
if bs is None:
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.02); bme = bpy.data.meshes.new("AR_RetroSpark"); bm.to_mesh(bme); bm.free()
    mrs = bpy.data.materials.get("AR_RetroSparkM") or bpy.data.materials.new("AR_RetroSparkM"); mrs.use_nodes = True
    nn = mrs.node_tree; nn.nodes.clear(); oo = nn.nodes.new("ShaderNodeOutputMaterial"); ee = nn.nodes.new("ShaderNodeEmission")
    ee.inputs["Color"].default_value = (0.65, 0.85, 1.0, 1); ee.inputs["Strength"].default_value = 120.0; nn.links.new(ee.outputs[0], oo.inputs[0])
    bme.materials.append(mrs); bs = new("AR_RetroSpark", bme); bs.location = (0, 0, -10000)
for sg in (1, -1):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.12); rme = bpy.data.meshes.new(f"AR_RetroEm{sg}"); bm.to_mesh(rme); bm.free()
    re_ = new(f"AR_RetroEm{sg}", rme, ship); re_.location = (sg * 1.25, 8.4, 0.35); re_.show_instancer_for_render = False
    pm_ = re_.modifiers.new("retro", 'PARTICLE_SYSTEM'); ps_ = pm_.particle_system
    st_ = bpy.data.particles.get(f"AR_Retro{sg}") or bpy.data.particles.new(f"AR_Retro{sg}"); ps_.settings = st_
    st_.count = 1400; st_.frame_start = FS - 3; st_.frame_end = FS + 5; st_.lifetime = 14; st_.lifetime_random = 0.5
    st_.emit_from = 'VOLUME'; st_.normal_factor = 0.0; st_.object_factor = 1.0; st_.factor_random = 4.0
    st_.object_align_factor = (sg * 4.0, 26.0, 0.0)                    # forward (toward the lens), a little outward
    st_.effector_weights.gravity = 0.0; st_.drag_factor = 0.08; st_.render_type = 'OBJECT'; st_.instance_object = bs; st_.size_random = 0.8
    ps_.point_cache.use_disk_cache = True; ps_.point_cache.frame_start = F0 - HD; ps_.point_cache.frame_end = F1 + HD
    fl = new(f"AR_RetroFlash{sg}", bpy.data.lights.new(f"AR_RetroFlash{sg}", 'POINT'), ship); fl.location = (sg * 1.25, 9.2, 0.35)
    fl.data.color = (0.65, 0.85, 1.0); fl.data.shadow_soft_size = 0.3
    for f, e in ((F0 - HD, 0.0), (FS - 4, 0.0), (FS - 2, 2500.0), (FS + 3, 1200.0), (FS + 8, 0.0)):
        fl.data.energy = e; fl.data.keyframe_insert("energy", frame=f)
# the sparks keep going (inertia): a shower from the hull at the stop, carried forward past the camera
src = bpy.data.objects["SHIP2_Hull"]
em = new("AR_SparkEmitter", src.data.copy(), ship); em.show_instancer_for_render = False
spark = bpy.data.objects["TN_Spark"]
pm = em.modifiers.new("inertia_sparks", 'PARTICLE_SYSTEM'); ps = pm.particle_system
st = bpy.data.particles.get("AR_Sparks") or bpy.data.particles.new("AR_Sparks"); ps.settings = st
st.count = 5000; st.frame_start = FS - 6; st.frame_end = FS + 2; st.lifetime = 30; st.lifetime_random = 0.5
st.emit_from = 'FACE'; st.normal_factor = 1.5; st.object_factor = 1.0; st.factor_random = 3.0; st.effector_weights.gravity = 0.0
st.drag_factor = 0.02; st.render_type = 'OBJECT'; st.instance_object = spark; st.size_random = 0.8; st.use_rotations = False
ps.point_cache.use_disk_cache = True; ps.point_cache.frame_start = F0 - HD; ps.point_cache.frame_end = F1 + HD
# camera: waiting in the new space, a slow breath of movement, a jolt at the stop, then stillness
cam = new("CAM_9f", bpy.data.cameras.new("CAM_9f")); cd = cam.data
cd.lens = 32; cd.sensor_width = 36; cd.clip_start = 0.1; cd.clip_end = 200000.0
cd.dof.use_dof = True; cd.dof.aperture_fstop = 5.6; cd.dof.focus_object = ship
cam.rotation_mode = 'XYZ'
for f in range(F0 - HD, F1 + HD + 1):
    jolt = math.exp(-max(0, f - FS) / 4.0) * (1.0 if f >= FS else 0.0)
    sh = Vector((noise.noise(Vector((f * 0.8, 0, 0))), 0.0, noise.noise(Vector((0, 0, f * 0.85))))) * 0.25 * jolt
    cam.location = Vector((5.0, 18.0, 2.2)) + Vector((0.0, -0.02 * (f - F0), 0.0)) + sh
    tgt = Vector((0.0, -6.0, -1.0)) + Vector((0, -20.0, 0)) * max(0.0, min(1.0, (FS - f) / 15.0))
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
sc.camera = cam
for m_ in list(sc.timeline_markers): sc.timeline_markers.remove(m_)
mk = sc.timeline_markers.new("s9f", frame=F0); mk.camera = cam
cg = bpy.data.node_groups.get("COMP_Arrival") or bpy.data.node_groups.new("COMP_Arrival", 'CompositorNodeTree')
cg.nodes.clear()
if not any(s_.name == "Image" and s_.in_out == 'OUTPUT' for s_ in cg.interface.items_tree):
    cg.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
sc.compositing_node_group = cg; N2, L2 = cg.nodes, cg.links.new
rl = N2.new("CompositorNodeRLayers"); rl.scene = sc
gl = N2.new("CompositorNodeGlare"); gl.inputs["Type"].default_value = 'Bloom'; gl.inputs["Threshold"].default_value = 1.0
gl.inputs["Strength"].default_value = 0.6; gl.inputs["Size"].default_value = 0.8; L2(rl.outputs["Image"], gl.inputs["Image"])
st2 = N2.new("CompositorNodeGlare"); st2.inputs["Type"].default_value = 'Streaks'; st2.inputs["Threshold"].default_value = 4.0
st2.inputs["Strength"].default_value = 0.12; st2.inputs["Streaks"].default_value = 2; st2.inputs["Fade"].default_value = 0.9
L2(gl.outputs[0], st2.inputs["Image"]); go = N2.new("NodeGroupOutput"); L2(st2.outputs[0], go.inputs[0])
with bpy.context.temp_override(scene=sc):
    bpy.ops.ptcache.free_bake_all(); bpy.ops.ptcache.bake_all(bake=True)
print("arrival 9f: stop at", FS)
