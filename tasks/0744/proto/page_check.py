"""Task 0744: the pick page checked headless (the pre-installed Chromium through Node's Playwright) at 1280 and 390 px:
no script errors, the sketch's sums give the prototype's hand sums, its release simulation the prototype's peaks (within
1 %), a mouse drag of a hook, the Take the bolts out button, the Copy line through the clipboard, and the page fits the
phone width. Run from the repository root: ``python3 tasks/0744/proto/page_check.py [--shots <folder>]`` – writes
``tasks/0744_page/page_check.json``."""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TASK = os.path.dirname(HERE)
PAGE = os.path.join(os.path.dirname(TASK), "0744_page")


def main():
    shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else ""
    env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    r = subprocess.run(["node", os.path.join(HERE, "page_check.js"), os.path.join(PAGE, "index.html"),
                        os.path.join(TASK, "data.json"), shots], env=env, capture_output=True, text=True)
    print(r.stdout, r.stderr)
    if r.returncode:
        sys.exit(r.returncode)
    with open(os.path.join(PAGE, "page_check.json"), "w", encoding="utf-8") as g:
        g.write(r.stdout)


if __name__ == "__main__":
    main()
