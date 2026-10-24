"""Shoulder skin-weight check (CPU, not saved): Naiwa_Body coloured by arm weights (R = upper_arm, G = shoulder_deform,
B = forearm + hand) in rest and crouch, side and front -> work/space/poses/wv_<pose>_<view>.png"""
import bpy, math, os
from mathutils import Vector
R = "~/Movies/NAIWA_BEYOND"; OUT = f"{R}/work/space/poses"
sc = bpy.data.scenes["BAY"]; sc.cycles.device = 'CPU'; sc.cycles.samples = 8
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 640, 420, 100
for o in sc.objects:
    if o.type in ('MESH', 'VOLUME', 'CURVES', 'EMPTY') and not o.name.startswith("Naiwa"):
        o.hide_render = True
body = bpy.data.objects["Naiwa_Body"]; body.hide_render = False; me = body.data
side = os.environ.get("SIDE", "L")
gi = {n: body.vertex_groups[n].index for n in (f"upper_arm.{side}", f"shoulder_deform.{side}", f"forearm.{side}", f"hand.{side}", f"shoulder.{side}") if n in body.vertex_groups}
col = me.color_attributes.get("WV") or me.color_attributes.new("WV", 'FLOAT_COLOR', 'POINT')
for v in me.vertices:
    w = {g.group: g.weight for g in v.groups}
    r = w.get(gi.get(f"upper_arm.{side}"), 0); gg = w.get(gi.get(f"shoulder_deform.{side}"), 0) + w.get(gi.get(f"shoulder.{side}"), 0)
    b = w.get(gi.get(f"forearm.{side}"), 0) + w.get(gi.get(f"hand.{side}"), 0)
    col.data[v.index].color = (r, gg, b, 1)
m = bpy.data.materials.new("WV_Mat"); t = m.node_tree; t.nodes.clear()
a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "WV"; e = t.nodes.new("ShaderNodeEmission"); t.links.new(a.outputs["Color"], e.inputs["Color"])
d = t.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs["Color"].default_value = (0.5, 0.5, 0.5, 1); mx = t.nodes.new("ShaderNodeAddShader")
t.links.new(e.outputs[0], mx.inputs[0]); t.links.new(d.outputs[0], mx.inputs[1]); t.links.new(mx.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
for i in range(len(body.material_slots)):
    body.material_slots[i].material = m
_pz = {}; exec(open(f"{R}/src/bay/poses.py").read(), _pz)
rig = bpy.data.objects["Naiwa_Rig"]
if rig.animation_data:
    rig.animation_data.action = None
rig.location = (0, 0, 600); rig.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
cam = bpy.data.objects["BAY_ShotCam"]; sc.camera = cam; cam.data.lens = 50; cam.data.dof.use_dof = False
c = rig.matrix_world.translation + Vector((0, 0, 0.5))
for pn, fn in (("rest", lambda: _pz["reset"](rig)), ("crouch", lambda: _pz["crouch"](rig, 1.0, "mouth")), ("carry", lambda: _pz["carry"](rig))):
    fn(); bpy.context.view_layer.update()
    for view, dv in (("side", Vector((2.4, 0.15, 0.2))), ("front", Vector((0.6, -2.4, 0.2)))):
        cam.location = c + dv; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f"{OUT}/wv_{pn}_{view}.png"; bpy.ops.render.render(write_still=True); print("WV", pn, view, flush=True)
print("GROUPS", gi)
