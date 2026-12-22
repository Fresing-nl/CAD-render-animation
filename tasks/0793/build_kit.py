"""Study 0793: packs kit A - the kit folder's files + the three models made by make_models.py - into one zip.

  python build_kit.py <folder with gantry/ stress/ ship/> <out.zip>
"""
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = "FresingEngineTest"


def main():
    models, out = sys.argv[1:3]
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for d, ds, fs in os.walk(os.path.join(HERE, "kit")):
            ds[:] = [x for x in ds if x not in ("__pycache__", "results", "models", ".godot", "Saved", "Intermediate")]
            for f in fs:
                p = os.path.join(d, f)
                z.write(p, f"{TOP}/" + os.path.relpath(p, os.path.join(HERE, "kit")))
                n += 1
        for m in ("gantry", "stress", "ship"):
            for f in ("project.blend", "scene.glb", "meshes.glb", "model.json", "sky.hdr"):
                z.write(os.path.join(models, m, f), f"{TOP}/models/{m}/{f}")
                n += 1
        z.write(os.path.join(HERE, "..", "..", "tests", "data", "test_gantry.step"), f"{TOP}/models/gantry/test_gantry.step")
    print(n + 1, "files,", round(os.path.getsize(out) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
