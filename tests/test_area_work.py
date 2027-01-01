"""Task 0860h, round 2: the places are laid out for work (core/area_work.py) – many different things, none twice in one pose, a truck
with its trailer drives in, round and out, quiet and busy are one place.

    ~/venv/bin/python -m pytest -q tests/test_area_work.py
"""

SECS = 64      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

pytest.importorskip("bpy")
from test_area_gen import SIZES, plan  # noqa: E402

from fresing_render.core import area_gen as G  # noqa: E402
from fresing_render.core import area_work as WK  # noqa: E402
from fresing_render.core import yard_goods as Y  # noqa: E402

SPLIT_FROM = "test_area_gen"

@pytest.mark.parametrize("kind", G.KINDS)
def test_quiet_and_busy_are_the_same_place(kind):
    """The slider changes vehicles and people only, and more of it never means less."""
    for n in (3, 8, 21):
        got = [plan(kind, SIZES[n % 3], n, busy=b, **({"ship": True} if kind == "quay" else {})).data for b in (0, 30, 60, 100)]
        same = [{k: v for k, v in d.items() if k not in ("vehicles", "people", "fixed")} for d in got]
        assert same[0] == same[1] == same[2] == same[3], n
        assert not got[0]["vehicles"] and not got[0]["people"]
        cars, men = [len(d["vehicles"]) for d in got], [len(d["people"]) for d in got]
        assert cars == sorted(cars) and men == sorted(men) and cars[3] >= 3 and men[3] >= 4, (n, cars, men)


@pytest.mark.parametrize("kind", G.KINDS)
def test_many_different_things_and_none_twice_in_one_pose(kind):
    seen = set()
    for n in range(1, 31):
        d = plan(kind, SIZES[n % 3], n).data
        seen |= {t["good"] for t in d["goods"]}
        stands = [(t["good"], t["seed"], round(t["turn"]), t["look"]) for t in d["goods"]
                  if not t["z"] and Y.GOODS[t["good"]].family not in ("ground", "containers", "quay", "site", "waste") and Y.GOODS[t["good"]].seeds > 1]
        most = max((stands.count(q) for q in set(stands)), default=0)
        assert most <= 6, (n, max(set(stands), key=stands.count), most)
    assert len(seen) >= 60, len(seen)


def test_the_uses_look_different():
    from fresing_render.core import area_gen_uses as U
    # Include the new work goods too. Gate and door furniture say nothing about the work.
    stored = set(Y.GOODS) - {"weeds", "post"} - set().union(*(row.split() for row in U.COMMON.values()))
    for kind in G.KINDS:
        sets = [stored & {t["good"] for n in (4, 9) for t in plan(kind, "M", n, **{"use_" + kind: u}).data["goods"]} for u in G.uses_for(kind)]
        for i, a in enumerate(sets):
            for b in sets[:i]:
                assert len(a & b) <= 0.8 * min(len(a), len(b)), (kind, a & b)


@pytest.mark.parametrize("kind", G.KINDS)
def test_a_truck_with_its_trailer_drives_in_round_and_out(kind):
    """The way of 0884b's swept path: a trailer drawn step by step behind its truck, at its own axles, meets nothing."""
    for n in range(1, 13):
        d = plan(kind, SIZES[n % 3], n).data
        solid = [q for what, q, a, b in G.standing(d) if b > 0.03 and a < 4.0] + [[tuple(q) for q in h["box"]] for h in d["halls"]]
        lo, hi = np.array([np.min(q, 0) for q in solid]), np.array([np.max(q, 0) for q in solid])
        for way in d["ways"]:
            P = np.array(way)
            s = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
            at = np.arange(0.0, s[-1], 0.25)
            X = np.stack([np.interp(at, s, P[:, 0]), np.interp(at, s, P[:, 1])], 1)
            h = np.arctan2(P[1, 1] - P[0, 1], P[1, 0] - P[0, 0])
            u = np.array([math.cos(h), math.sin(h)])
            rear, tail = X[0] - 3.8 * u, X[0] - 3.2 * u - 7.7 * u
            for k, x in enumerate(X):
                e = (x - rear) / np.linalg.norm(x - rear)
                rear = x - 3.8 * e
                pin = x - 3.2 * e
                f = (pin - tail) / np.linalg.norm(pin - tail)
                tail = pin - 7.7 * f
                if k % 4:
                    continue
                for o, w, a, b in ((x, e, 1.55, -5.4), (pin, f, 1.6, -11.9)):
                    v = np.array([-w[1], w[0]]) * 1.25
                    q = np.array([o + a * w + v, o + a * w - v, o + b * w - v, o + b * w + v])
                    for i in np.nonzero((lo < q.max(0)).all(1) & (hi > q.min(0)).all(1))[0]:
                        assert WK._near(q, solid[i]) > -0.02, (kind, n, k)
        for x, y, t in d["stands"]:
            assert any(np.min(np.hypot(*(np.array(w) - (x, y)).T)) < 1.1 for w in d["ways"]), "a lorry's place lies on its way"


@pytest.mark.parametrize("kind", G.KINDS)
def test_the_ground_is_no_single_slab(kind):
    for n in range(1, 13):
        d = plan(kind, SIZES[n % 3], n).data
        looks = {m[1] for m in d["marks"]}
        assert len(looks) >= (8 if kind != "field" else 5), (n, looks)


def test_halls_differ_in_looks():
    for kind in G.KINDS:
        looks = [d["look"] for n in range(1, 25) for d in plan(kind, "M", n).data["halls"][:1]]
        assert len(set(looks)) >= 3 and max(looks.count(k) for k in looks) < 18, kind
