"""Task 0658: right-click "Find in" – every list a part is in, one click to its row.

The pure part (``core/find_in.py``: order, lines, the 12-line cap, the filter) and, with Blender as a module, the
places of a part on the test crane and on the tour's models (every row of every list is found again from one of its
parts), the jumps (the row picked through its own index, the panel opened, the parts shown), the workspace / Client
view rules and the speed guard (no pass over every part per right-click). The sub-menu in a window, the mouse:
``tools/ui_test_find_in.py``."""

import os

import pytest

from fresing_render.core import find_in as F

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


# ---------------------------------------------------------------------------
# core – no Blender
# ---------------------------------------------------------------------------

def P(section, key="groups", label="x", path=None, **kw):
    return F.Place(section, key, path if path is not None else ((key, 0),), label, **kw)


def test_sections_in_order_each_in_the_order_found_and_a_row_once():
    places = [P("lists", "welds", "W1"), P("joints", "joints", "Slew", how=F.CARRIES),
              P("group", "groups", "Red"), P("structure", "tree", "A › B", path=()),
              P("joints", "joints", "Boom", how=F.MOVES), P("lists", "welds", "W1"),
              P("faces", "groups", "Blue", faces=4, sets=(2,))]
    out = F.ordered(places)
    assert [p.section for p in out] == ["structure", "group", "faces", "joints", "joints", "lists"]
    assert [p.label for p in out if p.section == "joints"] == ["Slew", "Boom"]     # as found
    assert [t for t, _ in F.sections(places)] == ["Structure", "Paint group", "Painted faces", "Joints", "Other lists"]
    assert F.sections([P("lists", "welds")]) == [("Other lists", [P("lists", "welds")])]   # empty sections left out


def test_the_lines():
    assert P("faces", label="RAL 3000 Red", faces=4).text == "4 faces · RAL 3000 Red"
    assert P("faces", label="Red", faces=1).text == "1 face · Red"
    assert P("joints", "joints", "Boom luff", how=F.MOVES).text == "Boom luff – moves it"
    assert P("joints", "joints", "Slew", how=F.CARRIES).text == "Slew – carries it"
    assert P("lists", "welds", "W12").text == "Welds · W12"
    assert P("lists", "visibility", "Deck only").text == "Visibility sets · Deck only"
    assert P("group", "groups", "Steel").text == "Steel"
    assert F.chain_text(["Ship", "Deck frame", "Boom", "Plate 12"]) == "… › Deck frame › Boom › Plate 12"
    assert F.chain_text(["Boom", "Plate 12"]) == "Boom › Plate 12"
    assert F.status_line("Boom luff", "4 Motion > Joints") == "Boom luff: picked in 4 Motion › Joints"


def test_at_most_twelve_lines_then_all_n_places():
    few = [P("lists", "welds", f"W{i}") for i in range(12)]
    assert F.cap(few) == (few, 0)
    many = few + [P("lists", "welds", "W12")]
    shown, more = F.cap(many)
    assert len(shown) == 11 and more == 13 and F.more_text(more) == "All 13 places…"
    assert F.cap([]) == ([], 0) and F.EMPTY == "Not in any list"


def test_paths_and_the_filter():
    path = (("cables", 2), ("contacts", 1))
    assert F.path_text(F.path_str(path)) == path
    for odd in ((("person:Fitter A/B", 0), ("actions", 3)), (("person:a:1 › b\"c", 0), ("actions", 0))):
        assert F.path_text(F.path_str(odd)) == odd                      # any sign in a name (task 0658's tester)
    for bad in ('[["cables", "x"]]', "cables:2", '[["a"]]', '{"a": 1}', "[1, 2]"):
        assert F.path_text(bad) == (), bad
    assert F.path_text("") == ()
    w = P("lists", "welds", "W12")
    assert F.matches(w, "weld") and F.matches(w, "W1 welds") and F.matches(w, "") and not F.matches(w, "cable")
    assert F.matches(P("joints", "joints", "Boom", how=F.MOVES), "joints boom")     # its section / list count too


def test_every_list_of_the_table_is_named_and_its_panel_exists():
    from fresing_render.core import places
    for key, info in F.LISTS.items():
        if info.panel:
            assert places.where(info.panel), key            # raises for a panel places.py does not know
        if info.parent:
            assert info.parent in F.LISTS, key


# ---------------------------------------------------------------------------
# Blender as a module
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (build, context_menu, faces, find_in, joint_show, panels, part_rows,  # noqa: E402
                                    part_show, prefs, tour, workspaces)
from fresing_render.blender import ops_import  # noqa: E402


def ensure_prefs():
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    return prefs.get()


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    d = tmp_path_factory.mktemp("find in")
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


def test_the_table_keys_are_the_part_rows_lists():
    assert {r.key for r in part_rows.ROWS} <= set(F.LISTS)
    assert set(F.LISTS) - {r.key for r in part_rows.ROWS} == {"tree", "joints", "mechanisms", "animations"}
    for r in part_rows.ROWS:                                  # a sub-list's parent holds its owner class
        parent = F.LISTS[r.key].parent
        if parent and parent != "animations":
            assert part_rows.BY_KEY[parent].coll, r.key


@pytest.fixture(scope="module")
def crane(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    ensure_prefs()
    part_show.reset_looks()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("out"))
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    workspaces.switch(sc, "All functions")
    tour._boom_joint(sc)                                       # "Boom" moves BOOM.ASM
    bpy.context.view_layer.update()
    yield sc
    part_show.clear()
    try:
        workspaces.switch(sc, "All functions")
    except ReferenceError:                                     # a later test opened another project
        pass


def ob_named(scene, name):
    return next(o for o in scene.objects if o.get(build.PROP_NAME) == name and o.type == "MESH")


def right_click(scene, ob, face=0):
    context_menu.OPENED[0] += 1                                # (as fresing.view_menu does)
    context_menu.pick(bpy.context, (ob, face, ob.matrix_world.translation, (0, 0, 1)))
    return find_in.current(bpy.context)


def test_a_part_on_a_joint_in_a_group_with_a_label(crane):
    from fresing_render.blender import callouts
    boom = ob_named(crane, "BOOM")
    callouts.add(crane, boom, boom.matrix_world.translation, "Boom tip")
    vs = crane.fresing.visibility_sets.add()
    vs.name = "No boom"
    vs.hidden.add().uid = boom.get(build.PROP_UID, boom.name)
    try:
        got = right_click(crane, boom)
        texts = [p.text for p in got]
        assert got[0].section == "structure" and texts[0].endswith("BOOM.ASM")            # the picked sub-assembly
        assert got[1].section == "structure" and texts[1].endswith("BOOM.ASM › BOOM")    # and the part itself
        assert boom.get(build.PROP_GROUP) in texts                                         # Paint group
        assert "Boom – moves it" in texts
        assert "Labels · Boom tip" in texts and "Visibility sets · No boom" in texts
        assert any(t.startswith("Sorting rules · Rule ") for t in texts)
        # the sub-menu draws them – Show in 2 Structure is its first line
        lay = Layout()
        find_in.draw_places(lay, got, F.LIMIT)
        assert lay.items[0] == ("label", "Structure") and lay.items[1][0] == "fresing.ctx_tree"
        # the pedestal: no joint moves it
        assert not any(p.section == "joints" for p in right_click(crane, ob_named(crane, "PEDESTAL")))
    finally:
        crane.fresing.callouts.remove(len(crane.fresing.callouts) - 1)
        crane.fresing.visibility_sets.remove(len(crane.fresing.visibility_sets) - 1)


class Layout:
    """A stand-in for a menu's layout: what is drawn, in order."""

    def __init__(self):
        self.items = []
        self.active = True
        self.operator_context = ""

    def row(self, **_kw):
        return self

    def column(self, **_kw):
        return self

    def label(self, text="", icon="NONE"):
        self.items.append(("label", text))

    def separator(self, **_kw):
        pass

    def operator(self, idname, text="", icon="NONE"):
        self.items.append((idname, text))
        return type("Props", (), {})()

    def menu(self, idname, text="", icon="NONE"):
        self.items.append(("menu", text))

    def prop(self, *_a, **_kw):
        pass


def test_a_joint_riding_on_another_carries_the_part(crane):
    from mathutils import Vector

    from fresing_render.blender import joints
    trolley = ob_named(crane, "BOOM.LUFF.PIN")                 # inside BOOM.ASM: its joint rides on "Boom"
    j = joints.create(crane, "ROTATE", [trolley], trolley.matrix_world.translation, Vector((1, 0, 0)),
                      name="Trolley run")
    try:
        got = right_click(crane, trolley)
        joint_lines = [p.text for p in got if p.section == "joints"]
        assert sorted(joint_lines) == ["Boom – carries it", "Trolley run – moves it"], joint_lines
        # the jump: picked through the joints' own index, its parts and arrow shown
        p = next(p for p in got if p.text == "Trolley run – moves it")
        ok, text = find_in.go(bpy.context, p.path)
        s = crane.fresing
        assert ok and s.joints[s.joints_index].name == "Trolley run", text
        assert text == "Trolley run: picked in 4 Motion › Joints"
        assert joint_show.active()["name"] == "Trolley run" and trolley.name in (joint_show.active()["main"] + joint_show.active()["riders"])
        assert panels.is_open("FRESING_PT_joints") and panels.is_open("FRESING_PT_motion")
    finally:
        joint_show.clear()
        if crane.fresing.joints.get("Trolley run") is not None:
            joints.remove(crane, crane.fresing.joints["Trolley run"])


def test_no_pass_over_every_part_per_right_click_and_kept_while_the_menu_redraws(crane):
    boom = ob_named(crane, "BOOM")
    part_rows.drop()
    scans, passes = part_rows.GROUP_SCANS[0], part_rows.PLACE_PASSES[0]
    right_click(crane, boom)
    for _ in range(5):                                          # Blender draws a menu many times
        find_in.current(bpy.context)
    assert part_rows.PLACE_PASSES[0] == passes + 1
    right_click(crane, boom)                                    # a second right-click: worked out again (fresh)
    assert part_rows.PLACE_PASSES[0] == passes + 2
    assert part_rows.GROUP_SCANS[0] == scans                    # the group index is never made for it


def test_a_renamed_group_and_a_removed_label_give_no_stale_lines(crane):
    from fresing_render.blender import callouts
    boom = ob_named(crane, "BOOM")
    callouts.add(crane, boom, boom.matrix_world.translation, "Old words")
    assert "Labels · Old words" in [p.text for p in right_click(crane, boom)]
    crane.fresing.callouts.remove(len(crane.fresing.callouts) - 1)
    assert not any(p.key == "callouts" for p in right_click(crane, boom))
    g = crane.fresing.groups[crane.fresing.groups_index]
    old = boom.get(build.PROP_GROUP)
    gi = next(i for i, x in enumerate(crane.fresing.groups) if x.name == old)
    crane.fresing.groups[gi].name = old + " renamed"              # the rename updates the parts (props' update)
    try:
        texts = [p.text for p in right_click(crane, boom)]
        assert old + " renamed" in texts and old not in texts
    finally:
        crane.fresing.groups[gi].name = old
    assert g is not None


def test_a_hidden_panel_is_greyed_and_the_client_view_keeps_only_its_lists(crane):
    boom = ob_named(crane, "BOOM")
    workspaces.switch(crane, "Sales")
    try:
        got = right_click(crane, boom)
        hidden = {p.key: p for p in got if p.hidden}
        assert "tree" in hidden and "rules" in hidden                  # Sales hides 2 Structure and Sorting rules
        assert not any(p.hidden for p in got if p.key in ("groups", "joints"))     # … not 3 Looks or Joints
        ok, text = find_in.go(bpy.context, hidden["rules"].path)
        assert not ok and text == "In 3 Looks > Sorting rules – not in this workspace"
        lay = Layout()
        find_in.draw_places(lay, got, F.LIMIT)
        assert ("fresing.find_in_go", hidden["tree"].text) in lay.items    # greyed, still there – and a click on it
        ok, text = find_in.go(bpy.context, (("tree", 0),), part=boom.name)  # is refused (found by the tester)
        assert not ok and text.endswith("2 Structure – not in this workspace"), text
    finally:
        workspaces.switch(crane, "All functions")
    workspaces.switch(crane, "Client view")
    try:
        got = right_click(crane, boom)
        assert not any(p.hidden for p in got)                         # nothing greyed: what it hides is left out
        assert all(not find_in._hidden(crane, p.key) for p in got)
        assert got == []                                              # it shows none of the lists today
        lay = Layout()
        context_menu._draw(type("Menu", (), {"layout": lay})(), bpy.context)
        assert ("menu", "Find in") not in lay.items                   # so the right-click menu has no Find in there
        from fresing_render.blender import lock
        assert "fresing.find_in_go" in lock.ALLOWED and "fresing.find_in_all" in lock.ALLOWED
    finally:
        workspaces.switch(crane, "All functions")


def test_a_line_whose_row_went_is_refused_never_another_row(crane):
    """Found by task 0658's independent tester: a row removed after the right-click must not let the kept line pick the
    row that moved into its place (and say it picked the old one)."""
    from fresing_render.blender import callouts
    s = crane.fresing
    boom, ped = ob_named(crane, "BOOM"), ob_named(crane, "PEDESTAL")
    n0 = len(s.callouts)
    callouts.add(crane, ped, ped.matrix_world.translation, "P first")
    callouts.add(crane, boom, boom.matrix_world.translation, "Boom label")
    callouts.add(crane, ped, ped.matrix_world.translation, "P third")
    try:
        got = right_click(crane, boom)
        p = next(p for p in got if p.key == "callouts")
        was = s.callouts_index
        s.callouts.remove(n0)                                  # "P first" goes: row 1 is now "P third"
        ok, text = find_in.go(bpy.context, p.path, p.sets, p.part)
        assert not ok and "right-click the part again" in text, text
        assert s.callouts_index == was
        s.callouts[n0].text = "Boom label, renamed"           # a renamed row: the window draws the new words
        win = type("Op", (), {"part": boom.name, "filter": "", "layout": Layout()})()
        find_in.FRESING_OT_find_in_all.draw(win, bpy.context)
        assert any(text.endswith("Boom label, renamed") for _k, text in win.layout.items), win.layout.items
    finally:
        while len(s.callouts) > n0:
            s.callouts.remove(len(s.callouts) - 1)


@pytest.mark.parametrize("name", ["Fitter", "Fitter A/B"])
def test_a_persons_action_keeps_the_person_locked_and_any_name_works(crane, name):
    from fresing_render.blender import surroundings
    boom = ob_named(crane, "BOOM")
    person = surroundings.add_prop(crane, "PERSON")
    person.name = name
    person.hide_select = True
    person.fresing_person.actions.add().target_object = boom
    try:
        p = next(p for p in right_click(crane, boom) if p.key == "actions")
        r = bpy.ops.fresing.find_in_go(path=F.path_str(p.path), part=p.part, label=p.text)
        assert r == {"FINISHED"}                               # "/" in the name: the path comes back whole
        assert person.hide_select is True                      # its lock is the user's: never touched
        assert bpy.context.view_layer.objects.active == person     # (its actions list is the active person's)
    finally:
        bpy.data.objects.remove(person)


def test_every_line_has_a_tooltip():
    for cls in find_in.CLASSES:
        assert len(" ".join((cls.__doc__ or "").split())) > 40, cls.__name__


def test_past_twelve_lines_the_last_one_opens_all_places(crane):
    boom = ob_named(crane, "BOOM")
    from fresing_render.blender import callouts
    n0 = len(crane.fresing.callouts)
    for i in range(14):
        callouts.add(crane, boom, boom.matrix_world.translation, f"L{i}")
    try:
        got = right_click(crane, boom)
        assert len(got) > F.LIMIT
        lay = Layout()
        lines = find_in.draw_places(lay, got, F.LIMIT)
        assert len(lines) == F.LIMIT and lines[-1] == F.more_text(len(got))
        assert lay.items[-1] == ("fresing.find_in_all", F.more_text(len(got)))
        lay = Layout()
        assert len(find_in.draw_places(lay, got)) == len(got)                # the window: all of them
        assert [p for p in got if F.matches(p, "L13")] and len([p for p in got if F.matches(p, "labels")]) == 14
    finally:
        while len(crane.fresing.callouts) > n0:
            crane.fresing.callouts.remove(len(crane.fresing.callouts) - 1)


def test_not_in_any_list():
    lay = Layout()
    assert find_in.draw_places(lay, []) == [F.EMPTY]


# ---------------------------------------------------------------------------
# the tour's models: every row of every list is found again from one of its parts, and its jump picks it
# ---------------------------------------------------------------------------

SETS = ("float", "soil", "carried", "welds", "cutaway", "cylinder", "mill", "linkage", "ring_lift", "hoses", "cables", "spool", "tracks", "atc", "coolant",
        "people",
        "vessel_work", "lifting", "sequence", "faces", "vehicles", "tracksets", "platforms", "swashplate")
_COVERED: dict = {}
# lists none of those sets holds a row of (as tests/test_part_rows.py) – and a lead motion's rows: found as the motion
NOT_ON_THE_TOUR = {"found", "visibility", "riders", "still", "trails", "nozzles", "actions", "lead_rows",
                   "drives"}             # a prop drives there (tests/test_drive_app.py: a machine)


@pytest.fixture(scope="module")
def tour_sets(tmp_path_factory):
    folder = str(tmp_path_factory.mktemp("tour") / "Find in")
    out = tour.build_all(folder, "9.9.9", only=SETS)
    assert out["errors"] == {}
    return folder


def _has(places, key, i, owner_path=None):
    for p in places:
        if (key, i) in p.path:
            return p
    return None


@pytest.mark.parametrize("sid", SETS)
def test_every_row_is_found_from_its_part_and_its_jump_picks_it(tour_sets, sid):
    bpy.ops.wm.open_mainfile(filepath=tour.set_path(tour_sets, "9.9.9", sid))
    ensure_prefs()
    sc = bpy.context.scene
    workspaces.use_all(sc)
    part_rows.drop()
    scans = part_rows.GROUP_SCANS[0]
    checked = {}
    for r, owner in part_rows.owners(sc):
        coll = getattr(owner, r.coll)
        for i in range(len(coll)):
            got = part_rows.parts_of(sc, r.key, coll[i], i)
            if not got["main"]:
                continue
            ob = got["main"][0]
            part_rows.GROUP_SCANS[0] = scans               # (parts_of above may make the group index: not ours)
            places = find_in.places(sc, ob)
            assert part_rows.GROUP_SCANS[0] == scans
            key = "lead" if r.key == "lead_rows" else r.key      # a lead motion is found by its first row
            want_i = i
            if r.key == "lead_rows":
                want_i = next(n for n, lm in enumerate(sc.fresing.lead_motions) if lm == owner)
            p = _has(places, key, want_i)
            assert p is not None, (sid, r.key, i, ob.name, [x.text for x in places])
            ok, text = find_in.go(bpy.context, p.path, p.sets, p.part)
            assert ok, (sid, r.key, text)
            k, n = p.path[-1]
            if k in part_rows.BY_KEY and k != "groups":
                last = part_rows.BY_KEY[k]
                own = sc.fresing if last.owner == "FRSceneSettings" else None
                if own is not None:
                    assert getattr(own, last.index) == n, (sid, k)
            checked[r.key] = checked.get(r.key, 0) + 1
    part_show.clear()
    joint_show.clear()
    _COVERED.update(checked)
    assert checked, sid


def test_every_list_was_found_on_a_tour_model(tour_sets):
    if len(_COVERED) < 5:
        pytest.skip("runs after the sets' tests")
    missing = {r.key for r in part_rows.ROWS} - set(_COVERED) - NOT_ON_THE_TOUR
    assert not missing, missing


def test_painted_faces_one_line_per_other_group_and_the_jump_shows_only_them(tour_sets):
    bpy.ops.wm.open_mainfile(filepath=tour.set_path(tour_sets, "9.9.9", "faces"))
    ensure_prefs()
    sc = bpy.context.scene
    workspaces.use_all(sc)
    s = sc.fresing
    done = 0
    for ob in build.iter_parts(sc):
        if not faces.has_sets(ob):
            continue
        got = find_in.places(sc, ob)
        fl = [p for p in got if p.section == "faces"]
        own = ob.get(build.PROP_GROUP)
        for p in fl:
            assert p.label != own and p.faces > 0 and p.sets and p.text.startswith(f"{p.faces} face")
            ok, text = find_in.go(bpy.context, p.path, p.sets, p.part)
            assert ok and s.groups[s.groups_index].name == p.label, text
            a = part_show.active()
            assert a["main"] == [ob.name], a
            tri, _e = part_show.member_faces(ob, tuple(-1 - k for k in p.sets))
            ob.data.calc_loop_triangles()
            assert 0 < len(tri) < len(ob.data.loop_triangles)              # only those faces
            done += 1
    part_show.clear()
    assert done, "no painted faces in another group on the faces set"


def test_painted_faces_follow_every_later_paint(tmp_path_factory):
    """Found by the tester: the jump showed the faces as they were at the first jump (kept per mesh)."""
    import numpy as np

    from fresing_render.blender import logic, ops_panels
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    ensure_prefs()
    part_show.reset_looks()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("faces out"))
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_faces_a.step"),
                                       quality="draft") == {"FINISHED"}
    workspaces.use_all(sc)
    s = sc.fresing
    cover = sorted((o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "COVER"),
                   key=lambda o: o[build.PROP_UID])[0]
    bpy.context.view_layer.objects.active = cover

    def now(sets):
        me = cover.data
        me.calc_loop_triangles()
        poly = np.empty(len(me.loop_triangles), np.int32)
        me.loop_triangles.foreach_get("polygon_index", poly)
        mi = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", mi)
        return int(np.isin(mi[poly] - 1, list(sets)).sum())

    def jump(label):
        p = next(p for p in right_click(sc, cover) if p.section == "faces" and p.label == label)
        ok, _t = find_in.go(bpy.context, p.path, p.sets, p.part)
        assert ok
        tri, _e = part_show.member_faces(cover, tuple(-1 - k for k in p.sets))
        assert len(tri) == now(p.sets) > 0, (len(tri), now(p.sets))

    for g in ("Red paint", "Blue paint"):
        logic.ensure_group(s, g)
    s.face_group = "Red paint"
    ops_panels.paint_click(bpy.context, cover, 1)
    jump("Red paint")
    ops_panels.paint_click(bpy.context, cover, 2)             # more faces in the same set
    jump("Red paint")
    s.face_group = "Blue paint"
    ops_panels.paint_click(bpy.context, cover, 5)
    jump("Blue paint")
    s.face_group = "Red paint"
    ops_panels.paint_click(bpy.context, cover, 1, remove=True)
    ops_panels.paint_click(bpy.context, cover, 2, remove=True)    # red gone: blue's set number changes
    assert not [p for p in right_click(sc, cover) if p.label == "Red paint" and p.section == "faces"]
    jump("Blue paint")
    part_show.clear()
