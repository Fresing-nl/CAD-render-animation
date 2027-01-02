"""0932 – the choices that must survive Random, Change and Shuffle."""

SECS = 151      # until a run has recorded it (task 1022)
from types import SimpleNamespace

import bpy
import pytest

from test_vehicle_sets import B, O, PG, S, T, V, curtain, queue, scene, shapes  # noqa: F401
from fresing_render.blender import lamps, lock, ops_truck_page


def box(*places, length=3.8):
    return V.change(V.new("truck", design="truck_town"), body="box", body_length=length, body_places=list(places))


def test_short_van():
    p = PG.Page(PG.sample(V.design("van_medium")))
    p.lock("length")
    p.random(2)
    assert p.sp["length"] == "l1"


def test_long_box():
    door = ["door", {"wall": "left", "at": 4.8, "open": 60}]
    p = PG.Page(box(door, length=6.2))
    p.locks.update(("design", "body", "body_places"))
    p.random(1)
    assert p.sp["body_places"] == [door]


def test_one_fitting():
    door = ["door", {"wall": "left", "at": .5}]
    hatch = ["hatch", {"wall": "roof", "at": 1.8}]
    lamp = ["lamp", {"wall": "right", "at": .6}]
    p = PG.Page(box(door), ["a", "b"])
    assert p.choose("body_places.0.open", 60)
    b = box(hatch, lamp)
    assert p.for_vehicle(b)["body_places"] == b["body_places"]
    other = box(lamp, ["door", {"wall": "left", "at": 1.2}], hatch)
    assert p.for_vehicle(other)["body_places"] == [lamp, ["door", {"wall": "left", "at": 1.2, "open": 60}], hatch]


def test_paint_words():
    paint = dict(scheme="line", c1="RAL 9010", c2="RAL 5010", c3="RAL 3000", name="Sample")
    b = curtain(paint=paint)
    p = PG.Page(curtain(), ["a", "b"])
    p.colour("c1", "RAL 6018")
    assert p.for_vehicle(b)["paint"] == dict(paint, c1="RAL 6018")
    p.logo("Example")
    assert "name" not in p.for_vehicle(b)["paint"]
    assert p.back()
    p.name("Test")
    assert p.for_vehicle(b)["paint"] == dict(paint, c1="RAL 6018", name="Test")


def apply(each=False):
    lines = []
    op = SimpleNamespace(each=each, report=lambda level, line: lines.append(line))
    result = O.FRESING_OT_veh_page.execute(op, bpy.context)
    return result, lines[-1]


def test_lamps_and_count(scene):
    a, b = [T.put(scene, curtain(state=s), x, 0) for s, x in (("PARKED", 0), ("OFF", 30))]
    p = O.open_page([a, b])
    assert p.choose("state", "OFF")
    assert apply() == ({"FINISHED"}, "1 vehicle changed")
    assert lamps.state_of(a) == lamps.state_of(b) == "OFF"


@pytest.mark.parametrize("event", ["rename", "locked", "deleted"])
def test_wait(scene, monkeypatch, event):
    a, b = [T.put(scene, PG.sample(V.design(d)), x, 0) for d, x in (("semi_box_long", 0), ("semi_reefer_long", 30))]
    held, lines = [], []
    op = SimpleNamespace(report=lambda level, line: lines.append(line))
    monkeypatch.setattr(O.vehicle_ahead, "when_ready", lambda op, ctx, specs, do, what: held.append(do))
    O._changed(op, bpy.context, [(a, curtain())], [])
    old = a.name
    if event == "deleted":
        B.remove(scene, a)
    else:
        a.name = "Changed name"
    b.name = old
    try:
        lock.ON[0] = event == "locked"
        result = held[0](op, bpy.context)
    finally:
        lock.ON[0] = False
    assert B.spec(b)["design"] == "semi_reefer_long"
    if event == "rename":
        assert B.spec(a)["design"] == "semi_curtain_long"
    else:
        assert result == {"CANCELLED"} and len(lines) == 1
        if event == "locked":
            assert B.spec(a)["design"] == "semi_box_long"


def test_only_mine(scene, monkeypatch):
    roots = [T.put(scene, curtain(), x, 0) for x in (0, 30)]
    p = O.open_page(roots)
    p.mine = "ONLY"
    monkeypatch.setattr(ops_truck_page, "specs", lambda: [V.change(V.new("truck", design="truck_site"), body="mixer", axles="8x4", cab="day")])
    monkeypatch.setattr(O, "_new_seed", iter([1, 2]).__next__)
    result, line = apply(each=True)
    assert result == {"CANCELLED"} and "save" in line.lower()
    assert all(B.spec(r)["design"] == "semi_curtain_long" for r in roots)


def test_copy_and_scale(scene):
    sid, _, _ = queue(scene)
    _, _, c = sorted(T.members(scene, sid), key=lambda r: T.by(r)[1])
    copy = c.copy()
    scene.collection.objects.link(copy)
    copy.location.y += 7
    uid = c.session_uid
    _, n, _ = T.shuffle(scene, sid)
    assert copy.location.y == pytest.approx(7)
    assert n == len(T.members(scene, sid)) == 3
    assert T.by(copy)[0] == "" and uid not in {r.session_uid for r in T.members(scene, sid)}
    b = T.members(scene, sid)[1]
    b.scale *= 2
    assert T.by_hand(b)
    T.shuffle(scene, sid)
    assert b.scale.x == 2 and b in T.members(scene, sid)


def test_no_draw_fits(monkeypatch):
    sp = PG.sample(V.design("van_medium"))
    large = PG.sample(V.design("van_large"))
    monkeypatch.setattr(S, "random_spec", lambda seed, hold: large)
    p = PG.Page(sp)
    p.lock("length")
    p.random(2)
    assert p.sp == sp and not p.past and "Length" in p.said[0]
    assert PG.another_of([large], sp, 2, p.locks) is None
    assert PG.another_of([large, sp], sp, 2, p.locks)["length"] == "l1"


def test_hatch_lamp_and_new_door():
    hatch = ["hatch", {"wall": "roof", "at": 1.8}]
    lamp = ["lamp", {"wall": "right", "at": .6}]
    door = ["door", {"wall": "right", "at": 1.4}]
    p = PG.Page(box(hatch, lamp), ["a", "b"])
    assert p.choose("body_places.0.open", 50)
    assert p.choose("body_places.1.at", .8)
    changed = p.for_vehicle(box(lamp, door, hatch))["body_places"]
    assert changed == [["lamp", {"wall": "right", "at": .8}], door, ["hatch", {"wall": "roof", "at": 1.8, "open": 50}]]
    assert p.take("body_places", 1)
    assert p.for_vehicle(box(lamp, door, hatch))["body_places"] == changed[1:]

    p = PG.Page(box(), ["a", "b"])
    assert p.add("body_places", "door")
    assert p.choose("body_places.0.open", 60)
    old = box(door)
    got = PG.entries(p.for_vehicle(old), "body_places")
    assert len(got) == 2 and not got[0][1].get("open") and got[1][1]["open"] == 60
