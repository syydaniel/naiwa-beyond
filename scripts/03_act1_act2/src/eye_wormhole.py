"""7d: the wormhole's lensed light in Naiwa's eye. The eye material looks the cockpit sky (the same Ellis-wormhole equirect
as W_Cockpit) up along the true reflection vector, enlarged x MAG around the wormhole's direction (the cornea minifies:
the usual VFX cheat so it reads in a CU), keeps only what is brighter than the stars (the Einstein rings, the far
galaxy) and adds it as emission weighted by the cornea Fresnel. Gated by a keyed gain: on only for 7d (and handles), so
Act 1 (same material) is untouched. Run after cockpit_space.py; re-runnable."""
import bpy, math
from mathutils import Vector
R_ = "~/Movies/NAIWA_BEYOND"
MAG, GAIN, THR = 3.0, 10.0, 0.06
F0, F1 = 1355, 1406
m = bpy.data.materials["Naiwa_Eye"]; nt = m.node_tree; N, L = nt.nodes, nt.links.new
out = next(n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
src_sock = out.inputs["Surface"].links[0].from_socket
if src_sock.node.name == "WHR_addsh":                       # re-run: the original shader feeds our add node
    src_sock = src_sock.node.inputs[0].links[0].from_socket
for n in [n for n in N if n.name.startswith("WHR_")]:
    N.remove(n)


def node(t, name, x, y, **kw):
    n = N.new(t); n.name = n.label = name; n.location = (x, y)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


X0, Y0 = out.location.x - 2600, out.location.y - 1400
tc = node("ShaderNodeTexCoord", "WHR_tc", X0, Y0)
rot = node("ShaderNodeVectorRotate", "WHR_rot", X0 + 200, Y0, rotation_type='Z_AXIS'); L(tc.outputs["Reflection"], rot.inputs["Vector"])
yaw = bpy.data.objects["SPACE_YAW"]
rot.inputs["Angle"].driver_remove("default_value")
fc = rot.inputs["Angle"].driver_add("default_value"); dr = fc.driver; dr.type = 'SCRIPTED'
v = dr.variables.new(); v.name = "yaw"; v.type = 'TRANSFORMS'; v.targets[0].id = yaw
v.targets[0].transform_type = 'ROT_Z'; v.targets[0].transform_space = 'WORLD_SPACE'; dr.expression = "pi - yaw"
D0 = Vector((0.0, math.cos(math.radians(3)), -math.sin(math.radians(3))))      # the wormhole in the lookup frame (Rz(pi) of WH_DIR)
sub = node("ShaderNodeVectorMath", "WHR_sub", X0 + 400, Y0, operation='SUBTRACT'); L(rot.outputs[0], sub.inputs[0]); sub.inputs[1].default_value = D0
sca = node("ShaderNodeVectorMath", "WHR_scale", X0 + 550, Y0, operation='SCALE'); L(sub.outputs[0], sca.inputs[0]); sca.inputs["Scale"].default_value = 1.0 / MAG
add = node("ShaderNodeVectorMath", "WHR_add", X0 + 700, Y0, operation='ADD'); L(sca.outputs[0], add.inputs[0]); add.inputs[1].default_value = D0
nrm = node("ShaderNodeVectorMath", "WHR_norm", X0 + 850, Y0, operation='NORMALIZE'); L(add.outputs[0], nrm.inputs[0])
exec(open(f"{R_}/src/wh_sky_group.py").read())
env = node("ShaderNodeGroup", "WHR_env", X0 + 1000, Y0); env.node_tree = wh_sky_group()   # the living sky (same as the world)
L(nrm.outputs[0], env.inputs[0])
thr = node("ShaderNodeVectorMath", "WHR_thr", X0 + 1250, Y0, operation='SUBTRACT'); L(env.outputs[0], thr.inputs[0])
thr.inputs[1].default_value = (THR, THR, THR)
mx = node("ShaderNodeVectorMath", "WHR_max", X0 + 1400, Y0, operation='MAXIMUM'); L(thr.outputs[0], mx.inputs[0]); mx.inputs[1].default_value = (0, 0, 0)
# only rays that leave the eye toward the canopy (the wormhole side): soft mask on the reflection's angle to D0
dt = node("ShaderNodeVectorMath", "WHR_dot", X0 + 400, Y0 - 250, operation='DOT_PRODUCT'); L(rot.outputs[0], dt.inputs[0]); dt.inputs[1].default_value = D0
msk = node("ShaderNodeMapRange", "WHR_mask", X0 + 600, Y0 - 250, interpolation_type='SMOOTHSTEP'); L(dt.outputs["Value"], msk.inputs["Value"])
msk.inputs["From Min"].default_value = 0.80; msk.inputs["From Max"].default_value = 0.95
fr = node("ShaderNodeFresnel", "WHR_fresnel", X0 + 600, Y0 - 450); fr.inputs["IOR"].default_value = 1.376
gain = node("ShaderNodeValue", "WHR_gain", X0 + 600, Y0 - 600)
m1 = node("ShaderNodeMath", "WHR_m1", X0 + 850, Y0 - 350, operation='MULTIPLY'); L(msk.outputs[0], m1.inputs[0]); L(fr.outputs[0], m1.inputs[1])
m2 = node("ShaderNodeMath", "WHR_m2", X0 + 1000, Y0 - 350, operation='MULTIPLY'); L(m1.outputs[0], m2.inputs[0]); L(gain.outputs[0], m2.inputs[1])
col = node("ShaderNodeVectorMath", "WHR_col", X0 + 1550, Y0, operation='SCALE'); L(mx.outputs[0], col.inputs[0]); L(m2.outputs[0], col.inputs["Scale"])
em = node("ShaderNodeEmission", "WHR_emit", X0 + 1700, Y0); L(col.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
ad = node("ShaderNodeAddShader", "WHR_addsh", out.location.x - 200, out.location.y - 200)
L(src_sock, ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], out.inputs["Surface"])
for f, val in ((1, 0.0), (F0 - 1, 0.0), (F0, GAIN), (F1, GAIN), (F1 + 1, 0.0)):
    gain.outputs[0].default_value = val; gain.outputs[0].keyframe_insert("default_value", frame=f)
ad_ = nt.animation_data
if ad_ and ad_.action:
    for l in ad_.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                for fc in cb.fcurves:
                    if "WHR_gain" in fc.data_path:
                        for k in fc.keyframe_points:
                            k.interpolation = 'CONSTANT'
print("eye wormhole reflection wired: MAG", MAG, "GAIN", GAIN, "frames", F0, F1)
