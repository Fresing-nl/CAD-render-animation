"""Vessels that sail and things that float on the web 3D page (task 0844b), with Blender: every part on the page stands where
the app has it at that frame, the ticks beside Export…, a page without them, and the page in a real browser (GitHub's Linux
runners have none: there the numbers are checked, not the picture)."""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
import ride_page as R  # noqa: E402
import sail_scenes as S  # noqa: E402
from test_camera_ride import pick  # noqa: E402
from fresing_render.blender import animation, cameras, float_example as X, ui_web3d, web3d, web3d_env, web3d_film, web3d_sail  # noqa: E402
from fresing_render.core import web3d_env as env, web3d_film as F  # noqa: E402

FLOAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_float.step")


@pytest.fixture(scope="module", autouse=True)
def registered():
    S.empty()
    fresing_render.register()
    yield
    fresing_render.unregister()


def ready(sc, folder, name, **kw):
    animation.clear_keys(sc)
    animation.bake(sc, sc.fresing.animations[sc.fresing.animations_index])
    w = sc.fresing.web3d
    w.env_mode = "PROJECT"
    web3d_env.fill_from_project(sc)
    w.animation_shown = True
    w.env_sail = kw.pop("sail", True)
    S.at(sc, sc.frame_start)
    return R.Page(sc, folder, True, True, name, **kw)


def off(sc, page, frames) -> dict:
    """{part: (how far a corner of it is from the app's place, m; its group)}, the worst over ``frames``."""
    out = {}
    for f in frames:
        R.frame(sc, f)
        t = (f - sc.frame_start) / 25.0
        for name in page.nodes:
            ob = sc.objects[name]
            box = np.array(ob.bound_box) if ob.type == "MESH" else np.zeros((1, 3))
            e = np.abs(R.put(page.rigid(ob, page.start + t, t), box) - R.put(np.array(ob.matrix_world), box)).max()
            if e >= out.get(name, (0.0, ""))[0]:
                out[name] = (float(e), page.extras(ob).get("fr_vm", ""))
    return out


@pytest.fixture(scope="module")
def fleet(tmp_path_factory):
    folder = tmp_path_factory.mktemp("fleet")
    sc, a, b, *_ = S.fleet("NORTH_SEA", seconds=8.0)
    VM = S.mods()[2]
    VM.add_marks(sc, [S.parts(sc, a)[0]], "STILL")
    VM.add_marks(sc, [S.parts(sc, b)[1]], "LEVEL")
    cam = cameras.add_camera(sc, "ISO")
    ride = sc.fresing.animations[0].blocks.add()                    # a camera that moves: the page gets its Film
    ride.kind, ride.camera, ride.start, ride.duration, ride.camera_mode = "CAMERA", cam, 0.0, 0.1, "CUT"
    ride = sc.fresing.animations[0].blocks.add()                    # … and rides on the first ship's wheelhouse
    ride.kind, ride.start, ride.duration, ride.camera_mode, ride.cam_blend = "CAMERA", 1.0, 6.0, "RIDE", 0.0
    pick(ride, next(o for o in S.parts(sc, a) if "WHEELHOUSE" in o.name))
    return sc, ready(sc, folder, "on"), folder


def test_every_part_of_two_ships_stands_where_the_app_has_it(fleet):
    sc, page, _folder = fleet
    got = off(sc, page, (1, 2, 60, 111, sc.frame_end))
    assert {g for _e, g in got.values()} == {"", "S0", "R1", "L1", "STILL"}
    assert max(e for e, _g in got.values()) < 0.008, got
    s = page.st["sail"]
    assert [x["name"] for x in s["ships"]] == ["Anna", "Berta"] and s["follow"] == 0 and s["title"] == "Sailing vessels"
    assert s["far"] > 30.0 and page.vessel["hull"][0] == pytest.approx(40.0, abs=0.5)
    assert "2 sailing vessels" in page.out["env_items"] and not page.out.get("left_out")
    assert page.st.get("films") and web3d_film.camera(sc) is not None


def test_the_films_camera_rides_on_a_ship_that_sails(fleet):
    sc, page, _folder = fleet
    film = F.decode(page.st["films"][0])
    went = []
    for f in (2, 27, 90, 140, sc.frame_end):
        R.frame(sc, f)
        want = np.array(sc.camera.matrix_world)
        pos, quat, _fov = F.sample(film, (f - sc.frame_start) / 25.0)
        assert np.abs(F.matrix_of(np.ravel(pos), np.ravel(quat)) - want).max() < F.pos_tol(150.0), f   # (the film's own keys)
        went.append(want[:3, 3])
    assert np.linalg.norm(went[3] - went[1]) > 15.0                 # (she took it along)


def test_not_ticked_nothing_of_it_is_in_the_file(fleet, tmp_path):
    sc, on, _folder = fleet
    w = sc.fresing.web3d
    assert web3d_sail.has(sc) and web3d_sail.goes(sc)
    page = ready(sc, tmp_path, "off", sail=False)
    assert not web3d_sail.goes(sc) and web3d_film.camera(sc) is None
    assert "sail" not in page.st and "FRSail" not in page.text and "[sail]" not in page.text
    assert {page.extras(sc.objects[n]).get("fr_vm", "") for n in page.nodes} <= {"", "STILL", "LEVEL"}
    assert "Sailing vessels" in " ".join(page.out["left_out"])
    grown = len(on.text) - len(page.text)
    print("SAIL file:", len(page.text), "+", grown)
    assert grown < 400_000                                 # the scripts, the keys and the wakes' picture
    web3d_env.fill_from_project(sc)                        # "Take from the project" leaves the tick alone
    assert w.env_sail is False
    w.env_sail = True
    for prop in ("env_sea", "env_vessel"):                 # each of these off takes it along
        setattr(w, prop, False)
        assert not web3d_sail.goes(sc)
        setattr(w, prop, True)
    web3d.set_include_animation(sc, False)
    assert not web3d_sail.goes(sc)
    web3d.set_include_animation(sc, True)
    assert web3d_sail.goes(sc) and ui_web3d.web3d_sail is web3d_sail


def browser(tmp_path):
    from test_web_player import NODE, _browser_works
    if not (NODE and _browser_works(tmp_path)):
        pytest.skip("no browser (GitHub's Linux runners): the numbers are checked above")


STATE = ("(function () { var s = frPage.sailState(), c = frPage.cameraState(); return {t: s.time, sails: s.sails, follow: s.follow,"
         " eye: c.pos, ships: s.ships.map(function (h) { return h.at; })}; })()")


def test_the_page_in_a_browser(fleet, tmp_path):
    browser(tmp_path)
    from fresing_render.core import web3d_sail as K
    from test_web_player import probe
    sc, page, _folder = fleet
    b = page.st["sail"]

    def go(js, wait=300):
        return [{"eval": f"({js}), 0"}, {"wait": wait}, {"eval": STATE}]
    steps = [{"eval": "frPage.paused = true, [frPage.items, frPage.sailViews, frPage.duration]"}]
    steps += go("frPage.setTime(1)") + go("frPage.setTime(7)") + go("frPage.setFollow(-1), frPage.setTime(2)")
    steps += go("frPage.setItem('sail', false)") + go("frPage.setItem('sail', true)")
    steps += go("frPage.setItem('sail', false), frPage.setFilm(true, false)") + go("frPage.setFilm(false, false)")
    got = probe(page.html, steps, query="soft=0&auto=0&quality=PHONE")
    assert got["ok"], got
    items, views, long = got["out"][0]
    assert "sail" in items and [v["name"] for v in views] == ["Anna", "Berta"] and long == pytest.approx(8.0, abs=0.05)
    one, seven, stays, still, again, film, after = got["out"][3::3]
    for st, t in ((one, 1.0), (seven, 7.0), (stays, 2.0)):
        for k, M in enumerate(st["ships"]):
            assert np.abs(np.array(M).reshape(4, 4).T - K.matrix(b, page.vessel, K.group(k), t)).max() < 1e-4, (t, k)
    # the view goes with Anna: the same way as she goes (three's x, y, z = Blender's x, z, -y), never up or down
    way = np.array(K.blend(b["ships"][0]["way"], 175.0))[:2] - np.array(K.blend(b["ships"][0]["way"], 25.0))[:2]
    e = {k: np.array([v["eye"][c] for c in "xyz"]) if isinstance(v["eye"], dict) else np.array(v["eye"]) for k, v in
         (("one", one), ("seven", seven), ("stays", stays), ("still", still))}
    assert np.linalg.norm(way) > 15.0
    assert np.abs(e["seven"] - e["one"] - [way[0], 0.0, -way[1]]).max() < 0.01
    assert np.abs(e["still"] - e["stays"]).max() < 1e-6 and stays["follow"] == -1
    # switched off: every vessel where she was put, and the Film sails all the same
    assert still["sails"] is False and again["sails"] is True and film["sails"] is True and after["sails"] is False
    for k, M in enumerate(still["ships"]):
        p = np.array([*b["ships"][k]["pivot"], 1.0])
        assert np.abs((np.array(M).reshape(4, 4).T @ p)[:2] - p[:2]).max() < 1e-4


def test_the_tools_work_on_a_ship_that_sails(fleet, tmp_path):
    """A click, a measure and a slice at two moments: the same part, the same place on her, the same length."""
    browser(tmp_path)
    from test_web_player import probe
    sc, page, _folder = fleet
    S.at(sc, sc.frame_start)
    house = next(sc.objects[n] for n in page.nodes if n.startswith("WHEELHOUSE") and
                 page.extras(sc.objects[n]).get("fr_vm", "") == "")
    M = page.place(house, 0.0)
    box = R.put(M, np.array(house.bound_box))
    top = [float(box[:, 0].mean()), float(box[:, 1].mean()), float(box[:, 2].max())]
    look = "frPage.partTools"
    pick = f"(function () {{ var s = {look}.screenOf({top}), p = {look}.pickAt(s.x, s.y); return p && [p.name, p.p, [s.x, s.y]]; }})()"
    steps = [{"eval": "frPage.paused = true, frPage.setTime(1), 0"}, {"wait": 300}, {"eval": pick},
             {"eval": "frPage.setTime(6.5), 0"}, {"wait": 400}, {"eval": pick},
             {"eval": "frPage.setFollow(-1), frPage.setTime(3), 0"}, {"wait": 400}, {"eval": pick},
             # a slice across her, ahead of the wheelhouse: it is cut away at both moments, Flip brings it back
             {"eval": f"{look}.addAcross('X', 0.05).cuts"}, {"wait": 200}, {"eval": pick}, {"eval": "frPage.setTime(6), 0"}, {"wait": 400},
             {"eval": pick}, {"eval": f"{look}.change(1, {{flip: true}}), 0"}, {"wait": 200}, {"eval": pick}]
    got = probe(page.html, steps, query="soft=0&auto=0&quality=PHONE")
    assert got["ok"], got
    a, b, c = got["out"][2], got["out"][5], got["out"][8]
    assert a and b and c and a[0] == b[0] == c[0] == "WHEELHOUSE"
    assert max(np.abs(np.array(x[1]) - a[1]).max() for x in (b, c)) < 0.005           # the same spot on her, 60 m on
    cuts, _w, gone, _t, _w2, still_gone, _f, _w3, back = got["out"][9:]
    assert cuts is True and (gone or [""])[0] != "WHEELHOUSE" and (still_gone or [""])[0] != "WHEELHOUSE"
    assert back[0] == "WHEELHOUSE" and np.abs(np.array(back[1]) - a[1]).max() < 0.005


@pytest.fixture(scope="module")
def afloat(tmp_path_factory, registered):
    sc = S.empty()
    assert bpy.ops.fresing.import_step(filepath=FLOAT, quality="draft") == {"FINISHED"}
    X.set_up(sc)
    X.camera(sc, "C")
    sc.fresing.vessel.enabled = True
    S.mods()[2].sync(sc)
    return sc, ready(sc, tmp_path_factory.mktemp("float"), "float")


def test_things_that_float(afloat):
    sc, page = afloat
    s = page.st["sail"]
    assert s["title"] == "Floating things" and s["ships"] == [] and len(s["floats"]) == 4 and s["follow"] == -1
    assert sorted(f["from"] for f in s["floats"])[-1] > 50            # the block is let go in the middle of the film
    got = off(sc, page, (1, 60, 99, 100, 101, 140, sc.frame_end))
    assert {g for _e, g in got.values()} >= {"F0", "F1", "F2", "F3"}
    assert max(e for e, _g in got.values()) < 0.006, got
    assert "4 floating things" in page.out["env_items"]
