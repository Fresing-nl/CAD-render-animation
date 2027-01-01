"""1021b. Exercise the app through Make, the linked tools and Review."""
import json

import bpy
import pytest

from fresing_render.blender import helper, helper_link, make_place as MP, review_proposals as P
from fresing_render.core import helper_tools as H, world_edits as WE
from test_make_place import app, make, scene  # noqa: F401


def test_place_opens_the_tools(monkeypatch):
    from fresing_render.blender import ai_level
    monkeypatch.setattr(ai_level, "of_project", lambda: H.TEXT)
    link = helper_link.Link()

    def names():
        return {t["name"] for t in link.tools()["tools"]}

    assert "world_summary" not in names()
    make(side=100)
    assert "world_summary" in names()
    assert "world_look" not in names()
    assert WE.Book.from_text(MP.made(scene())["world"]["book"]).pieces


def test_stand_in():
    from fresing_render.blender import ai_level, world_ai, workspaces
    workspaces.use_all(scene())
    ai_level.write(H.TEXT, False, "")
    make(side=160)
    ses = helper.session(scene(), H.Run("Village"))
    book = WE.Book.from_text(MP.made(scene())["world"]["book"])
    names = [p for p in book if p.kind == "building" and p.values["walls"] != "brick red"]
    for p in names[:2]:
        got = helper.call(ses, "world_change_building", dict(pieces=[p.name], walls="brick red", why="Village", source="usual", sure="guess"))
        assert "card" in got, got
        P.accept(scene(), got["card"])
        after = WE.Book.from_text(MP.made(scene())["world"]["book"])
        assert after.piece(p.name).values["walls"] == "brick red"
        check = helper.call(ses, "world_check")
        assert "found" in check, check
    assert ses.world.used["rounds"] == 2
    world_ai.take_back(scene(), ses.run.id)
    back = WE.Book.from_text(MP.made(scene())["world"]["book"])
    assert [back.piece(p.name).values for p in names] == [p.values for p in names]
