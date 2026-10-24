"""Mesh rest = arms raised 35 deg (real armpit geometry). Default animation pose = the design pose:
move the arm IK controls (hand_ik, elbow_pole) down 35 deg about the shoulder joint, so with IK on the
arms hang exactly where the character design (preset B) has them."""
import bpy, math
from mathutils import Matrix, Vector
RAISE = 35.0
rig=bpy.data.objects["Naiwa_Rig"]; arm=rig.data
for o in bpy.context.view_layer.objects: o.select_set(False)
bpy.context.view_layer.objects.active=rig; rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb=arm.edit_bones
for s,sg in (("L",1),("R",-1)):
    J=eb[f"upper_arm.{s}"].head.copy()
    R=Matrix.Translation(J) @ Matrix.Rotation(math.radians(-RAISE),4,Vector((0,-sg,0))) @ Matrix.Translation(-J)
    for n in (f"hand_ik.{s}", f"elbow_pole.{s}"):
        b=eb[n]; b.matrix = R @ b.matrix
bpy.ops.object.mode_set(mode='OBJECT')
rig["arm_mesh_rest_raise_deg"]=RAISE
rig.id_properties_ui("arm_mesh_rest_raise_deg").update(description="mesh was built with the arms raised by this angle; IK controls rest at the design pose")
for s in "LR": rig[f"ik_arm.{s}"]=1.0
bpy.context.view_layer.update()
pb=rig.pose.bones
for s in "LR":
    ua=pb[f"upper_arm.{s}"]; v=ua.tail-ua.head
    print(s,"upper arm frontal angle", round(math.degrees(math.atan2(abs(v.x),-v.z)),2), "wrist", [round(x*1000,2) for x in pb[f"forearm.{s}"].tail])
