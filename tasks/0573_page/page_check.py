"""Task 0573: the pick page checked headless (the pre-installed Chromium through Node's Playwright) at 1280 and 390 px:
no script errors, the mock-up shows the prototype's shares, an event stop, the tandem limit and the hand-over warning
work, the Copy line, and the page fits the phone width. Run from the repository root:
``python3 tasks/0573_page/page_check.py [--shots <folder>]`` – writes ``page_check.json``."""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else ""
    env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    r = subprocess.run(["node", os.path.join(HERE, "page_check.js"), os.path.join(HERE, "index.html"),
                        os.path.join(os.path.dirname(HERE), "0573", "frames.json"), shots],
                       env=env, capture_output=True, text=True)
    print(r.stdout, r.stderr)
    if r.returncode:
        sys.exit(r.returncode)
    with open(os.path.join(HERE, "page_check.json"), "w", encoding="utf-8") as g:
        g.write(r.stdout)


if __name__ == "__main__":
    main()
