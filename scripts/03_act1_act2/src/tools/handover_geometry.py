import bpy, math, numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

def evaluated(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();co=np.zeros(len(m.vertices)*3);m.vertices.foreach_get('co',co);co=co.reshape(-1,3);M=np.array(e.matrix_world);w=co@M[:3,:3].T+M[:3,3];p=[tuple(x.vertices) for x in m.polygons];e.to_mesh_clear();return w,p

def groups(o):
 ns={g.index:g.name for g in o.vertex_groups};return [ns[max(v.groups,key=lambda g:g.weight).group] if v.groups else '' for v in o.data.vertices]

def bvh(v,p):return BVHTree.FromPolygons([Vector(x) for x in v],p)

def part(v,p,gs,pred):return bvh(v,[x for x in p if all(i<len(gs) and pred(gs[i]) for i in x)])

def qpose(u,n):
 u=Vector(u).normalized();n=Vector(n);n=(n-u*n.dot(u)).normalized();return Matrix((u,n.cross(u),n)).transposed().to_quaternion()

def un(q):
 m=q.to_matrix();return m.col[0].normalized(),m.col[2].normalized()

def smooth(t):return t*t*t*(t*(t*6-15)+10)

def fc_of(o):return [f for l in o.animation_data.action.layers for s in l.strips for c in s.channelbags for f in c.fcurves] if o.animation_data and o.animation_data.action else []

def bone_name(f):return f.data_path.split('"')[1] if f.data_path.startswith('pose.bones') else ''
