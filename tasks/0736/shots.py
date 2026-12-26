"""Task 0736: pictures of a page written by measure.py: ~/venv/bin/python tasks/0736/shots.py <page.html> <out prefix> [hall|mill]

outside, inside, doors half open (the page's own camera; three's coordinates: x, up, -y)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tests"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

FOV = 30
HALF = 14                      # % of the slider: the first roller door about half way
VIEWS = {"hall": {"outside": ([42, 14, 28], [24, 3, -8]), "inside": ([50, 2.2, -24], [26, 2.5, -8]),
                  "half": ([26, 2.0, -9], [45, 2.8, -0.5])},
         "mill": {"outside": ([25, 9, 25], [12.5, 2.4, -3]), "inside": ([4, 2.4, -2], [12, 1.6, -8]),
                  "half": ([15.5, 2.6, 11], [11, 2.6, 0])}}

if __name__ == "__main__":
    from test_web_player import probe
    page, out, which = sys.argv[1], sys.argv[2], sys.argv[3]
    steps = []
    for name, (eye, at) in VIEWS[which].items():
        steps += [{"eval": f"frPage.setMotion(0, {HALF if name == 'half' else 0}), 0"},
                  {"eval": f"frPage.setCamera({eye}, {at}), 0"}, {"wait": 1200}, {"shot": f"{out}_{name}.png"}]
    print({k: v for k, v in probe(page, steps, query="soft=0", size="1100x650").items() if k in ("ok", "errors")})
