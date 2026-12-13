"""Task 0616: the pick page checked headless (the pre-installed Chromium through Node's Playwright) at 1280 and 390 px:
no script errors, mock-up B shows the prototype's hook heights for every sea and winch mode, the passive unit on its end
stops and the winch at its limit are said, mock-up A turns red in a no-slew sector and over the chart, the A-frame kind
shows the prototype's numbers, the Copy line, and the page fits the phone width. Run from the repository root:
``python3 tasks/0616_page/page_check.py [--shots <folder>]`` – writes ``page_check.json``."""

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else ""
    env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    src = os.path.join(os.path.dirname(HERE), "0616")
    r = subprocess.run(["node", os.path.join(HERE, "page_check.js"), os.path.join(HERE, "index.html"),
                        os.path.join(src, "frames.json"), os.path.join(src, "data.json"), shots],
                       env=env, capture_output=True, text=True)
    print(r.stdout, r.stderr)
    if r.returncode:
        sys.exit(r.returncode)
    with open(os.path.join(HERE, "page_check.json"), "w", encoding="utf-8") as g:
        g.write(r.stdout)


if __name__ == "__main__":
    main()
