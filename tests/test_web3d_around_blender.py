"""The quay, the ground, a hall and people on the web 3D page (task 0852n), with Blender."""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import surroundings, web3d, web3d_around, web3d_env, world  # noqa: E402
from fresing_render.core import web3d as core  # noqa: E402
from fresing_render.core import web3d_around as A  # noqa: E402
from fresing_render.core import web3d_env as env  # noqa: E402

CRANE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(autouse=True)
def times(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESING_WEB3D_TIMES", str(tmp_path))
    return tmp_path / "fresing_web3d_times.json"


def crane(kind, mode="PROJECT"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    sc.fresing.background = kind
    world.apply(sc, sc.fresing)
    sc.fresing.web3d.env_mode = mode
    return sc


def count():
    return tuple(len(getattr(bpy.data, k)) for k in ("objects", "meshes", "materials", "images", "scenes"))


def export(sc, tmp_path):
    before = count()
    out = web3d.export(sc, str(tmp_path / "m.glb"), size=256, surroundings=web3d_env.choice(sc), light="LIVE")
    assert count() == before                                    # nothing of the export stays in the project
    with open(out["path"], "rb") as fh:
        data = fh.read()
    assert core.problems(data) == []
    with open(out["html"], encoding="utf-8") as fh:
        page = fh.read()
    doc = core.read_glb(data)[0]
    how = [n["extras"]["fr_ar"] for n in doc["nodes"] if "fr_ar" in n.get("extras", {})]
    return out, doc, how, page


def test_the_quay_and_its_ship_go_along_without_a_tick(tmp_path):
    """Before: a crane on the quayside stood on open sea on the page."""
    sc = crane("QUAY")
    out, _doc, how, page = export(sc, tmp_path)
    assert len(how) >= 3 and set(how) <= {"still", "ground"}
    st = env.page_settings(page)
    assert st["sea"] and st["around"] and "the quay and the ship" in out["env_items"]
    assert out["around_bytes"] > 0.3e6 and out["triangles"] < A.LIMIT_TRIANGLES
    assert web3d_around.left_out(sc) == []
    assert web3d_around.seconds(sc, True, ()) > 5.0 and web3d_around.seconds(sc, False, ()) == 0.0
    sc.fresing.web3d.env_sea = False
    assert web3d_around.quay(sc, web3d_env.choice(sc)) == []
    assert any("tick Sea" in t for t in web3d_around.left_out(sc))


def test_the_ticks_start_off_and_a_page_without_them_has_nothing_of_it(tmp_path):
    sc = crane("SKY")
    w = sc.fresing.web3d
    web3d_env.fill_from_project(sc)
    assert not (w.env_ground or w.env_hall or w.env_people)
    assert "around" not in web3d_env.choice(sc)
    _out, _doc, how, page = export(sc, tmp_path)
    assert how == [] and "around" not in env.page_settings(page) and env.AROUND_LINE not in page
    est = web3d_around.estimate(sc)
    assert est["ground"]["bytes"] > 0 and est["hall"] is None and est["people"] is None
    assert web3d.left_before(sc) == ["the ground (tick Ground)"]    # said before Export
    w.env_mode = "NONE"
    w.env_ground = True
    assert web3d_env.choice(sc) is None and web3d_around.ticked(sc) == ()


def test_ground_and_people_by_their_ticks(tmp_path):
    sc = crane("SKY")
    surroundings.add_prop(sc, "PERSON")
    w = sc.fresing.web3d
    w.env_ground = w.env_people = True
    out, doc, how, _page = export(sc, tmp_path)
    parts = len(web3d.objects(sc)[0])
    own = [n for n in doc["nodes"] if str(n.get("name", "")).startswith("Part ") and "fr_ar" not in n.get("extras", {})]
    assert how and len(own) == parts + 1, (len(own), parts)     # the person is a part like any other
    assert "the ground" in out["env_items"] and "people and props" in out["env_items"]
    assert web3d.left_before(sc) == []


def test_a_hall_by_its_tick_is_cut_away_before_the_machine(tmp_path):
    sc = crane("FACTORY")
    assert any("tick Hall" in t for t in web3d.left_before(sc))
    sc.fresing.web3d.env_hall = True
    _out, doc, how, page = export(sc, tmp_path)
    assert "cut" in how and env.page_settings(page)["around"]
    assert any(m.get("extras", {}).get("fr_keep") for m in doc["materials"])      # its floor is never cut away
    assert any(m.get("doubleSided") is False for m in doc["materials"])           # its walls: from inside only


def test_the_limit_leaves_out_the_furthest_and_says_so(tmp_path, monkeypatch):
    sc = crane("QUAY")
    monkeypatch.setattr(A, "LIMIT_TRIANGLES", 20_000)
    out, _doc, how, _page = export(sc, tmp_path)
    assert how and any("the page's limit" in t for t in out["left_out"])


def test_only_an_export_from_the_window_is_remembered(tmp_path, times):
    sc = crane("SKY")
    export(sc, tmp_path)
    assert not times.exists()                                   # a script says nothing about the next export
    lo, hi, known = web3d_around.time_of(sc)
    assert not known and hi > lo > 0
    web3d_around.note_times({"seconds": 10.0, "gpu": False}, 50.0, 4.0, 8.0)
    assert times.exists()
    lo, hi, known = web3d_around.time_of(sc)
    assert known and lo == hi
    assert web3d_around.bake_seconds({"seconds": 10.0, "gpu": False}) == 50.0
