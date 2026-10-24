"""Last handover pass: a 1.5 cm passing clearance over Naiwa's fingertips (Dust 453-488), after the elbow refinement (handover_v3_elbows.py)."""
import bpy,math
from mathutils import Vector
R='~/Movies/NAIWA_BEYOND';exec(open(R+'/src/actor.py').read())
sc=bpy.data.scenes['Dust'];bpy.context.window.scene=sc;a=Actor('Grandpa_Rig','Grandpa_Mouth')
# Capture before writing keys, so the sampled offsets cannot accumulate across the curve.
poses={}
for f in range(453,489):
 sc.frame_set(f);bpy.context.view_layer.update();poses[f]=a.pb['hand_ik.L'].matrix.copy()
for f,M in poses.items():
 t=(f-453)/35;dz=.015*math.sin(math.pi*t)**2;M.translation+=a.rig.matrix_world.to_3x3().inverted()@Vector((0,0,dz));a.pb['hand_ik.L'].matrix=M;a.key_bone('hand_ik.L',f)
for fc in fcurves_of(a.rig.animation_data.action):
 if fc.data_path.startswith('pose.bones["hand_ik.L"]'):
  for k in fc.keyframe_points:
   if 453<=k.co.x<=488:k.interpolation='LINEAR'
print('finger passing arc added; do not rerun without handover_v3.py restoring baseline first')
