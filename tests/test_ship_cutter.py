"""The dredger with a cutter (task 0890e3): whole at every length, up and digging; her ladder reaches the depth asked for; ladder, cutter, spuds, carriage, booms and crane move free.

Her files: ship_pontoon.py, cutter_gear.py, pontoon_hull.py, cutter_ladder.py, cutter_spuds.py, cutter_booms.py, cutter_house.py, cutter_deck.py, cutter_dredger.py (a lane run reads the names here)."""
import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import ship_frame as F, ship_space
from fresing_render.core.boats.ship_parts import cutter_ladder as CL
from fresing_render.core.vehicles import kit
from test_ship_dredge import _drawn, _lay, _made, _meet, _pieces, _where

ME = "cutter_dredger"
LENGTHS = (16.5, 18, 19.8, 22, 24, 25.5, 27, 29, 29.9, 30, 31.5, 33, 36, 38, 39.9, 40, 42, 44.9, 45, 47, 49.3, 52, 55, 58.8, 60, 62)
TRY = (16.5, 25.5, 33, 41, 49.3, 58.8)
HAVE = {"pontoon", "cutter_ladder", "spuds", "cutter_house", "cutter_deck"}
DIG = {"ends": [["cutter_ladder", {"state": "dig"}], ["spuds", {"down": "work"}]]}
FREE = ("RAIL", "ROPE", "AERIAL", "WIRE", "STAIR")


def test_she_is_whole_at_every_length():
    for n in LENGTHS:
        for own in ({}, DIG):
            L = _lay(ME, length=n, **own)
            ids = {p.module.id for p in L.pieces()}
            assert not L.clashes, (n, own, [c.text for c in L.clashes])
            assert HAVE <= ids, (n, own, HAVE - ids)
            assert n < 45 or "anchor_booms" in ids, (n, "no booms")
            assert n < 30 or "pillar_jib" in ids, (n, "no crane")


@pytest.mark.parametrize("length", TRY)
def test_every_piece_stays_in_its_room_close_by(length):
    for own in ({}, {**DIG, "stands": [["floating_pipe", {}]] + ([["anchor_booms", {"state": "out"}]] if length > 45 else [])}, {"deck_kind": "housed" if length > 45 else "usual", "house_floors": 2}):
        for p in _lay(ME, length=length, **own).puts:
            for q in _made(p).parts:
                if any(w in q.name for w in FREE):
                    continue
                V = q.V
                out = np.min([np.max([a - V[:, 0], V[:, 0] - b, c - V[:, 1], V[:, 1] - d, e - .25 - V[:, 2], V[:, 2] - f], 0) for a, b, c, d, e, f in ship_space.boxes_of(p.module, p.v)], 0)
                assert out.max() < .2, (length, p.module.id, q.name, round(float(out.max()), 2), V[out.argmax()].round(1).tolist())


@pytest.mark.parametrize("length", (16.5, 25.5, 45, 58.8, 62))
def test_triangles(length):
    sp = B.new("offshore", design=ME, length=length)
    for level, most in (("close", 400000), ("near", 80000), ("light", 8000), ("far", 400)):
        assert 0 < kit.triangles(F.make(sp, level).parts) <= most, level


def test_nothing_of_a_cable_layer_on_her():
    for n in (25.5, 58.8):
        words = " ".join(f"{p.module.id} {p.module.label} " + " ".join(q.name for q in _made(p).parts) for p in _lay(ME, length=n).pieces()).lower()
        for w in ("carousel", "tensioner", "chute", "quadrant", "cable reel", "cable tank", "plough", "trench"):
            assert w not in words, w


def test_her_sizes_are_those_of_real_ones():
    """Hull, beam, how far the ladder stands out, weight: against six real ones (sheets linked in the task's report)."""
    for hull, beam, over, tonnes in ((16.5, 6.0, 26.0, 55), (19.8, 7.05, 30.8, 97), (25.5, 7.95, 38.5, 140), (33, 8.8, 49.0, 237), (49.3, 10.5, 61.2, 535), (58.8, 10.5, 70.0, 645)):
        L = _lay(ME, length=hull)
        parts, _m = _drawn(ME, hull)
        x = np.concatenate([q[3][:, 0] for q in parts])
        assert abs(L.beam - beam) < .05 and abs((x.max() - x.min()) - over) < .09 * over, (hull, L.beam, x.max() - x.min())
        assert .80 * tonnes < L.light < 1.2 * tonnes <= 1.25 * L.weight, (hull, L.light, L.weight, tonnes)


@pytest.mark.parametrize("length", TRY)
def test_the_cutter_reaches_the_depth_asked_for(length):
    deep = _lay(ME, length=length).form.plan.dig
    for d in (.5 * deep, deep):
        L = _lay(ME, length=length, ends=[["cutter_ladder", {"state": "dig", "depth": d}], ["spuds", {}]])
        p = _pieces(L, "cutter_ladder")[0]
        low = min(float(q.V[:, 2].min()) for q in _made(p).parts if q.name == "CUTTER BLADE") + p.at[2]
        assert abs(-low - d) < .12 * d and L.gm > .3, (length, d, low)


@pytest.mark.parametrize("length", TRY)
def test_the_ladder_swings_down_through_the_opening_without_touching(length):
    parts, moves = _drawn(ME, length, ends=[["cutter_ladder", {"wires": "no"}], ["spuds", {}]])
    mine = {"ladder", "cutter"}
    m = moves["ladder"]
    for f in (0, .1, .25, .5, .75, 1):
        Q = _where(parts, moves, {"ladder": m.lo + f * (m.hi - m.lo)})
        got = {g for g in _meet([q for q in Q if q[2] in mine], [q for q in Q if q[2] not in mine]) if not ("HINGE" in g[0] + g[1] or g[1] == "SUCTION HOSE")}
        assert not got, (length, f, got)
    for a in (0, 25, 50):                                               # the cutter goes round: only its shaft is held
        Q = _where(parts, moves, {"cutter": a})
        got = {g for g in _meet([q for q in Q if q[2] == "cutter"], [q for q in Q if q[2] == "ladder"]) if g[0] != "CUTTER SHAFT"}
        assert not got, (length, a, got)


@pytest.mark.parametrize("length", TRY)
def test_the_spuds_go_down_and_the_carriage_along(length):
    parts, moves = _drawn(ME, length)
    names = [n for n in ("spud_work", "spud_step") if n in moves]
    assert len(names) == 2 and ("spud_carriage" in moves) == (length >= 30)
    for f in (0, .3, .7, 1):
        pose = {n: moves[n].lo + f * (moves[n].hi - moves[n].lo) for n in names + [n for n in ("spud_carriage",) if n in moves]}
        Q = _where(parts, moves, pose)
        for n in names:
            got = _meet([q for q in Q if q[2] == n], [q for q in Q if q[2] != n])
            assert not got, (length, f, n, got)
        got = {g for g in _meet([q for q in Q if q[2] == "spud_carriage"], [q for q in Q if q[2] not in ("spud_carriage", "spud_work")]) if "RAIL" not in g[1] and "WIRE" not in g[1]}
        assert not got, (length, f, got)
    low = _where(parts, moves, {n: moves[n].lo for n in names})
    deep = _lay(ME, length=length).form.plan.dig
    assert min(float(q[3][:, 2].min()) for q in low if q[2] == "spud_work") < -deep, "she can stand where she digs deepest"


@pytest.mark.parametrize("length", (33, 41, 49.3, 58.8))
def test_booms_and_crane_turn_free(length):
    parts, moves = _drawn(ME, length)
    todo = [n for n in moves if n.startswith(("anchor_boom", "pillar_jib"))]
    assert len(todo) == (3 if length >= 45 else 1)
    for n in todo:
        m = moves[n]
        for a in np.linspace(m.lo, m.hi, 13):
            Q = _where(parts, moves, {n: float(a)})
            got = {g for g in _meet([q for q in Q if q[2] == n], [q for q in Q if q[2] != n]) if g[1] not in ("BOOM MAST", "PILLAR", "PILLAR RING")}
            assert not got, (length, n, round(float(a)), got)


@pytest.mark.parametrize("length", (25.5, 33, 49.3, 58.8))
def test_stairs_lead_through_openings(length):
    parts, _m = _drawn(ME, length)
    mine = [p for p in parts if p[0].startswith("cutter_house")]
    got = _meet([p for p in mine if p[1] == "STEP"], [p for p in parts if p[1] not in ("STEP", "STAIR", "STAIR RAIL")])
    assert not got, (length, got)


@pytest.mark.parametrize("length", TRY)
def test_nothing_of_one_piece_runs_through_another(length):
    """Rooms are boxes: here the shapes themselves. Only what is bolted on her touches her deck, and a pipe goes on where the next one ends."""
    parts, _m = _drawn(ME, length)
    who = sorted({p[0] for p in parts if not p[0].startswith("pontoon")})
    for i, a in enumerate(who):
        for b in who[i + 1:]:
            got = {g for g in _meet([p for p in parts if p[0] == a], [p for p in parts if p[0] == b]) if not (g[0] == g[1] == "DISCHARGE PIPE")}
            assert not got, (length, a, b, got)


def test_a_ladder_needs_an_opening():
    with pytest.raises(ValueError, match="opening"):
        B.new("offshore", design=ME, length=60, hull="one", house="none", deck="none", ends=[["cutter_ladder", {}]])
    p = _lay(ME, length=25.5).form.plan
    q = CL.sizes(_pieces(_lay(ME, length=25.5), "cutter_ladder")[0].v)["p"]
    assert q.cuts() == p.cuts() and abs(q.tall - p.tall) < 1e-6, "hull and ladder read the same plan"
