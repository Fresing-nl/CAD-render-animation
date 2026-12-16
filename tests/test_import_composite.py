"""Task 0759: supplier files – composites of surfaces, parts of several bodies, loose patches of which some are inside
out, a part of only curves (tests/data/test_composite.step, written by tools/make_test_composite.py).

Before 0759 the STEP reader lost every body's colour (a part of several bodies came in without colour, or in the colour
of one painted face), left inside-out patches pointing inwards and made an empty part of a part without faces."""

import json
import os

import numpy as np
import pytest

pytest.importorskip("OCP")

from fresing_render.core import import_options as IO      # noqa: E402
from fresing_render.importer import step_meta, step_reader  # noqa: E402

HERE = os.path.dirname(__file__)
COMPOSITE = os.path.join(HERE, "data", "test_composite.step")

RED, BLUE, GREEN, GREY = (190, 40, 40), (46, 91, 138), (76, 107, 63), (150, 152, 150)
ORANGE, YELLOW, DARK, WHITE = (221, 113, 0), (230, 190, 40), (40, 40, 40), (235, 235, 230)


def _close(c, rgb) -> bool:
    return c is not None and all(abs(a - b / 255.0) < 0.003 for a, b in zip(c, rgb))


@pytest.fixture(scope="module")
def read(tmp_path_factory):
    out = str(tmp_path_factory.mktemp("composite"))
    info = step_reader.read_step(COMPOSITE, out, "normal", workers=0)
    arrays = dict(np.load(os.path.join(out, "meshes.npz")))
    return info, arrays


def _parts(info, name):
    return [n for n in info["nodes"] if n["kind"] == "part" and n["name"] == name]


def _tri_colours(info, arrays, node):
    """Per triangle: its colour (the face's palette colour, else the part's) and its centre in the part (mm)."""
    mid = node["mesh"]
    meta = info["meshes"][mid]
    p, t = arrays[f"p{mid}"], arrays[f"t{mid}"]
    c = arrays.get(f"c{mid}")
    cols = [meta["palette"][int(k)] if c is not None and k >= 0 else node["color"]
            for k in (c if c is not None else np.full(len(t), -1))]
    centres = p[t].mean(axis=1) * 1000.0
    return cols, centres


def test_each_body_keeps_its_colour(read):
    info, arrays = read
    for node in _parts(info, "TWO BODIES COLOURS"):          # both copies
        cols, cen = _tri_colours(info, arrays, node)
        left = cen[:, 0] < 65.0                               # the red box at x 0…60, the blue one at 70…110
        assert all(_close(c, RED) for c, l in zip(cols, left) if l)
        assert all(_close(c, BLUE) for c, l in zip(cols, left) if not l)


def test_one_colour_on_every_body_is_one_coloured_part(read):
    info, arrays = read
    one = _parts(info, "TWO BODIES ONE")
    plain = [n for n in one if _close(n["color"], GREEN)]
    painted = [n for n in one if _close(n["color"], BLUE)]
    assert len(plain) == 1 and len(painted) == 1, [n["color"] for n in one]   # the assembly's paint wins
    mid = one[0]["mesh"]
    assert info["meshes"][mid]["palette"] == [] and f"c{mid}" not in arrays     # no face colours: one coloured part


def test_a_face_colour_wins_over_its_body(read):
    info, arrays = read
    node = _parts(info, "PAINTED FACE BODY")[0]
    cols, cen = _tri_colours(info, arrays, node)
    for c, (x, _y, z) in zip(cols, cen):
        if x > 85.0:
            assert _close(c, BLUE)                            # the second body
        elif abs(z - 25.0) < 1e-3:
            assert _close(c, ORANGE)                          # the painted top face
        else:
            assert _close(c, GREY)                            # the rest of its body


def test_surfaces_and_solids_in_one_part(read):
    info, arrays = read
    assert _close(_parts(info, "SURFACE COMPOSITE")[0]["color"], WHITE)
    node = _parts(info, "SOLID AND SURFACES")[0]
    cols, cen = _tri_colours(info, arrays, node)
    fin = (cen[:, 2] > 20.0 + 1e-3) | (cen[:, 1] < -1e-3)    # the fin: in front of the block and above it
    assert any(fin) and all(_close(c, YELLOW) for c, f in zip(cols, fin) if f)
    assert all(_close(c, GREY) for c, f in zip(cols, fin) if not f)


def test_a_whole_machine_as_one_part(read):
    info, arrays = read
    node = _parts(info, "MACHINE AS ONE PART")[0]
    cols, cen = _tri_colours(info, arrays, node)
    seen = set()
    for c, (x, y, z) in zip(cols, cen):
        if z > 156.0 - 1e-3 and np.hypot(x - 130.0, y - 50.0) < 18.5:
            want = BLUE                                       # the motor
        elif z < 20.0 + 1e-3 and not (abs(z - 20.0) < 1e-3 and np.hypot(*min(
                ((x - bx, y - by) for bx, by in ((60, 15), (140, 15), (60, 85), (140, 85))),
                key=lambda d: np.hypot(*d))) < 5.5) and not (10 < x < 40 and 35 < y < 65 and abs(z - 20) < 1e-3):
            want = RED if abs(z - 20.0) < 1e-3 else GREY      # the base: its top painted red
        else:
            continue                                          # column, arm and bolts: checked by their colours below
        assert _close(c, want), (x, y, z, c)
        seen.add(want)
    assert seen == {BLUE, RED, GREY}
    palette = info["meshes"][node["mesh"]]["palette"]
    for rgb in (GREY, RED, ORANGE, BLUE, DARK):
        assert any(_close(c, rgb) for c in palette), rgb
    assert _close(node["color"], ORANGE)                      # the colour most of its surface has (not the bolts')


def _outward(info, arrays, name, axis_x=False):
    node = _parts(info, name)[0]
    mid = node["mesh"]
    p, t, nrm = arrays[f"p{mid}"], arrays[f"t{mid}"], arrays[f"n{mid}"]
    v0, v1, v2 = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    c = (v0 + v1 + v2) / 3.0
    if axis_x:
        out = c.copy()
        out[:, 0] = 0.0
    else:
        out = c - p.mean(axis=0)
    winding = np.einsum("ij,ij->i", fn, out)
    normals = np.einsum("ij,ij->i", nrm[t[:, 0]], fn)
    return int((winding > 0).sum()), len(t), int((normals > 0).sum())


def test_inside_out_patches_are_turned_one_way(read):
    info, arrays = read
    out, n, agree = _outward(info, arrays, "PATCHES INSIDE OUT", axis_x=True)
    assert out == n and agree == n, (out, n, agree)           # 5 of 12 loose patches were inside out
    out, n, agree = _outward(info, arrays, "BOX OF PATCHES")
    assert out == n and agree == n, (out, n, agree)           # a closed box of loose faces: outwards


def _shape(occ, maker):
    import importlib.util
    spec = importlib.util.spec_from_file_location("mk", os.path.join(HERE, "..", "tools", "make_test_composite.py"))
    mk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mk)
    return mk, getattr(mk, maker)()


def test_a_sheet_that_is_one_way_stays_as_it_is():
    occ = step_reader._occ()
    mk, tray = _shape(occ, "tray")
    turned: list = []
    step_reader._mesh_shape(occ, tray, 0.001, 0.5, turned=turned)
    assert turned == []
    # the same sheet with EVERY face turned the other way is one way too: an open sheet is never turned as a whole
    rev = mk.compound([f.Reversed() for f in mk.faces(tray)])
    step_reader._mesh_shape(occ, rev, 0.001, 0.5, turned=turned)
    assert turned == []
    # a solid is never looked at
    step_reader._mesh_shape(occ, mk.box(0, 0, 0, 10, 10, 10), 0.001, 0.5, turned=turned)
    assert turned == [] and step_reader._open_sides(occ, mk.box(0, 0, 0, 10, 10, 10)) is None


def test_the_smaller_side_of_a_sheet_is_turned():
    occ = step_reader._occ()
    mk, hood = _shape(occ, "hood")
    turned: list = []
    step_reader._mesh_shape(occ, hood, 0.001, 0.5, turned=turned)
    assert sorted(turned) == list(mk.INSIDE_OUT)


def test_a_part_without_faces_is_left_out_and_said(read, tmp_path):
    info, _arrays = read
    assert not _parts(info, "CURVES ONLY")
    rows = [r for r in info["left_out"] if r["reason"] == "no_faces"]
    assert [r["name"] for r in rows] == ["CURVES ONLY"]
    lines = IO.summary(info["left_out"])
    assert [(r, n) for r, n, _w, _names in lines] == [("no_faces", 1)]
    assert IO.reason_text("no_faces", 1) == "1 part with only lines or points, no faces (nothing to show)"


def test_a_file_of_only_curves_says_so(tmp_path):
    occ = step_reader._occ()
    mk, wires = _shape(occ, "curves")
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_StepModelType, STEPControl_Writer
    w = STEPControl_Writer()
    w.Transfer(wires, STEPControl_StepModelType.STEPControl_AsIs)
    path = str(tmp_path / "curves.step")
    assert w.Write(path) == IFSelect_RetDone
    with pytest.raises(RuntimeError, match="only lines or points"):
        step_reader.read_step(path, str(tmp_path / "out"), "draft", workers=0)


def test_helper_processes_give_the_same(read, tmp_path):
    info, arrays = read
    info2 = step_reader.read_step(COMPOSITE, str(tmp_path), "normal", workers=2)
    assert info2["stats"]["mesh_helpers"] >= 1
    arrays2 = dict(np.load(os.path.join(tmp_path, "meshes.npz")))
    assert [n["color"] for n in info["nodes"]] == [n["color"] for n in info2["nodes"]]
    assert [m["palette"] for m in info["meshes"]] == [m["palette"] for m in info2["meshes"]]
    for k, v in arrays.items():
        assert np.array_equal(v, arrays2[k]), k


def test_the_import_window_reads_the_bodies_colours():
    scan = step_meta.scan(COMPOSITE)
    parts = {p["name"]: p for p in scan["parts"]}
    assert parts["TWO BODIES ONE"]["colour"] == "#4C6B3F" and parts["TWO BODIES ONE"]["faces"] == {}
    two = parts["TWO BODIES COLOURS"]
    assert {two["colour"], *two["faces"]} == {"#BE2828", "#2E5B8A"}
    rows = {r.hex for r in IO.rows_from_scan(scan)}
    assert {"#BE2828", "#2E5B8A", "#4C6B3F", "#E6BE28", "#DD7100"} <= rows


def test_the_cache_says_its_version(read):
    info, _arrays = read
    assert info["version"] == step_reader.CACHE_VERSION == 12
    assert json.dumps(info)                                    # plain data
