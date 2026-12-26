"""Task 0892e: triangles of every type as shown and in its heaviest size or set-up -> e/triangles_<type>.json, put together by make_page_e.py.

    ~/venv/bin/python tasks/0892_page/count_offshore.py <type> [<type> ...]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", ".."), os.path.join(HERE, "..", "..", "tests")]
import bpy  # noqa: E402, F401
from test_offshore_boats import BOATS, MOST, spec  # noqa: E402
from fresing_render.core.boats import bake  # noqa: E402

for n in sys.argv[1:]:
    _kind, sizes, sets, _moves = BOATS[n]
    ways = [{}] + [{"length": v} for v in sizes] + list(sets)
    out = {}
    for level, word in (("close", "Close-up"), ("near", "Normal"), ("light", "Light"), ("far", "Far")):
        c = [bake.triangles(bake.model(spec(n, **w), level)) for w in ways]
        out[word] = [c[0], max(c), MOST[level]]
    json.dump(out, open(os.path.join(HERE, "e", f"triangles_{n}.json"), "w"))
    print(n, out, flush=True)
