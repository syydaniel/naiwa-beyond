"""Act 3 A2 re-entry, rendered from the Cockpit scene of the WORK COPY blend/a12_work.blend (in memory, nothing saved).
Takes the place of the 2D stand-in of inserts.py (re-used Act 2 shots, zero-g droplets included). 5 s, three beats:
  1  over his shoulder out of the canopy: the window is full of re-entry plasma, the cabin shudders     (CAM_7c, 48 f)
  2  the globe in his hand against the burning window; the water is thrown to one side of the glass   (CAM_7x5_seed, 36 f)
  3  his face, lit orange by the window, eyes wide; the light swells to white (into A3's sky)          (CAM_7a, 36 f)
World -> plasma (radial streaks flowing out from the nose direction), CP_WindowLight flickers orange, the zero-g drops
are hidden, the globe water becomes a GN volume-to-mesh body (sphere cut by a sloshing plane), camera shake rises.
env OUT (default work/bay/full/A2), PCT, TAA, BEATS="1,2,3", FRAMES (test: comma list of output frame numbers)."""
import bpy, math, os
from mathutils import Vector, Quaternion, noise
R = "~/Movies/NAIWA_BEYOND"
sc = bpy.data.scenes["Cockpit"]; bpy.context.window.scene = sc
for m in sc.timeline_markers:
    m.camera = None
OUT = os.environ.get("OUT", f"{R}/work/bay/full/A2"); os.makedirs(OUT, exist_ok=True)
sc.render.resolution_percentage = int(os.environ.get("PCT", "100"))
if os.environ.get("TAA"):
    sc.eevee.taa_render_samples = int(os.environ["TAA"])
BEATS = [(1, "CAM_7c", 1300, 48), (2, "CAM_7x5_seed", 1334, 36), (3, "CAM_7a", 1238, 36)]   # 7a: lids open from 1238 (blink at 1234-36)
ONLYB = [int(x) for x in os.environ.get("BEATS", "1,2,3").split(",")]
TESTF = [int(x) for x in os.environ["FRAMES"].split(",")] if os.environ.get("FRAMES") else None
FPS = 24


def upd(f):
    sc.frame_set(f); bpy.context.view_layer.update()


# ---- the window's outward direction (the POV camera looks straight out of it)
pov = bpy.data.objects["CAM_7x1_pov"]; upd(1340)
FWD = (pov.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()

# ---- 1. world: re-entry plasma, radial streaks flowing outward from the nose direction
w = sc.world; nt = w.node_tree; N, L = nt.nodes, nt.links.new
for n in list(N):
    N.remove(n)


def mth(op, a, b=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else L(x, n.inputs[i]))
    return n.outputs[0]


tc = N.new("ShaderNodeTexCoord")
nd = N.new("ShaderNodeVectorMath"); nd.operation = 'NORMALIZE'; L(tc.outputs["Generated"], nd.inputs[0])
fw = N.new("ShaderNodeCombineXYZ"); fw.inputs[0].default_value, fw.inputs[1].default_value, fw.inputs[2].default_value = FWD
dt = N.new("ShaderNodeVectorMath"); dt.operation = 'DOT_PRODUCT'; L(nd.outputs[0], dt.inputs[0]); L(fw.outputs[0], dt.inputs[1])
theta = mth('ARCCOSINE', dt.outputs["Value"])                                      # angle from the nose
side = N.new("ShaderNodeVectorMath"); side.operation = 'CROSS_PRODUCT'; L(nd.outputs[0], side.inputs[0]); L(fw.outputs[0], side.inputs[1])
sp = N.new("ShaderNodeSeparateXYZ"); L(side.outputs[0], sp.inputs[0])
phi = mth('ARCTAN2', sp.outputs["Z"], mth('ADD', sp.outputs["X"], mth('MULTIPLY', sp.outputs["Y"], 0.7)))
tv = N.new("ShaderNodeValue"); tv.name = "PLASMA_T"
fc = tv.outputs[0].driver_add("default_value"); fc.driver.type = 'SCRIPTED'; fc.driver.expression = "frame / 24.0"
cz = N.new("ShaderNodeCombineXYZ")
L(mth('MULTIPLY', phi, 3.2), cz.inputs["X"]); L(mth('SUBTRACT', mth('MULTIPLY', theta, 2.2), mth('MULTIPLY', tv.outputs[0], 5.5)), cz.inputs["Y"])
L(mth('MULTIPLY', tv.outputs[0], 0.8), cz.inputs["Z"])
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.4; nz.inputs["Detail"].default_value = 8.0
nz.inputs["Roughness"].default_value = 0.66; nz.inputs["Distortion"].default_value = 2.2; L(cz.outputs[0], nz.inputs["Vector"])
st = N.new("ShaderNodeMapRange"); L(nz.outputs["Fac"], st.inputs["Value"]); st.inputs["From Min"].default_value = 0.42; st.inputs["From Max"].default_value = 0.78
fade = N.new("ShaderNodeMapRange"); L(theta, fade.inputs["Value"]); fade.inputs["From Min"].default_value = 0.10; fade.inputs["From Max"].default_value = 0.55
fade.interpolation_type = 'SMOOTHSTEP'                                        # streaks only away from the nose
core = N.new("ShaderNodeMapRange"); L(theta, core.inputs["Value"]); core.inputs["From Min"].default_value = 0.15; core.inputs["From Max"].default_value = 1.6
core.inputs["To Min"].default_value = 1.0; core.inputs["To Max"].default_value = 0.0
cz2 = N.new("ShaderNodeVectorMath"); cz2.operation = 'SCALE'; L(nd.outputs[0], cz2.inputs[0]); cz2.inputs["Scale"].default_value = 3.0
nz2 = N.new("ShaderNodeTexNoise"); nz2.noise_dimensions = '4D'; nz2.inputs["Scale"].default_value = 2.5; nz2.inputs["Detail"].default_value = 6.0
L(cz2.outputs[0], nz2.inputs["Vector"]); L(mth('MULTIPLY', tv.outputs[0], 2.2), nz2.inputs["W"])
churn = mth('MULTIPLY', mth('SUBTRACT', nz2.outputs["Fac"], 0.5), 0.9)          # the boiling core
heat = mth('MINIMUM', 1.0, mth('ADD', mth('ADD', mth('MULTIPLY', core.outputs[0], 0.7), mth('MULTIPLY', core.outputs[0], churn)),
                                mth('MULTIPLY', mth('MULTIPLY', st.outputs[0], fade.outputs[0]), 0.7)))
ramp = N.new("ShaderNodeValToRGB"); L(heat, ramp.inputs["Fac"]); cr = ramp.color_ramp
cr.elements[0].position = 0.0; cr.elements[0].color = (0.02, 0.002, 0.004, 1)
cr.elements[1].position = 1.0; cr.elements[1].color = (1.0, 0.9, 0.7, 1)
for pos, col in ((0.28, (0.30, 0.02, 0.05, 1)), (0.5, (0.85, 0.16, 0.03, 1)), (0.72, (1.0, 0.45, 0.08, 1))):
    e = cr.elements.new(pos); e.color = col
gain = N.new("ShaderNodeValue"); gain.name = "PLASMA_GAIN"; gain.outputs[0].default_value = 6.0
lp = N.new("ShaderNodeLightPath")                                             # bright in the window, dim as light
vis = mth('ADD', 0.04, mth('MULTIPLY', lp.outputs["Is Camera Ray"], 0.96))
bg = N.new("ShaderNodeBackground"); L(ramp.outputs["Color"], bg.inputs["Color"])
L(mth('MULTIPLY', mth('MULTIPLY', gain.outputs[0], mth('ADD', 0.08, mth('POWER', heat, 1.6))), vis), bg.inputs["Strength"])
L(bg.outputs[0], N.new("ShaderNodeOutputWorld").inputs["Surface"])

# ---- 2. lights: the window light becomes the plasma's flicker; tunnel spots off; the zero-g drops are hidden
wl = bpy.data.objects["CP_WindowLight"]; wl.data.color = (1.0, 0.48, 0.16)
pk = bpy.data.objects.get("A2_PlasmaKey")
if pk is None:
    pk = bpy.data.objects.new("A2_PlasmaKey", bpy.data.lights.new("A2_PlasmaKey", 'AREA')); sc.collection.objects.link(pk)
pk.data.shape = 'DISK'; pk.data.size = 0.28; pk.data.color = (1.0, 0.40, 0.11); pk.data.use_shadow = True
for o in sc.objects:                                                            # the plasma is the key light: cabin lights dim
    if o.type == 'LIGHT' and o.name not in ("A2_PlasmaKey", "CP_WindowLight", "EYE_LIGHT_Cockpit"):
        if o.data.animation_data:
            o.data.animation_data_clear()
        o.data.energy *= 0.4
gpos = bpy.data.objects["GLOBE_ROOT.A2"].matrix_world.translation.copy()
pk.location = gpos + FWD * 1.1 + Vector((0, 0, 0.35)); pk.rotation_mode = 'QUATERNION'
pk.rotation_quaternion = (gpos - pk.location).to_track_quat('-Z', 'Y')
for n_ in ("TUN_L0", "TUN_L1", "CP2_WHLight"):
    o = bpy.data.objects.get(n_)
    if o:
        o.data.animation_data_clear(); o.data.energy = 0.0
for n_ in ("S9_DropCloud", "S9_Drop"):
    o = bpy.data.objects.get(n_)
    if o:
        o.animation_data_clear(); o.hide_render = True; o.hide_viewport = True

# ---- 3. the globe water: a GN volume -> mesh body, the sphere cut by a sloshing plane (gravity is back)
water = bpy.data.objects["GL_Water.A2"]; RW = max(water.dimensions) / 2 / max(water.scale)
ng = bpy.data.node_groups.new("A2_Slosh", 'GeometryNodeTree')
for nm, tp in (("Geometry", 'NodeSocketGeometry'),):
    ng.interface.new_socket(nm, in_out='INPUT', socket_type=tp); ng.interface.new_socket(nm, in_out='OUTPUT', socket_type=tp)
sN = ng.interface.new_socket("Normal", in_out='INPUT', socket_type='NodeSocketVector')
sD = ng.interface.new_socket("Level", in_out='INPUT', socket_type='NodeSocketFloat')
sT = ng.interface.new_socket("Time", in_out='INPUT', socket_type='NodeSocketFloat')
G, LG = ng.nodes, ng.links.new; gi = G.new("NodeGroupInput"); go = G.new("NodeGroupOutput")


def gm(op, a, b=None):
    n = G.new("ShaderNodeMath"); n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        (n.inputs[i].__setattr__("default_value", x) if isinstance(x, (int, float)) else LG(x, n.inputs[i]))
    return n.outputs[0]


# the full water sphere intersected with a box whose top face is the (tilted) water surface: a clean body, flat top
cube = G.new("GeometryNodeMeshCube"); cube.inputs["Size"].default_value = (0.2, 0.2, 0.2)
for k_ in ("Vertices X", "Vertices Y", "Vertices Z"):
    cube.inputs[k_].default_value = 2
al = G.new("FunctionNodeAlignRotationToVector"); al.axis = 'Z'; LG(gi.outputs["Normal"], al.inputs["Vector"])
off = G.new("ShaderNodeVectorMath"); off.operation = 'SCALE'; LG(gi.outputs["Normal"], off.inputs[0])
LG(gm('SUBTRACT', gi.outputs["Level"], 0.1), off.inputs["Scale"])
tg = G.new("GeometryNodeTransform"); LG(cube.outputs["Mesh"], tg.inputs["Geometry"]); LG(al.outputs[0], tg.inputs["Rotation"])
LG(off.outputs[0], tg.inputs["Translation"])
mb = G.new("GeometryNodeMeshBoolean"); mb.operation = 'INTERSECT'
LG(gi.outputs["Geometry"], mb.inputs["Mesh 2"]); LG(tg.outputs[0], mb.inputs["Mesh 2"])
sm = G.new("GeometryNodeSetShadeSmooth"); LG(mb.outputs[0], sm.inputs["Geometry"])
sma = G.new("GeometryNodeSetMaterial"); sma.inputs["Material"].default_value = water.data.materials[0]; LG(sm.outputs[0], sma.inputs["Geometry"])
LG(sma.outputs[0], go.inputs[0])
md = water.modifiers.new("slosh", 'NODES'); md.node_group = ng
ids = {it.name: it.identifier for it in ng.interface.items_tree if getattr(it, "in_out", "") == 'INPUT'}
groot = bpy.data.objects["GLOBE_ROOT.A2"]


def set_water(f, k):
    """k = shot-local seconds; the water is thrown toward the nose (deceleration), sloshing with the shudder"""
    t = f / FPS
    sl = Vector((math.sin(t * 17.0) * 0.18 + noise.noise(Vector((t * 3, 1, 0))) * 0.25, math.cos(t * 13.0) * 0.12, 0))
    up = Vector((0, 0, 1)); nw = (up + FWD * 0.55 + sl).normalized()
    nl = (groot.matrix_world.to_3x3().inverted() @ nw).normalized()
    mi = md.properties.inputs                                                   # (5.2: modifier inputs live here)
    getattr(mi, ids["Normal"]).value = tuple(nl); getattr(mi, ids["Level"]).value = -0.006 + 0.004 * math.sin(t * 9.0)
    getattr(mi, ids["Time"]).value = t
    water.update_tag()


# ---- 4. camera shake (rises through the shot) and the window flicker
def shake(cam, f, k, amp):
    t = f / FPS
    jx = noise.noise(Vector((t * 9.0, 0.3, 1.7))) + 0.3 * noise.noise(Vector((t * 23.0, 4.1, 0.2)))
    jy = noise.noise(Vector((t * 8.0, 2.3, 5.1))) + 0.3 * noise.noise(Vector((t * 21.0, 1.1, 3.2)))
    jr = noise.noise(Vector((t * 7.0, 6.3, 2.9)))
    q = Quaternion((1, 0, 0), math.radians(jy * amp)) @ Quaternion((0, 1, 0), math.radians(jx * amp)) @ Quaternion((0, 0, 1), math.radians(jr * amp * 0.6))
    return q


# ---- 5. render the beats into one 120-frame sequence
n_out = 0; total = sum(nf for _, _, _, nf in BEATS)
for bi, camn, f0, nf in BEATS:
    cam = bpy.data.objects[camn]; sc.camera = cam
    for j in range(nf):
        n_out += 1
        if bi not in ONLYB or (TESTF and n_out not in TESTF):
            continue
        p = f"{OUT}/f{n_out:04d}.png"
        if os.path.exists(p) and not TESTF:
            continue
        f = f0 + j
        for c_ in cam.constraints:                                             # the camera's own aim first ...
            c_.mute = False
        upd(f)
        k = (n_out - 1) / (total - 1)
        amp = 0.35 + 1.1 * k                                                   # degrees
        base = cam.matrix_world.copy()
        for c_ in cam.constraints:                                             # ... then the shake on top of it
            c_.mute = True
        q = shake(cam, f, k, amp)
        cam.rotation_mode = 'QUATERNION'
        loc, rot, scl = base.decompose()
        cam_q = rot @ q
        # write the shaken transform for this frame only (the camera's own animation is restored next frame by frame_set)
        cam.matrix_world = (__import__("mathutils").Matrix.LocRotScale(loc, cam_q, scl))
        fl = 0.72 + 0.30 * noise.noise(Vector((f * 0.32, 3.3, 0.7))) + 0.08 * math.sin(f * 0.95)   # ~6-8 Hz, no per-frame strobe
        wl.data.energy = (45.0 + 90.0 * k) * max(0.3, fl); pk.data.energy = (14.0 + 30.0 * k) * max(0.3, fl)
        N["PLASMA_GAIN"].outputs[0].default_value = (3.0 + 4.0 * k) * max(0.5, fl)
        set_water(f, k)
        bpy.context.view_layer.update()
        sc.render.filepath = p; bpy.ops.render.render(write_still=True, scene=sc.name)
        print("A2 frame", n_out, camn, f, flush=True)
# (the white-out of the last 12 frames: src/a12/a2_whiteout.py, system python)
print("A2 RENDER DONE", n_out, flush=True)
