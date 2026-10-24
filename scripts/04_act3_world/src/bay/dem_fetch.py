"""Fetch a window of a remote tiled GeoTIFF (ArcticDEM v4.1 2 m mosaic) over an unreliable connection: parse the TIFF
index with tifffile over a range-request file object (curl, retried until every byte arrives), then fetch and decode only
the tiles under the window. Run with tools_venv/cv/bin/python.
usage: dem_fetch.py <url> <lat> <lon> <half_m> <out.npy>   (writes out.npy float32 + out.json with geo info)"""
import io, json, subprocess, sys, time
import numpy as np, tifffile
from pyproj import Transformer

URL, LAT, LON, HALF, OUT = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]


def get_range(a, b):
    """bytes [a, b] inclusive, retried until complete"""
    want = b - a + 1
    for k in range(40):
        r = subprocess.run(["curl", "-s", "-m", "90", "-A", "Mozilla/5.0", "-r", f"{a}-{b}", URL], capture_output=True)
        if len(r.stdout) == want:
            return r.stdout
        time.sleep(min(10, 1 + k))
    raise IOError(f"range {a}-{b} failed")


class HttpFile(io.RawIOBase):
    BLK = 1 << 16

    def __init__(self, size):
        self.size, self.pos, self.cache = size, 0, {}

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else (self.pos + off if whence == 1 else self.size + off); return self.pos

    def tell(self):
        return self.pos

    def read(self, n=-1):
        if n < 0:
            n = self.size - self.pos
        out = bytearray(); p = self.pos; end = min(self.size, p + n)
        while p < end:
            bi = p // self.BLK
            if bi not in self.cache:
                a = bi * self.BLK; self.cache[bi] = get_range(a, min(self.size, a + self.BLK) - 1)
            blk = self.cache[bi]; o = p - bi * self.BLK; take = min(len(blk) - o, end - p)
            out += blk[o:o + take]; p += take
        self.pos = p; return bytes(out)

    def readinto(self, b):
        d = self.read(len(b)); b[:len(d)] = d; return len(d)


head = subprocess.run(["curl", "-sI", "-m", "60", URL], capture_output=True, text=True).stdout
size = int([l.split(":")[1] for l in head.splitlines() if l.lower().startswith("content-length")][-1])
fh = HttpFile(size)
with tifffile.TiffFile(fh) as tif:
    pg = tif.pages[0]
    tw, th = pg.tilewidth, pg.tilelength; W, H = pg.imagewidth, pg.imagelength
    gt = pg.tags["ModelTiepointTag"].value; ps = pg.tags["ModelPixelScaleTag"].value
    x0, y0, dx, dy = gt[3], gt[4], ps[0], ps[1]
    nodata = float(pg.tags["GDAL_NODATA"].value) if "GDAL_NODATA" in pg.tags else -9999.0
    tr = Transformer.from_crs("EPSG:4326", "EPSG:3413", always_xy=True)
    cx, cy = tr.transform(LON, LAT)
    c0, c1 = int((cx - HALF - x0) / dx), int((cx + HALF - x0) / dx)
    r0, r1 = int((y0 - (cy + HALF)) / dy), int((y0 - (cy - HALF)) / dy)
    ntx = (W + tw - 1) // tw
    out = np.full((r1 - r0, c1 - c0), np.nan, np.float32)
    tiles = [(ty, tx) for ty in range(r0 // th, (r1 - 1) // th + 1) for tx in range(c0 // tw, (c1 - 1) // tw + 1)]
    print(f"image {W}x{H} tiles {tw}x{th}; window rows {r0}-{r1} cols {c0}-{c1}; {len(tiles)} tiles", flush=True)
    for k, (ty, tx) in enumerate(tiles):
        idx = ty * ntx + tx; off, cnt = pg.dataoffsets[idx], pg.databytecounts[idx]
        data = get_range(off, off + cnt - 1)
        arr, _, shape = pg.decode(data, idx)
        a = np.asarray(arr).reshape(th, tw).astype(np.float32)
        a[a == nodata] = np.nan
        gy0, gx0 = ty * th, tx * tw
        ys, ye = max(r0, gy0), min(r1, gy0 + th); xs, xe = max(c0, gx0), min(c1, gx0 + tw)
        out[ys - r0:ye - r0, xs - c0:xe - c0] = a[ys - gy0:ye - gy0, xs - gx0:xe - gx0]
        print(f"tile {k + 1}/{len(tiles)} ok ({cnt} bytes)", flush=True)
np.save(OUT, out)
json.dump(dict(url=URL, lat=LAT, lon=LON, half_m=HALF, res=dx, epsg=3413, x_min=x0 + c0 * dx, y_max=y0 - r0 * dy,
               centre_xy=[cx, cy], shape=list(out.shape)), open(OUT.replace(".npy", ".json"), "w"), indent=1)
print("saved", OUT, out.shape, "z %.1f..%.1f" % (np.nanmin(out), np.nanmax(out)), "nan", int(np.isnan(out).sum()))
