"""Task 0760: a part of several bodies split into parts of its own – the reader's record of the bodies, the quick scan's
count and the split of a stored import (``core/bodies.py``), without Blender.

Models: ``tests/data/test_bodies_a.step`` / ``_b.step`` (tools/make_test_bodies.py: SUPPLIER UNIT = one part of 11
bodies and a loose fin, twice; revision B one bolt less, a GUARD and an unnamed bracket more) and
``tests/data/test_composite.step`` (task 0759's supplier shapes)."""

import os

import numpy as np
import pytest

pytest.importorskip("OCP")

from fresing_render.core import bodies as B            # noqa: E402
from fresing_render.importer import step_meta, step_reader  # noqa: E402

HERE = os.path.dirname(__file__)
BODIES_A = os.path.join(HERE, "data", "test_bodies_a.step")
BODIES_B = os.path.join(HERE, "data", "test_bodies_b.step")
COMPOSITE = os.path.join(HERE, "data", "test_composite.step")
NAMED = ["BASE", "COLUMN", "ARM", "", "", "CYL BARREL", "CYL ROD"] + ["ISO 4017 - M10 x 30"] * 4


def _read(path, tmp):
    info = step_reader.read_step(path, str(tmp), "draft", workers=0)
    return info, dict(np.load(os.path.join(str(tmp), "meshes.npz")))


@pytest.fixture(scope="module")
def read_a(tmp_path_factory):
    return _read(BODIES_A, tmp_path_factory.mktemp("bodies_a"))


@pytest.fixture(scope="module")
def read_b(tmp_path_factory):
    return _read(BODIES_B, tmp_path_factory.mktemp("bodies_b"))


def _unit(info):
    return next(m for m, meta in enumerate(info["meshes"]) if meta["name"] == "SUPPLIER UNIT")


def _box(arrays, mid, faces):
    st, p, t = arrays[f"f{mid}"], arrays[f"p{mid}"], arrays[f"t{mid}"]
    tri = np.concatenate([np.arange(st[k], st[k + 1]) for k in faces])
    pts = p[t[tri]].reshape(-1, 3) * 1000.0
    return pts.min(axis=0), pts.max(axis=0)


# ---- the reader ---------------------------------------------------------------------------------------------------

def test_the_reader_records_each_face_s_body_and_the_bodies_names(read_a):
    info, arrays = read_a
    mid = _unit(info)
    meta = info["meshes"][mid]
    assert meta["bodies"] == NAMED + [""]                          # the loose fin last, no name
    assert meta["loose"] == 11
    b = arrays[f"b{mid}"]
    assert len(b) == len(arrays[f"f{mid}"]) - 1                    # one per meshed face
    assert sorted(set(b.tolist())) == list(range(12))
    lo, hi = _box(arrays, mid, np.nonzero(b == 0)[0])              # BASE is the plate
    assert np.allclose(lo, (0, 0, 0), atol=0.5) and np.allclose(hi, (300, 160, 20), atol=0.5)
    lo, hi = _box(arrays, mid, np.nonzero(b == 2)[0])              # ARM the beam on the column
    assert np.allclose(lo, (130, 65, 220), atol=0.5) and np.allclose(hi, (350, 95, 244), atol=0.5)


def test_a_part_of_one_body_has_no_body_record(read_a):
    info, arrays = read_a
    frame = next(m for m, meta in enumerate(info["meshes"]) if meta["name"] == "FRAME")
    assert "bodies" not in info["meshes"][frame] and f"b{frame}" not in arrays


def test_the_composite_shapes_are_counted_the_same_by_the_scan_and_the_reader(tmp_path):
    info, _arrays = _read(COMPOSITE, tmp_path)
    by_reader = {m["name"]: len(m["bodies"]) for m in info["meshes"] if m.get("bodies")}
    scan = step_meta.scan(COMPOSITE)
    by_scan = {p["name"]: p["bodies"] for p in scan["parts"] if p.get("bodies", 0) >= 2}
    assert by_reader == by_scan == {"TWO BODIES COLOURS": 2, "TWO BODIES ONE": 2, "PAINTED FACE BODY": 2,
                                    "SOLID AND SURFACES": 2, "MACHINE AS ONE PART": 8}


def test_the_quick_scan_counts_the_bodies_and_the_copies():
    scan = step_meta.scan(BODIES_A)
    unit = next(p for p in scan["parts"] if p["name"] == "SUPPLIER UNIT")
    assert unit["bodies"] == 12 and unit["copies"] == 2
    assert B.count_scan(scan) == (2, 24, 12)
    assert "2 parts of several bodies (24 bodies in all)" in B.line(*B.count_scan(scan), on=False)


# ---- the split ----------------------------------------------------------------------------------------------------

def _split(info, arrays, **kw):
    return B.split(info["nodes"], info["meshes"], arrays, **kw)


def test_off_leaves_the_import_exactly_as_it_is(read_a):
    info, arrays = read_a
    nodes, metas, arr = _split(info, arrays)
    assert nodes is info["nodes"] and metas is info["meshes"] and arr is arrays
    nodes, metas, arr = _split(info, arrays, split_all=False, by_name={"FRAME": True})   # one body: nothing to do
    assert nodes is info["nodes"]


def test_each_copy_becomes_a_sub_assembly_with_a_part_per_body(read_a):
    info, arrays = read_a
    nodes, metas, arr = _split(info, arrays, split_all=True)
    units = [i for i, n in enumerate(nodes) if n["name"] == "SUPPLIER UNIT"]
    assert len(units) == 2
    for i in units:
        n = nodes[i]
        assert n["kind"] == "assembly" and n["mesh"] == -1 and n["split"] == 12
        kids = [k for k in nodes if k["parent"] == i]
        names = [k["name"] for k in kids]
        assert names[:2] == ["BASE", "COLUMN"]                        # biggest first (the box's volume)
        assert names.count("ISO 4017 - M10 x 30") == 4                # a shared file name is kept ...
        assert names[-1] == "SUPPLIER UNIT surfaces"                  # the loose fin together, last
        assert {"SUPPLIER UNIT body 1", "SUPPLIER UNIT body 2"} <= set(names)
        made = {k["name"] for k in kids if k.get("made_name")}
        assert made == {"SUPPLIER UNIT body 1", "SUPPLIER UNIT body 2", "SUPPLIER UNIT surfaces",
                        "ISO 4017 - M10 x 30"}                        # ... but pairs by shape and place
        assert len({k["uid"] for k in kids}) == 12                    # every body an ID of its own
        assert all(k["uid"].startswith(n["uid"] + "/") for k in kids)
    a, b = units                                                       # the copies share the bodies' meshes
    assert [k["mesh"] for k in nodes if k["parent"] == a] == [k["mesh"] for k in nodes if k["parent"] == b]


def test_the_bodies_together_are_the_part(read_a):
    info, arrays = read_a
    mid = _unit(info)
    nodes, metas, arr = _split(info, arrays, split_all=True)
    i = next(i for i, n in enumerate(nodes) if n["name"] == "SUPPLIER UNIT")
    kids = [k for k in nodes if k["parent"] == i]
    assert sum(len(arr[f"t{k['mesh']}"]) for k in kids) == len(arrays[f"t{mid}"])
    faces = sorted(f for k in kids for f in metas[k["mesh"]]["faces"])
    assert faces == list(range(len(arrays[f"f{mid}"]) - 1))       # every CAD face on exactly one body
    for k in kids:                                                  # in the part's own coordinates
        m = metas[k["mesh"]]
        lo, hi = np.array(m["bbox"][0]) * 1000, np.array(m["bbox"][1]) * 1000
        if k["name"] == "BASE":
            assert np.allclose(lo, (0, 0, 0), atol=0.5) and np.allclose(hi, (300, 160, 20), atol=0.5)


def test_each_body_keeps_its_colour_and_the_painted_face(read_a):
    info, arrays = read_a
    nodes, metas, arr = _split(info, arrays, split_all=True)
    i = next(i for i, n in enumerate(nodes) if n["name"] == "SUPPLIER UNIT")
    by = {k["name"]: k for k in nodes if k["parent"] == i}

    def rgb(c):
        return tuple(round(v * 255) for v in c)
    assert rgb(by["COLUMN"]["color"]) == (221, 113, 0)
    assert rgb(by["CYL BARREL"]["color"]) == (46, 91, 138)
    base = by["BASE"]
    assert rgb(base["color"]) == (150, 152, 150)
    m = metas[base["mesh"]]
    red = [k for k, c in enumerate(m["palette"]) if rgb(c) == (190, 40, 40)]
    assert red and int(np.sum(arr[f"c{base['mesh']}"] == red[0])) > 0      # its top face still red


def test_round_faces_for_joints_go_with_their_body(read_a):
    info, arrays = read_a
    nodes, metas, arr = _split(info, arrays, split_all=True)
    i = next(i for i, n in enumerate(nodes) if n["name"] == "SUPPLIER UNIT")
    barrel = next(k for k in nodes if k["parent"] == i and k["name"] == "CYL BARREL")
    m = metas[barrel["mesh"]]
    assert m["axes"] and len(m["axis_faces"]) % 3 == 0
    n_tris = len(arr[f"t{barrel['mesh']}"])
    for t in range(len(m["axis_faces"]) // 3):
        start, count, ax = m["axis_faces"][3 * t: 3 * t + 3]
        assert 0 <= start and start + count <= n_tris and 0 <= ax < len(m["axes"])


def test_a_choice_by_name_wins_over_the_tick(read_a):
    info, arrays = read_a
    nodes, _m, _a = _split(info, arrays, split_all=True, by_name={"SUPPLIER UNIT": False})
    assert nodes is info["nodes"]
    nodes, _m, _a = _split(info, arrays, split_all=False, by_name={"SUPPLIER UNIT": True})
    assert sum(1 for n in nodes if n.get("split")) == 2
    assert B.wanted("X", False, {"X": True}) and not B.wanted("X", True, {"X": False}) and B.wanted("Y", True, {})


def test_past_the_limit_the_smallest_go_together(read_a):
    info, arrays = read_a
    nodes, metas, _arr = _split(info, arrays, split_all=True, limit=5)
    i = next(i for i, n in enumerate(nodes) if n["name"] == "SUPPLIER UNIT")
    names = [k["name"] for k in nodes if k["parent"] == i]
    assert names[:2] == ["BASE", "COLUMN"] and len(names) == 7
    assert names[-2:] == ["SUPPLIER UNIT small pieces", "SUPPLIER UNIT surfaces"]
    assert "small pieces" in B.line(2, 24, 1500, on=True) and "1,500" in B.line(2, 24, 1500, on=True)


def test_revision_b_has_one_bolt_less_and_two_bodies_more(read_b):
    info, arrays = read_b
    meta = info["meshes"][_unit(info)]
    assert meta["bodies"].count("ISO 4017 - M10 x 30") == 3 and "GUARD" in meta["bodies"]
    assert len(meta["bodies"]) == 13                               # 11 - 1 + 2 bodies, and the fin


def test_a_body_without_triangles_and_broken_records_split_nothing(read_a):
    info, arrays = read_a
    mid = _unit(info)
    broken = dict(arrays)
    broken[f"b{mid}"] = arrays[f"b{mid}"][:-1]                     # one face short
    nodes, _m, _a = _split(info, broken, split_all=True)
    assert nodes is info["nodes"]
    assert B.plan_mesh(arrays, mid, dict(info["meshes"][mid], bodies=["only"]), "X") == []
