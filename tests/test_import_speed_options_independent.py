"""Independent tests of task 0341's import speed options, written from the task's description (not the author's tests):
"One object per sub-assembly" (merged objects) and "Leave out parts hidden inside others" (grid + rays).

Pure-Python parts first (``core/hidden_inside.py``, ``core/import_options.py``), then the app (bpy as a module) on the
test models and on caches made from them (a cache copied and its ``tree.json`` changed: a mirrored part, a copy of a
sub-assembly, several top-level shapes, painted parts in a sub-assembly)."""

import json
import os
import shutil
import types

import numpy as np
import pytest

from fresing_render.core import hidden_inside as H
from fresing_render.core import import_options as IO

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
SEQ = os.path.join(HERE, "data", "test_sequence.step")
PAINTED = os.path.join(HERE, "data", "test_painted.step")

EYE = np.eye(4)


def at(x=0.0, y=0.0, z=0.0, rot=None, scale=None):
    m = np.eye(4)
    if rot is not None:
        m[:3, :3] = rot
    if scale is not None:
        m[:3, :3] = m[:3, :3] @ np.diag(scale)
    m[:3, 3] = (x, y, z)
    return m


def rot_xyz(ax, ay, az):
    cx, sx, cy, sy, cz, sz = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return rz @ ry @ rx


def plate(centre, ext):
    """A closed box of size ``ext`` around ``centre`` (8 points, 12 triangles)."""
    p, t = H._test_cube(1.0)
    return p * np.asarray(ext, dtype=float) + np.asarray(centre, dtype=float), t


def joined(*meshes):
    pts, tris, off = [], [], 0
    for p, t in meshes:
        pts.append(p)
        tris.append(t + off)
        off += len(p)
    return np.concatenate(pts), np.concatenate(tris)


def box_with_hole(size=1.0, wall=0.04, hole=0.1):
    """A closed hollow box whose +x wall has a square hole of ``hole`` in its middle."""
    h = size / 2.0
    walls = []
    for axis in range(3):
        for sign in (-1, 1):
            if axis == 0 and sign == 1:
                continue
            ext = [size, size, size]
            ext[axis] = wall
            c = [0.0, 0.0, 0.0]
            c[axis] = sign * (h - wall / 2.0)
            walls.append(plate(c, ext))
    x = h - wall / 2.0
    band = (size - hole) / 2.0
    walls.append(plate((x, 0, h - band / 2.0), (wall, size, band)))        # above the hole
    walls.append(plate((x, 0, -h + band / 2.0), (wall, size, band)))       # below
    walls.append(plate((x, h - band / 2.0, 0), (wall, band, hole)))        # beside
    walls.append(plate((x, -h + band / 2.0, 0), (wall, band, hole)))
    return joined(*walls)


def square_pipe(length, inner, wall, caps=False):
    """A square tube along x, open at both ends (``caps``: closed)."""
    o = inner / 2.0 + wall / 2.0
    parts = [plate((0, o, 0), (length, wall, inner + 2 * wall)), plate((0, -o, 0), (length, wall, inner + 2 * wall)),
             plate((0, 0, o), (length, inner, wall)), plate((0, 0, -o), (length, inner, wall))]
    if caps:
        for s in (-1, 1):
            parts.append(plate((s * (length / 2.0 + wall / 2.0), 0, 0), (wall, inner + 2 * wall, inner + 2 * wall)))
    return joined(*parts)


# ---- the grid (core/hidden_inside.py) ------------------------------------------------------------------------------

def test_a_turned_closed_box_still_hides_what_is_inside_and_not_what_is_beside_it():
    box = H._test_box(1.0, 0.04)
    cube = H._test_cube(0.25)
    r = rot_xyz(0.4, 0.7, 1.1)
    placed = [(0, at(3, -2, 1, rot=r)), (1, at(3, -2, 1, rot=rot_xyz(1.0, 0.2, 0.3))), (1, at(3 + 1.5, -2, 1))]
    assert H.hidden_parts({0: box, 1: cube}, placed, cells=96).hidden == [1]


def test_a_mirrored_box_hides_what_is_inside():
    box = H._test_box(1.0, 0.04)
    cube = H._test_cube(0.25)
    placed = [(0, at(scale=(-1, 1, 1))), (1, EYE)]
    assert H.hidden_parts({0: box, 1: cube}, placed, cells=64).hidden == [1]


def test_a_model_far_from_the_origin_is_judged_as_near_it():
    box = H._test_box(1.0, 0.04)
    cube = H._test_cube(0.25)
    placed = [(0, at(1e5, -3e4, 50)), (1, at(1e5, -3e4, 50))]
    assert H.hidden_parts({0: box, 1: cube}, placed, cells=64).hidden == [1]


def test_an_open_pipe_keeps_the_part_inside_it_and_caps_close_it():
    pipe = square_pipe(2.0, 0.3, 0.02)
    rod = plate((0, 0, 0), (1.0, 0.05, 0.05))
    assert H.hidden_parts({0: pipe, 1: rod}, [(0, EYE), (1, EYE)]).hidden == []
    shut = square_pipe(2.0, 0.3, 0.02, caps=True)
    assert H.hidden_parts({0: shut, 1: rod}, [(0, EYE), (1, EYE)]).hidden == [1]


def test_a_part_through_the_wall_of_a_closed_box_is_kept():
    box = H._test_box(1.0, 0.04)
    rod = plate((0.5, 0, 0), (0.8, 0.05, 0.05))           # from inside to 0.4 m outside the +x wall
    assert H.hidden_parts({0: box, 1: rod}, [(0, EYE), (1, EYE)], cells=64).hidden == []


def test_two_copies_at_the_same_place_hide_nothing():
    """Duplicates on top of each other (CAD files have them) are both on the outside."""
    cube = H._test_cube(0.5)
    assert H.hidden_parts({0: cube}, [(0, EYE), (0, EYE)], cells=64).hidden == []


def test_the_only_part_is_never_hidden_and_a_flat_model_works():
    sheet = plate((0, 0, 0), (2.0, 1.0, 0.0))             # no thickness at all
    assert H.hidden_parts({0: sheet}, [(0, EYE)]).hidden == []
    assert H.hidden_parts({0: sheet}, [(0, EYE), (0, at(z=0.001))]).hidden == []


def test_a_part_placed_by_a_matrix_with_scale_is_judged_at_its_size():
    """A box made at 1/4 size and placed with scale 4: what is inside is still found (or, carefully, kept), what is
    outside never hidden."""
    box = H._test_box(0.25, 0.01)
    cube = H._test_cube(0.25)
    placed = [(0, at(scale=(4, 4, 4))), (1, EYE), (1, at(x=3))]
    hidden = H.hidden_parts({0: box, 1: cube}, placed, cells=64).hidden
    assert 2 not in hidden and 0 not in hidden


# ---- the estimate in the window (core/import_options.merge_estimate) ---------------------------------------------

def test_merge_estimate_plain():
    rows = [["A#1", "A", 0, 10, -1], ["B#1", "B", 1, 4, 0], ["C#1", "C", 0, 6, -1]]
    # level 1: A (10 parts with B's) and C become 2 objects; 14 loose parts stay: 16 objects
    assert IO.merge_estimate(rows, 30, 1) == (2, 16, 16)
    # level 2: only B; the rest stays: 30 - 4 + 1
    assert IO.merge_estimate(rows, 30, 2) == (1, 4, 27)
    assert IO.merge_estimate(rows, 30, 9) == (0, 0, 30)


def test_merge_estimate_with_an_unticked_sub_assembly_inside_a_merged_one():
    """B (4 parts) inside A is unticked: A becomes one object of its 6 other parts; C of its 10; 10 loose parts stay.
    The parts in B must not be taken off twice (once as left out, once inside A)."""
    rows = [["A#1", "A", 0, 10, -1], ["B#1", "B", 1, 4, 0], ["C#1", "C", 0, 10, -1]]
    n, inside, objects = IO.merge_estimate(rows, 30, 1, ticked=[True, False, True])
    assert n == 2
    assert inside == 16, "the parts in the merged sub-assemblies count B's left-out parts too"
    assert objects == 10 + 2, f"about {objects} objects: the left-out parts were taken off twice"


def test_merge_estimate_an_unticked_top_row_is_not_merged():
    rows = [["A#1", "A", 0, 10, -1], ["C#1", "C", 0, 6, -1]]
    assert IO.merge_estimate(rows, 20, 1, ticked=[False, True]) == (1, 6, 4 + 1)


def test_saved_choices_clamp_the_level_and_survive_rubbish():
    assert IO.clean_saved({"merge": True, "merge_level": 99})["merge_level"] == IO.MAX_LEVEL
    assert IO.clean_saved({"merge": True, "merge_level": -3})["merge_level"] == 1
    assert IO.clean_saved({"merge": "yes", "merge_level": "x", "hidden": 1}) ["merge_level"] == 1
    assert IO.merge_of({"merge": False, "merge_level": 4}) == 0
    assert IO.merge_of({"merge": True, "merge_level": 0}) == 1
    assert IO.merge_of(None) == 0
    assert IO.leave_options(hidden=True) == {"hidden": True}
    assert IO.leave_options() == {}


# ---- the app ---------------------------------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, faces, hidden_check, import_settings as IS, logic, merged  # noqa: E402
from fresing_render.blender import ops_import, rule_sets  # noqa: E402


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


def imported(path=CRANE, sc=None, **kw):
    sc = sc or fresh()
    IS.PENDING[IS.path_key(path)] = window(**kw)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}, sc.fresing.last_message
    return sc


def parts(sc):
    return list(build.iter_parts(sc))


def merged_objs(sc):
    return [o for o in parts(sc) if merged.is_merged(o)]


def group_counts(sc):
    return {g.name: g.count for g in sc.fresing.groups if g.count}


def cache_of(sc):
    return build.model_roots(sc)[0]["fr_cache"]


_CACHES: dict = {}


def plain_cache(path):
    """The stored import of ``path`` (draft, every part): made once."""
    if path not in _CACHES:
        _CACHES[path] = cache_of(imported(path))
    return _CACHES[path]


def crafted(src, dst, edit):
    """A copy of a stored import with its tree.json changed by ``edit(info)``."""
    shutil.copytree(src, dst)
    p = os.path.join(dst, "tree.json")
    with open(p, encoding="utf-8") as fh:
        info = json.load(fh)
    edit(info)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(info, fh)
    return str(dst)


def built_from(cache_dir, **kw):
    """The app's import finish on a (crafted) cache, with the window's choices ``kw``."""
    sc = fresh()
    info = IS.tree_of(cache_dir)
    IS.PENDING[IS.path_key(info["source"])] = window(**kw)
    ops_import.finish_import(bpy.context, cache_dir)
    return sc


def member_sets(ob):
    """{member k: polygon indices} of a merged object, from its ``fr_set`` attribute."""
    me = ob.data
    sets = faces.get_sets(me)
    idx = np.zeros(len(me.polygons), dtype=np.int32)
    me.attributes[merged.SET_ATTR].data.foreach_get("value", idx)
    out: dict = {}
    for k, st in enumerate(sets):
        if st.get("kind") == merged.KIND:
            out.setdefault(st["member"], []).extend(np.flatnonzero(idx == k + 1).tolist())
    return out, sets, idx


def check_slots_follow_groups(ob):
    """Every polygon's material is the group of its face set on THIS copy."""
    me = ob.data
    sets = faces.get_sets(me)
    groups = faces.groups_on(ob)
    idx = np.zeros(len(me.polygons), dtype=np.int32)
    me.attributes[merged.SET_ATTR].data.foreach_get("value", idx)
    mi = np.zeros(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get("material_index", mi)
    bad = 0
    for p in range(len(me.polygons)):
        k = idx[p] - 1
        if k < 0:
            continue
        want = f"FR {groups[k]}"
        slot = ob.material_slots[mi[p]] if mi[p] < len(ob.material_slots) else None
        got = slot.material.name if slot is not None and slot.material is not None else None
        bad += got != want
    return bad


# -- several copies of a sub-assembly, one of them sorted elsewhere ---------------------------------------------------

def _two_trolleys(info):
    nodes = info["nodes"]
    t = next(i for i, n in enumerate(nodes) if n["name"] == "TROLLEY.ASM")
    kids = [i for i, n in enumerate(nodes) if n["parent"] == t]
    base = len(nodes)
    copy = dict(nodes[t])
    copy["uid"] = nodes[t]["uid"].replace("TROLLEY.ASM#1", "TROLLEY.ASM#2")
    m = np.array(copy["matrix"], dtype=float)
    m[1, 3] += 6.0
    copy["matrix"] = m.tolist()
    nodes.append(copy)
    for i in kids:
        c = dict(nodes[i])
        c["uid"] = nodes[i]["uid"].replace("TROLLEY.ASM#1", "TROLLEY.ASM#2")
        c["parent"] = base
        if c["name"] == "TROLLEY":
            c["name"] = "TROLLEY XPIN"            # same shape, another name: the copies share one merged mesh first
        nodes.append(c)


def test_copies_sharing_a_merged_mesh_part_ways_when_their_parts_go_to_other_groups(tmp_path):
    src = crafted(plain_cache(CRANE), tmp_path / "two", _two_trolleys)
    sc = built_from(src, merge=True, merge_level=1)
    trolleys = sorted((o for o in merged_objs(sc) if o[build.PROP_NAME] == "TROLLEY.ASM"), key=lambda o: o.name)
    assert len(trolleys) == 2
    a, b = trolleys if "XPIN" not in json.dumps(merged.members_of(trolleys[1])) else trolleys
    if "XPIN" in json.dumps(merged.members_of(a)):
        a, b = b, a
    assert a.data is b.data, "identical sub-assemblies should share their merged mesh"
    looks_a = [s.material.name for s in a.material_slots]
    s = sc.fresing
    rule = s.rules.add()
    rule.field, rule.op, rule.value, rule.target = "name", "contains", "XPIN", "Test x"
    s.rules.move(len(s.rules) - 1, 0)
    logic.apply_rules(sc)
    assert s.groups["Test x"].count == 1
    assert a.data is not b.data, "the copy whose part changed group needs a mesh of its own"
    assert [sl.material.name for sl in a.material_slots] == looks_a
    assert "FR Test x" in [sl.material.name for sl in b.material_slots if sl.material]
    assert check_slots_follow_groups(a) == 0
    assert check_slots_follow_groups(b) == 0
    # the rule goes again: both are sorted alike, and each still draws its parts in their groups
    s.rules.remove(0)
    logic.apply_rules(sc)
    assert "Test x" not in group_counts(sc)
    assert check_slots_follow_groups(a) == 0 and check_slots_follow_groups(b) == 0
    assert "FR Test x" not in [sl.material.name for sl in b.material_slots if sl.material]


def test_a_rule_set_preview_right_after_a_merged_import_moves_nothing():
    sc = imported(merge=True, merge_level=1)
    p = rule_sets.preview(sc, rule_sets.current(sc.fresing))
    assert p["moved"] == 0 and p["faces_moved"] == 0, p
    assert p["parts"] == sum(group_counts(sc).values())
    before = {o.name: (o.get(build.PROP_GROUP), tuple(faces.groups_on(o))) for o in parts(sc)}
    rule_sets.preview(sc, rule_sets.current(sc.fresing))
    assert before == {o.name: (o.get(build.PROP_GROUP), tuple(faces.groups_on(o))) for o in parts(sc)}


def test_a_rule_set_preview_counts_a_part_inside_a_merged_object_that_would_move():
    sc = imported(merge=True, merge_level=1)
    rs = rule_sets.current(sc.fresing)
    from fresing_render.core import rules as R
    rs.rules.insert(0, R.Rule(field="name", op="contains", value="BOOM.PIN", target="Pins elsewhere"))
    p = rule_sets.preview(sc, rs)
    assert p["moved"] == 1 and "Pins elsewhere" in p["added"], p


# -- the second copy of a merged model in one project ------------------------------------------------------------------

def test_a_second_merged_copy_of_the_model_gets_its_own_scoped_part_ids():
    sc = imported(merge=True, merge_level=1)
    one = group_counts(sc)
    first = {u for o in merged_objs(sc) for u in merged.member_uids(o)}
    IS.PENDING[IS.path_key(CRANE)] = window(merge=True, merge_level=1)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    roots = build.model_roots(sc)
    assert len(roots) == 2
    allm = merged_objs(sc)
    assert len(allm) == 6
    uids = [u for o in allm for u in merged.member_uids(o)]
    assert len(uids) == len(set(uids)), "two copies of the model give their merged parts the same IDs"
    second = set(uids) - first
    scope = build.uid_scope(roots[1]) or build.uid_scope(roots[0])
    assert scope and all(u.startswith(scope) for u in second)
    assert {k: 2 * v for k, v in one.items()} == group_counts(sc)


# -- a mirrored part inside a merged sub-assembly --------------------------------------------------------------------

def _mirror_boom_pin(info):
    n = next(n for n in info["nodes"] if n["name"] == "BOOM.PIN")
    m = np.array(n["matrix"], dtype=float)
    m[:3, :3] = m[:3, :3] @ np.diag([-1.0, 1.0, 1.0])
    n["matrix"] = m.tolist()


def _faces_out(ob, polys):
    """Share of ``polys`` whose winding (polygon normal) agrees with the normals the mesh shades with."""
    me = ob.data
    pn = np.zeros(len(me.polygons) * 3)
    me.polygons.foreach_get("normal", pn)
    pn = pn.reshape(-1, 3)
    ls = np.zeros(len(me.polygons), dtype=np.int64)
    me.polygons.foreach_get("loop_start", ls)
    cn = np.zeros(len(me.loops) * 3)
    me.corner_normals.foreach_get("vector", cn)
    cn = cn.reshape(-1, 3)
    polys = np.asarray(polys)
    mean = cn[ls[polys]] + cn[ls[polys] + 1] + cn[ls[polys] + 2]
    return float(np.mean(np.einsum("ij,ij->i", pn[polys], mean) > 0))


def test_a_mirrored_part_in_a_merged_object_keeps_its_faces_turned_out(tmp_path):
    src = crafted(plain_cache(CRANE), tmp_path / "mirror", _mirror_boom_pin)
    sc = built_from(src, merge=True, merge_level=1)
    boom = next(o for o in merged_objs(sc) if o[build.PROP_NAME] == "BOOM.ASM")
    names = [r["name"] for r in merged.members_of(boom)]
    k_pin, k_boom = names.index("BOOM.PIN"), names.index("BOOM")
    polys, _sets, _idx = member_sets(boom)
    assert _faces_out(boom, polys[k_boom]) > 0.95                          # (the control: not mirrored)
    assert _faces_out(boom, polys[k_pin]) > 0.95, \
        "a mirrored member's triangles keep their winding: its faces point inwards against its shading normals"


# -- several top-level shapes ----------------------------------------------------------------------------------------

def _no_top(info):
    nodes = info["nodes"]
    top = nodes[0]
    out = []
    for n in nodes[1:]:
        m = dict(n)
        m["parent"] = n["parent"] - 1 if n["parent"] > 0 else -1
        m["uid"] = n["uid"].split("/", 1)[1]
        out.append(m)
    assert top["parent"] == -1
    info["nodes"] = out


def test_a_file_with_several_top_level_shapes_merges_its_top_sub_assemblies_at_level_1(tmp_path):
    src = crafted(plain_cache(CRANE), tmp_path / "tops", _no_top)
    plain = built_from(src)
    n_plain, counts = len(parts(plain)), group_counts(plain)
    sc = built_from(src, merge=True, merge_level=1)
    big = merged_objs(sc)
    assert sorted(o[build.PROP_NAME] for o in big) == ["BOOM.ASM", "HYDRAULIC CYLINDER.ASM", "TROLLEY.ASM"]
    assert len(parts(sc)) == n_plain - 8 + 3
    assert group_counts(sc) == counts
    assert len(build.model_roots(sc)) == 1
    for o in big:
        assert check_slots_follow_groups(o) == 0
    sc2 = built_from(src, merge=True, merge_level=2)
    assert not merged_objs(sc2)


# -- painted faces inside a merged member ----------------------------------------------------------------------------

def _wrap_in_sub_assembly(info):
    nodes = info["nodes"]
    top = nodes[0]
    asm = {"uid": top["uid"] + "/PAINT.ASM#1", "name": "PAINT.ASM", "instance": "", "parent": 0,
           "matrix": np.eye(4).tolist(), "kind": "assembly", "mesh": -1, "color": None}
    out = [top, asm]
    for n in nodes[1:]:
        m = dict(n)
        m["parent"] = 1 if n["parent"] == 0 else n["parent"] + 1
        m["uid"] = top["uid"] + "/PAINT.ASM#1/" + n["uid"].split("/", 1)[1]
        out.append(m)
    info["nodes"] = out


def _paint_of_plain(sc):
    out: dict = {}
    for o in parts(sc):
        if not faces.has_sets(o):
            continue
        groups = faces.groups_on(o)
        for k, st in enumerate(faces.get_sets(o.data)):
            if st.get("kind") == "cad":
                out.setdefault(o[build.PROP_NAME], []).append((st.get("color"), groups[k] if k < len(groups) else "",
                                                               len(st.get("faces") or ())))
    return {k: sorted(v) for k, v in out.items()}


def _paint_of_merged(ob):
    recs = merged.members_of(ob)
    groups = faces.groups_on(ob)
    out: dict = {}
    for k, st in enumerate(faces.get_sets(ob.data)):
        if st.get("kind") == "cad":
            out.setdefault(recs[st["member"]]["name"], []).append(
                (st.get("color"), groups[k] if k < len(groups) else "", len(st.get("faces") or ())))
    return {k: sorted(v) for k, v in out.items()}


@pytest.mark.parametrize("finish", [IO.FINISH_PAINT, IO.FINISH_MATERIAL])
def test_painted_cad_faces_of_a_merged_part_keep_their_groups(tmp_path, finish):
    src = crafted(plain_cache(PAINTED), tmp_path / f"paint_{finish}", _wrap_in_sub_assembly)
    plain = built_from(src, finish=finish)
    want, counts = _paint_of_plain(plain), group_counts(plain)
    want_faces = {g.name: g.faces for g in plain.fresing.groups if g.faces}
    sc = built_from(src, finish=finish, merge=True, merge_level=1)
    big = merged_objs(sc)
    assert len(big) == 1 and big[0][merged.MERGED] == 9
    assert want, "the test model has painted faces"
    assert _paint_of_merged(big[0]) == want
    assert group_counts(sc) == counts
    assert {g.name: g.faces for g in sc.fresing.groups if g.faces} == want_faces
    assert check_slots_follow_groups(big[0]) == 0


# -- hidden inside: the app --------------------------------------------------------------------------------------------

def test_hidden_on_a_model_where_nothing_is_closed_in_leaves_nothing_out():
    plain = imported()
    n = len(parts(plain))
    sc = imported(hidden=True)
    assert len(parts(sc)) == n
    info = IS.tree_of(cache_of(sc))
    assert info.get(hidden_check.CHECKED)
    assert not [r for r in info.get("left_out") or [] if r.get("reason") == "hidden"]
    assert not any("hidden inside" in ln.text for ln in sc.fresing.report_left)


def test_hidden_and_merge_together():
    sc = imported(SEQ, hidden=True, merge=True, merge_level=1)
    big = merged_objs(sc)
    assert len(big) == 1 and big[0][build.PROP_NAME] == "SPINDLE.UNIT"
    names = [r["name"] for r in merged.members_of(big[0])]
    assert "SPACER" not in names and not any(n.startswith("BEARING") for n in names)
    assert big[0][merged.MERGED] == 12 - 3
    assert any("3 parts hidden inside other parts" in ln.text for ln in sc.fresing.report_left)
    assert check_slots_follow_groups(big[0]) == 0
    st = IS.settings(build.model_roots(sc)[0])
    assert st.hidden and st.merge


def _cache(folder, meshes: dict, placed: list, names: list, candidates=None):
    """A stored import of made-up shapes: one top assembly, one part per placement."""
    os.makedirs(folder, exist_ok=True)
    nodes = [{"uid": "T#1", "name": "T", "instance": "", "parent": -1, "matrix": EYE.tolist(), "kind": "assembly",
              "mesh": -1, "color": None}]
    for (mid, m), name in zip(placed, names):
        nodes.append({"uid": f"T#1/{name}#1", "name": name, "instance": "", "parent": 0,
                      "matrix": np.asarray(m).tolist(), "kind": "part", "mesh": mid, "color": None})
    arrays = {}
    meta = []
    for mid in sorted(meshes):
        p, t = meshes[mid]
        arrays[f"p{mid}"] = np.asarray(p, dtype=np.float32)
        arrays[f"t{mid}"] = np.asarray(t, dtype=np.int32)
        meta.append({"name": f"M{mid}", "tris": len(t)})
    np.savez(os.path.join(folder, "meshes.npz"), **arrays)
    if candidates is None:
        res = H.hidden_parts(meshes, placed)
        candidates = [nodes[1 + i]["uid"] for i in res.hidden]
    info = {"version": 0, "source": "", "nodes": nodes, "meshes": meta, "leave": {"hidden": True}, "left_out": [],
            "hidden_candidates": candidates, "stats": {}}
    with open(os.path.join(folder, "tree.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh)
    return str(folder)


def test_rays_hide_what_a_closed_box_holds(tmp_path):
    box = H._test_box(1.0, 0.04)
    cube = H._test_cube(0.3)
    folder = _cache(tmp_path / "closed", {0: box, 1: cube}, [(0, EYE), (1, EYE)], ["BOX", "CUBE"])
    got = hidden_check.confirm(folder)
    assert got["candidates"] == 1 and got["hidden"] == 1


def test_rays_keep_a_panel_seen_through_a_window_the_grid_closed(tmp_path):
    """A 12 m room with a 1.2 m square window, in a model 400 m long (cells of 1.27 m close the window): a 4 x 4 m
    panel 2.8 m behind the window, square to it, is a candidate of the grid – and plainly seen through the window from
    outside, so the rays must keep it. (Found: left out. The rays start only from the panel's 8 corners and 12
    triangle middles, none of them behind the window: a big flat face is never looked from where it is seen.)"""
    room = box_with_hole(12.0, 0.2, 1.2)
    panel = plate((0, 0, 0), (0.2, 4.0, 4.0))
    far = plate((0, 0, 0), (1.0, 1.0, 1.0))
    meshes = {0: room, 1: panel, 2: far}
    placed = [(0, EYE), (1, at(x=2.9)), (2, at(x=400.0))]
    res = H.hidden_parts(meshes, placed)
    assert res.hidden == [1], f"(set-up: the grid of {res.cell:.2f} m should close the window)"
    folder = _cache(tmp_path / "window", meshes, placed, ["ROOM", "PANEL", "FAR"])
    got = hidden_check.confirm(folder)
    assert got["candidates"] == 1 and got["hidden"] == 0, got


def test_rays_keep_a_candidate_right_behind_a_hole(tmp_path):
    """The rays alone (candidate given): a 0.4 m cube 1 cm behind a 10 cm hole in a closed 1 m box, its face square to
    the hole – seen from outside through the hole. (Found: left out, as above.)"""
    box = box_with_hole(1.0, 0.04, 0.10)
    cube = H._test_cube(0.4)
    folder = _cache(tmp_path / "hole", {0: box, 1: cube}, [(0, EYE), (1, at(x=0.46 - 0.01 - 0.2))], ["BOX", "CUBE"],
                    candidates=["T#1/CUBE#1"])
    got = hidden_check.confirm(folder)
    assert got["hidden"] == 0, got


def test_rays_keep_a_rod_seen_down_an_open_pipe(tmp_path):
    """A rod in a long pipe open at its ends, its end 10 cm in: a view along the pipe reaches it."""
    pipe = square_pipe(3.0, 0.10, 0.01)
    rod = plate((0, 0, 0), (2.8, 0.02, 0.02))
    folder = _cache(tmp_path / "pipe", {0: pipe, 1: rod}, [(0, EYE), (1, EYE)], ["PIPE", "ROD"],
                    candidates=["T#1/ROD#1"])
    got = hidden_check.confirm(folder)
    assert got["hidden"] == 0, got


def test_a_candidate_out_in_the_open_is_kept_and_the_check_runs_once(tmp_path):
    cube = H._test_cube(0.3)
    folder = _cache(tmp_path / "open", {0: cube}, [(0, EYE), (0, at(x=2))], ["A", "B"],
                    candidates=["T#1/A#1", "T#1/B#1"])
    got = hidden_check.confirm(folder)
    assert got["candidates"] == 2 and got["hidden"] == 0
    assert hidden_check.confirm(folder) == {}


def test_without_hidden_drops_an_assembly_left_empty_and_keeps_an_empty_one():
    nodes = [{"uid": "T", "name": "T", "kind": "assembly", "parent": -1},
             {"uid": "T/S", "name": "S", "kind": "assembly", "parent": 0},
             {"uid": "T/S/P", "name": "P", "kind": "part", "parent": 1, "mesh": 0},
             {"uid": "T/E", "name": "E", "kind": "assembly", "parent": 0},
             {"uid": "T/Q", "name": "Q", "kind": "part", "parent": 0, "mesh": 1},
             {"uid": "T/S2", "name": "S2", "kind": "assembly", "parent": 0},
             {"uid": "T/S2/P", "name": "P", "kind": "part", "parent": 5, "mesh": 0}]
    out = build.without_hidden(nodes, {"left_out": [{"uid": "T/S/P", "reason": "hidden"}]})
    uids = [n["uid"] for n in out]
    assert uids == ["T", "T/E", "T/Q", "T/S2", "T/S2/P"]
    for n in out:
        if n["parent"] >= 0:
            assert out[n["parent"]]["uid"] == n["uid"].rsplit("/", 1)[0]


# -- the window's choices ------------------------------------------------------------------------------------------

def test_the_window_choices_reach_the_stored_settings():
    op = types.SimpleNamespace(size_choice="ALL", fasteners=IO.FASTENERS_INCLUDE, floor=False, hidden=True,
                               merge=True, merge_level=25)
    IS.STATE.pop("mode", None)
    out = IS.leave_choices(op, bpy.context, rows_too=False)
    assert out["merge"] and out["merge_level"] == IO.MAX_LEVEL and out["hidden"]
    assert out["leave"].get("hidden") is True
    assert IO.merge_of(out) == IO.MAX_LEVEL
    saved = IO.clean_saved(out)
    assert saved["merge"] and saved["merge_level"] == IO.MAX_LEVEL and saved["hidden"]


# -- the stored import and the switch ----------------------------------------------------------------------------------

def test_the_switch_off_after_on_brings_every_part_in_a_new_import_and_on_again_leaves_them_out():
    n_on = len(parts(imported(SEQ, hidden=True)))
    n_off = len(parts(imported(SEQ)))
    assert n_off == n_on + 3
    assert len(parts(imported(SEQ, hidden=True))) == n_on
    assert len(parts(imported(SEQ, merge=True))) == n_off - 12 + 1


# -- weld bodies inside a merged sub-assembly ------------------------------------------------------------------------

WELDMENT = os.path.join(HERE, "data", "test_weldment_cad_inventor.step")


def _welds(sc):
    return sorted((o for o in sc.objects if o.name.startswith("Weld ") and not o.name.endswith("heat")),
                  key=lambda o: o.name)


def test_weld_beads_inside_a_merged_sub_assembly_make_the_same_welds(tmp_path):
    """The beads of a weldment inside a merged sub-assembly make the same welds as in a plain import: 6, same
    triangles. (Found: 9 – a bead round the tube came apart in 4 welds of 31 mm where the plain import has one of
    180 mm; fixed: a weldment's parts stay parts.)"""
    src = crafted(plain_cache(WELDMENT), tmp_path / "weld", _wrap_in_sub_assembly)
    plain = built_from(src)
    w_plain = _welds(plain)
    tris, n_plain = sum(len(o.data.polygons) for o in w_plain), len(w_plain)
    sc = built_from(src, merge=True, merge_level=1)
    # the fix (worker): a weldment's parts stay parts of their own next to its weld body, so the finder sees what a
    # plain import gives it; here the whole sub-assembly is that weldment, so nothing of it is merged
    assert not merged_objs(sc)
    assert any(o.get(build.PROP_NAME) == "Welds" for o in sc.objects)
    w = _welds(sc)
    assert sum(len(o.data.polygons) for o in w) == tris
    assert n_plain == 6
    assert len(w) == n_plain, [o.name for o in w]
