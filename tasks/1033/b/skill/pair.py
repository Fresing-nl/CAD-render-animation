"""python pair.py first second output.jpg [shuffle] — keep printed key separate."""
import secrets
import sys
from PIL import Image, ImageOps

a, b, out, *options = sys.argv[1:]
if options and secrets.randbelow(2):
    a, b = b, a
left, right = [ImageOps.exif_transpose(Image.open(path)).convert("RGBA") for path in (a, b)]
if left.size != right.size:
    raise ValueError("Match camera and crop first")
w, h = left.size
board = Image.new("RGB", (2*w+8, h), (128, 128, 128))
for x, picture in [(0, left), (w+8, right)]:
    board.paste(picture, (x, 0), picture)
with open(out, "xb") as dest:
    board.save(dest, format="JPEG", quality=93, subsampling=0)
print("Left", a, "Right", b)
