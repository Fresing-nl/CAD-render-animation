"""What takes a boat or ship out of the water (task 0900a, ``core/shipyard/``): fits any hull, holds her, moves, refuses in words."""
import math

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import shipyard as Y
from fresing_render.core.shipyard import samples, spec

IDS = "pile_lift floating_lift post_lift davits yard_crane boat_forklift stands boat_ramp slipway ship_lift floating_dock dry_dock ways_end ways_side airbags loadout".split()


def box(x0, x1, y0, y1, z0, z1):
    P = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return P, [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), *(t for i in range(4) for j in [(i + 1) % 4] for t in ((i, j, j + 4), (i, j + 4, i + 4)))]


def catamaran():
    P, T = [], []
    for b in (box(-11, 9, 2.6, 4.4, -1.4, 1.2), box(-11, 9, -4.4, -2.6, -1.4, 1.2), box(-10, 8, -4.4, 4.4, 1.0, 2.0)):
        T += [tuple(i + len(P) for i in t) for t in b[1]]
        P += b[0]
    return P, T


@pytest.fixture(scope="module")
def boats():
    b = {n: Y.Boat(*samples.hull(n)) for n in samples.NAMES}
    b["catamaran"] = Y.Boat(*catamaran(), 0.0)
    b["numbers"] = Y.Boat.numbers(80, 14, 4.5, 2600)
    return b


def every(boats):
    return [(k, n) for k in Y.kinds() for n, b in boats.items() if not Y.why_not(k.id, b)]


def test_all_sixteen_kinds_are_found_and_each_has_a_boat(boats):
    assert {k.id for k in Y.kinds()} == set(IDS)
    assert {k.id for k, _n in every(boats)} == set(IDS)
    for n, b in boats.items():
        assert Y.fitting(b), n


@pytest.mark.parametrize("kind", IDS)
def test_dry_at_rest_afloat_at_one_end_and_not_too_heavy(boats, kind):
    for n, boat in boats.items():
        if Y.why_not(kind, boat):
            continue
        m = Y.make(kind, boat)
        M, floats = m.boat_at()
        assert not floats and m.triangles() <= 80000, (kind, n, m.triangles())
        assert m.triangles() > Y.make(kind, boat, "light").triangles()
        # at rest she is clear of the water, but for a stern over the end of a slope
        if kind not in ("ways_end", "airbags"):
            low = (boat.V @ M[:3, :3].T + M[:3, 3])[:, 2].min()
            assert low > m.water - .05 or kind == "dry_dock", (kind, n, low, m.water)
        v = m.afloat()
        assert bool(v) == (kind not in ("stands", "loadout")), (kind, n)
        if v:
            M, _ = m.boat_at(v)
            assert abs(M[2, 3] + boat.z - m.level(v)) < 1e-6 and np.allclose(M[:3, :3] @ (0, 0, 1), (0, 0, 1)), (kind, n)   # level, on her marks
            assert m.level(v) - (M[2, 3] + boat.bottom) == pytest.approx(boat.draught, abs=1e-6)
        assert all(isinstance(q, (int, float, str)) for f in m.facts.values() for q in (f if isinstance(f, tuple) else (f,)))


def test_every_choice_makes_something(boats):
    for k in Y.kinds():
        n = next(n for q, n in every(boats) if q is k)
        for f in k.fields:
            for c in ([c[0] for c in f.options] if f.options else [f.lo, f.hi]):
                m = Y.make(k.id, boats[n], "light", **{f.id: c})
                assert m.places and not m.boat_at()[1], (k.id, f.id, c)
        assert Y.make(k.id, boats[n], "light", ground="off").triangles(True) < Y.make(k.id, boats[n], "light").triangles(True) or k.id in IDS[:4]


def test_numbers_that_move_do_move_and_ropes_follow(boats):
    for k, n in every(boats):
        m = Y.make(k.id, boats[n], "light")
        rest = m.pose({})
        for c in m.controls.values():
            if c.id == "water":
                assert m.level({"water": c.hi}) > m.level({"water": c.lo})
                continue
            at = m.pose({c.id: c.hi if abs(c.hi - c.rest) > abs(c.lo - c.rest) else c.lo})
            assert any(not np.allclose(at[i], rest[i], atol=1e-4) for i in rest), (k.id, c.id)
        with pytest.raises(Y.YardError):
            m.values({"not there": 1})
        ends = m.rope_ends({})
        assert len(ends) == len(m.ropes) and all(np.isfinite(np.asarray(e[:2] if isinstance(e, tuple) else e, float)).all() for e in ends)


def test_blocks_stand_under_her_and_none_goes_into_her(boats):
    boat = boats["coaster"]
    for kind in ("dry_dock", "floating_dock"):
        m = Y.make(kind, boat)
        assert m.facts["keel_blocks"] > 30 and m.facts["bilge_blocks"] > 10
    cat = Y.make("dry_dock", boats["catamaran"])
    assert cat.facts["keel_blocks"] >= 12                                              # a row under each hull
    fin = Y.make("stands", boats["yacht"])
    assert boats["yacht"].fin and fin.facts["supports"] >= 6 and fin.facts["keel_blocks"] >= 1


def test_her_numbers_size_the_yard():
    small, big = Y.Boat.numbers(30, 7, 2.2, 260), Y.Boat.numbers(110, 19, 5.8, 8800)
    a, b = Y.make("ship_lift", small, "light").facts, Y.make("ship_lift", big, "light").facts
    assert b["platform"][0] > a["platform"][0] and b["hoists"] > a["hoists"] and b["cradles"] > a["cradles"]
    assert a["hoists"] * a["hoist"] >= 1.2 * 260 and b["hoists"] * b["hoist"] >= 1.2 * 8800
    f = Y.make("floating_dock", big, "light").facts
    assert f["lifts"] >= 8800 and 20 < f["inside"] < 27                                # a real one for 9,500 t: 23.8 m (REF-yard.md)
    assert Y.make("airbags", big, "light").facts["bags"] > Y.make("airbags", small, "light").facts["bags"]


def test_refusals_say_why(boats):
    assert "80 m long" in Y.why_not("pile_lift", boats["numbers"]) or "t at most" in Y.why_not("pile_lift", boats["numbers"])
    assert "short, deep keel" in Y.why_not("floating_dock", Y.Boat(boats["yacht"].V * 2, boats["yacht"].T, 0.0))
    assert "from 18 m" in Y.why_not("dry_dock", boats["motor"])
    with pytest.raises(Y.YardError):
        Y.make("pile_lift", boats["coaster"])
    with pytest.raises(Y.YardError):
        Y.make("no such thing", boats["motor"])


def test_the_boat_is_measured_right():
    b = Y.Boat(*box(-10, 10, -3, 3, -1.5, 2), 0.0)
    assert (b.length, b.beam, b.draught) == pytest.approx((20, 6, 1.5)) and b.weight == pytest.approx(20 * 6 * 1.5 * 1.025, rel=.03)
    assert b.flat(0.0) == pytest.approx(3, abs=.2) and len(b.keel) == 1 and not b.fin
    c = Y.Boat(*catamaran(), 0.0)
    assert len(c.keel) == 2 and abs(abs(c.keel[0].y) - 3.5) < 1.0
    flipped = Y.Boat(b.V, b.T[:, ::-1], 0.0)                                           # patches turned inside out weigh the same
    assert flipped.weight == pytest.approx(b.weight, rel=.05)


def test_her_heel_going_in_sideways_ends_level(boats):
    m = Y.make("ways_side", boats["coaster"], "light")
    heel = lambda v: math.degrees(math.acos(min(1, (m.boat_at(v)[0][:3, :3] @ (0, 0, 1))[2])))          # noqa: E731
    assert heel({}) == pytest.approx(math.degrees(math.atan(1 / 8)), abs=.05) and heel(m.afloat()) < 1e-3


def test_every_material_and_the_scene(boats):
    from fresing_render.blender import shipyard as B
    from fresing_render.core.shipyard import looks
    used = {p.mat for k, n in every(boats) for ps in Y.make(k.id, boats[n], "light").pieces.values() for p in ps}
    assert used <= set(looks.PLAIN), used - set(looks.PLAIN)
    sc = bpy.context.scene
    before = len(bpy.data.objects)
    m = Y.make("floating_dock", boats["coaster"], "light")
    y = B.Yard(sc, m, at=(5, 0, 1))
    hull = bpy.data.objects.new("her", B.mesh("her", samples.dressed("coaster")))
    sc.collection.objects.link(hull)
    y.carry(hull)
    y.pose(m.afloat())
    bpy.context.view_layer.update()
    assert hull.matrix_world.translation.z == pytest.approx(m.boat_at(m.afloat())[0][2, 3] + 1, abs=1e-3)
    bpy.data.objects.remove(hull)
    y.remove()
    assert len(bpy.data.objects) == before
    assert isinstance(m, spec.Model)
