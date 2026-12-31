"""python outline.py photo render-with-alpha.png output.png"""
import sys
from PIL import Image, ImageFilter, ImageChops, ImageOps

photo, render, out = sys.argv[1:]
base = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
fg = Image.open(render)
if fg.size != base.size or "A" not in fg.getbands():
    raise ValueError("Use matching pixel sizes and a transparent render")
mask = fg.getchannel("A").point(lambda x: 255 if x >= 128 else 0)
if mask.getextrema() != (0, 255):
    raise ValueError("Need both object and background")
edge = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(3)),
                           mask.filter(ImageFilter.MinFilter(3)))
base.paste((0, 245, 255), mask=edge)
with open(out, "xb") as dest:
    base.save(dest, format="PNG")
