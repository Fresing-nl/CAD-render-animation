"""Use this set-up on… (task 0835c, findings 4, 5 and 19 of report 0829c): the copy goes the right way, a mirrored part is
not the same, a hose already there counts, limits swap, what cannot be known is asked, many copies go in lots.
Small invented models written here (metres in Blender, mm in the STEP)."""

import math

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, flex, joint_show, joints, logic, ops_copy, same_setup, workspaces  # noqa: E402
from fresing_render.demo_model import geom as G  # noqa: E402

GREY, STEEL, BLUE = (0.4, 0.4, 0.4), (0.6, 0.6, 0.65), (0.1, 0.3, 0.6)


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _open(root, folder):
    path = folder / "model.step"
    G.write_step(root, str(path))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=str(path), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene


def _update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def _asm(scene, instance):
    return next(o for o in scene.objects if o.get(build.PROP_INSTANCE) == instance)


def _part(scene, top, name):
    return next(o for o in logic.cached_tree(scene).descendants(top) if o.get(build.PROP_NAME) == name)


def _all(scene, source):
    return [d["name"] for d in same_setup.find(scene, source)["same"]]


def _joint(scene, kind, objs, at, axis, name, follows="", **kw):
    joints.create(scene, kind, objs, Vector(at), Vector(axis), name=name,
                  **({} if objs else {"base": build.model_roots(scene)[0], "allow_empty": True, "stack": False}))
    if follows:
        joints.set_follows(scene, joints.find(scene, name), follows, **kw)
    return joints.find(scene, name)


# ---------------------------------------------------------------------------------------------------------------------
# which way
# ---------------------------------------------------------------------------------------------------------------------

def _chuck():
    r = G.Asm("CHUCK TEST")
    r.add(G.Part("CHUCK BODY", G.cyl(300, 100, (0, 0, 0)), GREY))
    r.add(G.Part("SCROLL", G.cyl(150, 40, (0, 0, -60)), BLUE))
    j = G.Asm("JAW.ASM")
    j.add(G.Part("JAW BASE", G.box(120, -30, 100, 140, 60, 30), STEEL))
    j.add(G.Part("JAW TOP", G.box(120, -25, 130, 60, 50, 50), STEEL))
    for k in range(4):
        r.add(j, G.Rot((0, 0, 1), 90.0 * k), instance=f"JAW {k + 1}")
    return r


def test_all_four_jaws_go_in(tmp_path):
    """Finding 4: JAW 3 went 2.5 mm outwards."""
    scene = _open(_chuck(), tmp_path)
    jaw = _asm(scene, "JAW 1")
    scroll = next(o for o in scene.objects if o.get(build.PROP_NAME) == "SCROLL")
    _joint(scene, "ROTATE", [scroll], (0, 0, 0), (0, 0, 1), "Scroll")
    j = _joint(scene, "SLIDE", [jaw], (0.2, 0, 0.1), (-1, 0, 0), "Jaw", "Scroll", ratio=10.0)
    j.use_limits, j.slide_min, j.slide_max = True, -0.001, 0.012
    r = same_setup.apply(scene, jaw, _all(scene, jaw))
    assert r["joints"] == 3 and not r.get("asked") and not r["unsure"]
    joints.set_value(joints.find(scene, "Scroll"), math.radians(90.0))
    _update()
    for k in range(4):
        a = math.radians(90.0 * k)
        t = _asm(scene, f"JAW {k + 1}").matrix_world.translation
        assert -(t.x * math.cos(a) + t.y * math.sin(a)) == pytest.approx(0.0025, abs=2e-6), k + 1
    for k in (2, 3, 4):
        c = joints.find(scene, f"Jaw (JAW {k})")
        assert (c.slide_min, c.slide_max) == pytest.approx((-0.001, 0.012))


PLACES = {"UNDER 1": G.T(0, 0, 0), "OVER": G.Rot((1, 0, 0), 180), "UNDER 2": G.T(1000, 0, 0) @ G.Rot((0, 0, 1), 180),
          "OVER 2": G.T(1000, 0, 0) @ G.Rot((0, 1, 0), 180), "BESIDE": G.T(2000, 0, 0) @ G.Rot((1, 0, 0), 90)}


ROLLS = math.degrees(1.0 / 100.0)      # ° per mm of cable: a roller of radius 100 mm (10 rad per metre)


def _cage():
    r = G.Asm("CAGE TEST")
    r.add(G.Part("CABLE", G.cyl(20, 5000, (-1500, 0, 0), (1, 0, 0)), GREY))
    a = G.Asm("GUIDE.ASM")
    a.add(G.Part("GUIDE STAND", G.box(-200, -250, -400, 400, 500, 30), BLUE))
    a.add(G.Part("GUIDE ROLLER", G.cyl(100, 400, (0, -200, -120), (0, 1, 0)), STEEL))
    a.add(G.Part("GUIDE FLAG", G.box(-10, 230, -300, 20, 10, 300), STEEL))
    for name, at in PLACES.items():
        r.add(a, at, instance=name)
    return r


@pytest.fixture(scope="module")
def cage_file(tmp_path_factory):
    return tmp_path_factory.mktemp("cage")


@pytest.fixture()
def cage(cage_file):
    scene = _open(_cage(), cage_file)
    top = _asm(scene, "UNDER 1")
    _joint(scene, "SLIDE", [], (0, 0, 0), (1, 0, 0), "Cable")
    j = _joint(scene, "ROTATE", [_part(scene, top, "GUIDE ROLLER")], (0, 0, -0.12), (0, 1, 0), "Roller", "Cable",
               ratio=ROLLS, offset_value=math.radians(20.0))
    j.use_limits, j.rot_min, j.rot_max = True, math.radians(-10.0), math.radians(90.0)
    return scene, top


def test_a_roller_over_beside_and_turned_round_runs_with_the_cable(cage):
    """Finding 5: the roller over the cable turned against it (−98 mm where the cable ran +10 mm)."""
    scene, top = cage
    r = same_setup.apply(scene, top, _all(scene, top))
    assert r["joints"] == 4 and not r.get("asked") and not r["unsure"]
    rolls = {n: _part(scene, _asm(scene, n), "GUIDE ROLLER") for n in PLACES}
    _update()
    before = {n: o.matrix_world.copy() for n, o in rolls.items()}
    joints.set_value(joints.find(scene, "Cable"), 0.001)
    _update()
    for n, o in rolls.items():
        c = before[n] @ Vector((0.0, 0.0, -0.12))                  # the roller's middle; the cable runs along X at 0
        touch = Vector((c.x, c.y * 0.02 / 0.12, c.z * 0.02 / 0.12))
        moved = o.matrix_world @ before[n].inverted() @ touch - touch
        assert moved.x == pytest.approx(0.001, abs=1e-5), n


def test_lowest_and_highest_swap_when_the_sign_flips(cage):
    """The suspected follower limits: the ratio changed sign, the limits stayed – the copy stopped at the wrong end."""
    scene, top = cage
    flag = _part(scene, top, "GUIDE FLAG")
    f = _joint(scene, "SLIDE", [flag], (0, 0.24, 0), (0, 0, 1), "Flag", "Roller", ratio=5.0)
    f.use_limits, f.slide_min, f.slide_max = True, -0.0005, 0.003
    same_setup.apply(scene, top, _all(scene, top))
    at = joints.find
    same, back = at(scene, "Roller (OVER)"), at(scene, "Roller (UNDER 2)")
    deg = math.radians
    assert same.couple_ratio == pytest.approx(ROLLS) and back.couple_ratio == pytest.approx(-ROLLS)
    assert (same.rot_min, same.rot_max) == pytest.approx((deg(-10), deg(90)), abs=1e-6)
    # seen from 20° (the cable at 0): −30° … +70° becomes −70° … +30°
    assert back.couple_offset_angle == pytest.approx(deg(20), abs=1e-6)
    assert (back.rot_min, back.rot_max) == pytest.approx((deg(-50), deg(50)), abs=1e-6)
    # both reach their limits at the same place of the cable
    for x in (deg(70) / 10.0, -deg(30) / 10.0):
        src = 10.0 * x + deg(20)
        cop = -10.0 * x + deg(20)
        assert min(abs(src - at(scene, "Roller").rot_min), abs(src - at(scene, "Roller").rot_max)) < 1e-5
        assert min(abs(cop - back.rot_min), abs(cop - back.rot_max)) < 1e-5
    # the flag that follows the roller inside: its own ratio stays, its limits swap round its value at the cable's 0
    fb = at(scene, "Flag (UNDER 2)")
    mid = 0.005 * 20.0 / 360.0
    assert fb.couple_ratio == pytest.approx(5.0)
    assert (fb.slide_min, fb.slide_max) == pytest.approx((2 * mid - 0.003, 2 * mid + 0.0005), abs=1e-7)
    fs = at(scene, "Flag (OVER)")
    assert (fs.slide_min, fs.slide_max) == pytest.approx((-0.0005, 0.003), abs=1e-7)


def test_a_table_is_turned_over(cage):
    scene, top = cage
    j = joints.find(scene, "Roller")
    joints.set_table(scene, j, "Cable", [-1.0, 0.0, 2.0], [-5.0, 0.5, 30.0], "test:Roller")
    j = joints.find(scene, "Roller")
    j.use_limits, j.rot_min, j.rot_max = True, -5.0, 30.0
    r = same_setup.apply(scene, top, _all(scene, top))
    xs, ys = joints.table_of(joints.find(scene, "Roller (UNDER 2)"))
    assert list(xs) == [-1.0, 0.0, 2.0] and list(ys) == pytest.approx([6.0, 0.5, -29.0])
    back = joints.find(scene, "Roller (UNDER 2)")
    assert (back.rot_min, back.rot_max) == pytest.approx((-29.0, 6.0))
    assert list(joints.table_of(joints.find(scene, "Roller (OVER)"))[1]) == pytest.approx([-5.0, 0.5, 30.0])
    assert not r["asked"]


def test_a_table_behind_a_joint_that_is_turned_is_named(cage):
    scene, top = cage
    _joint(scene, "SLIDE", [_part(scene, top, "GUIDE FLAG")], (0, 0.24, 0), (0, 0, 1), "Flag")
    joints.set_table(scene, joints.find(scene, "Flag"), "Roller", [0.0, 1.0], [0.0, 0.01], "test:Flag")
    r = same_setup.apply(scene, top, _all(scene, top))
    assert sorted(r["tables"]) == ["Flag (OVER 2)", "Flag (UNDER 2)"]
    assert any(x.startswith("Follows by a table, a curve or two joints made for the source's way") for x in same_setup.summary(r))


def _table_clamps():
    """Four clamps round a table that one cylinder along X works: how the ones at the sides are linked, no place says."""
    r = G.Asm("CLAMP TEST")
    r.add(G.Part("TABLE", G.box(-300, -300, -50, 600, 600, 50), GREY))
    r.add(G.Part("PUSHER", G.box(-50, -50, 100, 100, 100, 50), BLUE))
    a = G.Asm("CLAMP.ASM")
    a.add(G.Part("CLAMP BASE", G.box(300, -40, -50, 100, 80, 50), STEEL))
    a.add(G.Part("CLAMP SLIDE", G.box(260, -20, 0, 120, 40, 30), STEEL))
    for k in range(4):
        r.add(a, G.Rot((0, 0, 1), 90.0 * k), instance=f"CLAMP {k + 1}")
    return r


def test_what_cannot_be_known_is_asked_not_guessed(tmp_path):
    scene = _open(_table_clamps(), tmp_path)
    top = _asm(scene, "CLAMP 1")
    pusher = next(o for o in scene.objects if o.get(build.PROP_NAME) == "PUSHER")
    _joint(scene, "SLIDE", [pusher], (0, 0, 0), (1, 0, 0), "Push")
    j = _joint(scene, "SLIDE", [_part(scene, top, "CLAMP SLIDE")], (0.3, 0, 0), (-1, 0, 0), "Clamp", "Push", ratio=0.5)
    j.use_limits, j.slide_min, j.slide_max = True, 0.0, 0.03
    found = ops_copy.fill_same(bpy.context, top)
    rows = {r.label: r for r in bpy.context.window_manager.fresing_same}
    assert {n: r.asked for n, r in rows.items()} == {"CLAMP 2": True, "CLAMP 3": False, "CLAMP 4": True}
    assert found["asked"] == ["Clamp"] and rows["CLAMP 2"].way == "ASK"
    # answered for one, left open for the other: that one is named
    rows["CLAMP 2"].way = "OTHER"
    assert bpy.ops.fresing.use_setup_on(source=top.name) == {"FINISHED"}
    r = same_setup.LAST["apply"]
    assert r["asked"] == ["Clamp (CLAMP 4)"]
    assert "cannot be known" in scene.fresing.last_message and "Clamp (CLAMP 4)" in scene.fresing.last_message
    two, three, four = (joints.find(scene, f"Clamp (CLAMP {k})") for k in (2, 3, 4))
    assert [round(x.couple_ratio, 6) for x in (two, three, four)] == [-0.5, -0.5, 0.5]
    assert (two.slide_min, two.slide_max) == pytest.approx((-0.03, 0.0))
    assert (four.slide_min, four.slide_max) == pytest.approx((0.0, 0.03))


# ---------------------------------------------------------------------------------------------------------------------
# which are the same, what is on it already
# ---------------------------------------------------------------------------------------------------------------------

def _door(hand):
    s = 1 if hand == "LH" else -1
    a = G.Asm(f"DOOR {hand}.ASM")
    a.add(G.Part(f"LEAF {hand}", G.fuse(G.box(-400, -20, 0, 800, 20, 1000), G.cyl(15, 60, (-400 * s, -20, 100)),
                                        G.cyl(15, 60, (-400 * s, -20, 840))), BLUE))
    a.add(G.Part("HANDLE", G.box(-10, -60, 480, 20, 40, 40), STEEL))
    return a


def test_a_mirrored_door_is_named_not_listed(tmp_path):
    """Finding 19: a right-hand door with the same counts and size was listed as the same – and hinged at its handle."""
    r = G.Asm("CABINET TEST")
    r.add(G.Part("CABINET", G.box(-900, 0, 0, 1800, 500, 1000), GREY))
    r.add(_door("LH"), G.T(-450, 0, 0), instance="LEFT")
    r.add(_door("RH"), G.T(450, 0, 0), instance="RIGHT")
    r.add(_door("LH"), G.T(2000, 0, 0), instance="LEFT 2")
    scene = _open(r, tmp_path)
    f = same_setup.find(scene, _asm(scene, "LEFT"))
    assert [d["label"] for d in f["same"]] == ["LEFT 2"]
    assert f["not_same"] == [("RIGHT", "'LEAF LH' is mirrored there")]


def _units(n=2):
    r = G.Asm("HOSE UNITS")
    r.add(G.Part("PLATE", G.box(-500, -500, -20, 1500 * n + 500, 1000, 20), GREY))
    a = G.Asm("UNIT.ASM")
    a.add(G.Part("BLOCK A", G.box(-200, -50, 0, 100, 100, 100), BLUE))
    a.add(G.Part("BLOCK B", G.box(500, -50, 0, 100, 100, 100), BLUE))
    a.add(G.Part("HYDRAULIC HOSE", G.cyl(12, 600, (-100, 0, 50), (1, 0, 0)), (0.05, 0.05, 0.05)))
    for k in range(n):
        r.add(a, G.T(1500 * k, 0, 0), instance=f"UNIT {k + 1}")
    return r


def test_twice_does_not_give_two_hoses(tmp_path):
    scene = _open(_units(), tmp_path)
    u1 = _asm(scene, "UNIT 1")
    flex.add_hose(scene, _part(scene, u1, "HYDRAULIC HOSE"))
    names = _all(scene, u1)
    assert len(names) == 1
    assert bpy.ops.fresing.use_setup_on(source=u1.name, targets=names[0]) == {"FINISHED"}
    assert len(scene.fresing.flex) == 2
    f = same_setup.find(scene, u1)
    assert not f["same"] and f["busy"] == [("UNIT 2", "hose 'HYDRAULIC HOSE (UNIT 2)' is on it already")]
    assert bpy.ops.fresing.use_setup_on(source=u1.name, targets=names[0]) == {"CANCELLED"}
    assert len(scene.fresing.flex) == 2


# ---------------------------------------------------------------------------------------------------------------------
# many copies
# ---------------------------------------------------------------------------------------------------------------------

def _sets(n):
    r = G.Asm("ROW TEST")
    a = G.Asm("SET.ASM")
    a.add(G.Part("SET BASE", G.box(-50, -50, 0, 100, 100, 20), GREY))
    a.add(G.Part("SET ARM", G.box(-10, -10, 20, 80, 20, 10), STEEL))
    for k in range(n):
        r.add(a, G.T(200 * k, 0, 0), instance=f"SET {k + 1:02d}")
    return r


def test_many_go_in_lots_and_a_stop_leaves_whole_ones(tmp_path, monkeypatch):
    """499 copies took 26 s without a word, 19 of them showing every new joint."""
    scene = _open(_sets(41), tmp_path)
    top = _asm(scene, "SET 01")
    _joint(scene, "ROTATE", [_part(scene, top, "SET ARM")], (0, 0, 0.02), (0, 0, 1), "Arm")
    shown = []
    real = joint_show.show
    monkeypatch.setattr(joint_show, "show", lambda *a, **k: (shown.append(a), real(*a, **k))[1])
    read = []
    points = same_setup._points
    monkeypatch.setattr(same_setup, "_points", lambda me: (read.append(me.name), points(me))[1])
    names = _all(scene, top)
    assert len(names) == 40 and len(read) == 2, "a shape is read once, however many copies stand there"
    monkeypatch.setattr(same_setup, "CHUNK_S", 0.0)              # the smallest lots
    steps = same_setup.apply_steps(scene, top, names)
    done = []
    for r in steps:
        done.append((r["done"], len(scene.fresing.joints) - 1))
        if len(done) == 3:
            break
    steps.close()
    same_setup.finish(scene, r)
    assert [a for a, _b in done] == [8, 12, 16] and all(a == b for a, b in done), done
    assert len(shown) <= 3, "each new joint was shown"
    assert all(joints.is_valid(j) for j in scene.fresing.joints)
    f = same_setup.find(scene, top)
    assert len(f["busy"]) == 16 and len(f["same"]) == 24
    # the rest: Use this set-up on… goes on where it stopped
    assert bpy.ops.fresing.use_setup_on(source=top.name, targets="\n".join(d["name"] for d in f["same"])) == {"FINISHED"}
    assert len(scene.fresing.joints) == 41 and len({j.name for j in scene.fresing.joints}) == 41
    _update()
    for k in (2, 17, 41):
        got = joints.find(scene, f"Arm (SET {k:02d})").frame.matrix_world
        want = Matrix.Translation((0.2 * (k - 1), 0.0, 0.0)) @ joints.find(scene, "Arm").frame.matrix_world
        assert max(abs(got[a][b] - want[a][b]) for a in range(3) for b in range(4)) < 1e-5, k
