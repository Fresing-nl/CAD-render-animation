"""1018w2 – the numbered fittings opt in without redrawing an existing building."""

SECS = 34      # until a run has recorded it (task 1022)

import numpy as np
import pytest

from fresing_render.core import building as B, building_draw as D, building_gen as G
from fresing_render.core.building_pieces import roof_parts as RP, single


def test_roof_choice_survives_file_and_new_number():
    house = G.make("detached", 6, "gb_thirties")
    original = B.to_data(house)
    new = RP.varied(house)
    assert B.to_data(house) == original
    assert not RP.enabled(house)
    stored = B.from_data(B.to_data(new))
    assert RP.enabled(stored) and RP.enabled(G.again(stored))
    assert RP.terminal(stored, "main/chimney/0") == RP.terminal(new, "main/chimney/0")
    assert RP.covering(stored, "tiles_flat") == RP.covering(new, "tiles_flat")
    assert not RP.enabled(B.from_data(original))


@pytest.mark.parametrize("cut", ["T01", "T02", "T03", "T04", "T05"])
def test_course_distinct_from_plain_web(cut):
    key, p = single("roof/course", "tiles_flat", "tiles_flat red", "new", 0.6, 0.1, 0, 4, cut, level=D.CLOSE)
    assert key[-1] == cut
    assert 48 < p.shared.triangles() <= 12000
    assert np.isfinite(p.shared.V).all()


def test_growth_and_hand_changes_are_still_authoritative():
    from fresing_render.core import building_grow as H

    b = G.make("detached", 6, "gb_thirties")
    assert RP.trough(RP.varied(b)) == "G02"
    v = RP.varied(H.grow(b))
    assert B.to_data(H.again(v, number=6)) == B.to_data(v)
    edited = G.change(v, "details/eaves", "none")
    assert not RP.trough(edited)
    assert G.again(edited).details["eaves"] == "none"
    assert not RP.drop(G.change(v, "details/downpipes", "square"), 0)
    assert not RP.covering(G.change(v, "looks/roof", "tiles_flat red"), "tiles_flat")


def test_the_builder_shares_courses_not_replacement_pipes():
    from fresing_render.core import building_rows as R

    houses = [RP.varied(b) for b in R.row(12, "row", "nl_thirties", count=6)]
    assert len({RP.covering(b, "tiles_pan") for b in houses}) == 1
    assert len({RP.drop(b, 0) for b in houses}) > 1


@pytest.mark.parametrize("number,model", [(10, "M01"), (6, "M02"), (8, "M03"), (21, "M04")])
def test_one_sill_and_daylight_opening(number, model):
    b = RP.varied(G.make("detached", number, "nl_thirties"))
    front = b.parts[0].roof.dormers[0]
    assert RP.brow(b, front, 0) == model
    positions = []
    for level in ("block", "light", "full", "close"):
        d = D.draw(b, level)
        assert not d.said
        assert d.level == D.LEVELS[level]
        slot = "main/dormer/0"
        assert slot in d.slots
        if level != "block":
            [window] = [p for p in d.puts if d.slots[p.tag // D.STEP] == slot and p.key[0] == "window"]
            positions.append((window.at, window.key[1:3]))
    assert positions[0] == positions[1] == positions[2]


def test_bends_have_vertical_tangents_and_clear_the_fascia():
    for overhang in (0.16, 0.35, 0.72):
        points = np.asarray(RP._swan(overhang, 0.085, 3.0))
        assert points[0, 1] == pytest.approx(-overhang)
        assert points[-1, 1] == pytest.approx(-0.085)
        assert np.all(np.diff(points[:, 2]) < 0)
        np.testing.assert_allclose(np.linalg.norm(points[:6, 1:] - [0.13 - overhang, 3], axis=1), 0.13)


def test_hollow_chimney_beds_cover_the_whole_stack_except_the_flues():
    from fresing_render.core.building_pieces.mesh import Mesh
    from types import SimpleNamespace

    m = Mesh()
    sh = SimpleNamespace(m=m, house=SimpleNamespace(number=lambda k: 0.3), tag=lambda *args: None)
    RP.stack(sh, "main/chimney/0", (0, 0.75, 0, 0.60), 0, "C01", RP.STONE)
    p = m.pack()
    tris = p.V[p.fan()]
    coping = tris[np.all(np.isclose(tris[:, :, 2], 0.065), axis=1)]
    a, b, c = coping.transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2
    assert area == pytest.approx(0.75 * 0.60 - 2 * (0.95 * 0.095) ** 2)


def test_square_hopper_reduces_to_the_actual_drop():
    from fresing_render.core.building_pieces.mesh import Mesh

    m = Mesh()
    RP._hopper(m, 0.48, 4, RP.ZINC)
    p = m.pack()
    base = p.V[np.isclose(p.V[:, 2], 4 - 0.145)]
    np.testing.assert_allclose(np.ptp(base[:, :2], axis=0), [0.085, 0.085])
    np.testing.assert_allclose(np.ptp(p.V[:, :2], axis=0), [0.24, 0.165])


def test_louvred_hood_has_a_clear_path_to_both_vents():
    from fresing_render.core.building_pieces.mesh import Mesh
    from types import SimpleNamespace

    m = Mesh()
    sh = SimpleNamespace(m=m, tag=lambda *args: None)
    RP.stack(sh, "main/chimney/0", (0, 0.75, 0, 0.60), 0, "D47", RP.STONE)
    p = m.pack()
    tris = p.V[p.fan()]
    middle = np.array([0.375, 0.30])
    above = tris[(tris[:, :, :2].min(axis=1) < middle).all(axis=1) & (tris[:, :, :2].max(axis=1) > middle).all(axis=1)]
    np.testing.assert_allclose(np.unique(above[:, :, 2]), [0.222, 0.257])


def test_rounded_shoulders_only_on_an_unobstructed_slope():
    from fresing_render.core import building_rows as R

    houses = R.street([(0, 0), (3000, 0)], 1018, {"row": 1}, {"nl_thirties": 1}, 9, (1,)).buildings
    b = RP.varied(houses[108])
    d = b.parts[0].roof.dormers[0]
    assert RP.brow(b, d, 0) == "M08"
    assert RP.brow(b, {**d, "at": d["w"] / 2}, 0) != "M08"
    for level in D.LEVELS:
        drawing = D.draw(b, level)
        assert not drawing.said and drawing.level == D.LEVELS[level]
        assert np.isfinite(drawing.mesh.V).all()
        if level == "block":
            assert drawing.triangles() <= 200


def test_new_wear_moves_without_moving_the_tile():
    def course(form, variant=0):
        args = (form,) if form else ()
        _, p = single("roof/course", "tiles_flat", "tiles_flat red", "new", 0.6, 0.1, variant, 4, *args, level=D.CLOSE)
        return p.shared

    plain, new = course(None), course("standard")
    np.testing.assert_array_equal(plain.V, new.V)
    assert np.ptp(new.UV[:, 1] - plain.UV[:, 1]) > 0.1
    adjacent = course("standard", 1)
    np.testing.assert_array_equal(new.V, adjacent.V)
    assert not np.array_equal(new.UV, adjacent.UV)


@pytest.mark.parametrize("number, form", [(0, "G01"), (6, "G02"), (7, "G04"), (26, "G10")])
def test_gutter_beds_fall_towards_the_same_pipe(number, form):
    b = RP.varied(G.make("detached", number, "gb_thirties"))
    assert RP.trough(b) == form
    d = D.draw(b, "close")
    m = d.mesh

    def points(slot, tag):
        code = d.slots.index(slot) * D.STEP + D.WHAT[tag]
        return m.V[np.repeat(m.tag == code, m.N)]

    pipe = points("main/0", "downpipe")
    gutter = points("main", "gutter")
    # Four turned-down banks, 64 mm across, at the lowest level of the socket.
    top = pipe[pipe[:, 2] > pipe[:, 2].max() - 0.002]
    x, y, z = top.mean(axis=0)
    lip = gutter[(abs(gutter[:, 0] - x) < 0.05) & (abs(gutter[:, 1] - y) < 0.05)]
    assert len(lip) and lip[:, 2].min() <= z + 0.005
    assert np.any(np.isclose(abs(lip[:, 0] - x), 0.032, atol=0.002))
    run = gutter[(gutter[:, 0] > x + 0.2) & (gutter[:, 0] < x + 2) & (abs(gutter[:, 1] - y) < 0.064)]
    assert len(run) and run[:, 2].min() > lip[:, 2].min() + 0.01


def test_slate_faces_do_not_pick_up_the_zinc_ridge():
    from fresing_render.core.building_pieces import looks

    shades, _ = RP._palette("slate dark", "slate", "new", "T02")
    assert all(looks.choice(*item)[1].startswith("ridge_tiles #") for item in shades)
    assert looks.choice(*shades[2])[1].split()[1] == looks.choice("roof", "slate dark")[1].split()[1]


def test_corner_course_can_be_shared_without_spanning_a_notch():
    slope = [(0, 0), (5, 0), (5, 4), (3, 4), (3, 2), (2, 2), (2, 4), (0, 4)]
    assert RP._whole_strip(slope, 0.1, 4.9, 1, 1.8)
    assert RP._whole_strip(slope, 0.1, 1.9, 1, 3.8)
    assert not RP._whole_strip(slope, 0.1, 4.9, 1.9, 3.8)
    assert not RP._whole_strip(slope, 2.2, 2.8, 2.2, 3.8)


def test_repaired_double_lap_keeps_the_slope_axes():
    from fresing_render.core import building_rows as R

    houses = R.street([(0, 0), (3000, 0)], 1018, {"semi": 1}, {"gb_thirties": 1}, 9, (1,)).buildings
    b = RP.varied(houses[67])
    assert b.care == "old" and RP.covering(b, "tiles_flat") == "T01"
    d = D.draw(b, "close")
    assert not d.said and d.level == D.CLOSE and np.isfinite(d.mesh.V).all()


def test_reentrant_shop_roof_stays_in_its_share():
    from fresing_render.core import building_rows as R

    houses = R.block([(0, 0), (95, 0), (95, 78), (0, 78)], 1018, {"shop": 1, "row": 2}, "plain", depth=10)
    d = D.draw(RP.varied(houses[0]), "close")
    assert d.level == D.CLOSE and not d.said
    tiles = d.mesh.tag % D.STEP == D.WHAT["tiles"]
    assert sum(d.mesh.N[tiles].astype(int) - 2) < 40000
    assert any(p.key[0] == "roof/course" for p in d.puts)
