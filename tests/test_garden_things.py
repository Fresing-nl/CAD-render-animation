"""Things for gardens (task 1015c), no scene: every thing in every choice draws at the three levels within its limits and its size."""
from __future__ import annotations

SECS = 91      # until a run has recorded it (task 1022)

import itertools
import json

import bpy  # noqa: F401  (brings mathutils)
import numpy as np
import pytest

from fresing_render.core import garden_things as G

BRIEF = ("shed garage carport greenhouse summer_house pergola playhouse chicken_run rabbit_hutch log_store "
         "trampoline swing slide sandpit paddling_pool football_goal scooter balance_bike tricycle pedal_car ball bucket_spade chalk_drawing see_saw tree_house "
         "bike bike_rack bike_shelter "
         "table chair bench lounge_set parasol awning barbecue fire_bowl hammock deck_chair hot_tub pool washing_line pot raised_bed compost_bin water_butt hose_reel "
         "wheelbarrow mower tool ladder garden_lamp bird_house gnome ornament dog_house "
         "heap stone_pallet rubble_bag washing_machine tyres planks_sheet broken_chair skip covered_boat covered_caravan moss leaves wheelie_bin").split()


def asks(t):
    """Every choice once, the smallest and the largest, every form."""
    out = [G.ask(t.id, **{w: v}) for w, vs in t.choices.items() for v in vs] or [G.ask(t.id)]
    out += [G.ask(t.id, size=s) for s in (t.least, t.most) if s]
    return out + [G.ask(t.id, number=i) for i in range(1, t.forms)]


def test_everything_of_the_list_is_there():
    assert set(BRIEF) == set(G.things("garden_things"))


@pytest.mark.parametrize("tid", BRIEF)
def test_draws_within_its_limits_and_its_size(tid):
    t = G.things()[tid]
    for a in asks(t):
        i = G.info(a)
        x, y = np.array([p for o in (i.outline, *i.free) for p in o], float).T            # a door opens into what stays free
        for level, most in zip(("near", "far"), G.LIMITS[t.group][1:]):
            q = G.draw(a, level)
            V, T, N = q["V"], q["T"], q["N"]
            assert 0 < len(T) <= most, (a, level, len(T))
            assert np.isfinite(V).all() and np.allclose(np.linalg.norm(N, axis=1), 1, atol=1e-3), (a, level)
            assert T.max() < len(V) and len(q["mat"]) == len(T) and q["mat"].max() < len(q["names"])
            lo, hi = V.min(0), V.max(0)
            slack = .12
            assert lo[2] > -i.deep - .10 and hi[2] < i.height + slack, (a, level, lo, hi, i.height)
            if level == "near":
                assert hi[2] > i.height - .30, (a, hi[2], i.height)
                if tid != "parasol":                                 # its cloth is above one's head
                    assert lo[0] > x.min() - slack - .1 and hi[0] < x.max() + slack + .1 and lo[1] > y.min() - slack - .1 and hi[1] < y.max() + slack + .1, (a, lo, hi, i.outline)
                if i.at_wall in ("back", "hang", "lean"):
                    assert hi[1] < i.back + .13, (a, "stands in the wall", hi[1], i.back)


@pytest.mark.parametrize("tid", ("bike", "shed", "gnome", "skip", "lounge_set", "ball"))
def test_close_up_within_its_limits(tid):
    q = G.draw(G.ask(tid), "close")
    assert G.LIMITS[G.things()[tid].group][1] * .5 < len(q["T"]) * 4 and len(q["T"]) <= G.LIMITS[G.things()[tid].group][0]


def test_an_ask_is_plain_data_and_says_the_same_again():
    for t in G.things().values():
        a = G.ask(t.id, wear=.4, number=7)
        assert json.loads(json.dumps(a)) == a and G.again(a) == a
        assert G.shape_key(a) == G.shape_key(json.loads(json.dumps(a)))


def test_the_same_ask_draws_the_same_shape():
    a = G.ask("leaves", number=3)
    p, q = G.draw(a), G.draw(a)
    assert all(np.array_equal(p[k], q[k]) for k in ("V", "T", "tone", "g"))


def test_colour_and_wear_share_one_shape():
    a = G.ask("shed", colour="green", wear=0.0)
    assert G.shape_key(a) == G.shape_key(G.again(a, colour="red", wear=1.0)) != G.shape_key(G.again(a, door="open"))
    forms = G.things()["shed"].forms
    assert G.shape_key(a) == G.shape_key(G.again(a, number=forms))


def test_wrong_words_are_refused():
    with pytest.raises(KeyError):
        G.ask("spaceship")
    for bad in ({"wall": "paper"}, {"walls": "wood"}, {"colour": "nice"}):
        with pytest.raises(ValueError):
            G.colour_of(G.ask("shed", **bad))


def test_usual_colours_are_colours_and_looks_are_looks():
    for t in G.things().values():
        for a, n in itertools.product(asks(t), range(3)):
            assert all(0 <= c <= 1 for c in G.colour_of({**a, "number": n}))


def test_what_leans_or_hangs_says_so():
    assert G.info(G.ask("bike")).at_wall == "lean" and G.info(G.ask("bike", pose="lie")).at_wall == "free"
    assert G.info(G.ask("ladder", pose="lie")).at_wall == "back" and G.info(G.ask("awning")).at_wall == "hang"
    assert G.info(G.ask("pool", kind="ground")).deep > 1 and G.info(G.ask("pool")).deep == 0


def test_what_fell_over_lies_on_the_ground():
    """Three points at least touch, spread out: it neither floats nor stands on its edge."""
    for a in (G.ask("bike", pose="lie"), G.ask("scooter", pose="lie"), G.ask("balance_bike", pose="lie"), G.ask("broken_chair"), G.ask("tool", pose="lie", kind="rake")):
        V = G.draw(a)["V"]
        low = V[V[:, 2] < .012]
        assert abs(V[:, 2].min()) < .01 and len(low) >= 3, a
        s = np.linalg.svd(low[:, :2] - low[:, :2].mean(0), compute_uv=False) / len(low) ** .5
        assert s[1] > .02, (a, "stands on a line")


def test_the_word_closest():
    assert G.nearest("garden shed") == "shed" and G.nearest("wheelie bins") == "wheelie_bin" and G.nearest("trampolines") == "trampoline"


def test_a_bin_has_its_countrys_colour():
    paper = {c: G.colour_of(G.ask("wheelie_bin", waste="paper", country=c)) for c in ("nl", "be")}
    assert paper["nl"][2] > paper["nl"][0] and paper["be"][0] > paper["be"][2]


@pytest.mark.parametrize("tid", BRIEF)
def test_far_is_as_large_as_near(tid):
    """Far leaves out small pieces, never one that makes its size."""
    small = {"laid": "yes", "spade": "yes", "lid": "beside", "style": "wall"}                   # glasses, a spade, a lid lying by, a hose hanging down
    for a in asks(G.things()[tid]):
        if any(a.get(k) == v for k, v in small.items()) or tid in ("awning", "hose_reel", "pedal_car", "gnome") or a.get("where") == "joints" or a.get("kind") == "ground":
            continue                                                 # its rod, its hose, its wheel, a spade in a hand, a pool's ladder
        near, far = (np.ptp(G.draw(a, k)["V"], axis=0) for k in ("near", "far"))
        assert (np.abs(near - far) < np.maximum(.16, near * .22)).all(), (a, near.round(2), far.round(2))


def _same_plane(d, n=1200) -> float:
    """The share of a shape's surface that lies in exactly one plane with another piece of it, both facing out: a picture shows black there."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    V, T = np.asarray(d["V"], float), np.asarray(d["T"])
    P = V[T]
    c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    A = np.linalg.norm(c, axis=1)
    N = c / np.maximum(A, 1e-12)[:, None]
    r = np.random.default_rng(1)
    i, u = r.choice(len(T), n, p=A / A.sum()), r.random((n, 2))
    u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]
    Q = P[i, 0] + u[:, :1] * (P[i, 1] - P[i, 0]) + u[:, 1:] * (P[i, 2] - P[i, 0])
    tree, own, bad = BVHTree.FromPolygons(V.tolist(), T.tolist()), [set(map(tuple, p.round(6))) for p in P], 0
    for q, k in zip(Q, i):
        bad += (any(j != k and N[j] @ N[k] > .9999 and not own[j] & own[k] for _h, _n, j, _d in tree.find_nearest_range(Vector(q), 2e-5))
                and tree.ray_cast(Vector(q + N[k] * 1e-4), Vector(N[k]), .05)[0] is None)
    return bad / n


@pytest.mark.parametrize("tid", BRIEF)
def test_no_two_pieces_in_one_plane(tid):
    """Boards that cross in one plane gave black corners at the shed's door."""
    assert _same_plane(G.draw(G.ask(tid))) < .004
