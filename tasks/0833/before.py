"""Task 0833a: the random sets of ``tests/test_gear_rating_0833a.py`` rated by ``lifting_set.rate`` of an older revision
and of this tree, against the hand calculation: how many are greener than it, and by how much.

    ~/venv/bin/python tasks/0833/before.py [<revision>]"""
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests"), os.path.join(ROOT, "tasks", "0812")]
import compare  # noqa: E402
import gear_hand_0833a as H  # noqa: E402
from fresing_render.core import lifting_set as NEW  # noqa: E402

old = compare.before(sys.argv[1] if len(sys.argv) > 1 else "8c273d92")
for name, mod in (("before", old), ("now", NEW)):
    rated = greener = 0
    worst = 1.0
    for seed in range(4):
        rng, done = random.Random(8330 + seed), 0
        while done < 300:
            d, angle, share, hitch = H.random_set(rng)
            if NEW.problems(d):
                continue
            done += 1
            r = mod.rate(d, angle, derate=share, hitch=hitch)
            hand, _w = H.by_hand(d, angle, share, hitch)
            if not r.rating:
                continue
            rated += 1
            use = max((r.rating * p + own) / may for p, own, may in hand.values())
            greener += use > 1.0005
            worst = max(worst, use)
    print(f"{name}: 1200 sets, {rated} with a rating, {greener} greener than by hand; "
          f"loaded to its rating the worst set's weakest piece carries {worst:.0%} by hand")
