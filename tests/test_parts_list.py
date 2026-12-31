"""Task 0568: Make > Parts list (CSV) – counting, masses, the Excel format, and the export on the test crane."""

from __future__ import annotations

import csv
import datetime as dt
import io
import os

import pytest

from fresing_render.core import csv_out, units
from fresing_render.core import parts_list as PL

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
WHEN = dt.datetime(2026, 12, 7, 20, 15)


def _parse(text: str, sep: str):
    return list(csv.reader(io.StringIO(text.replace("\r\n", "\n")), delimiter=sep))


# ---------------------------------------------------------------------------
# counting
# ---------------------------------------------------------------------------

def test_the_same_file_and_name_is_one_row_with_its_count():
    parts = [PL.Part("Bolt M12x40", "crane.step", "Bolts", "Zinc plated", 0.05, PL.ESTIMATE) for _ in range(40)]
    parts += [PL.Part("Boom", "crane.step", "Frame", "Paint, satin", 120.0, PL.ESTIMATE)]
    rs = PL.rows(parts)
    assert [(r.name, r.count) for r in rs] == [("Bolt M12x40", 40), ("Boom", 1)]
    assert rs[0].mass_each == pytest.approx(0.05) and rs[0].mass_total == pytest.approx(2.0)


def test_same_name_in_another_file_is_another_row_and_never_by_shape_alone():
    parts = [PL.Part("Plate", "a.step"), PL.Part("Plate", "b.step"), PL.Part("Plate ", "a.step"),
             PL.Part("Cover", "a.step")]
    rs = PL.rows(parts)
    assert [(r.name, r.file, r.count) for r in rs] == [("Cover", "a.step", 1), ("Plate", "a.step", 2),
                                                        ("Plate", "b.step", 1)]


def test_rows_sorted_by_name_case_and_accents_aside():
    rs = PL.rows([PL.Part(n, "x") for n in ("bracket", "Älbow", "Axle", "Cover")])
    assert [r.name for r in rs] == ["Älbow", "Axle", "bracket", "Cover"]


def test_copies_in_different_groups_list_them_all():
    rs = PL.rows([PL.Part("Pin", "x", "Frame", "Paint, satin"), PL.Part("Pin", "x", "Pins", "Steel, machined"),
                  PL.Part("Pin", "x", "Frame", "Paint, satin")])
    assert rs[0].group == "Frame / Pins" and rs[0].material == "Paint, satin / Steel, machined"


# ---------------------------------------------------------------------------
# mass
# ---------------------------------------------------------------------------

def test_unknown_mass_stays_empty_and_says_why():
    rs = PL.rows([PL.Part("Skin", "x", mass=None, source=PL.NOT_CLOSED)] * 3)
    r = rs[0]
    assert r.mass_each is None and r.mass_total is None and r.source == PL.NOT_CLOSED


def test_partly_unknown_mass_has_no_total_and_counts_them():
    rs = PL.rows([PL.Part("A", "x", mass=2.0, source=PL.ESTIMATE), PL.Part("A", "x", mass=None, source=PL.NOT_CLOSED)])
    r = rs[0]
    assert r.mass_total is None and r.source == f"{PL.NOT_CLOSED} for 1 of 2"


def test_copies_of_another_size_give_a_total_but_no_each():
    rs = PL.rows([PL.Part("A", "x", mass=2.0, source=PL.ESTIMATE), PL.Part("A", "x", mass=16.0, source=PL.ESTIMATE)])
    r = rs[0]
    assert r.mass_each is None and r.mass_total == pytest.approx(18.0) and r.source == PL.MIXED


def test_an_entered_mass_names_its_source():
    rs = PL.rows([PL.Part("Hook", "x", mass=850.0, source="entered (weighed, load Hook)")])
    assert rs[0].source == "entered (weighed, load Hook)"


def test_totals_count_known_rows():
    rs = PL.rows([PL.Part("A", "x", mass=1.0, source=PL.ESTIMATE)] * 2 + [PL.Part("B", "x", source=PL.NOT_CLOSED)])
    t = PL.totals(rs)
    assert (t.rows, t.parts, t.known_rows, t.mass) == (2, 3, 1, pytest.approx(2.0))


# ---------------------------------------------------------------------------
# the file
# ---------------------------------------------------------------------------

def _sheet_rows():
    return PL.rows([PL.Part('Plate "A", 10 mm', "Øresund kran.step", "Frame", "Paint, satin", 12.5, PL.ESTIMATE),
                    PL.Part("Bügel", "Øresund kran.step", "Frame", "Paint, satin", None, PL.NOT_CLOSED)])


@pytest.mark.parametrize("sep, dec", [(",", "."), (";", ","), ("\t", ".")])
def test_separators_and_decimal_sign_read_back(sep, dec, monkeypatch):
    monkeypatch.setenv(csv_out.ENV, sep)
    txt = PL.text(_sheet_rows(), "Øresund", WHEN, units.METRIC_CHOICE)
    rows = _parse(txt, sep)
    assert rows[0][0].startswith("Parts list – Øresund – 2026-12-07 20:15")
    assert rows[1] == ["Name", "File", "Count", "Group", "Material", "Mass each (t)", "Mass total (t)", "Mass from"]
    bugel, plate = rows[2], rows[3]
    assert bugel[0] == "Bügel" and bugel[5] == "" and bugel[7] == PL.NOT_CLOSED
    assert plate[0] == 'Plate "A", 10 mm' and plate[1] == "Øresund kran.step" and plate[2] == "1"
    assert plate[5] == f"0{dec}0125" and plate[6] == f"0{dec}0125"
    assert rows[4] == [] and rows[5][0] == "Total" and rows[5][2] == "2"
    assert rows[5][7] == "2 different parts, 2 parts; mass known for 1 of 2"


def test_mass_in_the_users_unit_with_the_unit_in_the_title(monkeypatch):
    monkeypatch.setenv(csv_out.ENV, ",")
    rows = _parse(PL.text(_sheet_rows(), "p", WHEN, units.IMPERIAL_CHOICE), ",")
    assert rows[1][5] == "Mass each (lb)"
    assert float(rows[3][5]) == pytest.approx(12.5 / units.LB, abs=1e-3)


def test_the_file_has_the_mark_excel_needs_and_windows_line_ends(tmp_path, monkeypatch):
    monkeypatch.setenv(csv_out.ENV, ";")
    p = PL.write(str(tmp_path / "x.csv"), _sheet_rows(), "Øresund", WHEN, units.METRIC_CHOICE)
    raw = open(p, "rb").read()
    assert raw.startswith(b"\xef\xbb\xbf") and b"\r\n" in raw and "Bügel".encode() in raw
    rows = list(csv.reader(open(p, encoding="utf-8-sig", newline=""), delimiter=";"))
    assert rows[2][0] == "Bügel"


def test_file_name_from_the_project():
    assert PL.file_name("Crane A") == "Crane A parts list.csv"
    assert PL.file_name('a/b:c"') == "a_b_c_ parts list.csv"
    assert PL.file_name("") == "project parts list.csv"


def test_a_tiny_mass_is_never_written_as_1e_05(monkeypatch):
    rows = _parse(PL.text(PL.rows([PL.Part("Washer", "x", mass=0.012, source=PL.ESTIMATE)]), "p", WHEN,
                          units.METRIC_CHOICE, sep=";"), ";")
    assert rows[2][5] == "0,00001"


def test_saved_line():
    assert PL.saved_line(PL.Totals(412, 2180, 400, 1.0)) == "Saved: 412 rows, 2180 parts"
    assert PL.saved_line(PL.Totals(1, 1, 1, 1.0)) == "Saved: 1 row, 1 part"


# ---------------------------------------------------------------------------
# in Blender: the test crane
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, logic  # noqa: E402
from fresing_render.blender import parts_list as BPL  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def crane(tmp_path, monkeypatch):
    monkeypatch.setenv(csv_out.ENV, ";")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    return sc


def _read(path):
    return list(csv.reader(open(path, encoding="utf-8-sig", newline=""), delimiter=";"))


def test_the_crane_whole_model(crane, tmp_path):
    parts = list(build.iter_parts(crane))
    out = str(tmp_path / "crane parts list.csv")
    assert bpy.ops.fresing.parts_list(filepath=out) == {"FINISHED"}
    rows = _read(out)
    body = rows[2:-2]
    assert sum(int(r[2]) for r in body) == len(parts)
    assert rows[-1][0] == "Total" and int(rows[-1][2]) == len(parts)
    assert all(r[1] == "test_crane_a.step" for r in body)
    names = {str(p.get(build.PROP_NAME, p.name)) for p in parts}
    assert {r[0] for r in body} == {n.strip() for n in names}
    # groups and looks as the app shows them, masses with their source
    for r in body:
        assert r[3] and r[4], r
        assert r[7] in (PL.ESTIMATE, PL.ASSUMED_STEEL, PL.NOT_CLOSED) or r[7].startswith(PL.NOT_CLOSED), r
    known = [r for r in body if r[7] in (PL.ESTIMATE, PL.ASSUMED_STEEL)]
    assert known and all(float(r[6].replace(",", ".")) > 0 for r in known)
    assert BPL.LAST["totals"].parts == len(parts)


def test_a_mass_is_volume_times_density(crane):
    from fresing_render.core import lifting_load as LD
    parts, _info = BPL.read(crane)
    ob = next(o for o in build.iter_parts(crane) if BPL._Volumes().of(o.data) is not None)
    vol = BPL._Volumes().of(ob.data) * abs(ob.matrix_world.to_3x3().determinant())
    grp = crane.fresing.groups.get(ob.get(build.PROP_GROUP))
    want = vol * LD.density_of(grp.material)
    name = str(ob.get(build.PROP_NAME, ob.name))
    assert any(p.name == name and p.mass == pytest.approx(want) for p in parts)


def test_hidden_parts_are_left_out_unless_asked(crane, tmp_path):
    n = len(list(build.iter_parts(crane)))
    ob = next(iter(build.iter_parts(crane)))
    logic.set_hidden(ob, True)
    parts, info = BPL.read(crane)
    assert len(parts) == n - 1 and info["left_out"] == 1
    parts, _ = BPL.read(crane, hidden=True)
    assert len(parts) == n


def test_the_selected_sub_assembly(crane, tmp_path):
    tree = logic.Tree(crane)
    asm = next(o for o in crane.objects if o.get(build.PROP_KIND) == "assembly" and not o.get(build.PROP_ROOT)
               and 1 < logic.part_count(o, tree) < len(list(build.iter_parts(crane))))
    want = logic.part_count(asm, tree)
    for o in crane.objects:
        o.select_set(False)
    asm.select_set(True)
    out = str(tmp_path / "sub.csv")
    with bpy.context.temp_override(selected_objects=[asm]):
        assert bpy.ops.fresing.parts_list(filepath=out, scope="SELECTED") == {"FINISHED"}
    rows = _read(out)
    assert int(rows[-1][2]) == want
    assert "selected:" in rows[0][0]


def test_selected_with_nothing_selected_is_refused(crane, tmp_path):
    with bpy.context.temp_override(selected_objects=[]):
        with pytest.raises(RuntimeError, match="Nothing selected"):
            bpy.ops.fresing.parts_list(filepath=str(tmp_path / "x.csv"), scope="SELECTED")


def test_the_default_place_and_name(crane, tmp_path):
    p = BPL.default_path(crane)
    assert p.endswith("project parts list.csv")
    proj = str(tmp_path / "Crane Ø.blend")
    bpy.ops.wm.save_as_mainfile(filepath=proj)
    assert BPL.default_path(crane) == str(tmp_path / "Crane Ø parts list.csv")


def test_refused_in_the_client_view():
    """Task 0711 (0668 H 15, owner's pick): a customer at the PC cannot save the full list with masses."""
    from fresing_render.blender import lock
    assert "fresing.parts_list" not in lock.ALLOWED


@pytest.mark.parametrize("name", ["=HYPERLINK(\"http://x\",\"a\")", "-M12 nut", "+5 V sensor", "@frame", "3-1", "00123",
                                  "1/2", "12:30"])
def test_names_a_spreadsheet_would_misread_get_a_quote_mark(name, monkeypatch):
    """Task 0711 (0668 H 13): formulas, dates and numbers made of a part's name."""
    monkeypatch.setenv(csv_out.ENV, ";")
    rows = _parse(PL.text(PL.rows([PL.Part(name, "f.step", "G", "Steel", 1.0, PL.ESTIMATE)]), "p", WHEN), ";")
    assert rows[2][0] == "'" + name
    assert csv_out.safe_cell("Bolt M12x40") == "Bolt M12x40" and csv_out.safe_cell("123") == "123"
    assert csv_out.safe_cell("") == ""


def test_a_look_not_in_the_density_table_says_steel_was_assumed():
    """Task 0711 (0668 H 14)."""
    assert "steel assumed" in PL.ASSUMED_STEEL
    r = PL.rows([PL.Part("Cover", "f.step", "G", "Odd look", 5.0, PL.ASSUMED_STEEL)])[0]
    assert r.source == PL.ASSUMED_STEEL


def _row(scene, name, count, kind="LIGHT"):
    from fresing_render.blender import pattern
    source = next(o for o in scene.objects if o.get(build.PROP_NAME) == name)
    return pattern.make(scene, source, {"count": count, "dist": 20.0}, kind)


@pytest.mark.parametrize("case,total,covers", [
    ("none", 20, 1), ("light", 419, 400), ("working", 22, 3), ("mixed", 421, 3),
    ("nested", 26, 1), ("mirrored", 21, 2), ("hidden", 21, 2), ("two files", 40, 1),
])
def test_pattern_csv(crane, tmp_path, case, total, covers):
    from fresing_render.blender import panel_cache
    if case in {"light", "mixed"}:
        _row(crane, "COVER" if case == "light" else "BOOM", 400)
    if case in {"working", "mixed"}:
        _row(crane, "COVER", 3, "WORKING")
    if case == "nested":
        _row(crane, "TROLLEY.ASM", 3)  # trolley and two wheels per place
    if case in {"mirrored", "hidden"}:
        p = _row(crane, "COVER", 2 if case == "mirrored" else 3)
        if case == "hidden":
            p.copies[0].ob.hide_set(True)
        else:
            p.copies[0].ob.scale.x = -1
            bpy.context.view_layer.update()
    if case == "two files":
        import shutil
        path = shutil.copy(CRANE, tmp_path / "other.step")
        assert bpy.ops.fresing.import_step(filepath=str(path), quality="draft") == {"FINISHED"}
    path = str(tmp_path / "list.csv")
    assert bpy.ops.fresing.parts_list(filepath=path) == {"FINISHED"}
    rows = _read(path)
    assert int(rows[-1][2]) == total
    cover = [r for r in rows[2:-2] if r[0] == "COVER"]
    assert {r[1]: int(r[2]) for r in cover} == (
        {"test_crane_a.step": 1, "other.step": 1} if case == "two files" else {"test_crane_a.step": covers})
    each, mass = [float(v.replace(",", ".")) for v in cover[0][5:7]]
    assert mass == pytest.approx(each * covers, abs=0.00001 * covers)
    if case == "nested":
        assert next(r[2] for r in rows if r[0] == "WHEEL") == "6"
    assert panel_cache.part_count(crane) == total + (case == "hidden")
    if case == "hidden":
        assert BPL.LAST["left_out"] == 1
        assert len(BPL.read(crane, hidden=True)[0]) == 22


def test_selected_light_and_hidden_source(crane):
    p = _row(crane, "TROLLEY.ASM", 3)
    wheel = next(o for o in build.iter_parts(crane) if o.get(build.PROP_NAME) == "WHEEL")
    logic.set_hidden(wheel, True)
    nodes = [p.copies[0].ob]
    parts, info = BPL.read(crane, BPL.SELECTED, nodes=nodes)
    assert sorted(a.name for a in parts) == ["TROLLEY", "WHEEL"]
    assert info["left_out"] == 24
    assert BPL.omissions(info) == "24 left out (1 hidden, 23 outside selection)"
    assert len(BPL.read(crane, hidden=True)[0]) == 26
    assert len(BPL.read(crane)[0]) == 23


def test_partial_list_message(crane):
    logic.set_hidden(next(build.iter_parts(crane)), True)
    _, info = BPL.read(crane)
    assert BPL.omissions(info) == "1 left out (1 hidden)"


def test_different_folders_same_filename(crane, tmp_path):
    import shutil
    path = shutil.copy(CRANE, tmp_path / "test_crane_a.step")
    assert bpy.ops.fresing.import_step(filepath=str(path), quality="draft") == {"FINISHED"}
    parts, _ = BPL.read(crane)
    covers = [r for r in PL.rows(parts) if r.name == "COVER"]
    assert sorted(r.count for r in covers) == [1, 1]
    assert all(r.file.startswith("test_crane_a.step") and "/" not in r.file for r in covers)


def test_scaled_light_of_working_copy(crane):
    from fresing_render.blender import pattern
    p = _row(crane, "COVER", 2, "WORKING")
    root = p.copies[0].ob
    pattern.take_out(crane, p, p.copies[0].key)
    light = pattern.make(crane, root, {"count": 2, "dist": 20.0}, "LIGHT")
    light.copies[0].ob.scale.x = -2
    bpy.context.view_layer.update()
    parts, _ = BPL.read(crane)
    covers = [r for r in PL.rows(parts) if r.name == "COVER"]
    assert len(covers) == 1 and covers[0].count == 3
    assert covers[0].mass_total == pytest.approx(4 * min(covers[0].masses))


def test_browser_counts_match_saved_selection(crane, tmp_path):
    from types import SimpleNamespace
    p = _row(crane, "TROLLEY.ASM", 3)
    p.copies[1].ob.hide_render = True
    nodes = [p.source, p.copies[0].ob, p.copies[1].ob]
    op = SimpleNamespace(filepath=str(tmp_path / "selected.csv"))
    context = SimpleNamespace(scene=crane, selected_objects=nodes,
                              window_manager=SimpleNamespace(fileselect_add=lambda operator: None))
    BPL.FRESING_OT_parts_list.invoke(op, context, None)
    for scope, hidden, expected in [(BPL.WHOLE, False, 23), (BPL.WHOLE, True, 26),
                                    (BPL.SELECTED, False, 6), (BPL.SELECTED, True, 9)]:
        n, info = op.preview[scope, hidden]
        assert n == expected
        with bpy.context.temp_override(selected_objects=nodes):
            assert bpy.ops.fresing.parts_list(filepath=op.filepath, scope=scope, hidden=hidden) == {"FINISHED"}
        assert BPL.LAST["totals"].parts == n
        assert BPL.LAST["omissions"] == BPL.omissions(info)
