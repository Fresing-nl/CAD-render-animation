"""1018i. The drawing contract, house history and the space it may use."""
import json

import pytest

from fresing_render.core import building as B
from fresing_render.core import building_check as C
from fresing_render.core import building_gen as G
from fresing_render.core import building_grow as H
from fresing_render.core import building_shape as S


def house(n=217, **fixed):
    return G.make("row", n, "nl_thirties", fixed={"year": 1930, **fixed})


def saved(b):
    return B.from_data(json.loads(json.dumps(B.to_data(b))))


def by_name(b):
    return {i["id"]: i for i in H.items(b)}


def test_extension():
    b = house()
    original = B.to_data(b)
    grown = H.grow(b, fixed={"rear_extension": {"year": 1985, "storeys": 1}})
    item = by_name(grown)["rear_extension"]
    p = B.part(grown, item["part"])
    assert item["year"] == 1985 and p.looks["wall"] != b.looks["wall"]
    assert p.roof.low == 0 and p.roof.type == "mono" and p.roof.pitch > 0
    assert B.to_data(b) == original and len(b.parts) == 1
    assert not C.check(grown) and not H.check(saved(grown))
    removed = H.change(saved(grown), "rear_extension", None)
    assert "rear_extension" not in by_name(H.again(removed))
    assert "rear_extension" not in by_name(H.grow(removed))


def test_one_choice_per_house_even_if_the_base_design_has_an_annex():
    b = house(0)
    assert B.part(b, "annex")
    assert len(H.change(b, "rear_extension", None).parts) == 1
    assert B.part(H.change(b, "rear_extension", {}), "grow_rear_extension")
    for style in ("nl_thirties", "it_old_town"):
        rows = [by_name(H.grow(G.make("row", n, style))) for n in range(250)]
        assert 65 <= sum("rear_extension" in row for row in rows) <= 102
        assert sum("closed_porch" in row for row in rows) <= 12


def test_too_little_space_and_edited_opening():
    b = house()
    barrier = S.rect(-2, 10, 10, 10.001)
    for site in ({"streets": [barrier]}, {"neighbours": [(barrier, 8)]}):
        tight = H.grow(b, fixed={"rear_extension": {}}, **site)
        assert "rear_extension" not in by_name(tight) and tight.left_out
        assert not H.check(saved(tight))
    edited = G.change(b, "main/2/0/1", "W")
    assert "rear_extension" not in by_name(H.change(edited, "rear_extension", {}))
    with pytest.raises(B.BuildingError):
        H.change(b, "rear_extension", {"d": float("nan")})


def example(key):
    r = H.rules()[key]
    kind = "office" if key in ("lift_housing", "air_handler") else "detached"
    style = "nl_thirties" if key in ("closed_porch", "stair_tower", "garage", "carport") else "gb_thirties"
    for n in range(10, 30):
        b = G.make(kind, n, style, fixed={"roof": "flat" if r.mount in ("flat", "edge") else "gable",
                                         "plan": "rect", "w": 12, "d": 12, "pitch": 45})
        grown = H.grow(b, country="DE", fixed={key: {}}, forbid=set(H.rules())-{key})
        if key in by_name(grown):
            return grown
    pytest.fail(f"{key} was never drawn")


@pytest.mark.parametrize("key", list(H.rules()))
def test_each_rule_has_a_buildable_example(key):
    b = example(key)
    assert not C.check(b) and not H.check(saved(b))
    i = by_name(b)[key]
    assert S.area(i["outline"]) > 0 and i["z1"] > i["z0"]
    if i["family"] == "roofs" or i["part"]:
        assert i["detail"]["fall"] > 0 and len(i["detail"]["outlet"]) == 2
    if i["part"]:
        assert B.part(b, i["part"]).roof.low == 0
    if key == "dormer_row":
        assert len(i["detail"]["dormers"]) == 3
    assert key not in by_name(H.change(saved(b), key, None))


def test_roof_plant_and_site_check():
    for key in ("air_handler", "lift_housing", "roof_walk"):
        assert key not in by_name(H.change(house(), key, {}))
    b = example("rear_lift")
    b.more["growth"]["items"][0]["detail"]["fall"] = -.02
    assert any(f.code == "growth" for f in H.check(b))


def test_an_l_wing_cannot_run_along_another_window():
    b = G.make("detached", 980310267, "nl_thirties", mirror=True)
    rear = S.rect(-16, 15.51, 24.9, 27.51)
    grown = H.grow(b, fixed={"l_wing": {}}, neighbours=[(rear, 8)])
    assert "l_wing" not in by_name(grown)


def test_age_country_and_style_exclusions():
    assert "solar" not in by_name(H.grow(house(), until=1960, fixed={"solar": {}}))
    assert "snow_guard" not in by_name(H.change(house(), "snow_guard", {}))
    assert "box_dormer" not in by_name(H.change(G.make("row", 1, "it_old_town"), "box_dormer", {}))
    b = H.change(house(), "rear_extension", {"year": 1985, "storeys": 2})
    assert by_name(b)["rear_extension"]["detail"]["storeys"] == 2
    assert H.check(b) == []


def test_drainage_and_a_gap_at_the_house_are_reported():
    b = example("rear_extension")
    p = B.part(b, "grow_rear_extension")
    p.roof.low = 2
    assert "water" in {f.code for f in H.check(b)}
    p.outline = [(x, y+.2) for x, y in p.outline]
    assert "joint" in {f.code for f in H.check(b)}


def test_life_cannot_restore_a_removed_panel():
    from fresing_render.core import building_life as L
    b = next(b for b in map(house, range(150)) if any(t.what == "solar" for t in L.things(b)))
    gone = H.change(b, "solar", None)
    assert all(t.what != "solar" for t in H.things(saved(gone)))


def test_changes_outlive_json_and_a_new_number():
    b = H.change(house(), "rear_extension", {"year": 1985, "storeys": 1})
    b = H.change(saved(b), "rear_extension", {"d": 3.2})
    new = H.again(saved(b), number=123)
    item = by_name(new)["rear_extension"]
    assert item["year"] == 1985
    assert S.length(item["outline"][1:3]) == pytest.approx(3.2)
    assert item["detail"]["storeys"] == 1 and not H.check(new)
    with pytest.raises(B.BuildingError):
        H.grow(b, streets=[[(0, 0), (1, 0)]])
