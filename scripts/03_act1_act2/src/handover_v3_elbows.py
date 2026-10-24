"""Refine elbow arc on top of handover_v3.py, preserve wrist targets and object transforms.
Angle candidates prefer the previous elbow plane, body clearance, and <=45 degree wrist bend.
Keys every 6 frames (plus the performance's key frames), linear between the pole positions. Check the motion and
stills afterwards.
"""
import bpy,math,json
from mathutils import Vector
R='~/Movies/NAIWA_BEYOND';exec(open(R+'/src/actor.py').read());exec(open(R+'/src/tools/handover_geometry.py').read())
sc=bpy.data.scenes['Dust'];bpy.context.window.scene=sc
knots=sorted(set(range(156,761,6))|{321,408,438,446,463,470,476,488,493,501,507,513,521,522,528,536,540,547,550,561,572,578,590,598,619,640,650,668,700,760})
mods=[(m,m.show_viewport) for nm in ['Naiwa_Body','Grandpa_Body'] for m in bpy.data.objects[nm].modifiers if m.type=='SUBSURF']
rows=[]
try:
 for m,_ in mods:m.show_viewport=False
 for rig,mouth,side in [('Grandpa_Rig','Grandpa_Mouth','L'),('Naiwa_Rig','Naiwa_Mouth','R')]:
  a=Actor(rig,mouth);o=bpy.data.objects[rig.replace('_Rig','_Body')];gs=groups(o);ctrl=a.pb['elbow_pole.'+side];poses={}
  for f in knots:
   sc.frame_set(f);bpy.context.view_layer.update();poses[f]=a.world('elbow_pole.'+side).copy()
  for fc in fc_of(a.rig):
   if bone_name(fc)=='elbow_pole.'+side:
    for k in reversed(list(fc.keyframe_points)):
     if 156<=k.co.x<=760:fc.keyframe_points.remove(k)
    fc.update()
  prev_angle=None
  for f in knots:
   sc.frame_set(f);bpy.context.view_layer.update();v,p=evaluated(o);tor=part(v,p,gs,lambda s:s.startswith(('spine','hips','head')))
   sh=a.world('upper_arm.'+side);wr=a.world('hand.'+side);axis=(wr-sh).normalized();dn=Vector((0,0,-1));ref=(dn-axis*dn.dot(axis)).normalized();ref2=axis.cross(ref).normalized();old=poses[f]-sh
   old_angle=math.atan2(old.dot(ref2),old.dot(ref));anchor=old_angle if prev_angle is None else prev_angle
   best=None;order=[0]+[x for k in range(1,13) for x in [k,-k]]
   for k in order:
    ang=anchor+k*math.pi/12;pole=sh+.5*(ref*math.cos(ang)+ref2*math.sin(ang));M=ctrl.matrix.copy();M.translation=a.rig.matrix_world.inverted()@pole;ctrl.matrix=M;bpy.context.view_layer.update()
    v,p=evaluated(o);arm=part(v,p,gs,lambda s:s.endswith('.'+side) and s.startswith(('forearm','hand','f_')));hits=len(arm.overlap(tor));hw=a.world('hand.'+side);ht=a.world('hand.'+side,tail=True);el=a.world('forearm.'+side);flex=math.degrees((hw-el).angle(ht-hw))
    cost=hits*10+max(0,flex-45)*2+abs(k)*.3
    if best is None or cost<best[0]:best=(cost,hits,flex,ang,pole.copy())
    if hits==0 and flex<=45:break
   a.ctrl('elbow_pole.'+side,f,world=best[4]);prev_angle=best[3]
   rows.append({'frame':f,'rig':rig,'hits':best[1],'flex':round(best[2],1),'angle':round(math.degrees(best[3]),1)})
  print(rig,'knots',len(knots),'remaining contact knots',sum(1 for r in rows if r['rig']==rig and r['hits']),'max wrist flex',max(r['flex'] for r in rows if r['rig']==rig),flush=True)
  for fc in fc_of(a.rig):
   if bone_name(fc)=='elbow_pole.'+side:
    for k in fc.keyframe_points:
     if 156<=k.co.x<=760:k.interpolation='LINEAR'
    fc.update()
finally:
 for m,s in mods:m.show_viewport=s
json.dump(rows,open(R+'/work/handover_v3/elbow_refinement.json','w'),indent=2)
print('elbow refinement complete')
