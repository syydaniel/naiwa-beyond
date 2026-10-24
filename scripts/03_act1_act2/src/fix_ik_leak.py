"""Animation leak fix: any rig channel whose first key lies after Act 1 holds that first value over every earlier frame
(constant extrapolation); e.g. Naiwa's leg_ik.L/R location, first keyed at 1201 (the cockpit seat pose, feet raised),
would lift him 14 cm off the ground through all of Act 1. For every such channel with a non-rest first value: key the
rest value one frame before (CONSTANT), so earlier acts get the rest pose. Re-runnable; prints what it fixed."""
import bpy
def fcs(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action: return []
    return [fc for l in ad.action.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
def default(dp, i):
    if dp.endswith("rotation_quaternion"): return 1.0 if i == 0 else 0.0
    if dp.endswith("scale"): return 1.0
    return 0.0
for rn in ("Naiwa_Rig", "Grandpa_Rig"):
    r = bpy.data.objects[rn]
    for fc in fcs(r):
        ks = fc.keyframe_points
        if not len(ks) or ks[0].co.x <= 961: continue
        d = default(fc.data_path, fc.array_index)
        if abs(ks[0].co.y - d) <= 1e-4: continue
        f0 = ks[0].co.x
        k = ks.insert(f0 - 1, d); k.interpolation = 'CONSTANT'
        print("fixed", rn, fc.data_path, fc.array_index, "rest key at", int(f0 - 1))
