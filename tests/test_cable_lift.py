"""A cable lifted from a rack onto a quadrant (task 0870c, ``core/cable_lift.py``): the brief's points as checks."""

import math
import time

import numpy as np
import pytest

import cable_lift_scenes as scenes
import steady
from fresing_render.core import cable_lift as cl
from fresing_render.core import paths

HAIR = 2e-4            # m: the last bit onto the path, in a picture in which the hook hardly moves

SCENES = {
    "one hook": lambda: scenes.standard(),
    "two hooks at different heights": lambda: scenes.two_hooks(scenes.standard()),
    "a rack higher than the quadrant": lambda: scenes.standard(height=3.2, top=5.5, qtop=2.4),
    "a stop half way": lambda: scenes.stopped(scenes.standard()),
    "a third of the pictures": lambda: scenes.standard(pictures=100, take=5, let_go=90),
    "a thick cable": lambda: scenes.standard(r=0.15, qtop=3.5),
    "a thin cable": lambda: scenes.standard(r=0.02),
    "another cable beside it": lambda: scenes.beside_another(),
    "a fixed end": lambda: scenes.fixed_end(),
}
_made = {}


def film(name):
    if name not in _made:
        _made[name] = scenes.make(SCENES[name]()).run()
    return _made[name]


def moves(f):
    """What the fastest node goes from every picture to the next."""
    return np.sqrt((np.diff(f.all(), axis=0) ** 2).sum(axis=-1)).max(axis=1)


def keeps_the_rules(f, deep=0.003, long=0.001):
    x = f.all()
    assert np.isfinite(x).all()
    lengths = np.sqrt((np.diff(x, axis=1) ** 2).sum(axis=-1))
    assert np.abs(lengths.sum(axis=1) / f.length - 1.0).max() < long                 # 2: the length
    assert (moves(f) <= 1.5 * f.go[1:] + HAIR).all()                                 # 3: no jump
    assert moves(f)[f.go[1:] == 0.0].max(initial=0.0) == 0.0                         # … a hook that stands still
    for k in range(0, f.pictures, 3):                                                # 4: never through anything
        assert max(f.deepest(k)) < deep, (k, f.deepest(k))


@pytest.mark.parametrize("name", list(SCENES))
def test_every_picture_keeps_the_rules_and_ends_on_the_path(name):
    f = film(name)
    keeps_the_rules(f)
    assert np.allclose(f.points(0), f.x0)                                            # the start is the start
    gap = np.where(f.aimed[:, None], f.goal - f.points(f.pictures - 1), 0.0)
    assert np.sqrt((gap ** 2).sum(axis=1)).max() < 1e-9                              # 5: on the path, exactly
    assert not [w for w in f.words() if "In the end" in w or "loses the cable" in w], f.words()


def test_the_end_is_the_path_as_paths_draws_it():
    d = SCENES["one hook"]()
    f = film("one hook")
    fine, path = f.fine(f.pictures - 1), d["over"].points
    s = cl.metres(path)
    ends = 1.0                                                   # (the cable and the path are not equally long)
    lo, hi = path[:, 0].min() + ends, path[:, 0].max() - ends
    off = [np.sqrt(((cl._along(path, s, cl._nearest(path, s, p)) - p) ** 2).sum())
           for p in fine if lo < p[0] < hi]
    assert max(off) < 0.003                                      # smooth between the nodes: nothing to see


def test_it_lies_still_until_it_is_taken_and_after_it_is_let_go():
    f = film("one hook")
    assert (f.all()[:21] == f.x0).all()
    assert (f.all()[281:] == f.points(280)).all()


def test_no_kink_at_the_hook():
    """A thick cable held at one place bends over metres, not at a point."""
    f = film("one hook")
    assert min(f.bend(k)[0] for k in range(f.pictures)) > 1.3    # Ø150 mm, 3 m bending length
    j = f.lifts[0].node
    for k in range(60, 240, 10):
        r = cl.bend_radii(f.points(k))[j - 3:j + 2]
        assert r.max() < 4.0 * r.min() or r.min() > 5.0, k       # the bend at the hook is shared with its neighbours


def test_the_same_film_from_the_middle():
    a, b = film("one hook"), scenes.make(SCENES["one hook"]())
    assert (b.points(150) == a.points(150)).all()
    while not b.work(299, budget=0.02):
        pass
    assert (b.all() == a.all()).all()


def test_work_stops_at_its_budget():
    f = scenes.make(SCENES["one hook"]())
    assert f.work(299, budget=0.0) is False and len(f._done) == 2
    assert f.work(1) is True


def test_a_bend_under_the_limit_is_said_with_metre_and_picture():
    f = scenes.make(scenes.standard(pictures=100, take=5, let_go=90, min_radius=4.0))
    said = [w for w in f.words() if "bends to a radius" in w]
    assert len(said) == 1 and "metre" in said[0] and "picture" in said[0] and "4.00 m" in said[0]


def test_the_limit_makes_it_bend_wider():
    free = min(film("a third of the pictures").bend(k)[0] for k in range(60))
    held = scenes.make(scenes.standard(pictures=100, take=5, let_go=90, min_radius=2.0))
    assert min(held.bend(k)[0] for k in range(60)) > max(free, 1.85)


def test_without_a_path_it_just_lies_down():
    d = scenes.standard(pictures=150, take=5, let_go=120)
    d["over"] = None
    f = scenes.make(d).run()
    keeps_the_rules(f)
    assert not f.words()


def test_a_place_near_the_end_carried_onto_the_quadrant():
    f = scenes.make(scenes.near_the_end())
    keeps_the_rules(f.run(), deep=0.008)
    j = f.s < 8.0
    assert np.sqrt(((f.goal - f.points(299))[j] ** 2).sum(axis=1)).max() < 0.01


def test_a_place_near_the_end_put_down_beside_it():
    d = scenes.near_the_end(over=False)
    d.pop("over_at")
    f = scenes.make(d).run()
    keeps_the_rules(f)


def test_an_earlier_cable_in_the_way_is_not_gone_through_and_it_is_said():
    f = scenes.make(scenes.beside_another(3.5)).run()            # its lying ends would have to pass the first cable
    keeps_the_rules(f)
    assert any("something held it on the way" in w for w in f.words())


def test_a_cable_with_both_ends_fixed_is_pulled_tight_not_longer():
    d = scenes.standard(pictures=150, take=5, let_go=120, ends=("fixed", "fixed"))
    d["over"] = None
    f = scenes.make(d).run()
    keeps_the_rules(f)
    assert any("pulled tight" in w for w in f.words())
    assert np.allclose(f.points(149)[[0, 1, -2, -1]], f.x0[[0, 1, -2, -1]], atol=1e-3)


def test_lifting_points_farther_apart_than_the_cable_between_them():
    d = scenes.two_hooks(scenes.standard(pictures=100, take=5, let_go=90))
    d["over"] = None
    d["lifts"][1].way[40:, 0] += 1.5
    d["lifts"][1].way[30:40, 0] += np.linspace(0.0, 1.5, 10)
    f = scenes.make(d).run()
    keeps_the_rules(f)
    assert "keep them closer together" in f.notes[0]
    assert any("tight" in w for w in f.words())


def test_a_way_through_the_quadrant_is_said():
    f = scenes.make(scenes.standard(pictures=60, take=2, let_go=55, top=1.4, qtop=1.35, qy=2.0))
    assert any("into Quadrant at picture" in w for w in f.notes)


@pytest.mark.parametrize("change, words", [
    (dict(lifts=[]), "Nothing lifts"),
    (dict(ends=("fixed",)), "two ends"),
    (dict(ends=("Fixed", "tied")), "either lying or fixed"),
    (dict(radius=None), "is not a number"),
    (dict(min_radius=float("nan")), "is not a number"),
    (dict(over_at=99.0), "has no metre 99.00"),
    (dict(start=np.zeros((1, 3))), "no line"),
    (dict(start=np.full((4, 3), np.nan)), "point without a place"),
    (dict(radius=0.0), "thickness"),
    (dict(over=np.zeros((1, 3))), "no line"),
])
def test_input_that_makes_no_film_is_refused_in_words(change, words):
    d = scenes.standard(pictures=30, take=2, let_go=25)
    d.update(change)
    with pytest.raises(ValueError, match=words):
        scenes.make(d)


def test_a_lift_outside_the_film_or_the_cable_is_refused_in_words():
    d = scenes.standard(pictures=30, take=2, let_go=25)
    way = d["lifts"][0].way
    for lift, words in ((cl.Lift(way, 2, 30), "picture"), (cl.Lift(way, 9, 4), "picture"), (cl.Lift(way, 2, 25, at=99.0), "99")):
        d["lifts"] = [lift]
        with pytest.raises(ValueError, match=words):
            scenes.make(d)


def test_moved_and_turned_it_is_the_same_film():
    d = scenes.standard(pictures=60, take=3, let_go=55)
    a = scenes.make(d).all()
    c, s = math.cos(0.7), math.sin(0.7)
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = [[c, -s, 0], [s, c, 0], [0, 0, 1]], (120.0, -40.0, 3.0)

    def go(p):
        return np.asarray(p) @ M[:3, :3].T + M[:3, 3]
    e = dict(d, start=go(d["start"]), over=go(d["over"].points),
             lifts=[cl.Lift(go(lf.way), lf.take, lf.let_go) for lf in d["lifts"]],
             supports=[cl.Support(sup.body, M @ (np.eye(4) if sup.matrix is None else sup.matrix), sup.name) for sup in d["supports"]])
    assert np.abs(scenes.make(e).all() - go(a)).max() < 0.004


# -- after the independent test (23 Dec 2026) -----------------------------------------------------------------------------

@pytest.mark.parametrize("r", [0.02, 0.06])
def test_the_last_bit_settles_while_the_hook_goes_away(r):
    """A film too short to get there in time: what is left goes down with the hook's going away, never in one picture. A
    thin cable in such a hurry may miss the path (by the last bit of its numbers, so by the processor): then it is said."""
    f = scenes.make(scenes.standard(r=r, pictures=60, take=3, let_go=40)).run()
    x = f.all()
    assert not any("In the last picture" in w for w in f.words())
    go = np.sqrt(((x[1:] - x[:-1]) ** 2).sum(axis=2)).max(axis=1)
    assert (go <= 1.5 * f.go[1:] + HAIR).all()
    off = np.abs(x[59] - f.goal)[f.aimed].max()
    assert off < 1e-9 or r < 0.03 and any("In the end the cable lies" in w for w in f.words()), f"{1e3 * off:.1f} mm off"


def test_settling_goes_at_the_pace_of_the_hook():
    f = scenes.make(scenes.standard(pictures=60, take=3, let_go=40))
    f.work(39)
    f._land = lambda st: (setattr(f, "_settles", True), setattr(st, "x", f.goal + [0.0, 0.0, 0.015]))
    x = f.all()
    go = np.sqrt(((x[41:] - x[40:-1]) ** 2).sum(axis=2)).max(axis=1)
    assert (go <= 1.5 * f.go[41:] + 1e-9).all() and np.abs(x[-1] - f.goal).max() < 1e-9


def test_a_place_far_from_the_top_is_told_where_to_hold_it():
    d = scenes.standard(pictures=60, take=3, let_go=55)
    line, over, lf = d["start"], d["over"].points, d["lifts"][0]
    a, b = (cl._along(p, cl.metres(p), cl.metres(p)[-1] / 2 - 8.0) for p in (line, over))
    w = np.repeat(a[None], 60, 0)
    w[3:56], w[55:] = cl.way(a, b, 5.0, 53), b
    f = scenes.make(dict(d, lifts=[cl.Lift(w, lf.take, lf.let_go)]))
    assert any("climbs over it by itself" in n for n in f.notes)
    assert not any("climbs" in n for n in scenes.make(d).notes)


def test_a_hook_that_takes_the_cable_from_afar_is_said():
    d = scenes.standard(pictures=60, take=3, let_go=55)
    way = d["lifts"][0].way.copy()
    way[:4, 1] -= 1.0
    f = scenes.make(dict(d, lifts=[cl.Lift(way, 3, 55)])).run()
    assert any("takes the cable from 1.00 m away at picture 3" in n for n in f.notes)


def test_a_cable_that_starts_inside_something_is_said():
    d = scenes.standard()
    d["supports"].append(cl.Support(cl.Box((-6.0, -0.5, 0.0), (-5.0, 0.5, 2.0)), name="Crate"))
    assert any("inside Crate at the start" in n for n in scenes.make(d).notes)


def test_the_film_cannot_be_changed_from_outside():
    f = scenes.make(scenes.standard(pictures=60, take=3, let_go=55))
    with pytest.raises(ValueError):
        f.points(0)[0] = 0.0


def test_a_tail_beyond_the_path_lies_straight_on():
    d = scenes.standard(pictures=100, take=5, let_go=90)
    p = d["over"].points
    p = cl._along(p, cl.metres(p), np.arange(0.0, cl.metres(p)[-1], 0.05))
    keep = np.abs(p[:, 0]) < 9.0
    f = scenes.make(dict(d, over=p[keep])).run()
    end = f.points(99)
    assert f.aimed.all() and np.abs(end[:, 1] - 5.0).max() < 1e-9 and f.over_metres[0] > 1.0
    keeps_the_rules(f)


# -- shapes ------------------------------------------------------------------------------------------------------------

def _check_body(body, pts):
    """The distance grows by what one goes along its direction out, and is 0 where it says the surface is."""
    d, n = body.distance(pts)
    assert np.allclose((n ** 2).sum(axis=1), 1.0)
    assert np.allclose(body.distance(pts - n * d[:, None])[0], 0.0, atol=1e-9)
    out = d > 1e-6
    farther = np.isclose(body.distance(pts + 0.1 * n)[0][out], d[out] + 0.1, atol=1e-9)
    assert farther.mean() > 0.98                                 # (inside a corner of a line another piece comes nearer)


def test_the_distances_to_drums_slices_and_cables():
    pts = np.random.default_rng(870).uniform(-3.0, 3.0, (4000, 3))
    _check_body(cl.Drum(1.5, -0.4, 0.6), pts)
    for a0, a1 in ((-0.5 * math.pi, 0.5 * math.pi), (0.3, 1.4), (2.0, 2.0 + math.pi)):
        _check_body(cl.Drum(1.5, -0.4, 0.6, a0, a1), pts)
    _check_body(cl.Rope([[-2, 0, 0], [0, 1, 0], [2, 0, 1]], 0.1), pts)
    with pytest.raises(ValueError, match="half a turn"):
        cl.Drum(1.0, 0.0, 1.0, 0.0, 4.0)


def test_a_slice_of_a_drum_is_empty_on_its_other_side():
    body = cl.Drum(2.0, -1.0, 1.0, -0.5 * math.pi, 0.5 * math.pi)
    d, _n = body.distance(np.array([[1.0, 0.0, 0.0], [-1.0, 0.0, 0.0], [2.5, 0.0, 0.0], [0.5, 0.2, 0.0]]))
    assert np.allclose(d, [-1.0, 1.0, 0.5, -0.5])


def test_terrain_is_lain_on():
    ground = cl.Support(cl.Ground(lambda x, y: 0.15 * np.sin(0.8 * x)), name="Beach")
    x = np.linspace(-8.0, 8.0, 200)
    line = np.stack([x, 0.0 * x, 0.15 * np.sin(0.8 * x) + 0.052], axis=1)
    way = cl.way(line[100], line[100] + [0.0, 2.0, 0.0], 1.0, 80)
    f = cl.Film(line, 0.05, [ground], [cl.Lift(way, 0, 79)]).run()
    keeps_the_rules(f, deep=0.004)


def test_the_groove_of_a_wheel_holds_the_path_over_it():
    w, p = scenes.over_quadrant(0.075)
    parts = cl.groove(w, 0.075)
    top = np.array([[0.0, 5.0, 3.0]])
    m = parts[0].matrix
    d, _n = parts[0].body.distance((top - m[:3, 3]) @ m[:3, :3])
    assert d[0] == pytest.approx(0.075, abs=1e-9)
    assert len(cl.groove(w, 0.075, rim=0.0)) == 1


def test_the_way_of_the_hook():
    w = cl.way((0, 0, 1), (0, 5, 3), 5.0, 200)
    assert np.allclose(w[0], (0, 0, 1)) and np.allclose(w[-1], (0, 5, 3)) and w[:, 2].max() == pytest.approx(5.0, abs=0.02)
    step = np.sqrt((np.diff(w, axis=0) ** 2).sum(axis=1))
    assert step[0] < 1e-3 and step[-1] < 1e-3 and np.abs(np.diff(step)).max() < 0.02           # soft, no jerk
    assert np.allclose(w[w[:, 1] > 4.999][:, 0], 0.0)


def test_the_chain_solver_against_a_full_one():
    rng = np.random.default_rng(7)
    for m in (1, 2, 3, 6, 9, 16):
        a = rng.normal(size=(m, 8, 8))
        A = a @ np.swapaxes(a, 1, 2) + 20.0 * np.eye(8)
        B = rng.normal(size=(m - 1, 8, 8))
        r = rng.normal(size=(m, 8))
        full = np.zeros((8 * m, 8 * m))
        for j in range(m):
            full[8 * j:8 * j + 8, 8 * j:8 * j + 8] = A[j]
            if j < m - 1:
                full[8 * j:8 * j + 8, 8 * j + 8:8 * j + 16] = B[j]
                full[8 * j + 8:8 * j + 16, 8 * j:8 * j + 8] = B[j].T
        assert np.allclose(cl._chain_solve(A, B, r).reshape(-1), np.linalg.solve(full, r.reshape(-1)), atol=1e-9)


def test_300_pictures_in_time():
    """The brief: under 10 s on the web machine (measured there: 2.0 – 2.7 s; the thinnest cable, most nodes, 5 – 6 s)."""
    t = steady.start(time.thread_time)
    scenes.make(SCENES["one hook"]()).run()
    assert steady.since(t) < 6.0
