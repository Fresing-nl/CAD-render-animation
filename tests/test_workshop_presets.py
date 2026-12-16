"""Prep P0625 (prototype): saved workshops and the four built-in halls without Blender – the file, refusals in words,
placing, adding one workshop to another, the picture from above.

    ~/venv/bin/python -m pytest -q tests/test_workshop_presets.py
"""

from __future__ import annotations

import json
import zipfile

import numpy as np
import pytest

from fresing_render.core import surroundings as S
from fresing_render.core import workshop as W
from fresing_render.core import workshop_presets as P


@pytest.mark.parametrize("bid", [b.id for b in P.BUILTIN])
def test_the_four_halls_are_workshops_without_problems(bid):
    ws = P.builtin(bid, model=(6.0, 4.0, 3.5))
    assert not [p for p in W.check(ws) if p.stops]
    hx, hy, hh = S.hall_size(bid, 6.0, 4.0, 3.5)
    sm = P.summary(ws)
    assert abs(sm["width"] - 2 * hx) < 1e-6 and abs(sm["depth"] - 2 * hy) < 1e-6 and abs(sm["eaves"] - hh) < 1e-6
    assert any(o.kind == "roller" for o in ws.openings)
    assert ws.rooms[0].floor == P.BY_ID[bid].floor
    x0, y0, x1, y1 = P.bounds(ws)
    assert abs(x0 + x1) < 1e-6 and abs(y0 + y1) < 1e-6        # the machine's place is the middle, as today's hall
    W.parts(ws, detail="full")                                # it builds


def test_save_and_read_back(tmp_path):
    ws = W.example()
    ws.more["generated"] = {"kind": "fabrication hall", "seed": 17, "edited": True}   # 0635's block rides along
    plan = {"file": "plan.dxf", "kind": "DXF", "unit_m": 1.0, "layers": {"A-WALL": True}}
    path = P.write(str(tmp_path / "Our hall"), ws, "simple", plan=plan, plan_bytes=b"0\nSECTION\n", app="0.2.999")
    assert path.endswith(P.EXT)
    got = P.read(path)
    assert W.to_data(got.workshop) == W.to_data(ws)
    assert got.detail == "simple" and got.plan["unit_m"] == 1.0 and got.plan_bytes == b"0\nSECTION\n"
    assert got.picture[:8] == b"\x89PNG\r\n\x1a\n"
    assert "generated: fabrication hall · seed 17 (changed by hand)" in P.line(P.summary(got.workshop))
    assert P.read(path, with_plan=False).plan_bytes == b""


def _zip(tmp_path, data, name="x.frsurr", extra=None):
    p = tmp_path / name
    with zipfile.ZipFile(p, "w") as zf:
        if data is not None:
            zf.writestr(P.JSON_NAME, data if isinstance(data, str) else json.dumps(data))
        for k, v in (extra or {}).items():
            zf.writestr(k, v)
    return str(p)


@pytest.mark.parametrize("data, words", [
    (None, "holds no"),
    ("{not json", "cannot be read"),
    ([], "cannot be read"),
    ({"kind": "workshop"}, "no format number"),
    ({"format": 9, "kind": "workshop", "app": "0.3.1"}, "newer Fresing Render (0.3.1)"),
    ({"format": 1, "kind": "outdoor"}, "does not know ('outdoor')"),
    ({"format": 1, "kind": "workshop", "workshop": {"format": 1, "walls": [{"id": "w", "a": "X", "b": "Y"}]}}, "'x.frsurr'"),
])
def test_what_is_not_a_saved_workshop_is_refused_in_words(tmp_path, data, words):
    with pytest.raises(P.PresetError) as e:
        P.read(_zip(tmp_path, data))
    assert words in str(e.value)


def test_not_a_zip_and_a_plan_with_a_path_in_its_name(tmp_path):
    bad = tmp_path / "bad.frsurr"
    bad.write_bytes(b"PK\x03\x04 broken")
    with pytest.raises(P.PresetError, match="cannot be opened"):
        P.read(str(bad))
    ok = {"format": 1, "kind": "workshop", "workshop": W.to_data(W.rectangle(10, 8)),
          "plan": {"file": "../evil.dxf"}}
    got = P.read(_zip(tmp_path, ok, extra={"../evil.dxf": "x"}))
    assert got.plan is None and got.plan_bytes == b""        # left out; the caller says so


def test_placed_moves_and_turns_a_copy():
    ws = W.example()
    mid = P.main_room_middle(ws)
    out = P.placed(ws, to=(100.0, 50.0), turn=90.0)
    assert ws.nodes == W.example().nodes                     # the original stays
    got = P.main_room_middle(out)
    assert abs(got[0] - 100.0) < 1e-6 and abs(got[1] - 50.0) < 1e-6
    assert abs(P.summary(out)["width"] - P.summary(ws)["depth"]) < 1e-6
    assert len(W.layout(out)) == len(W.layout(ws)) and mid != got


def test_merge_renames_and_keeps_both():
    a = W.rectangle(20, 10)
    b = P.placed(W.rectangle(12, 8), to=(40.0, 0.0))
    out, ren = P.merge(a, b, tag="b")
    assert len(out.walls) == 8 and len(W.layout(out)) == 2
    ids = [w.id for w in out.walls]
    assert len(ids) == len(set(ids)) and ren["wAB"] != "wAB"
    assert not [p for p in W.check(out) if p.stops]
    # laid over each other: the check names where they meet (the user sees it), nothing raises
    over, _ = P.merge(a, W.rectangle(20, 10))
    assert len(over.walls) == 4 and len(W.layout(over)) == 1            # the same hall twice is one hall
    # a second hall that shares one wall: two rooms, the shared wall once
    side, _ = P.merge(a, P.placed(W.rectangle(12, 10), to=(26.0, 5.0), about=(6.0, 5.0)))
    assert len(side.walls) == 7 and len(W.layout(side)) == 2
    # one that runs through the first: the check says where (nothing raises)
    cross, _ = P.merge(a, P.placed(W.rectangle(12, 4), to=(20.0, 5.0), about=(6.0, 2.0)))
    assert any(p.code == "crossing" for p in W.check(cross))


def test_the_picture_from_above():
    img = P.top_picture(W.example(), px=128)
    assert img.shape == (128, 128, 4)
    walls = np.all(np.isclose(img[..., :3], (0.18, 0.20, 0.22)), axis=-1).sum()
    doors = np.all(np.isclose(img[..., :3], (0.93, 0.55, 0.15)), axis=-1).sum()
    assert walls > 300 and doors > 10


# ---------------------------------------------------------------------------------------------- task 0625a: check F1

def _two_on_one_spot(offset=0.0):
    """Two rectangles laid on one spot, the second with its own corners (renamed), moved by ``offset`` metres."""
    a = W.rectangle(10, 8, 4.0, "flat", doors=False)
    b = W.rectangle(10, 8, 4.0, "flat", doors=False)
    for k, (x, y) in list(b.nodes.items()):
        a.nodes["Z" + k] = (x + offset, y)
    for w in b.walls:
        a.walls.append(W.Wall("z" + w.id, "Z" + w.a, "Z" + w.b, w.thickness))
    a.sync_rooms()
    return a


def test_two_corners_at_one_place_are_named():
    """Prep P0625 F1: two workshops on one spot gave no problem at all (``double_wall`` compares corner ids)."""
    got = [p for p in W.check(_two_on_one_spot()) if p.code == "same_corner"]
    assert len(got) == 4                                     # each of the four corners once, never twice
    assert all(p.stops for p in got)
    assert got[0].sentence() == ("Two corners at one place: A and ZA lie at the same place, so walls are drawn twice "
                                 "there. Remove one of the rooms, or drag one corner onto the other.")
    near = [p for p in W.check(_two_on_one_spot(0.004)) if p.code == "same_corner"]
    assert len(near) == 4 and near[0].values["gap"][1] == "size"
    assert abs(near[0].values["gap"][0] - 0.004) < 1e-9 and "lie 0.00 m apart" in near[0].sentence()


def test_corners_further_apart_and_ordinary_workshops_are_not_named():
    assert [p for p in W.check(_two_on_one_spot(0.02)) if p.code == "same_corner"] == []
    assert [p for p in W.check(W.rectangle(10, 8, 4.0, "flat")) if p.code == "same_corner"] == []
    for b in P.BUILTIN:
        assert [p for p in W.check(P.builtin(b.id)) if p.code == "same_corner"] == []


def test_merge_joins_corners_so_check_stays_quiet():
    a = W.rectangle(10, 8, 4.0, "flat", doors=False)
    got, _ = P.merge(a, W.rectangle(10, 8, 4.0, "flat", doors=False), tag="b")
    assert [p for p in W.check(got) if p.code == "same_corner"] == []
