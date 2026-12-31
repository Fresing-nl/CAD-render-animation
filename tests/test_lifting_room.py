"""1023i – the lifting plan must see the crane under its own hook."""

import csv
import math
from pathlib import Path
import sys

import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, str(Path(__file__).parent))
import test_lifting_rigging as T  # noqa: E402

from fresing_render.blender import lifting as L, lifting_path as LP  # noqa: E402
from fresing_render.core import lifting  # noqa: E402

registered = T.registered


def test_from_the_panel_and_back_to_the_first_hit():
    sc = T._new(None)
    c = T._crane(sc)
    L.set_values(sc, c, {"Luff": 61.5, "Hoist": 11000, "Outriggers": 0, "Jacks": 0})
    L._update()
    before = L.values(sc, c)
    row = next(r for r in LP.live_rows(sc, force=True) if r.id == "ROOM")
    assert row.status == lifting.RED and row.measure > 0 and "mm" in row.words
    assert "block" in row.words and ("CHASSIS" in row.words or "OUTRIGGER" in row.words)
    assert L.values(sc, c) == before

    a = sc.fresing.animations.add()
    a.name = "Lower and lift clear again"
    for i, (start, end) in enumerate(((6, 11), (11, 6))):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.use_from = "JOINT", L.prefix(c) + "Hoist", 2 * i, 2, False
        b.from_dist, b.to_dist = start, end
    LP.use_animation(sc, a.name)
    out = LP.check(sc)
    row = next(r for r in out["rows"] if r["id"] == "ROOM")
    assert out["frames"][0] < row["t"] < sum(out["frames"]) / 2
    assert "frame" in row["words"] and row["status"] == lifting.RED
    assert LP.go_to(sc, "ROOM") == pytest.approx(row["t"])
    assert any(r.id == "ROOM" for r in LP.live_rows(sc, force=True))


def _obstructions():
    path = Path(__file__).parents[1] / "tasks" / "1023" / "d" / "obstructed.csv"
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("name", sorted({r["Class"] for r in _obstructions()} | {"CC-100", "CC-300", "CC-750", "CC-1600"}))
def test_steel_witnesses_and_parked_cranes(name):
    from fresing_render.blender import lifting_room
    sc = T._new(None)
    c = T._crane(sc, name)
    room = lifting_room.Room(sc, c, None)
    assert room.at(room.now) is None
    assert room.at({}) is None
    assert len(room.ends) == lifting_room.rope.falls_of(room.rig.data)
    rows = _obstructions()
    assert len(rows) == 141
    for row in rows:
        if row["Class"] != name:
            continue
        values = {k: float(row[k]) for k in room.now if k in row}
        hit = room.at(values)
        assert hit and hit.status == lifting.RED and hit.measure > 0, (name, values)
        if name == "KB-20" and values["Hoist"] in (267.495646, 1736.322326):
            assert "rope" in hit.words and "LOAD BED FLOOR" in hit.words, hit
