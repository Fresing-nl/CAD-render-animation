"""0829a: does the gear window's rating count the mass of a spreader for the legs ABOVE it? By hand it must.

    ~/venv/bin/python tasks/0829/a/ratings/own_mass.py"""
import os, sys, math
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
from fresing_render.core import lifting_set as LS, lifting as L
G = 9.80665
for ref in ("SB-10", "SB-25", "SB-50", "LF-20"):
    it = LS.default_lookup("builtin:" + ref)
    n = LS.numbers({"kind": "spreader", "ref": "builtin:" + ref})
    g = LS.Graph()
    h = g.add("crane_hook")
    top = g.add("chain", wll=5.0, length=6.0, diameter=16)
    s = g.add("spreader", ref="builtin:" + ref)
    g.link(h, top); g.link(top, s)
    for i in range(2):
        a, e = g.add("round_sling", wll=50.0, length=2.0), g.add("lift_point")
        g.link(s, a, i); g.link(a, e)
    load = 4900.0
    r = LS.rate(g, 0.0, load=load)
    hand = (load + n.mass) / 5000.0
    c4 = L.wll_use((load + n.mass) * G, 5000.0, item="top leg")
    print(f"{ref}: own mass {n.mass:.0f} kg; load 4900 kg on one 5 t leg above it: the app {r.row(top).use:.0%}, by hand {hand:.0%}"
          f" (the plan's row: {c4.use:.0%} {c4.status}); the app's rating {r.rating:.0f} kg, by hand {5000 - n.mass:.0f} kg")

# the usual way to hang it: two top slings at 40 degrees (a frame hung by two), against the plan's C2 row (two_leg)
b = 40.0
for ref in ("SB-10", "SB-25", "LF-20"):
    n = LS.numbers({"kind": "spreader", "ref": "builtin:" + ref})
    g = LS.Graph()
    h, s = g.add("crane_hook"), g.add("spreader", ref="builtin:" + ref)
    ups = [g.add("wire", wll=5.0, length=2.0, diameter=20) for _ in range(2)]
    for i, u in enumerate(ups):
        g.link(h, u, i)
        g.link(u, s)
        g.links[-1]["in"] = i
    for i in range(2):
        a, e = g.add("round_sling", wll=20.0, length=2.0), g.add("lift_point")
        g.link(s, a, i); g.link(a, e)
    assert not LS.problems(g), LS.problems(g)
    load = 6300.0
    r = LS.rate(g, {u: b for u in ups}, load=load)
    x = math.tan(math.radians(b))
    c2 = L.two_leg(load + n.mass, (-x, 0, 0), (x, 0, 0), (0, 0, 1), leg_wll=5000.0)
    hand = (load + n.mass) / 2 / math.cos(math.radians(b)) / 5000
    print(f"{ref} on two 5 t top slings at {b:.0f} deg, load {load:.0f} kg: the app {r.row(ups[0]).use:.0%} (rating {r.rating:.0f} kg), by hand"
          f" {hand:.0%}, the plan's C2 row {c2.use:.0%} {c2.status}")
