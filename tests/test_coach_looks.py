"""The detailed passenger cars (task 0905d1): real sizes, noses that grow out of the car, light inside, every choice drawn."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("bpy")

import coach_measure as C                                                              # noqa: E402
import train_measure as T                                                              # noqa: E402
from fresing_render.core import vehicles as V                                          # noqa: E402
from fresing_render.core.vehicles import looks, modular, train_frame as F              # noqa: E402

def new(design, **kw):
    sp = V.new(V.design(design).kind, design=design, seed=3)
    return V.change(sp, **kw) if kw else sp


def drawn(sp, *ids, level="near"):
    ps = [p for p in F.FRAME.layout(sp).pieces() if p.module.id in ids]
    assert ps, ids
    return [(p, modular.model_of(p, level, False, F.BUDGET)) for p in ps]


@pytest.mark.parametrize("design", list(C.CARS))
def test_a_car_has_the_real_one_s_sizes(design):
    assert not [r[:4] for r in C.table(design) if not r[5]]


def test_a_car_has_the_light_inside_and_it_burns_from_dusk():
    ((_p, m),) = drawn(new("rail_coach"), "car", level="close")
    inside = [q for q in m.lamps if q.kind == "inside"]
    assert len(inside) == 2 and {q.fn for q in inside} == {"pos"}


@pytest.mark.parametrize("choice", ["body_panes", "body_skirt", "body_inside", "body_people", "body_toilet"])
@pytest.mark.parametrize("design", ["rail_coach", "rail_double_mid"])
def test_every_choice_of_a_car_is_drawn_inside_its_limits(design, choice):
    ids = next(f for f in V.fields(new(design)) if f.id == choice).ids()
    assert len(ids) >= 2
    for k in ids:
        ((_p, m),) = drawn(new(design, **{choice: k}), "car", "car_double")
        assert sum(len(q.T) for q in m.parts) <= F.BUDGET["body"][1], k
        assert all(np.isfinite(q.V).all() and q.mat in looks.KEYS for q in m.parts), k


def test_doors_never_stand_in_the_step_of_a_low_floor():
    from fresing_render.core.vehicles.trains import body_car as B
    for design in ("rail_regional_end", "rail_regional_mid", "rail_double_end", "rail_double_mid"):
        v = F.FRAME.layout(new(design)).pieces()[0].v
        P = B.Plan(v)
        assert P.lowdeck and all(P.mid - P.a < x - h and x + h < P.mid + P.a for x, h in P.doors), design


def test_no_maker_s_or_railway_s_name_stands_in_the_files():
    import glob
    import os
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render/core/vehicles/trains")
    text = "".join(open(f, encoding="utf-8").read().lower() for n in ("body_car", "cab_rail", "gear_coach", "end_gangway", "roof_air", "_side", "_inside") for f in glob.glob(os.path.join(here, n + ".py")))
    assert not [w for w in ("siemens", "alstom", "stadler", "bombardier", "talgo", "velaro", "flirt", "sprinter", "virm", "koploper", "thalys", "eurostar", "db ag") if w in text]
