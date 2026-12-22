import os, sys, zipfile
o = sys.argv[1]
with zipfile.ZipFile(os.path.join(o, "Water results.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(o)):
        if f.endswith((".txt", ".json", ".mp4", ".png")):
            z.write(os.path.join(o, f), f)
