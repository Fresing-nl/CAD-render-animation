"""Task 0607: own lifting gear (Make lifting gear, tasks 0605 / 0606) used in a plan – one lookup over the project's
copies, the user's library and the built-ins; an own lifting tool offered as rigging; the item hung with its own model
(not boxes); its own checks (``lifting_own.use_checks``) with the real share each bottom point carries; "a newer one is
in your library – Use the new one"."""

from __future__ import annotations

import json
import math
import os

import numpy as np
import pytest

from fresing_render.core import gear_layout as GLY
from fresing_render.core import lifting_gear as LG
from fresing_render.core import lifting_library as LL
from fresing_render.core import lifting_set as LS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "fresing_render", "data")


# --------------------------------------------------------------------------------------------------------------------
# plain Python: the lookup, positions on a set node, a lifting tool as rigging

def _own(kind="spreader_beam", tool=None, positions=True) -> dict:
    """A 1.1 item as Make lifting gear writes it: two positions, the second with its own WLL."""
    r = {"top": [[0.0, 0.0, 0.3]], "bottom": [[-1.0, 0.0, -0.3], [1.0, 0.0, -0.3]], "height": 0.8,
         "cog": [0.0, 0.0, 0.0], "position": 0}
    if positions:
        r["positions"] = [{"name": "2 m", "bottom": [[-1.0, 0.0, -0.3], [1.0, 0.0, -0.3]], "wll": 8.0},
                          {"name": "4 m", "bottom": [[-2.0, 0.0, -0.3], [2.0, 0.0, -0.3]], "wll": 5.0}]
    if tool:
        r["tool"] = tool
    d = LL.new_item(kind, "OWN-1", "Own beam", "t", "m", wll=5.0, mass=0.4, rigging=r,
                    source="made with Make lifting gear")
    d.pop("charts", None)
    d["revision"] = 1
    return d


def test_chain_lookup_takes_the_first_answer_and_passes_a_failing_one():
    def broken(ref):
        raise OSError("share not reachable")
    look = LS.chain_lookup(broken, lambda r: {"a": 1} if r == "x" else None, lambda r: {"a": 2})
    assert look("x") == {"a": 1}
    assert look("y") == {"a": 2}
    assert LS.chain_lookup(None, lambda r: None)("z") is None


def test_a_project_ref_and_a_library_path_give_their_numbers():
    d = _own()
    project = {"kind": "spreader", "id": "n1", "ref": "project:Own beam"}
    library = {"kind": "spreader", "id": "n2", "ref": "/lib/Own beam/Own beam.json"}
    for node in (project, library):                           # before 0607: "… is not in the library"
        assert LS.numbers(node).problems and "not in the library" in LS.numbers(node).problems[0]
    look = LS.chain_lookup(lambda r: d if r == "project:Own beam" else None,
                           lambda r: d if r.endswith(".json") else None, LS.default_lookup)
    for node in (project, library):
        n = LS.numbers(node, look)
        assert not n.problems and n.wll == pytest.approx(5000.0) and n.mass == pytest.approx(400.0)


def test_the_position_on_a_set_node_picks_its_points_and_wll():
    d = _own()
    look = LS.chain_lookup(lambda r: d)
    node = {"kind": "spreader", "id": "n1", "ref": "project:Own beam"}
    assert LS.spreader_bottom(node, look) == d["rigging"]["bottom"]
    node["position"] = 1
    assert LS.spreader_bottom(node, look) == [[-2.0, 0.0, -0.3], [2.0, 0.0, -0.3]]
    assert LS.numbers(node, look).wll == pytest.approx(5000.0)
    node["position"] = 0
    assert LS.numbers(node, look).wll == pytest.approx(8000.0)
    node["position"] = 7                                      # a position the item does not have: its own in use
    assert LS.spreader_bottom(node, look) == d["rigging"]["bottom"]


def test_an_own_lifting_tool_is_offered_as_rigging_and_as_a_strip_piece():
    yoke = LL.from_data(_own("lifting_tool", tool="yoke", positions=False))
    assert not yoke.problems, yoke.problems
    plain = LL.from_data({**_own("lifting_tool", positions=False)})
    assert LG.is_rigging(yoke) and not LG.is_rigging(plain)
    assert "lifting_tool" in LG.SPREADER_KINDS
    assert GLY.item_node(yoke)[0] == "spreader" and GLY.item_node(plain) is None
    groups = GLY.strip_items((), project=[("YK-3", "project:YK-3")])
    assert groups[0] == (GLY.IN_PROJECT, [("spreader", "YK-3", {"ref": "project:YK-3"})])
    assert GLY.strip_items(())[0][0] != GLY.IN_PROJECT


# --------------------------------------------------------------------------------------------------------------------
# Blender as a module: the H-frame, the yoke and the beam hung with their own model

@pytest.fixture(scope="module")
def registered(tmp_path_factory):
    bpy = pytest.importorskip("bpy")
    import fresing_render
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    from fresing_render.blender import ops_import
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("own_gear_use_cache")))
    yield
    ops_import.use_cache_root(None)
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.fixture
def scene(registered, tmp_path, monkeypatch):
    import bpy
    from fresing_render.blender import lifting as BL
    from fresing_render.blender import own_gear as OG
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    bpy.context.scene.fresing.out_folder = str(tmp_path / "out")
    lib = tmp_path / "lib"
    lib.mkdir()
    monkeypatch.setattr(BL, "user_folders", lambda: [str(lib)])
    BL.forget()
    BL.library(force=True)
    OG.reset()
    yield bpy.context.scene
    OG.reset()


def _keep(scene, name, wll, edit=None, library: str = "") -> str:
    """The test gear read with door 1, its WLL typed, kept with Use once (and saved into ``library``)."""
    from fresing_render.blender import own_gear as OG
    from fresing_render.core import lifting_own as LO
    OG.reset()
    OG.S["scene"] = scene.name
    assert OG.read_file_now(os.path.join(DATA, f"test_gear_{name}.step")) == ""
    OG.F().wll = wll
    OG.sync_fields()
    if edit is not None:
        edit(OG.S["item"])
    assert not [c.words for c in OG.checks() if c.level == LO.RED]
    OG.use_once(scene)
    if library:
        OG.save_library(library)
    return OG.S["item"].name


def _beam_points(scene, row_name):
    """(row, its item data, bottom points in its own frame)."""
    from fresing_render.blender import lifting_rig as RG
    from fresing_render.core import lifting_own as LO
    d = RG.project_data(LO.project_ref(row_name), scene)
    return d, [np.asarray(b, float) for b in d["rigging"]["bottom"]]


def _load_under(scene, bottom, mass_t=4.0, cog_dx=0.0):
    """A box load whose lift points stand straight under the gear's bottom points (the gear's middle over (6, 0))."""
    import bpy
    from fresing_render.blender import lifting as BL
    from fresing_render.blender import lifting_rig as RG
    xs = [b[0] for b in bottom]
    ys = [b[1] for b in bottom]
    size = (max(xs) - min(xs) + 1.0, max(ys) - min(ys) + 1.0, 1.0)
    ld = BL.new_box(scene, size, mass_t, location=(6.0, 0.0, 0.0), name="Box")
    bpy.context.view_layer.update()
    mk = BL.ensure_marker(scene, ld)
    from mathutils import Vector
    mk.location = Vector((cog_dx, 0.0, 0.5))
    bpy.context.view_layer.update()
    for b in bottom:
        RG.add_point(scene, ld, ld.box, (6.0 + b[0], b[1], 1.0))
    ld.leg_length = 2.0
    ld.top_length = 3.0
    return ld


def _crane_over(scene, ld, up=9.0):
    import bpy
    from fresing_render.blender import lifting as BL
    c = BL.place(bpy.context, os.path.join(DATA, "lifting", "AT-40"), (1.0, 7.6, 0.0), math.pi)
    BL.apply_pose(scene, c, "Set up")
    p = BL.above_load(scene, ld)
    p[2] += up
    a = BL.hook_to(scene, c, p, ld)
    assert a.ok, a.reason
    return c


def _kabsch(A, B):
    """The rigid move M (4 x 4) with M @ A ≈ B."""
    ca, cb = A.mean(axis=0), B.mean(axis=0)
    U, _s, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    D = np.diag([1.0, 1.0, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, cb - R @ ca
    return M


def _drawn_frame(scene, ld):
    """Where the drawn model stands: the move from the item's own frame (its project mesh) to the world, from the
    drawn object's points – so it is measured, not taken from the code that drew it."""
    from fresing_render.blender import lifting_rig as RG
    ob, ref = RG.own_drawn(ld, scene)
    P, _T = RG.model_of(ref, scene)
    n = len(ob.data.vertices)
    W = np.empty(n * 3, np.float32)
    ob.data.vertices.foreach_get("co", W)
    W = W.reshape(-1, 3).astype(float) @ np.asarray(ob.matrix_world)[:3, :3].T + np.asarray(ob.matrix_world)[:3, 3]
    k = np.linspace(0, len(P) - 1, min(len(P), 200)).astype(int)
    return ob, _kabsch(P[k].astype(float), W[k])


@pytest.mark.parametrize("name, wll", [("hframe", 12.0), ("yoke", 6.0), ("beam", 10.0)])
def test_the_gear_hangs_with_its_own_model_under_the_legs(scene, name, wll):
    import bpy
    from fresing_render.blender import lifting as BL
    from fresing_render.blender import lifting_rig as RG
    from fresing_render.core import lifting_own as LO
    gname = _keep(scene, name, wll)
    d, bottom = _beam_points(scene, gname)
    ld = _load_under(scene, bottom, mass_t=min(3.0, wll / 2))
    ld.spreader = LO.project_ref(gname)
    assert RG.spreader_of(ld) is not None and not RG.spreader_of(ld).problems
    c = _crane_over(scene, ld)
    h = RG.hang(scene, c, ld)
    bpy.context.view_layer.update()
    drawn = [r.obj for r in ld.rig_objects if r.obj is not None and r.obj.name.startswith(RG.SPREADER)]
    assert len(drawn) == 1 and RG.own_drawn(ld, scene)[0] == drawn[0], "the item's own model is drawn (not boxes)"
    assert len(drawn[0].data.polygons) == len(scene.fresing.lifting.own_gear[0].mesh.polygons)
    ob, M = _drawn_frame(scene, ld)
    legs = [lg for lg in h.legs if not lg.at_hook]
    assert len(legs) == len(bottom)
    for b in bottom:
        w = (M @ np.r_[b, 1.0])[:3]
        gap = min(float(np.linalg.norm(np.asarray(lg.top, float) - w)) for lg in legs)
        assert gap < 0.01, f"{name}: a padeye of the drawn model is {gap * 1000:.1f} mm from its leg"
    # it rides with the hook as the boxes did
    BL.forget()
    was = np.asarray(ob.matrix_world).copy()
    rig = BL.rig_of(c)
    hoist = rig.role["hoist"]
    v = BL.values(scene, c)
    BL.set_values(scene, c, {hoist: float(v.get(hoist, 0.0)) + 500.0})
    bpy.context.view_layer.update()
    moved = np.asarray(ob.matrix_world)[:3, 3] - was[:3, 3]
    assert np.allclose(moved, [0.0, 0.0, -0.5], atol=0.002), moved
    r = RG.result(ld)
    own = [x for x in r["checks"] if x["check"] == "Own gear"]
    assert len(own) == 1 and own[0]["status"] in ("ok", "amber"), own
    assert f"WLL {wll:g} t" in own[0]["title"]


def test_the_model_s_holes_are_where_its_file_puts_the_padeyes(scene):
    """The project mesh and the item's points share one frame: each bottom point of the yoke and the beam lies on
    the axis of a round face of the model."""
    for name in ("yoke", "beam"):
        gname = _keep(scene, name, 6.0)
        row = next(g for g in scene.fresing.lifting.own_gear if g.name == gname)
        ax = np.asarray(row.mesh["fr_axes"], float).reshape(-1, 7)
        _d, bottom = _beam_points(scene, gname)
        for b in bottom:
            dist = [float(np.linalg.norm(np.cross(b - a[:3], a[3:6] / np.linalg.norm(a[3:6])))) for a in ax]
            assert min(dist) < 0.01, (name, b, min(dist))


def test_an_off_centre_load_overloads_one_bottom_point_and_nothing_else(scene):
    from fresing_render.blender import lifting as BL
    from fresing_render.blender import lifting_rig as RG
    from fresing_render.core import lifting_own as LO

    def own_point_wll(item):
        for b in item.ticked("bottom"):
            b.wll = 3.0
    gname = _keep(scene, "beam", 10.0, edit=own_point_wll)
    _d, bottom = _beam_points(scene, gname)
    ld = _load_under(scene, bottom, mass_t=5.0, cog_dx=1.2)    # 5 t, its CoG 1.2 m towards one end: ~3.5 + 1.5 t
    ld.spreader = LO.project_ref(gname)
    c = _crane_over(scene, ld)
    h, used = RG.solve(scene, c, ld)
    rows, reds = RG.own_rows(ld, h, used, scene)
    assert [x.id for x in reds] == ["over_point_wll"], [x.words for x in reds]
    shares = rows[0]["shares"]
    assert max(shares) > 3.0 > min(shares) and sum(shares) == pytest.approx(5.0, rel=0.02)
    assert rows[0]["status"] == "red" and rows[0]["use"] == pytest.approx(0.5, rel=0.01)    # 5 t of its 10 t: fine
    with pytest.raises(ValueError) as e:                         # its red row stops Hang on the hook
        RG.hang(scene, c, ld)
    assert "own WLL (3 t)" in str(e.value)
    assert ld.rig_state == "NONE"


def test_the_load_hung_in_the_middle_shows_the_row_on_the_plan_sheet(scene):
    from fresing_render.blender import lifting_path as LPB
    from fresing_render.blender import lifting_rig as RG
    from fresing_render.core import lifting_own as LO

    def own_point_wll(item):
        for b in item.ticked("bottom"):
            b.wll = 3.0
    gname = _keep(scene, "beam", 10.0, edit=own_point_wll)
    _d, bottom = _beam_points(scene, gname)
    ld = _load_under(scene, bottom, mass_t=5.0)
    ld.spreader = LO.project_ref(gname)
    c = _crane_over(scene, ld)
    RG.hang(scene, c, ld)
    own = [x for x in RG.result(ld)["checks"] if x["check"] == "Own gear"]
    assert own and own[0]["status"] == "ok" and all(s < 3.0 for s in own[0]["shares"])
    ck = LPB.checks(scene, c, ld, clearance=False)
    rows = [r for r in ck._rigging() if r.id == "Own gear"]
    assert rows and "LB-6" in rows[0].words and "WLL 10 t" in rows[0].words, [r.words for r in rows]


def test_a_set_node_with_a_project_ref_hangs_the_project_copy(scene):
    import bpy
    from fresing_render.blender import lifting_rig as RG
    from fresing_render.core import lifting_own as LO
    gname = _keep(scene, "beam", 10.0)
    _d, bottom = _beam_points(scene, gname)
    ld = _load_under(scene, bottom, mass_t=3.0)
    g = LS.Graph()
    hook = g.add("crane_hook")
    top = g.add("chain", diameter=13, length=3.0)
    sp = g.add("spreader", ref=LO.project_ref(gname))
    g.link(hook, top)
    g.link(top, sp)
    for _b in bottom:
        leg = g.add("chain", diameter=10, length=2.0)
        end = g.add("lift_point")
        g.link(sp, leg)
        g.link(leg, end)
    ld[RG.SET_KEY] = g.to_json()
    sg = RG.spreader_of(ld)
    assert sg is not None and not sg.problems and sg.wll == pytest.approx(10000.0)
    assert len(sg.bottom) == 2 and RG.rigging_mass(ld) > 0
    assert not LS.problems(g, 2, solving=True, lookup=RG.lookup(scene))
    c = _crane_over(scene, ld)
    RG.hang(scene, c, ld)
    bpy.context.view_layer.update()
    assert RG.own_drawn(ld, scene)[0] is not None
    assert RG.own_of(ld, scene)["via"] == "set"


def test_the_spreader_row_lists_the_project_s_gear_first(scene):
    from fresing_render.blender import lifting_rig as RG
    from fresing_render.core import lifting_own as LO
    gname = _keep(scene, "yoke", 6.0)
    ch = RG.gear_choices("spreader", scene)
    assert ch[0] == (LO.project_ref(gname), gname)
    assert any(p.startswith("builtin:") for p, _n in ch[1:])


def test_use_the_new_one_replaces_the_copy_and_an_old_project_is_unchanged(scene, tmp_path):
    from fresing_render.blender import lifting as BL
    from fresing_render.blender import lifting_rig as RG
    lib = BL.user_folders()[0]
    gname = _keep(scene, "beam", 10.0, library=lib)
    BL.library(force=True)
    row = scene.fresing.lifting.own_gear[0]
    assert RG.newer_words(row) == "", "the same numbers: nothing to say"
    rev = row.revision
    before = row.data
    # the library's item gets a new WLL (saved again over it: revision 2)
    from fresing_render.blender import own_gear as OG
    OG.F().wll = 12.0
    OG.sync_fields()
    OG.save_library(lib)
    BL.library(force=True)
    assert row.data == before, "a project never changes by itself"
    words = RG.newer_words(row)
    assert words.startswith(f"A newer {gname} is in your library")
    import bpy
    bpy.ops.ed.undo_push(message="before")
    assert bpy.ops.fresing.own_gear_use_newer(name=gname) == {"FINISHED"}
    bpy.ops.ed.undo_push(message="Use the new one")
    row = bpy.context.scene.fresing.lifting.own_gear[0]
    assert row.revision == rev + 1 and RG.newer_words(row) == ""
    assert RG.gear(f"project:{gname}", bpy.context.scene).wll == pytest.approx(12000.0)
    assert len(row.mesh.polygons) > 0
    with pytest.raises(ValueError):
        RG.use_newer(bpy.context.scene, gname)                  # nothing newer now
    bpy.ops.ed.undo()                                           # one Ctrl+Z: the old copy is back
    row = bpy.context.scene.fresing.lifting.own_gear[0]
    assert row.data == before and row.revision == rev
    assert RG.gear(f"project:{gname}", bpy.context.scene).wll == pytest.approx(10000.0)


def test_no_own_gear_keeps_an_old_load_s_hang_key(scene):
    """Even without own gear the hang records its inputs. Older rules require a new hang."""
    from fresing_render.blender import lifting as BL
    from fresing_render.blender import lifting_rig as RG
    ld = BL.new_box(scene, (2.0, 1.0, 1.0), 1.0, location=(6.0, 0.0, 0.0), name="Box")
    key = RG._key(scene, ld)
    assert key[-1] == ["rules", RG.RULES]                       # task 0962: the rules it was hung by, always last
    assert key[-2][0] == "inputs"
    assert len(key) == 12 and json.loads(json.dumps(key))[5] == ""


def test_an_item_without_a_model_keeps_the_boxes(scene):
    from fresing_render.blender import lifting_rig as RG
    from fresing_render.core import lifting_own as LO
    gname = _keep(scene, "beam", 10.0)
    scene.fresing.lifting.own_gear[0].mesh.clear_geometry()
    _d, bottom = _beam_points(scene, gname)
    ld = _load_under(scene, bottom, mass_t=3.0)
    ld.spreader = LO.project_ref(gname)
    c = _crane_over(scene, ld)
    RG.hang(scene, c, ld)
    assert RG.own_drawn(ld, scene) == (None, "")
    assert any(r.obj is not None and r.obj.name.startswith(RG.SPREADER) for r in ld.rig_objects), "the boxes"


def test_the_gear_strip_starts_with_the_project_s_gear(scene):
    from fresing_render.blender import gear_nodes as GN
    from fresing_render.core import lifting_own as LO
    gname = _keep(scene, "yoke", 6.0)
    groups = GN.strip_items()
    assert groups[0][0] == GLY.IN_PROJECT and groups[0][1][0][2] == {"ref": LO.project_ref(gname)}
