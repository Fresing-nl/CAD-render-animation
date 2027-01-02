"""1021b. Exercise the app through Make, the linked tools and Review. No network."""

SECS = 62      # until a run has recorded it (task 1022)
import base64
import math
import struct

import bpy
import numpy as np
import pytest

from fresing_render.blender import ai_level, build, helper, helper_link, make_place as MP, maker_terrain as MT
from fresing_render.blender import maker_workshop as MW, review_proposals as P, review_things, world_ai as WA, workspaces
from fresing_render.core import helper_tools as H, world_edits as WE, world_tools as WT
from test_make_place import app, make, scene  # noqa: F401


def book():
    return WE.Book.from_text(MP.made(scene())["world"]["book"])


def layer():
    return WE.Layer.from_data(MP.made(scene())["world"]["layer"])


def offer(ses, p):
    got = helper.call(ses, "world_change_building", dict(pieces=[p.name], walls="brick red", why="Village",
                                                         source="usual", sure="guess"))
    assert got.get("state") == P.WAITING, got
    return got["card"]


def village():
    workspaces.use_all(scene())
    review_things._WHO.update(id="w-1021abcd", name="Test")
    ai_level.write(H.TEXT, False, "")
    make(side=110)
    return helper.session(scene(), H.Run("Village"))


def test_permissions_and_pictures(monkeypatch):
    link = helper_link.Link()

    def names():
        return {t["name"] for t in link.tools()["tools"]}

    assert "world_summary" not in names()
    ses = village()
    assert "world_summary" in names() and "world_look" not in names()
    assert "refused" in helper.call(ses, "world_look", dict(x=0, y=0, direction=0))
    monkeypatch.setattr(workspaces, "locked", lambda sc: True)
    assert not {t.name for t in WT.TOOLS if t.kind == H.CHANGE} & names()
    monkeypatch.setattr(workspaces, "locked", lambda sc: False)
    ai_level.write(H.PICTURES, False, "")
    ses.ai_level = H.PICTURES
    assert "world_look" in names() and not {"view_picture", "film_still"} & names()
    p = next(p for p in book() if p.kind == "building" and p.walls)
    wall, compass, a, b = p.walls[0]
    ax, ay = (a[0]+b[0])/2, (a[1]+b[1])/2
    sx, sy = math.sin(math.radians(compass)), math.cos(math.radians(compass))
    x, y = ax+6*sx, ay+6*sy

    def look(view="street", width=512):
        out = helper.call(ses, "world_look", dict(x=x, y=y, direction=(compass+180) % 360, height=2 if view != "above" else 60,
                                                  width=width, view=view))
        assert struct.unpack(">II", base64.b64decode(out["picture"])[16:24]) == (width, width)
        return out

    first = look()
    assert first["model_hidden"] and any(q["name"] == p.name and wall in q["walls_seen"] for q in first["seen"])
    bpy.ops.mesh.primitive_cube_add(size=4, location=(ax+3*sx, ay+3*sy, MT.current(scene()).height(x, y)+2))
    machine = bpy.context.object
    machine[build.PROP_UID] = "test-machine"
    frame = scene().frame_current
    assert look()["picture"] == first["picture"]
    assert look("above", 1024)["found"] and look("fronts")["found"]
    scene().fresing.world_hide_model = False
    link.tidy()
    assert look()["picture"] != first["picture"]
    assert scene().frame_current == frame and bpy.context.selected_objects == [machine] and bpy.context.object == machine
    scene().fresing.world_hide_model = True
    assert link.tidy()  # Discard unsent pictures.
    ai_level.write(H.NO_AI, True, "")
    assert not names() and "refused" in helper.call(ses, "world_summary")


def test_stand_in_and_offline_cards(tmp_path, monkeypatch):
    monkeypatch.setattr(WA, "LIMITS", WT.Limits(changes=2))
    scene().fresing.maker.place_month = 2
    ses = village()
    original = book()
    houses = [p for p in original if p.kind == "building" and p.values["walls"] != "brick red"]
    assert len(houses) >= 2
    for i, p in enumerate(houses[:2]):
        scene().fresing.world_stop_doubt = i == 0
        got = offer(ses, p)
        assert P.S["runs"][ses.run.id]["level"] == (H.STOPS_IN_DOUBT if i == 0 else H.EVERY_STEP)
        P.accept(scene(), got)
        assert book().piece(p.name).values["walls"] == "brick red"
        check = helper.call(ses, "world_check")
        assert "found" in check, check
    assert ses.world.used["rounds"] == 2
    out = helper.call(ses, "world_change_building", dict(pieces=[p.name], walls="brick yellow", why="Third", source="usual", sure="guess"))
    assert "refused" in out and "0 changes" in out["refused"] and not P.waiting()
    from fresing_render.blender import review_changes
    changed = [r for r in review_changes.rows(scene()) if r["run"] == ses.run.id]
    assert len(changed) == 2 and all("place" in r["status"] for r in changed), [(r["thing"], r["status"]) for r in changed]
    WA.take_back(scene(), ses.run.id)
    assert [p.values for p in book() if p.name in {q.name for q in houses}] == [p.values for p in houses]
    assert not MP.changes(scene())

    ai_level.write(H.NO_AI, False, "")
    ids, aside = WA.example(scene())
    assert len(ids) == 1 and not aside
    card = P.S["cards"][ids[0]]
    assert card["marks"] and card["state"] == P.WAITING
    from test_blender import FakeLayout
    from fresing_render.blender import ui_review_changes as tab
    assert bpy.ops.fresing.review_changes() == {"FINISHED"}
    assert tab.S["waiting"][card["run"]] == [card]
    errors = []
    assert tab.draw(FakeLayout(errors), bpy.context)
    assert not errors
    saved = scene()[MP.MADE], MW.state(scene()).workshop
    a, b = WA.compare(scene(), card)
    assert not np.array_equal(a, b)
    assert saved == (scene()[MP.MADE], MW.state(scene()).workshop)
    P.skip(scene(), card["id"])
    assert not MP.changes(scene())

    road = next(p for p in book() if p.kind == "street" and p.values["surface"] != "concrete")
    rows = [WE.make_row(book(), None, road.name, "surface", "concrete")]
    path = tmp_path / "example.frworld"
    WE.write_file(path, book(), rows)
    ids, aside = WA.open_file(scene(), str(path))
    assert not aside and book().piece(road.name).values == road.values
    # A street change refits the place. It must keep the original fronts
    # even if the user has unticked them for the *next* Make.
    scene().fresing.maker.place_detail_outlines = False
    scene().fresing.maker.place_month = 9
    refits = []
    fit = WA.PF.work_out

    def capture(*args, **kwargs):
        rd = fit(*args, **kwargs)
        refits.append(rd.details.options.month)
        return rd

    monkeypatch.setattr(WA.PF, "work_out", capture)

    def fronts():
        return {w.id: (w.material, w.more.get("place_bays")) for w in MW.get(scene()).walls}

    before = fronts()
    assert any(bays for _, bays in before.values())
    P.accept(scene(), ids[0])
    assert fronts() == before
    assert [p.values for p in book() if p.kind == "building"] == [p.values for p in original if p.kind == "building"]
    assert book().piece(road.name).values["surface"] == "concrete"
    WA.take_back(scene(), P.S["cards"][ids[0]]["run"])
    assert book().piece(road.name).values == road.values and not MP.changes(scene())
    assert refits == [2, 2] and fronts() == before


def test_undo_replacement_and_reopen(tmp_path):
    ses = village()
    p, q = [p for p in book() if p.kind == "building" and p.values["walls"] != "brick red"][:2]
    first, second = offer(ses, p), offer(ses, q)
    bpy.ops.ed.undo_push(message="Before accepting a house")
    P.accept(scene(), first)
    old = helper.call(ses, "world_take_back", dict(numbers=[1], why="Undo first house"))["card"]
    assert bpy.ops.ed.undo() == {"FINISHED"}
    assert not len(layer()) and P.S["cards"][first]["state"] == P.WAITING
    P.accept(scene(), second)
    with pytest.raises(P.No, match="changed"):
        P.accept(scene(), old)
    assert layer().row(1).piece == q.name
    assert MP.changes(scene())
    with pytest.raises(MP.PlaceRefused, match="open proposals"):
        make(side=114)
    make(side=114, approved=MP._stamp(scene()))  # A larger map, same centre.
    assert not P.waiting() and book().piece(q.name).values["walls"] == "brick red"
    saved = layer().to_data()
    path = str(tmp_path / "village.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert not MP.changes(scene()) and layer().to_data() == saved
    assert "refused" in helper.call(ses, "world_summary")
    WA.take_back(scene(), ses.run.id)
    assert book().piece(q.name).values == q.values
    cid = offer(helper.session(scene(), H.Run("Again")), p)
    me = MT.tiles(scene())[0].data
    me.materials.append(bpy.data.materials.new("My colour"))
    me.polygons[0].material_index = len(me.materials)-1
    with pytest.raises(P.No, match="Make the place"):
        P.accept(scene(), cid)
    assert me.materials[me.polygons[0].material_index].name == "My colour"
