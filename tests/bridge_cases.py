"""Invented crossings for the great bridges (task 1035e): one or more for every kind; used by the tests and by ``tools/make_bridge_pictures.py``."""

import numpy as np

from fresing_render.core import bridge_plan as BP

CASES = {}


def valley(depth, a, b, bank, slope):
    """Ground (x, y) -> z: ``depth`` between ``a`` and ``b``, up to ``bank`` over ``slope`` m on both sides."""
    def g(x, y):
        x = np.asarray(x, float)
        d = np.where(x < a, a - x, np.where(x > b, x - b, 0.0))
        t = np.clip(d / slope, 0.0, 1.0)
        return depth + (bank - depth) * (1.35 * t - 0.35 * t ** 3) / 1.0 + 0.0 * np.asarray(y, float)
    return g


def case(name, long, z, wet, cls="", kind="", tags=None, country="NL", year=2005, bank=None, at=None, depth=-8.0, slope=25.0, over=(), **edits):
    h = 0.5 * wet
    CASES[name] = dict(line=[(-0.5 * long, 0, z), (0.5 * long, 0, z)], over=[BP.Over("water", 0.5 * long - h, 0.5 * long + h, 0.0, cls, at), *over], tags=tags or {"highway": "primary"},
                       country=country, year=year, ground=valley(depth, -h, h, z - 0.3 if bank is None else bank, slope), edits={**({"kind": kind} if kind else {}), **edits})


case("box", 420, 9, 220, "Va", "box", {"highway": "trunk"})
case("arch_over", 190, 7, 130, "Va", "steel_arch")
case("arch_under", 360, 75, 60, "", "steel_arch", slope=190.0, year=1978, country="US")
case("concrete_arch", 240, 48, 20, "", "concrete_arch", slope=110.0, country="CH", year=1932)
case("viaduct", 330, 34, 34, "", "viaduct", {"highway": "secondary"}, year=1862, country="DE", slope=150.0)
case("aqueduct", 280, 38, 34, "", "viaduct", {"waterway": "canal", "bridge": "aqueduct"}, year=1805, country="GB", slope=120.0)
case("truss", 330, 8, 250, "", "truss", year=1910)
case("cantilever", 620, 46, 400, "sea", "truss", year=1935, country="US", grade=0.06, span=280.0)
case("stayed", 700, 22, 420, "VIb", "stayed", {"highway": "trunk"}, year=2003)
case("stayed_one", 520, 14, 300, "Va", "stayed", year=1996, pylons=1, lean=10.0)
case("suspension", 2500, 40, 1700, "ocean", "suspension", {"highway": "motorway"}, year=1998, country="DK", depth=-25.0, span=1400.0)
case("suspension_old", 1100, 38, 600, "sea", "suspension", year=1932, country="US", depth=-15.0)
case("bascule", 150, 5, 60, "Va", "bascule")
case("bascule_two", 170, 5, 70, "VIb", "bascule", year=1928, country="US")
case("lift", 240, 6, 150, "Va", "lift", year=1927, country="US")
case("lift_new", 240, 6, 150, "Va", "lift", year=2015, country="FR")
case("swing", 190, 5, 110, "Va", "swing", year=1905, country="GB")
case("swing_new", 190, 5, 110, "Va", "swing", year=2008)
case("draw", 60, 2.6, 26, "I", "draw", {"highway": "residential"}, year=1890, depth=-3.0, slope=8.0)
case("draw_two", 70, 3, 40, "IV", "draw", {"highway": "residential"}, year=1935, depth=-4.0, slope=8.0)
case("causeway", 900, 3, 860, "RC", "causeway", year=1982, country="US", depth=-4.0)


def plan(name, **more):
    c = {**CASES[name], **more}
    return BP.plan(name, c["line"], c["tags"], c["over"], ground=c["ground"], country=c["country"], year=c["year"], seed=3, edits=c["edits"])
