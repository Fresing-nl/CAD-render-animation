"""Lift a cable over, in Blender without a window (task 0870d): the set-up by clicks, Build, what is drawn, Stop, a reopened project, a
copy of the step, refusals in words. The sums: tests/test_lift_over.py; the clicks in a window: tools/ui_test_cable_lift.py."""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, cable_lift as CB, cable_lift_example as EX, joints, lifting,  # noqa: E402
                                    ops_motion, paths, paths_ground as PG, workspaces)
from fresing_render.core import cable_lift as CL, lift_over as LO  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")
_KEPT = {}


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    """The example set up, and built: two project files, made once."""
    if not _KEPT:
        folder = tmp_path_factory.mktemp("lift")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, EX.MODEL), quality="draft") == {"FINISHED"}
        scene = bpy.context.scene
        workspaces.switch(scene, "All functions")
        machine = build.model_roots(scene)[0]
        rack, crane = EX.place(bpy.context)
        _KEPT["got"] = EX.set_up_test(scene, machine, rack, crane, short=True)["lift"]
        _KEPT["message"] = scene.fresing.last_message
        _KEPT["set up"] = str(folder / "set_up.blend")
        bpy.ops.wm.save_as_mainfile(filepath=_KEPT["set up"])
        _KEPT["warnings"] = animation.bake(scene, scene.fresing.animations[EX.ANIMATION])["warnings"]
        _KEPT["film"] = str(folder / "film.blend")
        bpy.ops.wm.save_as_mainfile(filepath=_KEPT["film"])
    return _KEPT


def opened(files, which="set up"):
    bpy.ops.wm.open_mainfile(filepath=files[which])
    scene = bpy.context.scene
    return scene, CB.sets(scene)[0], scene.fresing.animations[EX.ANIMATION]


def drawn_line(scene, it):
    """The middle line of a cable's drawn tube at the frame shown, as (n, 3) world."""
    dg = bpy.context.evaluated_depsgraph_get()
    ob = it.part.evaluated_get(dg)
    me = ob.to_mesh()
    co = np.empty(3 * len(me.vertices), np.float32)
    me.vertices.foreach_get("co", co)
    ob.to_mesh_clear()
    m = np.array(it.part.matrix_world)
    n = len(PG.pack_of(scene, it).at(scene.frame_current - 1)[0])
    return (co.reshape(-1, 3)[:n * paths.SIDES] @ m[:3, :3].T + m[:3, 3]).reshape(n, paths.SIDES, 3).mean(axis=1)


def test_set_up_by_clicks(files):
    scene, item, a = opened(files)
    assert [r.name for r in item.rows] == ["Cable 1", "Cable 2", "Cable 3"]            # the farthest quadrant first
    assert [r.part.get(build.PROP_NAME)[:9] for r in item.rows] == ["CABLE 120", "CABLE 60", "CABLE 120"]
    assert CB.crane_of(scene, item).name.startswith("AT-40") and CB.problem(scene, item) == ""
    b = a.blocks[0]
    assert b.kind == "CABLE_LIFT" and animation.block_label(b) == "Lift 3 cables over"
    assert b.duration == pytest.approx(CB.seconds(item), abs=1e-3) and a.blocks[1].start == pytest.approx(b.duration, abs=0.01)
    assert PG.lays(scene)[0].behind == 0.0 and "'Lies behind'" in files["message"]
    item.rows[1].lift = 9.0                                                            # a time changed: the step and the next one follow
    assert b.duration == pytest.approx(CB.seconds(item), abs=1e-3) and a.blocks[1].start == pytest.approx(b.duration, abs=0.01)


def test_the_loose_ends_on_the_rack_and_in_the_air(files):
    """Owner, 26 Dec 2026: straight on the rack, ends in line, never dragged sideways off it, no sharp bend at a sling, a soft swing."""
    scene, item, _a = opened(files)
    work = CB.work_out(scene, item, 25.0)
    films = CB.films_of(scene, item, work, 25.0)
    tips = np.array([st.line[-1] for st in work.starts])
    assert np.ptp(tips[:, 0]) < 0.12
    for i, (st, one) in enumerate(zip(work.starts, films)):
        s, f, lane = CL.metres(st.line), one.film, EX.LANES[i][3]
        out = s[-1] - st.rack[1]
        assert 0.3 < out < 0.65 and np.abs(st.line[s > st.rack[0]][:, 1:] - st.line[-1, 1:]).max() < 0.01
        pts, rack = one.all(), [k for k, sup in enumerate(f.supports) if "rack" in sup.name]
        on = [k for k in range(len(pts)) if pts[k, -1, 2] < 1.0 + 1.5 * f.radius and pts[k, -1, 0] < 0.0]
        assert len(on) > 25 and np.abs(pts[on, -1, 1] - lane).max() < 0.05                       # it stays in its lane on the rack
        far = max(lf.at for lf in f.lifts)
        smooth = np.stack([CL.Film._smooth(p, np.arange(4) / 4.0).reshape(-1, 3) for p in pts])
        loose = np.repeat(f.s[:-1], 4) > far
        others = [k for k, sup in enumerate(f.supports) if isinstance(sup.body, CL.Rope)]
        assert len(others) == 2 and any(isinstance(f.supports[k].body, LO.Plank) for k in rack)
        for j in rack + others:                                                             # (owner, 28 Dec: 46 mm through a trestle before)
            d = f._ask(j, smooth.reshape(-1, 3), 0.5)[0].reshape(smooth.shape[:2]) - f.radius
            assert d[:, loose].min() > -0.002, (i, f.supports[j].name, int(d[:, loose].min(axis=1).argmin()))
        for k in range(f.lifts[0].take, f.lifts[0].let_go, 5):
            assert CL.bend_radii(pts[k])[f.s[1:-1] > far - 0.5].min() > 0.9 * work.bends[i], (i, k)
        jerk = np.linalg.norm(np.diff(pts[:, -1], 2, axis=0), axis=1).max() * 625.0
        assert jerk < 60.0, (i, jerk)                                                       # m/s2 (157 before)
        kept, one._all, one._swing = pts, None, lambda line: None
        still = one.all()
        sway = np.linalg.norm(kept - still, axis=2)
        assert sway[:, f.s <= far].max() < 1e-9 and 0.02 < sway.max() <= LO.MOST_SWAY + 0.02
        long_ = np.linalg.norm(np.diff(kept, axis=1), axis=2).sum(axis=1) - np.linalg.norm(np.diff(still, axis=1), axis=2).sum(axis=1)
        assert np.abs(long_).max() < 1e-6
        CB.forget()


def test_the_film(files):
    assert files["warnings"] == []
    scene, item, _a = opened(files, "film")
    got = EX.test_check(scene)
    assert got["cables"] == 3 and got["off"] < 0.002 and got["seam"] < 0.02 and 6.0 < got["high"] < 7.5
    caps = [o for o in CB.gear_of(scene) if o.name.startswith("FR cable end")]
    legs = [o for o in CB.gear_of(scene) if o not in caps]
    assert len(caps) == 3
    for o in caps:                                                                    # closed, its faces outwards
        me = o.data
        v = np.array([p.center[:] for p in me.polygons])
        n = np.array([p.normal[:] for p in me.polygons])
        side = np.abs(n[:, 0]) < 0.5
        assert ((v * (0.0, 1.0, 1.0) * n).sum(axis=1)[side] > 0.0).all() and (n[~side & (v[:, 0] > 0.0)][:, 0] > 0.0).all()
    assert len(legs) == 8                                                             # two empty slings, two for each cable
    for f in (1, int(item.rows[0].until) - 60, int(item.rows[2].until) - 60, scene.frame_end):
        scene.frame_set(f)
        assert sum(not o.hide_render for o in legs) == 2, f
        assert all(r.part.hide_render for r in item.rows)                             # the cables of the rack are the lifted ones now
        for r in item.rows:
            it = paths.find(scene, r.name)
            want = PG.pack_of(scene, it).at(f - 1)[0]
            assert np.abs(drawn_line(scene, it) - want).max() < 0.002, (f, r.name)
            cap = next(o for o in caps if o[CB.CABLE] == r.name)
            assert cap.hide_render == (f >= int(r.until))
            if not cap.hide_render:
                assert np.linalg.norm(np.array(cap.matrix_world.translation) - want[-1]) < 0.03, (f, r.name)
    # as long at every picture: a lifted cable is no longer and no shorter than before
    it = paths.find(scene, "Cable 2")
    long_ = [np.linalg.norm(np.diff(PG.pack_of(scene, it).at(f)[0], axis=0), axis=1).sum() for f in range(0, int(item.rows[1].until), 40)]
    assert np.ptp(long_) < 0.03


def test_an_opened_project_keeps_the_lift(files):
    scene, item, _a = opened(files, "film")
    CB.forget()
    f = int(item.rows[1].until) - 60
    was = {r.name: np.array(PG.pack_of(scene, paths.find(scene, r.name)).at(f)[0]) for r in item.rows}
    PG.rebuild(scene, PG.lays(scene)[0])                                              # only the cables are worked out again
    for name, line in was.items():
        assert np.abs(PG.pack_of(scene, paths.find(scene, name)).at(f)[0] - line).max() < 1e-4
    paths.find(scene, "Cable 2").name = "Data line"
    assert [r.name for r in item.rows] == ["Cable 1", "Data line", "Cable 3"]
    PG.lays(scene)[0].gap = 0.03                                                       # now they lie elsewhere in the guide
    assert any("press Build & play again" in r.problem for r in item.rows)


def test_stop_puts_everything_back(files):
    scene, item, a = opened(files, "film")
    animation.clear_keys(scene)
    assert not CB.gear_of(scene) and not any(r.part.hide_render or r.part.hide_viewport for r in item.rows)
    assert not any(r.until for r in item.rows)
    crane = CB.crane_of(scene, item)
    assert all(abs(v) < 1e-6 or n for n, v in lifting.values(scene, crane).items())
    top = PG.shape_now(scene, paths.find(scene, "Cable 1"))[0][:, 2].max()
    assert top == pytest.approx(4.76, abs=0.05)                                        # it lies over its quadrant


def test_the_machine_drives_too_early(files):
    scene, item, a = opened(files)
    a.blocks.move(1, 0)                                                               # the drive first
    for b in a.blocks:
        b.start_rule = "AFTER"
    animation.resolve_times(a)
    for r in item.rows:
        r.fetch, r.lift = 1.5, 3.5
    said = animation.bake(scene, a)["warnings"]
    assert sum("is not lifted over" in w and "put this step before" in w for w in said) == 3
    assert item.rows[0].problem
    scene.frame_set(int(item.rows[0].until) - 40)                                      # no sling holds nothing, and the rack keeps its cables
    assert not [o.name for o in CB.gear_of(scene) if CB.CABLE in o and not o.hide_render]
    assert not any(r.part.hide_render or r.part.hide_viewport for r in item.rows)
    assert all(not CB.rack_names(scene, paths.find(scene, r.name)) for r in item.rows)


def test_a_lifted_cable_goes_over_those_that_wait(files):
    scene, item, _a = opened(files, "film")
    its = [paths.find(scene, r.name) for r in item.rows]
    packs = [PG.pack_of(scene, it) for it in its]
    for f in range(100, int(item.rows[1].until), 12):
        lines = []
        for p in packs:
            line, s = p.at(f)
            lines.append(LO.at(line, s, np.arange(s[-1] - 40.0, s[-1], 0.05)))
        for i in range(3):
            for j in range(i):
                a = lines[i][lines[i][:, 0] > 5.0]                                     # (in the guide they lie close and cross)
                gap = CL.Rope(lines[j], 0.5 * its[j].diameter).distance(a)[0].min() - 0.5 * its[i].diameter
                assert gap > -0.012, (f, item.rows[j].name, item.rows[i].name)


def test_a_changed_setting_makes_the_film_old(files):
    scene, item, a = opened(files, "film")
    assert not animation.is_stale(scene)
    item.rows[1].clear += 0.5
    assert animation.is_stale(scene)


def test_on_a_moving_ship_it_is_said(files):
    scene, item, a = opened(files)
    scene.fresing.background = "DECK"
    scene.fresing.vessel.enabled = True
    bpy.context.view_layer.update()
    assert "Vessel motion" in CB.problem(scene, item)
    scene.fresing.vessel.enabled = False
    assert CB.problem(scene, item) == ""


def test_a_grip_and_an_undrawn_cable(files):
    """A cable grip; and a rack without drawn cables: the rack itself is clicked."""
    scene, item, a = opened(files)
    while len(item.rows) > 1:
        CB.remove_row(scene, item, 1)
    item.rows[0].part.hide_viewport = item.rows[0].part.hide_render = True             # (as if the file had no cables)
    item.rows[0].part = None
    item.rows[0].spot = CB._to_rack(item.rack, (3.5, -4.1, 1.0))
    item.gear = "GRIP"
    CB.propose(scene, item)
    said = animation.bake(scene, a)["warnings"]
    assert not [w for w in said if "Lift" in w], said
    f = int(item.rows[0].until) - 60
    scene.frame_set(f)
    shown = [o for o in CB.gear_of(scene) if not o.hide_render]
    assert sorted(o.name for o in shown) == ["FR cable end 1", "FR cable grip 1", "FR grip rope"]
    from fresing_render.blender import cable_looks as CK
    assert next(o for o in shown if o.name == "FR grip rope")[CK.LOOK][1:3], "the rope has no strands (task 0825b)"
    grip = np.array(next(o for o in shown if "cable grip" in o.name).matrix_world)
    line = PG.pack_of(scene, paths.find(scene, "Cable 1")).at(f - 1)[0]
    d = np.diff(line, axis=0)
    t = np.clip(((grip[:3, 3] - line[:-1]) * d).sum(axis=1) / (d * d).sum(axis=1), 0, 1)
    off = np.linalg.norm(line[:-1] + t[:, None] * d - grip[:3, 3], axis=1)
    k = int(off.argmin())
    assert off[k] < 0.03 and abs(grip[:3, 0] @ d[k]) / np.linalg.norm(d[k]) > 0.99    # it sits on the cable, along it


def test_what_cannot_be_is_said_and_leaves_nothing(files):
    scene, item, a = opened(files)
    steps, n = len(a.blocks), len(CB.sets(scene))
    rack, crane = item.rack, CB.crane_of(scene, item)
    quad = EX.G.wheel(scene, 0.52)
    top = tuple(np.array(quad.matrix_world.translation) + (0, 0, 2))
    cad = item.rows[0].part
    with pytest.raises(CB.CableLiftError, match="belongs to no crane"):
        CB.crane_at(scene, quad)
    free = EX.G.wheel(scene, 1.04)
    with pytest.raises(CB.CableLiftError, match="No cable runs over"):
        CB.add(scene, (cad, (3.5, -4.1, 1.1)), rack, crane, (free, (3.6, 1.04, 4.7)))
    with pytest.raises(CB.CableLiftError, match="Every cable over a quadrant is lifted already"):
        CB.add_next(scene, item, (cad, (3.5, -4.1, 1.1)))
    with pytest.raises(CB.CableLiftError, match="already"):                              # another step lifts it
        CB.add(scene, (cad, (3.5, -4.1, 1.1)), rack, crane, (quad, top))
    item = CB.sets(scene)[0]                                                           # (a new set moved it in memory)
    CB.remove_row(scene, item, next(i for i, r in enumerate(item.rows) if r.name == CB.quadrant_cable(scene, quad, top).name))
    lifting.place_at(crane, (60.0, -60.0, 0.0), 0.0)
    bpy.context.view_layer.update()
    with pytest.raises(CB.CableLiftError, match="does not get to"):
        CB.add(scene, (cad, (3.5, -4.1, 1.1)), rack, crane, (quad, top))
    with pytest.raises(CB.CableLiftError, match="belongs to the machine"):               # wrong clicks
        CB.add(scene, (quad, top), rack, crane, (quad, top))
    with pytest.raises(CB.CableLiftError, match="does not lie on"):
        CB.add(scene, (cad, (3.5, -4.1, 1.1)), EX.G.named(scene, "POWER UNIT"), crane, (quad, top))
    with pytest.raises(CB.CableLiftError, match="not a rack"):
        CB.rack_at(scene, EX.G.named(scene, "CABLE GUIDE"))
    assert len(a.blocks) == steps and len(CB.sets(scene)) == n
    said = animation.bake(scene, a)["warnings"]                                        # and at Build
    assert any("does not get to" in w for w in said) and not CB.gear_of(scene)


def test_copy_and_removal_of_the_step(files):
    scene, item, a = opened(files)
    a.blocks_index = 0
    bpy.ops.fresing.block_duplicate()
    assert len(CB.sets(scene)) == 2 and a.blocks[a.blocks_index].cable_lift != a.blocks[0].cable_lift
    dup = CB.get(scene, a.blocks[a.blocks_index].cable_lift)
    assert [r.name for r in dup.rows] == [r.name for r in CB.sets(scene)[0].rows] and dup.rows[1].part is not None
    assert "already" in CB.problem(scene, dup) and CB.problem(scene, CB.sets(scene)[0]) == ""         # a cable is lifted once
    bpy.ops.fresing.block_remove()
    assert len(CB.sets(scene)) == 1 and CB.step_of(scene, CB.sets(scene)[0])[1] is not None
    i = scene.fresing.cables.find("Cable 3")
    scene.fresing.cables_index = i
    bpy.ops.fresing.cable_remove()
    assert "Cable 3" in CB.problem(scene, CB.sets(scene)[0])
    CB.remove_row(scene, CB.sets(scene)[0], 2)
    assert CB.problem(scene, CB.sets(scene)[0]) == ""


def test_the_number_of_the_step_is_its_own():
    from fresing_render.blender import steps
    k = steps.get("CABLE_LIFT")
    assert k.number == 22 and ops_motion is not None and LO.MOST == 8 and joints is not None


def test_clash_between_lift_points(files):
    """0942a, finding 1: the same 100 mm cube across Cable 2, at a sample and half a step away."""
    from mathutils.bvhtree import BVHTree
    from fresing_render.blender import clash

    scene, _, _ = opened(files, "film")
    scene.frame_start = scene.frame_end = 464
    scene.frame_set(464)
    clash.settings(scene).check_hoses = True
    cable = paths.find(scene, "Cable 2").part

    def surface(ob):
        obj = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return BVHTree.FromPolygons([obj.matrix_world @ v.co for v in obj.data.vertices],
                                    [p.vertices[:] for p in obj.data.polygons])

    tube = surface(cable)
    found = []
    bpy.ops.mesh.primitive_cube_add(size=0.1)
    box = bpy.context.object
    box[build.PROP_KIND] = "part"
    box[build.PROP_NAME] = "Test block"
    for point in [(5.44933, -0.01595, 4.37665), (5.34247, -0.01282, 4.51767)]:
        box.location = point
        bpy.context.view_layer.update()
        assert tube.overlap(surface(box))
        check = clash.check(scene, depth=0.001, near=0.0, store=False)
        found.append(sum(r.kind == "CLASH" and r.names == (cable.name, box.name) for r in check.rows))
    assert found == [1, 1]
    # The same tick also gates the ground cable while it is being lifted (1006c).
    c = clash.settings(scene)
    c.check_hoses = False
    rows = clash.check(scene, depth=0.001, near=0.0, store=False).rows
    assert not any(r.names == (cable.name, box.name) for r in rows)
    words = c.bl_rna.properties["check_hoses"].description
    assert "ground" in words and "Build" in words


def test_small_cube_along_lifted_and_laid_cable(files):
    """At each of 200 places check a 2 mm bite, exact contact and 20 mm of air. Only the bite exceeds 1 mm."""
    from fresing_render.blender import clash
    from fresing_render.core.clash import Motion

    scene, lift, _ = opened(files, "film")
    lay = PG.lays(scene)[0]
    cables = PG._usable(scene, lay)
    places, first = PG._stored(scene, lay, cables)
    middle = PG._solve(scene, lay, cables, places, True).cables[1].middle
    cable = cables[1]
    pack = PG.pack_of(scene, cable)
    until = int(lift.rows[1].until)
    frames = np.r_[until - 100:until, scene.frame_end - 99:scene.frame_end + 1]

    # Supply the part poses directly to the cable check. The cube face is parallel to the drawn segment.
    check = clash.Check(scene, depth=0.001, near=0.010)
    check.times = frames
    check.names = []
    for _ in range(3):
        bpy.ops.mesh.primitive_cube_add(size=0.05)
        check.names.append(bpy.context.object.name)
    check.hi = np.full((3, 3), 0.025)
    check.lo = -check.hi
    check.vis = np.ones((len(frames), 3), bool)
    mats = np.tile(np.eye(4), (len(frames), 3, 1, 1))
    rng = np.random.default_rng(948)
    for i, frame in enumerate(frames):
        f = frame - first
        p = pack.at(f)[0] if frame < until else middle[f]
        lengths = np.linalg.norm(np.diff(p, axis=0), axis=1)
        j = rng.choice(np.flatnonzero(lengths > 0.08))
        point = p[j] + rng.uniform(0.35, 0.65) * (p[j + 1] - p[j])
        x = (p[j + 1] - p[j]) / lengths[j]
        z = np.cross(x, [0, 1, 0])
        z /= np.linalg.norm(z)
        y = np.cross(z, x)
        mats[i, :, :3, :3] = np.stack((x, y, z), axis=1)
        offsets = 0.025 + cable.diameter / 2 + np.array([-0.002, 0.0, 0.020])
        mats[i, :, :3, 3] = point + offsets[:, None] * y
    check.mats = Motion.of(mats)
    rows = [r for r in PG.clash_rows(check) if r.names[0] == cable.part.name]
    seen = {(r.names[1], h.t): r.kind for r in rows for h in r.hits}
    assert seen == {(name, f): kind for name, kind in zip(check.names, ("CLASH", "NEAR")) for f in frames}


def _pick(scene, item, source, dest, step=None):
    wheel = EX.G.wheel(scene, EX.LANES[dest][0])
    return CB.add(scene, EX.click(scene, item.rack, EX.LANES[source]), item.rack, CB.crane_of(scene, item),
                  (wheel, tuple(np.array(wheel.matrix_world.translation) + (0, 0, 2))), step)


@pytest.mark.parametrize("far", [False, True])
def test_0972_refused_replacement(files, far):
    scene, item, a = opened(files)
    lay = PG.lays(scene)[0]
    lay.behind = 4
    name = item.name
    if far:
        lifting.place_at(CB.crane_of(scene, item), (60, -60, 0), 0)
        bpy.context.view_layer.update()
    with pytest.raises(CB.CableLiftError, match="does not get to" if far else "does not lie on"):
        if far:
            _pick(scene, item, 0, 0, (a, a.blocks[0]))
        else:
            CB.add(scene, EX.click(scene, item.rack, EX.LANES[0]), EX.G.named(scene, "POWER UNIT"), CB.crane_of(scene, item),
                   (EX.G.wheel(scene, 0.52), (3.6, 0.52, 4.7)), (a, a.blocks[0]))
    CB.tidy(scene)
    assert (a.blocks[0].cable_lift, lay.behind, len(CB.sets(scene))) == (name, 4, 1)
    assert [r.name for r in CB.get(scene, name).rows] == ["Cable 1", "Cable 2", "Cable 3"]


def test_0972_missing_cable(files):
    scene, item, a = opened(files)
    CB.remove_row(scene, item, 2)
    scene.fresing.cables_index = scene.fresing.cables.find("Cable 1")
    bpy.ops.fresing.cable_remove()
    with pytest.raises(CB.CableLiftError, match="Cable 1"):
        CB.add_next(scene, item, (EX.part(scene, item.rack, "RACK FRAME"), (2.6, -5.1, 1)))
    assert len(item.rows) == 2


def test_0972_no_weight(files):
    from fresing_render.core import lifting as core
    scene, item, a = opened(files, "film")
    crane = CB.crane_of(scene, item)
    crane.counterweight, crane.spread_from_pose, crane.outriggers = 8, False, 6
    for frame in (185, 215):
        scene.frame_set(frame)
        ro = lifting.readout(scene, crane)
        lp = lifting.line_pull(scene, crane, ro.gross)
        assert ro.status == lp.status == core.NOT_CHECKED, (frame, ro.words, ro.gross, ro.capacity, lp.status)
        assert ro.gross is None and ro.use is None
        assert lifting.line_pull(scene, crane, 450.0).status == core.OK  # a separate plan with its own gross
        assert "cable's weight not in it" in ro.words and "cable's weight not in it" in lp.details["why"]


def test_0972_scale(files):
    scene, item, a = opened(files)
    while len(item.rows) > 1:
        CB.remove_row(scene, item, 1)
    for b in list(a.blocks)[1:]:
        b.enabled = False
    root = build.model_root_of(PG.lays(scene)[0].guide)
    root.scale *= 1.1
    bpy.context.view_layer.update()
    CB.add_next(scene, item, EX.click(scene, item.rack, EX.LANES[1]))
    warnings = animation.bake(scene, a)["warnings"]
    heights = []
    for r in item.rows:
        scene.frame_set(r.until)
        heights.append(drawn_line(scene, paths.find(scene, r.name))[:, 2].max())
    assert heights == pytest.approx([5.23, 5.20], abs=0.003), warnings


def test_0972_disabled_rack(files):
    from fresing_render.blender import clash
    scene, item, a = opened(files)
    bpy.ops.mesh.primitive_cube_add(size=0.5, location=(3.755, -3.292, 6.288))
    box = bpy.context.object
    box[build.PROP_KIND], box[build.PROP_NAME] = "part", "Block"
    a.blocks_index = 0
    bpy.ops.fresing.block_duplicate()
    copy = a.blocks[a.blocks_index]
    copy.enabled = False
    CB.get(scene, copy.cable_lift).rack = box
    animation.bake(scene, a)
    scene.frame_start = scene.frame_end = 185
    scene.frame_set(185)
    clash.settings(scene).check_hoses = True
    cable = paths.find(scene, "Cable 1")
    skip = CB.rack_names(scene, cable)
    assert CB.sets(scene)[0].rows[0].part.name in skip and box.name not in skip
    check = clash.check(scene, depth=0.001, near=0.0, store=False)
    assert any(r.kind == "CLASH" and r.names == (cable.part.name, box.name) for r in check.rows)


def test_0972_same_source(files):
    scene, item, a = opened(files)
    while len(item.rows) > 1:
        CB.remove_row(scene, item, 1)
    for b in list(a.blocks)[1:]:
        b.enabled = False
    with pytest.raises(CB.CableLiftError, match="already"):
        _pick(scene, item, 0, 2)


def test_0972_reserved_destination(files):
    scene, item, a = opened(files)
    while len(item.rows) > 1:
        CB.remove_row(scene, item, 1)
    a.blocks_index = 0
    bpy.ops.fresing.block_duplicate()
    b = a.blocks[a.blocks_index]
    _pick(scene, CB.get(scene, b.cable_lift), 1, 1, (a, b))
    CB.tidy(scene)
    item = CB.get(scene, a.blocks[0].cable_lift)
    row, _ = CB.add_next(scene, item, EX.click(scene, item.rack, EX.LANES[2]))
    assert row.name == "Cable 3"
    assert not CB.problem(scene, CB.get(scene, b.cable_lift))


def test_0972_order(files):
    scene, item, a = opened(files)
    a.blocks_index = item.rows_index = 0
    assert bpy.ops.fresing.cable_lift_order(up=False) == {"FINISHED"}
    assert a.blocks[0].duration == pytest.approx(CB.seconds(item), abs=0.001)
    assert a.blocks[1].start == pytest.approx(CB.seconds(item), abs=0.01)


@pytest.mark.parametrize("gear", ["ONE", "TWO", "GRIP"])
def test_0972_hanging_load(files, gear):
    from fresing_render.core import lifting as core
    scene, item, a = opened(files)
    while len(item.rows) > 1:
        CB.remove_row(scene, item, 1)
    item.gear = gear
    crane = CB.crane_of(scene, item)
    crane.counterweight, crane.spread_from_pose, crane.outriggers = 8, False, 6
    cable = paths.find(scene, "Cable 1")
    animation.bake(scene, a)
    scene.frame_set(185)
    unknown = lifting.readout(scene, crane)
    assert unknown.status == core.NOT_CHECKED and unknown.use is None
    assert lifting.line_pull(scene, crane, unknown.gross).status == core.NOT_CHECKED
    cable.sea_weight = 10
    ro = lifting.readout(scene, crane)
    line = PG.pack_of(scene, cable).at(184)[0]
    # At the top of the lift the cable runs from the ground to the free tip, clear of the rack and quadrant.
    off = np.flatnonzero(line[:, 2] <= 0.06 + CB.RESTS)[-1]
    length = CL.metres(line[off:])[-1]
    dry = 10 + 1025 * np.pi * 0.06 ** 2
    assert ro.load == pytest.approx(length * dry, rel=0.01)
    assert ro.rigging == pytest.approx({"ONE": 1.35, "TWO": 2.7, "GRIP": 21.38}[gear], abs=0.01)
    assert ro.gross == pytest.approx(450 + ro.load + ro.rigging)
    assert ro.use == pytest.approx(ro.gross / 12800)
    assert lifting.line_pull(scene, crane, ro.gross).inputs["gross"] == ro.gross
    scene.frame_set(215)
    later = lifting.readout(scene, crane)
    assert later.capacity == 8620 and later.load > 0
    scene.frame_set(185)
    cable.sea_weight = 3000
    heavy = lifting.readout(scene, crane)
    assert heavy.status == core.RED and heavy.use > 1
    assert lifting.line_pull(scene, crane, heavy.gross).status == core.RED
    cable.sea_weight = 0
    assert lifting.readout(scene, crane).status == core.NOT_CHECKED
    scene.frame_set(1)
    assert lifting.readout(scene, crane).gross == 450
    scene.frame_set(item.rows[0].until)
    assert lifting.readout(scene, crane).gross == 450


def test_0972_unreadable_groove(files):
    scene, item, a = opened(files)
    root = build.model_root_of(PG.lays(scene)[0].guide)
    root.scale.z *= 1.1
    bpy.context.view_layer.update()
    with pytest.raises(CB.CableLiftError, match="click its groove again"):
        CB.work_out(scene, item, 25.0)
    assert any("click its groove again" in w for w in animation.bake(scene, a)["warnings"])
    assert not CB.gear_of(scene)


def test_0972_empty_and_repick(files):
    scene, item, a = opened(files)
    while item.rows:
        CB.remove_row(scene, item, 0)
    assert a.blocks[0].duration == a.blocks[1].start == 0
    PG.lays(scene)[0].behind = 4
    new, _ = _pick(scene, item, 0, 0, (a, a.blocks[0]))
    assert new.name == a.blocks[0].cable_lift and new.rows[0].name == "Cable 1"
    assert PG.lays(scene)[0].behind == 0
    CB.tidy(scene)
    assert len(CB.sets(scene)) == 1
    assert a.blocks[1].start == pytest.approx(CB.seconds(CB.sets(scene)[0]), abs=0.01)


def test_0972_same_rack_place(files):
    scene, item, a = opened(files)
    while len(item.rows) > 1:
        CB.remove_row(scene, item, 1)
    item.rows[0].part = None
    item.rows[0].spot = CB._to_rack(item.rack, (3.5, -4.1, 1.0))
    with pytest.raises(CB.CableLiftError, match="already"):
        CB.add(scene, (EX.part(scene, item.rack, "RACK FRAME"), (2.6, -4.1, 1.0)), item.rack, CB.crane_of(scene, item),
               (EX.G.wheel(scene, -0.52), (3.6, -0.52, 4.7)))
