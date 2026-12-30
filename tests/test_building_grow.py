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
