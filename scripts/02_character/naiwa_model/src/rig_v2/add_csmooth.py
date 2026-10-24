"""Corrective Smooth (delta mush) on the shoulder / elbow zones: removes compression folds, keeps rest detail."""
import bpy, numpy as np
rig=bpy.data.objects["Naiwa_Rig"]; arm=rig.data
body=bpy.data.objects["Naiwa_Body"]; me=body.data
P=np.array([v.co[:] for v in me.vertices])*1000
def sstep(e0,e1,x):
    t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
w=np.zeros(len(P))
for s in "LR":
    J=np.array(arm.bones[f"upper_arm.{s}"].head_local)*1000
    E=np.array(arm.bones[f"forearm.{s}"].head_local)*1000
    w=np.maximum(w, 1-sstep(22,32,np.linalg.norm(P-J,axis=1)))
    w=np.maximum(w, 1-sstep(9,14,np.linalg.norm(P-E,axis=1)))
vg=body.vertex_groups.get("joint_smooth") or body.vertex_groups.new(name="joint_smooth")
for val in np.unique(np.round(w,3)):
    if val<=0: continue
    idx=np.nonzero(np.round(w,3)==val)[0].tolist(); vg.add(idx,float(val),'REPLACE')
cs=body.modifiers.get("JointSmooth") or body.modifiers.new("JointSmooth",'CORRECTIVE_SMOOTH')
cs.vertex_group="joint_smooth"; cs.rest_source='ORCO'; cs.smooth_type='LENGTH_WEIGHTED'
cs.iterations=12; cs.factor=0.5; cs.scale=1.0; cs.use_only_smooth=False; cs.use_pin_boundary=False
mods=body.modifiers; mods.move(mods.find("JointSmooth"), 1)
print([m.type for m in mods], "verts in zone", int((w>0).sum()))
