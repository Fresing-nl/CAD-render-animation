"""Street check through the real place maker, including rebuild and Review."""
SECS = 68

import bpy
import pytest

from fresing_render.blender import make_place as MP, maker_workshop as MW, review_changes, street_fronts as S, workspaces
from fresing_render.core import place_store, world_edits as E
from test_make_place import app, scene, TP  # noqa: F401
from test_street_fronts import street


def make():
    workspaces.use_all(scene())
    MP.make_now(scene(), street, place_store.Square.of(TP.LAT, TP.LON, 150))


def test_hand_and_review(tmp_path):
    make()
    sc = scene()
    check = S.Street(sc)
    assert len(check.cards) == 10
    for i, card in enumerate(check.cards):
        for name, value in dict(levels=3, door="left", ground=2, upper=4, shop=True,
                                roof="gable", cap="dark", wall="brick", colour="yellow", dormers=2).items():
            card.set(name, value)
        card.confirm()
    bpy.ops.ed.undo_push(message="Before checking the street")
    assert check.apply(sc) == 10
    # In background mode mark the boundary normally made by the modal operator's UNDO flag.
    bpy.ops.ed.undo_push(message="Check this street")
    assert not MP.changes(sc)
    assert len(MW.get(sc).openings) == 110
    with pytest.raises(ValueError, match="changed"):
        check.apply(sc)
    made = MP.made(sc)["world"]
    layer = E.Layer.from_data(made["layer"])
    assert len(layer.runs) == 1 and not layer.notes
    changes = review_changes.read(sc)[0]
    assert len([r for r in changes if r["run"] in layer.runs]) == len(layer.rows)
    assert bpy.ops.ed.undo() == {"FINISHED"}
    assert not S.history(scene()) and not MW.get(scene()).openings
    assert bpy.ops.ed.redo() == {"FINISHED"}
    assert len(S.history(scene())) == len(layer.rows)
    path = str(tmp_path / "Harbour Lane.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = scene()
    assert len(S.history(sc)) == len(layer.rows)
    assert not MP.changes(sc)
    make()
    assert not MP.made(sc)["world"]["waits"]
    assert len(MW.get(sc).openings) == 110
    assert [c.values for c in S.Street(sc).cards] == [c.values for c in check.cards]
    assert not any(w.more.get("place_bays") for w in MW.get(sc).walls if w.more.get("front_openings"))


def test_suggestions_are_temporary_and_permission_bound(monkeypatch):
    from fresing_render.blender import ai_level, helper_link
    from fresing_render.core import helper_tools as H
    sc = scene()
    workspaces.use_all(sc)
    monkeypatch.setattr(helper_link, "is_open", lambda: True)
    pl = street()
    book = E.catalogue(pl, pl.raw.map)
    st = S.Street.__new__(S.Street)
    st.index = st.house = 0
    st.scene = sc.session_uid
    st.snapshot = sc.get(MP.MADE)
    st.names = ["road"]
    st.streets = {"road": S.F.cards(book, E.Layer(), pl.workshop)}
    inbox = S.Inbox(st)
    link = helper_link.Link()

    def ask(**changes):
        args = dict(code=inbox.code, house=1, answers=dict(levels=4, ground=3, door="left"), sure=["levels"])
        return link.call(1, "reader", S.TOOL.name, {**args, **changes})[0]

    for level in (H.NO_AI, H.TEXT):
        ai_level.write(level, False, "")
        with pytest.raises(ValueError):
            inbox.allow(sc)
        assert "refused" in ask()
    ai_level.write(H.PICTURES, False, "")
    assert "refused" in ask()
    inbox.allow(sc)
    try:
        for bad in (dict(code="wrong"), dict(house=0), dict(answers={"path": "no"}), dict(answers={"levels": True}),
                    dict(answers={"levels": 60}), dict(sure=["roof"]), dict(answers={"levels": 4, "door": "left", "extra": 1})):
            assert "refused" in ask(**bad)
        assert not st.current.changed
        assert ask()["state"] == "draft"
        assert "refused" in ask()
        assert st.current.pending() == ["levels"]
        assert st.current.confidence == {"levels": "sure", "ground": "unsure", "door": "unsure"}
        assert not sc.get(MP.MADE) and inbox.pending == {0}
        ai_level.write(H.TEXT, False, "")
        assert not inbox.check(sc)
        assert not st.current.changed and not inbox.received
        ai_level.write(H.PICTURES, False, "")
        assert "refused" in ask()
        inbox.allow(sc)
        assert ask()["state"] == "draft"
        inbox.edit("colour", "blue")
        inbox.stop()
        assert st.current.values == {**st.current.original, "colour": "blue"}
    finally:
        inbox.stop()
