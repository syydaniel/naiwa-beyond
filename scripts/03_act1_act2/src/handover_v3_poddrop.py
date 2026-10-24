"""Runs after handover_v3.py, handover_v3_elbows.py and handover_v3_clearance.py: rebuilds the empty pod's fall and
its seat on the evaluated terrain. Re-entrant from the held pod at 598. Keeps the existing visibility keys and other acts.
"""
import bpy, math
from mathutils import Vector
R='~/Movies/NAIWA_BEYOND'
exec(open(R+'/src/tools/handover_geometry.py').read())
sc=bpy.data.scenes['Dust'];bpy.context.window.scene=sc
sc.frame_set(598);bpy.context.view_layer.update()
pod=bpy.data.objects['DU_HeroLotus_Pod'];drop=bpy.data.objects['DU_HeroLotus_PodDrop']
release=pod.matrix_world.copy()
for fc in list(fc_of(drop)):
 if fc.data_path in ('location','rotation_euler','scale'):
  for k in reversed(list(fc.keyframe_points)):
   if 598<=k.co.x<=960:fc.keyframe_points.remove(k)
  fc.update()
sc.frame_set(599);drop.matrix_world=release;bpy.context.view_layer.update()
start=drop.location.copy();rot=drop.rotation_euler.copy();scale=drop.scale.copy()
ground=[bvh(*evaluated(bpy.data.objects[n])) for n in ['DU_Ground','DU_GroundFar']]
def gz(x,y):
 hits=[g.ray_cast(Vector((x,y,5)),Vector((0,0,-1)))[0] for g in ground]
 return max(p.z for p in hits if p is not None)
def floor_pose(f):
 t=min(1.,max(0.,(f-599)/23));drop.location=(start.x+.045*t,start.y+.015*t,0)
 drop.rotation_euler=(rot.x+1.9*smooth(t),rot.y+.95*smooth(t),rot.z)
 drop.scale=scale;bpy.context.view_layer.update();v,_=evaluated(drop)
 low=v[v[:,2]<v[:,2].min()+.03]
 return max(gz(p[0],p[1])-p[2] for p in low)+.0007
for f in range(599,627):
 sc.frame_set(f);floor=floor_pose(f);t=(f-599)/24
 if f<=608:height=max(floor,start.z-4.905*t*t)
 elif f<=614:height=floor+.032*math.sin(math.pi*(f-608)/6)
 elif f<=620:height=floor+.007*math.sin(math.pi*(f-614)/6)
 else:height=floor
 drop.location.z=height
 for path in ['location','rotation_euler','scale']:drop.keyframe_insert(path,frame=f)
for fc in fc_of(drop):
 if fc.data_path in ('location','rotation_euler','scale'):
  for k in fc.keyframe_points:
   if 599<=k.co.x<=626:k.interpolation='LINEAR'
  fc.update()
sc.frame_set(730);bpy.context.view_layer.update();v,_=evaluated(drop)
print('pod settled at',tuple(round(x,4) for x in drop.location),'minimum terrain gap',round(min(p[2]-gz(p[0],p[1]) for p in v),4))
