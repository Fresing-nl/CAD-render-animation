"""Ready paints, colours of a body's own parts, the user's own logo or name (task 0894b): the page's buttons and the vehicle in the scene."""
import bpy
import pytest

from fresing_render.blender import ops_vehicles as O, vehicle_sets as T, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import page as PG

from test_vehicle_sets import scene, shapes  # noqa: F401  (fixtures)

ops = bpy.ops.fresing


def truck(body, axles):
    return V.change_said(V.new("truck", design="truck_site"), body=body, axles=axles, cab="day")[0]


def logos(root):
    return [o for o in B.lamps._family(root) if B.LOGO in o]


def test_a_ready_paint_sets_colours_and_choices_together(scene):  # noqa: F811
    O.PAGE["page"] = PG.Page(truck("mixer", "8x4"))
    O.ready()
    p, wm = O.page(), bpy.context.window_manager
    assert len(p.ready()) >= 6 and p.painted() == {"vessel": "Drum", "second": "Drum's second colour", "works": "Hopper and chute"}
    assert ops.veh_paint(ready="blue_white") == {"FINISHED"}
    assert p.sp["body_drum_look"] == "halves" and p.sp["paint"]["second"] == "RAL 5002" and p.is_ready() == "Blue cab, drum half white, half blue"
    wm.fr_v_vessel_ral = "1023"
    assert p.sp["paint"]["vessel"] == "RAL 1023" and not p.is_ready()
    ops.veh_paint(which="works", colour="RAL 6018")
    assert p.sp["paint"]["works"] == "RAL 6018"


@pytest.mark.parametrize("body, axles, places", [("mixer", "8x4", ("drum", "tank", "flaps")), ("refuse", "6x2", ("side", "cab", "flaps"))])
def test_a_typed_name_stands_where_it_was_asked(scene, body, axles, places):  # noqa: F811
    O.PAGE["page"] = PG.Page(truck(body, axles))
    O.ready()
    p, wm = O.page(), bpy.context.window_manager
    wm.fr_v_name = "Halmerick"
    for k in set(places) ^ set(p.logo_at()):
        assert k in p.places()
        ops.veh_paint(where=k)
    assert set(p.logo_at()) == set(places)
    root = T.put(scene, p.sp, 0, 0)
    assert len(logos(root)) >= 2 * len(places)
    ops.veh_paint(logo=O.NO_LOGO)
    assert not p.sp["paint"].get("kit")


def test_a_name_on_the_drum_turns_with_it(scene):  # noqa: F811
    sp = truck("mixer", "8x4")
    sp["paint"] = {**(sp.get("paint") or {}), "kit": "Halmerick", "logo_at": ["side"]}
    root = B.add(scene, sp, parts=True)
    drum = next(o for o in B.lamps._family(root) if o.get(B.PART) == "drum")
    assert [o.parent for o in logos(root)] == [drum, drum]


def test_a_name_on_the_sides_stands_on_the_container_not_on_the_door(scene):  # noqa: F811
    sp = truck("refuse", "6x2")
    sp["paint"] = {**(sp.get("paint") or {}), "kit": "Halmerick", "logo_at": ["side"]}
    root = B.add(scene, sp)
    got = [max(v.co.x for v in o.data.vertices) for o in logos(root)]
    assert len(got) == 2 and max(got) < -1.5
