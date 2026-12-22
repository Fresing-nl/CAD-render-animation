"""python make_kit.py <out.zip> – the kit: its scripts, the prototype, and the app's own Python files (no models, no pictures)."""
import os, sys, zipfile
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(H, "..", "..", ".."))
T = "FresingWaterTest-1/"
with zipfile.ZipFile(sys.argv[1], "w", zipfile.ZIP_DEFLATED) as z:
    for f in ("Run water test.bat", "READ ME.txt", "water_kit.py", "water3d.py", "pack.py"):
        z.write(os.path.join(H, f), T + f)
    for f in ("flowpatch", "flow_gpu", "live", "looks", "scenes", "shapes", "fr"):
        z.write(os.path.join(H, "..", "proto", f + ".py"), T + "proto/" + f + ".py")
    z.write(os.path.join(R, "LICENSE"), T + "LICENSE.txt")
    for d, ds, fs in os.walk(os.path.join(R, "fresing_render")):
        ds[:] = [x for x in ds if x not in ("__pycache__", "data", "wheels", "installer_files")]
        for f in fs:
            if f.endswith((".py", ".toml", ".json")):
                p = os.path.join(d, f); z.write(p, T + os.path.relpath(p, R).replace(os.sep, "/"))
print(os.path.getsize(sys.argv[1]) / 1e6, "MB")
