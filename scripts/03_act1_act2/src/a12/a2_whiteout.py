"""A2 re-entry: the light swells to white over the last 12 frames (A3 opens in a bright sky). System python (PIL).
Marks done frames with a .white file so a re-run never whitens twice. arg: the A2 frame dir."""
import os, sys
from PIL import Image
D = sys.argv[1] if len(sys.argv) > 1 else "~/Movies/NAIWA_BEYOND/work/bay/full/A2"
total = 120
for i in range(total - 11, total + 1):
    p = f"{D}/f{i:04d}.png"
    if os.path.exists(p) and not os.path.exists(p + ".white"):
        im = Image.open(p).convert("RGB"); k = ((i - (total - 12)) / 12.0) ** 1.7
        Image.blend(im, Image.new("RGB", im.size, (255, 248, 236)), k).save(p); open(p + ".white", "w").close()
print("whiteout done", D)
