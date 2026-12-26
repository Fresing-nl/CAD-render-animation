"""Task 0834e: what a mezzanine or its stair goes through is said with both names, and no flight of a stair rises over 3 m
(findings B8 and B21 of 0829b, ``tasks/0829/b/workshop/s4_mezz_checks.py``). The random halls are judged by the built
meshes, never by ``workshop_mezz``'s own arithmetic."""

import math
import random

import numpy as np
import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_mezz as MZ

import steady

NEW = ("mezz_deck", "mezz_door", "stair_deck", "mezz_wall", "stair_wall")


def hall(w=30.0, d=20.0, e=9.0):
    ws = W.rectangle(w, d, eaves=e, roof="flat", doors=False)
    return ws, ws.rooms[0]


def deck(i, x, y, length, depth, height=3.2, edge="front", at=0.0, run="out", turn=0.0, stairs=True, **st):
    return {"id": i, "x": x, "y": y, "length": length, "depth": depth, "turn": turn, "deck": height, "rails": "free",
            "stairs": [dict({"edge": edge, "at": at, "width": 1.0, "run": run}, **st)] if stairs else []}


def office(ws, x0, y0, x1, y1, eaves=4.0, name="Office"):
    n = [ws.add_node(*p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    for i in range(4):
        ws.add_wall(n[i], n[(i + 1) % 4], 0.15, sync=False)
    ws.sync_rooms()
    r = min(W.layout(ws), key=lambda i: i.area).room
    r.eaves, r.name = eaves, name
    return r


def said(ws, *codes) -> list:
    return [p for p in W.check(ws) if p.code in (codes or NEW)]


# ----------------------------------------------------------------------------------------------------- the finding

def test_two_decks_through_each_other_are_said_with_both_names():
    ws, _r = hall()
    ws.mezzanines = [deck("m1", 15, 12, 10, 5, stairs=False), deck("m2", 17, 13, 10, 5, 3.4, stairs=False)]
    p, = said(ws)
    assert p.code == "mezz_deck" and p.stops and p.where == ("mezzanine", "m2")
    assert '"m1"' in p.sentence() and '"m2"' in p.sentence() and "stand in each other" in p.sentence()


def test_a_deck_over_a_deck_needs_head_room():
    ws, _r = hall()
    ws.mezzanines = [deck("m1", 15, 12, 10, 5, 2.4, stairs=False), deck("m2", 17, 13, 10, 5, 4.2, stairs=False)]
    p, = said(ws)
    assert p.code == "mezz_deck" and "2.10 m" in p.sentence() and '"m1"' in p.sentence() and '"m2"' in p.sentence()
    ws.mezzanines[1]["deck"] = 5.2
    assert not said(ws)


def test_decks_side_by_side_are_no_fault():
    ws, _r = hall()
    ws.mezzanines = [deck("m1", 10, 12, 10, 5, stairs=False), deck("m2", 20, 12, 10, 5, stairs=False)]
    assert not said(ws)


@pytest.mark.parametrize("kind", ["straight", "quarter", "spiral", "ladder"])
def test_a_stair_through_another_deck_is_said_with_both_names(kind):
    ws, _r = hall()
    ws.mezzanines = [deck("m1", 15, 17, 10, 4, 4.5, kind=kind), deck("m2", 15, 11.9, 12, 6, 3.2, stairs=False)]
    q = said(ws, "stair_deck")
    assert len(q) == 1 and q[0].stops and q[0].where == ("mezzanine", "m1"), kind
    assert '"m1"' in q[0].sentence() and '"m2"' in q[0].sentence() and "front edge" in q[0].sentence()


def test_a_stair_under_a_deck_without_head_room_is_said():
    ws, _r = hall()
    ws.mezzanines = [deck("m1", 15, 17, 10, 4, 2.4), deck("m2", 15, 11.9, 12, 6, 3.6, stairs=False)]
    q, = said(ws)
    assert q.code == "stair_deck" and "head room" in q.sentence() and "2.30 m" in q.sentence()


def test_a_deck_through_an_office_in_the_hall_is_said_and_over_it_is_not():
    ws, _r = hall()
    office(ws, 16, 8, 22, 13)
    ws.mezzanines = [deck("m1", 13, 14, 12, 6, 3.2, stairs=False)]
    p, = said(ws)
    assert p.code == "mezz_wall" and p.stops and '"m1"' in p.sentence() and '"Office"' in p.sentence()
    ws.mezzanines[0]["deck"] = 5.2
    assert not said(ws)


def test_a_deck_over_an_inner_corner_is_said_with_its_walls():
    ws = W.Workshop(name="L")
    n = [ws.add_node(x, y) for x, y in ((0, 0), (30, 0), (30, 10), (12, 10), (12, 24), (0, 24))]
    for i in range(6):
        ws.add_wall(n[i], n[(i + 1) % 6], 0.3, sync=False)
    ws.sync_rooms()
    ws.rooms[0].eaves = 8.0
    ws.mezzanines = [deck("m1", 10, 8, 8, 6, turn=-45.0, stairs=False)]
    pl = MZ._Placed(W._Topo(ws), MZ.Mezz(ws.mezzanines[0]))
    line = W.layout(ws)[0].outline
    assert all(W._point_in(line, x, y) for x, y in pl.corners()) and W._point_in(pl.corners(), 12, 10)
    p, = said(ws)                                        # every corner of the deck in the room, the room's corner in it
    assert p.code == "mezz_wall" and p.sentence().count("the wall from") == 2


def test_a_deck_across_a_door_is_a_remark_with_the_free_height():
    ws, _r = hall()
    o = ws.add_opening("wCD", 15, "roller", width=4, height=4.5)
    ws.mezzanines = [deck("m1", 15, 17.3, 10, 5, 3.2, stairs=False)]
    p, = said(ws)
    low = 3.2 - MZ.Mezz(ws.mezzanines[0]).thick - MZ.beam_depth(MZ.Mezz(ws.mezzanines[0]))
    assert p.code == "mezz_door" and not p.stops and '"m1"' in p.sentence() and "roller door" in p.sentence()
    assert f"{math.floor(low * 100 + 1e-6) / 100:.2f} m" in p.sentence()
    o.height = 2.5                                       # the door ends under the deck
    assert "mezz_door" not in [q.code for q in said(ws) if "stands across" in q.sentence()]
    ws.mezzanines[0]["y"] = 8.0
    assert not said(ws)


# -------------------------------------------------------------------------------------------------------- the flights

def flights(s, height):
    lands = [z for t0, t1, z in s["treads"] if t1 - t0 >= 0.8 - 1e-9]
    zs = [height] + lands + [0.0]
    return [a - b for a, b in zip(zs, zs[1:])]


def test_no_flight_over_3_m_for_every_deck_height_in_cm():
    for cm in range(180, 1201):
        height = cm / 100
        for width in (0.6, 1.0, 1.5):
            s = MZ.stair_steps(height, width)
            most = MZ.ONE_FLIGHT if height <= MZ.ONE_FLIGHT else MZ.FLIGHT
            assert max(flights(s, height)) <= most + 1e-6, (height, width, flights(s, height))
            assert s["rise"] <= MZ.RISE_MAX + 1e-9 and 0.60 - 1e-9 <= 2 * s["rise"] + s["going"] <= 0.66 + 1e-9
            assert abs(s["rise"] * s["risers"] - height) < 1e-9 and len(s["treads"]) == s["risers"] - 1


def test_the_stairs_that_were_right_stay_as_they_were():
    for cm in range(180, 1201):
        height = cm / 100
        n = max(2, math.ceil(height / MZ.RISE_MAX - 1e-9))              # as few risers as the steps' height allows
        s = MZ.stair_steps(height, 1.0)
        assert s["risers"] == n or s["risers"] == n + 1
        if s["risers"] == n + 1:
            k = max(2, math.ceil(height / MZ.FLIGHT - 1e-9))
            cuts = [0] + [int(round(n * f / k)) for f in range(1, k)] + [n]
            assert max(b - a for a, b in zip(cuts, cuts[1:])) * height / n > MZ.FLIGHT


# --------------------------------------------------------------------------------------- random halls, by their meshes

def soup(part) -> np.ndarray:
    """Points all along every edge of a part's faces (each corner, and 11 between two)."""
    a = part.arrays()
    co = np.asarray(a["co"], float).reshape(-1, 3)
    nxt = np.arange(len(co)) + 1
    start, total = np.asarray(a["loop_start"]), np.asarray(a["loop_total"])
    nxt[start + total - 1] = start
    return np.concatenate([co + (co[nxt] - co) * t for t in np.linspace(0.0, 1.0, 12, endpoint=False)])


def in_deck(ws, m, pts, shrink) -> np.ndarray:
    """The points inside a deck's body – its plate and beams – ``shrink`` in from every side."""
    c, s = math.cos(math.radians(m["turn"])), math.sin(math.radians(m["turn"]))
    a = (pts[:, 0] - m["x"]) * c + (pts[:, 1] - m["y"]) * s
    b = -(pts[:, 0] - m["x"]) * s + (pts[:, 1] - m["y"]) * c
    z = MZ.Mezz(m)
    low = m["deck"] - z.thick - MZ.beam_depth(z)
    return (abs(a) < m["length"] / 2 - shrink) & (abs(b) < m["depth"] / 2 - shrink) & \
        (pts[:, 2] < m["deck"] - shrink) & (pts[:, 2] > low + shrink)


def random_hall(R):
    ws, _r = hall(30, 20, 9)
    for i in (1, 2):
        ws.mezzanines.append(deck(f"m{i}", R.uniform(7, 23), R.uniform(5, 15), R.uniform(4, 10), R.uniform(2.5, 5),
                                  R.uniform(2.4, 5.0), R.choice(MZ.EDGES), 0.0, R.choice(("out", "left", "right")),
                                  R.choice((0.0, 0.0, 30.0, 75.0)), kind=R.choice(("straight", "quarter", "spiral",
                                                                                   "ladder"))))
    if R.random() < 0.6:
        x, y = R.uniform(4, 20), R.uniform(3, 12)
        office(ws, x, y, x + R.uniform(3, 6), y + R.uniform(3, 5), R.uniform(2.5, 4.5))
    return ws


@pytest.mark.parametrize("part", range(4))
def test_random_halls_say_what_the_meshes_show(part):
    seen = {"stair_deck": 0, "mezz_deck": 0, "mezz_wall": 0, "clear": 0}
    for seed in range(part * 100, part * 100 + 40):
        ws = random_hall(random.Random(seed))
        codes = {(p.code, p.where[1]) for p in W.check(ws) if p.code in NEW}
        parts = W.parts(ws)
        for m, other in ((ws.mezzanines[0], ws.mezzanines[1]), (ws.mezzanines[1], ws.mezzanines[0])):
            alone = W.from_data(W.to_data(ws))           # the deck and its stair each by itself
            alone.mezzanines = [dict(m, stairs=[])]
            plain = {tuple(p) for p in np.round(soup(W.parts(alone)[f"mezzanine {m['id']}"]), 3)}
            every = soup(parts[f"mezzanine {m['id']}"])
            stair = np.array([p for p in every if tuple(np.round(p, 3)) not in plain]).reshape(-1, 3)
            if in_deck(ws, other, stair, 0.06).any():
                # (decks that stand in each other are said as that; there the rail beside the stair counts as "stair")
                assert ("stair_deck", m["id"]) in codes or ("mezz_deck", "m2") in codes, (seed, m["id"], codes)
                seen["stair_deck"] += ("stair_deck", m["id"]) in codes
            body = every[in_deck(ws, m, every, -0.01)]
            if in_deck(ws, other, body, 0.06).any():
                assert ("mezz_deck", "m2") in codes, (seed, codes)
                seen["mezz_deck"] += 1
            rooms = [i for i in W.layout(ws) if i.room.name == "Office"]
            if rooms:
                line, top = rooms[0].outline, rooms[0].room.eaves
                near = np.array([min(W._seg_dist(p[0], p[1], *line[i], *line[(i + 1) % len(line)])
                                     for i in range(len(line))) for p in body[::7]])
                if ((near < 0.03) & (body[::7][:, 2] < top - 0.05)).any():
                    assert ("mezz_wall", m["id"]) in codes, (seed, m["id"], codes)
                    seen["mezz_wall"] += 1
            seen["clear"] += not codes
    assert all(seen.values()), seen


def test_nothing_is_said_when_everything_stands_clear():
    for seed in range(60):
        R = random.Random(seed)
        ws, _r = hall(40, 24, 9)
        ws.mezzanines = [deck("m1", 8, 18, R.uniform(4, 8), 4, R.uniform(2.4, 3.9), "front", 0, "right"),
                         deck("m2", 30, 18, R.uniform(4, 8), 4, R.uniform(2.4, 3.9), "left", 0, "out")]
        office(ws, 14, 2, 20, 7)
        ws.add_opening("wAB", 32, "roller", width=4, height=4.5)
        assert not said(ws), (seed, [p.sentence() for p in said(ws)])


def test_the_check_stays_quick():
    ws, _r = hall(80, 40, 12)
    ws.mezzanines = [deck(f"m{i}", 6 + 9 * (i % 8), 6 + 9 * (i // 8), 7, 4, 3.2, kind="spiral") for i in range(32)]
    secs = steady.scaled(*steady.best(lambda: MZ.check(ws, W._Topo(ws)), 5))
    assert secs < 0.6, secs
