"""Write the invented round-faces test model as a STEP assembly (task 0608: each round face keeps its own radius).

    ~/venv/bin/python tools/make_test_round_faces.py tests/data/test_round_faces.step

All sizes in mm, Z up; every part is one solid, placed by its own coordinates (identity matrices), a direct child of
the root assembly "TEST.ROUNDFACES". Each part has several round faces on ONE axis line – the case where the importer
used to give every face the line's largest radius:

  LUG        task 0122's lug: plate x -40..40, y 0..20, z 0..80 with a round top R40 about the line y-wise through
             (0, *, 80) and a bore Ø40.4 (r 20.2) on the same line.
  PADEYE     study 0505's numbers: plate x 360..600, y 0..30, z 0..200 with a round end R120 about the line y-wise
             through (480, *, 200) and a bore Ø76 (r 38) on it.
  SHAFT      a stepped shaft standing on the line z-wise through (800, 60, *): r 15 for z 0..50, r 25 for z 50..130,
             r 35 for z 130..160 (three radii on one line).
  CONE       a cylinder r 12, z 0..60, with a cone r 25 -> r 10, z 60..100, on the line z-wise through (1000, 60, *).
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from fresing_render.demo_model import geom as G  # noqa: E402

GREY = (0.42, 0.43, 0.45)

# (name, axis point, axis direction, [radii of its round faces, largest last]) – the tests read these
EXPECT = {
    "LUG": ((0.0, 0.0, 80.0), (0.0, 1.0, 0.0), [20.2, 40.0]),
    "PADEYE": ((480.0, 0.0, 200.0), (0.0, 1.0, 0.0), [38.0, 120.0]),
    "SHAFT": ((800.0, 60.0, 0.0), (0.0, 0.0, 1.0), [15.0, 25.0, 35.0]),
    "CONE": ((1000.0, 60.0, 0.0), (0.0, 0.0, 1.0), [12.0, 25.0]),
}


def _eye_plate(x0, x1, thick, top, r_end, r_bore):
    """A plate x0..x1, y 0..thick, z 0..top, its top a half round R r_end about the y-line through the middle at z top,
    a bore r_bore on that line."""
    cx = 0.5 * (x0 + x1)
    body = G.fuse(G.box(x0, 0.0, 0.0, x1 - x0, thick, top),
                  G.cyl(r_end, thick, (cx, 0.0, top), (0.0, 1.0, 0.0)))
    return G.cut(body, G.cyl(r_bore, thick + 2.0, (cx, -1.0, top), (0.0, 1.0, 0.0)))


def lug():
    return _eye_plate(-40.0, 40.0, 20.0, 80.0, 40.0, 20.2)


def padeye():
    return _eye_plate(360.0, 600.0, 30.0, 200.0, 120.0, 38.0)


def shaft():
    p = (800.0, 60.0)
    return G.fuse(G.cyl(15.0, 50.0, (*p, 0.0)), G.cyl(25.0, 80.0, (*p, 50.0)), G.cyl(35.0, 30.0, (*p, 130.0)))


def cone():
    p = (1000.0, 60.0)
    return G.fuse(G.cyl(12.0, 60.0, (*p, 0.0)), G.cone(25.0, 10.0, 40.0, (*p, 60.0)))


def build() -> G.Asm:
    root = G.Asm("TEST.ROUNDFACES")
    for name, make in (("LUG", lug), ("PADEYE", padeye), ("SHAFT", shaft), ("CONE", cone)):
        root.add(G.Part(name, make(), GREY))
    return root


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    G.write_step(build(), argv[0])
    print(f"wrote {argv[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
