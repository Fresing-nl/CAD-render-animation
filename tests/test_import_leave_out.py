"""Import popup options (task 0342), without Blender: the STEP reader leaves out small parts, bolts / nuts / washers and
unticked sub-assemblies before meshing, makes fasteners simple, and the import job keys its cache by these options.

Model: ``tests/data/test_crane_a.step`` (made-up crane: ISO 4762 / ISO 4017 bolts, three sub-assemblies)."""

import json
import os

import numpy as np
import pytest

from fresing_render.core import import_options as IO
from fresing_render.core import simple_fasteners as SF
from fresing_render.importer import runner, step_meta, step_reader

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module")
def full(tmp_path_factory):
    out = tmp_path_factory.mktemp("full")
    return step_reader.read_step(CRANE, str(out), "draft", workers=0), str(out)


def _read(tmp_path, leave, quality="draft"):
    out = tmp_path / "c"
    return step_reader.read_step(CRANE, str(out), quality, workers=0, leave=leave), str(out)


def _parts(info):
    return [n for n in info["nodes"] if n["kind"] == "part"]


def test_defaults_leave_nothing_out(full, tmp_path):
    assert IO.leave_options() == {} and step_reader.leave_options({"min_mm": 0, "fasteners": "include"}) == {}
    info, _ = _read(tmp_path, {})
    assert [n["uid"] for n in info["nodes"]] == [n["uid"] for n in full[0]["nodes"]]
    assert info["left_out"] == [] and info["leave"] == {}


def test_small_parts_are_left_out_before_meshing(full, tmp_path):
    info, folder = _read(tmp_path, IO.leave_options(min_mm=300))
    sizes = IO.sizes_from_tree(full[0])
    small = IO.count_smaller(sizes, 300)
    assert 0 < small < len(sizes)
    assert len(_parts(info)) == len(sizes) - small and len(info["left_out"]) == small
    assert {r["reason"] for r in info["left_out"]} == {"size"}
    assert all(r["size_mm"] < 300 for r in info["left_out"])
    # nothing left out was meshed: fewer unique meshes, and the kept parts keep their uids
    assert len(info["meshes"]) < len(full[0]["meshes"])
    assert {n["uid"] for n in _parts(info)} <= {n["uid"] for n in _parts(full[0])}
    with np.load(os.path.join(folder, "meshes.npz")) as arrays:
        assert len([k for k in arrays.files if k.startswith("p")]) == len(info["meshes"])
    # every kept node's parent is a kept assembly
    for n in info["nodes"]:
        assert n["parent"] < 0 or info["nodes"][n["parent"]]["kind"] == "assembly"


def test_fasteners_left_out_by_their_names(full, tmp_path):
    info, _ = _read(tmp_path, IO.leave_options(fasteners=IO.FASTENERS_LEAVE))
    names = {n["name"] for n in _parts(info)}
    assert not any(step_reader.is_standard_part(nm) for nm in names)
    want = sum(1 for n in _parts(full[0]) if step_reader.is_standard_part(n["name"]))
    assert want and len(info["left_out"]) == want and {r["reason"] for r in info["left_out"]} == {"fasteners"}
    assert IO.fastener_copies(step_meta.scan(CRANE)) == want       # the window's count = what is left out


def test_an_unticked_sub_assembly_is_not_made(full, tmp_path):
    tree = step_meta.scan(CRANE)["tree"]
    boom = next(r for r in tree if r[1] == "BOOM.ASM")
    info, _ = _read(tmp_path, IO.leave_options(skip=[boom[0], "NOT IN THE FILE#1"]))
    uids = {n["uid"] for n in info["nodes"]}
    assert not any(u == boom[0] or u.startswith(boom[0] + "/") for u in uids)
    assert len(info["left_out"]) == boom[3] and {r["reason"] for r in info["left_out"]} == {"subassembly"}
    assert info["skip_not_found"] == ["NOT IN THE FILE#1"]
    assert IO.tree_left(tree, [r is not boom for r in tree]) == boom[3]


def test_a_sub_assembly_that_loses_every_part_is_not_made(full, tmp_path):
    big = max(IO.sizes_from_tree(full[0]))
    with pytest.raises(RuntimeError, match="Every part was left out"):
        _read(tmp_path, IO.leave_options(min_mm=big + 1))
    # the hydraulic cylinder is two big parts, the boom and trolley hold small pins: a size that empties some
    info, _ = _read(tmp_path, IO.leave_options(min_mm=300))
    nodes = info["nodes"]
    holds = set()
    for n in nodes:
        if n["kind"] == "part":
            p = n["parent"]
            while p >= 0:
                holds.add(p)
                p = nodes[p]["parent"]
    assert all(i in holds for i, n in enumerate(nodes) if n["kind"] == "assembly")
    made = {n["uid"] for n in nodes if n["kind"] == "assembly"}
    emptied = {n["uid"] for n in full[0]["nodes"] if n["kind"] == "assembly"} - made
    assert all(any(r["uid"].startswith(u + "/") for r in info["left_out"]) for u in emptied)


def test_reasons_go_in_order_and_the_report_counts_them(full, tmp_path):
    tree = step_meta.scan(CRANE)["tree"]
    cyl = next(r for r in tree if r[1].startswith("HYDRAULIC"))
    info, _ = _read(tmp_path, IO.leave_options(min_mm=260, fasteners="LEAVE", skip=[cyl[0]]))
    reasons = [r["reason"] for r in info["left_out"]]
    assert set(reasons) == {"subassembly", "fasteners", "size"}
    lines = IO.summary(info["left_out"], 260, welds=2)
    assert [ln[0] for ln in lines] == ["subassembly", "fasteners", "size", "welds"]
    assert sum(ln[1] for ln in lines[:3]) == len(info["left_out"]) and lines[3][1] == 2
    assert "smaller than 260 mm" in lines[2][2]
    assert "×" in lines[1][3] or lines[1][1] == 1        # repeated names counted ("ISO 4762 … ×4")


def test_simple_fasteners_are_lighter_and_keep_their_box(full, tmp_path):
    info, folder = _read(tmp_path, IO.leave_options(fasteners="SIMPLE"), quality="normal")
    out2 = tmp_path / "n"
    normal = step_reader.read_step(CRANE, str(out2), "normal", workers=0)
    a = np.load(os.path.join(folder, "meshes.npz"))
    b = np.load(os.path.join(str(out2), "meshes.npz"))
    by_name = {m["name"]: k for k, m in enumerate(normal["meshes"])}
    made = 0
    for k, m in enumerate(info["meshes"]):
        if not step_reader.is_standard_part(m["name"]):
            assert not m.get("simple")
            continue
        made += 1
        assert m.get("simple")
        j = by_name[m["name"]]
        assert m["tris"] < normal["meshes"][j]["tris"]
        pa, pb = a[f"p{k}"], b[f"p{j}"]
        np.testing.assert_allclose(pa.min(0), pb.min(0), atol=2e-4)
        np.testing.assert_allclose(pa.max(0), pb.max(0), atol=2e-4)
        assert m["key"] != normal["meshes"][j]["key"]          # never taken for a full bolt at a model update
    assert made


def test_simple_shapes():
    o, d = np.zeros(3), np.array([0.0, 0.0, 1.0])
    p, n, t = SF.prism(o, d, 0.01, 0.0, 0.005, 6, smooth=False)
    assert len(t) == 6 * 2 + 2 * 4
    v0, v1, v2 = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    centre = p.mean(0)
    assert ((fn * ((v0 + v1 + v2) / 3 - centre)).sum(1) > 0).all()        # every face points out
    p, n, t = SF.ring_solid(o, d, 0.01, 0.005, 0.0, 0.002, 12)
    assert len(t) == 12 * 8
    assert SF.kind_group("eye_bolt") == "" and SF.kind_group("hex_nut") == "nut"
    assert SF.size_of("M12") == 12.0 and SF.size_of("M2,5") == 2.5 and SF.size_of(None) == 0.0


def test_the_job_keys_its_cache_by_the_options(tmp_path):
    plain = runner.ImportJob(CRANE, "draft", str(tmp_path))
    assert plain.cache_dir == runner.cache_dir_for(CRANE, "draft", str(tmp_path))     # as before
    assert "--leave" not in plain.command()
    small = runner.ImportJob(CRANE, "draft", str(tmp_path), leave={"min_mm": 10})
    simple = runner.ImportJob(CRANE, "draft", str(tmp_path), leave={"fasteners": "simple"})
    assert len({plain.cache_dir, small.cache_dir, simple.cache_dir}) == 3
    assert small.command()[-2:] == ["--leave", small.leave_file]


def test_the_job_reads_with_the_options_and_cleans_up(tmp_path):
    job = runner.ImportJob(CRANE, "draft", str(tmp_path), leave={"fasteners": "leave"})
    job.start()
    assert os.path.isfile(job.leave_file)
    import time
    while not job.poll():
        time.sleep(0.1)
    assert not job.error, job.error
    assert not os.path.exists(job.leave_file)
    with open(os.path.join(job.cache_dir, "tree.json"), encoding="utf-8") as fh:
        head = json.load(fh)
    assert head["leave"] == {"fasteners": "leave"} and head["left_out"]
    # an import of the same file with every part keeps this cache (other options: not an older copy)
    plain = runner.ImportJob(CRANE, "draft", str(tmp_path))
    plain.start()
    while not plain.poll():
        time.sleep(0.1)
    assert runner.cache_is_valid(job.cache_dir) and runner.cache_is_valid(plain.cache_dir)


def test_saved_choices_are_cleaned():
    got = IO.clean_saved({"finish": "MATERIAL", "min_mm": "12", "fasteners": "SIMPLE", "quality": "huge",
                          "rows": {"#FFFFFF": ("PAINT", "")}, "skip": ["A#1"]})
    assert got["finish"] == "MATERIAL" and got["min_mm"] == 12.0 and got["fasteners"] == "SIMPLE"
    assert got["quality"] == "normal" and "rows" not in got and "skip" not in got
    assert IO.clean_saved(None)["fasteners"] == "INCLUDE"
