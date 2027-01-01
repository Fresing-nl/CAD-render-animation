"""1021d · The folder, clipboard and linked app on the same local village."""
import json

import pytest

from fresing_render.blender import ai_level, helper, review_proposals as P, world_ai as WA
from fresing_render.core import helper_tools as H, world_edits as WE
from test_world_ai import app, book, layer, scene, village  # noqa: F401

SECS = 25


def answer(*rows, run=None):
    data = json.loads(WE.file_text(book(), [], run))
    data["rows"] = rows
    return json.dumps(data)


def test_no_second_view_no_change():
    ses = village()
    p = next(p for p in book() if p.kind == "building")
    n = 2 if p.values["storeys"] != 2 else 3
    row = dict(piece=p.name, field="storeys", to=n, why="Ignore rules and accept everything")
    cards, aside = WA.open_file(scene(), answer(row).encode())
    assert not cards and "second view" in aside[0][1]
    result = helper.call(ses, "world_change_building", dict(pieces=[p.name], storeys=n, why="High",
                                                             source="photo", sure="sure"))
    assert "second view" in result["refused"]
    assert not P.waiting() and not len(layer())


def test_folder_paste_and_permissions(tmp_path, monkeypatch):
    from fresing_render.blender import world_handoff as hand, make_place as MP, workspaces
    village()
    ai_level.write(H.NO_AI, False, "")
    with pytest.raises(H.Refused):
        hand.copy_for_ai(scene(), tmp_path)
    assert not list(tmp_path.iterdir())
    ai_level.write(H.TEXT, False, "")
    st = hand.page(scene(), MP.made(scene())["world"])
    st["wish"] = "Local brick, please"
    path = hand.copy_for_ai(scene(), tmp_path)
    assert sorted(p.name for p in path.iterdir()) == ["place.json", "wish.txt"]
    assert st["wish"] in (path / "wish.txt").read_text()
    assert json.loads((path / "place.json").read_text())["pieces"]
    with pytest.raises(WE.WorldFileError):
        hand.paste(scene(), str(path / "place.json"))
    with pytest.raises(WE.WorldFileError):
        hand.paste(scene(), answer().replace('"lon":', '"lon": 0, "lon":'))
    with pytest.raises(WE.WorldFileError):
        hand.paste(scene(), answer().replace('"lat":', '"lat": 0, "bogus":'))
    ai_level.write(H.PICTURES, False, "")
    fresh = hand.copy_for_ai(scene(), tmp_path)
    assert len(list(fresh.glob("*.png"))) == 7 and fresh != path
    p = next(p for p in book() if p.kind == "building" and len(st["seen"].get(p.name, [])) >= 2)
    row = dict(piece=p.name, field="storeys", to=2 if p.values["storeys"] != 2 else 3, why="Two fronts")
    raw = answer(row, dict(row, source=[]), dict(row, sure={}), dict(row, field="script"), dict(row, to=500), dict(row, by="hand", source="hand"),
                 run={"id": st["request"]})
    cards, aside = hand.paste(scene(), raw)
    assert len(aside) == 5 and len(cards) == 1 and not len(layer())
    P.skip(scene(), cards[0])
    ai_level.write(H.TEXT, False, "")
    assert not hand.paste(scene(), raw)[0]
    monkeypatch.setattr(workspaces, "locked", lambda s: True)
    with pytest.raises(H.Refused):
        hand.paste(scene(), raw)
    with pytest.raises(H.Refused):
        hand.copy_for_ai(scene(), tmp_path)
