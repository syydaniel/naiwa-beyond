import bpy, numpy as np
from mathutils.bvhtree import BVHTree
D="~/naiwa_model_work"
me=bpy.data.objects["Naiwa_Body"].data; me.calc_loop_triangles()
V=[v.co.copy() for v in me.vertices]; T=[tuple(t.vertices) for t in me.loop_triangles]
b=BVHTree.FromPolygons(V,T,all_triangles=True)
h=[(i,j) for i,j in b.overlap(b) if i<j and not set(T[i])&set(T[j])]
bad=sorted({v for i,j in h for v in T[i]+T[j]})
np.save(D+"/selfx_verts.npy",np.array(bad,int))
print("SELFX",len(h),"verts",len(bad), [tuple(round(c*1000,1) for c in V[k]) for k in bad[:6]])
