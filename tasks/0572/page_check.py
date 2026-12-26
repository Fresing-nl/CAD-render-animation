"""Task 0572: the pick page checked headless (the pre-installed Chromium through Node's Playwright) at 1280 and 390 px:
no script errors, the page's rules give the prototype's numbers (also nested and for two bars on one joint), the
mock-up's buttons work, and the page fits the phone width. This file works out the Python side and runs
``page_check.js``. Run from the repository root: ``~/venv/bin/python tasks/0572/page_check.py [--shots <folder>]``."""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lead_compose as C  # noqa: E402
import lead_motions as L  # noqa: E402
from test_lead_compose import crane  # noqa: E402


def lib_py():
    lib = crane()
    lib["Rig up"] = L.LeadMotion("Rig up", [C.ChildRow("Set up for work", 0, 80), C.ChildRow("Boom out", 80, 100)], 12)
    lib["Up, wait, down"] = L.LeadMotion("Up, wait, down", [C.ChildRow("Boom up", 0, 40),
                                                             C.ChildRow("Boom up", 60, 100, 100, 0)], 8)
    return lib


def main():
    lib = lib_py()
    ref = {n: {str(p): C.values(lib[n], p, lib) for p in range(0, 101, 5)}
           for n in ("Rig up", "Up, wait, down", "Set up for work")}
    shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else ""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(ref, f)
    page = os.path.join(os.path.dirname(HERE), "0572_page", "index.html")
    env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    r = subprocess.run(["node", os.path.join(HERE, "page_check.js"), page, f.name, shots], env=env,
                       capture_output=True, text=True)
    os.unlink(f.name)
    print(r.stdout, r.stderr)
    if r.returncode:
        sys.exit(r.returncode)
    with open(os.path.join(HERE, "page_check.json"), "w", encoding="utf-8") as g:
        g.write(r.stdout)


if __name__ == "__main__":
    main()
