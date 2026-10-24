import bpy, numpy as np
D="~/naiwa_model_work"
b=bpy.data.objects["Naiwa_Body"]; me=b.data; nv=len(me.vertices)
co=np.empty(nv*3); me.vertices.foreach_get("co",co)
ed=np.empty(len(me.edges)*2,np.int64); me.edges.foreach_get("vertices",ed)
me.calc_loop_triangles()
tri=np.empty(len(me.loop_triangles)*3,np.int64); me.loop_triangles.foreach_get("vertices",tri)
nrm=np.empty(nv*3); me.vertices.foreach_get("normal",nrm)
def attr(n):
    a=np.empty(nv,np.float32); me.attributes[n].data.foreach_get("value",a); return a
vg={g.index:g.name for g in b.vertex_groups}
W=np.zeros((len(vg),nv),np.float32)
for v in me.vertices:
    for g in v.groups: W[g.group,v.index]=g.weight
rig=bpy.data.objects.get("Naiwa_Rig")
bones={bb.name:(np.array(bb.head_local)*1000,np.array(bb.tail_local)*1000) for bb in rig.data.bones} if rig else {"none":(np.zeros(3),np.zeros(3))}
np.savez(D+"/mesh_export.npz",co=co.reshape(-1,3)*1000,edges=ed.reshape(-1,2),tri=tri.reshape(-1,3),nrm=nrm.reshape(-1,3),
         dT=attr("dT"),dA=attr("dA"),dL=attr("dL"),W=W,names=np.array([vg[i] for i in range(len(vg))]),
         bnames=np.array(list(bones)),bh=np.array([v[0] for v in bones.values()]),bt=np.array([v[1] for v in bones.values()]))
print("exported",nv,len(me.edges),len(tri)//3, "world==identity:", b.matrix_world.is_identity if hasattr(b.matrix_world,'is_identity') else str(b.matrix_world), rig is None or rig.matrix_world==rig.matrix_world.Identity(4))
