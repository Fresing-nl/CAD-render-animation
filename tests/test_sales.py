"""Task 0517 (user tests S4, S5, S7, V6, V7): brochure presets, a scheme from RAL numbers, job cards, a picture in each
weather, what Use sets. Pure Python first, then Blender on the test crane."""

import json
import os

import pytest

from fresing_render.core import sales
from fresing_render.core import weather as wcore

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")


# ---------------------------------------------------------------------------
# pure Python
# ---------------------------------------------------------------------------

def test_brochure_numbers_are_unique_and_fixed():
    nums = [b.number for b in sales.BROCHURES.values()]
    assert sorted(nums) == [1, 2, 3, 4]
    assert set(sales.BROCHURE_ORDER) == set(sales.BROCHURES)
    assert {b.id: b.number for b in sales.BROCHURES.values()} == {
        "MORNING_MIST": 1, "NIGHT_PARK": 2, "CLEAR_NOON": 3, "OVERCAST_STUDIO": 4}


def test_brochure_mist_thins_with_the_model_size():
    small = sales.brochure_weather("MORNING_MIST", size=3.0)
    ship = sales.brochure_weather("MORNING_MIST", size=160.0)
    assert small.mist == 0.45 and small.visibility == 4000.0           # a machine of a few metres: the preset as it is
    assert ship.mist < 0.06 and ship.visibility >= 4000.0               # a ship: thin enough to see it
    km = sales.VIEW_DISTANCE * 160.0 / 1000.0
    assert ship.mist * wcore.MIST_KM * km <= sales.MIST_DEPTH + 1e-9
    assert 3.912 / (ship.visibility / 1000.0) * km <= sales.VIEW_DEPTH + 1e-9
    assert sales.brochure_weather("CLEAR_NOON", size=160.0).mist == 0.0


def test_brochure_weather_and_background():
    assert sales.brochure_weather("OVERCAST_STUDIO") is None
    st = sales.brochure_weather("CLEAR_NOON")
    assert st.hour == 12.0 and st.clouds == wcore.PRESETS["CLEAR_DAY"][2]["clouds"]
    assert sales.brochure_preset_name("CLEAR_NOON") == "CUSTOM"
    assert sales.brochure_preset_name("NIGHT_PARK") == "NIGHT_SHIFT"
    # a studio becomes the sky (the weather would not show); the sea stays
    assert sales.brochure_settings("MORNING_MIST", "COLOR")["background"] == "SKY"
    assert "background" not in sales.brochure_settings("MORNING_MIST", "SEA")
    assert sales.brochure_settings("OVERCAST_STUDIO", "SEA") == {}
    # a preset keeps what it does not set: the project's north and latitude
    base = wcore.State(north=33.0, latitude=10.0)
    st = sales.brochure_weather("MORNING_MIST", base)
    assert st.north == 33.0 and st.latitude == 10.0 and st.hour == 8.0


def test_weather_world_keeps_the_rest():
    world = json.dumps({"background": "COLOR", "light_strength": 0.7,
                        "weather": {"enabled": False, "preset": "CUSTOM", "north": 45.0, "spray": True,
                                    "hour": 15.0}})
    data = json.loads(sales.weather_world(world, "STORM"))
    w = data["weather"]
    assert w["enabled"] is True and w["preset"] == "STORM"
    assert w["hour"] == wcore.PRESETS["STORM"][2]["hour"] and w["rain"] == wcore.PRESETS["STORM"][2]["rain"]
    assert w["north"] == 45.0 and w["spray"] is True       # the project's own
    assert data["background"] == "SKY" and data["light_strength"] == 0.7
    data = json.loads(sales.weather_world(json.dumps({"background": "QUAY"}), "SNOW_QUAY"))
    assert data["background"] == "QUAY" and data["weather"]["snow"] > 0
    assert json.loads(sales.weather_world("", "CLEAR_DAY"))["weather"]["enabled"] is True
    assert sales.weather_shot_name("SEA_MIST") == "Queue weather Sea mist"


def test_ral_words_and_looks():
    assert sales.ral_words("5015") == "RAL 5015 Sky blue"
    assert sales.ral_words("ral 3020") == "RAL 3020 Traffic red"
    assert sales.ral_words("") == ""
    assert sales.ral_words("9999") == "not a RAL Classic number"
    groups = [("Frame", "paint_gloss", "RAL 7035", ""), ("Bolts", "galvanized", "", ""),
              ("Boom", "paint_satin", "RAL 1003", "lib:x")]
    looks, bad = sales.ral_looks(groups, {"Frame": "5015", "Boom": " "})
    assert not bad
    assert looks == [("Frame", "paint_gloss", "RAL 5015", ""), ("Bolts", "galvanized", "", ""),
                     ("Boom", "paint_satin", "RAL 1003", "lib:x")]
    _looks, bad = sales.ral_looks(groups, {"Frame": "12"})
    assert bad and "Frame" in bad[0]


def test_use_lines():
    lines = sales.use_lines("__current__", "__current__", "__current__", "HD (1080p), Final", "Open sea · Storm, 15:00")
    assert lines == ["Picture: HD (1080p), Final", "Background, weather: Open sea · Storm, 15:00",
                     "Colours / Pose / Visibility: as saved"]
    lines = sales.use_lines("Blue", "__current__", "", "", "", xview="Crane taken apart at 60 %", cuts=2)
    assert "Colours: Blue" in lines and "Pose: as saved" in lines and "Visibility: left as it is" in lines
    assert lines[-2:] == ["Exploded view: Crane taken apart at 60 %", "Cuts: 2 on"]


# ---------------------------------------------------------------------------
# Blender
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def addon():
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


@pytest.fixture()
def crane(addon, tmp_path, monkeypatch):
    bpy = addon
    import addon_utils

    from fresing_render.blender import queue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    monkeypatch.setattr(queue, "_RUNS", {})
    monkeypatch.setattr(queue, "_RUN_IDS", {})
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    sc.fresing.use_gpu = False
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    assert bpy.ops.fresing.apply_rules() == {"FINISHED"}
    return sc


def test_brochure_sets_weather_and_a_fitted_camera(crane, addon):
    bpy = addon
    from fresing_render.blender import sales as bs
    sc = crane
    assert bpy.ops.fresing.brochure(preset="NIGHT_PARK") == {"FINISHED"}
    w = sc.fresing.weather
    assert w.enabled and w.preset == "NIGHT_SHIFT" and w.hour == 23.0
    assert sc.fresing.background == "SKY"                 # the studio became the sky
    cam = sc.camera
    assert cam is not None and cam.name == bs.CAMERA and cam.get(bs.TAG)
    from fresing_render.blender import cameras
    fitted = cameras.reach(cam, cameras.aspect_of(sc), cameras._points(sc))
    assert 0.8 < fitted <= 1.0001
    assert bs.brochure_matches(sc, "NIGHT_PARK") and not bs.brochure_matches(sc, "CLEAR_NOON")
    # a second one reuses the same camera
    n = len(bpy.data.cameras)
    assert bpy.ops.fresing.brochure(preset="CLEAR_NOON") == {"FINISHED"}
    assert len(bpy.data.cameras) == n and sc.camera is cam
    assert w.preset == "CUSTOM" and w.hour == 12.0 and bs.brochure_matches(sc, "CLEAR_NOON")
    # the studio one switches the weather off
    assert bpy.ops.fresing.brochure(preset="OVERCAST_STUDIO") == {"FINISHED"}
    assert not w.enabled and sc.fresing.lighting == "PRODUCT" and sc.fresing.background == "COLOR"
    assert bs.brochure_matches(sc, "OVERCAST_STUDIO")


def test_a_brochure_button_says_it_took_the_built_animation_off(crane, addon):
    """Task 0711 (0668 H 12): the Build went without a word."""
    bpy = addon
    from fresing_render.blender import animation, lesson, workspaces
    sc = crane
    workspaces.switch(sc, "All functions")
    lesson.run(sc, "crane")
    animation.bake(sc, sc.fresing.animations[0])
    assert animation.has_keys(sc)
    assert bpy.ops.fresing.brochure(preset="CLEAR_NOON") == {"FINISHED"}
    assert not animation.has_keys(sc) and "taken off" in sc.fresing.last_message
    assert bpy.ops.fresing.brochure(preset="NIGHT_PARK") == {"FINISHED"}
    assert "taken off" not in sc.fresing.last_message          # nothing was built: no such words


def test_scheme_from_ral_numbers(crane, addon):
    bpy = addon
    from fresing_render.blender import sales as bs
    sc = crane
    s = sc.fresing
    paint = bs.paint_groups(sc)
    assert paint, "the crane has painted groups"
    before = {g.name: g.color for g in s.groups}
    sch = bs.scheme_from_ral(sc, "Customer blue", {paint[0].name: "5015"})
    assert {g.name: g.color for g in s.groups} == before   # the project's colours stay
    looks = {lk.group: lk.color for lk in sch.looks}
    assert looks[paint[0].name] == "RAL 5015" and len(looks) == len(s.groups)
    assert sch.queue_on
    with pytest.raises(RuntimeError):
        bs.scheme_from_ral(sc, "Bad", {paint[0].name: "4"})
    assert s.schemes.get("Bad") is None
    with pytest.raises(RuntimeError):
        bs.scheme_from_ral(sc, "Empty", {})
    # the operator (as its window's Save runs it)
    op = bpy.ops.fresing.scheme_from_ral
    assert op("EXEC_DEFAULT", name="Op scheme", groups=paint[0].name, ral_00="3020") == {"FINISHED"}
    assert {lk.group: lk.color for lk in s.schemes["Op scheme"].looks}[paint[0].name] == "RAL 3020"
    from fresing_render.blender import logic
    logic.apply_scheme(sc, "Customer blue")
    assert s.groups[paint[0].name].color == "RAL 5015"


def test_queue_a_picture_in_each_weather(crane, addon):
    bpy = addon
    from fresing_render.blender import queue
    sc = crane
    s = sc.fresing
    assert bpy.ops.fresing.camera_add() == {"FINISHED"}
    was = (s.weather.enabled, s.background, len([sh for sh in s.shots if not sh.get(queue.QUEUE_ONLY)]))
    res = bpy.ops.fresing.queue_weathers("EXEC_DEFAULT", w_CLEAR_DAY=True, w_SUNRISE=False, w_GREY_NORTH_SEA=False,
                                         w_NIGHT_SHIFT=True, w_STORM=True)
    assert res == {"FINISHED"}
    jobs = [j for j in s.queue if j.shot.startswith("Queue weather")]
    assert len(jobs) == 3
    for j, preset in zip(jobs, ("CLEAR_DAY", "STORM", "NIGHT_SHIFT")):
        shot = s.shots[j.shot]
        assert shot.get(queue.QUEUE_ONLY)
        w = json.loads(shot.world)["weather"]
        assert w["enabled"] and w["preset"] == preset
    # the open project is as it was
    assert (s.weather.enabled, s.background, len([sh for sh in s.shots if not sh.get(queue.QUEUE_ONLY)])) == was
    assert bpy.ops.fresing.queue_weathers("EXEC_DEFAULT", w_CLEAR_DAY=False, w_SUNRISE=False,
                                          w_GREY_NORTH_SEA=False, w_NIGHT_SHIFT=False) == {"CANCELLED"}


@pytest.mark.parametrize("pc", [False, True])
def test_queue_weathers_returns_live_rows_with_a_full_queue(crane, addon, pc, tmp_path, monkeypatch):
    """Task 0583a: the jobs it returns were rows held while the queue grew – with other jobs in the queue they read
    "" as their shot (the cut test tour's eachweather stop). Each returned job names its own weather's shot."""
    bpy = addon
    from fresing_render.blender import queue
    from fresing_render.blender import sales as bs
    monkeypatch.setitem(queue._MODE, "pc", pc)
    monkeypatch.setitem(queue._MODE, "path", str(tmp_path / "pc queue" / "queue.json"))
    sc = crane
    s = sc.fresing
    assert bpy.ops.fresing.camera_add() == {"FINISHED"}
    for n in (0, 1, 7, 30):
        while len(s.queue) < n:
            queue.add_job(sc, "STILL")
        jobs = bs.queue_weathers(sc, ["SUNRISE", "STORM", "NIGHT_SHIFT"])
        got = [json.loads(s.shots[j.shot].world)["weather"]["preset"] for j in jobs]
        assert got == ["SUNRISE", "STORM", "NIGHT_SHIFT"], (n, [j.shot for j in jobs])
        queue.remove_jobs(sc, [j.job_id for j in jobs])


def test_use_box_lines(crane, addon):
    from fresing_render.blender import sales as bs
    from fresing_render.blender import states
    sc = crane
    shot = states.save_shot(sc, "Hero")
    lines = bs.use_lines(sc, shot)
    assert "Colours / Pose / Visibility: as saved" in lines
    assert any(line.startswith("Picture: ") for line in lines)
    assert any(line.startswith("Background, weather: ") for line in lines)


def test_job_cards(crane, addon):
    bpy = addon
    sc = crane
    s = sc.fresing
    # a picture in morning light: weather + camera, one picture into the queue (not started in the background)
    n = len(s.queue)
    assert bpy.ops.fresing.job_card("EXEC_DEFAULT", job="PICTURE", light="MORNING_MIST", when="LATER") == {"FINISHED"}
    assert len(s.queue) == n + 1 and s.queue[-1].kind == "STILL"
    assert s.weather.enabled and sc.camera.name == "Brochure camera"
    # a short turntable video: the e-mail clip
    assert bpy.ops.fresing.job_card("EXEC_DEFAULT", job="CLIP", clip_light="KEEP") == {"FINISHED"}
    assert any(a.name.startswith("E-mail clip") for a in s.animations)
    # make a part move: nothing selected – refused in plain words; a part selected – a joint
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    assert bpy.ops.fresing.job_card("EXEC_DEFAULT", job="MOVE") == {"CANCELLED"}
    from fresing_render.blender import build
    part = next(ob for ob in sc.objects if ob.get(build.PROP_KIND) == "assembly" and ob.name.startswith("BOOM.ASM"))
    part.select_set(True)
    bpy.context.view_layer.objects.active = part
    j = len(s.joints)
    assert bpy.ops.fresing.job_card("EXEC_DEFAULT", job="MOVE", how="SLIDE", axis="Z") == {"FINISHED"}
    assert len(s.joints) == j + 1


def test_brochure_inside_machine_shop(addon):
    from fresing_render.blender import cameras, maker_workshop, surroundings
    from fresing_render.core import workshop_gen
    bpy = addon
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    path = os.path.join(HERE, "data", "test_mill.step")
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    sc.render.resolution_x, sc.render.resolution_y = 877, 620
    maker_workshop.forget()
    ws = workshop_gen.make("machine", "M", 217, fixed={"crane": 5.0}).ws
    maker_workshop.new_from(sc, ws)
    cx, cy = maker_workshop.room_middle(sc)
    maker_workshop.place_machine(sc, cx, cy)
    for x in (-2, 2):
        person = surroundings.add_prop(sc, "PERSON")
        person.location.xy = (cx + x, cy - 0.55)
    bpy.context.view_layer.update()
    assert any("fr_wcrane_part" in ob for ob in sc.objects)
    assert len(cameras.prop_points(sc)) == 16
    assert bpy.ops.fresing.brochure(preset="CLEAR_NOON") == {"FINISHED"}
    cam = sc.camera
    assert not cameras.blocked_words(sc, [cam.location], (cx, cy, 1)), tuple(cam.location)
    assert cameras.reach(cam, cameras.aspect_of(sc), cameras.prop_points(sc)) <= 1
    assert "Make > Picture" in sc.fresing.last_message
    assert 0 < cam.location.x < 36 and 0 < cam.location.y < 19 and 0 < cam.location.z < 8.6

    # A second machine should not pull the camera off the selected mill. Nor should a distant person.
    mill = maker_workshop.machine_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    other = next(root for root in maker_workshop.machine_roots(sc) if root != mill)
    other.location.xy = (cx - 10, cy + 6)
    person.location.xy = (cx + 15, cy + 6)
    bpy.ops.object.select_all(action="DESELECT")
    mill.select_set(True)
    bpy.context.view_layer.update()
    assert bpy.ops.fresing.brochure(preset="OVERCAST_STUDIO") == {"FINISHED"}
    assert "selection" in sc.fresing.last_message
    assert not cameras.blocked_words(sc, [cam.location], (cx, cy, 1))
    assert 0.6 < cameras.reach(cam, cameras.aspect_of(sc), cameras.selection_points(sc)) <= 1
    assert cameras.reach(cam, cameras.aspect_of(sc), cameras._points(sc)) > 1


def test_brochure_obstruction_warns(crane, addon, monkeypatch):
    from fresing_render.blender import cameras
    monkeypatch.setattr(cameras, "blocked_words", lambda *args, **kw: "Behind a wall")
    assert addon.ops.fresing.brochure(preset="CLEAR_NOON") == {"FINISHED"}
    msg = crane.fresing.last_message
    assert "Behind a wall" in msg and "Make > Picture" not in msg
