"""re-solve pole angles with wrap-around; realign hand_ik / leg_ik with hand / foot (fresh edit session)"""
import bpy, math
import numpy as np
rig=bpy.data.objects["Naiwa_Rig"]; arm=rig.data; pb=rig.pose.bones
for o in bpy.context.view_layer.objects: o.select_set(False)
bpy.context.view_layer.objects.active=rig; rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb=arm.edit_bones
for s in "LR":
    h,c=eb[f"hand.{s}"],eb[f"hand_ik.{s}"]
    c.head=h.head.copy(); c.tail=h.head+(h.tail-h.head)*2.2; c.roll=h.roll
    f,c=eb[f"foot.{s}"],eb[f"leg_ik.{s}"]
    c.head=f.head.copy(); c.tail=f.head+(f.tail-f.head).normalized()*0.018; c.roll=f.roll
bpy.ops.object.mode_set(mode='POSE')
def err(names):
    bpy.context.view_layer.update()
    return sum(math.degrees(arm.bones[n].matrix_local.to_quaternion().rotation_difference(pb[n].matrix.to_quaternion()).angle) for n in names)
for s in "LR":
    for up,lo in (("upper_arm","forearm"),("thigh","shin")):
        ik=pb[f"{lo}.{s}"].constraints["IK"]; names=[f"{up}.{s}",f"{lo}.{s}"]
        best=None
        for ang in list(np.arange(-180,180,1.0)):
            ik.pole_angle=math.radians(ang); e=err(names)
            if best is None or e<best[0]: best=(e,ang)
        for ang in np.arange(best[1]-1.5,best[1]+1.5,0.01):
            a=(ang+180)%360-180; ik.pole_angle=math.radians(a); e=err(names)
            if e<best[0]: best=(e,a)
        ik.pole_angle=math.radians(best[1])
        print(f"{lo}.{s}: pole {best[1]:.2f}, rest error {best[0]:.4f} deg")
bpy.context.view_layer.update()
tot=0
for b in pb:
    q=arm.bones[b.name].matrix_local.to_quaternion().rotation_difference(b.matrix.to_quaternion())
    d=(b.head-arm.bones[b.name].head_local).length*1000
    if math.degrees(q.angle)>0.05 or d>0.01: print("  drift", b.name, round(math.degrees(q.angle),3),"deg", round(d,4),"mm")
bpy.ops.object.mode_set(mode='OBJECT')
