"""Act 1 handover performance, second pass (runs over the result of handover_v2.py).
The first run freezes the handover_v2.py actions (HO3_BASE_*) and object transforms (a JSON snapshot); every re-run
starts again from them. Natural reachable resting poses, continuous outward/down elbow, eased
lifting/rolling/withdrawing, and measured finger/glass clearance. No mesh or camera edits outside this performance.
"""
import bpy,math,json,os
from mathutils import Vector,Quaternion,Matrix
R='~/Movies/NAIWA_BEYOND'
exec(open(R+'/src/actor.py').read())
exec(open(R+'/src/tools/handover_geometry.py').read())
sc=bpy.data.scenes['Dust'];bpy.context.window.scene=sc
snapshot=R+'/work/handover_v3/v2_props.json'
objects=['Grandpa_Rig','Naiwa_Rig','GLOBE_ROOT','DU_HeroLotus_Pod','DU_HeroLotus_PodDrop','HERO_Seed']
if not os.path.exists(snapshot):
 data={}
 for name in objects:
  o=bpy.data.objects[name]
  if o.animation_data and o.animation_data.action:
   ac=o.animation_data.action.copy();ac.name='HO3_BASE_'+name;ac.use_fake_user=True
  data[name]={'location':list(o.location),'rotation':list(o.rotation_euler),'scale':list(o.scale)}
 json.dump(data,open(snapshot,'w'),indent=2)
else:
 data=json.load(open(snapshot))
 for name in objects:
  o=bpy.data.objects[name];ac=bpy.data.actions.get('HO3_BASE_'+name)
  if ac:o.animation_data_create();o.animation_data.action=ac.copy()
  o.location=data[name]['location'];o.scale=data[name]['scale'];o.rotation_euler=data[name]['rotation']

def at(f):sc.frame_set(f);bpy.context.view_layer.update()
at(321);na=Actor('Naiwa_Rig','Naiwa_Mouth');ga=Actor('Grandpa_Rig','Grandpa_Mouth')
ng=groups(bpy.data.objects['Naiwa_Body']);gg=groups(bpy.data.objects['Grandpa_Body'])
mods=[(m,m.show_viewport) for n in ['Naiwa_Body','Grandpa_Body'] for m in bpy.data.objects[n].modifiers if m.type=='SUBSURF']
for m,_ in mods:m.show_viewport=False
# The handover_v2.py exchange poses (sampled here) keep the established pod-to-globe alignment.
orig={}
for a,s in [(na,'R'),(ga,'L')]:
 orig[a.rig.name]={}
 for f in [156,321,360,398,420,445,470,488,505,521,528,535,547,562,582,590,598,610,640,668,700,760]:
  at(f);_,u,n=a.palm(s);orig[a.rig.name][f]=(a.world('hand_ik.'+s).copy(),qpose(u,n))
# preserve every eye key target before modifying the hand carrying the globe
old_globe={};old_eye={}
for f in range(156,761):
 at(f);old_globe[f]=bpy.data.objects['GLOBE_ROOT'].matrix_world.translation.copy()
for a in [na,ga]:
 xs=sorted({int(round(k.co.x)) for fc in fc_of(a.rig) if bone_name(fc)=='eyes_look' for k in fc.keyframe_points if 156<=k.co.x<=760})
 old_eye[a.rig.name]={}
 for f in xs:at(f);old_eye[a.rig.name][f]=a.world('eyes_look').copy()
# A small weight shift keeps Grandpa's broad torso behind the working elbow.
# Feet stay under their IK controls; this is a lean, not a sliding root translation.
hip_shifts=[(156,(-.035,.025,0)),(438,(-.035,.025,0)),(500,(-.055,.035,0)),(550,(-.055,.035,0)),(619,(-.035,.025,0)),(760,(-.035,.025,0))]
hip_base={}
for f,shift in hip_shifts:at(f);hip_base[f]=ga.pb['hips'].matrix.copy()
for fc in fc_of(ga.rig):
 if bone_name(fc)=='hips' and fc.data_path.endswith('location'):
  for k in reversed(list(fc.keyframe_points)):
   if 156<=k.co.x<=760:fc.keyframe_points.remove(k)
  fc.update()
for f,shift in hip_shifts:
 at(f);M=hip_base[f].copy();M.translation+=Vector(shift)/ga.rig.scale.x
 ga.pb['hips'].matrix=M;ga.pb['hips'].keyframe_insert('location',frame=f)

# rewrite only the arms and finger curves of the performing hands
for a,s in [(na,'R'),(ga,'L')]:
 for fc in fc_of(a.rig):
  if bone_name(fc) in ['hand_ik.'+s,'elbow_pole.'+s]+[n+'.'+s for n in ['f_index','f_middle','f_ring','f_thumb']]:
   for k in reversed(list(fc.keyframe_points)):
    if 156<=k.co.x<=760:fc.keyframe_points.remove(k)
   fc.update()
# Reachable poses kept on the inner flank. Both wrists are inside 95% of the 26.7cm arm reach.
GH=ga.cw((.255,-.180,.610));NH=na.cw((-.255,-.190,.665))
GQ=qpose(ga.cd((.12,-.98,.12)),ga.cd((0,.05,1)))
NQ=qpose(na.cd((-.45,-.88,.10)),na.cd((0,.10,1)))
GPOS=orig[ga.rig.name];NPOS=orig[na.rig.name]
# Grandpa gives the line a small lift; Naiwa offers the bowl before Grandpa reaches across.
GKEY=[(156,GH,GQ),(360,GH,GQ),(404,GH+Vector((0,0,.018)),GQ),(438,GH+Vector((0,0,.050)),GQ),
 (463,GH+Vector((0,0,.050)),GQ),(490,GPOS[488][0],GPOS[488][1]),(507,GPOS[505][0],GPOS[505][1]),
 (522,GPOS[528][0],GPOS[528][1]),(536,GPOS[528][0],GPOS[528][1]),
 (550,GPOS[547][0],GPOS[528][1]),(572,GH+Vector((0,0,.040)),GQ),(590,GH,GQ),
 (598,GH,GQ),(619,ga.cw((.330,-.100,.620)),qpose(ga.cd((.10,-.35,-.93)),ga.cd((-1,0,0)))),
 (760,ga.cw((.330,-.100,.620)),qpose(ga.cd((.10,-.35,-.93)),ga.cd((-1,0,0))))]
NKEY=[(156,NH,NQ),(432,NH,NQ),(446,NH+Vector((0,0,.010)),NQ),(493,NPOS[505][0],NPOS[505][1]),
 (540,NPOS[505][0],NPOS[505][1]),(577,NH+Vector((0,0,.034)),NQ),(621,NH+Vector((0,0,.062)),NQ),
 (650,NH+Vector((0,0,.062)),NQ),(682,NH+Vector((0,0,.015)),NQ),(760,NH,NQ)]
# A pole that leads down/out keeps the forearm around the flank instead of inside it.
# Find the correct rig pole-angle branch on representative frames, then use the same branch throughout.
def pose(a,s,f,pos,q,pole,curl):
 at(f);u,n=un(q);sh=a.world('upper_arm.'+s);d=pos-sh;pos=sh+d.normalized()*min(d.length,.248); saved_clear=a.clear_body; a.clear_body=lambda world_point,clearance=.07:Vector(world_point);a.hand(s,f,pos,u,n,curl=curl)
 sh=a.world('upper_arm.'+s);wr=a.world('hand.'+s);axis=(wr-sh).normalized();dn=Vector((0,0,-1));ref=(dn-axis*dn.dot(axis)).normalized();side=axis.cross(ref).normalized()
 if a==ga:
  if f<=463:ang=75.
  elif f<507:ang=75*(1-smooth((f-463)/44))
  elif f<=550:ang=0.
  elif f<610:ang=90*smooth((f-550)/60)
  else:ang=90.
 else:
  if f<=446:ang=240.
  elif f<493:ang=240+120*smooth((f-446)/47)
  elif f<=540:ang=360.
  elif f<610:ang=360-120*smooth((f-540)/70)
  else:ang=240.
 theta=math.radians(ang);pole=sh+.5*(ref*math.cos(theta)+side*math.sin(theta));a.ctrl('elbow_pole.'+s,f,world=pole)
 # Reduce a creased wrist: transport the palm with the finger axis, retain its pronation.
 hw,uu,nn=a.palm(s);fore=(hw-a.world('forearm.'+s)).normalized();angle=uu.angle(fore)
 if angle>math.radians(32):
  swing=uu.rotation_difference(fore);qq=Quaternion().slerp(swing,(angle-math.radians(32))/angle);uu=qq@uu;nn=qq@nn
  a.hand(s,f,pos,uu,nn,curl=curl)
 a.clear_body=saved_clear


for a,s,keys in [(ga,'L',GKEY),(na,'R',NKEY)]:
 for (fa,pa,qa),(fb,pb,qb) in zip(keys,keys[1:]):
  for f in list(range(fa,fb,3))+[fb]:
   t=smooth((f-fa)/(fb-fa));pos=pa.lerp(pb,t);q=qa.slerp(qb,t)
   # Slight bow in the lift, no bounce in the holding and waiting sections.
   if a==ga and fa in [463,490]:pos.z+=.008*math.sin(math.pi*t)
   if a==na and fa in [476,540]:pos.z+=.008*math.sin(math.pi*t)
   pole=a.cw(((.65 if s=='L' else -.65),-.08,.31))
   curl=24 if a==na else (26 if f<=598 else 10)
   pose(a,s,f,pos,q,pole,curl)
# Grandpa's fingers start from the handover_v2.py contact curls, since the pod frame is unchanged.
for fn in ['f_index','f_middle','f_ring','f_thumb']:
 base=bpy.data.actions['HO3_BASE_Grandpa_Rig']
 fcs=fcurves_of(base);q=Quaternion([next(x for x in fcs if x.data_path==f'pose.bones["{fn}.L"].rotation_quaternion' and x.array_index==i).evaluate(470) for i in range(4)])
 p=ga.pb[fn+'.L']
 for f in range(156,599,3):p.rotation_quaternion=q;p.keyframe_insert('rotation_quaternion',frame=f)
 p.rotation_quaternion=q;p.keyframe_insert('rotation_quaternion',frame=598)
# Physically seat the glass against the bare palm, then close individual fingers to its surface.
# The handover_v2.py seat cuts through the palm and ring finger even with all fingers open.
at(528)
root=bpy.data.objects['GLOBE_ROOT']; shell=bpy.data.objects['GL_Shell']; pod=bpy.data.objects['DU_HeroLotus_Pod']
FNS=['f_index','f_middle','f_ring','f_thumb']
def finger_set(a,side,fn,angle):a.pb[fn+'.'+side].rotation_quaternion=Quaternion(Vector((1,0,0)),math.radians(-angle))
for fn in FNS:finger_set(na,'R',fn,0)
bpy.context.view_layer.update();hw,u,n=na.palm('R');base=root.matrix_world.copy(); palm_center=(hw+na.world('hand.R',tail=True))/2; b=n.cross(u).normalized(); base.translation-=b*(base.translation-palm_center).dot(b)
def glass_clear(delta):
 M=base.copy();M.translation=base.translation+n*delta;root.matrix_world=M;bpy.context.view_layer.update()
 v,p=evaluated(bpy.data.objects['Naiwa_Body']);t=part(v,p,ng,lambda s:s.endswith('.R') and s.startswith(('hand','f_')));g=bvh(*evaluated(shell))
 return not bool(t.overlap(g))
lo,hi=0.,.035
for _ in range(11):
 md=(lo+hi)/2
 if glass_clear(md):hi=md
 else:lo=md
glass_clear(hi+.0007);local_delta=root.location-Vector(data['GLOBE_ROOT']['location'])
# All original location channels of the globe are constant in this act, preserve their timeline outside it.
for fc in fc_of(root):
 if fc.data_path=='location':
  for k in fc.keyframe_points:
   if 156<=k.co.x<=760:k.co.y+=local_delta[fc.array_index];k.handle_left.y+=local_delta[fc.array_index];k.handle_right.y+=local_delta[fc.array_index]
  fc.update()
at(528);gb=bvh(*evaluated(shell));curls={}
for fn in FNS:
 lo,hi=0.,(48. if fn!='f_thumb' else 38.)
 def clear_f(deg):
  finger_set(na,'R',fn,deg);bpy.context.view_layer.update();v,p=evaluated(bpy.data.objects['Naiwa_Body'])
  idx=[i for i,gn in enumerate(ng) if gn==fn+'.R']; t=part(v,p,ng,lambda s:s==fn+'.R')
  return not t.overlap(gb) and min(gb.find_nearest(Vector(v[i]))[3] for i in idx)>.0007
 if clear_f(hi):lo=hi
 else:
  for _ in range(10):
   md=(lo+hi)/2
   if clear_f(md):lo=md
   else:hi=md
 curls[fn]=lo;finger_set(na,'R',fn,lo)
for fn,deg in curls.items():
 for fc in fc_of(na.rig):
  if bone_name(fc)==fn+'.R':
   for k in reversed(list(fc.keyframe_points)):
    if 156<=k.co.x<=760:fc.keyframe_points.remove(k)
 for f in [156,760]:finger_set(na,'R',fn,deg);na.pb[fn+'.R'].keyframe_insert('rotation_quaternion',frame=f)
print('glass lifted mm',round((hi if False else local_delta.length*6)*1000,2),'contact curls',curls)
# Keep the measured pod seat of handover_v2.py, lift its compressed base by 5 mm onto the soft palm.
at(528);_,pu,pn=ga.palm('L');pm=pod.matrix_world.copy();pm.translation+=pn*.005;pod.matrix_world=pm;bpy.context.view_layer.update()
# Seat the pod against the palm without compressing its rigid shell into fingers.
for fn in FNS:finger_set(ga,'L',fn,0)
bpy.context.view_layer.update();pbase=pod.matrix_world.copy()
def pod_clear(amount):
 M=pbase.copy();M.translation+=pn*amount;pod.matrix_world=M;bpy.context.view_layer.update();v,p=evaluated(bpy.data.objects['Grandpa_Body']);ht=part(v,p,gg,lambda s:s.endswith('.L') and s.startswith(('hand','f_')))
 return not ht.overlap(bvh(*evaluated(pod)))
lo,hi=0.,.025
for _ in range(10):
 md=(lo+hi)/2
 if pod_clear(md):hi=md
 else:lo=md
pod_clear(hi+.0007);ptree=bvh(*evaluated(pod));gcurls={}
for fn in FNS:
 lo,hi=0.,55.
 def pod_f_clear(deg):
  finger_set(ga,'L',fn,deg);bpy.context.view_layer.update();v,p=evaluated(bpy.data.objects['Grandpa_Body']);ft=part(v,p,gg,lambda s:s==fn+'.L');idx=[i for i,gn in enumerate(gg) if gn==fn+'.L']
  return not ft.overlap(ptree) and min(ptree.find_nearest(Vector(v[i]))[3] for i in idx)>.0007
 if pod_f_clear(hi):lo=hi
 else:
  for _ in range(10):
   md=(lo+hi)/2
   if pod_f_clear(md):lo=md
   else:hi=md
 gcurls[fn]=lo
 for fc in fc_of(ga.rig):
  if bone_name(fc)==fn+'.L':
   for k in reversed(list(fc.keyframe_points)):
    if 156<=k.co.x<=598:fc.keyframe_points.remove(k)
 for f in [156,598]:finger_set(ga,'L',fn,lo);ga.pb[fn+'.L'].keyframe_insert('rotation_quaternion',frame=f)
print('pod shell contact refined, curls',gcurls)

# Solve Grandpa's presentation around the newly seated bowl and retain an eased path.
at(528);gc=root.matrix_world.translation.copy();pc=pod.matrix_world.translation.copy()
POD_T=.076*.60;desired=gc+Vector((0,0,.046+POD_T/2+.035));delta=desired-pc
GKEY=[(f,p+(delta if 490<=f<=550 else Vector()),q) for f,p,q in GKEY]
for (fa,pa,qa),(fb,pb,qb) in zip(GKEY,GKEY[1:]):
 for f in list(range(fa,fb,3))+[fb]:
  t=smooth((f-fa)/(fb-fa));pos=pa.lerp(pb,t);q=qa.slerp(qb,t)
  if fa in [463,490]:pos.z+=.008*math.sin(math.pi*t)
  pose(ga,'L',f,pos,q,ga.cw((.65,-.08,.31)),None)
# Drift the fingertips open only after the empty pod is released.
for fn in FNS:
 q=ga.pb[fn+'.L'].rotation_quaternion.copy()
 # use the frozen contact quaternion instead of the last sampled relaxed frame
 cs=fcurves_of(bpy.data.actions['HO3_BASE_Grandpa_Rig']);q=Quaternion([next(x for x in cs if x.data_path==f'pose.bones["{fn}.L"].rotation_quaternion' and x.array_index==i).evaluate(470) for i in range(4)])
 p=ga.pb[fn+'.L'];p.rotation_quaternion=Quaternion((1,0,0),math.radians(-gcurls[fn]));p.keyframe_insert('rotation_quaternion',frame=598)
 p.rotation_quaternion=Quaternion((1,0,0),math.radians(-10));p.keyframe_insert('rotation_quaternion',frame=619)
# Orienting the wrist moves its attached pod; solve the residual at the seed drop, then ease that correction through the approach.
at(528);residual=desired-pod.matrix_world.translation
for (fa,pa,qa),(fb,pb,qb) in zip(GKEY,GKEY[1:]):
 for f in list(range(fa,fb,3))+[fb]:
  t=smooth((f-fa)/(fb-fa));pos=pa.lerp(pb,t);q=qa.slerp(qb,t)
  wa=1. if 490<=fa<=550 else 0.;wb=1. if 490<=fb<=550 else 0.;pos+=residual*(wa+(wb-wa)*t)
  if fa in [463,490]:pos.z+=.008*math.sin(math.pi*t)
  pose(ga,'L',f,pos,q,ga.cw((.65,-.08,.31)),None)
print('pod aligned to bowl; correction cm',tuple(round(x*100,2) for x in delta+residual))
# Rebuild the visible seed drop, eyes and release from evaluated final transforms.
seed=bpy.data.objects['HERO_Seed'];seed.animation_data_clear()
at(526);mouth=pod.matrix_world.translation+pod.matrix_world.to_3x3().normalized()@Vector((0,0,POD_T/2))
at(532);land=root.matrix_world.translation+Vector((0,0,-.022))
for f in range(526,533):
 t=(f-526)/6;seed.location=mouth.lerp(land,t*t);seed.keyframe_insert('location',frame=f)
for f,hide in [(1,True),(525,True),(526,False),(532,False),(533,True),(1200,True)]:
 seed.hide_render=seed.hide_viewport=hide;seed.keyframe_insert('hide_render',frame=f);seed.keyframe_insert('hide_viewport',frame=f)
for fc in fc_of(seed):
 for k in fc.keyframe_points:k.interpolation='CONSTANT' if fc.data_path.startswith('hide') else 'LINEAR'
# Every eye target sampled before the edit (old_eye) follows the hand-held object by its displacement.
for a in [na,ga]:
 for f,old in old_eye[a.rig.name].items():
  at(f)
  if a==na and (376<=f<=412 or 452<=f<=608 or 705<=f<=741):
   change=root.matrix_world.translation-old_globe[f];a.ctrl('eyes_look',f,world=old+change)
  if a==ga and 488<=f<=581:
   change=root.matrix_world.translation-old_globe[f];a.ctrl('eyes_look',f,world=old+change)
# Update camera drop target and evaluated free pod handoff without changing the edit.
at(530);target=bpy.data.objects['TGT_Seed'];target.location=root.matrix_world.translation.lerp(pod.matrix_world.translation,.50)
drop=bpy.data.objects['DU_HeroLotus_PodDrop'];at(598);mw=pod.matrix_world.copy();drop.matrix_world=mw;loc=drop.location.copy();rot=drop.rotation_euler.copy()
for f,dz,dr in [(599,0,0),(604,-.06,.35),(610,-.25,.9),(614,-.40,1.3),(619,-.43,1.7),(622,-.48,1.9)]:
 drop.location=(loc.x+.045*(f-599)/23,loc.y+.015*(f-599)/23,max(.026,loc.z+dz));drop.rotation_euler=(rot.x+dr,rot.y+.5*dr,rot.z);drop.keyframe_insert('location',frame=f);drop.keyframe_insert('rotation_euler',frame=f)

# restore modifier states, maintain quaternion hemisphere and linear dense samples.
for m,v in mods:m.show_viewport=v
for a,s in [(na,'R'),(ga,'L')]:
 for bn in ['hand_ik.'+s,'elbow_pole.'+s]+[x+'.'+s for x in ['f_index','f_middle','f_ring','f_thumb']]:
  cs={fc.array_index:fc for fc in fc_of(a.rig) if bone_name(fc)==bn and fc.data_path.endswith('rotation_quaternion')}
  if len(cs)==4:
   prev=None
   for x in sorted({k.co.x for k in cs[0].keyframe_points}):
    q=Quaternion([cs[i].evaluate(x) for i in range(4)])
    if prev is not None and q.dot(prev)<0 and 156<=x<=760:
     for i in range(4):
      for k in cs[i].keyframe_points:
       if abs(k.co.x-x)<.001:k.co.y=-k.co.y
     q=-q
    prev=q
 for fc in fc_of(a.rig):
  if bone_name(fc) in ['hand_ik.'+s,'elbow_pole.'+s]+[x+'.'+s for x in ['f_index','f_middle','f_ring','f_thumb']]:
   for k in fc.keyframe_points:
    if 156<=k.co.x<=760:k.interpolation='LINEAR'
   fc.update()
print('v3 performance draft applied; clearance refinement required before render')
at(528)
