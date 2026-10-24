"""Dead lotus stalks reshaped (identical shepherd's-crook arcs with a pod hung at the end read as a row of street
lamps from the low P2 camera). A dry lotus stem is stiff: it stands nearly straight and, when it fails, it snaps.
Each stalk curve (193 unique, base / height / reach kept) becomes one of:
  snapped (45 %)  straight stem leaning a little, a sharp break at 62-90 % of the height, the top hanging 105-165 deg
                  from vertical, the pod at its end face-down
  nodding (35 %)  straight stem, the neck bent 55-100 deg just under the pod
  upright (20 %)  a gentle curve, the pod tilted up
slight taper toward the top. The original points are stored on the curve (re-runnable). Then pods_fix re-seats the pods
on the new tips/tangents."""
import bpy, math, random, hashlib
from mathutils import Vector
Z = Vector((0, 0, 1))
st = [o for o in bpy.data.objects if o.name.startswith("DU_Lotus") and o.type == 'CURVE']
done = set(); kinds = {"snapped": 0, "nodding": 0, "upright": 0}
for o in st:
    cd = o.data
    if cd.name in done: continue
    done.add(cd.name)
    if "orig_pts" not in cd:
        cd["orig_pts"] = [list(p.co) for p in cd.splines[0].bezier_points]
    B, Pk, Pt = [Vector(v) for v in cd["orig_pts"]][:3]
    H = max(0.05, Pk.z - B.z); dv = Pt - B; d = Vector((dv.x, dv.y, 0)); reach = d.length
    d = d.normalized() if reach > 1e-4 else Vector((1, 0, 0)); side = d.cross(Z)
    r = random.Random(int(hashlib.md5(cd.name.encode()).hexdigest()[:8], 16)); u = r.random()
    lean = r.uniform(0.02, 0.11)
    if u < 0.45:
        kind = "snapped"; kf = r.uniform(0.62, 0.9); th = math.radians(r.uniform(105, 165))
        K = B + d * (lean * H) + side * r.uniform(-0.02, 0.02) * H + Z * (kf * H)
        dirv = (d * math.sin(th) + Z * math.cos(th) + side * r.uniform(-0.25, 0.25)).normalized()
        T = K + dirv * ((1 - kf) * H * r.uniform(0.85, 1.2) + reach * 0.2)
        M = B.lerp(K, 0.5) + side * r.uniform(-0.012, 0.012) * H
        pts = [(B, 'AUTO', 1.0), (M, 'AUTO', 0.95), (K, 'VECTOR', 0.82), (T, 'VECTOR', 0.72)]
    elif u < 0.8:
        kind = "nodding"; kf = r.uniform(0.86, 0.95); th = math.radians(r.uniform(55, 100))
        K = B + d * (lean * H) + Z * (kf * H)
        dirv = (d * math.sin(th) + Z * math.cos(th)).normalized()
        T = K + dirv * (H * r.uniform(0.07, 0.12))
        M = B.lerp(K, 0.5) + d * r.uniform(0.0, 0.03) * H
        pts = [(B, 'AUTO', 1.0), (M, 'AUTO', 0.95), (K, 'VECTOR', 0.85), (T, 'VECTOR', 0.78)]
    else:
        kind = "upright"; T = B + d * (min(reach, 0.25 * H) + lean * H) + Z * (H * r.uniform(0.95, 1.05))
        M = B + d * (lean * 0.3 * H) + Z * (0.5 * H)
        pts = [(B, 'AUTO', 1.0), (M, 'AUTO', 0.92), (T, 'AUTO', 0.8)]
    kinds[kind] += 1
    cd.splines.clear(); sp = cd.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, (P, ht, rad) in zip(sp.bezier_points, pts):
        bp.co = P; bp.handle_left = P; bp.handle_right = P; bp.handle_left_type = ht; bp.handle_right_type = ht; bp.radius = rad
    cd["shape"] = kind
print("stalks reshaped:", kinds)
