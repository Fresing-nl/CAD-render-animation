"""1018q. Mixed building and growth edits use the same source, including after a file round trip."""
import json

import pytest

from fresing_render.core import building as B
from fresing_render.core import building_gen as G
from fresing_render.core import building_grow as H
from fresing_render.core import building_shape as S


def saved(b):
    return B.from_data(json.loads(json.dumps(B.to_data(b), sort_keys=True)))


def row(number=217):
    return G.make("row", number, "nl_thirties")


def item(b, key):
    return next(i for i in H.items(b) if i["id"] == key)


def test_changes_before_and_after_growth_survive_both_again_buttons():
    house = H.grow(saved(G.change(row(), "name", "The Limes")), fixed={"aerial": None})
    for path, value in [("plot/fence", "none"), ("things/main", "solar")]:
        house = H.change(saved(G.change(house, path, value)), "bell", None)
    for again in (G.again, H.again):
        new = H.grow(saved(again(house)))
        assert B.number_of(new) == 218 and new.name == "The Limes"
        assert new.plot["fence"] == "none"
        assert [t.what for t in H.things(new) if t.slot == "main"] == ["solar"]
        assert new.more["growth"]["options"]["fixed"] == {"bell": None, "aerial": None}
        assert not H.check(new)
    assert B.number_of(house) == 217


def test_a_lost_storey_and_removed_room_keep_their_edits():
    path = "main/0/2/0"
    b = G.change(G.change(row(), "storeys", 3), path, "W")
    b = G.change(H.grow(b), "storeys", 2)
    assert H.change(saved(b), "bell", None).dropped == {path: "W"}
    assert G.change(b, "storeys", 3).edits[path] == "W"

    b = H.change(row(2), "closed_porch", {})
    wall = "grow_closed_porch/looks/wall"
    b = G.change(b, wall, "brick yellow")
    gone = H.change(saved(b), "closed_porch", None)
    assert gone.dropped == {wall: "brick yellow"}
    assert any("closed porch" in s for s in G.said(gone))
    restored = H.change(saved(G.again(gone, 2)), "closed_porch", {})
    assert B.part(restored, "grow_closed_porch").looks["wall"] == "brick yellow"
    assert restored.edits == {wall: "brick yellow"} and not restored.dropped
    assert not H.check(restored)


@pytest.mark.parametrize("operation", [G.again, H.again, H.grow, lambda b: H.change(b, "bell", None),
                                       lambda b: G.change(b, "name", "New"), lambda b: G.beside(b, [])])
@pytest.mark.parametrize("fault", ["number", "unrecorded", "bad base"])
def test_stale_source_never_replaces_work(operation, fault):
    b = saved(H.grow(row()))
    if fault == "number":
        b.more["growth"]["base"] = B.to_data(row(216))
    elif fault == "unrecorded":
        b.name = "Keep this"
    else:
        b.more["growth"]["base"] = {}
    before = json.dumps(B.to_data(b))
    with pytest.raises(B.BuildingError, match="does not match"):
        operation(b)
    assert json.dumps(B.to_data(b)) == before
    assert "growth" in {f.code for f in H.check(b)}


def test_site_and_growth_wishes_survive_a_building_change():
    road = S.rect(-2, 10, 10, 10.001)
    b = H.grow(row(), country="DE", until=2040, streets=[road], forbid=["solar"],
               fixed={"rear_extension": {"year": 2000}, "bell": None})
    b = G.change(saved(b), "year", 2050)
    opts = b.more["growth"]["options"]
    assert opts["until"] == 2050 and opts["country"] == "DE" and opts["forbid"] == ["solar"]
    assert opts["streets"] == [road]
    assert any("rear extension" in s for s in b.left_out)
    b = H.grow(G.change(b, "year", 1930), streets=[])
    assert item(b, "rear_extension")["year"] == 2000
    assert "bell" not in {i["id"] for i in H.items(b)}


def test_old_porch_and_glass_data_can_be_edited():
    for source, key in [(row(2), "closed_porch"), (G.make("detached", 0, "nl_thirties"), "conservatory")]:
        b = H.change(source, key, {})
        # 1018i recorded the old slots only and used an unrecognised glass name.
        for addition in b.more["growth"]["items"]:
            if addition["id"] == key:
                addition["slot"] = ""
                addition["detail"].pop("front_door", None)
        if key == "conservatory":
            B.part(b, "grow_conservatory").looks["roof"] = "glass clear"
        old = saved(b)
        assert not H.check(old)
        new = H.change(old, "bell", None)
        if key == "conservatory":
            assert B.part(new, "grow_conservatory").looks["roof"] == "glass glass_home"
        else:
            porch = item(new, key)
            assert porch["slot"] == "grow_closed_porch/0/0/0"
            part = B.part(new, porch["part"])
            door = B.openings(new, part, 0)[0]
            assert door.kind == "door" and door.storey == 0
            for point, u in zip(porch["detail"]["front_door"], (door.u0, door.u1), strict=True):
                assert point == pytest.approx([part.outline[0][0] + u, part.outline[0][1]])


def test_changed_slot_parks_its_thing_and_retries_it_when_restored():
    slot = "main/0/1/1"
    path = "things/" + slot
    b = G.change(H.grow(row()), path, "awning")
    blank = G.change(b, slot, "-")
    assert slot not in blank.things and blank.dropped[path] == "awning"
    assert not any(t.slot == slot for t in H.things(blank))
    back = G.change(saved(H.change(blank, "bell", None)), slot, "W")
    assert back.things[slot] == "awning" and path in back.edits and path not in back.dropped
    assert H.check(back) == []


def test_a_porch_uses_the_edited_width_even_when_turned():
    b = G.make("row", 2, "nl_thirties", outline=[(0, 0), (0, -6), (10, -6), (10, 0)], fronts=[0])
    b = G.change(b, "plot/front", 3)
    b = H.change(b, "closed_porch", {})
    part = B.part(b, "grow_closed_porch")
    door = B.openings(b, part, 0)[0]
    b = G.change(b, f"openings/{door.letter}/w", 1.1)
    b = H.grow(saved(b))
    entry = item(b, "closed_porch")["detail"]["front_door"]
    assert S.length(entry) == pytest.approx(1.1)
    assert all(pt[0] == pytest.approx(-1.95) for pt in entry)
    assert not H.check(b)


@pytest.mark.parametrize("number,field,key", [(0, "chimneys", "chimney"), (1, "dormers", "box_dormer")])
def test_an_explicit_roof_list_also_excludes_automatic_additions(number, field, key):
    path = "main/roof/" + field
    b = G.change(H.grow(row(number)), path, [])
    assert not getattr(b.parts[0].roof, field)
    b = H.change(saved(b), key, {})
    assert b.edits[path] == [] and not getattr(b.parts[0].roof, field)
    assert any(key.replace("_", " ") in reason for reason in b.left_out)
    assert not H.check(b)


def test_a_neighbour_beyond_the_windows_can_still_block_a_requested_extension():
    b = H.change(row(), "rear_extension", {"d": 2.8})
    assert B.part(b, "grow_rear_extension")
    beyond = S.rect(-2, 11.4, 10, 12.5)
    tight = G.beside(b, [beyond])
    assert not B.part(tight, "grow_rear_extension")
    assert any("rear extension" in s for s in tight.left_out)
    assert not H.check(tight)
    assert B.part(G.beside(saved(tight), []), "grow_rear_extension")
