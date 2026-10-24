"""Horizon / sun-visibility planner for 彼岸谷 shots (run with tools_venv/cv/bin/python): elevation angle of the real
terrain horizon (2 m hero, 8 m far, 32 m context) seen from a camera, for any azimuth; prints, per candidate camera,
the horizon at the giant's azimuth and the times when the low sun grazes / clears / hides behind the ridges (rim light,
backlight, shafts). Usage: python horizon.py  (edit CANDS)"""
import numpy as np, math, json
R = "~/Movies/NAIWA_BEYOND"
F = np.load(f"{R}/assets/dem/valley_fields.npz")
hz, hx, hy = F["h_z"], F["hx"], F["hy"]; fz, fx, fy = F["f_z"], F["fx"], F["fy"]
LAT, DEC, SKY_ROT = 35.0, -8.0, 75.0
PLANET_AZ, PLANET_EL = 85.0, 19.0


def sun_azel(h):
    phi, dl, H = math.radians(LAT), math.radians(DEC), math.radians(15.0 * (h - 12.0))
    se = math.sin(phi) * math.sin(dl) + math.cos(phi) * math.cos(dl) * math.cos(H)
    el = math.asin(max(-1, min(1, se)))
    az = math.atan2(math.sin(H), math.cos(H) * math.sin(phi) - math.tan(dl) * math.cos(phi)) + math.pi
    return (math.degrees(az) + SKY_ROT) % 360.0, math.degrees(el)


def height(x, y):
    if hx[0] <= x <= hx[-1] and hy[-1] <= y <= hy[0]:
        c = (x - hx[0]) / (hx[1] - hx[0]); r = (y - hy[0]) / (hy[1] - hy[0])
        return float(hz[int(round(r)), int(round(c))])
    if fx[0] <= x <= fx[-1] and fy[-1] <= y <= fy[0]:
        c = (x - fx[0]) / (fx[1] - fx[0]); r = (y - fy[0]) / (fy[1] - fy[0])
        return float(fz[int(round(r)), int(round(c))])
    return 0.0


def horizon(x, y, z, az, maxd=5000.0):
    a = math.radians(az); best = -90.0
    d = 4.0
    while d < maxd:
        h = height(x + d * math.sin(a), y + d * math.cos(a))
        best = max(best, math.degrees(math.atan2(h - z, d)))
        d *= 1.02
    return best


if __name__ == "__main__":
    CANDS = {   # name: (x, y, height above ground)
        "lagoon_W": (-640, 40, 1.6), "lagoon_SW": (-560, -180, 1.6), "mouth": (20, 30, 1.6), "flat_E": (300, 80, 1.6),
        "knoll": (80, 170, 1.6), "southslope": (150, -220, 1.6), "northslope": (60, 450, 1.6), "southhigh": (-100, -420, 1.6),
    }
    for n, (x, y, ha) in CANDS.items():
        z = height(x, y) + ha
        hp = horizon(x, y, z, PLANET_AZ)
        row = []
        for h in np.arange(6.0, 18.01, 0.25):
            saz, sel = sun_azel(h)
            hs = horizon(x, y, z, saz)
            row.append((h, sel - hs))
        lit = [f"{h:.2f}" for h, m in row if m > 0]
        graze = [f"{h:.2f}({m:+.1f})" for h, m in row if -2.0 < m < 3.0]
        print(f"{n:11s} z {z:6.1f}  horizon@giant {hp:5.1f} deg (giant 11..27 deg)  sun visible {lit[0] if lit else '-'}..{lit[-1] if lit else '-'}  grazing: {' '.join(graze)}")
