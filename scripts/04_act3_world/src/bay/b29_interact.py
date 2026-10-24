"""Interaction field: empties in BAY_INTERACT follow the characters' hips and the landers
(moved by the shot scripts: stage_lib.sync_interactors, once per pose / frame); each one's scale.x = radius (m), scale.z = strength (keyable: a lander's downwash is 0 when
parked, 1 while hovering). flora_lib.build() bends every ground-cover plant away from the strongest interactor
(tilt up to ~65 deg at the centre, falling off with (1 - d/r)^2): grass parts around Naiwa as he walks, the downwash
flattens the meadow and the pond's lotus leaves. Run before b16 / b18 (their GN trees read these empties)."""
import bpy, os
sc = bpy.data.scenes["BAY"]
C = bpy.data.collections.get("BAY_INTERACT") or bpy.data.collections.new("BAY_INTERACT")
if C.name not in [c.name for c in sc.collection.children]:
    sc.collection.children.link(C)
SPEC = [("BAY_INT_Naiwa", "Naiwa_Rig", "hips", 0.75, 1.0), ("BAY_INT_Grandpa", "Grandpa_Rig", "hips", 0.75, 1.0),
        ("BAY_INT_L3", "BAY_RIG_L3_Ship_Closed", None, 18.0, 0.0), ("BAY_INT_GP25", "BAY_RIG_GP25_Closed", None, 18.0, 0.0)]
for name, tgt, bone, r, s in SPEC:
    o = bpy.data.objects.get(name) or bpy.data.objects.new(name, None)
    if o.name not in C.objects:
        C.objects.link(o)
    o.empty_display_type = 'SPHERE'; o.scale = (r, r, s)
    for c in list(o.constraints):                                       # no constraints: a rig move must not re-scatter the
        o.constraints.remove(c)                                         # whole meadow; shot scripts call sync_interactors()
    o["follows"] = tgt; o["bone"] = bone or ""
print("interactors:", [x[0] for x in SPEC])
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
