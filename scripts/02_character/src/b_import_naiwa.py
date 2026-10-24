"""Append the rigged Naiwa (naiwa.blend, built by naiwa_model/src/rig_v2) into the film file as collection NAIWA,
actor scale (x6 -> 1.08 m)."""
import bpy
SRC = "~/Desktop/奶蛙3D模型/naiwa.blend"
if "NAIWA" not in bpy.data.collections:
    with bpy.data.libraries.load(SRC, link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c == "Naiwa"]
    col = bpy.data.collections["Naiwa"]
    col.name = "NAIWA"
col = bpy.data.collections["NAIWA"]
rig = next(o for o in col.all_objects if o.type == 'ARMATURE')
body = next(o for o in col.all_objects if o.name.startswith("Naiwa_Body"))
rig.scale = (6.0, 6.0, 6.0)
rig.data.display_type = 'OCTAHEDRAL'
rig.show_in_front = False
for c in rig.data.collections_all:
    if c.name in ("MCH",):
        c.is_visible = False
print("NAIWA:", [o.name for o in col.all_objects])
print("mods:", [m.type for m in body.modifiers], "rig props:", {k: rig[k] for k in rig.keys() if not k.startswith('_')})
bpy.ops.wm.save_mainfile()
