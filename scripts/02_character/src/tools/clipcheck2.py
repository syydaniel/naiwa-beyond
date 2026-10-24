"""Triangle-overlap checks the radial test can't see: arm/hand vs the other's arm/hand, props vs hands and each other.
Frames from scene props cc2_f0..cc2_f1 step cc2_step (defaults 321..760 step 2). Prints frame ranges with overlaps."""
import bpy
from mathutils.bvhtree import BVHTree
sc = bpy.context.scene
F0 = int(sc.get("cc2_f0", 321)); F1 = int(sc.get("cc2_f1", 760)); ST = int(sc.get("cc2_step", 2))
ARM = ("upper_arm", "forearm", "hand", "f_")


def dom_groups(o):
    names = {g.index: g.name for g in o.vertex_groups}
    return [names[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in o.data.vertices]


def bvh_of(o, dg, keep=None):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons if keep is None or all(keep[i] for i in p.vertices)]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if polys else None


bodies = {"N": bpy.data.objects["Naiwa_Body"], "G": bpy.data.objects["Grandpa_Body"]}
armmask = {k: [g.startswith(ARM) for g in dom_groups(o)] for k, o in bodies.items()}
props = {"globe": bpy.data.objects["GL_Shell"], "pod": bpy.data.objects["DU_HeroLotus_Pod"]}
saved = {}
for o in bodies.values():
    for m in o.modifiers:
        if m.type == 'SUBSURF':
            saved[(o.name, m.name)] = m.show_viewport; m.show_viewport = False
hits = {}
try:
    for f in range(F0, F1 + 1, ST):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        if bodies["N"].parent.matrix_world.translation.y < 0:
            continue
        B = {k: bvh_of(o, dg) for k, o in bodies.items()}
        A = {k: bvh_of(o, dg, armmask[k]) for k, o in bodies.items()}
        P = {k: bvh_of(o, dg) for k, o in props.items() if not o.hide_render}
        tests = {"armN-armG": (A["N"], A["G"]), "armN-bodyG": (A["N"], B["G"]), "armG-bodyN": (A["G"], B["N"])}
        if "globe" in P:
            tests["globe-G"] = (P["globe"], B["G"]); tests["globe-N"] = (P["globe"], B["N"])
        if "pod" in P:
            tests["pod-N"] = (P["pod"], B["N"]); tests["pod-G"] = (P["pod"], B["G"])
        if "globe" in P and "pod" in P:
            tests["pod-globe"] = (P["pod"], P["globe"])
        for k, (a, b) in tests.items():
            if a and b and a.overlap(b):
                hits.setdefault(k, []).append(f)
finally:
    for (on, mn), v in saved.items():
        bpy.data.objects[on].modifiers[mn].show_viewport = v


def ranges(fr):
    out = []
    for f in fr:
        if out and f - out[-1][1] <= ST:
            out[-1][1] = f
        else:
            out.append([f, f])
    return [tuple(r) for r in out]


for k, fr in hits.items():
    print(k, ranges(fr))
print("clipcheck2 done", "(clean)" if not hits else "")
