"""Contact sheet old / new of the pictures of task 0728: python3 tasks/0728/sheet.py <out.png> <new folder> name [name ...]
Each row: the picture in docs/img (left) and the new one (right), both scaled to a common height of at most 360 px."""
import os
import subprocess
import sys

out, new, *names = sys.argv[1:]
img = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "img")
rows = []
for n in names:
    old_p, new_p = os.path.join(img, n + ".png"), os.path.join(new, n + ".png")
    if not os.path.exists(new_p):
        print("no new", n)
        continue
    r = f"/tmp/_sheet_{n}.png"
    subprocess.run(["convert", old_p, "-resize", "x360>", "(", new_p, "-resize", "x360>", ")", "+append", "-bordercolor", "gray30",
                    "-border", "2", "-gravity", "NorthWest", "-pointsize", "14", "-fill", "yellow", "-annotate", "+4+4", n, r], check=True)
    rows.append(r)
subprocess.run(["convert"] + rows + ["-background", "black", "-append", out], check=True)
