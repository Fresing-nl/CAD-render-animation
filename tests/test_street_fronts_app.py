"""Street check through the real place maker, including rebuild and Review."""
import pytest

from fresing_render.blender import make_place as MP, maker_workshop as MW, review_changes, street_fronts as S, workspaces
from fresing_render.core import place_store, world_edits as E
from test_make_place import app, scene, TP  # noqa: F401
from test_street_fronts import street


def make():
    workspaces.use_all(scene())
    MP.make_now(scene(), street, place_store.Square.of(TP.LAT, TP.LON, 150))


def test_hand_and_review():
    make()
    sc = scene()
    check = S.Street(sc)
    assert len(check.cards) == 10
    for i, card in enumerate(check.cards):
        for name, value in dict(levels=3, door="left", ground=2, upper=4, shop=True,
                                roof="gable", cap="dark", wall="brick", colour="yellow", dormers=2).items():
            card.set(name, value)
        card.confirm()
    assert check.apply(sc) == 10
    assert not MP.changes(sc)
    assert len(MW.get(sc).openings) == 110
    with pytest.raises(ValueError, match="changed"):
        check.apply(sc)
    made = MP.made(sc)["world"]
    layer = E.Layer.from_data(made["layer"])
    assert len(layer.runs) == 1 and not layer.notes
    changes = review_changes.read(sc)[0]
    assert len([r for r in changes if r["run"] in layer.runs]) == len(layer.rows)
    make()
    assert not MP.made(sc)["world"]["waits"]
    assert len(MW.get(sc).openings) == 110
    assert [c.values for c in S.Street(sc).cards] == [c.values for c in check.cards]
    assert not any(w.more.get("place_bays") for w in MW.get(sc).walls if w.more.get("front_openings"))
