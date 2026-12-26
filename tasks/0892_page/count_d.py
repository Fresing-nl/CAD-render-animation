"""Task 0892d: writes d/numbers.json – for every type at the lengths of the real ones: her sizes, weight, roof and mast over the water, triangles at the four levels (at rest, and the heaviest of rest and work).

    ~/venv/bin/python tasks/0892_page/count_d.py [design …]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", ".."), os.path.join(HERE, "..", "..", "tests")]
import bpy  # noqa: E402,F401
import test_harbour_boats as H  # noqa: E402
from fresing_render.core import boats as C  # noqa: E402
from fresing_render.core.boats import bake  # noqa: E402
from fresing_render.core.vehicles import kit  # noqa: E402

OUT = os.path.join(HERE, "d", "numbers")


def main():
    os.makedirs(OUT, exist_ok=True)
    for n in sys.argv[1:] or H.BOATS:
        rows, tri = [], {}
        for length in H.BOATS[n][1]:
            for work in (False, True):
                more = {k: q for k, q in H.alone(n).items() if k != "cranes" or length >= 12} if work else {}       # (no folding crane under 12 m)
                sp = H.spec(n, length=length, **more)
                for level in ("close", "near", "light", "far"):
                    m = bake.model(sp, level)
                    t = tri.setdefault(level, [0, 0])
                    k = int(kit.triangles(m.parts))
                    t[1] = max(t[1], k)
                    if not work and length == H.BOATS[n][1][len(H.BOATS[n][1]) // 2]:
                        t[0] = k
                    if level == "close" and not work:
                        top = lambda *w: max([float(p.V[:, 2].max()) for p in m.parts if len(p.V) and p.name.startswith(w)] or [0])                                      # noqa: E731
                        L = C.design(n).frame.layout(sp)
                        rows.append([length, round(L.beam, 2), round(L.depth, 2), round(L.draught, 2), round(L.weight), round(top("ROOF"), 1), round(top("MAST", "LAMP"), 1)])
        json.dump({"sizes": rows, "triangles": tri}, open(os.path.join(OUT, n + ".json"), "w"))
        print(n, rows, tri, flush=True)


if __name__ == "__main__":
    main()
