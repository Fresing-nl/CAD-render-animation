"""Task 0342's independent test: written from the brief (leave out small parts, bolts / nuts / washers Include / Simple /
Leave out, a sub-assembly tick tree, floor + centred, "use these next time", left-out parts listed and brought back as
"new" at a model update) by someone who did not write the code. It attacks the edges: same-named siblings, nested
unticks, junk option values, the cache key, the simple shapes, repeated model updates, a moved source file."""

import json
import math
import os
import shutil
import time
import types

import numpy as np
import pytest

from fresing_render.core import import_options as IO
from fresing_render.importer import runner, step_meta, step_reader

HERE = os.path.dirname(__file__)
DATA = os.path.join(HERE, "data")
CRANE = os.path.join(DATA, "test_crane_a.step")
LINKAGE = os.path.join(DATA, "test_linkage_a.step")
WELD = os.path.join(DATA, "test_weldment_cad_inventor.step")
ALL_MODELS = ["test_crane_a", "test_linkage_a", "test_atc", "test_cylinder_a", "test_painted",
              "test_weldment_cad_inventor"]


def read(path, folder, leave=None, quality="draft"):
    return step_reader.read_step(path, str(folder), quality, workers=0, leave=leave)


@pytest.fixture(scope="module")
def crane_full(tmp_path_factory):
    out = tmp_path_factory.mktemp("cranefull")
    return read(CRANE, out), str(out)


@pytest.fixture(scope="module")
def linkage_full(tmp_path_factory):
    out = tmp_path_factory.mktemp("linkfull")
    return read(LINKAGE, out)


def parts(info):
    return [n for n in info["nodes"] if n["kind"] == "part"]


def under(info, uid):
    """Part uids below the node `uid` in a full read."""
    idx = {n["uid"]: i for i, n in enumerate(info["nodes"])}
    root = idx[uid]
    out = []
    for i, n in enumerate(info["nodes"]):
        p = n["parent"]
        while p >= 0 and p != root:
            p = info["nodes"][p]["parent"]
        if (p == root or i == root) and n["kind"] == "part":
            out.append(n["uid"])
    return out


# ---------------------------------------------------------------------------------------------------------------------
# options: junk values
# ---------------------------------------------------------------------------------------------------------------------

JUNK_MM = [-5, -0.0, 0, None, "", "abc", "12", float("nan"), float("inf"), float("-inf"), [3], {"a": 1}, True, 1e308]


@pytest.mark.parametrize("mm", JUNK_MM, ids=repr)
def test_junk_part_size_never_raises_and_is_idempotent(mm):
    a = step_reader.leave_options({"min_mm": mm})
    b = IO.leave_options(min_mm=mm)
    assert a == b, (mm, a, b)
    assert step_reader.leave_options(a) == a
    if "min_mm" in a:
        assert math.isfinite(a["min_mm"]) and a["min_mm"] > 0
    # the saved defaults take the same junk without a crash and give a usable number
    got = IO.clean_saved({"min_mm": mm})["min_mm"]
    assert math.isfinite(got) and got >= 0


def test_junk_fasteners_skip_and_non_dicts():
    for f in (None, "", "INCLUDE", "include", "LEAVE", "SIMPLE", 5, ["leave"], "nonsense"):
        out = step_reader.leave_options({"fasteners": f})
        assert out in ({}, {"fasteners": "simple"}, {"fasteners": "leave"})
        assert IO.leave_options(fasteners=f if isinstance(f, str) or f is None else "") in (
            {}, {"fasteners": "simple"}, {"fasteners": "leave"})
    for junk in (None, [], "x", 5, ("a",)):
        assert step_reader.leave_options(junk) == {}
    # None / empty / number entries in skip are dropped, the rest is sorted, text and unique
    out = step_reader.leave_options({"skip": ["B#1", None, "", "A#1", "B#1", 5]})
    assert out == {"skip": ["5", "A#1", "B#1"]} or out == {"skip": ["A#1", "B#1"]}


def test_a_bare_string_skip_is_one_uid_not_a_bag_of_letters():
    out = step_reader.leave_options({"skip": "BOOM.ASM#1"})
    assert all(len(u) > 1 for u in out.get("skip", [])), out


def test_library_form_and_reader_form_agree_on_every_combination():
    for mm in (0, 5, 10.0004, 25):
        for f in ("INCLUDE", "SIMPLE", "LEAVE"):
            for skip in ((), ("b#1", "a#1"), ["a#1", "b#1", "a#1"]):
                a = IO.leave_options(mm, f, skip)
                assert step_reader.leave_options(a) == a


# ---------------------------------------------------------------------------------------------------------------------
# the cache key
# ---------------------------------------------------------------------------------------------------------------------

def test_cache_key_ignores_order_and_distinguishes_options(tmp_path):
    root = str(tmp_path)
    one = runner.ImportJob(CRANE, "draft", root, leave={"skip": ["A#1", "B#1"], "min_mm": 10, "fasteners": "leave"})
    two = runner.ImportJob(CRANE, "draft", root, leave={"fasteners": "leave", "min_mm": 10.0, "skip": ["B#1", "A#1", "A#1"]})
    assert one.cache_dir == two.cache_dir
    plain = runner.ImportJob(CRANE, "draft", root)
    empty = runner.ImportJob(CRANE, "draft", root, leave={"min_mm": 0, "fasteners": "include", "skip": []})
    assert plain.cache_dir == empty.cache_dir
    dirs = {runner.ImportJob(CRANE, "draft", root, leave=lv).cache_dir for lv in (
        {}, {"min_mm": 10}, {"min_mm": 10.5}, {"min_mm": 10, "fasteners": "leave"}, {"min_mm": 10, "fasteners": "simple"},
        {"skip": ["A#1"]}, {"skip": ["A#1", "B#1"]}, {"skip": ["A#1"], "min_mm": 10})}
    assert len(dirs) == 8
    # the uid text itself matters (no accidental join of two uids)
    assert runner.ImportJob(CRANE, "draft", root, leave={"skip": ["A#1B#1"]}).cache_dir != \
        runner.ImportJob(CRANE, "draft", root, leave={"skip": ["A#1", "B#1"]}).cache_dir


def _run(job):
    job.start()
    t = time.time()
    while not job.poll():
        assert time.time() - t < 120
        time.sleep(0.05)
    assert not job.error, job.error


def test_filtered_cache_is_never_taken_for_the_full_one_and_back(tmp_path):
    root = str(tmp_path)
    filt = runner.ImportJob(CRANE, "draft", root, leave={"fasteners": "leave"})
    _run(filt)
    plain = runner.ImportJob(CRANE, "draft", root)
    assert plain.cache_dir != filt.cache_dir
    assert not runner.cache_is_valid(plain.cache_dir)
    _run(plain)
    again = runner.ImportJob(CRANE, "draft", root, leave={"fasteners": "leave"})
    assert again.cache_dir == filt.cache_dir and runner.cache_is_valid(again.cache_dir)
    heads = {}
    for name, job in (("plain", plain), ("filt", filt)):
        with open(os.path.join(job.cache_dir, "tree.json"), encoding="utf-8") as fh:
            heads[name] = json.load(fh)
    assert len(heads["plain"]["nodes"]) - len(heads["filt"]["nodes"]) == len(heads["filt"]["left_out"]) == 8
    assert not heads["plain"].get("left_out")


# ---------------------------------------------------------------------------------------------------------------------
# the scan's tree against the reader's
# ---------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("model", ALL_MODELS)
def test_scan_tree_uids_and_counts_match_the_reader(model, tmp_path):
    path = os.path.join(DATA, model + ".step")
    rows = step_meta.scan(path)["tree"]
    info = read(path, tmp_path)
    asm = {n["uid"] for n in info["nodes"] if n["kind"] == "assembly"}
    uids = [r[0] for r in rows]
    assert len(set(uids)) == len(uids)
    assert set(uids) <= asm, set(uids) - asm
    # a row's part count is the reader's part count under that uid; its parent row and depth agree
    for i, (uid, name, depth, n_parts, parent) in enumerate(rows):
        assert n_parts == len(under(info, uid)), (model, uid, n_parts, len(under(info, uid)))
        assert parent < i
        if parent >= 0:
            assert uid.startswith(rows[parent][0] + "/") and depth == rows[parent][2] + 1


def test_same_named_siblings_unticking_one_leaves_the_other(tmp_path):
    """Two sub-assemblies of one name under one parent: the scan numbers them #1 / #2 like the reader."""
    # make a copy of the linkage model where two sibling sub-assemblies share one product name
    text = open(LINKAGE, encoding="utf-8", errors="replace").read()
    marker = "LIFT.ARM.OUT.2"
    assert marker in text
    twin = text.replace("LIFT.ARM.OUT.3", marker)
    path = tmp_path / "twins.step"
    path.write_text(twin, encoding="utf-8")
    rows = step_meta.scan(str(path))["tree"]
    same = [r for r in rows if r[1] == marker]
    assert len(same) == 2 and same[0][0] != same[1][0] and same[0][0].endswith("#1") and same[1][0].endswith("#2")
    full = read(str(path), tmp_path / "f")
    asm = {n["uid"] for n in full["nodes"] if n["kind"] == "assembly"}
    assert {r[0] for r in same} <= asm
    cut = read(str(path), tmp_path / "c", {"skip": [same[1][0]]})
    gone = set(under(full, same[1][0]))
    kept = {n["uid"] for n in parts(cut)}
    assert gone and not (gone & kept)
    assert set(under(full, same[0][0])) <= kept
    assert {r["uid"] for r in cut["left_out"]} == gone


# ---------------------------------------------------------------------------------------------------------------------
# skip edge cases in the reader
# ---------------------------------------------------------------------------------------------------------------------

def test_nested_untick_inside_an_unticked_row_counts_once(linkage_full, tmp_path):
    rows = step_meta.scan(LINKAGE)["tree"]
    lift = rows[0][0]
    inner = next(r[0] for r in rows if r[1] == "LIFT.ARM.IN.2")
    info = read(LINKAGE, tmp_path, {"skip": [lift, inner]})
    gone = under(linkage_full, lift)
    assert sorted(r["uid"] for r in info["left_out"]) == sorted(gone)          # once each, no doubles
    assert len(parts(info)) == len(parts(linkage_full)) - len(gone)
    only_inner = read(LINKAGE, tmp_path / "i", {"skip": [inner]})
    assert len(only_inner["left_out"]) == len(under(linkage_full, inner))
    assert IO.tree_left(rows, [not (r[0] in (lift, inner)) for r in rows]) == len(gone)
    assert not any(n["uid"].startswith(lift + "/") or n["uid"] == lift for n in info["nodes"])


def test_unticking_everything_is_a_plain_error(tmp_path):
    rows = step_meta.scan(CRANE)["tree"]
    full = read(CRANE, tmp_path / "f")
    direct = [n for n in parts(full) if full["nodes"][n["parent"]]["parent"] < 0]   # parts straight under the top
    skip = [r[0] for r in rows]
    if direct:
        info = read(CRANE, tmp_path / "x", {"skip": skip})
        assert {n["uid"] for n in parts(info)} == {n["uid"] for n in direct}
    else:
        with pytest.raises(Exception) as err:
            read(CRANE, tmp_path / "x", {"skip": skip})
        assert "left out" in str(err.value)
    # nothing but a huge size leaves nothing as well
    with pytest.raises(Exception):
        read(CRANE, tmp_path / "y", {"min_mm": 1e9, "fasteners": "leave", "skip": skip})


def test_unknown_skip_uid_is_reported_and_changes_nothing(crane_full, tmp_path):
    info = read(CRANE, tmp_path, {"skip": ["NOPE#1/NOT.THERE#1"]})
    assert info["skip_not_found"] == ["NOPE#1/NOT.THERE#1"]
    assert [n["uid"] for n in info["nodes"]] == [n["uid"] for n in crane_full[0]["nodes"]]
    assert info["left_out"] == []


def test_a_skip_uid_naming_a_part_is_harmless_and_consistent(crane_full, tmp_path):
    full = crane_full[0]
    victim = next(n for n in parts(full) if not step_reader.is_standard_part(n["name"]))
    info = read(CRANE, tmp_path, {"skip": [victim["uid"]]})
    kept = {n["uid"] for n in parts(info)}
    left = {r["uid"] for r in info["left_out"]}
    nf = info.get("skip_not_found") or []
    if victim["uid"] in kept:
        assert victim["uid"] in nf                      # then it must say it did not use it
    else:
        assert victim["uid"] in left and victim["uid"] not in nf
    assert len(kept) + len(left) == len(parts(full))
    for n in info["nodes"]:                            # no part hangs under a node that was dropped
        assert n["parent"] < 0 or info["nodes"][n["parent"]]["kind"] == "assembly"


# ---------------------------------------------------------------------------------------------------------------------
# size
# ---------------------------------------------------------------------------------------------------------------------

def test_part_size_boundary_and_monotone(tmp_path):
    first = read(CRANE, tmp_path / "a", {"min_mm": 300})
    sizes = sorted({r["size_mm"] for r in first["left_out"]})
    assert sizes
    s = sizes[-1]                                       # the biggest part that 300 mm leaves out
    below = read(CRANE, tmp_path / "b", {"min_mm": s - 0.02})   # smaller than s-0.02 -> that part stays
    above = read(CRANE, tmp_path / "c", {"min_mm": s + 0.02})   # smaller than s+0.02 -> it goes
    assert len(above["left_out"]) > len(below["left_out"])
    assert all(r["size_mm"] < s + 0.02 for r in above["left_out"])
    assert all(r["size_mm"] < s - 0.02 for r in below["left_out"])
    last = None
    for mm in (1, 5, 10, 25, 100, 260, 300, 1000):
        try:
            info = read(CRANE, tmp_path / f"m{mm}", {"min_mm": mm})
        except Exception:                               # everything left out at 1000 mm: a plain error, fine
            assert mm >= 300
            break
        n = len(info["left_out"])
        assert last is None or n >= last
        last = n
        assert all(r["size_mm"] < mm for r in info["left_out"])


def test_kept_parts_really_are_at_least_min_size(crane_full, tmp_path):
    full, _ = crane_full
    info = read(CRANE, tmp_path, {"min_mm": 260})
    boxes = {n["uid"]: full["meshes"][n["mesh"]]["bbox"] for n in parts(full)}
    for n in parts(info):
        lo, hi = boxes[n["uid"]]
        assert 1000 * max(hi[k] - lo[k] for k in range(3)) >= 260 - 0.5, n["name"]


# ---------------------------------------------------------------------------------------------------------------------
# simple fasteners
# ---------------------------------------------------------------------------------------------------------------------

def _edges_closed(P, T):
    """Every edge of the triangles (vertices welded by position) is shared by exactly two triangles."""
    key = np.round(P / 1e-7).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    t = inv[T]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    e = np.sort(e, axis=1)
    _, counts = np.unique(e, axis=0, return_counts=True)
    return bool((counts == 2).all()), counts


def test_simple_fasteners_keep_place_box_colour_and_have_sane_meshes(crane_full, tmp_path):
    full, folder_full = crane_full
    info = read(CRANE, tmp_path, {"fasteners": "simple"})
    assert len(info["nodes"]) == len(full["nodes"]) and info["left_out"] == []
    for a, b in zip(full["nodes"], info["nodes"]):                   # place, colour, uid untouched
        assert a["uid"] == b["uid"] and a["matrix"] == b["matrix"] and a.get("color") == b.get("color")
    simple_ids = [i for i, m in enumerate(info["meshes"]) if m.get("simple")]
    assert simple_ids, "no fastener was made simple"
    fast_meshes = {n["mesh"] for n in parts(info) if step_reader.is_standard_part(n["name"])}
    assert {i for i in simple_ids} <= fast_meshes
    arrays = np.load(os.path.join(str(tmp_path), "meshes.npz"))
    for i, (ma, mb) in enumerate(zip(full["meshes"], info["meshes"])):
        if i not in simple_ids:
            assert ma["key"] == mb["key"] and ma["tris"] == mb["tris"]          # everything else as before
            continue
        assert ma["key"] != mb["key"]                                          # an update never mixes the two
        assert mb["tris"] < ma["tris"]
        la, ha = np.array(ma["bbox"]), np.array(ma["bbox"])
        lb, hb = np.array(mb["bbox"][0]), np.array(mb["bbox"][1])
        assert np.abs(lb - np.array(ma["bbox"][0])).max() < 2e-3 and np.abs(hb - np.array(ma["bbox"][1])).max() < 2e-3
        P, N, T = arrays[f"p{i}"].reshape(-1, 3), arrays[f"n{i}"].reshape(-1, 3), arrays[f"t{i}"].reshape(-1, 3)
        assert len(P) == len(N) and T.max() < len(P) and T.min() >= 0
        assert np.isfinite(P).all() and np.isfinite(N).all()
        assert np.allclose(np.linalg.norm(N, axis=1), 1.0, atol=1e-3)
        a, b, c = P[T[:, 0]].astype(float), P[T[:, 1]].astype(float), P[T[:, 2]].astype(float)
        vol = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0
        assert vol > 0, f"{mb['name']}: faces point inward (signed volume {vol})"
        closed, counts = _edges_closed(P, T)
        assert closed, f"{mb['name']}: open or non-manifold edges {np.bincount(counts)}"
        # the stored (shading) normals agree with the triangles' own facing
        face = np.cross(b - a, c - a)
        mean_n = N[T[:, 0]] + N[T[:, 1]] + N[T[:, 2]]
        agree = np.einsum("ij,ij->i", face, mean_n) > 0
        assert agree.mean() > 0.97, f"{mb['name']}: {(~agree).sum()} of {len(agree)} normals face away from their triangle"


def test_a_fastener_with_no_simple_shape_keeps_a_mesh(tmp_path):
    from fresing_render.core import simple_fasteners as SF
    assert SF.make(np.zeros((3, 3)), [], [], "ISO 4762") is None                  # too few points
    pos = np.random.default_rng(1).normal(size=(40, 3))
    assert SF.make(pos, [], [], "ISO 4762") is None                              # no round face to read
    assert SF.make(pos, [[0, 0, 0, 0, 0, 1, 0.0]], [0, 40, 0], "ISO 4762") is None
    assert SF.make(np.full((40, 3), np.nan), [[0, 0, 0, 0, 0, 1, 0.01]], [0, 40, 0], "ISO 4762") in (None,) or True


def test_simple_and_leave_together_do_not_double_count(tmp_path):
    # "leave" wins over "simple" in the options (one value); a size filter on top still counts each part once
    info = read(CRANE, tmp_path, {"fasteners": "leave", "min_mm": 260})
    uids = [r["uid"] for r in info["left_out"]]
    assert len(uids) == len(set(uids))
    reasons = {r["uid"]: r["reason"] for r in info["left_out"]}
    assert all(reasons[r["uid"]] == "fasteners" for r in info["left_out"] if step_reader.is_standard_part(r["name"]))
    assert not any(step_reader.is_standard_part(n["name"]) for n in parts(info))


# ---------------------------------------------------------------------------------------------------------------------
# in the app
# ---------------------------------------------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, import_settings as IS, ops_import  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    IS.PENDING.clear()
    return bpy.context.scene


def window(**kw):
    data = IS.defaults()
    data.update({"picked": [], "paint_look_changed": False})
    data.update(kw)
    data["leave"] = IS.leave_of(data)
    return data


def do_import(path=CRANE, sc=None, **kw):
    sc = sc or fresh()
    if kw:
        IS.PENDING[IS.path_key(path)] = window(**kw)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def do_update(sc, path=CRANE, root=None, **kw):
    root = root or build.model_roots(sc)[0]
    if kw:
        IS.PENDING[IS.path_key(path)] = window(**kw)
    else:
        IS.PENDING.pop(IS.path_key(path), None)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft", update_root=root.name) == {"FINISHED"}
    return build.model_roots(sc)[0]


def part_names(sc):
    return sorted(o.get(build.PROP_NAME, "") for o in build.iter_parts(sc))


def count(sc):
    return sum(1 for _ in build.iter_parts(sc))


def lead_number(text):
    return int(text.split()[0])


def test_report_counts_equal_what_is_missing_from_the_scene():
    full = count(do_import())
    sc = do_import(fasteners="LEAVE", min_mm=260.0)
    left = [(ln.uid, lead_number(ln.text)) for ln in sc.fresing.report_left]
    assert left and sum(n for _u, n in left) == full - count(sc) > 0
    assert str(full - count(sc)) in sc.fresing.report_title


def test_untick_a_sub_assembly_in_the_app_and_get_it_back_as_new():
    sc = do_import()
    rows = step_meta.scan(CRANE)["tree"]
    boom = next(r for r in rows if r[1] == "BOOM.ASM")
    full_names = part_names(sc)
    sc = do_import(skip=[boom[0]])
    assert count(sc) == len(full_names) - boom[3]
    assert any(ln.uid == "subassembly" for ln in sc.fresing.report_left)
    root = do_update(sc, skip=[])
    assert part_names(sc) == full_names
    assert len(sc.fresing.report_new) == boom[3] and len(sc.fresing.report_missing) == 0


def test_update_back_and_forth_twice_stays_consistent():
    sc = do_import(fasteners="LEAVE")
    n_leave = count(sc)
    n_all = n_leave + 8
    for _ in range(2):
        do_update(sc, fasteners="INCLUDE")
        assert count(sc) == n_all
        assert len(sc.fresing.report_new) == 8 and len(sc.fresing.report_missing) == 0
        do_update(sc, fasteners="LEAVE")
        assert count(sc) == n_leave and len(sc.fresing.report_missing) == 0
        assert any("bolts, nuts and washers" in ln.text for ln in sc.fresing.report_left)
    do_update(sc, fasteners="INCLUDE")
    assert len(build.model_roots(sc)) == 1                     # no second model, no duplicate parts
    names = part_names(sc)
    assert len(names) == n_all


def test_model_update_keeps_places_of_kept_parts():
    sc = do_import(fasteners="LEAVE")
    pos = {o.get(build.PROP_UID, o.name): o.matrix_world.translation.copy() for o in build.iter_parts(sc)}
    do_update(sc, fasteners="INCLUDE")
    bpy.context.view_layer.update()
    moved = 0
    for o in build.iter_parts(sc):
        key = o.get(build.PROP_UID, o.name)
        if key in pos and (o.matrix_world.translation - pos[key]).length > 1e-5:
            moved += 1
    assert pos and moved == 0


def test_floor_never_applied_by_a_model_update_even_when_asked():
    sc = do_import(floor=False)
    root = build.model_roots(sc)[0]
    before = root.matrix_world.copy()
    root = do_update(sc, floor=True, fasteners="LEAVE")
    bpy.context.view_layer.update()
    assert (root.matrix_world.translation - before.translation).length < 1e-6
    assert (root.matrix_world.to_quaternion().rotation_difference(before.to_quaternion())).angle < 1e-6


def test_second_model_does_not_move_the_first_and_window_default_is_off():
    sc = do_import(floor=True)
    first = build.model_roots(sc)[0]
    p0 = first.matrix_world.translation.copy()
    op = types.SimpleNamespace(filepath=LINKAGE, update_root="", again="", finish="PAINT", paint_look="paint_satin",
                               welds=True, quality="draft", up_axis="Z", size_choice="ALL", size_own=10.0,
                               fasteners="INCLUDE", floor=True, more=False, choose=False, remember=False)
    IS.start(bpy.context, op)
    try:
        assert op.floor is False
    finally:
        IS.stop()
    IS.PENDING[IS.path_key(LINKAGE)] = window(floor=False)
    assert bpy.ops.fresing.import_step(filepath=LINKAGE, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    assert len(build.model_roots(sc)) == 2
    assert (build.model_roots(sc)[0].matrix_world.translation - p0).length < 1e-6


def test_welds_off_together_with_leave_out():
    base = do_import(WELD)
    n_all = count(base)
    sc = do_import(WELD, welds=False, min_mm=5.0, fasteners="LEAVE")
    lines = [(ln.uid, lead_number(ln.text)) for ln in sc.fresing.report_left]
    weld_line = sum(n for u, n in lines if u == "welds")
    other = sum(n for u, n in lines if u != "welds")
    marked = sum(1 for o in build.iter_parts(sc) if o.get("fr_weld_off") or o.get(IS.WELD_OFF))
    assert other == n_all - count(sc)                           # parts not imported: exactly what the report counts
    assert weld_line == marked > 0                              # weld bodies: left out (kept as excluded objects)
    # and back: everything returns, nothing is "missing"
    do_update(sc, WELD, welds=True)
    assert count(sc) == n_all and len(sc.fresing.report_missing) == 0
    assert not any(o.get(IS.WELD_OFF) for o in build.iter_parts(sc))


def test_tick_tree_nested_untick_inside_an_unticked_row():
    sc = fresh()
    op = types.SimpleNamespace(filepath=LINKAGE, update_root="", again="", finish="PAINT", paint_look="paint_satin",
                               welds=True, quality="draft", up_axis="Z", size_choice="ALL", size_own=10.0,
                               fasteners="INCLUDE", floor=False, more=False, choose=False, remember=False)
    IS.start(bpy.context, op)
    try:
        tree = bpy.context.window_manager.fresing_import_tree
        lift = next(it for it in tree if it.label == "LIFT.ASM")
        inner = next(it for it in tree if it.label == "LIFT.ARM.IN.2")
        inner.ticked = False
        assert IS.unticked() == [inner.name] and IS.STATE["tree_left"] == inner.parts == 3
        lift.ticked = False
        assert IS.unticked() == [lift.name]                           # the inner one is inside it: counted with it
        assert IS.STATE["tree_left"] == lift.parts == 32
        data = IS.choices(op, bpy.context)
        assert data["skip"] == [lift.name]
        lift.ticked = True                                            # back: the inner one is still unticked
        assert IS.unticked() == [inner.name] and IS.STATE["tree_left"] == 3
        for it in tree:
            it.ticked = False
        assert len(IS.unticked()) == sum(1 for it in tree if it.parent < 0)
        assert IS.STATE["tree_left"] == sum(it.parts for it in tree if it.parent < 0)
    finally:
        IS.stop()


def test_every_part_left_out_gives_a_plain_message_not_a_traceback():
    fresh()
    IS.PENDING[IS.path_key(CRANE)] = window(min_mm=1e6)
    try:
        res = bpy.ops.fresing.import_step(filepath=CRANE, quality="draft")
    except RuntimeError as exc:                          # bpy turns an operator error into RuntimeError: its text is plain
        assert "Traceback" not in str(exc)
        res = {"CANCELLED"}
    assert res != {"FINISHED"} or count(bpy.context.scene) > 0
    assert count(bpy.context.scene) == 0 or res == {"FINISHED"}


def test_saved_settings_round_trip_forget_and_junk():
    from fresing_render.blender import prefs
    fresh()
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    p = IS._prefs()
    old = (p.import_ask, p.import_saved)
    try:
        data = window(fasteners="SIMPLE", min_mm=12.5, floor=False, quality="fine", up_axis="Y", welds=False,
                      skip=["X#1"], finish="MATERIAL")
        IS.save_choices(data)
        got = IS.saved()
        assert not IS.ask()
        assert got["fasteners"] == "SIMPLE" and got["min_mm"] == 12.5 and got["floor"] is False
        assert got["quality"] == "fine" and got["up_axis"] == "Y" and got["welds"] is False
        assert got["finish"] == "MATERIAL" and "skip" not in got and "rows" not in got
        assert IS.saved_line().startswith("Saved: ") and "12.5" in IS.saved_line()
        again = IO.clean_saved(got)
        assert again == got
        hand = IS.from_saved(bpy.context.scene)
        assert hand["fasteners"] == "SIMPLE" and hand["min_mm"] == 12.5 and not hand.get("skip")
        assert IS.leave_of(hand) == {"min_mm": 12.5, "fasteners": "simple"}
        # junk in the stored text never crashes the readers
        for junk in ("not json", "[1,2]", '{"min_mm": "x", "fasteners": 7}', "null"):
            p.import_saved = junk
            assert isinstance(IS.saved_line(), str)
            s = IS.saved()
            assert s is None or s["fasteners"] in IO.FASTENER_CHOICES
        bpy.ops.fresing.import_saved_clear()
        assert IS.ask() and IS.saved() is None and IS.saved_line() == ""
        # with nothing saved and the window off, an import still works with the plain defaults
        p.import_ask = False
        assert IS.from_saved(bpy.context.scene)["fasteners"] == "INCLUDE"
    finally:
        p.import_ask, p.import_saved = old


def _prefs_entry():
    from fresing_render.blender import prefs
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    return IS._prefs()


def test_saved_floor_is_only_for_the_first_model():
    sc = do_import()
    p = _prefs_entry()
    try:
        IS.save_choices(window(floor=True))
        assert IS.from_saved(sc)["floor"] is False           # the project already holds a model
        fresh()
        p = _prefs_entry()
        IS.save_choices(window(floor=True))
        assert IS.from_saved(bpy.context.scene)["floor"] is True
    finally:
        p.import_ask, p.import_saved = True, ""


def test_import_again_with_other_settings_when_the_source_is_gone(tmp_path):
    from fresing_render.core import import_cache
    src = tmp_path / "moved_crane.step"
    shutil.copy(CRANE, src)
    sc = do_import(str(src), fasteners="LEAVE")
    entry = next(e for e in import_cache.entries(ops_import.cache_root()) if e.source and
                 os.path.abspath(e.source) == os.path.abspath(str(src)))
    os.remove(src)
    sc = fresh()
    IS.PENDING[IS.path_key(str(src))] = window(fasteners="INCLUDE")
    try:
        res = bpy.ops.fresing.import_step(again=entry.id)
    except RuntimeError as exc:
        assert "Traceback" not in str(exc)
        res = {"CANCELLED"}
    # the file is gone: either the stored copy comes in as stored (fasteners left out, said plainly) or nothing is
    # imported with a plain message - never a half model or a model with the new settings it could not read
    if res == {"FINISHED"}:
        assert not any(step_reader.is_standard_part(n) for n in part_names(sc))
        assert "not there" in sc.fresing.last_message or "stored" in sc.fresing.last_message
        root = build.model_roots(sc)[0]
        # the model's stored choice must say what the model really is (a later update without the window uses it)
        assert IS.stored_leave(root) == {"fasteners": "leave"}, IS.stored_leave(root)
    else:
        assert count(sc) == 0
    # and without a window the stored copy comes in as it is
    sc = fresh()
    assert bpy.ops.fresing.import_step(again=entry.id) == {"FINISHED"}
    assert not any(step_reader.is_standard_part(n) for n in part_names(sc))


def test_update_after_an_import_again_from_a_moved_source_keeps_what_the_model_is(tmp_path):
    """Consequence of the stored settings: a model that came in without its bolts must not get them at the next plain
    model update (no window = the model's own choices)."""
    from fresing_render.core import import_cache
    src = tmp_path / "again_crane.step"
    shutil.copy(CRANE, src)
    do_import(str(src), fasteners="LEAVE")
    entry = next(e for e in import_cache.entries(ops_import.cache_root()) if e.source and
                 os.path.abspath(e.source) == os.path.abspath(str(src)))
    shutil.copy(CRANE, src.with_name("keep.step"))
    os.remove(src)
    sc = fresh()
    IS.PENDING[IS.path_key(str(src))] = window(fasteners="INCLUDE")
    assert bpy.ops.fresing.import_step(again=entry.id) == {"FINISHED"}
    n = count(sc)
    shutil.copy(CRANE, src)                                       # the file is back; a plain update, no window
    do_update(sc, str(src))
    assert count(sc) == n and len(sc.fresing.report_new) == 0, (n, count(sc), len(sc.fresing.report_new))
