"""blender -b -P npy2exr_batch.py -- <dir>   : every p_####.npy in <dir> -> p_####.exr (half float, rows flipped for Blender)"""
import bpy, sys, os, glob, numpy as np
d = sys.argv[sys.argv.index("--") + 1]
s = bpy.context.scene.render.image_settings
s.file_format = 'OPEN_EXR'; s.color_depth = '16'; s.exr_codec = 'ZIP'; s.color_mode = 'RGB'
img = None
for f in sorted(glob.glob(f"{d}/p_*.npy")):
    out = f[:-4] + ".exr"
    if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(f):
        continue
    a = np.load(f).astype(np.float32); h, w, _ = a.shape
    rgba = np.ones((h, w, 4), np.float32); rgba[..., :3] = a
    if img is None or img.size[0] != w or img.size[1] != h:
        img = bpy.data.images.new("tmp", w, h, alpha=True, float_buffer=True)
    img.pixels.foreach_set(rgba[::-1].ravel())
    img.save_render(out, scene=bpy.context.scene)
print("converted", d)
