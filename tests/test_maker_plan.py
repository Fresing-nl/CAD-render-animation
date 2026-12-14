"""Task 0619: the Surroundings maker's floor plan without its window – a DXF (layers ticked, switched-off layers
unticked, texts left out and named), a PDF page and a photo loaded and packed, Set the scale's two clicks, Fade, Show in
the picture (the render twin), the travel check (listed, left out of a copy and put back), save + reopen with the file
gone, Remove and Undo-safe names, the tour / PC-check set-up, and a PDF without the PDF reader (a plain sentence).
Blender as a Python module."""

from __future__ import annotations

import math
import os

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import dxf, pdf  # noqa: E402
from fresing_render.core import plan as P  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _M():
    from fresing_render.blender import maker_plan
    return maker_plan


def _scene():
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    return bpy.context.scene


def _dxf(folder) -> str:
    w = dxf.Writer({"A-WALL": (7,), "A-DOOR": (1,), "OFF": (-3,), "TEXT": (3,)})
    w.polyline([(0, 0), (40300, 0), (40300, 22300), (0, 22300)], closed=True, layer="A-WALL")
    w.line((1000, 0), (6000, 0), layer="A-DOOR")
    w.line((0, 0), (100, 100), layer="OFF")
    w.text((100, 100), "HALL", 500, layer="TEXT")
    return w.write(os.path.join(str(folder), "hall é.dxf"))


def _length(seg) -> float:
    return math.hypot(seg[3] - seg[1], seg[4] - seg[2])


def test_a_dxf_lands_to_scale_with_its_layers(tmp_path):
    M = _M()
    sc = _scene()
    M.load(sc, _dxf(tmp_path))
    p = M.state(sc)
    assert p.kind == "DXF" and p.scaled and p.unit_m == 1.0 and p.unit_text == "millimetres"
    got = {ly.name: (ly.use, ly.count) for ly in p.layers}
    assert got == {"A-DOOR": (True, 1), "A-WALL": (True, 1), "OFF": (False, 1)}     # entities; the text-only layer not listed
    assert "TEXT" in p.left_out
    walls = sorted(_length(s) for s in M.floor_lines(sc) if s[0] == "A-WALL")
    assert walls == pytest.approx([22.3, 22.3, 40.3, 40.3], abs=1e-6)
    ob = M.plan_object(sc)
    assert ob.hide_render and ob.hide_select and ob.location.z == pytest.approx(P.LIFT)
    assert p.image.packed_file is not None and p.text is not None and "A-WALL" in p.text.as_string()
    # untick a layer: its lines go from the floor and from the picture
    before = p.image.pixels[:]
    p.layers["A-DOOR"].use = False
    assert all(s[0] != "A-DOOR" for s in M.floor_lines(sc))
    assert p.image.pixels[:] != before
    # Fade sets the picture's alpha, the snap finds a wall's end
    p.fade = 0.4
    assert ob.color[3] == pytest.approx(0.4)
    wall = next(s for s in M.floor_lines(sc) if s[0] == "A-WALL")
    kind, q = M.snap(sc, (wall[1] + 0.05, wall[2] - 0.03), 0.5)
    assert kind == "end" and math.hypot(wall[1] - q[0], wall[2] - q[1]) < 1e-6


def test_a_pdf_page_and_a_photo_are_scaled_by_two_clicks(tmp_path):
    M = _M()
    sc = _scene()
    if not P.have_pdf():
        pytest.skip("pypdfium2 is not installed here")
    doc = pdf.Document(title="plan")
    for _ in range(2):
        pg = doc.page(pdf.A4)
        pg.line((20, 20), (190, 20), width=0.5)
        pg.line((20, 20), (20, 150), width=0.5)
    M.load(sc, doc.write(os.path.join(str(tmp_path), "plan.pdf")), page=2)
    p = M.state(sc)
    assert p.kind == "PDF" and p.pages == 2 and p.page == 2 and not p.scaled
    assert len(M.native_lines(sc)) >= 2
    assert M.long_side_m(sc) == pytest.approx(P.FIRST_LONG_SIDE, rel=1e-3)
    s = max(M.floor_lines(sc), key=_length)
    M.set_scale(sc, s[1:3], s[3:5], 17.0)
    s = max(M.floor_lines(sc), key=_length)
    assert p.scaled and _length(s) == pytest.approx(17.0, abs=1e-4)
    # a photo: packed as it came, 40 m long until scaled
    img = bpy.data.images.new("ph", 300, 200)
    img.filepath_raw = os.path.join(str(tmp_path), "photo.png")
    img.file_format = "PNG"
    img.save()
    M.load(sc, img.filepath_raw)
    assert p.kind == "PICTURE" and p.image.packed_file is not None and not p.scaled
    assert M.long_side_m(sc) == pytest.approx(P.FIRST_LONG_SIDE, rel=1e-3)
    a, b = M.corners(sc)[0], M.corners(sc)[1]
    M.set_scale(sc, a, b, 30.0)
    assert M.long_side_m(sc) == pytest.approx(30.0, rel=1e-4)


def test_show_in_the_picture_travel_check_save_and_reopen(tmp_path):
    from fresing_render.blender import travel_check as TC
    M = _M()
    sc = _scene()
    path = _dxf(tmp_path)
    M.load(sc, path)
    p = M.state(sc)
    p.in_picture = True
    ob = M.plan_object(sc)
    tw = M._twin_of(ob)
    assert tw is not None and not tw.hide_render and tw.hide_viewport
    p.fade = 0.5
    assert tw.active_material.node_tree.nodes["Fade"].inputs[0].default_value == pytest.approx(0.5)
    # the travel check lists it, leaves it out of a copy and puts it back
    r = TC.check(sc, "project")
    plans = [x for x in r.listed if x.item.kind == "floor_plan"]
    assert len(plans) == 1
    a = TC.apply(sc, "project", "leave")
    assert ob.name not in sc.collection.objects and not p.text.as_string()
    a.restore()
    assert ob.name in sc.collection.objects and "A-WALL" in p.text.as_string()
    # save, the DXF gone, reopen: all of it inside the project
    f = os.path.join(str(tmp_path), "project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=f)
    os.remove(path)
    bpy.ops.wm.open_mainfile(filepath=f)
    sc = bpy.context.scene
    p = M.state(sc)
    assert M.has_plan(sc) and p.kind == "DXF" and p.in_picture and p.fade == pytest.approx(0.5)
    assert p.image.packed_file is not None and M._twin_of(M.plan_object(sc)) is not None
    assert len(M.floor_lines(sc)) == 5                     # read again from the text kept in the project
    p.layers["A-DOOR"].use = False                          # ticking still works without the file
    assert len(M.floor_lines(sc)) == 4
    # Remove takes everything away
    assert M.remove(sc)
    assert not M.has_plan(sc) and bpy.data.objects.get(M.NAME) is None and bpy.data.objects.get(M.TWIN) is None
    assert p.text is None and p.image is None


def test_the_tour_and_pc_check_set_up(tmp_path):
    M = _M()
    sc = _scene()
    r = M.set_up_test(sc, str(tmp_path), "DXF")
    assert r["wall"] == pytest.approx(M.TEST_HALL[0], abs=1e-4)
    assert "40.30 m" in M.check_test(sc)
    M.turn_by(sc, math.radians(5))
    with pytest.raises(RuntimeError, match="turned"):
        M.check_test(sc)


def test_a_pdf_without_the_pdf_reader_says_so(tmp_path, monkeypatch):
    M = _M()
    sc = _scene()
    doc = pdf.Document(title="plan")
    doc.page(pdf.A4).line((20, 20), (190, 20))
    path = doc.write(os.path.join(str(tmp_path), "plan.pdf"))
    monkeypatch.setattr(P, "have_pdf", lambda: False)
    with pytest.raises(P.PlanError) as e:
        M.load(sc, path)
    assert "pypdfium2" in str(e.value) and "\n" not in str(e.value)
    assert not M.has_plan(sc)
    # a DXF still works
    M.load(sc, _dxf(tmp_path))
    assert M.has_plan(sc)


def test_a_file_that_cannot_be_read_keeps_the_plan_and_a_lost_pdf_says_so(tmp_path, capsys):
    """Task 0619's review: read first, then replace; the Page setting's update never raises and says why."""
    M = _M()
    sc = _scene()
    M.load(sc, _dxf(tmp_path))
    bad = tmp_path / "broken.pdf"
    bad.write_bytes(b"%PDF-1.4 this is not a PDF")
    with pytest.raises(P.PlanError):
        M.load(sc, str(bad))
    p = M.state(sc)
    assert M.has_plan(sc) and p.kind == "DXF" and len(p.layers) == 3        # the DXF is still there
    if not P.have_pdf():
        return
    doc = pdf.Document(title="plan")
    for _ in range(2):
        doc.page(pdf.A4).line((20, 20), (190, 20))
    path = doc.write(os.path.join(str(tmp_path), "two.pdf"))
    M.load(sc, path)
    p.page = 5                                            # past the end: clamped to the last page
    assert p.page == 2
    os.remove(path)
    p.page = 1                                            # the PDF is gone: a sentence, no traceback, page kept
    assert "not on this PC any more" in capsys.readouterr().out
    assert M.has_plan(sc) and p.kind == "PDF"
