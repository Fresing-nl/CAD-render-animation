"""The made-up test pack as an installer gets it (task 0358): ``FresingAssets-<version>.zip`` + a test pin.

    ~/venv/bin/python tools/make_test_assets_zip.py <out folder> [--version 1.0.0] [--from <pack folder>]

Writes into ``<out folder>``:

    FresingAssets-<version>.zip   the test pack (0354's ``pccheck/assets_test_pack``) under its top folder Fresing Assets/
    assets_pin.json               a pin for that zip, in the form of ``installer/assets_pin.json`` (its address is the one
                                  a real release of that version would have; the tests never download it)
    assets.json                   the listing an app release would carry (``core/assets_install.listing_from_pin``)

GitHub's build job runs it for the Windows install test until a real pack is pinned (task 0365); the tests use it too.
Needs Blender (``bpy``) to make the pack, unless ``--from`` names a pack folder made already.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from fresing_render.core import assets_install as ai  # noqa: E402
from fresing_render.core import assets_pack as ap  # noqa: E402

def make(out: str, version: str = "1.0.0", source: str = "") -> dict:
    os.makedirs(out, exist_ok=True)
    tmp = None
    if not source:
        tmp = tempfile.mkdtemp(prefix="assets_test_pack_")
        source = os.path.join(tmp, ap.FOLDER)
        env = dict(os.environ)
        env.pop(ap.ENV, None)
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_test_assets_pack.py"), source,
                        "--version", version], check=True, env=env)
    z = os.path.join(out, f"FresingAssets-{version}.zip")
    ai.write_zip(source, z)
    pin = ai.pin_for(z, version)
    with open(os.path.join(out, ai.PIN), "w", encoding="utf-8") as f:
        json.dump(pin, f, indent=1)
    with open(os.path.join(out, ai.LISTING), "w", encoding="utf-8") as f:
        json.dump(ai.listing_from_pin(pin), f, indent=1)
    if tmp:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    return pin


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("out")
    a.add_argument("--version", default="1.0.0")
    a.add_argument("--from", dest="source", default="", help="a pack folder made already (holding pack.json)")
    args = a.parse_args(argv)
    pin = make(args.out, args.version, args.source)
    print(f"test pack {pin['version']}: {pin['file']}, {pin['bytes']} bytes, sha256 {pin['sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
