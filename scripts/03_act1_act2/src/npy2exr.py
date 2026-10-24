"""blender -b -P npy2exr.py -- in.npy out.exr [png16]   (rows top-down in npy, Blender wants bottom-up)"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]
arr = np.load(a[0]).astype(np.float32)
if arr.ndim == 2:
    arr = arr[None]
h, w, c = arr.shape
rgba = np.ones((h, w, 4), np.float32); rgba[..., :min(c, 4)] = arr[..., :4]
img = bpy.data.images.new("tmp", w, h, alpha=True, float_buffer=True)
img.pixels.foreach_set(rgba[::-1].ravel())
s = bpy.context.scene.render.image_settings
if len(a) > 2 and a[2] == "png16":
    s.file_format = 'PNG'; s.color_depth = '16'; s.color_mode = 'RGBA' if c == 4 else 'RGB'
    img.filepath_raw = a[1]; img.file_format = 'PNG'
    img.save_render(a[1], scene=bpy.context.scene)
else:
    s.file_format = 'OPEN_EXR'; s.color_depth = '16'; s.exr_codec = 'ZIP'; s.color_mode = 'RGBA' if c == 4 else 'RGB'
    img.save_render(a[1], scene=bpy.context.scene)
print("wrote", a[1], w, h)
