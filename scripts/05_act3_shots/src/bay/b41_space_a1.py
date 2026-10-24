"""A1 (8 s), the bridge from Act 2's black hole: the giant (same map as the valley sky) fills the frame with its rings
nearly edge-on, a dark disc ringed with light that rhymes with the black hole we just left. The Lotus glides in huge
from behind the camera, turns toward the moon, lights its engines and pulls away; the camera pans with it and the blue
ocean moon slides into frame along the ring line: the Lotus ends as a speck of light in front of the moon's crescent.
Built in factory startup (own file work/space/space_a1.blend), CPU render so the GPU animatic queue is untouched.
env: TEST="1,36,72,..." (frames to render as stills), STEP (default 2), PCT, SPP, RENDER=1 writes work/bay/anim/A1/."""
import bpy, math, os, sys
from mathutils import Vector, Matrix, Euler, Quaternion
HERE = "~/Movies/NAIWA_BEYOND/src/bay"
exec(open(f"{HERE}/space_lib.py").read())
FPS = 24; DUR = 8.0; N = int(DUR * FPS)
STEP = int(os.environ.get("STEP", "2")); PCT = int(os.environ.get("PCT", "40")); SPP = int(os.environ.get("SPP", "32"))
sc = setup_scene(SPP, PCT, int(os.environ.get("THREADS", "8")))
stars(sc, gain=0.5)
# ---------------------------------------------------------------- the system (camera at the origin looking +Y)
RG = 2700.0; G = Vector((1800.0, 20000.0, 450.0)); GROT = (10.0, -12.0, 0.0)
S = Vector((1.0, 0.08, 0.6)).normalized()                       # toward the sun: upper right, slightly beyond the giant
sun(-S, energy=5.0)
GM = Euler([math.radians(a) for a in GROT]).to_matrix()
pole = GM @ Vector((0, 0, 1))
# storm placement: spin so the superstorm (lat 27.4 N, u 0.301 on the map) sits in the lit, visible part of the disc
c_dir = (-G).normalized()
lat = math.radians(27.4); az = 2 * math.pi * (0.5 - 0.301)
dir0 = Vector((math.cos(lat) * math.sin(az), math.cos(lat) * math.cos(az), math.sin(lat)))


def storm_world(s):
    return GM @ (Matrix.Rotation(-math.radians(s), 3, 'Z') @ dir0)


best = max(range(0, 360, 2), key=lambda s: min(storm_world(s).dot(c_dir) - 0.15, storm_world(s).dot(S) - 0.25))
SPIN0 = float(os.environ.get("SPIN", best))
g, ring, grim, spin = giant(G, RG, GROT, SPIN0, S)
print("storm spin", SPIN0, "storm.cam %.2f storm.sun %.2f" % (storm_world(SPIN0).dot(c_dir), storm_world(SPIN0).dot(S)))
# planet-shine on the foreground ship: warm light from the giant's lit face
shine = fill(-(G.normalized() * 0.7 + S * 0.3).normalized(), 0.12, (1.0, 0.86, 0.7))
# the moon: on the near side of the ring plane, front-left of the giant, 2.6 R out
cp = (c_dir - c_dir.dot(pole) * pole).normalized(); xl = Vector((-1, 0, 0)); lp = (xl - xl.dot(pole) * pole).normalized()
th = math.radians(50); MO = G + 2.6 * RG * (math.cos(th) * lp + math.sin(th) * cp).normalized()
moon, mrim = ocean_moon(MO, 0.086 * RG, S)
print("moon at", [round(v) for v in MO], "dist", round(MO.length))
# ---------------------------------------------------------------- the Lotus
root, burn = ship()
link_light_to(shine, [root] + list(root.children_recursive), "SPACE_ShipRecv")
dm = MO.normalized()
mspk = bpy.data.materials.new("SPACE_SpeckMat"); t = mspk.node_tree; t.nodes.clear()
e = t.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (1.0, 0.72, 0.42, 1); e.name = "E"
t.links.new(e.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
speck = sphere("SPACE_ShipSpeck", 1.0, mspk, 16); speck.visible_shadow = False; speck.parent = root
speck.location = (0, -7.9, 0.5)
# plume: a soft additive cone behind the hull (visible only while burning)
mpl = bpy.data.materials.new("SPACE_PlumeMat"); t = mpl.node_tree; t.nodes.clear(); Mn, Ln = t.nodes, t.links.new
tc = Mn.new("ShaderNodeTexCoord"); sx = Mn.new("ShaderNodeSeparateXYZ"); Ln(tc.outputs["Generated"], sx.inputs[0])
fall = Mn.new("ShaderNodeMapRange"); Ln(sx.outputs["Z"], fall.inputs["Value"]); fall.inputs["From Min"].default_value = 0.0; fall.inputs["From Max"].default_value = 1.0
lw = Mn.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.3
core = Mn.new("ShaderNodeMath"); core.operation = 'POWER'; Ln(lw.outputs["Facing"], core.inputs[0]); core.inputs[1].default_value = 1.6
inv = Mn.new("ShaderNodeMath"); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; Ln(core.outputs[0], inv.inputs[1])
mul = Mn.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; Ln(fall.outputs["Result"], mul.inputs[0]); Ln(inv.outputs[0], mul.inputs[1])
pk = Mn.new("ShaderNodeValue"); pk.name = "PlumeGain"; pk.outputs[0].default_value = 0.0
mul2 = Mn.new("ShaderNodeMath"); mul2.operation = 'MULTIPLY'; Ln(mul.outputs[0], mul2.inputs[0]); Ln(pk.outputs[0], mul2.inputs[1])
pc = Mn.new("ShaderNodeValToRGB"); Ln(fall.outputs["Result"], pc.inputs[0]); pe = pc.color_ramp.elements
pe[0].color = (1.0, 0.35, 0.10, 1); pe[1].color = (0.75, 0.85, 1.0, 1)
em = Mn.new("ShaderNodeEmission"); Ln(pc.outputs["Color"], em.inputs["Color"]); Ln(mul2.outputs[0], em.inputs["Strength"])
tr = Mn.new("ShaderNodeBsdfTransparent"); ad = Mn.new("ShaderNodeAddShader"); Ln(tr.outputs[0], ad.inputs[0]); Ln(em.outputs[0], ad.inputs[1])
Ln(ad.outputs[0], Mn.new("ShaderNodeOutputMaterial").inputs["Surface"])
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.25, radius2=1.5, depth=9.0, end_fill_type='NOTHING')
plume = bpy.context.active_object; plume.name = "SPACE_Plume"; plume.data.materials.append(mpl); plume.visible_shadow = False
plume.parent = root; plume.rotation_euler = (math.radians(90), 0, 0); plume.location = (0, -7.6 - 4.5, 0.45); plume.hide_render = True
for p_ in plume.data.polygons:
    p_.use_smooth = True
# ---------------------------------------------------------------- choreography
P0 = Vector((14.0, 20.0, -1.2))                                   # starts just outside frame right, a little below eye line


def heading(t):
    """the ship crosses in from the right heading 16 deg left of the moon line, then eases right onto it by 3.2 s
    (banked turn) and holds it"""
    k = min(1.0, t / 3.2); k = k * k * (3 - 2 * k)
    q_line = dm.to_track_quat('Y', 'Z')
    yaw = math.radians(-16) * (1 - k); roll = math.radians(12) * math.sin(math.pi * k)
    return q_line @ Quaternion((0, 0, 1), -yaw) @ Quaternion((0, 1, 0), roll)


def speed(t):
    return 7.0 + (0.0 if t < 3.0 else 46.0 * (t - 3.0) ** 2)


path = []; p = P0.copy(); dt = 1.0 / FPS / 4
for i in range(N * 4 + 1):
    t = i * dt
    if i % 4 == 0:
        path.append((p.copy(), heading(t)))
    p = p + (heading(t) @ Vector((0, 1, 0))) * speed(t) * dt


def glow_at(t):
    return 1.5 if t < 2.6 else 1.5 + 38.5 * min(1.0, (t - 2.6) / 0.7) ** 2


cam = bpy.data.objects.new("SPACE_Cam", bpy.data.cameras.new("SPACE_Cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.5; cam.data.clip_end = 200000; cam.data.sensor_width = 36.0; cam.rotation_mode = 'QUATERNION'


def ease(x):
    return x * x * (3 - 2 * x)


def aim(yaw, pitch):
    return Vector((math.sin(math.radians(yaw)) * math.cos(math.radians(pitch)), math.cos(math.radians(yaw)) * math.cos(math.radians(pitch)),
                   math.sin(math.radians(pitch))))


def pose_frame(f):
    t = (f - 1) / FPS; u = ease(min(1.0, max(0.0, (t - 0.8) / 6.6)))
    yaw = 11.0 + (-5.0 - 11.0) * u; pitch = 1.0 + (-3.0 - 1.0) * u
    yaw += 0.07 * math.sin(2 * math.pi * 0.31 * t + 0.4) + 0.04 * math.sin(2 * math.pi * 0.73 * t)     # operator float
    pitch += 0.05 * math.sin(2 * math.pi * 0.27 * t + 1.9) + 0.03 * math.sin(2 * math.pi * 0.61 * t + 0.7)
    cam.location = aim(yaw, pitch) * 25.0 * u                                          # slow push along the view
    cam.rotation_quaternion = aim(yaw, pitch).to_track_quat('-Z', 'Y')
    cam.data.lens = 50.0 + 8.0 * u
    pos, q = path[f - 1]; root.location = pos; root.rotation_mode = 'QUATERNION'; root.rotation_quaternion = q
    burn.outputs[0].default_value = glow_at(t)
    d = (pos - cam.location).length
    on = 0.0 if t < 2.8 else min(1.0, (t - 2.8) / 0.6)
    speck.scale = (max(1e-4, 0.0011 * d * on),) * 3
    mspk.node_tree.nodes["E"].inputs["Strength"].default_value = 60.0 * on
    mpl.node_tree.nodes["PlumeGain"].outputs[0].default_value = 3.0 * on
    spin.inputs["Rotation"].default_value = (0, 0, math.radians(SPIN0 + 1.2 * t / DUR))
    return t, d


sc.frame_start, sc.frame_end = 1, N
out_dir = os.environ.get("SHOT_OUT") or f"{R}/work/bay/anim/A1"; test_dir = f"{R}/work/space/test_a1"   # SHOT_OUT: the full-frame pass dir
if os.environ.get("TEST"):
    os.makedirs(test_dir, exist_ok=True)
    for f in [int(x) for x in os.environ["TEST"].split(",")]:
        f = max(1, min(N, f)); t, d = pose_frame(f); sc.frame_set(f)
        sc.render.filepath = f"{test_dir}/t{f:04d}.png"; bpy.ops.render.render(write_still=True)
        print("TEST", f, "t=%.2f ship dist %.0f m" % (t, d), flush=True)
if os.environ.get("RENDER"):
    os.makedirs(out_dir, exist_ok=True)
    for f in range(1, N + 1, STEP):
        if os.path.exists(f"{out_dir}/f{f:04d}.png"):
            continue
        pose_frame(f); sc.frame_set(f); sc.render.filepath = f"{out_dir}/f{f:04d}.png"; bpy.ops.render.render(write_still=True)
    print("ANIM A1", N, "frames", flush=True)
bpy.ops.wm.save_as_mainfile(filepath=f"{R}/work/space/space_a1.blend")
