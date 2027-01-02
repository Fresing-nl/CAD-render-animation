"""1040g. A round belongs to one open film. Its answer can never edit a film."""
SECS = 90
import json
from pathlib import Path

import pytest

from fresing_render.core import helper_tools as H, review_ai as A


def test_sample_both_sides_and_odd_moments():
    assert A.frames(100, [51], [(10, 30)], [70, 101]) == [1, 10, 30, 50, 51, 70, 100]


def test_bounded_plain_text():
    row = dict(frame=1, thing="film", what="  too\n dark ", why="Cannot see")
    def read(rows):
        return A.answer(json.dumps(dict(request="abc", remarks=rows)).encode(), "abc", 100, {"film"})
    assert read([row])[0]["what"] == "too dark"
    assert len(read([row]*20)) == 20
    for bad in (dict(frame=True), dict(frame=0), dict(frame=101), dict(thing=[]), dict(thing="x"),
                dict(what=" "), dict(why=None), dict(command="anything"), dict(fix={"hide": "x"})):
        with pytest.raises(H.Refused):
            read([row, dict(row, **bad)])
    with pytest.raises(H.Refused):
        read([row]*21)
    for data in (b"[]", b"\xff", b"["*5000, b" "*1000000, b'{"request":"old","remarks":[]}'):
        with pytest.raises(H.Refused):
            A.answer(data, "abc", 100, {"film"})


@pytest.fixture(scope="module")
def app():
    bpy = pytest.importorskip("bpy")
    import addon_utils
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


@pytest.fixture
def film(app, tmp_path):
    from test_review_things import _make
    from test_flex import steps
    from fresing_render.blender import animation, review_ai as ai
    scene = _make("crane", tmp_path)
    animation.clear_keys(scene)
    a = steps(scene, [("Boom", 1, 2, .4)], name="Lift")
    scene.fresing.animations_index = len(scene.fresing.animations)-1
    b = a.blocks[0]
    b.name, b.start_rule, b.length_rule = "Lift boom", "AT", "OWN"
    app.ops.wm.save_as_mainfile(filepath=str(tmp_path / "lift.blend"))
    ai.CURRENT.clear()
    return scene, a, ai


def test_privacy_and_folder(film, monkeypatch, tmp_path):
    sc, a, ai = film
    from fresing_render.blender import ai_level, animation
    ai_level.write(H.TEXT, False, "")
    with pytest.raises(H.Refused):
        ai.prepare(sc, True)
    q = ai.prepare(sc)
    root = ai.folder(sc, tmp_path)
    assert list(root.iterdir()) == [root/"film.json"]
    assert str(tmp_path).encode() not in q["raw"]
    assert q["data"]["things"]["step1"]["name"] == "Lift boom"
    ai_level.write(H.PICTURES, False, "")
    animation.bake(sc, a)
    monkeypatch.setattr(ai, "stills", lambda s, a, fs: {f: b"PNG" for f in fs})
    q = ai.prepare(sc, True)
    assert {1, 26, 76} <= q["pictures"].keys()
    dest = ai.folder(sc, tmp_path)
    assert dest != root and (dest/"frame_0026.png").read_bytes() == b"PNG"
    ai_level.write(H.TEXT, False, "")
    with pytest.raises(H.Refused):
        ai.folder(sc, tmp_path)
    ai.prepare(sc)
    a.blocks[0].duration = 4
    with pytest.raises(H.Refused):
        ai.folder(sc, tmp_path)
    monkeypatch.setenv("FRESING_DISABLE_FILM_AI", "1")
    assert not ai.available(sc)
    with pytest.raises(H.Refused):
        ai.prepare(sc)
    monkeypatch.delenv("FRESING_DISABLE_FILM_AI")
    ai_level.write(H.NO_AI, False, "")
    assert not ai.available(sc)


def reply(q, *rows):
    return A.encode(dict(request=q["data"]["request"], remarks=rows))


def test_notes_try_changes_and_replay(film):
    sc, a, ai = film
    from fresing_render.blender import review_changes as C, review_proposals as P
    q = ai.prepare(sc)
    row = dict(frame=40, thing="step1", what="Too fast", why="The lift is hard to follow", fix=dict(slower=2))
    raw = reply(q, row, dict(row, what="too fast!"))
    assert ai.receive(sc, raw) == dict(added=1, proposals=1, skipped=1)
    n, = ai.scan._existing(sc, a)
    assert n["source"] == "ai:film" and n["start"] == 39/25 and row["why"] in n["text"]
    card = P.waiting()[-1]
    with pytest.raises(P.No, match="Try"):
        P.accept(sc, card["id"])
    ai.trial(sc, card, None)
    assert "1–5 s" in card["trial_line"] and a.blocks[0].duration == 2
    P.accept(sc, card["id"])
    assert a.blocks[0].duration == 4 and ai.scan._existing(sc, a)[0]["state"] == "look again"
    ids = [r["id"] for r in C.rows(sc) if r["run"] == card["run"]]
    C.apply(sc, C.plan(sc, ids))
    assert a.blocks[0].duration == 2 and ai.scan._existing(sc, a)[0]["state"] != "look again"
    q = ai.prepare(sc)
    assert ai.receive(sc, reply(q, row))["added"] == 0


def test_cut_and_part(film):
    sc, a, ai = film
    from fresing_render.blender import cameras, review_changes as C, review_proposals as P
    old, new = cameras.add_camera(sc), cameras.add_camera(sc, view="FRONT")
    cut = a.blocks.add()
    cut.name, cut.kind, cut.camera_mode, cut.camera = "Cut", "CAMERA", "CUT", old
    cut.start_rule, cut.start = "AT", 1
    q = ai.prepare(sc)
    things = q["data"]["things"]
    other = next(k for k, v in things.items() if k.startswith("camera") and v["name"] == new.name)
    part = next(k for k, v in things.items() if k.startswith("part") and v["name"] == "BOOM")
    rows = [dict(frame=26, thing="step2", what="Side view", why="Poor angle", fix=dict(camera=other)),
            dict(frame=26, thing=part, what="In front", why="Cannot see", fix=dict(hide=True))]
    assert ai.receive(sc, reply(q, *rows))["proposals"] == 2
    ob = ai.helper.objects(sc, "BOOM")[0]
    ob.select_set(True)
    for card in P.waiting()[-2:]:
        if card["records"][0]["p"]["field"] == "cut_camera":
            with pytest.raises(H.Refused):
                P.Sink(sc).propose(H.Run("Other"), [card["records"][0]["p"]])
        assert len(ai.trial(sc, card, lambda: (sc.camera.name, ob.hide_get()))) == 2
        assert cut.camera == old and not ob.hide_get() and ob.select_get()
        P.accept(sc, card["id"])
        if card["records"][0]["p"]["field"] == "cut_camera":
            assert cut.camera == new
        else:
            assert ob.hide_render
        ids = [r["id"] for r in C.rows(sc) if r["run"] == card["run"]]
        C.apply(sc, C.plan(sc, ids))
        assert cut.camera == old and not ob.hide_render


def test_link_needs_release_and_current_permission(film):
    sc, a, ai = film
    from fresing_render.blender import ai_level, helper, helper_link
    ses = helper.session(sc, H.Run("film"))
    q = ai.prepare(sc)
    assert "refused" in helper.call(ses, "review_film")
    q["linked"] = True
    assert helper.call(ses, "review_film")["request"] == q["data"]["request"]
    assert "refused" in helper.call(ses, "review_frame", {"frame": 1})
    link = helper_link.Link()
    assert "review_film" in {t["name"] for t in link.tools()["tools"]}
    ai_level.write(H.NO_AI, False, "")
    assert "refused" in helper.call(ses, "review_film")
    assert not link.tools()["tools"]
    ai_level.write(H.TEXT, False, "")
    q = ai.prepare(sc)
    q["linked"] = True
    args = {"answer": reply(q, dict(frame=2, thing="film", what="Slow", why="Long pause")).decode()}
    assert helper.call(ses, "review_reply", args)["added"] == 1
    assert "refused" in helper.call(ses, "review_reply", args)


def test_operators(film, app, tmp_path):
    sc, a, ai = film
    from fresing_render.blender import ui_review_ai as ui, ai_level
    from test_blender import FakeLayout
    ops = app.ops.fresing
    assert ops.film_ai() == {"FINISHED"}
    q = ai.CURRENT
    assert ops.film_ai_folder(directory=str(tmp_path)) == {"FINISHED"}
    assert (Path(q["folder"]) / "film.json").exists()
    errors = []
    ui.controls(FakeLayout(errors), app.context)
    assert not errors
    path = tmp_path / "answer.json"
    path.write_bytes(reply(q, dict(thing="step1", frame=30, what="Short", why="Lost detail", fix=dict(longer=5))))
    assert ops.film_ai_file(filepath=str(path)) == {"FINISHED"}
    card = ui.P.waiting()[-1]
    assert ops.film_ai_try(card=card["id"]) == {"FINISHED"}
    assert a.blocks[0].duration == 2
    ai_level.write(H.NO_AI, False, "")
    with pytest.raises(ui.P.No):
        ui.P.accept(sc, card["id"])
    ui.controls(None, app.context)


def test_existing_note_and_recheck_after_trial(film):
    sc, a, ai = film
    from fresing_render.blender import review_proposals as P
    ai.notes.add(sc, "More time", start=30)
    q = ai.prepare(sc)
    row = dict(thing="step1", frame=30, what="More time", why="Start after the camera settles")
    assert ai.receive(sc, reply(q, row))["skipped"] == 1
    q = ai.prepare(sc)
    assert ai.receive(sc, reply(q, dict(row, note="note1", fix=dict(later=3)))) == dict(
        added=0, proposals=1, skipped=0)
    card = P.waiting()[-1]
    ai.trial(sc, card, None)
    assert "3–5 s" in card["trial_line"] and a.blocks[0].start == 1
    a.blocks[0].duration = 4
    with pytest.raises(P.No, match="Try"):
        P.accept(sc, card["id"])
    ai.trial(sc, card, None)
    P.accept(sc, card["id"])
    assert a.blocks[0].start == 3 and a.blocks[0].duration == 4


def test_picture_grant_and_note_comparison(film, monkeypatch):
    sc, a, ai = film
    import numpy as np
    from fresing_render.blender import ai_level, animation, helper
    from fresing_render.core.quick_look import png_bytes
    ai_level.write(H.PICTURES, False, "")
    animation.bake(sc, a)
    png = png_bytes(np.zeros((8, 8, 4), dtype=np.uint8))
    monkeypatch.setattr(ai, "stills", lambda s, a, fs: {f: png for f in fs})
    q = ai.prepare(sc, True)
    ses = helper.session(sc, H.Run("look"), ai_level=H.PICTURES)
    assert "refused" in helper.call(ses, "review_frame", {"frame": 1})
    q["linked"] = True
    assert "picture" in helper.call(ses, "review_frame", {"frame": 1})
    assert "refused" in helper.call(ses, "review_frame", {"frame": -1})
    raw = reply(q, dict(frame=1, thing="film", what="Dark", why="Cannot see the crane"))
    ai.receive(sc, raw)
    n, = ai.scan._existing(sc, a)
    assert n["picture"] and Path(ai.notes.picture_path(ai.review_things.folder(), n["id"])).read_bytes() == png
