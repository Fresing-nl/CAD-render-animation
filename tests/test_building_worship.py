"""1035l. Invented buildings only."""

SECS = 9  # until a run has recorded it (task 1022)

import numpy as np
import pytest

from fresing_render.core.building_kinds import worship as W


@pytest.mark.parametrize("kind", W.TYPES)
def test_street_and_close(kind):
    sizes = []
    for level in ("block", "light", "full"):
        d = W.draw(kind, level=level)
        p = d.whole()
        assert np.isfinite(p.V).all() and np.isfinite(p.UV).all()
        assert p.V[:, 2].min() == 0
        assert p.V[:, 2].max() > 3
        assert all(d.place(tag)[0] for tag in set(p.tag))
        sizes.append(d.triangles())
    assert 0 < sizes[0] < sizes[1] < sizes[2]
    assert sizes[0] <= 200 and sizes[1] <= 4000 and sizes[2] <= 60000


def test_given_rectangle_turned_and_clockwise():
    from fresing_render.core import building_shape as S

    ring = S.rotate(S.rect(20, 10, 31, 34), 0.6)
    d = W.draw("brick", outline=ring, tags={"height": "24.5"}, level="light")
    assert "tower/0" in d.slots
    assert d.mesh.V[:, 2].max() == pytest.approx(24.5)
    frame = np.array(S.rotate(d.mesh.V[:, :2], -0.6))
    assert np.allclose(frame.min(0), (20, 10))
    assert np.allclose(frame.max(0), (31, 34))
    clockwise = [ring[1], ring[0], ring[3], ring[2], ring[1]]
    b = W.draw("brick", outline=clockwise, tags={"height": "24.5"}, level="light")
    np.testing.assert_allclose(d.mesh.V, b.mesh.V)


def test_dress_1018_parts_from_k():
    from fresing_render.core import building as B
    from fresing_render.core import building_shape as S

    p = B.Part(id="main", outline=S.rect(3, 2, 14, 24), heights=[8], looks={"wall": "brick red"})
    q = B.Part(id="other", outline=S.rect(-8, 7, -4, 11), heights=[14], base=2)
    info = {
        "main": {"source": "way/8", "role": "nave", "rise": 4, "shape": "gabled"},
        "other": {"source": "way/9", "role": "tower", "rise": 7.5, "shape": "spire", "guesses": ["wall"]},
    }
    b = B.Building(parts=[p, q], more={"real_parts": info})
    for level in range(3):
        d = W.draw("brick", parts=b, level=level)
        assert not any(name.startswith("tower/") for name in d.slots)
        v = d.mesh.V
        np.testing.assert_allclose(v[v[:, 2].argmax()], [-6, 9, 23.5])
        assert any("wall" in msg for msg in d.said)
        again = W.draw("brick", parts=b, level=level, edits={"way/9": {"delete": True}})
        assert again.mesh.V[:, 2].max() == 12
        assert again.mesh.V[:, 0].min() > 2
        moved = W.draw("brick", parts=b, level=level, edits={"way/9": {"move": [1, 2, 0]}})
        v = moved.mesh.V
        np.testing.assert_allclose(v[v[:, 2].argmax()], [-5, 11, 23.5])


def test_exact_solid_and_no_second_roof():
    import manifold3d

    from fresing_render.core import building as B
    from fresing_render.core import building_shape as S

    p = B.Part(id="one", outline=S.rect(0, 0, 8, 7), heights=[6])
    b = B.Building(
        parts=[p], more={"real_parts": {"one": {"source": "way/6", "role": "nave", "rise": 0, "shape": "flat"}}}
    )
    seen = []

    def solid(building, part, level):
        seen.append((building is b, part is p, level))
        return manifold3d.Manifold.cube((8, 7, 6))

    d = W.draw("parish", parts=b, level="far", solid=solid)
    assert seen == [(True, True, "far")]
    assert d.triangles() == 12
    near = W.draw("parish", parts=b, level="near", solid=solid)
    assert near.triangles() > 12
    assert near.mesh.V[:, 2].max() == 6


def test_rebuild_keeps_edits_and_coloured_glass():
    from fresing_render.core.building_pieces import STEP, WHAT

    edits = {"yard/tree/1/1": {"delete": True}, "tower/0": {"look": "brick brown"}}
    a = W.draw("brick", yard=True, seed=23, edits=edits, night=True)
    b = W.draw("brick", yard=True, seed=23, edits=edits)
    assert a.night and not b.night
    assert np.array_equal(a.mesh.V, b.mesh.V)
    assert "yard/tree/1/1" not in {a.place(t)[0] for t in a.mesh.tag}
    assert W.choice("wall", "brick brown") in a.mesh.looks
    assert len(set(a.mesh.own[a.mesh.tag % STEP == WHAT["glass"]])) == 4


def test_gate_and_forecourt_have_clear_paths():
    from fresing_render.core import building_shape as S

    d = W.draw("brick", yard=True)
    assert "yard/gate" in d.slots and "yard/path" in d.slots
    assert W.path_end(S.rect(-4, 0, 4, 21))["line"][-1] == (0, -12)
    d = W.draw("mosque", yard=True)
    assert "yard/fountain" in d.slots and "yard/gate" not in d.slots
    for ring in [S.rect(-60, -9, 60, -5), S.rect(-10, 1, -9, 17)]:
        d = W.draw("brick", yard=True, blocked=[ring], level="light")
        assert "yard/path" not in d.slots
        assert any("occupied" in msg for msg in d.said)


def test_choice_by_country_and_date_with_explicit_kind_first():
    assert W.choose({}, "NO", 1300) == "stave"
    assert W.choose({}, "NO", 1880) == "timber"
    assert W.choose({"religion": "muslim"}, "MA", 1400) == "maghreb"
    assert W.choose({"building": "mosque"}, "EG", 1980) == "egypt"
    assert W.choose({"religion": "hindu"}, "US", 1900) == "hindu"
    assert "spire" in W.draw(country="NO", tags={"start_date": "1370"}).slots
    assert "spire" not in W.draw("chapel", country="NO", year=1300).slots


def test_invalid_and_irregular_outlines():
    ring = [(0, 0), (11, 0), (11, 6), (8, 6), (8, 19), (0, 19)]
    d = W.draw("chapel", outline=ring, tags={"height": 8, "roof:shape": "flat"})
    assert d.mesh.V[:, 2].max() == 8
    for pts in [[(0, 0)], [(1, 1), (3, 1), (2, 1)], [(0, 0), (0, 2), (np.nan, 1)]]:
        d = W.draw("brick", outline=pts)
        assert d.said and not d.mesh.N.size


def test_turned_gate_and_road_clearance():
    from fresing_render.core import building_shape as S

    ring = S.rotate(S.rect(-5, 0, 5, 21), 0.6)
    d = W.draw("brick", outline=ring, yard=True, level="light")
    gate = d.mesh.V[np.repeat(d.mesh.tag // W.STEP == d.slots.index("yard/gate"), d.mesh.N)]
    assert np.min(np.linalg.norm(gate[:, :2] - W.path_end(ring)["line"][-1], axis=1)) < 2
    road = S.rotate(S.rect(-18, -10, 18, -7), 0.6)
    d = W.draw("brick", outline=ring, yard=True, blocked=[road], level="light")
    assert "yard/gate" not in d.slots


def test_stated_top_includes_every_ornament():
    from fresing_render.core import building_shape as S

    for kind, role in [("alpine", "tower"), ("gothic", "tower"), ("mosque", "minaret"), ("russian", "dome")]:
        d = W.draw(
            kind, parts=[{"id": "west", "role": role, "outline": S.rect(18, 26, 23, 31), "base": 5, "height": 31.4}]
        )
        assert d.mesh.V[:, 2].max() == pytest.approx(31.4)
        assert d.mesh.V[:, 2].min() == pytest.approx(5)


def test_glass_uses_only_own_emission():
    import bpy

    from fresing_render.blender import buildings

    for night in (False, True):
        d = W.draw("brick", level="light", night=night)
        me = buildings.mesh("window test", d.mesh)
        first = len(me.materials)
        try:
            W.apply_glass(d, me, bpy.data.materials.new)
            added = list(me.materials)[first:]
            assert added
            assert any(f.material_index >= first for f in me.polygons)
            for mat in added:
                node = mat.node_tree.nodes.get("Principled BSDF")
                assert (node.inputs["Emission Strength"].default_value > 1) is night
        finally:
            bpy.data.meshes.remove(me)
            for mat in added:
                bpy.data.materials.remove(mat)


def test_mapped_bays_keep_off_centre_door_and_blank_joints():
    from fresing_render.core import building as B
    from fresing_render.core import building_shape as S
    from fresing_render.core.building_pieces import WHAT

    p = B.Part(
        outline=S.rect(0, 0, 12, 8),
        heights=[6],
        walls=[
            B.Wall(rows=["-D--"], margin=0),
            B.Wall(role="joint", rows=["WW"]),
            B.Wall(rows=["---"]),
            B.Wall(role="party", rows=["D"]),
        ],
    )
    d = W.draw("brick", parts=B.Building(parts=[p]))
    assert WHAT["glass"] not in d.mesh.tag % W.STEP
    tags = d.mesh.tag
    door = d.mesh.V[np.repeat(tags // W.STEP == d.slots.index("main/face/0/0/1/0"), d.mesh.N)]
    assert len(door) and door[:, 0].min() == 3 and door[:, 0].max() == 6
    assert door[:, 1].min() < 0


def test_bad_rise_is_reported_without_losing_the_mapped_top():
    from fresing_render.core import building_shape as S

    d = W.draw(
        "brick", parts=[{"id": "east", "outline": S.rect(0, 0, 6, 6), "height": 29, "rise": "?", "roof": "spire"}]
    )
    assert d.mesh.V[:, 2].max() == 29
    assert any("rise" in msg for msg in d.said)


@pytest.mark.parametrize("kind", ["gothic", "bell_wall", "timber"])
def test_wall_stops_at_the_door_opening(kind):
    from fresing_render.core import building_shape as S

    # Look straight into the doorway, off the joint between the leaves.
    mesh = W.draw(kind).mesh
    depths = []
    i = 0
    for n in mesh.N:
        face = mesh.V[i : i + n]
        i += n
        if face[:, 1].min() < 0.4 and S.inside((0.25, 1.44), face[:, ::2].tolist()):
            depths.append(face[:, 1].min())
    assert depths and 0.1 < min(depths) < 0.4


def test_narrow_ditch_crosses_gate_roof():
    from fresing_render.core import building_shape as S

    d = W.draw("brick", yard=True, blocked=[S.rect(-30, -12.15, 30, -12.1)])
    assert "yard/gate" not in d.slots


def test_twin_tower_edit_stays_on_same_side_at_every_distance():
    for level in range(3):
        d = W.draw("cathedral", level=level, edits={"tower/0": {"delete": True}})
        high = d.mesh.V[d.mesh.V[:, 2] > 57]
        assert len(high) and high[:, 0].min() > 0


def test_open_record_is_a_fallback_and_mapped_finishes_survive_outline_fitting():
    from fresing_render.core import building_shape as S

    drawing = W.draw(outline=S.rect(0, 0, 11, 28), country="NO",
                     record={"height": "40", "building:colour": "#222222", "start_date": "1350"},
                     tags={"building": "church", "height": "60 ft", "building:material": "stone",
                           "building:colour": "#abc", "roof:material": "copper", "roof:colour": "#468"})
    assert "spire" in drawing.slots
    assert drawing.mesh.V[:, 2].max() == pytest.approx(18.288)
    assert W.choice("wall", "stone_ashlar #aabbcc") in drawing.mesh.looks
    assert W.choice("roof", "sheet_seam #446688") in drawing.mesh.looks


def test_projected_edit_is_not_applied_twice_by_dressing():
    from fresing_render.core import real_parts as rp
    from real_parts_examples import example, piece

    rows = example("church", "#894433", "grey", "brick", piece("nave", (0, 0, 9, 20), 11))
    edits = {"site": {"move": [11, -2]}, "way/1": {"move": [1, 0]}}
    b = rp.make(*rows, edits=edits)
    d = W.draw(parts=b, solid=rp.solid, edits=edits, level="far")
    np.testing.assert_allclose(d.mesh.V.min(0), (11, -2, 0))
    np.testing.assert_allclose(d.mesh.V.max(0), (20, 18, 11))


def test_regional_buildings_follow_the_map_before_country_guesses():
    assert len(W.TYPES) >= 40
    assert len({tuple(t)[1:] for t in W.TYPES.values()}) >= 40
    assert W.choose({"building": "cathedral", "building:architecture": "romanesque"}, "FR", 1800) == "romanesque"
    assert W.choose({"building": "church"}, "FI", 1800) != W.choose({"building": "church"}, "PL", 1800)
    assert W.choose({"building": "temple"}, "CN", 1750) != W.choose({"building": "temple"}, "JP", 1750)
    assert W.choose({"building": "mosque"}, "IR", 1700) != W.choose({"building": "mosque"}, "TR", 1700)


def test_fittings_on_mapped_parts_share_the_profile_and_obey_detail_edits():
    from fresing_render.core import real_parts as rp
    from real_parts_examples import sites

    cases = dict(sites())
    for name, wanted, forbidden in [
        ("Cathedral", {"clock", "cross", "buttress", "gutter", "steps", "lamp", "notice"}, {"crescent"}),
        ("Mosque", {"drum", "ribs", "crescent", "gallery"}, {"clock", "cross"}),
    ]:
        outline, parts = cases[name]
        b = rp.make(outline, parts)
        def draw(level, **opts):
            return W.draw(parts=b, solid=rp.solid, level=level, **opts)
        far, street, close = map(draw, ("far", "normal", "near"))
        assert far.triangles() < street.triangles() < close.triangles()
        assert all(d.mesh.V[:, 2].max() == pytest.approx(float(outline["tags"]["height"])) for d in (far, street, close))
        visible = {close.place(t)[0] for t in close.mesh.tag}
        features = {slot.split("/")[-1] for slot in visible}
        if name == "Cathedral":
            assert any("/clerestory/" in slot for slot in visible)
            clocks = [slot.split("/face/")[0] for slot in visible if slot.endswith("/clock")]
            assert len(clocks) == len(set(clocks)) == 2
        assert wanted <= features
        assert not features & forbidden
        edit = next(k for k in visible if k.endswith("/cross") or k.endswith("/crescent"))
        assert all(edit not in {d.place(t)[0] for t in d.mesh.tag}
                   for d in (draw("near", edits={edit: {"delete": True}}), draw("normal", edits={edit: {"delete": True}})))


def test_no_clock_across_joint_and_gable_is_not_metal():
    from fresing_render.core import real_parts as rp
    from real_parts_examples import example, piece

    b = rp.make(*example("church", "#993322", "#334466", "brick",
                         piece("tower", (0, 0, 6, 6), 24, "spire", 8),
                         piece("nave", (6, 0, 21, 6), 15, "gabled", 3)))
    d = W.draw(parts=b, solid=rp.solid)
    mesh = d.mesh
    clocks = mesh.V[np.repeat([d.place(t)[0].endswith("/clock") for t in mesh.tag], mesh.N)]
    assert len(clocks) and clocks[:, 0].max() <= 6
    own = [d.place(t)[0] == "way/2" and d.place(t)[1] == "gable" for t in mesh.tag]
    assert any(own)
    assert all(mesh.looks[j][0] == "wall" for j in mesh.look[own])


def test_outline_uses_mapped_roof_rise_and_direction():
    from fresing_render.core import building_shape as S

    d = W.draw(outline=S.rect(0, 0, 10, 20), level="far",
               tags={"building": "church", "height": "15", "roof:shape": "gabled",
                     "roof:height": "2", "roof:direction": "N"})
    vertices = d.mesh.V
    np.testing.assert_allclose(np.unique(vertices[:, 2]), [0, 13, 15])
    np.testing.assert_allclose(vertices[vertices[:, 2] == 15, 1], 10)


def test_architectural_period_cannot_change_a_mosque_into_a_church():
    assert W.choose({"building": "mosque", "architecture": "gothic"}, "IR", 1850) == "persian"
    assert W.choose({"building": "mosque", "architecture": "ottoman"}, "IR", 1850) == "mosque"
