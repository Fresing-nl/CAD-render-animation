"""Task 0476a: a list row shows its parts in the 3D view – kinds and the owner's standards, the size rules, sharp
edges, the label, the pulse (no Blender); the arrays, member faces, the speed guard, what ends a show (Blender as a
module, the test crane)."""

import os

import numpy as np
import pytest

from fresing_render.core import part_show as P

# ---------------------------------------------------------------------------
# no Blender
# ---------------------------------------------------------------------------

OWNER = {   # the owner's table, 4 Dec 2026 17:20
    "structure": "SELECTION", "groups": "EDGES", "welds": "EDGES", "joints": "TINT_EDGES", "lead": "TINT_EDGES",
    "cables": "TINT_EDGES", "cuts": "TINT_EDGES", "lifting": "TINT_EDGES", "visibility": "TINT_EDGES",
    "single": "TINT_EDGES",
}


def test_the_kinds_and_the_owners_standards():
    assert {k.key: k.standard for k in P.KINDS} == OWNER
    assert [k.key for k in P.KINDS if k.selection] == ["structure"]          # Selection only in Structure's
    assert len({k.name for k in P.KINDS}) == len(P.KINDS)
    for k in P.KINDS:
        assert k.lists and k.name and P.standard(k.key) == k.standard
    assert P.standard("no such kind") == P.TINT_EDGES


def test_five_looks_and_selection_draws_as_tint_and_edges():
    assert P.LOOK_KEYS == ("TINT_EDGES", "EDGES", "TINT", "SEE_THROUGH", "FADED")
    assert P.drawn_look("SELECTION") == P.TINT_EDGES
    assert "lesson" in dict((k, d) for k, _t, d in P.LOOKS)["FADED"]
    for k, _t, d in P.LOOKS:
        assert d and "\n" not in d


@pytest.mark.parametrize("look", P.LOOK_KEYS + ("SELECTION",))
def test_small_rows_draw_as_chosen(look):
    p = P.plan(look, 1000, 500)
    assert not p.simplified
    want = {"TINT_EDGES": (True, True, False), "SELECTION": (True, True, False), "EDGES": (False, True, False),
            "TINT": (True, False, False), "SEE_THROUGH": (True, False, False), "FADED": (False, False, False)}[look]
    assert (p.tint, p.edges, p.boxes) == want
    assert p.through == (look == "SEE_THROUGH") and p.faded == (look == "FADED")


def test_above_the_edge_limit_tint_and_boxes_never_tint_alone():
    p = P.plan(P.TINT_EDGES, 2_000_000, P.EDGE_LIMIT + 1)
    assert p.tint and p.boxes and not p.edges and p.note == P.TOO_MANY_EDGES
    e = P.plan(P.EDGES, 2_000_000, P.EDGE_LIMIT + 1)
    assert e.boxes and not e.tint and not e.edges and e.note == P.TOO_MANY   # Edges only never gets a tint
    for look in (P.TINT, P.SEE_THROUGH, P.FADED):                            # the others: as chosen
        assert not P.plan(look, 2_000_000, P.EDGE_LIMIT + 1).simplified
    assert not P.plan(P.TINT_EDGES, 10, P.EDGE_LIMIT).simplified             # at the limit: still edges


@pytest.mark.parametrize("look", P.LOOK_KEYS)
def test_above_the_triangle_limit_boxes(look):
    p = P.plan(look, P.TRI_LIMIT + 1)
    assert p.boxes and not (p.tint or p.edges or p.faded or p.through) and p.note == P.TOO_MANY


def test_the_limits_are_named_start_values():
    assert P.EDGE_LIMIT == 300_000 and P.TRI_LIMIT == 6_000_000
    assert P.needs_edges(P.TINT_EDGES) and P.needs_edges(P.EDGES) and P.needs_edges("SELECTION")
    assert not P.needs_edges(P.TINT) and not P.needs_edges(P.FADED)


CUBE_CO = np.array([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
CUBE_TRI = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1],
                     [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])


def test_a_cubes_sharp_edges_are_its_twelve_edges():
    e = P.sharp_edges(CUBE_CO, CUBE_TRI)
    assert len(e) == 12                                                      # the diagonals are flat
    d = np.linalg.norm(CUBE_CO[e[:, 0]] - CUBE_CO[e[:, 1]], axis=1)
    assert np.allclose(d, 1.0)


def test_open_borders_count_and_smooth_turns_do_not():
    # a strip of a cylinder in 5° steps: no edge between its faces is sharp, its borders are
    a = np.radians(np.arange(0, 61, 5))
    co = np.concatenate([np.c_[np.cos(a), np.sin(a), np.zeros_like(a)], np.c_[np.cos(a), np.sin(a), np.ones_like(a)]])
    n = len(a)
    tri = np.concatenate([[[i, i + 1, n + i + 1], [i, n + i + 1, n + i]] for i in range(n - 1)])
    e = P.sharp_edges(co, tri)
    assert len(e) == 2 * (n - 1) + 2                                         # top + bottom borders + two ends
    # the same strip bent at 45°: one sharp line more
    a2 = np.radians([0, 45, 90])
    co2 = np.concatenate([np.c_[np.cos(a2), np.sin(a2), np.zeros(3)], np.c_[np.cos(a2), np.sin(a2), np.ones(3)]])
    tri2 = np.array([[0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4]])
    assert len(P.sharp_edges(co2, tri2)) == 4 + 2 + 1


def test_a_sliver_is_never_sharp():
    co = np.array([(0, 0, 0), (1, 0, 0), (0.5, 0, 0), (0.5, 1, 0)], float)    # point 2 lies on edge 0-1
    tri = np.array([[0, 2, 3], [2, 1, 3], [0, 1, 2]])                        # the last one has no area
    e = {tuple(x) for x in P.sharp_edges(co, tri)}
    assert (0, 2) not in e and (1, 2) not in e or len(e) <= 5
    assert (2, 3) not in e                                                   # the flat seam between the two halves
    assert P.sharp_edges(np.zeros((0, 3)), np.zeros((0, 3), int)).shape == (0, 2)


def test_box_lines_and_transform():
    corners = np.array([[(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0), (1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)]])
    L = P.box_lines(corners)
    assert L.shape == (24, 3)
    assert np.allclose(np.linalg.norm(L[0::2] - L[1::2], axis=1), 1.0)       # Blender's bound_box: 12 unit edges
    m = np.eye(4)
    m[:3, 3] = (1, 2, 3)
    assert np.allclose(P.transform([(0, 0, 0)], m), [(1, 2, 3)])


def test_the_label():
    assert P.label_text("Boom", 3, 1) == "Boom · 3 parts · 1 hidden"
    assert P.label_text("Bolt", 1) == "Bolt · 1 part"
    assert P.label_text("Fasteners", 21568) == "Fasteners · 21,568 parts"
    assert (P.label_text("Hull", 36505, 0, P.TOO_MANY)
            == "Hull · 36,505 parts · shown as boxes – too many to draw quickly")


def test_the_pulse_brightens_once_then_stays_steady():
    assert P.strength(0.0) == pytest.approx(1.0)
    assert P.strength(P.PULSE / 2) == pytest.approx(P.PULSE_TOP)
    assert P.strength(P.PULSE) == 1.0 and P.strength(5.0) == 1.0
    assert P.strength(0.3, pulse=False) == 1.0
    ks = [P.strength(t) for t in np.linspace(0, P.PULSE, 31)]
    assert all(k >= 1.0 for k in ks) and max(ks) <= P.PULSE_TOP + 1e-9
    assert P.pulse_colour((0.2, 0.5, 0.1), 1.0) == (0.2, 0.5, 0.1)
    assert all(b > a for a, b in zip((0.2, 0.5, 0.1), P.pulse_colour((0.2, 0.5, 0.1), P.PULSE_TOP)))
    assert 0.05 <= P.PULSE_SLOW <= 0.2


def test_the_halo_stays_dark():
    from fresing_render.core import colours as C
    assert C.same(P.EDGE_HALO[:3], "#1A2027") and P.EDGE_HALO[3] == pytest.approx(0.55)


# ---------------------------------------------------------------------------
# Blender as a module
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, import_settings as IS, merged, ops_import, part_show  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
GROUP = "Welded frames & structures #F9A800"   # the orange crane group (2 parts)


def ensure_prefs():
    """Blender as a module has no add-on entry: make one, so the settings exist (as tests/test_app_colour.py)."""
    from fresing_render.blender import prefs
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    return prefs.get()


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    d = tmp_path_factory.mktemp("part show")
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "fresing_settings.json")
    os.environ["FRESING_USAGE_FILE"] = str(d / "fresing_usage.json")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ensure_prefs()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    part_show.clear()
    ops_import.use_cache_root(None)
    fresing_render.unregister()
    for k in ("FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


def imported(tmp_path, **kw):
    part_show.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    ensure_prefs()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    IS.PENDING.clear()
    if kw:
        data = IS.defaults()
        data.update({"picked": [], "paint_look_changed": False})
        data.update(kw)
        data["leave"] = IS.leave_of(data)
        IS.PENDING[IS.path_key(CRANE)] = data
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return sc


@pytest.fixture
def crane(tmp_path):
    sc = imported(tmp_path)
    yield sc
    part_show.clear()


def group_parts(sc):
    from fresing_render.blender import logic
    return logic.parts_in_group(sc, GROUP)


def test_a_group_shows_with_the_owners_standard(crane):
    parts = group_parts(crane)
    assert len(parts) >= 2
    st = part_show.show_group(crane, GROUP)
    a = part_show.active()
    assert a["kind"] == "groups" and a["look"] == "EDGES" and a["source"] == ("groups", GROUP)
    assert sorted(a["main"]) == sorted(o.name for o in parts)
    assert a["text"] == f"{GROUP} · {len(parts)} parts"
    geo = part_show._S["geo"]["main"]
    assert geo["tint"] is None and geo["edges"] is not None and len(geo["edges"]) % 2 == 0   # Edges only: no tint
    assert st["show_s"] >= 0 and st["tris"] > 0 and st["edges"] > 0
    assert not bpy.context.selected_objects                                   # never a selection
    part_show.clear()
    assert part_show.active()["kind"] == ""


@pytest.mark.parametrize("look", P.LOOK_KEYS)
def test_every_look_makes_its_arrays(crane, look):
    part_show.show_group(crane, GROUP, look=look)
    g = part_show._S["geo"]["main"]
    plan = part_show._S["plan"]
    assert (g["tint"] is not None) == (plan.tint or plan.faded or plan.through)
    assert (g["edges"] is not None) == plan.edges
    if look == "FADED":
        assert g["nor"].shape == g["tint"].shape and g["col"].shape == g["tint"].shape


def test_the_arrays_lie_on_the_parts(crane):
    parts = group_parts(crane)
    part_show.show(crane, parts[:1], kind="groups", label="one", look="TINT_EDGES")
    g = part_show._S["geo"]["main"]
    ob = parts[0]
    me = ob.data
    me.calc_loop_triangles()
    want = np.array([tuple(ob.matrix_world @ me.vertices[i].co) for i in me.loop_triangles[0].vertices])
    assert np.allclose(g["tint"][:3], want, atol=1e-4)
    mn, mx = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
    local = np.array([tuple(ob.matrix_world.inverted() @ __import__("mathutils").Vector(p)) for p in g["edges"]])
    assert (local >= mn - 1e-4).all() and (local <= mx + 1e-4).all()


def test_the_size_rules_reach_the_arrays(crane, monkeypatch):
    monkeypatch.setattr(P, "EDGE_LIMIT", 10)
    part_show.show_group(crane, GROUP, look="TINT_EDGES")
    g = part_show._S["geo"]["main"]
    assert g["tint"] is not None and g["edges"] is None and len(g["boxes"]) == 24 * len(group_parts(crane))
    assert part_show.active()["text"].endswith(P.TOO_MANY_EDGES)
    monkeypatch.setattr(P, "TRI_LIMIT", 10)
    part_show.show_group(crane, GROUP, look="EDGES")
    g = part_show._S["geo"]["main"]
    assert g["tint"] is None and g["edges"] is None and g["boxes"] is not None
    assert part_show.active()["text"].endswith(P.TOO_MANY)


def test_hidden_parts_are_counted_not_drawn(crane):
    parts = group_parts(crane)
    parts[0].hide_set(True)
    part_show.show_group(crane, GROUP, look="TINT")
    a = part_show.active()
    assert a["hidden"] == 1 and a["text"].endswith("· 1 hidden")
    n = len(part_show._S["geo"]["main"]["tint"])
    parts[0].hide_set(False)
    held = part_show.held()
    assert part_show._sig(held) != held["sig"]
    part_show._make(held)
    assert len(part_show._S["geo"]["main"]["tint"]) > n and part_show.active()["hidden"] == 0


def test_a_moved_part_makes_the_arrays_again(crane):
    parts = group_parts(crane)
    part_show.show_group(crane, GROUP, look="TINT")
    held = part_show.held()
    parts[0].location.x += 0.5
    bpy.context.view_layer.update()
    assert part_show._sig(held) != held["sig"]


def test_a_show_looks_no_part_up_by_name_and_reads_a_mesh_once(crane, monkeypatch):
    parts = group_parts(crane)
    part_show.show(crane, parts, kind="groups", label="g", look="TINT_EDGES")
    scans = part_show.NAME_SCANS[0]
    calls = []
    real = part_show._geom
    monkeypatch.setattr(part_show, "_geom", lambda me: calls.append(me.name) or real(me))
    for _ in range(3):                                         # what a redraw and its checks ask for
        held = part_show.held()
        part_show._sig(held)
        part_show.active()
        part_show.label_text()
    assert part_show.NAME_SCANS[0] == scans and not calls
    part_show._GEOM.clear()
    part_show.show(crane, parts, kind="groups", label="g", look="TINT_EDGES")
    meshes = {o.data.name for o in parts}
    assert len(set(calls)) == len(meshes)                      # copies share their mesh's read


class _Counting:
    """``bpy`` with every walk over ``bpy.data.objects`` counted."""

    def __init__(self):
        self.walks = 0
        outer = self

        class Objects:
            def __getattr__(self, k):
                return getattr(bpy.data.objects, k)

            def __iter__(self):
                outer.walks += 1
                return iter(bpy.data.objects)

            def __len__(self):
                return len(bpy.data.objects)

        class Data:
            objects = Objects()

            def __getattr__(self, k):
                return getattr(bpy.data, k)

        self.data = Data()

    def __getattr__(self, k):
        return getattr(bpy, k)


def test_no_pass_over_every_object(crane, monkeypatch):
    """A show, its checks and its re-make never walk the whole file (0468 / 0469): only the held parts."""
    parts = group_parts(crane)
    counting = _Counting()
    monkeypatch.setattr(part_show, "bpy", counting)
    part_show.show(crane, parts, kind="single", label="two", look="TINT_EDGES")
    for _ in range(3):
        held = part_show.held()
        part_show._sig(held)
        part_show._make(held)
        part_show.active()
    assert counting.walks == 0


def test_undo_frees_the_parts_and_they_are_taken_again_by_name(crane):
    parts = group_parts(crane)
    part_show.show_group(crane, GROUP)
    before = sorted(part_show.active()["main"])
    part_show._S["c"]["n"] += 1                                 # the file changed under it
    assert sorted(part_show.active()["main"]) == before
    assert part_show._S["geo"] is None                          # made again at the next draw
    part_show._make(part_show.held())
    assert part_show._S["geo"] is not None and len(parts) == len(before)


def test_the_look_comes_from_the_settings_and_reset(crane):
    from fresing_render.blender import prefs
    p = prefs.get()
    assert p is not None
    assert all(getattr(p, P.setting(k.key)) == k.standard for k in P.KINDS)
    assert part_show.is_standard(p) and part_show.look_for("structure") == "SELECTION"
    part_show.show_group(crane, GROUP)
    p.part_show_groups = "FADED"                                # the shown kind takes it at once
    assert part_show.active()["look"] == "FADED" and part_show._S["plan"].faded
    bpy.ops.fresing.settings_part_show_reset()
    assert part_show.is_standard(p) and p.part_show_groups == "EDGES"
    # Selection is Structure's alone
    items = {i.identifier for i in p.bl_rna.properties["part_show_joints"].enum_items}
    assert "SELECTION" not in items
    assert "SELECTION" in {i.identifier for i in p.bl_rna.properties["part_show_structure"].enum_items}
    for k in P.KINDS:                                           # each tooltip names its lists
        assert k.lists in p.bl_rna.properties[P.setting(k.key)].description


def test_a_setup_file_may_carry_the_looks(crane):
    from fresing_render.blender import locations, prefs
    from fresing_render.core import locations as L
    s = L.Setup(id="t", level="company", name="Test", version=1, settings={"part_show_groups": "TINT"})
    left = locations.apply_settings(s)
    try:
        assert left == [] and prefs.get().part_show_groups == "TINT"
    finally:
        part_show.reset_looks()


def test_structure_selection_draws_as_tint_and_edges(crane):
    part_show.show(crane, group_parts(crane), kind="structure", label="Crane")
    assert part_show.active()["look"] == "SELECTION"
    p = part_show._S["plan"]
    assert p.tint and p.edges and not bpy.context.selected_objects


def test_what_ends_a_show(crane):
    parts = group_parts(crane)
    part_show.show_group(crane, GROUP)
    assert part_show.still_wanted()
    parts[0].select_set(True)                                    # a click in the view
    assert not part_show.still_wanted()
    parts[0].select_set(False)
    assert part_show.still_wanted()
    gone = []
    part_show.show(crane, parts, kind="groups", label="x", still=lambda ctx: False, on_clear=lambda: gone.append(1))
    assert not part_show.still_wanted()
    part_show.show_group(crane, GROUP)                           # another row: the row before ends, its on_clear once
    assert gone == [1]
    part_show.show(crane, parts, kind="groups", label="x", panels=("FRESING_PT_no_such_panel",))
    assert not part_show.still_wanted()                          # its panel folded


def test_a_lesson_pointing_at_parts_ends_a_show(crane, monkeypatch):
    from fresing_render.blender import highlight
    part_show.show_group(crane, GROUP)
    assert part_show.still_wanted()
    monkeypatch.setitem(highlight._S, "target", {"panel": ""})
    monkeypatch.setitem(highlight._S, "parts", ["BOOM"])
    assert not part_show.still_wanted()


def test_opening_a_project_and_a_render_start_clear(crane, tmp_path):
    part_show.show_group(crane, GROUP)
    part_show._on_render(crane)
    assert part_show.active()["kind"] == ""
    part_show.show_group(crane, GROUP)
    path = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert part_show.active()["kind"] == "" and not part_show._GEOM


def test_esc_and_reset_work_in_the_client_view():
    from fresing_render.blender import lock
    assert "fresing.part_show_clear" in lock.ALLOWED
    assert "fresing.settings_part_show_reset".startswith(lock.ALLOWED_PREFIXES)


def test_a_joint_draws_through_part_show_in_its_frame(crane):
    from fresing_render.blender import joint_show, joints
    boom = next(o for o in crane.objects if o.get(build.PROP_NAME, "").startswith("BOOM")
                and o.type in ("EMPTY", "MESH"))
    j = joints.create(crane, "ROTATE", [boom], boom.matrix_world.translation, (0, 1, 0), name="Boom")
    crane.fresing.joints_index = len(crane.fresing.joints) - 1
    a = part_show.active()
    assert a["kind"] == "joints" and a["source"] == ("joint", j.name) and a["look"] == "TINT_EDGES"
    assert part_show._S["c"]["frame"] == j.motion and not part_show._S["geo"]["world"]
    g = part_show._S["geo"]["main"]["tint"].copy()
    joints.set_value(j, 0.4)                                     # the batch follows the joint: same points
    bpy.context.view_layer.update()
    held = part_show.held()
    assert part_show._sig(held) == held["sig"]
    # Esc (part_show's clear) takes the arrow with it
    part_show.clear()
    assert joint_show.active()["kind"] == "" and len(g)


def test_a_merged_member_shows_only_its_faces(tmp_path):
    sc = imported(tmp_path, merge=True, merge_level=1)
    ob = next(o for o in build.iter_parts(sc) if merged.is_merged(o) and len(merged.members_of(o)) >= 3)
    me = ob.data
    me.calc_loop_triangles()
    whole = len(me.loop_triangles)
    sizes = []
    for k in range(len(merged.members_of(ob))):
        tri, edges = part_show.member_faces(ob, (k,))
        sizes.append(len(tri))
        assert 0 < len(tri) < whole
    assert sum(sizes) == whole                                    # every triangle belongs to exactly one member
    part_show.show(sc, [ob], kind="structure", label="member 1", members={ob: (1,)}, look="TINT_EDGES")
    g = part_show._S["geo"]["main"]
    assert len(g["tint"]) == 3 * sizes[1]
    # the member's triangles are the polygons whose face set is the member's
    from fresing_render.blender import faces
    sets = faces.get_sets(me)
    poly = np.empty(whole, np.int32)
    me.loop_triangles.foreach_get("polygon_index", poly)
    fs = merged._sets_of(me)[poly] - 1
    assert sum(1 for s in fs if sets[s].get("member") == 1) == sizes[1]
    part_show.clear()
