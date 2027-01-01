"""1018k – 40 close houses for the 1023a checker, without changing either checkout.

Run in the project venv with the other checkout's fresing_render/core/build_check.py
as the sole argument. The checker used for the page was ccce9b7a8.
"""
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

import bpy  # noqa: F401   brings mathutils
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.core import building_draw as D, building_gen as G  # noqa: E402


ROOF = {"tiles", "roof", "ridge", "verge", "valley", "chimney", "pot", "gutter", "downpipe", "flashing",
        "roof window", "antenna", "eaves", "dormer", "solar", "rail"}


def parts(d):
    """Split by picking tag, keeping all other geometry as support. A tag may join many components."""
    m = d.whole()
    triangles = m.fan()
    tags = np.repeat(m.tag, m.N)[triangles[:, 0]]
    rest = np.zeros(len(tags), dtype=bool)

    def part(mask, name, slot):
        ids, indices = np.unique(triangles[mask], return_inverse=True)
        return SimpleNamespace(name=name, V=m.V[ids], T=indices.reshape(-1, 3), node=slot)

    for k in np.unique(tags):
        slot, what = d.place(k)
        if what in ROOF and (what != "rail" or "/" not in slot):
            yield part(tags == k, slot + " " + what, slot)
        else:
            rest |= tags == k
    yield part(rest, "rest of building", "structure")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(sys.argv[1]).resolve().parent))
    import build_check

    for style in ("gb_thirties", "it_old_town", "nl_thirties", "plain"):
        for i in range(10):
            b = G.make("detached", i, style=style)
            start = time.perf_counter()
            d = D.draw(b, "close")
            draw = time.perf_counter() - start
            errors = build_check.inspect(list(parts(d)))
            print(json.dumps([style, i, d.level, d.mesh.triangles(), max((p.pack.triangles() for p in d.puts), default=0),
                              draw, [[a.kind, a.names, a.point, a.depth] for a in errors]], default=float), flush=True)
