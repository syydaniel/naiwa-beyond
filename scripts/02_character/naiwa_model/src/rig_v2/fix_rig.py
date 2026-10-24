"""Main rig pass for Naiwa, in place (runs after b_rig.py and weights.py, before repole.py and design_pose.py;
see rig_all.sh): fixed-length limbs, shoulder helpers, DQS, weights from weights.py.

* replaces the limb setup of b_rig.py: removes its MCH IK chains and the Stretch To / Copy Location on the limbs
* IK sits on the deform chain itself (forearm / shin, chain 2), use_stretch off, ik_stretch 0 on every bone
* limb bones inherit only uniform (volume) scale from their parents ('AVERAGE')
* shoulder_deform.L/R: hidden deform helper at the shoulder joint, takes 50 % of the upper arm rotation
* Rubber_Stretch (object custom prop, default 0 = fixed length): above 0 an IK limb may lengthen only while
  the target is out of reach, capped at 1.10 x length, cross section 1/sqrt(L) (volume kept)
* Armature modifier first, Preserve Volume (dual quaternion) on; Subdivision after it (no Mirror on this mesh)
* weights from weights.py (normalised, cleaned < 0.01, max 4 influences)
* skin shader: soft vinyl / silicone values (base colours untouched)

env WEIGHTS=<npz> picks the weight file (default weights_cur.npz)
"""
import bpy, math, os
import numpy as np
from mathutils import Vector

D = "~/naiwa_model_work"
WFILE = os.environ.get("WEIGHTS", f"{D}/weights_cur.npz")
rig = bpy.data.objects["Naiwa_Rig"]
body = bpy.data.objects["Naiwa_Body"]
arm = rig.data
SIDES = ("L", "R")
log = []


def activate(ob):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)


if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

# ------------------------------------------------------------------ 0. object transforms
for ob in (rig, body):
    if any(abs(s - 1) > 1e-6 for s in ob.scale) or ob.rotation_euler.to_matrix().to_4x4() != ob.rotation_euler.to_matrix().to_4x4().Identity(4):
        log.append(f"!! {ob.name} has scale {tuple(ob.scale)}")
    log.append(f"{ob.name}: scale {tuple(round(s, 4) for s in ob.scale)}, rot {tuple(round(r, 4) for r in ob.rotation_euler)}")

# ------------------------------------------------------------------ 1. remove limb drivers and constraints, reset the pose
if rig.animation_data:
    for fc in list(rig.animation_data.drivers):
        if "constraints[" in fc.data_path or ".scale" in fc.data_path:
            rig.animation_data.drivers.remove(fc)
for pb in rig.pose.bones:
    for c in list(pb.constraints):
        if c.type in ('STRETCH_TO', 'COPY_LOCATION', 'IK') or (c.type == 'COPY_ROTATION' and pb.name.startswith(("foot", "shoulder_deform"))):
            pb.constraints.remove(c)
    pb.ik_stretch = 0.0
    pb.scale = (1, 1, 1)
    pb.location = (0, 0, 0)
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.rotation_euler = (0, 0, 0)
arm.pose_position = 'REST'
bpy.context.view_layer.update()

# ------------------------------------------------------------------ 2. edit bones
activate(rig)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.edit_bones
for b in [b for b in eb if b.name.startswith("MCH-") or b.name.startswith("shoulder_deform")]:
    eb.remove(b)
for s in SIDES:
    ua = eb[f"upper_arm.{s}"]
    h = eb.new(f"shoulder_deform.{s}")
    h.head, h.tail, h.roll = ua.head.copy(), ua.head + (ua.tail - ua.head) * 0.5, ua.roll
    h.parent, h.use_connect, h.use_deform = eb[f"shoulder.{s}"], False, True
    for nm, at, par in ((f"MCH-arm_root.{s}", ua.head, f"shoulder.{s}"), (f"MCH-leg_root.{s}", eb[f"thigh.{s}"].head, "hips")):
        m = eb.new(nm)
        m.head, m.tail = at.copy(), at + Vector((0, 0, 0.006))
        m.parent, m.use_deform = eb[par], False
    # foot rides on the shin (no detached foot when the leg cannot reach)
    ft, sh = eb[f"foot.{s}"], eb[f"shin.{s}"]
    ft.parent = sh
    ft.use_connect = (sh.tail - ft.head).length < 1e-6
    for n in (f"upper_arm.{s}", f"forearm.{s}", f"hand.{s}", f"thigh.{s}", f"shin.{s}", f"foot.{s}", f"shoulder_deform.{s}"):
        eb[n].inherit_scale = 'AVERAGE'
    for n in (f"upper_arm.{s}", f"forearm.{s}", f"thigh.{s}", f"shin.{s}"):
        eb[n].bbone_segments = 1          # rigid limb segments: no curve stretch along the bone
bpy.ops.object.mode_set(mode='POSE')
pbs = rig.pose.bones
arm.pose_position = 'POSE'

# ------------------------------------------------------------------ 3. constraints
rig["Rubber_Stretch"] = 0.0
rig.id_properties_ui("Rubber_Stretch").update(
    min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=0.0,
    description="0 = fixed limb length (default). 1 = IK limbs may lengthen up to 1.10x when the target is out of "
                "reach; thickness follows 1/sqrt(L) so volume is kept")


def drive_prop(con, prop):
    dr = con.driver_add("influence").driver
    dr.type = 'AVERAGE'
    v = dr.variables.new(); v.name = "ik"; v.type = 'SINGLE_PROP'
    v.targets[0].id = rig; v.targets[0].data_path = f'["{prop}"]'


rest = {b.name: b.matrix.copy() for b in pbs}


def mat_err(names):
    return sum(sum(abs(x) for row in (pbs[n].matrix - rest[n]) for x in row) for n in names)


for s in SIDES:
    for up, lo, tgt, pole, prop, root in (("upper_arm", "forearm", "hand_ik", "elbow_pole", "ik_arm", "MCH-arm_root"),
                                          ("thigh", "shin", "leg_ik", "knee_pole", "ik_leg", "MCH-leg_root")):
        u, l = f"{up}.{s}", f"{lo}.{s}"
        ik = pbs[l].constraints.new('IK')
        ik.name = "IK"
        ik.target, ik.subtarget = rig, f"{tgt}.{s}"
        ik.pole_target, ik.pole_subtarget = rig, f"{pole}.{s}"
        ik.chain_count, ik.use_stretch, ik.use_tail = 2, False, True
        best = None
        for rng_ in (np.arange(-180, 180.1, 2.0), None):
            if rng_ is None:
                rng_ = np.arange(best[1] - 2, best[1] + 2.001, 0.02)
            for ang in rng_:
                ang = (ang + 180.0) % 360.0 - 180.0          # Blender clamps pole_angle to [-180, 180]
                ik.pole_angle = math.radians(ang)
                bpy.context.view_layer.update()
                e = mat_err([u, l])
                if best is None or e < best[0]:
                    best = (e, ang)
        ik.pole_angle = math.radians(best[1])
        drive_prop(ik, f"{prop}.{s}")
        log.append(f"IK {l}: pole {best[1]:.1f} deg, rest residual {best[0]:.6f}")
        # optional rubber stretch (Rubber_Stretch, default 0): IK only, capped at 1.10, volume kept
        reach = (arm.bones[u].length + arm.bones[l].length)
        for bn in (u, l):
            for axis in range(3):
                fc = pbs[bn].driver_add("scale", axis)
                dr = fc.driver
                dr.type = 'SCRIPTED'
                vd = dr.variables.new(); vd.name = "d"; vd.type = 'LOC_DIFF'
                vd.targets[0].id = rig; vd.targets[0].bone_target = f"{root}.{s}"
                vd.targets[1].id = rig; vd.targets[1].bone_target = f"{tgt}.{s}"
                vs = dr.variables.new(); vs.name = "sc"; vs.type = 'TRANSFORMS'
                vs.targets[0].id = rig; vs.targets[0].transform_type = 'SCALE_X'; vs.targets[0].transform_space = 'WORLD_SPACE'
                for nm, path in (("rs", '["Rubber_Stretch"]'), ("ik", f'["{prop}.{s}"]')):
                    v = dr.variables.new(); v.name = nm; v.type = 'SINGLE_PROP'
                    v.targets[0].id = rig; v.targets[0].data_path = path
                L = f"(1 + ik*(min(max(d/({reach:.6f}*sc), 1), 1 + 0.1*rs) - 1))"
                dr.expression = L if axis == 1 else f"1/sqrt({L})"
    # hand follows the hand control's rotation only in IK
    hcr = next(c for c in pbs[f"hand.{s}"].constraints if c.type == 'COPY_ROTATION')
    drive_prop(hcr, f"ik_arm.{s}")
    # foot follows the leg control's rotation in IK; shoulder helper = half of the upper arm rotation
    cr = pbs[f"foot.{s}"].constraints.new('COPY_ROTATION')
    cr.target, cr.subtarget = rig, f"leg_ik.{s}"
    cr.mix_mode, cr.target_space, cr.owner_space = 'REPLACE', 'WORLD', 'WORLD'
    drive_prop(cr, f"ik_leg.{s}")
    hc = pbs[f"shoulder_deform.{s}"].constraints.new('COPY_ROTATION')
    hc.name = "half_upper_arm"
    hc.target, hc.subtarget = rig, f"upper_arm.{s}"
    hc.mix_mode, hc.target_space, hc.owner_space = 'REPLACE', 'LOCAL', 'LOCAL'
    hc.influence = 0.5
bpy.context.view_layer.update()
drift = mat_err([n for n in rest if not n.startswith(("MCH", "shoulder_deform"))])
log.append(f"rest-pose drift after constraints: {drift:.6f}")
bad = [fc.data_path for fc in rig.animation_data.drivers if not fc.driver.is_valid]
simple = all(fc.driver.is_simple_expression for fc in rig.animation_data.drivers if fc.driver.type == 'SCRIPTED')
log.append(f"drivers: {len(rig.animation_data.drivers)}, invalid {bad}, all simple-expression (no python needed): {simple}")
bpy.ops.object.mode_set(mode='OBJECT')

# bone collections: helpers hidden with the mechanism bones
cols = arm.collections
mch = cols.get("MCH") or cols.new("MCH")
for b in arm.bones:
    if b.name.startswith(("MCH-", "shoulder_deform")):
        for c in list(b.collections):
            c.unassign(b)
        mch.assign(b)
mch.is_visible = False
for b in arm.bones:
    if not b.collections:
        (cols.get("Body") or cols.new("Body")).assign(b)

# ------------------------------------------------------------------ 4. weights
W = np.load(WFILE)
names, M = [str(n) for n in W["names"]], W["M"]
assert M.shape[1] == len(body.data.vertices), "weight file does not match the mesh"
body.vertex_groups.clear()
for k, nm in enumerate(names):
    assert nm in arm.bones, nm
    vg = body.vertex_groups.new(name=nm)
    w = M[k]
    idx = np.nonzero(w > 0)[0]
    for val in np.unique(np.round(w[idx], 4)):
        sel = idx[np.round(w[idx], 4) == val]
        vg.add(sel.tolist(), float(val), 'REPLACE')
activate(body)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
bpy.ops.object.vertex_group_clean(group_select_mode='ALL', limit=0.01, keep_single=True)
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
log.append(f"vertex groups: {len(body.vertex_groups)}")

# ------------------------------------------------------------------ 5. modifiers
mods = body.modifiers
am = next(m for m in mods if m.type == 'ARMATURE')
am.object = rig
am.use_deform_preserve_volume = True
am.use_vertex_groups, am.use_bone_envelopes = True, False
mods.move(mods.find(am.name), 0)
log.append("modifier stack: " + " -> ".join(f"{m.type}" for m in mods))

# ------------------------------------------------------------------ 6. skin shader: soft vinyl / silicone
skin = body.active_material
bs = next(n for n in skin.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def feeding_madd(sock):
    """the two MULTIPLY_ADD math nodes behind region_value(): (belly stage, olive stage)"""
    olive = sock.links[0].from_node
    belly = olive.inputs[2].links[0].from_node
    return belly, olive


bR, oR = feeding_madd(bs.inputs["Roughness"])
bR.inputs[2].default_value, bR.inputs[1].default_value, oR.inputs[1].default_value = 0.47, 0.0, -0.04
bS, oS = feeding_madd(bs.inputs["Subsurface Weight"])
bS.inputs[2].default_value, bS.inputs[1].default_value, oS.inputs[1].default_value = 0.05, 0.01, -0.01
bs.inputs["Metallic"].default_value = 0.0
bs.inputs["IOR"].default_value = 1.46
bs.inputs["Specular IOR Level"].default_value = 0.40
bs.inputs["Coat Weight"].default_value = 0.035
bs.inputs["Coat Roughness"].default_value = 0.38
bs.inputs["Sheen Weight"].default_value = 0.0
log.append("skin: roughness 0.47 (olive 0.43), IOR 1.46, spec 0.40, SSS 0.05 (belly 0.06), coat 0.035 / 0.38, sheen 0")

arm.pose_position = 'POSE'
print("\n".join(log))
