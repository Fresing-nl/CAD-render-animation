"""Write the demo's ship, wind park and quay into a folder (task 0077: the app's Fresing > Make demo project; task 0247:
"Vessel in a wind park").

    python make.py <out folder> [--cable-d 200] [--only assembly,park,quay] [--progress <file.json>]

Runs as its own program (Blender's Python with the bundled OpenCascade, like ``pccheck/heavy_scene.py``), so its
memory does not count for the app and Cancel can stop it at any moment. It imports this folder as a package of the
extension's folder (``package``): the relative imports work when it runs as a script, nothing of ``tools/`` needed. ``--progress`` writes
{"stage": "write", "done": i, "total": n} before each file. The file list and what each holds: ``layout.FILES``.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def package():
    """This folder as a package of the extension (its folder's own name when this runs as a script): the deck crane
    takes the cranes' kit from ``lifting_model`` beside it (task 0807e; as ``lifting_model/run.py``)."""
    if __package__:
        return importlib.import_module(__package__)
    top = os.path.dirname(HERE)
    if os.path.dirname(top) not in sys.path:
        sys.path.insert(0, os.path.dirname(top))
    return importlib.import_module(os.path.basename(top) + "." + os.path.basename(HERE))


def write_progress(path: str, **data) -> None:
    if not path:
        return
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        os.replace(tmp, path)
    except OSError:
        pass


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out", help="folder to write into (made if missing)")
    ap.add_argument("--cable-d", type=float, default=200.0, help="cable Ø in mm (50 … 500)")
    ap.add_argument("--only", default="", help="comma-separated keys of layout.FILES to write (default: all)")
    ap.add_argument("--progress", default="", help="a JSON file the progress is written to")
    a = ap.parse_args(argv)
    pkg = package().__name__
    layout = importlib.import_module(pkg + ".layout")
    params = importlib.import_module(pkg + ".params")
    only = tuple(k.strip() for k in a.only.split(",") if k.strip())
    unknown = [k for k in only if k not in layout.FILES]
    if unknown:
        ap.error("unknown file keys: " + ", ".join(unknown))
    t = time.time()
    write_progress(a.progress, stage="build", done=0, total=1)

    def progress(i, n):
        write_progress(a.progress, stage="write", done=i, total=n)

    S = layout.write(a.out, params.ShipParams(cable_d=a.cable_d), only=only, progress=progress)
    write_progress(a.progress, stage="done", done=1, total=1, seconds=round(time.time() - t, 1))
    print(f"done in {time.time() - t:.0f} s: " + ", ".join(f"{k} {v:.1f} s" for k, v in S.timings.items()), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
