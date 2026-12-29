"""The dredgers built from pieces (task 0890e2): whole at every length, empty and at work; nothing out of its room; pipes, frames and cranes move free."""
import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import ship_frame as F, ship_space
from fresing_render.core.vehicles import kit

LONG = {"hopper_dredger": (*range(70, 225, 5), 92.1, 225)}
HAVE = {"hopper_dredger": {"dredger", "dredge_house", "dredge_bow", "suction_pipe", "sand_hopper", "radar_mast", "screws"}}
WORK = {"hopper_dredger": ({"load": "none", "stands": [["suction_pipe", {"side": "starboard", "state": "dig"}], ["suction_pipe", {"side": "port", "state": "out"}]]}, {"load": "sand", "load_kind": "mix", "load_full": 40}, {"load": "none"})}
FREE = ("RAIL", "ROPE", "AERIAL")                                        # what hangs free over the deck
INSIDE = ("HOPPER", "VALVE", "FEED", "OVERFLOW", "SAND", "INLET")                  # inside the open hold: its walls keep it, not its room


def _lay(design, **kw):
    return F.FRAME.layout(B.new("offshore", design=design, **kw))


def _made(p, level="close"):
    with kit.at_level(level):
        return p.module.make(p.v.at(level, False))


def _pieces(L, i):
    return [p for p in L.puts if p.module.id == i]


@pytest.mark.parametrize("design", list(LONG))
def test_she_is_whole_at_every_length(design):
    for k, n in enumerate(LONG[design]):
        for own in ({}, WORK[design][k % len(WORK[design])]):
            L = _lay(design, length=n, **own)
            ids = {p.module.id for p in L.pieces()}
            assert not L.clashes, (n, own, [c.text for c in L.clashes])
            assert HAVE[design] <= ids, (n, own, HAVE[design] - ids)


@pytest.mark.parametrize("design,length", [("hopper_dredger", 72), ("hopper_dredger", 128), ("hopper_dredger", 201)])
def test_every_piece_stays_in_its_room_close_by(design, length):
    for own in ({}, WORK[design][0]):
        seen = set()
        for p in _lay(design, length=length, **own).puts:
            if (p.module.id, p.v._got.get("side")) in seen or p.module.role in ("hull", "drive", "load"):
                continue
            seen.add((p.module.id, p.v._got.get("side")))
            for q in _made(p).parts:
                if any(w in q.name for w in FREE + INSIDE):
                    continue
                V = q.V
                out = np.min([np.max([a - V[:, 0], V[:, 0] - b, c - V[:, 1], V[:, 1] - d, e - .25 - V[:, 2], V[:, 2] - f], 0) for a, b, c, d, e, f in ship_space.boxes_of(p.module, p.v)], 0)
                assert out.max() < .35, (length, p.module.id, q.name, round(float(out.max()), 2), V[out.argmax()].round(1).tolist())


@pytest.mark.parametrize("design,length", [("hopper_dredger", 70), ("hopper_dredger", 128), ("hopper_dredger", 201), ("hopper_dredger", 225)])
def test_triangles(design, length):
    sp = B.new("offshore", design=design, length=length)
    for level, most in (("close", 400000), ("near", 80000), ("light", 8000), ("far", 400)):
        assert 0 < kit.triangles(F.make(sp, level).parts) <= most, level


def test_nothing_of_a_cable_layer_on_them():
    for design in LONG:
        words = " ".join(f"{p.module.id} {p.module.label} " + " ".join(q.name for q in _made(p).parts) for p in _lay(design).puts).lower()
        for w in ("carousel", "tensioner", "chute", "quadrant", "cable reel", "cable tank", "plough", "trench"):
            assert w not in words, (design, w)


def test_a_full_hopper_dredger_lies_deeper_than_an_empty_one():
    for n in (70, 92.1, 155, 225):
        full, empty = _lay("hopper_dredger", length=n), _lay("hopper_dredger", length=n, load="none")
        assert empty.draught + .05 * empty.depth < full.draught < .86 * full.depth and full.gm > .3, (n, empty.draught, full.draught, full.gm)


def test_the_pipe_reaches_the_ground_where_it_digs():
    for n in (92.1, 201):
        L = _lay("hopper_dredger", length=n, stands=[["suction_pipe", {"side": "starboard", "state": "dig"}]], load="none")
        p = _pieces(L, "suction_pipe")[0]
        low = min(float(q.V[:, 2].min()) for q in _made(p).parts) + p.at[2]
        assert low < -L.draught - 5 and p.at[1] < 0, (n, low)
