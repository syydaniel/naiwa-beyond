"""Write the closed Lotus lander (L3_Ship_Closed with its children) and Naiwa's globe prop to work/space/lotus_ship.blend,
so the space shots (b41_space_*.py, factory startup, CPU) can append them without loading the whole valley. Read-only on
a3_bay.blend (never saves it)."""
import bpy
R = "~/Movies/NAIWA_BEYOND"
root = bpy.data.objects["BAY_RIG_L3_Ship_Closed"]
objs = {root} | set(root.children_recursive)
print("ship root", root.type, root.location[:], root.rotation_euler[:], root.scale[:], len(objs), "objects")
for o in sorted(objs, key=lambda o: o.name)[:60]:
    print("  ", o.name, o.type, o.parent.name if o.parent else None, tuple(round(v, 3) for v in o.dimensions))
mn = [1e9] * 3; mx = [-1e9] * 3
for o in objs:
    if o.type == 'MESH':
        for c in o.bound_box:
            w = o.matrix_world @ __import__("mathutils").Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
print("world bbox", [round(v, 2) for v in mn], [round(v, 2) for v in mx])
bpy.data.libraries.write(f"{R}/work/space/lotus_ship.blend", objs, fake_user=True)
print("WROTE lotus_ship.blend")
