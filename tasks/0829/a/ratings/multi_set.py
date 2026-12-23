"""0829a: two cranes on one set – does the set's rating (gear window) count two starts right?

    ~/venv/bin/python tasks/0829/a/ratings/multi_set.py"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
from fresing_render.core import lifting_set as LS
g = LS.Graph()
for i in range(2):
    h = g.add("crane_hook"); s = g.add("round_sling", wll=5.0, length=3.0); e = g.add("lift_point")
    g.link(h, s); g.link(s, e)
print("problems said:", LS.problems(g, solving=True))
r = LS.rate(g, 0.0, load=8000.0)
print("rating", r.rating, r.words, [(x.title, round(x.use, 2)) for x in r.rows])
