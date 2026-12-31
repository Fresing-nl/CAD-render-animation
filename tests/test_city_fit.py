"""Every choice of a metro's or tram's body, cab and bogie is drawn inside its limits (task 0905d2; cut from ``test_city_looks.py``, which took ten minutes on GitHub)."""
from __future__ import annotations

import pytest

pytest.importorskip("bpy")

from city_pieces import BODIES, HEADS, drawn, new, right                               # noqa: E402
from fresing_render.core import vehicles as V                                          # noqa: E402

SPLIT_FROM = "test_city_looks"                                                         # a lane run that picks that file picks this one too


@pytest.mark.parametrize("design", list(BODIES))
def test_every_choice_of_a_body_is_drawn_inside_its_limits(design):
    own = {f.id: f.ids() for f in V.fields(new(design)) if f.id in ("body_panes", "body_leaves", "body_skirt", "body_wheels", "body_inside", "body_people")}
    assert len(own) >= 4 and all(len(i) >= 2 for i in own.values())
    for name, ids in own.items():
        for k in ids:
            right(drawn(new(design, **{name: k}), BODIES[design])[0][1], "body")


@pytest.mark.parametrize("design", list(HEADS))
def test_every_choice_of_a_cab_is_drawn_inside_its_limits(design):
    own = {f.id: f.ids() for f in V.fields(new(design)) if f.id in ("head_lamps", "head_mask", "head_way_out", "head_eyes", "head_sign")}
    assert len(own) >= 2
    for name, ids in own.items():
        for k in ids:
            right(drawn(new(design, **{name: k}), HEADS[design])[0][1], "head")


@pytest.mark.parametrize("gear,motor", [(g, m) for g in ("metro", "metro_low", "tram", "old_tram") for m in ("no", "yes")])
def test_a_bogie_is_drawn_inside_its_limits(gear, motor):
    design = {"metro": "rail_metro_mid", "metro_low": "rail_metro_tube", "tram": "rail_tram_short", "old_tram": "rail_tram_old"}[gear]
    for level, k in (("close", 0), ("near", 1), ("light", 2)):
        right(drawn(new(design, gear_motor=motor), gear, level=level)[0][1], "bogie", k)
