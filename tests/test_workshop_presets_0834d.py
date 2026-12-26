"""Task 0834d (review 0829b, findings 4, 5 and 15): a saved workshop that is moved or added keeps its yards, aprons and
buildings; a wall two halls share keeps every door at its place and on its side; a damaged ``.frsurr`` is refused in one
sentence and nothing of it comes in. The last test needs Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_workshop_presets_0834d.py
"""

from __future__ import annotations

import json
import math
import os
import random
import zipfile

import numpy as np
import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_presets as P
from fresing_render.core import workshop_site as S


def _hall(x0=-10.0, w=20.0, d=12.0, level=0.0, name="Hall", eaves=6.0):
    ws = P.placed(W.rectangle(w, d, eaves=eaves, doors=False, name=name), to=(x0, -d / 2), about=(0.0, 0.0))
    for r in ws.rooms:
        r.level = level
    return ws


def _with_yard(x0=10.5, x1=20.0, plane=(0.4, 0.02, -0.01)):
    """A hall with a roller door to the right, its yard there, and an office across the yard."""
    ws = _hall()
    ws.add_opening("wBC", 6.0, "roller", width=4.0)
    S.add_yard(ws, [(x0, -6), (x1, -6), (x1, 6), (x0, 6)], "asphalt", plane)
    return ws


def _z(y, p):
    c, gx, gy = y["plane"]
    return c + gx * p[0] + gy * p[1]


# ------------------------------------------------------------------------------------------------------- the yards

@pytest.mark.parametrize("turn", (0.0, 37.0, 90.0, 180.0, 270.0))
def test_a_moved_workshop_takes_its_yard_aprons_and_buildings_along(turn):
    ws, _ = P.merge(_with_yard(), _hall(24.0, 6.0, 5.0, name="Office"), tag="b")
    before = json.dumps(W.to_data(ws), sort_keys=True)
    to, about = (50.0, -7.0), P.main_room_middle(ws)
    out = P.placed(ws, to=to, turn=turn)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def move(p):
        dx, dy = p[0] - about[0], p[1] - about[1]
        return (to[0] + c * dx - s * dy, to[1] + s * dx + c * dy)
    y, was = out.yards[0], ws.yards[0]
    for p, q in zip(y["points"], was["points"]):
        assert p == pytest.approx(move(q)) and _z(y, p) == pytest.approx(_z(was, q))
    assert _z(y, move((14.0, 1.0))) == pytest.approx(_z(was, (14.0, 1.0)))
    assert len(S.buildings(out)) == len(S.buildings(ws)) == 2
    for one, two in zip(S.buildings(ws), S.buildings(out)):
        assert [p for ap in S.aprons(two) for p in ap.corners()] == \
            [pytest.approx(move(p)) for ap in S.aprons(one) for p in ap.corners()]
        assert np.allclose([move(p) for p in one.polys[0]], two.polys[0])
    assert json.dumps(W.to_data(ws), sort_keys=True) == before             # the original stays


def test_an_added_workshop_brings_its_yards_and_stands_on_none():
    a = _with_yard()
    add = _with_yard()
    there = P.placed(add, to=P.beside(a, add), about=(0.0, 0.0))
    both, _ = P.merge(a, there, tag="b")
    assert [y["id"] for y in both.yards] == ["y1", "y2"] and len(both.rooms) == 2
    assert both.yards[0] == a.yards[0] and both.yards[1]["points"] == there.yards[0]["points"]
    assert not W.check(both)
    assert P.bounds(there)[0] == pytest.approx(20.0 + P.GAP)                # right of the yard, not on it
    assert {"yard y1", "yard y2"} <= set(W.parts(both, detail="simple"))
    left = _hall()                                                         # its yard reaches to its left
    S.add_yard(left, [(-20, -6), (-10.5, -6), (-10.5, 6), (-20, 6)])
    there = P.placed(left, to=P.beside(_hall(), left), about=(0.0, 0.0))
    assert min(p[0] for p in there.yards[0]["points"]) == pytest.approx(10.0 + P.GAP)
    right = _with_yard()                                                   # a yard on the far side: still wall to wall
    assert P.beside(_hall(), right) == pytest.approx((20.0, 0.0))


def test_halls_on_two_levels_share_no_wall():
    assert P.beside(_hall(), _hall(level=0.0))[0] == pytest.approx(20.0)
    assert P.beside(_hall(), _hall(level=2.5))[0] == pytest.approx(20.0 + P.GAP)


# -------------------------------------------------------------------------------------------- doors in a shared wall

def _doors(ws):
    """{id: (kind, place, side its leaf is on)} of every opening, in the hall's own metres."""
    T = W._Topo(ws)
    out = {}
    for o in ws.openings:
        sp = W.opening_spec(ws, o.id, T)
        out[o.id] = (o.kind, o.more.get("hand"), o.more.get("swing"), *(round(v, 6) + 0.0
                                                                       for v in sp["centre"] + sp["inner"]))
    return out


def _mirrored(ws):
    out = P._copy(ws)
    out.nodes = {k: (-x, y) for k, (x, y) in out.nodes.items()}
    for c in out.columns:
        c.x = -c.x
    out.sync_rooms()
    return out


SIDES = {"right": (24.0, 0.0), "left": (-24.0, 0.0), "back": (0.0, 24.0), "front": (0.0, -24.0)}


@pytest.mark.parametrize("bid", [b.id for b in P.BUILTIN])
def test_every_door_of_two_halls_keeps_its_place_and_side_in_a_shared_wall(bid):
    seen = 0
    for there_eaves, eaves in ((9.0, 9.0), (9.0, 12.0), (12.0, 9.0)):
        first = P.builtin("ASSEMBLY", size=(24, 24, there_eaves))
        for flip in (False, True):
            hall = P.builtin(bid, size=(24, 24, eaves))
            for i, o in enumerate(o for o in hall.openings if o.kind != "window"):
                o.more.update(hand=("left", "right")[(i + flip) % 2], swing=75.0 + i)
                o.flip = flip
            for mirrored in (False, True):
                base = _mirrored(hall) if mirrored else hall
                for turn in (0.0, 90.0, 180.0, 270.0):
                    turned = P.placed(base, turn=turn, about=(0.0, 0.0))
                    for side, to in SIDES.items():
                        there = P.placed(turned, to=to, about=(0.0, 0.0))
                        both, _ = P.merge(first, there, tag="b")
                        assert len(both.walls) == 7 and len(both.rooms) == 2, side
                        got = list(_doors(both).values())
                        want = list(_doors(first).values()) + list(_doors(there).values())
                        assert got == want, (bid, side, turn, mirrored, flip, eaves)
                        seen += 1
    assert seen == 3 * 2 * 2 * 4 * 4


def test_a_corner_a_few_centimetres_off_does_not_move_the_door():
    a, b = _hall(), _hall()
    b.add_opening("wDA", 3.0, "door")
    there = P.placed(b, to=(20.0, 0.03), about=(0.0, 0.0))
    want = next(iter(_doors(there).values()))
    got = next(iter(_doors(P.merge(a, there, tag="b")[0]).values()))
    assert got[4] == pytest.approx(want[4], abs=1e-6)


# ------------------------------------------------------------------------------------------------- damaged files

def _file(tmp_path):
    ws = _with_yard()
    lines = np.arange(400, dtype=np.float32).reshape(-1, 4)
    return ws, P.write(str(tmp_path / "Hall 3"), ws, plan={"file": "plan.png", "kind": "PDF"},
                       plan_bytes=bytes(range(256)) * 4, plan_lines=lines)


def test_1500_copies_with_one_bit_changed_are_read_whole_or_refused_in_words(tmp_path):
    ws, path = _file(tmp_path)
    want = W.to_data(ws)
    raw = open(path, "rb").read()
    bad = str(tmp_path / "bad.frsurr")
    rnd, refused = random.Random(834), 0
    for _ in range(1500):
        data = bytearray(raw)
        data[rnd.randrange(len(data))] ^= 1 << rnd.randrange(8)
        with open(bad, "wb") as fh:
            fh.write(data)
        P.picture_bytes(bad)                                               # never raises
        for with_plan in (False, True):
            try:
                got = P.read(bad, with_plan=with_plan)
            except P.PresetError as exc:
                refused += 1
                text = str(exc)
                assert (text.startswith("'bad.frsurr'") or "is larger than" in text) and "\n" not in text, text
            else:
                assert W.to_data(got.workshop) == want
                if with_plan:
                    assert got.plan_bytes == bytes(range(256)) * 4
    assert refused > 300


def test_a_cut_file_a_missing_plan_and_lines_that_ask_for_too_much(tmp_path):
    ws, path = _file(tmp_path)
    raw = open(path, "rb").read()
    bad = str(tmp_path / "bad.frsurr")
    for n in range(0, len(raw), 97):
        with open(bad, "wb") as fh:
            fh.write(raw[:n])
        with pytest.raises(P.PresetError):
            P.read(bad)

    def put(skip=(), extra=None):
        with zipfile.ZipFile(path) as zf, zipfile.ZipFile(bad, "w") as out:
            for n in zf.namelist():
                if n not in skip:
                    out.writestr(n, zf.read(n))
            for k, v in (extra or {}).items():
                out.writestr(k, v)
    put(skip=("plan.png",))
    with pytest.raises(P.PresetError, match="is damaged: it cannot be read whole"):
        P.read(bad)
    import io
    head = io.BytesIO()
    np.lib.format.write_array_header_1_0(head, {"descr": "<f4", "fortran_order": False, "shape": (10 ** 12, 4)})
    put(skip=(P.PLAN_LINES,), extra={P.PLAN_LINES: head.getvalue()})
    got = P.read(bad)
    assert got.plan_lines is None and got.plan_bytes                       # still a plan, without snapping lines


# ------------------------------------------------------------------------------------------------------ in Blender

def test_in_the_app(tmp_path, monkeypatch):
    bpy = pytest.importorskip("bpy")
    import fresing_render
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    try:
        from fresing_render.blender import maker_presets as MP, maker_workshop as MW, ops_maker_presets as OMP
        bpy.ops.wm.read_homefile(use_empty=True)
        MW.forget()
        sc = bpy.context.scene
        path = P.write(str(tmp_path / "Hall 3"), _with_yard())
        e = MP.Entry(path, "Hall 3", "mine", "Mine", path=path)
        monkeypatch.setattr(MP, "models_middle", lambda scene: (50.0, 3.0))
        MP.use(sc, MP.load(e, sc), how="replace", where="model")

        def box(part):
            ob = next(o for o in MW.collection(sc).objects if o.get("fr_ws_part") == part)
            return [ob.matrix_world @ v.co for v in ob.data.vertices]
        xs = [v.x for v in box("yard y1")]
        assert (min(xs), max(xs)) == pytest.approx((60.5, 70.0), abs=1e-3)
        MP.use(sc, MP.load(e, sc), how="add", where="beside")
        assert len(MW.get(sc).yards) == 2 and min(v.x for v in box("yard y2")) == pytest.approx(92.5, abs=1e-3)
        text = MW.state(sc).workshop
        raw = bytearray(open(path, "rb").read())
        raw[zipfile.ZipFile(path).getinfo(P.JSON_NAME).header_offset + 120] ^= 1
        with open(path, "wb") as fh:
            fh.write(raw)
        OMP.forget()
        monkeypatch.setattr(OMP, "entry_of", lambda key: e)
        assert "is damaged" in OMP.about(e)["error"]
        with pytest.raises(RuntimeError, match="is damaged: it cannot be read whole"):
            bpy.ops.fresing.ws_preset_use(key=path)
        assert MW.state(sc).workshop == text                               # nothing of it came in
    finally:
        OMP.forget()
        if mine:
            bpy.ops.wm.read_homefile(use_empty=True)
            fresing_render.unregister()
