"""Task 0657 prep: the gear-strip pictures, EN 1492 (rows 1, 3) vs an invented company table (rows 2, 4).
Run from the repository on the prep branch: python tasks/0657_prep/make_picture.py <out.png>"""
import sys, numpy as np
sys.path.insert(0, ".")
from fresing_render.core import lifting_pictures as LP, sling_standard as SS
EX = {"name":"Example Lifting Ltd slings","id":"x","version":1,"slings":{
 "round_sling":{"rows":[{"wll":1,"colour":"violet","width":40,"thickness":6},{"wll":2,"colour":"green","width":55,"thickness":8},
   {"wll":3.2,"colour":"#1E88E5","width":62,"thickness":9},{"wll":5,"colour":"red","width":80,"thickness":11}],"lengths":[1,2]},
 "web_sling":{"rows":[{"wll":2,"colour":"#2E7D32","width":50,"thickness":7},{"wll":4,"colour":"#F9A825","width":100,"thickness":7}],"lengths":[1]}}}
std = SS.read(EX)
def pic(kind, node, W=256):
    pos, col = LP.shade(LP.parts_of(kind, node), LP.VIEW.get(kind, LP.DEFAULT_VIEW))
    big = LP.raster(pos, col, W*LP.SAMPLES)
    img = LP.finish(big, LP.SAMPLES)
    bg = np.full(img.shape[:2]+(3,), 0.16)
    return img[..., :3] + bg*(1-img[..., 3:4])
rows = []
for kind, wlls in (("round_sling", (1, 2, 3, 5)), ("web_sling", (2, 4))):
    top = [pic(kind, {"kind": kind, "wll": w}) for w in wlls]
    bot = [pic(kind, {"kind": kind, **SS.stamp({}, kind, w if kind=="web_sling" or w!=3 else 3.2, std)}) for w in wlls]
    rows.append((top, bot))
pad = lambda L: np.concatenate(L + [np.full_like(L[0], 0.16)]*(4-len(L)), axis=1)
img = np.concatenate([pad(rows[0][0]), pad(rows[0][1]), pad(rows[1][0]), pad(rows[1][1])], axis=0)
img = img[::-1]
img = (np.clip(img, 0, 1)*255).astype(np.uint8)
H, W = img.shape[:2]
open(sys.argv[1], "wb").write(LP.png_bytes(np.concatenate([img/255.0, np.ones((H, W, 1))], axis=2).astype(np.float32)))
print(H, W)
