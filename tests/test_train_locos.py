"""The locomotives of task 0905c1: a heavy electric one, a six-axle diesel, a three-axle shunter – real sizes, steps in depth, lamps, the three levels, their choices."""
from __future__ import annotations

SECS = 113      # until a run has recorded it (task 1022)

import numpy as np
import pytest

pytest.importorskip("bpy")

import train_measure as T                                                              # noqa: E402
from fresing_render.core import vehicles as V                                          # noqa: E402
from fresing_render.core.vehicles import modular, train_frame as F                     # noqa: E402

LOCOS = {"electric_six": "loco_seventy", "diesel_six": "loco_low", "shunter_new": "balcony"}
MINE = {"loco_seventy", "loco_low", "loco_hood", "balcony", "six", "six_large", "stiff", "diesel", "screw_wide", "fuel_tank"}


@pytest.mark.parametrize("design", LOCOS)
def test_it_has_the_real_one_s_sizes(design):
    measure, rows, _deep = T.SHEETS[design]
    wrong = [r[:4] for r in T.table(measure(f"rail_{design}"), rows) if not r[5]]
    assert not wrong


@pytest.mark.parametrize("design", LOCOS)
def test_every_piece_stands_before_or_behind_its_neighbour(design):
    wrong = [s for s in T.steps(f"rail_{design}", T.SHEETS[design][2]) if s[1] is None or s[1] < s[2]]
    assert not wrong


@pytest.mark.parametrize("design", LOCOS)
def test_white_in_front_red_behind_at_both_ends(design):
    lay, ps = T.loco(f"rail_{design}")
    heads = sorted(((p.at[0], m) for p, m in ps if p.module.id == LOCOS[design] and p.module.role == "head"), key=lambda q: -q[0])
    assert len(heads) == 2
    for (_x, m), end, way in zip(heads, ("front", "rear"), (1, -1)):
        want = {F.LAMPS[end, "white"]: 3, F.LAMPS[end, "red"]: 2}
        assert {f: sum(q.function == f for q in m.lamps) for f in want} == want, end
        assert all(q.at[0] * way > lay.length / 2 - 1.6 for q in m.lamps)


@pytest.mark.parametrize("design", LOCOS)
def test_its_number_stands_on_it_and_its_mark_on_both_sides(design):
    lay, ps = T.loco(f"rail_{design}")
    body = next(p for p, _m in ps if p.module.role == "body")
    m = modular.model_of(body, "close", False, F.BUDGET)
    assert sorted(q[0] for q in m.logo) == [-1, 1]
    assert sum("NUMBER" in q.name for _p, n in ps for q in n.parts) >= 4


@pytest.mark.parametrize("design", ["electric", "electric_six", "diesel_six"])
def test_nothing_on_the_front_has_fallen_back_into_the_cab(design):
    """What is laid along an edge on the front stands at the front: a search that starts inside the long cab finds its rear."""
    lay, ps = T.loco(f"rail_{design}")
    got = [q for p, m in ps if p.module.role == "head" for q in m.parts if q.name in ("GRILLE FRAME", "SCREEN FRAME", "HEAD LAMP RING", "NOSE EDGE")]
    assert got and all(np.abs(q.V[:, 0]).min() > lay.length / 2 - 1.6 for q in got), [(q.name, q.V[:, 0].min().round(2)) for q in got]


def test_uneven_axles_carry_the_whole_weight():
    lay = F.FRAME.layout(V.change(V.new("rail_loco", design="rail_shunter_new"), gear_skew=-.7))
    x = sorted(round(float(a.x), 2) for a in lay.axle_list())
    assert x == [-2.2, -.7, 2.2]
    on = lay.forces(more={})[0]
    assert sum(on.values()) == pytest.approx(lay.gross, abs=1e-6) and all(8 < t < 32 for t in on.values()), on
