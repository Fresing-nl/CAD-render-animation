"""1018g4 – check the actual placements, including the kind's inherited openings."""

import random
from unittest.mock import patch

import pytest

from fresing_render.core import building as B
from fresing_render.core import building_check as C
from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G
from fresing_render.core import building_grow as H
from fresing_render.core import building_rows as R
from fresing_render.core import building_styles as ST
from fresing_render.core.building_pieces import g4_parts


def openings(b, p):
    return [q for i in range(len(p.walls)) for q in B.openings(b, p, i)]


def test_each_silo_has_just_one_service_hatch():
    for diameter in (7, 8, 9):
        b = G.make("silo", 37, "round_store", fixed={"w": diameter})
        assert len(b.parts) == 3
        for p in b.parts:
            assert p.heights == [16]
            # A single 600 mm leaf can cross two facet boundaries.
            cuts = openings(b, p)
            assert len(p.outline) >= 48
            assert b.details["layout"][p.id]["angles"] == [{"storey": 0, "angle": 0, "put": "X"}]
            assert sum(o.u1-o.u0 for o in cuts) == pytest.approx(.6, abs=.002)
            assert all(o.letter == "X" and (o.z1-o.z0, o.z0) == pytest.approx((1.5, .1)) for o in cuts)


def test_shed_has_a_gate_at_the_dry_end():
    b = G.make("cart_shed", 29, "field_shed", fixed={"w": 18.6})
    p = b.parts[0]
    assert p.walls[0].rows == ["OOOOOG"]
    assert len(openings(b, p)) == 6
    for q in openings(b, p):
        assert q.z0 == 0
        assert (q.u1 - q.u0, q.z1) == pytest.approx((2.7, 3) if q.letter == "O" else (2.6, 2.9))
    assert ST.piece(b, "G")["opens"] == "slide"


def test_narrow_shed_keeps_a_sliding_gate():
    b = G.make("cart_shed", 29, "field_shed", fixed={"w": 17.3})
    gate = openings(b, b.parts[0])[-1]
    assert gate.kind == "gate" and gate.u1 - gate.u0 == pytest.approx(2.5)
    assert ST.piece(b, gate.letter)["opens"] == "slide"


def test_light_is_a_single_tapered_tower_with_a_separate_lantern():
    b = G.make("lighthouse", 1, "coast_light")
    p, lantern = b.parts
    assert p.taper == .62 and p.heights == [4] * 7
    assert lantern.on == p.id and lantern.base == 28 and lantern.body == "round"
    assert sorted((q.letter, q.storey) for q in openings(b, p)) == [("D", 0)] + [("N", n) for n in range(2, 7)]
    assert not openings(b, lantern)


CASES = [("silo", "round_store"), ("cart_shed", "field_shed"), ("lighthouse", "coast_light")]


@pytest.mark.parametrize("kind,style", CASES)
@pytest.mark.parametrize("level", ["block", "light", "full"])
def test_style_piece_is_visible(kind, style, level):
    d = g4_parts.draw(G.make(kind, 4, style), level)
    mesh = d.whole()
    features = {d.place(int(t)) for t in mesh.tag}
    if kind == "silo":
        assert {("plot", "vent"), ("plot", "rail")} <= features
        assert mesh.V[:, 2].max() > 23
        if level == "full":
            assert ("main", "post") in features
    elif kind == "cart_shed":
        assert ("main/0", "post") in features
        assert all(what != "niche" for _, what in features)
    else:
        assert {("lantern", "glass"), ("main", "balcony"), ("main", "band")} <= features
        if level != "block":
            assert ("main", "rail") in features


def example(kind, style, n):
    if n % 5 == 1:
        w, d = (18.6, 6.5) if kind == "cart_shed" else (8, 8)
        offset = random.Random(n).uniform(.05, 1)
        return G.make(kind, n, style, outline=[(0, 0), (w, 0), (w-offset, d), (offset, d+.3)], fronts=[0])
    if n % 5 == 2:
        # These kinds stand free. Each row request returns one, even when asked for three.
        return R.row(n, kind, style, 3)[0]
    return G.make(kind, n, style)


def check_one(job):
    import test_building_draw_break as judge
    kind, style, n = job
    b = example(kind, style, n)
    grown = H.grow(b)
    faults = list(C.check(b)) + list(H.check(grown)) + list(H.check(H.grow(b)))
    before = B.to_data(grown)
    counts = []
    for level in ("block", "light", "full"):
        d = g4_parts.draw(grown, level)
        counts.append(d.triangles())
        faults.extend(d.said)
        # Supply the finished Drawn to 1018c's unmodified judge, including the registered piece.
        with patch.object(D, "draw", return_value=d):
            faults.extend((level, issue) for issue in judge.judge(grown, level, seed=n))
    assert before == B.to_data(grown)
    return job, counts, faults


@pytest.mark.parametrize("kind,style", CASES)
@pytest.mark.parametrize("number", [0, 1, 2, 4, 117, 137, 147, 149, 277, 349])
def test_grown_drawing(kind, style, number):
    _, _, faults = check_one((kind, style, number))
    assert not faults, faults


@pytest.mark.parametrize("kind,style", CASES)
def test_one_building_and_its_neighbours(kind, style):
    street = R.street([(0, 0), (360, 0)], 18, kinds={kind: 1}, styles=style, sides=(1,))
    assert len(street.buildings) >= 3
    for b in street.buildings:
        assert not C.check(b)
        assert not H.check(H.grow(b, forbid=g4_parts.ROOF_EXCLUSIONS))


if __name__ == "__main__":
    # PYTHONPATH=. ~/venv/bin/python tests/test_building_g4.py
    from multiprocessing import Pool
    import numpy as np
    totals = {k: [] for k, s in CASES}
    bad = 0
    with Pool(3) as pool:
        for job, counts, errors in pool.imap(check_one, [(k, s, n) for n in range(500) for k, s in CASES]):
            totals[job[0]].append(counts)
            if errors:
                bad += 1
                print(job, errors[:4], flush=True)
            if job[0] == "lighthouse" and job[2] % 50 == 49:
                print(job[2]+1, "per style", flush=True)
    for k, rows in totals.items():
        print(k, len(rows), "maximum triangles", np.max(rows, axis=0))
    assert not bad, bad
