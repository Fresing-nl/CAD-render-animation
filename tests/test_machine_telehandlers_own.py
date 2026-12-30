"""Task 0891d: telehandlers on a fixed frame in sizes of one's own, and what stands on their hoods (cut from ``test_machine_telehandlers``: too long for one file)."""
import pytest
from test_machine_telehandlers import F, H, M, MINE, NARROWEST, OWN_SIZES, SIZES, STARTS, V, lay, loose, on_the_hood, on_top

SPLIT_FROM = "test_machine_telehandlers"


@SIZES
def test_what_stands_on_the_hood_stands_on_it(i, size):
    """The smallest and the largest that this size may be: just in the skin of the hood, over all of the place's width."""
    n = dict(lay(i, size=size).facts["n"])
    for a, b, c in ((.89, .89, .94), (1.11, 1.11, 1.06)):
        q = on_the_hood(i, size, things=["beacon"], wheelbase=round(n["wheelbase"] * a, 2), width=round(n["width"] * b, 2), top=round(n["top"] * c, 2))
        assert "beacon" in {pc.module.id for pc in q.pieces()}, [t.text for t in q.clashes]
        mt, body = q.plan.mounts["hood"], next(pc for pc in q.pieces() if pc.kind == "body")
        P = [p for p in M.placed(M.model_of(body, "light", False, F.BUDGET), body).parts if p.name in ("ENGINE HOOD", "BONNET")]
        assert mt.half > .08
        for y in (-mt.half, 0.0, mt.half):
            for x in (-.05, .05):
                top = max(on_top(p, mt.at[0] + x, mt.at[1] + y) for p in P)
                assert -.008 < top - mt.at[2] < .018, (a, b, c, x, y, round(top - mt.at[2], 4))


@pytest.mark.parametrize("i, size, own", OWN_SIZES)
def test_own_sizes_hold_together(i, size, own):
    """A wide one's step, a narrow one's pedals and boom pin, the lock's sign and the grab's posts on a wide carriage."""
    q = F.FRAME.layout({**V.change(STARTS[i][1], size=size), **own})
    assert q.clashes == [] and H.hits(q) == [] and loose(q) == []


@pytest.mark.parametrize("i", MINE)
def test_the_small_things_hang_on_the_hood(i):
    for things in (["beacon"], ["tail"], ["work_rear"], ["camera"]):
        q = on_the_hood(i, STARTS[i][1].get("size"), things=things)
        assert {*things} <= {pc.module.id for pc in q.pieces()}, [c.text for c in q.clashes]
        assert loose(q) == [] and H.hits(q) == [], (things, [c.text for c in q.clashes])


@pytest.mark.parametrize("i, size, width, wheelbase", NARROWEST)
def test_a_narrow_one_steers_less_or_says_why_not(i, size, width, wheelbase):
    """What it takes is clear of its own wheels, turned as far as they go."""
    for steer in ("all", "front"):
        sp = {**V.change(STARTS[i][1], size=size), "width": width, "wheelbase": wheelbase, "steer": steer}
        move = next(m for m in F.FRAME.layout(sp).rig.moves if m.id == "steer")
        q = F.FRAME.layout({**sp, "to_steer": move.hi})
        assert all(H.sentence(c.text) for c in q.clashes)
        assert q.clashes or [a for a in H.hits(q) if "TYRE" in a[0]] == [], (steer, move.hi)
