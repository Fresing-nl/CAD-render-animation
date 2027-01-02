"""1017r. Click the page operators and exercise the Full material path in Blender."""
import bpy
import pytest

import fresing_render
from fresing_render.blender import ops_vehicles as O, vehicles as B
from fresing_render.core.vehicles import bake, cab_sets as C, modular, page, spec, truck_frame as F

SECS = 95


@pytest.fixture(scope="module", autouse=True)
def app(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    was, B.FOLDER[0] = B.FOLDER[0], str(tmp_path_factory.mktemp("cabsets"))
    yield
    B.FOLDER[0] = was
    fresing_render.unregister()


def truck():
    return spec.new("truck", design="truck_long_square", cab="high", quality="full", seed=3)


def test_page_clicks():
    p = O.PAGE["page"] = page.Page(truck())
    wm = bpy.context.window_manager
    O.ready()
    click = bpy.ops.fresing.cab_interior
    assert click(key="pearl") == {"FINISHED"}
    assert p.sp["cab_interior"] == "pearl" and wm.fr_v_refit == 5
    assert click(action="material", key="cab_grained") == {"FINISHED"}
    assert p.sp["in_driver_seat_material"] == p.sp["in_passenger_seat_material"] == "cab_grained"
    assert click(action="sewing", key="pipes") == {"FINISHED"}
    assert p.sp["in_linings_sewing"] == "pipes"
    wm.fr_vn_cab_accent = (1, 0, 0)
    wm.fr_vn_in_wheel_dye = (0, 1, 0)
    wm.fr_v_refit = 3
    assert p.sp["cab_step"] == "3" and p.sp["cab_accent"] == "#FF0000"
    assert p.sp["in_wheel_dye"] == "#00FF00"
    assert click(action="random") == {"FINISHED"}
    assert p.sp["cab_step"] == "3" and p.sp["in_linings_sewing"] == "pipes"
    wm.fr_v_dirt = 34
    assert click(action="wear", key="faded") == {"FINISHED"}
    assert p.sp["paint"]["wear"] == "faded" and p.sp["dirt"] == .34
    assert click(action="reset") == {"FINISHED"}
    assert not p.sp.get("cab_manual") and not p.sp.get("in_wheel_dye")


def test_actual_trim_mesh_and_cache(tmp_path):
    sp, _ = C.apply(truck(), "pearl")
    lay = F.FRAME.layout(sp)
    piece = next(q for q in modular.pieces_at(lay, "full") if q.prefix == "in_driver_seat.")
    for split in (True, False):
        data = bake.cached_piece(piece, F.BUDGET, 0, str(tmp_path), split, ("full",))
        got = bake.cached_piece(piece, F.BUDGET, 0, str(tmp_path), split, ("full",))
        tag = "full:back" if split else "full"
        assert set(data[tag]["dye"]) >= {1, 2, 3, 4}
        mesh = B._mesh("Seat", got[tag], got["meta"]["names"][tag], [])
        assert len(mesh.attributes["cab_cut"].data) == len(mesh.loops)
        assert any(m.name.startswith("FR trim cab_perforated") for m in mesh.materials)
    other = {**sp, "cab_main": "#111111"}
    assert spec.shape_key(other) != spec.shape_key(sp)
    assert B.cab_material("cab_smooth", C.palette(sp), 1) != B.cab_material("cab_smooth", C.palette(other), 1)


def test_page_layout_and_pictures(monkeypatch):
    from pathlib import Path
    from unittest.mock import MagicMock
    from fresing_render.blender import ops_cab_sets, ui
    from fresing_render.core.vehicles import cab_room
    p = O.PAGE["page"] = page.Page(truck())
    assert p.interior("pearl")
    O.ready()
    folder = Path(fresing_render.__file__).parent / "data" / "cab_sets"
    for key in C.SETS:
        assert (folder / (key+".jpg")).read_bytes().startswith(b"\xff\xd8")
    fields = dict(page.groups_of(p.sp))[cab_room.GROUP]
    for expanded in (False, True):
        monkeypatch.setitem(ui.FOLDS, "fr_cab_more", expanded)
        layout = MagicMock()
        ops_cab_sets.draw(layout, bpy.context, p, fields)
        buttons = [c.kwargs.get("text") for c in layout.mock_calls if c[0].endswith("operator")]
        assert all(style.title in buttons for style in C.SETS.values())
        assert ("Random in this style" in buttons) == expanded
