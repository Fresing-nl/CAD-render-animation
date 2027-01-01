"""Task 0860h, round 2: a generated place at work (blender/maker_area_use.py) – vehicles, people, the ship and the ground's marks are
ordinary things that go with the place; the vehicles' shapes are asked for ahead.

    ~/venv/bin/python -m pytest -q tests/test_maker_area_use.py
"""

SECS = 136      # until a run has recorded it (task 1022)

import pytest

bpy = pytest.importorskip("bpy")
from test_maker_area import MA, MT, OA, addon, area, fresh, pick  # noqa: E402,F401

SPLIT_FROM = "test_maker_area"

def test_a_busy_quay_and_nothing_of_it_left():
    """Vehicles, people, the ship and the marks are ordinary things of the project, and go with the place."""
    from fresing_render.blender import maker_area_use as U
    sc = fresh()
    objects = {o.name for o in bpy.data.objects}
    area(sc, "quay", 3, busy=100, ship=True)
    r = MA.record(sc)
    assert r["fixed"]["busy"] == 100 and MA.by_hand(sc) == []
    things = MA._things(sc)
    people = [o for o in things if o.get("fr_prop") == "PERSON"]
    cars = MA._driven_in(sc)
    assert len(people) >= 4 and len(cars) >= 4, (len(people), len(cars))
    assert any(o.get("fr_prop") == U.MARKS for o in things)
    shared = [o.data.name for o in things if o.type == "MESH"]
    assert len(set(shared)) < 0.75 * len(shared), "copies share their shape"
    assert sc.fresing.sea_foam is False, "calm water in the harbour"
    area(sc, "quay", 3, busy=0, ship=True)
    assert len(MA._driven_in(sc)) == 1 and not [o for o in MA._things(sc) if o.get("fr_prop") == "PERSON"], "only the ship"
    MT.remove(sc, put_back=True)
    assert not MA._things(sc) and not MA._driven_in(sc)
    left = [o for o in bpy.data.objects if o.name not in objects and o.name != "FR lamp eye" and
            (o.get(MA.MINE) or o.name.startswith("FR lamp") or "rope" in o.name.lower() or "boat" in " ".join(o.keys()))]
    assert not left, left[:20]
    assert not [me.name for me in bpy.data.meshes if me.name.startswith("FR yard") and not me.users]


def test_a_vehicle_moved_by_hand_is_asked_about():
    sc = fresh()
    area(sc, "yard", 5, busy=100)
    assert MA.would_lose(sc) == ("", "")
    MA._driven_in(sc)[0].location.x += 0.4
    assert MA.would_lose(sc)[0]


def test_the_shapes_asked_for_ahead_are_those_that_come():
    sc = fresh()
    pick("yard", "S", busy=100)
    OA.FORM["text"] = "7"
    ahead = OA.vehicles_of(sc, "generate")
    assert ahead and not MA.record(sc)
    OA.generate(sc)
    from fresing_render.blender import vehicle_ahead as VA
    assert not VA.ahead.missing(ahead, VA.folder())
    nxt = OA.vehicles_of(sc, "again")
    OA.again(sc)
    assert not VA.ahead.missing(nxt, VA.folder())
    assert OA.vehicles_of(sc, "back")
