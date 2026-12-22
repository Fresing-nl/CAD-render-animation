"""Task 0736: pictures of a page written by measure.py: ~/venv/bin/python tasks/0736/shots.py <page.html> <out prefix> [hall|mill]

outside, inside, doors half open (the page's own camera; three's coordinates: x, up, -y)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tests"))
from test_web_player import probe  # noqa: E402

VIEWS = {"hall": {"outside": ([42, 14, 28], [24, 3, -8]), "inside": ([50, 2.2, -24], [26, 2.5, -8]),
                  "half": ([26, 2.0, -9], [45, 2.8, -0.5])},
         "mill": {"outside": ([32, 12, 18], [12, 2, -6]), "inside": ([3, 2.0, -3], [12, 2, -8]),
                  "half": ([14, 1.8, -9], [6, 2.0, 0])}}

if __name__ == "__main__":
    page, out, which = sys.argv[1], sys.argv[2], sys.argv[3]
    steps = []
    for name, (eye, at) in VIEWS[which].items():
        steps += [{"eval": f"frPage.setMotion(0, {50 if name == 'half' else 0}), 0"},
                  {"eval": f"frPage.setCamera({eye}, {at}), 0"}, {"wait": 1200}, {"shot": f"{out}_{name}.png"}]
    print({k: v for k, v in probe(page, steps, query="soft=0", size="1100x650").items() if k in ("ok", "errors")})
