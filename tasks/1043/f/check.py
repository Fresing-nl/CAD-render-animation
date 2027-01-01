"""1043f measurements. Run in the repository venv from the root with 'edges' or 'maps'."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "tools")]


def edges():
    # The detail bands aren't physical meshes. Trace the centre of each
    # crossover on a common 2 m grid along the north side. Ignore movements
    # smaller than a quarter metre. Angles are changes of heading.
    import contourpy
    from test_place_far_h import Plain, edge
    from fresing_render.core import mountain_shape as MS, place_far as L, place_far_town as town

    def trace(label, x, y, z, values):
        contours = contourpy.contour_generator(x, y, z)
        for v in values:
            longest = turn = 0.
            for line in contours.lines(v):
                if len(line) < 3:
                    continue
                q = [line[0]]
                for point in line[1:]:
                    if np.linalg.norm(point-q[-1]) >= .25:
                        q.append(point)
                if len(q) < 3:
                    continue
                diff = np.diff(q, axis=0)
                headings = np.unwrap(np.arctan2(diff[:, 1], diff[:, 0]))
                angles = abs(np.diff(headings))
                turn = max(turn, np.degrees(angles.max()))
                pos = np.r_[0, np.cumsum(np.linalg.norm(diff, axis=1))]
                i = 0
                for j, a in enumerate(headings):
                    if abs(a - headings[i]) > np.radians(1.):
                        i = j
                    longest = max(longest, pos[j+1]-pos[i])
            print(label, v, round(longest, 2), round(turn, 2), flush=True)

    source = Plain()
    source.add("road", "primary", [(-160, 400), (-95, 780), (190, 1300), (160, 2500)])
    source.add("river", "river", [(200, 400), (170, 785), (310, 1840)])
    d = town.District(source, edge())
    x, y = np.arange(-500., 502., 2.), np.arange(500., 3602., 2.)
    X, Y = np.meshgrid(x, y)
    px = d.pixels(X.ravel(), Y.ravel(), 1.).reshape(X.shape)
    trace("houses", x, y, 8.5*px, (42, 18, 9))
    trace("woods", x, y, L.TREE*px, (48, 22, 15))
    trace("hedge", x, y, 3.*px, (17,))
    m = np.arange(-600., 601., 30.)
    ice = np.broadcast_to(m < 0., (len(m), len(m)))
    s = MS.Shape(MS.Measured(np.zeros_like(ice, float), -600., -600., 30., ice), "glacial_valley")
    x, y = np.arange(-40., 10., .5), np.arange(-500., 500., .5)
    X, Y = np.meshgrid(x, y)
    trace("ice", x, y, s._ice(X.ravel(), Y.ravel()).reshape(X.shape), (.5,))


def maps():
    import test_place_extras_break as cases
    from fresing_render.core import place_details as details, place_fit, world_check
    options = details.Options(frozenset({"mountains"}))
    for name in (*cases.N.MAPS, *cases.SEEDS):
        draw, ground = cases.chance(name) if isinstance(name, int) else cases.N.MAPS[name]
        rd = place_fit.work_out(lambda: cases.N.make(draw, ground), details=options)
        assert np.isfinite(rd.place.terrain.h).all()
        found = world_check.check(rd)
        wrong = [f for f in found if f.severity == "wrong"]
        print(name, "mountains" if rd.details.rocks else "plain", len(wrong), str(wrong[:1])[:180], flush=True)


if __name__ == "__main__":
    {"edges": edges, "maps": maps}[sys.argv[1]]()
