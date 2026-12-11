"""Task 0645: fetch the study's Poly Haven 360° photos (CC0) into a cache folder outside the repository.

Uses the app's own Poly Haven rules (``core/polyhaven``: our program's name on every request, only its hosts, the MD5
checked). Photos are never committed (size); the page names each one with a link to its Poly Haven page.

    python3 tasks/0645/get_photos.py <folder> [--res 2k 4k] [--only factory_yard] [--backplates]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
from fresing_render.core import polyhaven as PH  # noqa: E402

VERSION = "0.2.450"
PHOTOS = {   # id: what it stands for in the study
    "docklands_02": "quay / harbour, sun",
    "factory_yard": "industrial yard, things close (crates, lamp post)",
    "abandoned_parking": "open concrete ground, sun",
    "mall_parking_lot": "car park, painted lines",
    "urban_street_02": "street with walls and a fence close, overcast",
    "autumn_field": "field (grass)",
    "hangar_interior": "indoors: a hangar hall",
    "learner_park": "dusk: sunset over a car park",
}


def fetch(url: str, path: str, md5: str = "") -> None:
    if os.path.isfile(path) and (not md5 or hashlib.md5(open(path, "rb").read()).hexdigest() == md5):
        return
    data = PH.get(url, VERSION, 2 * 1024 ** 3, timeout=600)
    if md5 and hashlib.md5(data).hexdigest() != md5:
        raise SystemExit(f"MD5 differs: {url}")
    with open(path + ".part", "wb") as f:
        f.write(data)
    os.replace(path + ".part", path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--res", nargs="+", default=["2k"])
    ap.add_argument("--fmt", default="exr")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--backplates", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.folder, exist_ok=True)
    info = {}
    for pid in a.only or PHOTOS:
        files = PH.get_json(PH.files_url(pid), VERSION, PH.MAX_FILES)
        meta = PH.get_json(f"{PH.API}/info/{pid}", VERSION, PH.MAX_FILES)
        info[pid] = {k: meta.get(k) for k in ("name", "authors", "attributes", "max_resolution", "evs_cap",
                                               "whitebalance", "date_taken", "coords")}
        for res in a.res:
            f = files["hdri"][res][a.fmt]
            path = os.path.join(a.folder, f"{pid}_{res}.{a.fmt}")
            fetch(f["url"], path, f.get("md5", ""))
            print(pid, res, round(os.path.getsize(path) / 1e6, 1), "MB", flush=True)
        if a.backplates and files.get("backplates"):
            for name, bp in files["backplates"].items():
                jpg = bp.get("jpg_pretty") or bp.get("jpg_plain") or next(iter(bp.values()))
                if isinstance(jpg, dict) and "url" in jpg:
                    fetch(jpg["url"], os.path.join(a.folder, f"{pid}__{name}.jpg"), jpg.get("md5", ""))
                    print(pid, "backplate", name, flush=True)
    with open(os.path.join(a.folder, "info.json"), "w") as f:
        json.dump(info, f, indent=1)


if __name__ == "__main__":
    main()
