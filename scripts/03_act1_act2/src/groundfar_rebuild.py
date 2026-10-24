"""DU_GroundFar rebuilt against ground flicker: a graded grid (2 m cells near the hero area, growing outward to the
1600 m edge) with no faces under the displaced 40 x 40 m DU_Ground (its footprint shrunk 0.4 m stays as an overlap
margin only at the very edge). A far ground lying 2 cm under DU_Ground fights with it wherever the hero ground dips,
and huge quads lose precision at grazing angles. Same object, material, location, and the pond_hole boolean.
Re-runnable."""
import bpy, bmesh
g = bpy.data.objects["DU_GroundFar"]; L0 = g.location.copy()            # (0, 700, -0.02)
def axis(lo, hi, c0, c1):
    """coordinates from lo to hi: 2 m steps inside [c0, c1], growing x1.12 per cell outside"""
    xs = [c0]; x = c0; st = 2.0
    while x < c1: x = min(c1, x + 2.0); xs.append(x)
    x = c1; st = 2.0
    while x < hi: st *= 1.12; x = min(hi, x + st); xs.append(x)
    x = c0; st = 2.0; left = []
    while x > lo: st *= 1.12; x = max(lo, x - st); left.append(x)
    return sorted(set(left + xs))
X = axis(-800.0, 800.0, -60.0, 60.0)
Y = axis(-100.0, 1500.0, -40.0, 80.0)                                   # world y
HX0, HX1, HY0, HY1 = -19.6, 19.6, -5.6, 33.6                            # DU_Ground footprint (x -20..20, y -6..34) shrunk 0.4 m
bm = bmesh.new(); V = {}
def v(i, j):
    k = (i, j)
    if k not in V: V[k] = bm.verts.new((X[i] - L0.x, Y[j] - L0.y, 0.0))
    return V[k]
nf = 0
for i in range(len(X) - 1):
    for j in range(len(Y) - 1):
        cx, cy = (X[i] + X[i + 1]) / 2, (Y[j] + Y[j + 1]) / 2
        if HX0 < cx < HX1 and HY0 < cy < HY1: continue
        bm.faces.new((v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1))); nf += 1
old = g.data; me = bpy.data.meshes.new("DU_GroundFar"); bm.to_mesh(me); bm.free()
for mt in old.materials: me.materials.append(mt)
g.data = me
if old.users == 0: bpy.data.meshes.remove(old)
print("DU_GroundFar:", nf, "faces; hole under DU_Ground; modifiers", [m.name for m in g.modifiers])
