"""1016b – the played crane checks on two or three AT-100s. All hand weights are kg."""
from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")

import test_lifting_multi_sets as fixtures  # noqa: E402
from fresing_render.core import lifting_multi as MM, sling_standard as SS  # noqa: E402

registered = fixtures.registered


@pytest.fixture(autouse=True)
def _lift_only(monkeypatch):
    # Skip CAD weld detection on the crane models. It is unrelated to the lift.
    from fresing_render.blender import weld_cad
    monkeypatch.setattr(weld_cad, "after_import", lambda scene, root: "")
    # Exercise the actual table and its refresh. Only the middle sample matters here.
    from fresing_render.blender import lifting_multi_table as table
    monkeypatch.setattr(table, "samples", lambda lift, pr, step: [0., 50., 100.])
    monkeypatch.setattr(table, "REFINE_ROUNDS", 0)


def _company_legs(graph, sizes):
    from test_sling_steel import data
    table = data()
    table["slings"]["chain"]["rows"].append({"grade": 8, "diameter": 20, "wll": 12.5})
    std = SS.read(table, "company")
    legs = [n for n in graph.nodes if n["kind"] == "chain"]
    for node, (kind, dia) in zip(legs, sizes, strict=True):
        row = next(r for r in std.rows[SS.table_kind(kind)] if r.diameter == dia)
        node["kind"] = kind
        stamped = SS.stamp_row(node, kind, row, std)
        node.clear()
        node.update(stamped)


def _played(spreader=False, reverse=False):
    _, _, ML, S = fixtures._mods()
    if spreader:
        g, starts, ends, _ = fixtures.spreader_set()
        _company_legs(g, [("chain", 13)] * 2 + [("wire", 20)] * 2)
    else:
        g, starts, ends = fixtures.straight_set()
        sizes = [("chain", 20), ("wire", 14)]
        _company_legs(g, sizes[::-1] if reverse else sizes)
    sc, ld, it = fixtures._scene(g, ends)
    ld.mass_t = 4.0 if spreader else 4.08
    for r, start in zip(it.cranes, starts):
        S.give_start(it, r.crane, start)
        if not spreader:
            r.limit = 16.0
    S.holds_from_set(sc, it)
    lift = ML.core_lift(sc, it, with_motions=False)
    poses = MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5)
    assert not ML.propose(sc, it, poses).problems
    return sc, ld, it, ML.core_lift(sc, it)


def test_swapping_shared_spreader_starts_invalidates_both_the_bars_and_the_drawing():
    from fresing_render.blender import lifting_multi_gear as gear, lifting_multi_table as table
    _, _, ML, S = fixtures._mods()
    sc, ld, it, lift = _played(spreader=True)
    assert not it.holds and not table.stale(sc, it) and not gear.changed(it, ld)
    assert max(lift.moment(50, exact=True).angle.values()) < 1
    west, east = [r.start for r in it.cranes]
    S.give_start(it, "West", east)
    S.give_start(it, "East", west)
    assert S.holds_from_set(sc, it) == []
    # Each hook is now nearly 6 m across from the other top eye (±3 m), beyond a 3 m leg.
    crossed = ML.core_lift(sc, it).moment(50, exact=True)
    assert all(crossed.row(k, "PLUMB").status == "red" for k in ("West", "East"))
    assert (table.stale(sc, it), gear.changed(it, ld)) == (True, True)
    assert any("Propose again" in w for w in ML.problems(sc, it))
    assert table.refresh_if_stale(sc, it)
    assert not table.stale(sc, it)
    assert {k: status for k, *_, status in table.readout(sc, it, 50)} == {"West": "red", "East": "red"}


def _check_crane(c, m, gear, limit, capacity=19200):
    k = c.key
    gross = m.share[k] + 1000 + gear  # AT-100 block, no entered shackle mass
    ro = c.readout(m.values[k], m.share[k])
    assert ro.capacity == capacity
    assert ro.gross == pytest.approx(gross)
    assert m.row(k, "C1").use == pytest.approx(gross / capacity)
    # 14 falls, K = 1.0204 (API RP 9B).
    assert m.row(k, "C10").measure == pytest.approx(gross * 0.0204 / (1 - 1.0204 ** -14))
    tandem = m.row(k, "TANDEM")
    assert tandem.use == pytest.approx(gross / (capacity * limit))
    assert tandem.status == ("red" if gross > capacity * limit else "ok")


@pytest.mark.parametrize("reverse", [False, True])
def test_heavy_leg_alone_crosses_the_tandem_limit(reverse):
    from fresing_render.blender import lifting_multi_table as table
    sc, _, it, lift = _played(reverse=reverse)
    m = lift.moment(50, exact=True)
    heavy = "East" if reverse else "West"
    # Eyes at ±4 m. Even with the small played tilt, 2040 + 1000 + 40.50 > 3072,
    # whereas 2040 + 1000 + 3.51 < 3072 (12 m row x 16%).
    assert list(m.share.values()) == pytest.approx([4080 / 2] * 2, abs=0.5)
    assert m.row(heavy, "TANDEM").status == "red", m.row(heavy, "TANDEM")
    for c in lift.cranes:
        _check_crane(c, m, 4.5 * (9 if c.key == heavy else 0.78), 0.16)
    # Exactly 3072 kg is permitted. A gram more on the same hook is over.
    crane = lift.by[heavy]
    for extra, expected in [(0, "ok"), (0.001, "red")]:
        share = 3072 - 1000 - 40.5 + extra
        chart = next(r for r in crane.rows(m.values[heavy], share) if r.id == "C1")
        assert lift.tandem_row(crane, chart, share).status == expected
    for k, share, use, _, status in table.readout(sc, it, 50):
        assert use == pytest.approx((share + 1000 + (40.5 if k == heavy else 3.51)) / 3072)
        if k == heavy:
            assert status == "red"


def test_unassigned_start_cannot_leave_the_last_percentages_on_screen():
    from fresing_render.blender import lifting_multi_table as table
    _, _, _, S = fixtures._mods()
    sc, _, it, _ = _played()
    west = it.cranes[0].start
    assert len(table.readout(sc, it, 50)) == 2
    S.give_start(it, "West", "")
    assert table.refresh_if_stale(sc, it)
    assert not table.readout(sc, it, 50) and "West" in table.error(it)
    S.give_start(it, "West", west)
    assert table.refresh_if_stale(sc, it)
    assert len(table.readout(sc, it, 50)) == 2 and not table.error(it)


def test_spreader_is_already_in_the_played_shares():
    _, _, _, lift = _played(spreader=True)
    m = lift.moment(50, exact=True)
    # By symmetry each carries 2400 + 1000 + 11.4 + 4 = 3415.4, not 3815.4.
    assert list(m.share.values()) == pytest.approx([(4000 + 800) / 2] * 2, abs=0.5)
    for c in lift.cranes:
        _check_crane(c, m, 3 * 3.8 + 2.5 * 1.6, 0.75)


def test_rigging_without_a_set_each_hook_gets_its_actual_leg_length():
    from test_lifting_multi_app import _two_cranes_and_a_beam
    _, _, ML, _ = fixtures._mods()
    sc, _, _, ld, it = _two_cranes_and_a_beam()
    ld.sling = "builtin:CH8-2L-16"
    ld.points[0].length, ld.points[1].length = 4., 6.
    lift = ML.core_lift(sc, it, with_motions=False)
    # The legs differ by 2 m of 5.7 kg/m chain. Only the single 10.8 kg master link is shared.
    assert [c.plan.rigging_kg for c in lift.cranes] == pytest.approx([4 * 5.7 + 5.4, 6 * 5.7 + 5.4])


def test_assigned_points_without_named_starts_keep_their_own_legs():
    _, _, ML, _ = fixtures._mods()
    g, _, ends = fixtures.straight_set()
    _company_legs(g, [("chain", 20), ("wire", 14)])
    sc, ld, it = fixtures._scene(g, ends)
    ML.hold(it, ld.points[0].name, "East")
    ML.hold(it, ld.points[1].name, "West")
    lift = ML.core_lift(sc, it, with_motions=False)
    assert [c.plan.rigging_kg for c in lift.cranes] == pytest.approx([4.5 * 0.78, 4.5 * 9])

    from fresing_render.blender import lifting_multi_gear as gear, lifting_multi_table as table
    before = gear.made_for(it, ld), table.key(sc, it)
    ld.points[0].node, ld.points[1].node = ends[::-1]
    again = ML.core_lift(sc, it, with_motions=False)
    assert [c.plan.rigging_kg for c in again.cranes] == pytest.approx([4.5 * 9, 4.5 * 0.78])
    assert gear.made_for(it, ld) != before[0] and table.key(sc, it) != before[1]

    # Losing a point must not silently put half the chain back on the wire hook.
    ld.points[1].node = ""
    with pytest.raises(MM.LiftError, match="lift point"):
        ML.core_lift(sc, it, with_motions=False)


@pytest.mark.parametrize("three", [False, True])
@pytest.mark.parametrize("spreader", [False, True])
def test_level_and_tilted_with_plumb_hooks(three, spreader):
    """The third hook holds only C. The other two share any spreader and its drops."""
    import os
    import numpy as np

    BL, _, ML, S = fixtures._mods()
    if spreader:
        g, starts, ends, _ = fixtures.spreader_set()
        _company_legs(g, [("chain", 20), ("wire", 14)] + [("wire", 20)] * 2)
        gear = [3 * 9 + 4, 3 * 0.78 + 4]     # two shared 2.5 m drops at 1.6 kg/m
    else:
        g, starts, ends = fixtures.straight_set()
        _company_legs(g, [("chain", 20), ("wire", 14)])
        gear = [4.5 * 9, 4.5 * 0.78]
    y = -0.5 if three else 0
    points = [(-4, y, 1), (4, y, 1)]
    if three:
        third = g.add("crane_hook", name="North hook")
        leg = fixtures._chain(g, 4)
        g.link(third, leg)
        ends.append(fixtures._end(g, leg, "C"))
        points.append((0, 1, 1))
        starts = (*starts, third)
        gear.append(4 * 5.7)
    sc, ld, it = fixtures._scene(g, ends, points, width=2.5)
    if three:
        north = BL.place(bpy.context, os.path.join(fixtures.T.DATA, "lifting", "AT-100"), (0, 14, 0), 0., "North")
        BL.apply_pose(sc, north, "Set up")
        it.cranes.add().crane = north.name
    for r, start in zip(it.cranes, starts):
        S.give_start(it, r.crane, start)
        r.limit = 75
    lift = ML.core_lift(sc, it, with_motions=False)
    for angle in (0, 5):
        # Turn both bodies equally about y. Keep the bottom eyes vertically over
        # the beam eyes by turning each about its own line through those eyes.
        turn = MM.turn((0, 1, 0), angle)
        move = MM.shift(0, 1.5, 2)
        poses = [move @ turn]
        if spreader:
            link = lift.links[0]
            dz = link.top[1][2] - link.bottom[1][2]
            poses.append(MM.shift(dz=dz) @ poses[0] @ MM.shift(dz=-dz))
        for h in lift.holds:
            c = lift.by[h.crane]
            target = (poses[h.body] @ np.r_[h.point, 1])[:3] + [0, 0, h.length]
            lift.start_values[h.crane] = c.hook_to(target, c.start)
        m = lift.moment(0, exact=True, start=poses)
        assert not m.problems and m.resting == pytest.approx(0, abs=0.01)
        assert m.tilt == pytest.approx(angle, abs=0.01)
        assert max(m.angle.values()) < 0.01
        # Moment about the West hook. North takes 1/3 of the 12 t by the
        # y arms (0.5 / 1.5), none of the 800 kg spreader at y = -0.5.
        west, east = m.hooks["West"][0], m.hooks["East"][0]
        north_kg = 4000 if three else 0
        moment = 12000 * ((poses[0] @ np.r_[lift.load.cog, 1])[0] - west)
        if spreader:
            moment += 800 * ((poses[1] @ np.r_[lift.bodies[1].cog, 1])[0] - west)
        if three:
            moment -= north_kg * (m.hooks["North"][0] - west)
        east_kg = moment / (east - west)
        west_kg = 12000 + (800 if spreader else 0) - north_kg - east_kg
        assert list(m.share.values()) == pytest.approx([west_kg, east_kg] + ([4000] if three else []), abs=0.5)
        for c, kg in zip(lift.cranes, gear):
            _check_crane(c, m, kg, 0.75)


def test_propose_compares_boom_positions_with_the_gear_on_the_hook(monkeypatch):
    from test_lifting_multi import crane
    c = crane("West", "AT-100", (-6, -10), rigging_kg=4.5 * 9, hook_block_kg=1000)
    gross = []
    compare = MM.lifting.crane_use

    def record(*args, **kwargs):
        result = compare(*args, **kwargs)
        gross.append(result.details["gross"])
        return result

    monkeypatch.setattr(MM.lifting, "crane_use", record)
    c.hook_to((-4, 1.5, 6), c.start, load_kg=2040)
    assert gross and all(kg == pytest.approx(2040 + 40.5 + 1000) for kg in gross)


def test_each_hooks_own_gear_and_room():
    """Add a crossbar to East at the lighter hook, without changing either motion."""
    _, _, ML, _ = fixtures._mods()
    sc, _, it, lift = _played()
    mid = lift.moment(50, exact=True)
    for crane in lift.cranes:
        _check_crane(crane, mid, 40.50 if crane.key == "West" else 3.51, 0.16)
    clear = ML.check(sc, it)
    assert all("ROOM" not in f.worst for f in clear.worst.values())

    from mathutils import Vector
    east = ML._crane(sc, "East")
    saddle = lift.hooks(lift.joint_values(50))["East"]
    bpy.ops.mesh.primitive_cube_add(size=1)
    bar = bpy.context.object
    bar.name = "East crossbar"
    bar.parent = east.root
    bar.location = east.root.matrix_world.inverted() @ Vector(saddle + (0., 0., .5))
    bpy.context.view_layer.update()
    result = ML.check(sc, it)
    assert "ROOM" not in result.worst["West"].worst
    hit = result.worst["East"].worst["ROOM"]
    assert hit.status == "red" and 0 <= hit.t <= 50 and hit in result.rows["East"]
    assert "East crossbar" in hit.words and "hook block" in hit.words
    from fresing_render.blender import multi_window
    assert (hit.t, "East hook room", "room:East") in multi_window.events_of(it)
    assert any("East" in w and "slider" in w and "overlaps" in w for w in result.problems)
    from fresing_render.blender import lifting_multi_plan
    sheet = lifting_multi_plan.data(sc, it, views=False)
    assert [r for r in sheet.worst["East"] if r.id == "ROOM"] == [hit]
    assert all(r.id != "ROOM" for r in sheet.worst["West"])
    assert any(e[0] == hit.t and e[2] == "room:East" for e in sheet.events)
