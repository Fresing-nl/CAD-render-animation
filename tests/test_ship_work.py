"""The offshore work ships built from pieces (task 0890e1): whole at every length, empty and at work; nothing out of its room; their cranes, legs and gangway stand and move as they should."""
import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import ship_frame as F, ship_space
from fresing_render.core.boats.ship_parts import work_gangway as WG, work_mast_crane as MC
from fresing_render.core.vehicles import kit

LOADS = {"wind_installer": ("none", "turbines", "foundations"), "crane_ship": ("none", "foundations", "turbines"), "service_ship": ("none", "cargo", "containers")}
HAVE = {"wind_installer": {"work_house", "work_legs", "leg_crane", "work_mast", "work_winches", "azimuths"}, "crane_ship": {"work_house", "great_crane", "work_mast", "work_winches", "azimuths"},
        "service_ship": {"work_sleek", "boat_landing", "work_winches", "azimuths"}}
LONG = {"wind_installer": (*range(80, 175, 6), 175), "crane_ship": range(110, 231, 8), "service_ship": range(50, 136, 5)}
# ropes and stays that hang free over the deck, and what stands inside the hull
FREE = ("RAIL", "ROPE", "STAY", "FALL", "LEG RING", "CAP", "CRANE TUB", "CRANE RING")


def _lay(design, **kw):
    return F.FRAME.layout(B.new("offshore", design=design, **kw))


def _made(p, level="close"):
    with kit.at_level(level):
        return p.module.make(p.v.at(level, False))


def _piece(L, i):
    return next(p for p in L.puts if p.module.id == i)


@pytest.mark.parametrize("design", list(LOADS))
def test_she_is_whole_at_every_length(design):
    for k, n in enumerate(LONG[design]):
        for load in ("none", LOADS[design][1 + k % 2]):
            L = _lay(design, length=n, load=load)
            ids = {p.module.id for p in L.puts}
            assert not L.clashes, (n, load, [c.text for c in L.clashes])
            assert HAVE[design] <= ids and (load == "none" or load in ids), (n, load, HAVE[design] - ids)
            if design == "service_ship":
                assert ("work_gangway" in ids) == (n >= 58), n


@pytest.mark.parametrize("design,length,load", [("wind_installer", 139, "turbines"), ("wind_installer", 100, "foundations"), ("crane_ship", 180, "foundations"), ("crane_ship", 120, "none"), ("service_ship", 85, "none"), ("service_ship", 60, "none"), ("service_ship", 125, "none")])
def test_every_piece_stays_in_its_room_close_by(design, length, load):
    seen = set()
    for p in _lay(design, length=length, load=load).puts:
        if p.module.id in seen or p.module.role in ("hull", "drive"):
            continue
        seen.add(p.module.id)
        for q in _made(p).parts:
            if any(w in q.name for w in FREE):
                continue
            V = q.V
            out = np.min([np.max([a - V[:, 0], V[:, 0] - b, c - V[:, 1], V[:, 1] - d, e - .12 - V[:, 2], V[:, 2] - f], 0) for a, b, c, d, e, f in ship_space.boxes_of(p.module, p.v)], 0)
            assert out.max() < .35, (p.module.id, q.name, round(float(out.max()), 2), V[out.argmax()].round(1).tolist())


def test_the_great_cranes_boom_lies_in_its_rest():
    for n in (120, 180, 220):
        p = _piece(_lay("crane_ship", length=n), "great_crane")
        assert p.v.rest == "yes"
        P = {}
        for q in _made(p).parts:
            P.setdefault(q.name, []).append(q.V)
        pad = np.concatenate(P["BOOM REST PAD"])
        c = pad.mean(0)
        G = np.concatenate(P["CRANE GIRDER"] + P["CRANE FLANGE"] + P["CRANE BOOM HEAD"])
        near = G[np.hypot(*(G[:, :2] - c[:2]).T) < 7]
        assert len(near) and -.6 < near[:, 2].min() - pad[:, 2].max() < .5, (n, float(near[:, 2].min()), float(pad[:, 2].max()))


def test_the_great_crane_turns_and_lifts_without_its_mast_going_along():
    m = _made(_piece(_lay("crane_ship"), "great_crane"))
    by = {q.name: q.node for q in m.parts}
    assert by["CRANE MAST"] == by["CRANE FOOT"] == "body" and by["CRANE GIRDER"] == "crane_boom" and by["CRANE BED"] == "crane_slew"
    assert m.moves["crane_boom"].on == "crane_slew"


def test_a_crane_with_something_on_its_hook_holds_it_over_the_ground():
    for hook in ("tower", "nacelle", "piece"):
        L = _lay("crane_ship", cranes=[["great_crane", {"stand": "starboard", "rise": 60, "turn": -75, "hook": hook}]])
        assert not L.clashes, (hook, [c.text for c in L.clashes])
        p = _piece(L, "great_crane")
        z = min(float(q.V[:, 2].min()) for q in _made(p).parts if q.node == "crane_boom")
        assert z > -p.at[2], (hook, z)


def test_the_gangway_reaches_out_over_her_side_and_slides():
    for side, s in (("port", 1), ("starboard", -1)):
        L = _lay("service_ship", stands=[["work_gangway", {"side": side, "turn": 90, "rise": 0, "out": 100, "crutch": "no"}]])
        assert not L.clashes, [c.text for c in L.clashes]
        p = _piece(L, "work_gangway")
        m = _made(p)
        tip = np.concatenate([q.V for q in m.parts if q.name == "GANGWAY BUMPER"])
        assert s * p.at[1] > 0 and p.at[1] * s + tip[:, 1].max() > L.beam / 2 + .6 * p.v.reach
        assert m.moves["gangway_out"].on == "gangway_rise" and m.moves["gangway_rise"].on == "gangway_slew"
        d = np.asarray(m.moves["gangway_out"].axis, float)
        assert d == pytest.approx([0, 1, 0], abs=1e-6)                     # (a piece is drawn to port; the frame mirrors it)


def test_pushed_all_the_way_out_the_inner_part_still_sits_in_the_outer_one():
    for reach in (14, 28, 45):
        L = _lay("service_ship", length=110, stands=[["work_gangway", {"reach": reach, "out": 100, "turn": 90, "crutch": "no"}]])
        P = _made(_piece(L, "work_gangway")).parts
        a = np.concatenate([q.V for q in P if q.name == "GANGWAY BRIDGE"])
        b = np.concatenate([q.V for q in P if q.name == "GANGWAY END"])
        assert a[:, 1].max() - b[:, 1].min() > .15 * reach, reach


@pytest.mark.parametrize("design, crane", (("wind_installer", "leg_crane"), ("crane_ship", "great_crane")))
def test_the_boom_lies_forward_in_a_frame_on_her_deck(design, crane):
    for load in ("none", "foundations"):
        for n in (*LONG[design][::3], max(LONG[design])):
            L = _lay(design, length=n, load=load)
            p = _piece(L, crane)
            V = [q.V for q in _made(p).parts if q.name.startswith("BOOM REST")]
            assert p.turn == (1, 1) and V, (n, load)
            V = np.concatenate(V) * [*p.turn, 1] + p.at
            deck = L.areas["main"]
            assert abs(V[:, 2].min() - deck.z) < .1 and V[:, 0].max() < deck.x1 and np.abs(V[:, 1]).max() < L.beam / 2, (n, load, V.min(0), V.max(0))


def _gap(V, T, axis):
    """The smallest distance, seen from above, of a part's edges from an upright line."""
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    A, d = V[e[:, 0], :2] - axis, V[e[:, 1], :2] - V[e[:, 0], :2]
    t = np.clip(-(A * d).sum(1) / ((d * d).sum(1) + 1e-12), 0, 1)
    return float(np.hypot(*(A + t[:, None] * d).T).min())


@pytest.mark.parametrize("level", ("close", "near", "light"))
def test_nothing_of_the_crane_goes_through_a_leg(level):
    """Owner, 28 Dec 2026: the boom's ropes ran straight through the leg the crane stands round."""
    for n, kind in ((80, "round"), (110, "lattice"), (140, "round"), (175, "lattice"), (175, "round")):
        for rise, turn in ((None, 0), (60, -80), (78, 35)):
            own = {} if rise is None else {"cranes": [["leg_crane", {"rise": rise, "turn": turn, "rest": "no"}]]}
            own["stands"] = [["work_legs", {"kind": kind}]]
            L = _lay("wind_installer", length=n, **own)
            c = _piece(L, "leg_crane")
            parts = F.placed(_made(c, level), c, set(), set()).parts
            for p in (p for p in L.puts if p.module.id == "work_legs"):
                r = max(np.hypot(q.V[:, 0], q.V[:, 1]).max() for q in _made(p).parts if q.name in ("LEG", "LEG RACK", "LEG BRACE", "LEG HEAD"))
                bad = {(q.name, round(g - r, 2)) for q in parts if q.node != "body" for g in [_gap(np.asarray(q.V), np.asarray(q.T), p.at[:2])] if g < r + .05}
                assert not bad, (n, rise, p.at, bad)


def test_figures_on_the_legs_can_be_read_on_both_sides():
    L = _lay("wind_installer")
    legs = [F.placed(_made(p), p, set(), set()) for p in L.puts if p.module.id == "work_legs"]
    # the same figures, only somewhere else: nothing is mirrored
    F_ = [np.concatenate([q.V for q in m.parts if q.name == "LEG FIGURES"]) for m in legs]
    at = [p.at for p in L.puts if p.module.id == "work_legs"]
    for V, p in zip(F_[1:], at[1:]):
        assert np.allclose(V - p, F_[0] - at[0], atol=1e-3)


def test_a_helicopter_deck_leaves_the_service_ship_her_own_house():
    for n in range(68, 136, 9):
        L = _lay("service_ship", length=n, house="work_sleek", house_heli="yes")
        assert not L.clashes and "work_sleek" in {p.module.id for p in L.puts}, (n, [c.text for c in L.clashes])
        m, p = _made(_piece(L, "work_sleek")), _piece(L, "work_sleek")
        for q in (q for q in m.parts if q.name == "HELIDECK STRUT"):
            out = np.min([np.max([a - q.V[:, 0], q.V[:, 0] - b, c - q.V[:, 1], q.V[:, 1] - d, e - q.V[:, 2], q.V[:, 2] - f], 0) for a, b, c, d, e, f in ship_space.boxes_of(p.module, p.v)], 0)
            assert out.max() < .35, (n, float(out.max()))


def test_the_boat_landing_ends_in_the_water():
    for n in (50, 85, 130):
        L = _lay("service_ship", length=n)
        for p in (q for q in L.puts if q.module.id == "boat_landing"):
            low = min(float(q.V[:, 2].min()) for q in _made(p).parts)
            assert -2.5 < p.at[2] + low < -.5, n


@pytest.mark.parametrize("design,load", [("wind_installer", "turbines"), ("crane_ship", "foundations"), ("service_ship", "containers")])
def test_triangles(design, load):
    sp = B.new("offshore", design=design, load=load)
    for level, most in (("close", 400000), ("near", 80000), ("light", 8000), ("far", 400)):
        got = F.make(sp, level) if level != "far" else F.make(sp, "far")
        assert 0 < kit.triangles(got.parts) <= most, level


def test_nothing_of_a_cable_layer_on_them():
    for design in LOADS:
        words = " ".join(f"{p.module.id} {p.module.label} " + " ".join(q.name for q in _made(p).parts) for p in _lay(design).puts).lower()
        for w in ("carousel", "tensioner", "chute", "quadrant", "cable reel", "cable tank", "plough", "trench"):
            assert w not in words, (design, w)


def test_the_helpers_hold_for_the_smallest_and_the_largest():
    crane = F.module("thing", "great_crane")
    L = _lay("crane_ship", length=110)
    assert MC._rooms(_piece(L, "great_crane").v) and crane.size(_piece(L, "great_crane").v)[2] > 25
    assert WG._main(_piece(_lay("service_ship"), "work_gangway").v) > 14
