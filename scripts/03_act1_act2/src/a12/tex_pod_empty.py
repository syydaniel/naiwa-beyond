"""Act 1 'the last seed': the hero pod texture (GPT 18) has five seeds painted in its holes, so the close-up
never says 'the last one'. Paint all five out with the papery interior of empty holes (soft circular patches, matched
in brightness); one real 3D seed is then set into a hole (src/a12/s_lastseed.py). -> tex/a12/18_dried_lotus_pod_empty.png"""
from PIL import Image, ImageDraw, ImageFilter, ImageStat
R = "~/Movies/NAIWA_BEYOND"
im = Image.open(f"{R}/tex/gpt2/18_dried_lotus_pod.png").convert("RGB")
# (seed centre, radius) in 1024 px, and the empty-hole centre each patch is taken from
SEEDS = [((373, 229), 64, (424, 420)), ((728, 296), 64, (663, 504)), ((553, 367), 64, (480, 587)),
         ((277, 631), 64, (244, 331)), ((796, 623), 64, (840, 429))]
out = im.copy()
for (sx, sy), r, (hx, hy) in SEEDS:
    box = (hx - r, hy - r, hx + r, hy + r)
    patch = im.crop(box)
    m = Image.new("L", (2 * r, 2 * r), 0); ImageDraw.Draw(m).ellipse((6, 6, 2 * r - 6, 2 * r - 6), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(7))
    # match the patch's mean to the ring of the destination hole just outside the seed
    ring = Image.new("L", im.size, 0); ImageDraw.Draw(ring).ellipse((sx - r - 10, sy - r - 10, sx + r + 10, sy + r + 10), fill=255)
    ImageDraw.Draw(ring).ellipse((sx - r + 2, sy - r + 2, sx + r - 2, sy + r - 2), fill=0)
    dst_mean = ImageStat.Stat(im, ring).mean; src_mean = ImageStat.Stat(patch, m).mean
    k = [max(0.6, min(1.4, d / max(1.0, s))) for d, s in zip(dst_mean, src_mean)]
    k = [0.5 * x + 0.5 for x in k]                                  # half way: interiors are darker than rims
    patch = Image.merge("RGB", [ch.point(lambda v, kk=kk: min(255, int(v * kk))) for ch, kk in zip(patch.split(), k)])
    out.paste(patch, (sx - r, sy - r), m)
out.save(f"{R}/tex/a12/18_dried_lotus_pod_empty.png")
print("wrote tex/a12/18_dried_lotus_pod_empty.png")
