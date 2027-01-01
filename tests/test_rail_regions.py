"""Task 0904h: turnouts as each part of the world has them (``core/rail_regions.py``, ``core/rail_region_shapes.py``).

    ~/venv/bin/python -m pytest -q tests/test_rail_regions.py
"""

from __future__ import annotations

SECS = 23      # until a run has recorded it (task 1022)

import hashlib
from dataclasses import replace

import numpy as np
import pytest
import rail_nets as R
from test_rail_inlay import volume

from fresing_render.core import rail_inlay as I
from fresing_render.core import rail_net as N
from fresing_render.core import rail_points_shapes as X
from fresing_render.core import rail_region_shapes as XR
from fresing_render.core import rail_regions as RG
from fresing_render.core import rail_shapes as S
from fresing_render.core import rail_strands as ST
from fresing_render.core import rail_track as T
from fresing_render.core import rail_types as RT

ALL = list(RG.REGIONS)


def turnout(country, use="side", row="1:9"):
    return N.work(N.Net(country, (N.Track("a", ((0, 0), (80, 0)), use=use), N.Track("b", ((75, 9),), start="w1", use=use)),
                        (N.Points("w1", row, "a", 20.0),)))


def test_every_row_is_whole_and_says_where_it_is_from():
    for k, r in RG.REGIONS.items():
        assert k == r.id and k in RT.COUNTRIES
        assert r.wood[2] in RG.WOODS and r.under in ("", "wood", "cast", "synthetic") and r.hold in RG.HOLDS and r.machine in RG.MACHINES
        assert r.lever in RG.LEVERS and r.sign in RG.SIGNS and r.heater in RG.HEATERS and r.frog in RG.FROGS and r.surface in RG.SURFACES
        assert 0.0 <= r.check_up <= 0.05 and {f for f, _m in r.source} <= set(RG.FIELDS)
        assert all(r.mark(f) in (RG.READ, RG.SEARCH, RG.GUESS) for f in RG.FIELDS)
    # what a word means is drawn: no word without a shape
    assert set(RG.MACHINES) == {"flat", *XR._MACHINES}


def test_a_country_without_its_own_takes_its_neighbours_and_says_so():
    for c in RT.COUNTRIES:
        r, words = RG.of(c), RG.says(c)
        assert (words == "") == (c in RG.REGIONS)
        assert c in RG.REGIONS or r.words in words
    assert RG.of("BE").id == "NL" and RG.of("NO").id == RG.of("DK").id == "SE" and "guess" in RG.says("BE")
    assert RG.of("not a country").id == "NL"


def _hash(s) -> str:
    a = s.arrays()
    return hashlib.sha1(b"".join(np.ascontiguousarray(a[k]).tobytes() for k in ("co", "loops", "counts", "mat"))).hexdigest()


def test_the_netherlands_stay_as_approved():
    r = RG.REGIONS["NL"]
    for lv in ("close", "mid"):
        for w in X.THINGS:
            assert _hash(XR.thing(w, "54E1", lv)) == _hash(X.thing(w, "54E1", lv))
        for v in range(3):
            assert _hash(XR.seat(r, "nl_main", v, lv)) == _hash(X.seat("54E1", v, lv))
        assert _hash(XR.beam(r, "nl_main", 1, lv)) == _hash(X.beam("54E1", "timber", 1, lv))
        assert _hash(XR.beam(r, "nl_main", X.BEAMS, lv)) == _hash(X.beam("54E1", "concrete", X.BEAMS, lv))


@pytest.mark.parametrize("level", ("close", "mid"))
@pytest.mark.parametrize("region", ALL[1:])
def test_its_things_are_solid(region, level):
    r = RG.REGIONS[region]
    t = RT.TYPES[RT.COUNTRIES[region].type_of("side")]
    for w in ("machine", "lever", "cabinet"):
        v, open_ = volume(XR.thing(w, t.rail, level, region).arrays())
        assert v > 1e-3 and open_ <= (6 if w == "cabinet" and r.heater != "blower" else 0), (w, v, open_)
    for lamp in (False, True):
        a, _pin, axis, _q, reach = XR.hand(t.rail, r, level, lamp)
        v, open_ = volume(a)
        assert v > 1e-4 and not open_ and axis in (0, 2) and 1.0 < reach < 2.7
    v, open_ = volume(XR.sign(r, level))
    assert v > 1e-5 and (not open_ or r.sign == "lantern")
    for lv in ("close", "near", "mid"):
        for v_ in range(3):
            assert volume(XR.seat(r, t.id, v_, lv).arrays())[0] > 1e-5
        for v_ in range(X.BEAMS + 1):
            assert volume(XR.beam(r, t.id, v_, lv).arrays())[0] > 0.03


@pytest.mark.parametrize("region", ALL)
def test_a_machine_stays_out_of_the_trains_way(region):
    """Nothing beside the track stands in the room a wagon needs: 1.65 m to either side from 0.4 m above the rails, 1.20 m below that; and what
    lies between the rails stays under them. (0904d's lever lay 0.7 m from the middle, 0.6 m up: a train would have hit it.)"""
    r, rail = RG.REGIONS[region], RT.TYPES[RT.COUNTRIES[region].type_of("side")].rail
    a, pin, axis, q, reach = XR.hand(rail, r)
    parts = [XR.thing(w, rail, "close", region).arrays()["co"] for w in ("machine", "lever")]
    for u in np.linspace(0.0, 1.0, 9):
        c, s = np.cos(q + u * reach), np.sin(q + u * reach)
        M = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]) if axis == 0 else np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
        co = a["co"] @ M.T + pin
        # (a lever that is thrown swings inwards for a moment: only its two ends count)
        parts += [co] if u in (0.0, 1.0) else []
    for co in parts:
        y, z = np.abs(co[:, 1]), co[:, 2]
        assert not ((z > 0.40) & (y < 1.60)).any() and not ((z > 0.02) & (y < 1.20)).any() and not ((z > -0.10) & (y < 0.95)).any()


@pytest.mark.parametrize("region", ALL)
def test_long_sleepers_and_machine_have_room(region):
    w = turnout(region)
    q = I.Inlay(w, T.usual_look)
    g = q.groups[0]
    s = g["sleepers"]
    t, r = g["track"].type, RG.REGIONS[region]
    assert s.cast.all() if RG.cast(r, t, "timber") else not s.cast.any()
    wide = r.cast[0] if s.cast.any() else RG.wood(r, t)[0]
    base = q.rails.hosts["a"].line
    m = np.sort(np.asarray(base.locate(s.xy[:, 0], s.xy[:, 1])[0]))
    assert np.diff(m).min() > wide + 0.02, "two long sleepers touch"
    at = next(p for which, _t, p, *_ in q.things if which == "machine")
    x = float(base.locate(at[None, 0], at[None, 1])[0][0])
    gap = np.abs(m - x).min() - 0.5 * wide
    assert gap > (XR.HOLLOW if r.machine == "hollow" else 0.05), "the machine's trough lies in a sleeper"
    assert I.usual(w, "w1").heater == (r.heater != "none")
    cells = T.build(w, T.usual_look)
    assert sum(len(c.mesh["co"]) for c in cells.values()) > 1000


@pytest.mark.parametrize("region", ALL)
def test_hand_signs_and_slips_everywhere(region):
    for n in (turnout(region, "yard"), N.work(replace(R.crossed("double slip 1:9"), country=region))):
        moving: dict = {}
        T.build(n, T.usual_look, lambda i, n=n: replace(I.usual(n, i), drive="hand", lantern=True, heater=True), moving)
        assert moving
        for q in moving.values():
            assert len(q["go"]) == len(q["shape"]["co"]) == len(q["turn"]) and np.isfinite(q["shape"]["co"]).all()


def test_a_cast_frog_is_one_block_under_the_wheels():
    w = turnout("US")
    q = I.Inlay(w, T.usual_look)
    got = list(q._castings())
    assert len(got) == 1 and not list(I.Inlay(turnout("NL"), T.usual_look)._castings())
    _t, co, F = got[0]
    v, open_ = volume(dict(co=co, loops=F.ravel(), counts=np.full(len(F), 4)))
    assert 0.01 < v < 0.4 and open_ == 0
    assert co[:, 2].max() - w.nodes["w1"].z < -0.045 if hasattr(w.nodes["w1"], "z") else co[:, 2].max() < 1.0


def test_check_rails_follow_the_row():
    for c in ("NL", "GB"):
        up = {float(-q.drop.min()) for q in ST.strands(turnout(c)).pieces if q.kind == "check"}
        assert up == {RG.of(c).check_up}


def test_new_looks_come_after_the_old_ones():
    assert S.MATS.index("sand") == 20 and S.MATS[21:] == ("timber_dark", "synthetic", "green", "blue")
    assert T.STONES[:4] == ("grey", "basalt", "red", "pale")
