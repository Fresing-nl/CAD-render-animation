"""The driver's cab, the passage and the people of a metro and a tram at the level "Full" (task 0905h)."""
from __future__ import annotations

SECS = 138      # until a run has recorded it (task 1022)

import math

import bpy  # noqa: F401
import numpy as np
import pytest
from city_pieces import HEADS, drawn, model, new, right
from fresing_render.core.vehicles import looks, train_frame as F
from fresing_render.core.vehicles.looks import saloon
from fresing_render.core.vehicles.trains.saloon import people

IN_IT = {"DESK", "DESK EDGE", "CAB SCREEN", "CAB BUTTON", "CAB SWITCH", "CAB LEVER GRIP", "LEVER GAITER", "STOP BUTTON", "HANDSET", "HANDSET LEAD", "CAB PEDAL", "CAB SEAT RAIL", "ROOM SEAT PAD", "BLIND CLOTH", "CAB BREAKER LEVER", "CAB DOOR PANE", "WINDOW TRIM", "CAB LAMP",
         "CAB LETTERS", "CAB GAUGE NEEDLE", "CAB MAT", "SCREEN SHELF", "EXTINGUISHER"}


def size(p):
    return p.V.min(0), p.V.max(0)


@pytest.mark.parametrize("design", ["rail_metro_end", "rail_tram_old"])
def test_a_cab_one_can_stand_in(design):
    piece, m = drawn(new(design), HEADS[design], level="full")[0]
    n = sum(len(p.T) for p in m.parts)
    assert n <= F.BUDGET.full["head"] and all(np.isfinite(p.V).all() and p.mat in looks.KEYS for p in m.parts)
    names = {p.name for p in m.parts}
    assert IN_IT <= names, IN_IT - names
    assert not names & {"DESK LEVER GRIP","DESK LEVER", "LEVER SLOT"}                    # nothing of the plain desk is left in it
    # its things stand between the wall behind and the front, inside the skin
    lo, hi = np.min([size(p)[0] for p in m.parts if p.name in IN_IT], 0), np.max([size(p)[1] for p in m.parts if p.name in IN_IT], 0)
    nose = max(size(p)[1][0] for p in m.parts if p.name == "CAB NOSE")
    assert lo[0] > -.12 and hi[0] < nose and -lo[1] < piece.module.long(piece.v) + 1.6 and hi[1] < 1.5
    # the driver's hand is at the lever, the shoes over the floor
    grip = np.concatenate([p.V for p in m.parts if p.name == "CAB LEVER GRIP"])
    who = np.concatenate([p.V for p in m.parts if p.name == "DRIVER"])
    assert np.linalg.norm(who - grip.mean(0), axis=1).min() < .05
    floor = max(size(p)[1][2] for p in m.parts if p.name == "CAB FLOOR")
    assert -.01 < who[:, 2].min() - floor < .06


def test_the_other_end_has_no_driver_and_the_plainer_levels_stay():
    sp = new("rail_metro_end")
    piece, m = drawn(sp, "cab_metro", level="near")[0]
    right(m, "head", 1)
    assert not {p.name for p in m.parts} & {"CAB PEDAL", "DESK EDGE", "WINDOW TRIM"}
    assert all(not p.mat.startswith("room_") for p in m.parts)


@pytest.mark.parametrize("design", ["rail_metro_mid", "rail_tram_mid"])
def test_the_passage_is_open_and_its_floor_closed_in_a_bend(design):
    sp = new(design)
    lay = F.FRAME.layout(sp)
    got = [p for p in lay.pieces() if p.module.id == "gangway"]
    assert got
    m = model(got[0], "full")
    names = {p.name for p in m.parts}
    assert {"PASSAGE FLOOR", "PASSAGE HOOP", "PASSAGE SIDE"} <= names and "PASSAGE WALL" not in names
    mid = max(size(p)[1][0] for p in m.parts if p.name == "PASSAGE HOOP") + .006
    plates = [p for p in m.parts if p.name == "PASSAGE FLOOR"]
    V_ = np.concatenate([p.V for p in plates])
    for sgn in (1, -1):
        side = V_[V_[:, 1] * sgn > .1]
        lap, half = side[:, 0].max() - mid, np.abs(side[:, 1]).max()
        turn = 2 * math.atan(lay.length / 2 / lay.bend)
        assert 2 * half * math.tan(turn / 2) < 2 * lap, (design, turn, lap, half)              # at its edge the two plates still lie over each other
    left, right_ = (V_[V_[:, 1] * s > .1][:, 2].max() for s in (1, -1))
    assert left - right_ > .004                                                      # one lies on the other's, they never meet
    # nothing stands in the way at breast height
    f = V_[:, 2].max()
    inside = [p.name for p in m.parts if ((np.abs(p.V[:, 1]) < .30) & (p.V[:, 2] > f + .1) & (p.V[:, 2] < f + 1.7)).any()]
    assert not inside, inside


def test_people_sit_and_hold_on():
    ps = people.sitting(4)
    Q = np.concatenate([p.V for p in ps])
    assert sum(len(p.T) for p in ps) < 26000 and abs(Q[:, 2].min()) < .03 and -.12 < Q[:, 0].min() and 1.15 < Q[:, 2].max() < 1.45
    hold = (.10, .32, 1.25)
    Q = np.concatenate([p.V for p in people.standing(1, hold)])
    assert np.linalg.norm(Q - hold, axis=1).min() < .06 and abs(Q[:, 2].min()) < .03
    ps[0].V += 1                                                                    # what one gets is one's own
    assert abs(np.concatenate([p.V for p in people.sitting(4)])[:, 2].min()) < .03


def test_every_look_of_the_room_has_a_surface():
    from fresing_render.blender import vehicle_room
    keys = [k for k in (*saloon.LOOKS, *saloon.GLASS) if k.startswith("room_")]
    assert keys and all(k in looks.KEYS for k in keys)
    assert {*saloon.LOOKS, *saloon.GLASS} == set(saloon.ROOM) and {q[0] for q in saloon.ROOM.values()} <= set(vehicle_room.SURFACE)
