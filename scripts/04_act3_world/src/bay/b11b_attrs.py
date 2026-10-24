"""Adds / refreshes terrain vertex attributes from assets/dem/valley_fields.npz on the EXISTING meshes (BAY_Terrain at
2 m, BAY_TFar at 8 m) without rebuilding them (b11 rebuild would also drop BAY_TContext and the flora's object links).
The vertex order of both meshes is the full grid order of the npz arrays (b11 drops faces only). env KEYS=talus,..."""
import bpy, os, numpy as np
R = "~/Movies/NAIWA_BEYOND"
F = np.load(f"{R}/assets/dem/valley_fields.npz")
for key in os.environ.get("KEYS", "talus").split(","):
    for on, pre in (("BAY_Terrain", "h_"), ("BAY_TFar", "f_")):
        me = bpy.data.objects[on].data; arr = F[pre + key].ravel().astype(np.float32)
        assert len(arr) == len(me.vertices), (on, key, len(arr), len(me.vertices))
        at = me.attributes.get(key) or me.attributes.new(key, 'FLOAT', 'POINT')
        at.data.foreach_set("value", arr); me.update()
        print("attr", on, key, "mean %.3f" % float(arr.mean()))
bpy.ops.wm.save_mainfile()
