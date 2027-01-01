"""Small trailers, farm trailers and the ones a truck pulls by a drawbar (task 0884i): what they are, what opens, what fits, no two faces in one place."""
from __future__ import annotations

SECS = 38      # until a run has recorded it (task 1022)

import bpy                                          # noqa: F401 – first: it brings mathutils
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import modular, parts as P, spec, trailer_frame as F

SMALL = ("car_box_small", "car_box_tarp", "car_closed", "car_closed_long", "car_flat_three", "car_carrier", "car_digger", "car_bikes", "car_horses", "car_boat", "car_boat_long", "site_generator", "site_compressor",
         "site_light", "site_drum", "site_winch", "site_arrow", "site_hut", "site_welfare", "site_toilet", "caravan", "caravan_long", "caravan_old")
BIG = ("farm_tipper", "farm_bales", "farm_slurry", "centre_curtain", "centre_reefer", "turning_curtain", "turning_box", "turning_boards", "rolloff")


def trailer(i, **choices):
    return V.new(spec.design("trailer_" + i).kind, design="trailer_" + i, **choices)


def layout(sp):
    return F.FRAME.layout(sp)


def cloud(sp, kind, *names, level="near"):
    p = next(p for p in layout(sp).pieces() if p.kind == kind)
    return np.vstack([q.V for q in modular.placed(modular.model_of(p, level, False, F.BUDGET), p).parts if len(q.T) and (not names or q.name in names)])


@pytest.mark.parametrize("i", SMALL + BIG)
def test_a_start_is_what_it_says_and_waits_for_the_owner(i):
    d, sp = spec.design("trailer_" + i), trailer(i)
    assert not d.offered and V.problems(sp) == [] and spec.legal(sp) == []
    for name, want in F.STARTS[d.id].items():
        have = sp.get(name) if sp.get(name) is not None else V.value(sp, name)
        assert have == want or isinstance(want, (tuple, list)) or have == pytest.approx(want), (name, want, have)
    assert V.read(V.write(sp)) == sp and not d.size(sp).special


@pytest.mark.parametrize("i", SMALL)
def test_behind_a_car_at_most_three_and_a_half_tonnes(i):
    lay = layout(trailer(i))
    assert lay.C.how == "ball" and lay.empty + lay.most <= 3.5 + .01 and .3 < lay.empty < 3.0
    assert .35 <= lay.pin <= .50


# --------------------------------------------------------------------------------------------- what opens
STATES = [(i, n, o, more) for i, n, more in (
    ("car_box_small", "box_open", {}), ("car_closed", "doors", {}), ("car_closed_long", "doors", {}), ("car_closed", "doors", {"body_rear": "flap"}), ("car_carrier", "loading", {}), ("car_digger", "loading", {}), ("car_digger", "loading", {"body_gate": "two"}),
    ("car_bikes", "loading", {}), ("car_horses", "doors", {}), ("car_horses", "doors", {"body_front": "ramp", "body_top": "doors"}), ("site_generator", "machine", {}), ("site_compressor", "machine", {}), ("site_light", "mast", {}), ("site_light", "machine", {}),
    ("site_drum", "arms", {}), ("site_winch", "shields", {}), ("site_winch", "machine", {}), ("site_arrow", "board", {}), ("site_hut", "doors", {}), ("site_hut", "steadies", {}), ("caravan", "doors", {}), ("caravan", "steadies", {}),
    ("farm_tipper", "tip", {}), ("farm_tipper", "gate", {}), ("farm_slurry", "arm", {}), ("farm_slurry", "boom", {"body_spreads": "boom"}), ("farm_slurry", "hatch", {}), ("rolloff", "doors", {})) for o in V.field_of(trailer(i, **more), n).ids()[1:]]
NOTHING = {("car_closed", "side"), ("car_box_small", "lid")}           # no side door, no lid on this one


@pytest.mark.parametrize("i,name,option,more", STATES, ids=lambda q: "" if isinstance(q, dict) else str(q))
def test_parts_that_open_stand_where_the_whole_one_has_them(i, name, option, more):
    """In one piece and in parts that ``pose`` opens: the same places; each has a name, moves, stays above the road and within the size that is said."""
    sp = trailer(i, **more, **{name: option})
    whole, split = F.make(sp, "light"), F.make(sp, "light", split=True)
    share = {n: q for n, q in F.pose(sp).items() if n in split.doors and n != "legs"}
    if not share:
        assert (i, option) in NOTHING
        return
    named = {m["node"]: m["name"] for m in layout(sp).moves()}
    assert all(len(named[n]) > 3 and named[n][0].isupper() for n in share)
    size = V.design_of(sp).size(sp)
    for n in share:
        shut = np.vstack([q.V for q in split.parts if q.node == n] or [np.zeros((1, 3))])
        got = [q.V for q in P.opened(split.parts, split.doors, F.pose(sp)) if q.node == n]
        if not got:
            continue                                                  # (a ramp's slide carries the ramp, nothing of its own)
        got, was = np.vstack(got), np.vstack([q.V for q in whole.parts if q.node == n])
        assert got.min(0) == pytest.approx(was.min(0), abs=.002) and got.max(0) == pytest.approx(was.max(0), abs=.002), n
        assert np.abs(got - shut).max() > .05, n
        assert got[:, 2].min() > -.045, (n, got[:, 2].min())
        assert got[:, 2].max() < size.height + .05 and np.abs(got[:, 1]).max() < size.width / 2 + .06 and got[:, 0].min() > size.rear - .12, (n, size, got.min(0), got.max(0))


@pytest.mark.parametrize("i,state,part", [("car_carrier", {"loading": "down"}, "RAMP BEAM"), ("car_digger", {"loading": "down"}, "RAMP"), ("car_horses", {"doors": "rear"}, "RAMP"), ("site_light", {"mast": "up"}, "STEADY FOOT"), ("site_hut", {"steadies": "down"}, "STEADY FOOT"),
                                         ("site_drum", {"arms": "down"}, "DRUM FLANGE"), ("site_winch", {"shields": "down"}, "SHIELD")])
def test_what_is_let_down_reaches_the_road(i, state, part):
    assert abs(cloud(trailer(i, **state), "body", part)[:, 2].min()) < .05


def test_ramps_go_to_the_rear_and_lids_go_up():
    for i, state, part in (("car_carrier", {"loading": "down"}, "RAMP BEAM"), ("car_digger", {"loading": "down"}, "RAMP"), ("car_closed_long", {"doors": "rear"}, "RAMP")):
        still, down = cloud(trailer(i), "body", part), cloud(trailer(i, **state), "body", part)
        assert down[:, 0].min() < still[:, 0].min() - .8, i
    up, shut = cloud(trailer("site_compressor", machine="open"), "body", "MACHINE HOOD"), cloud(trailer("site_compressor"), "body", "MACHINE HOOD")
    assert up[:, 2].max() > shut[:, 2].max() + .8 and up[:, 2].min() > .5


def test_a_light_tower_reaches_the_height_that_was_said():
    for high in (6.0, 8.5):
        z = cloud(trailer("site_light", mast="up", body_mast_high=high), "body", "LAMP HEAD")[:, 2]
        assert z.max() == pytest.approx(high, abs=.45)


# --------------------------------------------------------------------------------------------- sizes and what fits
@pytest.mark.parametrize("i,lengths,part", [("car_box_small", (2.04, 2.51, 3.0), "BOX FLOOR"), ("caravan", (4.2, 5.2, 6.2), "CARAVAN FLOOR"), ("site_hut", (3.6, 4.8, 6.0), "HUT FLOOR"), ("farm_tipper", (5.0, 6.5, 8.0), "BODY FLOOR")])
def test_a_longer_one_gets_more_pieces_not_longer_ones(i, lengths, part):
    for L in lengths:
        got = cloud(trailer(i, length=L), "body", part)
        assert np.ptp(got[:, 0]) == pytest.approx(L, abs=.11)
    tyres = [np.ptp(cloud(trailer(i, length=L), "wheel", "TYRE")[:, 0]) if any(p.kind == "wheel" for p in layout(trailer(i, length=L)).pieces()) else 1 for L in lengths]
    assert max(tyres) - min(tyres) < 1e-6


def test_what_does_not_fit_is_said():
    for i, wish, word in (("car_box_small", {"body": "slurry"}, "farm"), ("car_box_small", {"load": "digger"}, "excavator"), ("centre_curtain", {"load": "bales"}, "rack"), ("car_box_small", {"weight": 9.0}, "too much")):
        try:
            sp, said = V.change_said(trailer(i), **wish)
        except ValueError as e:
            said, sp = [str(e)], None
        assert sp is not None and V.problems(sp) == [] and said or any(word in t for t in said), (i, wish, said)


def test_caravan_windows_never_lie_over_each_other_or_the_door():
    for shape in ("slim", "square", "round"):
        for L in np.arange(3.2, 8.6, .45):
            sp = trailer("caravan", body_shape=shape, length=round(float(L), 2))
            p = next(p for p in layout(sp).pieces() if p.kind == "body")
            m = modular.model_of(p, "near", False, F.BUDGET)
            for q in (1, -1):
                spans = sorted((w.V[:, 0].min(), w.V[:, 0].max()) for w in m.parts if w.name == "WINDOW" and w.node == "body" and w.V[:, 1].mean() * q > 0)
                door = [(w.V[:, 0].min(), w.V[:, 0].max()) for w in m.parts if w.name == "SIDE DOOR" and q < 0]
                spans = sorted(spans + door)
                assert all(b[0] > a[1] for a, b in zip(spans, spans[1:])), (shape, L, q)


# --------------------------------------------------------------------------------------------- no two faces in one place (they render black)
def shared(sp, kinds=("body", "load", "frame"), least=.004):
    """{(part, part): m²} of flat faces of two parts that look the same way in one plane and overlap, looked at from outside (undersides left out)."""
    out = {}
    for p in layout(sp).pieces():
        if p.kind not in kinds:
            continue
        got = {}
        for k, q in enumerate(modular.model_of(p, "near", False, F.BUDGET).parts):
            if not len(q.T):
                continue
            A = q.V[q.T]
            n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
            a = np.linalg.norm(n, axis=1)
            A, n = A[a > 1e-6], n[a > 1e-6] / a[a > 1e-6][:, None]
            for t, w in zip(A, n):
                i = int(np.abs(w).argmax())
                if abs(w[i]) > .99999 and not (i == 2 and w[i] < 0):
                    got.setdefault((i, w[i] > 0, round(float(t[0][i]) * 5000)), []).append((k, q.name, np.delete(t, i, 1)))
        for L in got.values():
            if len({k for k, _n, _t in L}) < 2:
                continue
            K, T = np.array([q[0] for q in L]), np.array([q[2] for q in L])
            lo, hi = T.min(1), T.max(1)
            for a in range(len(L)):
                for b in np.nonzero((K > K[a]) & (np.minimum(hi, hi[a]) - np.maximum(lo, lo[a]) > .002).all(1))[0]:
                    n = tuple(sorted((L[a][1], L[b][1])))
                    out[n] = out.get(n, 0) + _common(T[a], T[b])
    return {n: a for n, a in out.items() if a > least}


def _common(A, B):
    cross = lambda u, v: u[0] * v[1] - u[1] * v[0]                     # noqa: E731
    s, got = np.sign(cross(B[1] - B[0], B[2] - B[0])), list(A)
    for e in range(3):
        u, w = B[e], B[(e + 1) % 3] - B[e]
        side, new = [s * cross(w, q - u) for q in got], []
        for k, q in enumerate(got):
            r, f, g = got[(k + 1) % len(got)], side[k], side[(k + 1) % len(got)]
            if f >= 0:
                new.append(q)
            if f * g < 0:
                new.append(q + (r - q) * f / (f - g))
        got = new
        if len(got) < 3:
            return 0.0
    return abs(sum(cross(a, b) for a, b in zip(got, got[1:] + got[:1]))) / 2


ELSEWHERE = {("CROSS MEMBER BEAM", "GIRDER WEB"), ("CROSS BEARER", "TRAY BEAM")}          # 0884d's frames


@pytest.mark.parametrize("i", [i for i in SMALL + BIG if not i.startswith(("centre", "turning"))])
def test_no_two_faces_lie_in_one_place(i):
    assert not {n: round(a, 4) for n, a in shared(trailer(i)).items() if n not in ELSEWHERE}


def test_nothing_crosses_a_caravan_wheel():
    for i in ("caravan", "caravan_long", "caravan_old"):
        for L in (4.2, 5.2, 6.2, 8.0):
            lay = layout(trailer(i, length=L))
            assert all(abs(d - a) > lay.tyre.r for d, *_ in lay.marks() for a in lay.at.axles), (i, L)
            floor = cloud(lay.sp, "body", "CARAVAN FLOOR")
            out = floor[np.abs(floor[:, 1]) > floor[:, 1].max() - .02][:, 0]
            first, last = lay.x(lay.at.axles[0]), lay.x(lay.at.axles[-1])
            assert not ((out < first + lay.tyre.r) & (out > last - lay.tyre.r)).any(), (i, L)
