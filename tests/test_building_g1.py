"""The p1 street modules keep their proportions after the kind and fitting passes."""
import random

import pytest

from fresing_render.core import building as B
from fresing_render.core import building_check as C
from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G
from fresing_render.core import building_grow as H
from fresing_render.core import building_rows as R
from fresing_render.core import building_styles as ST

STYLES = ("nl_seventies", "nl_today", "gb_byelaw")


@pytest.mark.parametrize("style,width,heights,height,upper", [
    ("nl_seventies", 5.7, [2.7, 2.65], 1.4, "nW"),
    ("nl_today", 5.4, [3, 2.95], 1.8, "WW"),
    ("gb_byelaw", 4.5, [2.85, 2.7], 1.6, "nW"),
])
def test_front(style, width, heights, height, upper):
    assert style in ST.ids()
    seen = set()
    for number in range(80):
        b = G.make("row", number, style)
        p = b.parts[0]
        assert p.outline[1][0] == width
        assert p.heights == heights
        assert b.openings["W"].h == pytest.approx(height)
        ground, upstairs = p.walls[0].rows
        assert upstairs == upper
        seen.add(ground)
        if p.roof.dormers:
            assert p.roof.type == "gable"
            assert all(d["letter"] == "t" for d in p.roof.dormers)
            seen.add("dormer")
        if style == "nl_today":
            assert not p.roof.chimneys
        if style == "gb_byelaw":
            assert p.roof.chimneys
        if ground == "D-":
            store, = [a for a in b.parts if a.id == "annex_store"]
            door, = B.openings(b, p, 0)[:1]
            assert min(x for x, y in store.outline) > door.u1
            assert store.walls[0].rows == ["s"]
    assert seen == {"nl_seventies": {"Dp", "D-", "dormer"}, "nl_today": {"Dp", "dormer"},
                    "gb_byelaw": {"DW"}}[style]


def examples(style):
    rng = random.Random(1018)
    for _ in range(50):
        number = rng.randrange(10**8)
        yield from R.row(number, "row", style, count=5)
        for _ in range(5):
            w, d = rng.uniform(4.5, 6.7), rng.uniform(7, 10)
            outline = [(0, 0), (w, 0), (w + rng.uniform(-.6, .6), d), (rng.uniform(-.6, .6), d)]
            yield G.make("row", rng.randrange(10**8), style, outline=outline)


@pytest.mark.parametrize("style", STYLES)
def test_grown_streets(style):
    additions = 0
    for b in examples(style):
        assert not C.check(b), b.made
        house = H.grow(b)
        assert not C.check(house), house.made
        assert not H.check(house), house.made
        additions += bool(H.items(house))
        for level in ("block", "light", "full"):
            d = D.draw(house, level)
            assert not d.said
            assert 0 < d.triangles() <= D.MOST[D.LEVELS[level]]
    assert additions > 0


def test_paired_entries_and_bay_run():
    houses = R.row(1, "row", "gb_byelaw", count=4)
    assert [b.parts[0].walls[0].rows[0] for b in houses] == ["DW", "WD", "DW", "WD"]
    for b in houses:
        assert b.parts[1].roof.type == "mono"
        k = b.parts[0].walls[0].rows[0].index("W")
        bay = G.change(b, f"main/0/0/{k}", "e")
        assert not C.check(bay)
        assert ST.piece(bay, "e")["box"]["form"] == "cant"
        assert not D.draw(bay, "full").said


def check_stacks(style):
    """Extra 1018c ray test for the composed streets. Run this file directly with PYTHONPATH=."""
    from test_building_draw_break import judge

    for i, b in enumerate(examples(style)):
        p = b.parts[0]
        if i % 10 < 5 and p.roof.chimneys:
            # One owner per pair, safely inside the party wall. Do not grow a
            # second stack or lift the entire rear slope through the British pots.
            w = p.outline[1][0]
            y = p.outline[0][1] + (4 if style == "gb_byelaw" else 4.5)
            stack = [[w - .6, y, *p.roof.chimneys[0][2:]]]
            b = G.change(b, "main/roof/chimneys", stack if i % 2 == 0 else [])
        house = H.grow(b, forbid=["chimney", "rear_lift"] if style == "gb_byelaw" else ["chimney"])
        assert not C.check(house) and not H.check(house)
        faults = judge(house, "block", seed=i, rays=150)
        assert not faults, (style, i, faults)
    print(style, "500 checked")


@pytest.mark.parametrize("style,number", [("nl_today", 4), ("gb_byelaw", 1), ("nl_seventies", 9)])
def test_picture_house(style, number):
    from test_building_draw_break import judge

    b = G.make("row", number, style)
    for level in ("block", "light", "full"):
        assert not judge(b, level, seed=number, rays=300)


if __name__ == "__main__":
    for name in STYLES:
        check_stacks(name)
