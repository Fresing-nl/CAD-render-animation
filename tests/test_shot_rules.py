"""Task 0784: "Propose three shots" – the shot rules (no Blender) and the cameras made from them on the test models."""

import json
import math
import os
import random
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fresing_render.core import lead_motions as LC  # noqa: E402
from fresing_render.core import shot_rules as R  # noqa: E402
from fresing_render.core import surroundings as env  # noqa: E402

DATA = os.path.join(ROOT, "tests", "data")
PAINTS = ["#13447C", "#F9A800", "#CBD0CC", "#2874B2", "#E75B12", "#373F43", "#C1121C", "#48A43F", "#0A0A0D", "#A5A8A6",
          "#808080", "#7F7F7F"]


def _machines(n=200):
    rng = random.Random(596)
    uses = tuple(R.PLACES)
    for i in range(n):
        base = rng.uniform(0.3, 40.0)
        size = {0: (base * 0.4, base * 0.5, base), 1: (base, base * 0.6, base * 0.3),
                2: (base * 0.8, base * 0.7, base * 0.7)}[i % 3]
        place = rng.choice(("", "", "", "SKY", "DECK", "FACTORY", "WAREHOUSE", "TRANSPARENT", R.OWN))
        yield R.Model(size=size, use=rng.choice(uses), paint=rng.choice(PAINTS), project=f"machine {i}", place=place)


# ------------------------------------------------------------------------------------------------ the rules alone
def test_two_hundred_machines_break_no_rule():
    bad = []
    for m in _machines():
        for taste in (R.Taste(), R.Taste(1, 1, 1, 1, {"DARK": 20.0}), R.Taste(-1, -1, -1, -1, {"WHITE": 20.0})):
            for round_ in (0, 1, 2):
                shots = R.propose(m, taste, round_)
                assert [s.kind for s in shots] == list(R.KINDS)
                bad += [(m, s, b) for s in shots for b in R.check(s, m)]
    assert not bad, bad[:3]


def test_the_check_sees_a_broken_rule():
    m = R.Model(size=(2, 2, 2), project="x")
    good = R.propose(m)[0]
    for field, value, rule in (("azimuth", 270.0, "S1"), ("height_share", 0.1, "S2"), ("lens", 24, "S3"),
                               ("key_az", good.azimuth, "S4"), ("light", "SUN", "S5"), ("background", m.paint, "S6"),
                               ("place", "DECK", "S7"), ("fill", 0.95, "S8"), ("blur", "LITTLE", "S9")):
        shot = R.Shot(**{**good.__dict__, field: value})
        assert any(b.startswith(rule) for b in R.check(shot, m)), rule


def test_the_same_project_the_same_shots_and_others_are_others():
    changed = 0
    for m in _machines():
        first = R.propose(m)
        assert R.propose(m) == first
        r, others = R.next_round(m, None, 1, (first[0].key(),))
        changed += others[0].key() != first[0].key()
        assert r >= 1
    assert changed >= 199, changed


def test_taste_leans_and_never_leaves_the_rules():
    m = R.Model(size=(2.0, 1.5, 1.6), use="product", paint="#2874B2", project="taste")
    dark = R.Shot("hero", 300.0, 0.92, 0.0, 52, 0.8, "DARK", 200.0, 35.0, "COLOR", "#202428", "NONE")

    def mean(t, get):
        return float(np.mean([get(R.propose(m, t, r)[0]) for r in range(150)]))

    more, less = R.Taste(), R.Taste()
    for _ in range(3):
        more.learn(dark, m, more=True)
        less.learn(dark, m, more=False)
    for get in (lambda s: s.height_share, lambda s: s.lens):
        assert mean(more, get) < mean(R.Taste(), get) < mean(less, get)
    assert mean(more, lambda s: s.light == "DARK") > 2 * mean(less, lambda s: s.light == "DARK")
    # the light of a project that stands in its own place teaches nothing about light
    own = R.Taste()
    own.learn(R.Shot("hero", 300.0, 1.0, 0.0, 40, 0.8, "", 200.0, 35.0, R.OWN, "", "NONE"), m, more=True)
    assert not own.liked and not own.dark and not own.place


def test_a_broken_taste_file_is_neutral():
    for data in (None, [], "x", {"height": "high", "lens": float("nan"), "dark": True, "liked": {"X": 3, "DARK": "a"}}):
        assert R.Taste.from_data(data).neutral()
    t = R.Taste.from_data({"height": 9, "liked": {"DARK": 1e9}})
    assert t.height == 1.0 and t.liked["DARK"] == 20.0
    assert R.Taste.from_data(json.loads(json.dumps(t.to_data()))) == t


def test_use_from_part_names():
    assert R.use_of(["TEST.CRANE", "BOOM", "TROLLEY", "MOTOR"]) == "lifting"
    assert R.use_of(["Spindel links", "Fräse", "Vise"]) == "cnc"
    assert R.use_of(["boomerang", "PLATE 12"]) == "product"          # whole words only
    assert R.use_of([]) == "product"


def test_light_row_settings_and_words():
    seen = set()
    for m in _machines():
        for s in R.propose(m):
            values, words = R.light_settings(s), R.light_words(s)
            seen.add(s.place)
            if s.place == R.OWN:
                assert values == {} and words == ""
                continue
            assert values["background"] == s.place and words and "None" not in words
            if s.place in env.HALL_KINDS:
                assert values["exposure"] == 0.0 and values["lighting"] in R.HALL_LOOKS
            assert all(isinstance(v, (int, float, str, tuple)) for v in values.values())
    assert {"COLOR", "QUAY", "DECK", R.OWN, "TRANSPARENT"} <= seen


def test_framing_measures_the_picture():
    axes = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)       # from the front: right = +X, up = +Z, back = -Y
    pts = R.box((0, 0, 0), 2.0)
    x, y, reach = R.framing(pts, (0, -11, 0), axes, 36.0, 16 / 9)
    assert (x, y, reach) == pytest.approx((0.2, 0.2 * 16 / 9, 0.2 * 16 / 9), rel=1e-6)
    assert R.framing(pts, (0, 0, 0), axes, 36.0, 1.0)[2] == math.inf
    assert R.check_framing((0.5, 0.8, 0.81)) == [] and R.check_framing((0.5, 0.6, 0.6)) and \
        R.check_framing((0.8, 0.8, 1.2))


def test_pacing():
    assert R.motion_seconds(2.6, 5.0) == 6.9 and R.motion_seconds(0.06, 0.2) == 1.5 and R.motion_seconds(99, 5) == 10.0
    assert R.orbit_seconds(360) == 45.0 and R.orbit_seconds(-60, slow=True) == 10.0 and R.orbit_seconds(5) == 4.0


# ------------------------------------------------------------------------------------------------ in Blender
bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, cameras, joints, lead_motions, shot_proposals as SP, states  # noqa: E402

# crane, gantry, a CNC mill, ship parts, a scissor linkage (the repository has no press)
MODELS = ("crane_a", "gantry", "mill", "thrusters", "linkage_a")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(autouse=True)
def _forget(monkeypatch, tmp_path):
    monkeypatch.setenv(SP.STORE_ENV, str(tmp_path / "taste" / "fresing_taste.json"))
    SP.forget()
    yield
    SP.forget()


def _fresh(model, quality="draft"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    if model:
        path = os.path.join(DATA, f"test_{model}.step")
        assert bpy.ops.fresing.import_step(filepath=path, quality=quality) == {"FINISHED"}
    return sc


def _faults(sc, cams, points, read):
    """Every rule the finished cameras break, measured on the cameras themselves."""
    bad, views = [], []
    for c in cams:
        shot, m = SP.shot_of(c)
        bad += [(c.name, b) for b in R.check(shot, m)]
        if shot.kind == "detail":
            views.append(SP.view_of(c, cameras.focus_marker(c).matrix_world.translation))
            continue
        bad += [(c.name, b) for b in R.check_framing(SP.shares(sc, c, points))]
        share = (c.location.z - read.lo[2]) / read.model.height
        lo, hi = R.height_band(m)
        if not lo - 0.02 <= share <= hi + 0.02:
            bad.append((c.name, f"S2: really at {share:.2f}"))
        d = c.matrix_world.to_quaternion() @ Vector((0, 0, 1))
        az = math.degrees(math.atan2(d.y, d.x)) % 360
        if abs((az - shot.azimuth + 180) % 360 - 180) > 0.1:
            bad.append((c.name, f"S1: really from {az:.0f}"))
        views.append(SP.view_of(c, (read.lo + read.hi) / 2))
    bad += [f"{i} and {j} look alike" for i, j in ((0, 1), (0, 2), (1, 2)) if not R.differ(views[i], views[j])]
    return bad


@pytest.mark.parametrize("model", MODELS)
def test_three_shots_follow_the_rules_and_differ(model):
    sc = _fresh(model)
    for size in ((1920, 1080), (1080, 1920)):
        sc.render.resolution_x, sc.render.resolution_y = size
        read = SP.Reading(sc)
        for _round in range(6):
            cams = SP.propose(sc, read=read)
            assert len(cams) == 3 and len(SP.proposals(sc)) == 3
            assert not _faults(sc, cams, read.points, read)


def test_the_whole_motion_stays_in_the_picture():
    """Study 0596's fault: framed at rest, the boom's tip was cut off at the end pose."""
    from fresing_render.blender import tour
    sc = _fresh("crane_a")
    boom = tour._boom_joint(sc)
    at_rest = cameras._points(sc)
    lm = lead_motions.add(sc, "Boom up", rows=[LC.Row(boom.name, 0.0, math.radians(60))])
    joints.set_value(boom, math.radians(5))
    bpy.context.view_layer.update()
    before = joints.get_value(boom)
    read = SP.Reading(sc)
    assert read.motion == "motions"
    assert joints.get_value(boom) == pytest.approx(before, abs=1e-6) and lm.position == 0.0      # put back
    cams = SP.propose(sc, read=read)
    lead_motions.apply(sc, lm, 100.0)
    bpy.context.view_layer.update()
    at_end = cameras._points(sc)
    for c in cams[:2]:
        assert SP.shares(sc, c, at_end)[2] <= 1.0
        cameras.fit(c, sc, margin=1.0 / 0.8, points=at_rest)         # the old way: cut off
        bpy.context.view_layer.update()
    assert max(SP.shares(sc, c, at_end)[2] for c in cams[:2]) > 1.0

    # a built animation is read frame by frame, and the frame shown comes back
    lead_motions.apply(sc, lm, 0.0)
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    anim = sc.fresing.animations[sc.fresing.animations_index]
    lead_motions.add_step(sc, anim, lm)
    animation.bake(sc, anim)
    sc.frame_set(7)
    read = SP.Reading(sc)
    assert read.motion == "animation" and sc.frame_current == 7 and animation.has_keys(sc)
    cams = SP.propose(sc, read=read)
    sc.frame_set(sc.frame_end)
    for c in cams[:2]:
        assert SP.shares(sc, c, cameras._points(sc))[2] <= 1.0


def test_others_replace_only_what_nobody_kept():
    sc = _fresh("crane_a")
    s = sc.fresing
    own = cameras.fr_cameras(sc)                                   # the import's camera
    assert bpy.ops.fresing.propose_shots() == {"FINISHED"}
    first = SP.proposals(sc)
    assert [c.name.split(" \u2013 ")[0] for c in first] == ["Shot 1", "Shot 2", "Shot 3"]
    assert sc.camera == first[0] and cameras.blur_level(first[2]) == "LITTLE" and cameras.blur_level(first[0]) == "NONE"
    # nothing about the proposals is stored on them
    plain = cameras.add_camera(sc, "ISO", name="Plain")
    assert set(first[0].keys()) <= set(plain.keys())
    sc.camera = first[0]
    states.save_shot(sc, "Saved")                                  # used in a saved scene: kept
    first[1].fresing_camera_name = "Mine"                          # renamed: kept
    kept, gone = [first[0].name, "Mine"], first[2].name
    n_data = len(bpy.data.objects)
    assert bpy.ops.fresing.propose_shots(others=True) == {"FINISHED"}
    names = [c.name for c in cameras.fr_cameras(sc)]
    assert set(kept) <= set(names) and gone not in names and all(c.name in names for c in own)
    new = SP.proposals(sc)
    assert [int(c.name.split()[1]) for c in new] == [2, 3, 4]      # 1 is still taken
    assert len(bpy.data.objects) == n_data + 2                     # the old close-up went with its sharp spot
    new[0].location.x += 0.5                                       # moved
    new[1].data.lens = 33.0                                        # another lens
    s.queue.add().camera = new[2].name                             # queued
    assert SP.proposals(sc) == []
    assert bpy.ops.fresing.propose_shots() == {"FINISHED"} and len(SP.proposals(sc)) == 3


def test_more_and_less_teach_the_users_file_and_not_the_project():
    sc = _fresh("gantry")
    path = SP.taste_path()
    assert bpy.ops.fresing.propose_shots() == {"FINISHED"} and not os.path.exists(path)
    liked = sc.camera
    name = liked.name
    assert bpy.ops.fresing.shot_taste(action="MORE") == {"FINISHED"}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    assert data["liked"] and not SP.taste().neutral()
    assert name in [c.name for c in cameras.fr_cameras(sc)] and SP.shot_of(bpy.data.objects[name]) is None
    assert len(SP.proposals(sc)) == 3
    # Less: this one goes, another of its kind takes its number; the other two stay as they are
    a, b, c = SP.proposals(sc)
    sc.camera = b
    at, number, stay = tuple(b.location), b.name.split(" \u2013 ")[0], {a.name, c.name}
    assert bpy.ops.fresing.shot_taste(action="LESS") == {"FINISHED"}
    assert sc.camera.name.split(" \u2013 ")[0] == number and tuple(sc.camera.location) != at
    assert stay < {x.name for x in SP.proposals(sc)} and len(SP.proposals(sc)) == 3
    # a restart reads the file; Forget makes it neutral; a broken file does too
    learned = SP.taste().to_data()
    SP._TASTE[0] = None
    assert SP.taste().to_data() == learned
    assert bpy.ops.fresing.shot_taste(action="FORGET") == {"FINISHED"} and SP.taste().neutral()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("{broken")
    SP._TASTE[0] = None
    assert SP.taste().neutral()
    # a camera that is no proposal teaches nothing
    sc.camera = bpy.data.objects[name]
    assert bpy.ops.fresing.shot_taste(action="MORE") == {"CANCELLED"} and SP.taste().neutral()


def test_light_and_background_only_when_taken():
    sc = _fresh("mill")
    s = sc.fresing
    keys = ("background", "lighting", "light_rotation", "light_strength", "exposure", "floor", "sky_weather",
            "sun_elevation")
    before = [getattr(s, k) for k in keys] + list(s.background_color)
    assert bpy.ops.fresing.propose_shots() == {"FINISHED"}
    assert [getattr(s, k) for k in keys] + list(s.background_color) == before
    want = R.light_settings(SP.shot_of(sc.camera)[0])
    live = s.live_update
    assert bpy.ops.fresing.shot_light() == {"FINISHED"}
    for k, v in want.items():
        got = getattr(s, k)
        assert (tuple(got) if isinstance(v, tuple) else got) == (v if isinstance(v, str) else pytest.approx(v, abs=1e-4)), k
    assert s.live_update == live and SP.shot_of(sc.camera) is not None


def test_no_model_says_so():
    sc = _fresh(None)
    assert bpy.ops.fresing.propose_shots() == {"CANCELLED"}
    assert not cameras.fr_cameras(sc)
