import bpy
from mathutils.bvhtree import BVHTree
me=bpy.data.objects["Naiwa_Body"].data; me.calc_loop_triangles()
V=[v.co.copy() for v in me.vertices]; T=[tuple(t.vertices) for t in me.loop_triangles]
b=BVHTree.FromPolygons(V,T,all_triangles=True)
print("SELFX", sum(1 for i,j in b.overlap(b) if i<j and not set(T[i])&set(T[j])), len(V))
