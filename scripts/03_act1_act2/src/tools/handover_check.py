"""Continuous Act1 collision audit on evaluated deformation cage, all frames by default.
Run in Blender after handover_v3.py. Full-res stills remain mandatory for final surface verification.
HO_CHECK_FRAMES and HO_CHECK_OUT can narrow diagnostic runs. Restores modifier visibility.
"""
import bpy,json,math
from mathutils import Vector
R='~/Movies/NAIWA_BEYOND'
exec(open(R+'/src/tools/handover_geometry.py').read())
sc=bpy.data.scenes['Dust'];bpy.context.window.scene=sc
bs=[bpy.data.objects[n] for n in ['Grandpa_Body','Naiwa_Body']];gs=[groups(o) for o in bs]
mods=[(m,m.show_viewport) for o in bs for m in o.modifiers if m.type=='SUBSURF']
frames=globals().get('HO_CHECK_FRAMES',list(range(156,761)))
rows=[];metrics=[]
try:
 for m,_ in mods:m.show_viewport=False
 for f in frames:
  sc.frame_set(f);bpy.context.view_layer.update();data=[evaluated(o) for o in bs]
  tors=[part(v,p,g,lambda s:s.startswith(('spine','hips','head'))) for (v,p),g in zip(data,gs)]
  arms=[part(v,p,g,lambda s,side=side:s.endswith('.'+side) and s.startswith(('forearm','hand','f_'))) for (v,p),g,side in zip(data,gs,['L','R'])]
  hands=[part(v,p,g,lambda s,side=side:s.endswith('.'+side) and s.startswith(('hand','f_'))) for (v,p),g,side in zip(data,gs,['L','R'])]
  gb=bvh(*evaluated(bpy.data.objects['GL_Shell']));pb=bvh(*evaluated(bpy.data.objects['DU_HeroLotus_Pod']))
  pairs={'Garm-Gbody':(arms[0],tors[0]),'Narm-Nbody':(arms[1],tors[1]),'Ghand-Nhand':(hands[0],hands[1]),'Ghand-globe':(hands[0],gb),'globe-Gbody':(gb,tors[0]),'globe-Nbody':(gb,tors[1]),'globe-Nhand':(gb,hands[1])}
  if f<=598:pairs.update({'Nhand-pod':(hands[1],pb),'pod-Gbody':(pb,tors[0]),'pod-Nbody':(pb,tors[1]),'pod-globe':(pb,gb),'pod-Ghand':(pb,hands[0])})
  hit={k:len(a.overlap(b)) for k,(a,b) in pairs.items()};bad={k:n for k,n in hit.items() if n}
  if bad:rows.append({'frame':f,'seconds':round((f+447)/24,3),'overlaps':bad})
  for rig,s in [('Grandpa_Rig','L'),('Naiwa_Rig','R')]:
   a=bpy.data.objects[rig];bone=a.pose.bones;M=a.matrix_world
   sh=M@bone['upper_arm.'+s].head;el=M@bone['forearm.'+s].head;hw=M@bone['hand.'+s].head;ht=M@bone['hand.'+s].tail;target=M@bone['hand_ik.'+s].head
   flex=math.degrees((hw-el).angle(ht-hw));miss=(hw-target).length;reach=(target-sh).length
   metrics.append({'frame':f,'rig':rig,'wrist_degrees':round(flex,1),'wrist_error_mm':round(miss*1000,2),'reach_m':round(reach,4)})
finally:
 for m,s in mods:m.show_viewport=s
out=globals().get('HO_CHECK_OUT',R+'/work/handover_v3/continuous_check.json')
json.dump({'frames':len(frames),'issues':rows,'metrics':metrics},open(out,'w'),indent=2)
for name in sorted({n for r in rows for n in r['overlaps']}):
 rr=[r for r in rows if name in r['overlaps']];print(name,'frames',len(rr),'range',rr[0]['frame'],rr[-1]['frame'],'max triangles',max(x['overlaps'][name] for x in rr))
print('HANDOVER CHECK',len(frames),'frames;',len(rows),'frames with intersections; report',out)
print('max wrist flex',max(x['wrist_degrees'] for x in metrics),'max IK error mm',max(x['wrist_error_mm'] for x in metrics))
