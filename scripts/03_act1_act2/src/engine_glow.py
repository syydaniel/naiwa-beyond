"""One timeline for the ship's engine glow (M_ShipBurn 'EngineGlow' is shared by every SHIP2 instance in every scene, so
per-scene scripts must not clear and re-key it on their own: the last one run would win). Run after any
script that touches it (approach_8a.py, sea_11c_12a.py ...). Values are per story frame:
  Act 1  dark on the pad, lit with the booster at ignition (801) through the climb
  Act 2  leaving home 961-1152 cruise; 8a cruise -> the burn for the throat (as approach_8a); tunnel/passage hot;
         after the hard stop (9f, 1736) cooling; scenes 10 and 11 idle low; the descent burn
  Act 3  the approach burn fading to nothing at touchdown (2440); fleet/descending ships are other objects"""
import bpy
exec(open("~/Movies/NAIWA_BEYOND/src/actor.py").read())
burn = bpy.data.materials["M_ShipBurn"]; v = burn.node_tree.nodes["EngineGlow"].outputs[0]
ad = burn.node_tree.animation_data
if ad and ad.action:
    for fc in list(fcurves_of(ad.action)):
        if "EngineGlow" in fc.data_path:
            for k in reversed(list(fc.keyframe_points)): fc.keyframe_points.remove(k)
KEYS = [(1, 0.0), (800, 0.0), (803, 4.0), (960, 4.0),                 # Act 1
        (961, 3.0), (1152, 3.0), (1429, 1.4), (1501, 1.6), (1571, 16.0), (1652, 18.0), (1800, 18.0),   # Act 2 (8a, tunnel)
        (1830, 1.0), (2240, 0.6), (2242, 5.0), (2342, 5.0), (2426, 3.0), (2440, 0.0), (4300, 0.0)]
KEYS = sorted({f: e for f, e in KEYS}.items())
for f, e in KEYS:
    v.default_value = e; v.keyframe_insert("default_value", frame=f)
for fc in fcurves_of(burn.node_tree.animation_data.action):
    if "EngineGlow" in fc.data_path:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
print("engine glow keyed:", len(KEYS), "keys")
