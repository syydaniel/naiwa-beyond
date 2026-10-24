import bpy, math
from mathutils import Vector
sc=bpy.data.scenes["Dust"]
for f in (340,400,430,470,520,560,620,700,720,760,780,830,900):
    sc.frame_set(f); bpy.context.view_layer.update()
    row=[]
    for rn,eo in (("Naiwa_Rig",("Naiwa_Eye.L","Naiwa_Eye.R")),("Grandpa_Rig",("Grandpa_Eye","Grandpa_Eye.001"))):
        r=bpy.data.objects[rn]
        if r.location.y < 0: continue
        look=r.matrix_world@r.pose.bones["eyes_look"].head
        for side,on in zip("LR",eo):
            o=bpy.data.objects[on]; c=o.matrix_world.translation
            ax=(o.matrix_world.to_3x3().normalized()@Vector((0,0,1)))
            err=math.degrees(ax.angle((look-c).normalized()))
            row.append(f"{rn[:2]}{side}:{err:4.0f}")
        row.append(f"blink={r['blink.L']:.2f}")
    print(f, " ".join(row))
