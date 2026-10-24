"""Writes the attribute "stream" (1 in the wetted channel, fading over 0.6 m past the banks) onto BAY_Terrain from the
traced channels (work/bay/streams.json, widths as in b26): the scatter keeps plants out of running water
(flora_lib multiplies by 1 - water - stream) and the terrain shader turns the bed into wet gravel / rock. Re-runnable."""
import bpy, json, math, os
import numpy as np
R = "~/Movies/NAIWA_BEYOND"
SS = json.load(open(f"{R}/work/bay/streams.json"))
me = bpy.data.objects["BAY_Terrain"].data
co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
mask = np.zeros(len(co), np.float32)
for s in SS:
    X, Y, W, F = (np.array(s[k]) for k in ("x", "y", "width", "flow"))
    if s["name"] == "creek":
        cut = int(np.argmax(F > 4.5)) if (F > 4.5).any() else len(F); X, Y, W = X[:cut + 3], Y[:cut + 3], W[:cut + 3]
    x0, x1, y0, y1 = X.min() - 10, X.max() + 10, Y.min() - 10, Y.max() + 10
    sel = np.where((co[:, 0] > x0) & (co[:, 0] < x1) & (co[:, 1] > y0) & (co[:, 1] < y1))[0]
    P = co[sel, :2]
    best = np.full(len(sel), 1e9, np.float32); half = np.zeros(len(sel), np.float32)
    for i in range(0, len(X), 1):
        d = np.hypot(P[:, 0] - X[i], P[:, 1] - Y[i]); upd = d < best
        best[upd] = d[upd]; half[upd] = W[i] * 0.5
    m = np.clip(1.0 - (best - half * (1.0 + 1.3 * 0)) / 1.2, 0, 1)
    mask[sel] = np.maximum(mask[sel], m)
zo = me.attributes.get("z_orig")                                         # the carved waterfall basin (b28): wet rock floor
if zo is not None:
    z0 = np.zeros(len(co), np.float32); zo.data.foreach_get("value", z0)
    mask = np.maximum(mask, np.clip((z0 - co[:, 2] - 0.3) / 1.5, 0, 1))
at = me.attributes.get("stream") or me.attributes.new("stream", 'FLOAT', 'POINT'); at.data.foreach_set("value", mask)
me.update(); print("stream mask: %d vertices in channels" % int((mask > 0.5).sum()))
if not os.environ.get("NOSAVE"):
    bpy.ops.wm.save_mainfile()
