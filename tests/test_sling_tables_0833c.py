"""Task 0833c (review 0829a, findings 6, 15 – 18, 20 – 22): a sling table's units, and no lost work when saving – the core
(``core/sling_standard.py``, ``core/sling_draft.py``) without Blender. The window's side: ``test_sling_tables_window.py``."""

import copy
import json
import os
import struct

import pytest

from fresing_render.core import lifting_library as LL
from fresing_render.core import lifting_set as LS
from fresing_render.core import sling_draft as SD
from fresing_render.core import sling_standard as SS

T_M = {"mass": "t", "length": "m"}


def table(rows, units=T_M, lengths=(2, 4), **more):
    d = {"format": "fresing-lifting-equipment", "format_version": "1.1", "kind": "sling_standard", "name": "T", "id": "t",
         "version": 1, "slings": {"round_sling": {"rows": rows, "lengths": list(lengths)}}, **more}
    if units is not None:
        d["units"] = units
    return d


def row(wll, colour="violet", width=40, thickness=6, **more):
    return {"wll": wll, "colour": colour, "width": width, "thickness": thickness, **more}


def on_disk(folder):
    return [SS.read(i.data, "mine", i.path) for i in LL.list_items(str(folder), None) if i.kind == SS.KIND]


def opened(folder, name):
    return SD.from_standard(next(s for s in on_disk(folder) if s.name == name))


# --- 6: units ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("units,wll,length,t,m", [
    # by hand: 500 / 1000; 900 x 0.45359237 / 1000 = 0.408233; 6000 / 1000; 20 x 0.3048
    ({"mass": "kg", "length": "mm"}, 500, 6000, 0.5, 6.0),
    ({"mass": "lb", "length": "ft"}, 900, 20, 0.408233, 6.096),
    ("kg, m", 500, 6, 0.5, 6.0),
    (T_M, 0.5, 6, 0.5, 6.0)])
def test_a_table_is_read_in_the_unit_it_says(units, wll, length, t, m):
    it = LL.from_data(table([row(wll)], units, [length]))
    assert it.problems == []
    s = SS.read(it.data)
    assert s.rows["round_sling"][0].wll == pytest.approx(t, abs=1e-9) and s.lengths["round_sling"] == [m]
    n = SS.stamp({"kind": "round_sling"}, "round_sling", t, s, length=m)
    assert LS.numbers(n).wll == pytest.approx(t * 1000)                       # what the rating reads, kg
    assert s.to_data()["units"] == T_M and s.to_data()["slings"]["round_sling"]["rows"][0]["wll"] == t


def test_two_half_tonne_slings_from_a_kg_table_choked_carry_what_the_hand_says():
    s = SS.read(table([row(500)], {"mass": "kg", "length": "m"}))
    g = LS.as_graph(LS.round_part_set(2, "round_sling", wll=2.0, length=4.0))
    for n in g.nodes:
        if n["kind"] == "round_sling":
            n.update(SS.stamp(n, "round_sling", 0.5, s, length=4.0))
    r = LS.rate(g)
    assert 0 < r.rating <= 1.4 * 500 * 0.8 + 0.5           # EN 1492-2: 2 legs up to 45° 1.4, choked 0.8 = 560 kg


@pytest.mark.parametrize("units,words", [
    (None, "does not say its units"), ({}, "does not say its units"), ({"mass": "t"}, "does not say its units"),
    ({"length": "m"}, "does not say its units"), ("m", "does not say its units"), ([["t"]], "does not say its units"),
    ({"mass": "st", "length": "m"}, "Unknown mass unit 'st'"), ({"mass": "t", "length": "in"}, "Unknown length unit 'in'")])
def test_no_unit_or_an_unknown_one_is_refused(units, words):
    d = table([row(1)], units)
    assert words in SS.problems(d)[0]
    with pytest.raises(SS.StandardError, match=words):
        SS.read(d)


@pytest.mark.parametrize("unit,wll,ask", [("t", 500, "is it in kg?"), ("t", 1000, "is it in kg?"),
                                          ("kg", 2, "is it in t?"), ("lb", 2, "is it in t?")])
def test_a_wll_that_cannot_be_right_for_its_unit_is_refused(unit, wll, ask):
    p = SS.problems(table([row(wll)], {"mass": unit, "length": "m"}))
    assert len(p) == 1 and f"{wll} {unit} cannot be right for a sling of 40 × 6 mm" in p[0] and ask in p[0]


def test_every_real_size_makes_sense_in_every_unit_and_a_factor_1000_never_does():
    for kind, rows in SS.the_builtin().rows.items():             # (task 0657e: the chains and wire ropes too)
        for r in rows:
            def one(f, unit, r=r, kind=kind):
                d = table([], {"mass": unit, "length": "m"})
                x = r.to_data(kind)
                x.update({k: x[k] * f for k in ("wll", "wll2", "wll4") if k in x})
                d["slings"] = {kind: {"rows": [x]}}
                return SS.problems(d)
            for unit, f in (("t", 1.0), ("kg", 1000.0), ("lb", 1000 / 0.45359237)):
                assert one(f, unit) == []
            for unit, f in (("t", 1000.0), ("kg", 1.0), ("lb", 1.0)):
                assert one(f, unit), (kind, r.wll, unit)


def test_lengths_are_judged_in_their_unit_and_a_number_of_400_figures_is_a_sentence():
    assert SS.problems(table([row(1)], {"mass": "t", "length": "mm"}, [2000, 6000])) == []
    assert "(the file's are in mm)" in SS.problems(table([row(1)], {"mass": "t", "length": "mm"}, [2, 6]))[0]
    assert "'wll' must be a number" in SS.problems(table([row(10 ** 400)]))[0]


# --- 15: never over something else unasked ---------------------------------------------------------------------------------

def test_a_table_never_takes_the_place_of_other_gear_unasked(tmp_path):
    LL.write_item(LL.new_item("spreader_beam", "", "Yoke 12", wll=12.0, mass=0.4), str(tmp_path))
    before = (tmp_path / "Yoke 12" / "Yoke 12.json").read_bytes()
    d = SD.new_draft("yoke 12")                                   # Windows: the same folder
    with pytest.raises(SD.Conflict, match="other lifting equipment .spreader beam.") as ask:
        d.save(str(tmp_path))
    assert (tmp_path / "Yoke 12" / "Yoke 12.json").read_bytes() == before and d.fresh and d.std.path == ""
    path = d.save_beside(str(tmp_path))
    assert os.path.basename(path) == "yoke 12 2.json" and d.std.version == 1
    assert (tmp_path / "Yoke 12" / "Yoke 12.json").read_bytes() == before
    d2 = SD.new_draft("Yoke 12")
    d2.save(str(tmp_path), over=ask.value)                        # Replace
    assert json.loads((tmp_path / "Yoke 12" / "Yoke 12.json").read_text())["kind"] == SS.KIND


def test_two_new_tables_of_one_name_ask_and_new_ones_get_a_free_name(tmp_path):
    SD.new_draft().save(str(tmp_path))
    with pytest.raises(SD.Conflict, match="Another sling table called 'My slings'"):
        SD.new_draft().save(str(tmp_path))
    assert SD.free_name("My slings", SD.names_in(str(tmp_path))) == "My slings 2"
    assert SD.free_name("My slings", {"MY SLINGS", "My slings 2"}) == "My slings 3"
    assert SD.free_name("My slings 2", {"My slings", "My slings 2"}) == "My slings 3"
    assert SD.free_name("Yoke 12", {"Yoke 12"}) == "Yoke 12 2"
    assert SD.free_name("My slings", ()) == "My slings"


def test_a_file_nothing_can_read_is_asked_about_too_and_an_empty_folder_is_free(tmp_path):
    (tmp_path / "A").mkdir()
    (tmp_path / "A" / "A.json").write_text("{half")
    with pytest.raises(SD.Conflict, match="cannot be read"):
        SD.new_draft("A").save(str(tmp_path))
    assert (tmp_path / "A" / "A.json").read_text() == "{half"
    (tmp_path / "B").mkdir()
    assert SD.new_draft("B").save(str(tmp_path))


# --- 16: two people, one table ---------------------------------------------------------------------------------------------

def test_a_table_saved_by_somebody_else_meanwhile_is_asked_about_and_the_version_only_goes_up(tmp_path):
    SD.new_draft("Co").save(str(tmp_path))
    x, y = opened(tmp_path, "Co"), opened(tmp_path, "Co")
    for w in (46, 47, 48):
        x.set_field("width", w)
        x.save(str(tmp_path), by="anna")
    y.set_field("thickness", 9)
    with pytest.raises(SD.Conflict, match=r"changed in the folder since you opened it: version 4 .* saved by anna, \d+ "
                                          r"[A-Z][a-z]{2} \d{4} \d\d:\d\d. Replace it") as ask:
        y.save(str(tmp_path))
    assert on_disk(tmp_path)[0].rows["round_sling"][0].width == 48 and y.std.version == 1
    x.set_field("width", 49)                                       # once more while the question stands
    x.save(str(tmp_path), by="anna")
    with pytest.raises(SD.Conflict, match="version 5") as again:   # the old answer does not count for this
        y.save(str(tmp_path), over=ask.value)
    y.save(str(tmp_path), over=again.value)
    s, = on_disk(tmp_path)
    assert s.version == 6 and s.rows["round_sling"][0].thickness == 9 and s.id == x.std.id
    y.save(str(tmp_path))                                          # one's own next save asks nothing
    assert on_disk(tmp_path)[0].version == 7


def test_saved_beside_the_newer_one_both_are_kept(tmp_path):
    SD.new_draft("Co").save(str(tmp_path))
    x, y = opened(tmp_path, "Co"), opened(tmp_path, "Co")
    x.set_field("width", 48)
    x.save(str(tmp_path))
    y.save_beside(str(tmp_path))
    a, b = sorted(on_disk(tmp_path), key=lambda s: s.name)
    assert (a.name, a.version, b.name, b.version) == ("Co", 2, "Co 2", 1) and a.id != b.id


def test_opening_reads_the_file_as_it_is_now(tmp_path):
    SD.new_draft("Co").save(str(tmp_path))
    old = on_disk(tmp_path)[0]                                     # the library as it was read this morning
    x = opened(tmp_path, "Co")
    x.set_field("width", 48)
    x.save(str(tmp_path))
    y = SD.from_standard(old)
    assert y.std.version == 2 and y.rows()[0].width == 48


def test_the_same_table_in_another_folder_is_asked_about(tmp_path):
    a, b = tmp_path / "Company", tmp_path / "Mine"
    a.mkdir(), b.mkdir()
    d = SD.new_draft("Co")
    d.save(str(a))
    d.save(str(b))                                                 # nothing there: no question
    d2 = opened(a, "Co")
    with pytest.raises(SD.Conflict, match="in that folder already: version 2") as ask:
        d2.save(str(b))
    d2.save(str(b), over=ask.value)
    assert on_disk(b)[0].version == 3 and on_disk(a)[0].version == 1


# --- 17: a separate table -----------------------------------------------------------------------------------------------------

def test_another_name_makes_a_table_of_its_own_never_offered_as_the_old_ones_newer(tmp_path):
    SD.new_draft("Company A").save(str(tmp_path))
    r = opened(tmp_path, "Company A")
    assert not r.separate and r.next_version() == 2
    r.std.name = "Company B"
    r.set_field("colour", "red")
    assert r.separate and r.next_version() == 1
    r.save(str(tmp_path))
    a, b = on_disk(tmp_path)
    assert (a.name, a.version, b.name, b.version) == ("Company A", 1, "Company B", 1) and a.id != b.id
    assert SS.choose([a, b], a.id) is a and SS.choose([a, b], b.id) is b
    assert SS.newer({"kind": "round_sling", **SS.stamp({}, "round_sling", 1.0, a)}, [a, b]) is None
    r.save(str(tmp_path))                                          # from now on it is Company B
    assert {s.name: s.version for s in on_disk(tmp_path)} == {"Company A": 1, "Company B": 2}


def test_two_tables_an_older_app_left_with_one_id_are_told_apart():
    a = SS.read(table([row(1)], name="Company A", id="x"), "company")
    b = SS.read(table([row(1, "red")], name="Company B", id="x", version=2), "company")
    both = [a, b]
    assert SS.key_of(a, [a]) == "x" and SS.key_of(a, both) != SS.key_of(b, both)
    assert SS.choose(both, SS.key_of(a, both)) is a and SS.choose(both, SS.key_of(b, both)) is b
    assert SS.choose(both, "x") is a                               # a setting from before
    node = {"kind": "round_sling", **SS.stamp({}, "round_sling", 1.0, a)}
    assert SS.newer(node, both) is None
    a2 = SS.read(table([row(1, "blue")], name="Company A", id="x", version=3), "company")
    assert SS.newer(node, both + [a2]) is a2


# --- 18: Automatic -------------------------------------------------------------------------------------------------------------

def test_automatic_takes_the_first_table_however_often_another_was_saved():
    def s(name, v, level="company"):
        return SS.read(table([row(1)], name=name, id=name, version=v), level)
    alpha, beta = s("Alpha", 1), s("Beta", 2)
    assert SS.choose([alpha, beta]) is alpha
    assert SS.choose([alpha, s("Beta", 9), s("Alpha", 3)]).version == 3        # the newest of the first
    assert SS.choose([s("Mine", 9, "mine"), alpha]) is alpha


# --- 20: sizes -------------------------------------------------------------------------------------------------------------------

def test_every_size_offered_is_taken_also_from_lb_and_from_a_32_bit_number():
    lbs = [2650, 5000, 5300, 6300, 8400, 9000, 10600, 13200, 16800, 21200]
    s = SS.read(table([row(x, width=60, thickness=9) for x in lbs], {"mass": "lb", "length": "ft"}, [10]))
    for w, _text in SS.size_choices("round_sling", s):
        for sent in (repr(w), f"{w:g}", struct.unpack("f", struct.pack("f", w))[0]):
            assert SS.stamp({}, "round_sling", float(sent), s)["wll"] == w
    f32 = struct.unpack("f", struct.pack("f", 32.1))[0]
    old = SS.read(table([row(f32, width=200, thickness=12), row(32.2, width=200, thickness=12)]))     # saved before 0833c
    assert SS.stamp({}, "round_sling", float(f"{f32:g}"), old)["wll"] == f32
    d = SD.new_draft()
    d.set_field("wll", f32)
    assert d.row().wll == 32.1
    with pytest.raises(SS.StandardError):
        SS.stamp({}, "round_sling", 32.15, old)


# --- 21, 22 ---------------------------------------------------------------------------------------------------------------------

def test_dirty_says_whether_anything_is_not_in_a_file(tmp_path):
    d = SD.new_draft()
    assert not d.dirty
    d.set_field("label", "one hour of work")
    assert d.dirty
    d.save(str(tmp_path))
    assert not d.dirty
    d.set_lengths_text("1, x")
    assert d.dirty


@pytest.mark.parametrize("label,shown", [
    ("5 t", "2 t · green"), ("3.2 t blue", "2 t · blue"), ("WLL: 5000 kg heavy", "2 t · heavy"), ("5t", "2 t · green"),
    ("dark green", "2 t · dark green"), ("Type 3 tall", "2 t · Type 3 tall"), ("", "2 t · green")])
def test_a_row_is_never_labelled_with_another_wll_than_its_own(label, shown):
    s = SS.read(table([row(2, "green", 50, label=label)]))
    assert SS.size_choices("round_sling", s) == [(2.0, shown + " · 50 mm")]
    assert any("is labelled" in w for w in s.warnings) == (label not in ("dark green", "Type 3 tall", ""))


# --- folders that do not take the file, and tables from before ------------------------------------------------------------------

def test_a_folder_that_is_gone_or_fails_while_writing_is_a_sentence_and_nothing_is_lost(tmp_path, monkeypatch):
    d = SD.new_draft("Co")
    d.set_field("label", "work")
    with pytest.raises(SD.DraftError, match="is not there now"):
        d.save(str(tmp_path / "gone"))
    assert not (tmp_path / "gone").exists()

    def dead(*_a, **_k):
        raise OSError(64, "The specified network name is no longer available")
    for where in ("write_item", "read_item"):
        with monkeypatch.context() as m:
            m.setattr(SD.LL, where, dead)
            if where == "read_item":
                (tmp_path / "Co").mkdir(exist_ok=True)
                (tmp_path / "Co" / "Co.json").write_text("{}")
            with pytest.raises(SD.DraftError):
                d.save(str(tmp_path))
    with monkeypatch.context() as m:
        m.setattr(SD.LL, "write_item", dead)
        with pytest.raises(SD.DraftError, match="did not take the file .The specified network"):
            d.save_beside(str(tmp_path))
    assert d.dirty and d.std.name == "Co" and d.std.version == 1


def test_a_table_from_before_opens_the_same_and_its_next_save_asks_nothing(tmp_path):
    from test_sling_standard import EXAMPLE
    p = tmp_path / EXAMPLE["name"]
    p.mkdir()
    (p / (EXAMPLE["name"] + ".json")).write_text(json.dumps(EXAMPLE), encoding="utf-8")
    s, = on_disk(tmp_path)
    want = copy.deepcopy(EXAMPLE["slings"])
    assert s.to_data()["slings"] == want and s.id == EXAMPLE["id"] and s.version == 2
    d = SD.from_standard(s)
    d.save(str(tmp_path), by="anna")
    again, = on_disk(tmp_path)
    assert again.version == 3 and again.to_data()["slings"] == want and again.saved_by == "anna"
    assert LL.read_item(str(p)).notes == []
