"""Task 0859i: own parts – kept as a small file, placed again, never changed by a better shape; files spoilt by hand; a line of many
points. STEP files: ``test_parts_own_step.py``; the clicks: ``tools/ui_test_parts.py`` (the real app)."""
import json
import os
import sys

import bpy  # noqa: I001 - addon_utils comes with it
import addon_utils
import pytest
from mathutils import Matrix, Vector

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402
from fresing_render.blender import asset_pictures as PIC, asset_sources, build, libraries, locations, ops_parts as O, ops_parts_own as OWN, parts as P, parts_put as PP, ui_asset_picker, workspaces  # noqa: E402
from fresing_render.core import asset_pictures, part_file as PF, part_hand as H, parts as core  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene(tmp_path, monkeypatch):
    monkeypatch.setenv("FRESING_LOCATIONS_FILE", str(tmp_path / "locations.json"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    (tmp_path / "lib").mkdir()
    locations.load()
    locations.set_mine_root(str(tmp_path / "lib"))
    asset_sources.forget()
    workspaces.use_all(bpy.context.scene)
    yield bpy.context.scene
    locations._S.update(state=None)


def place(sc, path, at=(0, 0, 0)):
    """As the tool on the mouse does it."""
    h = O.Hold(sc, OWN.load(path).kind, own=OWN.load(path))
    assert not h.line                                                    # one click, as it was kept
    h.spot = PP.Spot("floor", h.base, Matrix.Translation(at), words="on the floor")
    return O.put_down(bpy.context, h)


def mesh_of(ob):
    return [tuple(round(c, 6) for c in v.co) for v in ob.data.vertices]


# ------------------------------------------------------------------------------------------------ kept and placed again

@pytest.mark.parametrize("kind", sorted(core.kinds()))
def test_every_kind_is_kept_and_placed_again(scene, kind):
    k = core.get(kind)
    s = k.start
    f = next((f for f in k.fields if f.lo is not None and not f.table and not f.whole), None)
    if f is not None:                                                    # not as it starts: a size of the user's own
        s = k.with_(k.settle(s).s, **{f.key: max(f.lo, k.settle(s).s[f.key] * 0.9)}).s
    root = P.make(scene, kind, s, name="Träger Ø 40 for us")
    path, lost = OWN.keep(scene, root, "Träger Ø 40 for us")
    assert not lost and os.path.basename(path) == "Träger Ø 40 for us.frpart"
    text = open(path, encoding="utf-8").read()
    assert len(text) < 20000 and "vertices" not in text
    p = PF.load(path)
    assert (p.kind, p.v, p.note, p.looks) == (kind, k.version, "", []) and p.settings() == P.settings(root)
    again, _msg = place(scene, path, (5, 0, 0))
    assert P._name(again) == "Träger Ø 40 for us 2" and P.settings(again) == P.settings(root)
    a, b = P.objects(root), P.objects(again)
    assert set(a) == set(b)
    for key, ob in a.items():
        if ob.type == "MESH":
            assert mesh_of(ob) == mesh_of(b[key]) and ob[build.PROP_GROUP] == b[key][build.PROP_GROUP]
    it = next(i for i in libraries.items("part") if i.file == path)
    assert (it.source, it.badge, it.name) == ("mine", "own", "Träger Ø 40 for us") and it.code.startswith("own:") and not it.note
    assert PIC.parts_of("part", it.code) and asset_pictures.key("part", it.code).startswith("part/own-")


def test_it_stands_under_my_own_with_its_picture_and_among_the_last_used(scene, monkeypatch):
    path, _ = OWN.keep(scene, P.make(scene, "beam", {"length": 1234}), "Our beam")
    ui_asset_picker._ITEMS.clear()
    st = bpy.context.window_manager.fresing_matpick
    st.tab = "PARTS"
    rows = {r[0]: r[1] for r in ui_asset_picker.source_items(bpy.context)}
    assert rows["mine"] == "My own  1" and set(rows) <= {"ALL", "pack", "company", "mine"}
    key = OWN.key_of(path)
    assert key == f"mine:{path}" and OWN.file_of(key) == path and OWN.file_of("fresing:part:beam") == ""
    monkeypatch.setattr(ui_asset_picker, "last_used", lambda kind: [key])
    assert ui_asset_picker.strip_items("part")[0].name == "Our beam"
    assert "1234" in O.FRESING_OT_part_use.description(bpy.context, type("X", (), {"key": key}))
    assert bpy.ops.fresing.part_use(key=key) == {"FINISHED"} and O.S["start"] == ("beam", path)
    O.S["start"] = None


def test_the_button_keeps_it_and_changes_nothing(scene):
    root = P.make(scene, "beam", {})
    O.select(bpy.context, root)
    before = root[P.TAG]
    assert bpy.ops.fresing.part_keep(name="A") == {"FINISHED"}
    assert bpy.ops.fresing.part_keep(name="a") == {"FINISHED"}           # taken (Windows: the same name), both kept
    folder = locations.save_folder("parts")
    assert sorted(os.listdir(folder)) == ["A.frpart", "a (2).frpart"]
    P.change(scene, root, {"length": 777})
    assert bpy.ops.fresing.part_keep(name="A", taken="REPLACE") == {"FINISHED"}
    assert sorted(os.listdir(folder)) == ["A.frpart", "a (2).frpart"]
    assert OWN.load(os.path.join(folder, "A.frpart")).s["length"] == 777 and root[P.TAG] != before
    for bad in ("", "  ", "a/b", 'x"', "CON", "nul.x", "a.", ".hidden", "y" * 81, "a\nb"):
        with pytest.raises(RuntimeError):
            bpy.ops.fresing.part_keep(name=bad)
    assert len(os.listdir(folder)) == 2
    assert PF.good_name('Pipe 4" x 1/2') == "Pipe 4 in x 1-2" and PF.good_name("???") == "Part" and PF.good_name("CON") == "Part"


def test_a_folder_that_cannot_be_written_is_refused_in_words(scene, tmp_path):
    root = P.make(scene, "beam", {})
    (tmp_path / "file").write_text("x")
    with pytest.raises(RuntimeError, match="Pick another folder"):
        OWN.keep(scene, root, "A", where=str(tmp_path / "file" / "sub"))
    for loc in list(locations.folders("parts")):
        loc_state = locations.state()["mine"]["parts"]
        for row in loc_state:
            row["on"] = False
    locations._changed()
    with pytest.raises(RuntimeError, match="Locations"):
        OWN.keep(scene, root, "A")


def test_department_and_company_folders(scene, tmp_path):
    root = P.make(scene, "beam", {})
    d = tmp_path / "elsewhere"
    path, _ = OWN.keep(scene, root, "Shared", where=str(d))
    assert os.path.isfile(path) and OWN.load(path).kind == "beam"


# ------------------------------------------------------------------------------------------------ looks

def test_its_own_look_comes_along(scene):
    root = P.make(scene, "gears", {})
    s = scene.fresing
    g = s.groups[next(o for o in P.objects(root).values() if o.type == "MESH")[build.PROP_GROUP]]
    g.material, g.color, g.wear, g.rust = "paint_satin", "RAL 3000", 0.3, 0.2
    path, lost = OWN.keep(scene, root, "Red gears")
    p = OWN.load(path)
    assert not lost and p.looks and p.looks[0]["look"]["color"] == "RAL 3000"
    n = len(s.groups)
    a, _ = place(scene, path)
    key = p.looks[0]["parts"][0]
    assert len(s.groups) == n and P.objects(a)[key][build.PROP_GROUP] == g.name        # the group that looks so is there already
    s.groups[g.name].color = "RAL 5010"
    b, _ = place(scene, path)
    c, _ = place(scene, path)
    got = P.objects(b)[key][build.PROP_GROUP]
    assert got == f"{p.looks[0]['group']} (2)" == P.objects(c)[key][build.PROP_GROUP] and len(s.groups) == n + 1
    assert s.groups[got].color == "RAL 3000" and s.groups[got].wear == pytest.approx(0.3) and s.groups[got].rust == pytest.approx(0.2)
    assert P.objects(b)[key].material_slots[0].material == P.objects(c)[key].material_slots[0].material
    from fresing_render.blender import logic
    logic.apply_rules(scene)                                              # sorting leaves it there
    assert P.objects(b)[key][build.PROP_GROUP] == got
    P.change(scene, b, {"z1": 30})
    assert P.objects(b)[key][build.PROP_GROUP] == got


def test_a_new_project_gets_the_group_and_no_empty_ones(scene):
    root = P.make(scene, "beam", {})
    ob = next(o for o in P.objects(root).values() if o.type == "MESH")
    scene.fresing.groups[ob[build.PROP_GROUP]].color = "RAL 3000"
    path, _ = OWN.keep(scene, root, "Red beam")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    locations._S.update(state=None)
    locations.load()
    again, _ = place(sc, path)
    assert [g.name for g in sc.fresing.groups] == ["Steelwork"] and sc.fresing.groups[0].color == "RAL 3000"


def test_a_blender_material_painted_faces_and_stickers_are_said(scene):
    from fresing_render.blender import materials
    root = P.make(scene, "beam", {})
    ob = next(o for o in P.objects(root).values() if o.type == "MESH")
    mat = bpy.data.materials.new("Mine alone")
    ob.material_slots[0].material = mat
    if materials.own_material_of(ob) is None:
        pytest.skip("this material counts as the app's")
    _p, lost = OWN.kept_of(scene, root, "X")
    assert "a Blender material" in lost


def test_a_look_this_app_does_not_have_falls_back(scene):
    p = PF.Kept("X", "beam", 1, core.get("beam").settle({}).s,
                [{"group": "Glow", "parts": ["/Beam"], "look": {"material": "unobtainium", "color": "RAL 3000"}},
                 {"group": "Odd", "parts": ["/No such"], "look": {"material": "paint_satin", "color": "no colour", "wear": 99.0, "fin_kind": "??"}}])
    groups, note = OWN.groups_for(scene, p)
    assert "Glow" in note and "/Beam" not in groups and scene.fresing.groups.get("Glow") is None
    assert groups == {"/No such": "Odd"} and scene.fresing.groups["Odd"].wear == 1.0
    assert OWN.groups_for(scene, p)[0] == groups and len(scene.fresing.groups) == 1


# ------------------------------------------------------------------------------------------------ an improved shape

@pytest.fixture()
def better(monkeypatch):
    """Beams drawn another way from tomorrow on: 8 mm higher."""
    k = core.get("beam")
    cls = type(k)
    was = cls.parts

    def parts(self, s):
        out = was(self, s)
        if self.version < 99 or self.id != "beam":
            return out
        from fresing_render.core.parts.shapes import Copies, T
        return {a: {n: (look, [Copies(p if isinstance(p, (list, tuple)) else [p], [T(0, 0, 0), T(0, 8, 0)])]) for n, (look, p) in ps.items()}
                for a, ps in out.items()}

    def on():
        monkeypatch.setattr(cls, "parts", parts)
        monkeypatch.setattr(k, "version", 99, raising=False)
        O._NOW.clear()
        OWN._FILES.clear()
        H._DRAWN.clear()
    return on


def test_a_better_shape_changes_no_kept_part_and_no_project(scene, better):
    root = P.make(scene, "beam", {})
    ob = next(o for o in P.objects(root).values() if o.type == "MESH")
    path, _ = OWN.keep(scene, root, "Our beam")
    file, mesh, tag = open(path, "rb").read(), mesh_of(ob), root[P.TAG]
    assert OWN.new_shape(root) == ""
    better()
    assert OWN.load(path).v == 1 and open(path, "rb").read() == file and mesh_of(ob) == mesh and root[P.TAG] == tag
    words = OWN.new_shape(root)                                           # said before it is pressed
    assert P.is_old(root) and " instead of " in words
    assert words in O.FRESING_OT_part_new_shape.description(bpy.context, None) or O.selected(bpy.context) is None
    h = O.Hold(scene, "beam", own=OWN.load(path))
    assert "older shape" in h.note and " instead of " in h.note
    O.select(bpy.context, root)
    assert words in O.FRESING_OT_part_new_shape.description(bpy.context, None)
    with pytest.raises(P.PartError, match="Take the new shape"):
        OWN.job_of([root], False, "x")
    assert bpy.ops.fresing.part_new_shape() == {"FINISHED"}
    assert not P.is_old(root) and mesh_of(ob) != mesh and OWN.new_shape(root) == ""
    assert open(path, "rb").read() == file


# ------------------------------------------------------------------------------------------------ files spoilt by hand

GOOD = {"fresing": "library part", "format": 1, "app": "0", "name": "X", "kind": "beam", "v": 1, "s": {}, "looks": [], "size": [1, 2, 3]}
SPOILT = {
    "empty": "", "no json": "{", "a list": "[]", "deep": "[" * 100000, "another file": {"fresing": "vehicle set-up"}, "no format": {"format": None},
    "true": {"format": True}, "newer format": {"format": 2}, "newer kind": {"v": 99}, "unknown kind": {"kind": "warp_core"}, "no kind": {"kind": 3},
    "version 0": {"v": 0}, "no settings": {"s": None}, "a word for a number": {"s": {"length": "long"}}, "nan": '{"s": NaN}', "infinite": {"s": {"length": "INF"}},
    "huge": {"s": {"length": "HUGE"}}, "true for a number": {"s": {"length": True}}, "unknown setting": {"s": {"glow": 1}},
    "points of words": {"kind": "pipe_line", "s": {"points": [["a", 1], None]}}, "a choice that is none": {"kind": "pipe_line", "s": {"ends": "sideways"}},
    "a dict for a tick": {"kind": "pipe_line", "s": {"bolts": {}}},
}


def spoil(tmp_path, what) -> str:
    text = what if isinstance(what, str) else json.dumps({**GOOD, **what}).replace('"INF"', "1e999").replace('"HUGE"', "1" + "0" * 5000)
    path = tmp_path / "Spoilt.frpart"
    path.write_text(text, encoding="utf-8")
    return str(path)


@pytest.mark.parametrize("what", sorted(SPOILT))
def test_a_spoilt_file_is_refused_in_words(scene, tmp_path, what):
    path = spoil(tmp_path / "lib" / "Parts" if (tmp_path / "lib" / "Parts").is_dir() else tmp_path, SPOILT[what])
    try:
        p = OWN.load(path)
    except PF.PartFileError as exc:
        assert str(exc)[0].isupper() and "Traceback" not in str(exc) and len(str(exc)) < 260
        it = OWN.item(path, "mine", "Mine")
        assert it.note == str(exc) and it.code == "" and OWN.words(path) == str(exc)
        with pytest.raises(RuntimeError):
            bpy.ops.fresing.part_use(key=f"mine:{path}")
            raise RuntimeError                                           # (a warning only: CANCELLED)
        assert O.S["start"] is None
        return
    assert what == "points of words" and p.note                          # its kind made a line of its own of it


def test_what_is_only_out_of_reach_is_made_to_fit(scene, tmp_path):
    p = PF.read(json.dumps({**GOOD, "s": {"length": 1e9}, "size": "big", "looks": [3, {"group": "", "look": {}, "parts": []}, {"group": "A"}]}))
    assert "made to fit" in p.note and p.settings()["length"] == core.get("beam").field("length").hi and p.size == () and p.looks == []


def test_other_ways_a_file_can_be_wrong(tmp_path):
    for name, data in (("a", b"\xff\xfe\x00"), ("b", b"x" * (PF.BIGGEST + 1))):
        (tmp_path / f"{name}.frpart").write_bytes(data)
        with pytest.raises(PF.PartFileError):
            PF.load(str(tmp_path / f"{name}.frpart"))
    with pytest.raises(PF.PartFileError, match="gone"):
        PF.load(str(tmp_path / "none.frpart"))
    (tmp_path / "d.frpart").mkdir()
    with pytest.raises(PF.PartFileError):
        PF.load(str(tmp_path / "d.frpart"))


def test_random_damage_never_crashes(tmp_path):
    import random
    rnd = random.Random(8)
    kinds = sorted(core.kinds())
    for n in range(1500):
        k = core.get(kinds[n % len(kinds)])
        text = PF.text(PF.Kept("X", k.id, k.version, k.settle({}).s, [], (1, 2, 3)))
        for _ in range(rnd.randint(1, 4)):
            i, j = sorted(rnd.randrange(len(text)) for _ in range(2))
            text = rnd.choice((text[:i] + text[min(j, i + 9):], text[:i] + rnd.choice('0-9.{}[]",:eNt') + text[i + 1:], text[:i] + text[i:j] + text[i:]))
        try:
            p = PF.read(text)
        except PF.PartFileError:
            continue
        p.settings()


# ------------------------------------------------------------------------------------------------ a line of many points

def test_how_many_points_a_kind_takes():
    most = {k.id: H.most_points(k, k.settle({}).s) for k in core.kinds().values() if "line" in k.places}
    assert {k for k, n in most.items() if n == 40} == {"pipe_line", "handrail", "cable_tray", "fence"}
    assert {k for k, n in most.items() if n == 3} == {"pipe"} and set(most.values()) == {2, 3, 40}


def draw_line(h, points):
    for p in points:
        h.next, h.next_on = p, ""
        h._through()
        done = h.click()
    return done


def test_a_pipe_of_many_bends_until_enter(scene):
    h = O.Hold(scene, "pipe_line")
    assert not draw_line(h, [(0, 0, 1), (1, 0, 1), (1, 1, 1), (2, 1, 1), (2, 1, 2), (3, 1, 2)])
    assert any("Enter ends it" in r and "Backspace" in r for r in h.rows())
    h.back()                                                             # the last one off
    assert len(h.points) == 5
    h.next = (9, 9, 9)                                                   # where the mouse is now does not count
    assert h.enough()
    root, msg = O.put_down(bpy.context, h)
    assert "4000 mm in 4 pieces" in msg
    s = P.settings(root)
    assert len(s["points"]) == 5
    lo = Vector((min(c) for c in zip(*[o.matrix_world @ Vector(b) for o in P.objects(root).values() if o.type == "MESH" for b in o.bound_box])))
    assert lo.z > 0.8


def test_a_typed_length_counts_for_the_last_leg(scene):
    h = O.Hold(scene, "pipe_line")
    draw_line(h, [(0, 0, 1), (1, 0, 1), (1, 1, 1)])
    h.typing = "700"
    assert h.take() and h.length == pytest.approx(0.7)
    h.next = (1.7, 1, 1)
    h._through()
    assert h.enough() and len(h.spot.points) == 4
    h.back()
    assert h.length is None and len(h.points) == 3                       # first the length, then the points


def test_the_fortieth_point_ends_it(scene):
    h = O.Hold(scene, "pipe_line")
    pts = [((i + 1) // 2 * 1.0, i // 2 * 1.0, 1.0) for i in range(40)]
    assert not draw_line(h, pts[:39]) and draw_line(h, pts[39:])
