"""1040g. A round belongs to one open film. Its answer can never edit a film."""
import json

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
