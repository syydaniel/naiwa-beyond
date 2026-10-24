"""The Prologue gets its own copy of the dust world (W_Prologue) so the aerial P1 can have a stronger skylight: in a
dusty backlit sky the shade sides of the domes and walls are lifted by the bright haze (at the W_Dust level they render
near black). P2/P3 keep the tuned W_Dust level. Re-runnable."""
import bpy
pro = bpy.data.scenes["Prologue"]; src = bpy.data.worlds["W_Dust"]
w = bpy.data.worlds.get("W_Prologue")
if w is None:
    w = src.copy(); w.name = "W_Prologue"
pro.world = w
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
s_in = bg.inputs["Strength"]
if w.node_tree.animation_data: w.node_tree.animation_data_clear()
for f, v in ((1, 0.66), (216, 0.66), (217, 0.38)):
    s_in.default_value = v; s_in.keyframe_insert("default_value", frame=f)
ad = w.node_tree.animation_data
fcs = list(ad.action.fcurves) if hasattr(ad.action, "fcurves") else [fc for l in ad.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
for fc in fcs:
    for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
print("W_Prologue: skylight 0.66 for P1, 0.38 after")
