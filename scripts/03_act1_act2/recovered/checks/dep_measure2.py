# Check script used before the final departure render (originally a temporary script).
# Run in background Blender with the same DEP_* env as the render:
#   Blender -b blend/a12_work.blend --python dep_measure2.py
# It must print "bad frames 0" (no BVH overlap between Naiwa's evaluated body and the globe meshes on 665-760).
import bpy, os
from mathutils.bvhtree import BVHTree
R = "~/Movies/NAIWA_BEYOND"
exec(open(f"{R}/src/a12/s_depart.py").read(), {"__name__": "__pre__"})
sc = bpy.data.scenes["Dust"]; rig = bpy.data.objects["Naiwa_Rig"]; gl = bpy.data.objects["GLOBE_ROOT"]
body = bpy.data.objects["Naiwa_Body"]; gm = [c for c in gl.children_recursive if c.type == "MESH"]
bad = []
for f in range(665, 761):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    def tree(o):
        e = o.evaluated_get(dg); m = e.to_mesh(); m.transform(o.matrix_world); t = BVHTree.FromPolygons([v.co.copy() for v in m.vertices], [p.vertices[:] for p in m.polygons]); e.to_mesh_clear(); return t
    tb = tree(body); n = sum(len(tb.overlap(tree(o))) for o in gm)
    if n: bad.append((f, n))
print("RESULT", os.environ.get("DEP_HANDY"), os.environ.get("DEP_GLFWD"), os.environ.get("DEP_GLOUT"), "bad frames", len(bad), bad[:20], flush=True)
