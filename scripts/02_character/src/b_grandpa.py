"""Grandpa Naiwa: a second, independent copy of the rigged Naiwa (naiwa.blend), aged look. Collection GRANDPA."""
import bpy, math, random
from mathutils import Vector, Matrix
exec(open("~/Movies/NAIWA_BEYOND/src/b_common.py").read())
random.seed(8)
SRC = "~/Desktop/奶蛙3D模型/naiwa.blend"

if "GRANDPA" not in bpy.data.collections:
    before = set(bpy.data.collections.keys())
    with bpy.data.libraries.load(SRC, link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c == "Naiwa"]
    new = [c for c in bpy.data.collections if c.name not in before][0]
    new.name = "GRANDPA"
    for o in new.all_objects:
        o.name = o.name.split(".")[0].replace("Naiwa", "Grandpa")
G = bpy.data.collections["GRANDPA"]
rig = next(o for o in G.all_objects if o.type == 'ARMATURE')
body = next(o for o in G.all_objects if o.name.startswith("Grandpa_Body"))
rig.scale = (6.0, 6.0, 6.0)
rig.data.display_type = 'OCTAHEDRAL'

# aged skin: paler, greyer yellow; greyer olive hands/feet; belly creamier
src_m = body.active_material
gm = bpy.data.materials.get("Grandpa_Skin") or src_m.copy()
gm.name = "Grandpa_Skin"
for n in gm.node_tree.nodes:
    if n.type == 'MIX' and getattr(n, "data_type", "") == 'RGBA':
        for idx in (6, 7):
            s = n.inputs[idx]
            if s.is_linked:
                continue
            c = Vector(s.default_value[:3])
            lum = 0.3 * c.x + 0.59 * c.y + 0.11 * c.z
            grey = Vector((lum, lum, lum))
            c2 = c.lerp(grey, 0.14) * 0.88
            s.default_value = (*c2, 1)
body.active_material = gm
for o in G.all_objects:
    if o.type == 'MESH' and o is not body and o.name.startswith("Grandpa_Lid"):
        pass
# heavy lids at rest (half closed), keyable later
rig["blink.L"] = 0.38; rig["blink.R"] = 0.38

# hunch: spine and head lean forward a little (rest offset for every shot)
pb = rig.pose.bones
for bn, ang in (("spine", 9.0), ("head", 7.0)):
    p = pb[bn]; p.rotation_mode = 'QUATERNION'
    p.rotation_quaternion = (Matrix.Rotation(math.radians(ang), 4, 'X')).to_quaternion()

# whiskers: two long thin white strands drooping from the sides of the beak (bone-parented to head)
wm, nt, out = mat("Grandpa_Whisker")
bs = N(nt, "ShaderNodeBsdfPrincipled", (0, 0)); bs.inputs["Base Color"].default_value = (0.86, 0.84, 0.80, 1)
bs.inputs["Roughness"].default_value = 0.45; bs.inputs["Subsurface Weight"].default_value = 0.2
L(nt, bs.outputs[0], out.inputs[0])
for o in [o for o in G.objects if o.name.startswith("Grandpa_Whisker")]:
    bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()
head = pb["head"]
for sg, side in ((1, "L"), (-1, "R")):
    cu = bpy.data.curves.new(f"Grandpa_Whisker.{side}", 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 0.0007; cu.bevel_resolution = 2
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(3)
    # mm in model space (x6 later by the rig scale): from the beak corner outward and down
    pts = [(sg * 9.0, -30.0, 153.0), (sg * 17.0, -31.0, 149.0), (sg * 22.0, -27.0, 138.0), (sg * 21.0, -24.0, 124.0)]
    for i, (p_, co) in enumerate(zip(sp.bezier_points, pts)):
        p_.co = Vector(co) * 0.001; p_.handle_left_type = p_.handle_right_type = 'AUTO'
        p_.radius = 1.0 - 0.8 * i / 3
    cu.materials.append(wm)
    wo = bpy.data.objects.new(f"Grandpa_Whisker.{side}", cu); G.objects.link(wo)
    wo.parent = rig; wo.parent_type = 'BONE'; wo.parent_bone = "head"
    bpy.context.view_layer.update()
    # place in armature space (bone-parented objects sit at the bone tail; undo that)
    bm_ = rig.data.bones["head"]
    wo.matrix_parent_inverse = (bm_.matrix_local @ Matrix.Translation((0, bm_.length, 0))).inverted()

# walking stick: gnarled driftwood, bone-parented to the right hand
sm, nt, out = mat("Grandpa_Stick")
tc = N(nt, "ShaderNodeTexCoord", (-700, 0))
wv = N(nt, "ShaderNodeTexWave", (-500, 0), wave_type='BANDS', bands_direction='Z', in_Scale=6.0, in_Distortion=8.0, in_Detail=6.0)
L(nt, tc.outputs["Object"], wv.inputs["Vector"])
col = N(nt, "ShaderNodeMix", (-250, 0), data_type='RGBA', in_6=(0.18, 0.13, 0.08, 1), in_7=(0.42, 0.34, 0.24, 1)); L(nt, wv.outputs["Fac"], col.inputs[0])
bs = N(nt, "ShaderNodeBsdfPrincipled", (0, 0), in_Roughness=0.7); L(nt, col.outputs[2], bs.inputs["Base Color"])
bp = N(nt, "ShaderNodeBump", (-200, -250), in_Strength=0.5, in_Distance=0.002); L(nt, wv.outputs["Fac"], bp.inputs["Height"]); L(nt, bp.outputs[0], bs.inputs["Normal"])
L(nt, bs.outputs[0], out.inputs[0])
old = bpy.data.objects.get("Grandpa_Stick")
if old:
    bpy.data.objects.remove(old, do_unlink=True)
cu = bpy.data.curves.new("Grandpa_Stick", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.014; cu.bevel_resolution = 3
sp = cu.splines.new('BEZIER'); sp.bezier_points.add(4)
for i, p_ in enumerate(sp.bezier_points):
    z = 0.62 * (1 - i / 4)
    p_.co = (0.012 * math.sin(i * 1.7), 0.01 * math.cos(i * 2.3), z); p_.handle_left_type = p_.handle_right_type = 'AUTO'
    p_.radius = 1.15 if i == 0 else 1.0
cu.materials.append(sm)
st = bpy.data.objects.new("Grandpa_Stick", cu); G.objects.link(st)
st["note"] = "top at the grip (0,0,0.62) world-scaled; place with a Child Of to hand.R per shot"
print("grandpa ok:", [o.name for o in G.all_objects])
