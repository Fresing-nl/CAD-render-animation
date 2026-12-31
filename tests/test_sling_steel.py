"""Task 0657e: chains and wire ropes in a company's sling table – the file and its refusals, the stamp in a leg, the
rating (unchanged without a table, never above the tag with one), the drawn sizes and the draft of the window. No Blender;
the app's side: ``test_sling_steel_app.py``."""

import copy
import json

import pytest

from fresing_render.core import lifting_gear as LG
from fresing_render.core import lifting_gear_list as GLL
from fresing_render.core import lifting_library as LL
from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_wrap as LW
from fresing_render.core import sling_draft as SD
from fresing_render.core import sling_standard as SS

TABLE = {
    "format": "fresing-lifting-equipment", "format_version": "1.1", "kind": "sling_standard", "class": "",
    "name": "Example Lifting Ltd slings", "id": "example-0657e", "version": 1, "units": {"mass": "t", "length": "m"},
    "source": "invented example (task 0657e)",
    "slings": {
        "chain": {"rows": [{"grade": 10, "diameter": 10, "wll": 4, "wll2": 5.6, "wll4": 8.4, "colour": "blue"},
                           {"grade": 8, "diameter": 13, "wll": 5.3, "wll2": 7.5, "wll4": 11.2, "colour": "#C62828"},
                           {"grade": 8, "diameter": 10, "wll": 3.15, "wll2": 4.25, "wll4": 6.7, "colour": "red",
                            "default": True},
                           {"grade": 8, "diameter": 6, "wll": 1.12, "label": "small 1.12 t"}],
                  "lengths": [1, 2, 3, 4]},
        "wire_rope": {"rows": [{"diameter": 20, "wll": 4.35}, {"diameter": 14, "wll": 2.12, "colour": "green"}],
                      "lengths": [2, 3, 6]}},
}


def data(**kinds):
    d = copy.deepcopy(TABLE)
    d["slings"].update(copy.deepcopy(kinds))
    return d


def std(**more):
    return SS.read({**copy.deepcopy(TABLE), **more}, "company")


# --- the file ------------------------------------------------------------------------------------------------------------

def test_a_chain_and_a_rope_table_round_trip():
    s = std()
    assert s.warnings == []
    assert [(r.grade, r.diameter) for r in s.rows["chain"]] == [(8, 6), (8, 10), (8, 13), (10, 10)]
    assert [r.diameter for r in s.rows["wire_rope"]] == [14, 20]
    back = SS.read(json.loads(json.dumps(s.to_data())), "company")
    assert back.rows == s.rows and back.lengths == s.lengths
    want = {k: sorted(map(json.dumps, map(lambda r: dict(sorted(r.items())), b["rows"]))) for k, b in TABLE["slings"].items()}
    got = {k: sorted(json.dumps({x: int(v) if isinstance(v, float) and v.is_integer() else v for x, v in sorted(r.items())})
                     for r in b["rows"]) for k, b in back.to_data()["slings"].items()}
    assert got == want
    assert not LL.validate(copy.deepcopy(TABLE)).problems


def test_a_table_in_kg_reads_the_same():
    d = data()
    d["units"] = {"mass": "kg", "length": "mm"}
    for b in d["slings"].values():
        b["lengths"] = [x * 1000 for x in b["lengths"]]
        for r in b["rows"]:
            r.update({k: r[k] * 1000 for k in ("wll", "wll2", "wll4") if k in r})
    assert SS.read(d).rows == std().rows and SS.read(d).lengths == std().lengths


def _steel_file(units):
    d = data(chain={"rows": [{"grade": 8, "diameter": 10, "wll": 3150}], "lengths": [3]},
             wire_rope={"rows": [{"diameter": 20, "wll": 4350}], "lengths": [3]})
    return {**d, "units": units}


@pytest.mark.parametrize("kind", ["chain", "wire_rope"])
@pytest.mark.parametrize("units, first, second", [
    ("kg lb m", "kg", "lb"), ("lb kg m", "lb", "kg"),
    ("kg m ft", "m", "ft"), ("kg ft m", "ft", "m"),
    (["t", "kg", "m"], "t", "kg"), ("kg / mm; m", "mm", "m")])
def test_conflicting_units_refuse_the_table_once(tmp_path, kind, units, first, second):
    d = _steel_file(units)
    d["slings"] = {kind: d["slings"][kind]}
    with pytest.raises(SS.StandardError) as err:
        SS.read(d)
    why = str(err.value)
    assert first in why.split() and second in why.split() and "write only one" in why.lower()
    assert LL.validate(d).problems == [why]
    path = tmp_path / "table.json"
    path.write_text(json.dumps(d), encoding="utf-8")
    assert LL.read_item(str(path)).problems == [why]


@pytest.mark.parametrize("units", ["kg kg m m", ["kg", "m", "kg"], "lb/lb,ft;ft"])
def test_repeated_units_keep_the_declared_scale(units):
    d = _steel_file(units)
    assert LL.validate(d).ok
    std = SS.read(d)
    imperial = isinstance(units, str) and "lb" in units
    assert [std.rows[k][0].wll for k in ("chain", "wire_rope")] == (
        [1.428816, 1.973127] if imperial else [3.15, 4.35])
    assert std.lengths["chain"] == [0.9144 if imperial else 3.0]


def test_only_the_conflicting_source_version_blocks_a_saved_rating():
    from fresing_render.core import lifting_own
    d = _steel_file("kg m")
    std = SS.read(d)
    stamp = SS.stamp_row({}, "chain", std.rows["chain"][0], std)["std"]
    copy = lifting_own.project_copy(d)
    copy["item"]["units"] = ["lb", "kg", "m"]
    bad = LL.from_data(copy["item"])
    with pytest.raises(lifting_own.OwnError, match="lb and kg"):
        lifting_own.read_copy(copy)
    assert SS.stamp_conflict(stamp, [bad]) == bad.problems[0]
    assert not SS.stamp_conflict(stamp, [])
    for change in ({"id": "other"}, {"name": "Other"}, {"version": 2}):
        assert not SS.stamp_conflict({**stamp, **change}, [bad])
    # Old list declarations must be checked before the upgrade turns them into a dictionary.
    del copy["item"]["format_version"]
    assert LL.from_data(copy["item"]).problems == bad.problems


CH = {"grade": 8, "diameter": 10, "wll": 3.15}


@pytest.mark.parametrize("kind, rows, words", [
    ("chain", [], "'rows' must be a list with at least one"),
    ("chain", [{**CH, "grade": 9}], "'grade' must be 8 or 10"),
    ("chain", [{**CH, "grade": True}], "'grade' must be 8 or 10"),
    ("chain", [{"diameter": 10, "wll": 3.15}], "'grade' must be 8 or 10"),
    ("chain", [{**CH, "diameter": 3}], "'diameter' must be a number from 4 to 60 mm"),
    ("chain", [{**CH, "diameter": "10"}], "'diameter' must be"),
    ("chain", [{"grade": 8, "wll": 3.15}], "'diameter' must be"),
    ("chain", [{**CH, "wll": 0}], "'wll' must be a number above 0"),
    ("chain", [{**CH, "wll": 3150}], "'wll' must be a number above 0"),
    ("chain", [{**CH, "wll": 315}], "cannot be right for a grade 8 chain of 10 mm (about 3.2 t). Is it in kg?"),
    ("chain", [CH, {**CH, "wll": 3}], "10 mm grade 8 is in the table twice"),
    ("chain", [{**CH, "wll2": 3}], "'wll2' (the WLL of a sling with 2 legs) must be a number from 1 to 2 ×"),
    ("chain", [{**CH, "wll4": 12}], "'wll4' (the WLL of a sling with 3 or 4 legs) must be a number from 1 to 3 ×"),
    ("chain", [{**CH, "wll2": "4"}], "'wll2'"),
    ("chain", [{**CH, "colour": "purple"}], "'colour' must be"),
    ("chain", [{**CH, "colour": None}], "'colour' must be"),
    ("chain", [{**CH, "default": True}, {**CH, "diameter": 13, "wll": 5.3, "default": True}], "only one row can be"),
    ("wire_rope", [{"diameter": 2, "wll": 0.1}], "'diameter' must be a number from 4 to 200 mm"),
    ("wire_rope", [{"diameter": 16, "wll": 40}], "cannot be right for a wire rope of 16 mm"),
    ("wire_rope", [{"diameter": 16, "wll": 2.7}, {"diameter": 16, "wll": 3}], "16 mm is in the table twice"),
])
def test_a_broken_chain_or_rope_row_is_refused_in_words(kind, rows, words):
    d = data(**{kind: {"rows": rows, "lengths": []}})
    with pytest.raises(SS.StandardError) as e:
        SS.read(d)
    assert words in str(e.value)
    assert any(words in p for p in LL.validate(d).problems)


def test_more_than_the_steel_usually_carries_is_a_warning_not_a_refusal():
    w = SS.read(data(chain={"rows": [{**CH, "wll": 4}]})).warnings
    assert len(w) == 1 and "10 mm grade 8 at 4 t" in w[0] and "certificate" in w[0]
    # the read EN 818-4 grade 8 and a maker's grade 10 table, to their largest sizes: nothing to warn of
    g10 = {7: 1.9, 8: 2.5, 10: 4, 13: 6.7, 16: 10, 19: 14, 20: 16, 22: 19, 26: 26.5}
    rows = [{"grade": 8, "diameter": d, "wll": w} for d, w, _m in LG.CHAIN_LEGS]
    rows += [{"grade": 10, "diameter": d, "wll": w} for d, w in g10.items()]
    assert SS.read(data(chain={"rows": rows})).warnings == []


# --- the built-in sizes: what the app always had ------------------------------------------------------------------------------

def test_the_built_in_rows_are_the_apps_own_sizes():
    b = SS.the_builtin()
    assert [(r.diameter, r.wll) for r in b.rows["chain"] if r.grade == 8] == [(d, w) for d, w, _m in LG.CHAIN_LEGS]
    assert [(r.diameter, r.wll) for r in b.rows["chain"] if r.grade == 10] == [(d, w) for d, w, _m in LG.CHAIN10]
    assert [(r.diameter, r.wll) for r in b.rows["wire_rope"]] == [(d, w) for d, w, _m in LG.WIRE]
    assert SS.problems({**b.to_data(), "version": 1}) == [] and SS.warnings_of(b) == []


def test_a_built_in_size_gives_the_leg_an_app_without_tables_would_have():
    b = SS.the_builtin()
    n = {"id": "n2", "kind": "chain", "grade": 10, "diameter": 8, "wll": 2.6, "wll2": 3.0, "colour": "blue", "length": 2.0,
         "std": {"id": "x", "name": "X", "version": 1}, "shorten_links": 1}
    out = SS.stamp_row(n, "chain", b.row_like("chain", {"grade": 8, "diameter": 13}), b)
    assert out == {"id": "n2", "kind": "chain", "grade": 8, "diameter": 13, "length": 2.0, "shorten_links": 1}
    out = SS.stamp_row({"kind": "wire", "length": 3.0}, "wire", b.row_like("wire", {"diameter": 20}), b)
    assert out == {"kind": "wire", "diameter": 20, "length": 3.0}


def test_a_new_table_does_not_call_the_built_in_chains_its_own():
    assert set(SS.new("My slings").rows) == {"round_sling", "web_sling"}
    assert set(SS.new("Copy", std()).rows) == {"chain", "wire_rope"}
    s = SS.read({**data(), "slings": {"chain": TABLE["slings"]["chain"]}})
    assert SS.for_kind(s, "chain") is s and SS.for_kind(s, "wire").builtin and SS.for_kind(s, "web_sling").builtin


# --- the stamp --------------------------------------------------------------------------------------------------------------

def test_the_stamp_writes_the_row_and_its_table():
    s = std()
    out = SS.stamp_row({"kind": "chain", "grade": 8, "diameter": 10, "length": 2.0}, "chain",
                       s.row_like("chain", {"grade": 10, "diameter": 10}), s, 4.0)
    assert out == {"kind": "chain", "grade": 10, "diameter": 10, "wll": 4.0, "wll2": 5.6, "wll4": 8.4, "colour": "blue",
                   "length": 4.0, "std": {"id": "example-0657e", "name": "Example Lifting Ltd slings", "version": 1}}
    small = SS.stamp_row(out, "chain", s.row_like("chain", {"diameter": 6}), s)       # nothing of the old row stays
    assert "wll2" not in small and "colour" not in small and small["wll"] == 1.12
    assert abs(small["mass_per_m"] - 0.8) < 0.06                    # a size the app has no mass for (a maker's: 0.76)
    assert LS.numbers(small).mass > 0
    rope = SS.stamp_row({"kind": "wire", "length": 3.0}, "wire", s.row_like("wire", {"diameter": 14}), s)
    nm = LS.numbers(rope)
    assert not nm.problems and nm.wll == 2120 and abs(nm.diameter - 0.014) < 1e-12 and nm.mass_per_m == 0.78


def test_a_newer_table_is_found_by_the_size_not_the_wll():
    s = std()
    n = SS.stamp_row({"kind": "chain", "length": 2.0}, "chain", s.row_like("chain", {"diameter": 10}), s)
    d = data()
    d["version"] = 2
    same = SS.read(d)
    assert SS.newer(n, [s, same]) is None                           # another version, the same row
    d["slings"]["chain"]["rows"][2]["wll"] = 3.0
    d["slings"]["chain"]["rows"][2]["wll2"] = 4.2
    assert SS.newer(n, [s, SS.read(d)]).version == 2
    del d["slings"]["chain"]["rows"][2]
    assert SS.newer(n, [s, SS.read(d)]).version == 2                # the size left the table: said too


# --- the rating -------------------------------------------------------------------------------------------------------------

def legs(n, **numbers):
    g = LS.Graph()
    hook = g.add("crane_hook", wll=200.0)
    for k in range(n):
        leg = g.add("chain" if "grade" in numbers else "wire", length=3.0, **numbers)
        g.link(hook, leg)
        g.link(leg, g.add("lift_point", name=chr(65 + k)))
    return g


@pytest.mark.parametrize("n, beta, factor", [(1, 0, 1.0), (2, 40, 1.4), (2, 55, 1.0), (4, 40, 1.532)])
def test_a_leg_without_a_table_is_rated_as_ever(n, beta, factor):
    for num, w in (({"grade": 8, "diameter": 10}, 3150), ({"grade": 10, "diameter": 13}, 6620), ({"diameter": 16}, 2700)):
        r = LS.rate(legs(n, **num), beta)
        assert r.rating == pytest.approx(factor * w, rel=1e-3) and "your table" not in r.words


def test_a_sling_is_never_rated_above_its_tag():
    row = {"grade": 8, "diameter": 10, "wll": 3.15}
    free = LS.rate(legs(2, **row), 40)
    tag = LS.rate(legs(2, **row, wll2=4.25), 40)
    assert free.rating == pytest.approx(4410) and tag.rating == pytest.approx(4250)
    assert "as your table marks it" in tag.words and "as your table" not in free.words
    assert max(r.use for r in tag.rows if r.use) == pytest.approx(1.0)
    assert LS.rate(legs(2, **row, wll2=4.25), 55).rating == pytest.approx(3150)      # steeper: the rule's, lower already
    assert LS.rate(legs(2, **row, wll2=6.0), 40).rating == pytest.approx(4410)       # a tag never raises it
    assert LS.rate(legs(1, **row, wll2=4.25), 0).rating == pytest.approx(3150)       # one leg: its own WLL
    assert LS.rate(legs(4, **row, wll4=3.5), 40).rating == pytest.approx(3500)
    assert LS.rate(legs(4, **row, wll4=6.7), 40, multi="equalised").rating == pytest.approx(6615)
    assert LS.rate(legs(4, **row, wll4=6.0), 40, multi="equalised").rating == pytest.approx(6000)


# --- drawn --------------------------------------------------------------------------------------------------------------------

def test_a_stamped_chain_round_a_part_has_its_link_size():
    s = std()
    n = SS.stamp_row({"kind": "chain", "length": 4.0}, "chain", s.row_like("chain", {"diameter": 13}), s)
    sl = LW.sling_of(n)
    assert abs(sl.diameter - 0.013) < 1e-12 and sl.wll == 5300 and sl.colour == ""       # the tag's colour is no chain's


def test_the_gear_list_names_the_table():
    s = std()
    n = SS.stamp_row({"kind": "chain"}, "chain", s.row_like("chain", {"diameter": 13}), s)
    assert GLL.label("chain", n) == "Chain leg 13 mm grade 8 – Example Lifting Ltd slings"
    assert GLL.label("chain", {"diameter": 13, "grade": 8}) == "Chain leg 13 mm"
    n = SS.stamp_row({"kind": "wire"}, "wire", s.row_like("wire", {"diameter": 20}), s)
    assert GLL.label("wire", n).endswith("20 mm – Example Lifting Ltd slings")


def test_the_lists_words():
    s = std()
    assert [t for _r, t in SS.choices("chain", s)] == ["6 mm · grade 8 · 1.12 t · small", "10 mm · grade 8 · 3.15 t",
                                                       "13 mm · grade 8 · 5.3 t", "10 mm · grade 10 · 4 t"]
    assert [t for _r, t in SS.choices("wire", s)] == ["14 mm · 2.12 t", "20 mm · 4.35 t"]
    assert s.default_row("chain").diameter == 10 and s.default_row("wire").diameter == 14      # nearest 2 t


# --- the window's draft --------------------------------------------------------------------------------------------------------

def test_the_draft_starts_fills_and_changes_chains(tmp_path):
    d = SD.new_draft("Chains")
    d.select(kind="chain")
    assert d.rows() == [] and d.steel and d.field("grade") == 8 and not d.dirty
    r = d.add_row()
    assert (r.grade, r.diameter, r.wll, r.wll2, r.wll4) == (8, 10, 3.15, 4.25, 6.7)
    d.set_field("colour", "red")
    r2 = d.add_row()
    assert (r2.diameter, r2.wll, r2.colour) == (13, 5.3, "red") and d.row() is r2
    d.set_field("grade", 10)
    d.set_field("wll", 6.7)
    for k in ("wll2", "wll4"):
        d.set_field(k, 0)
    d.select(index=0)
    d.set_field("diameter", 16)
    assert d.bad_rows() == set() and d.row().diameter == 16           # sorted by grade and size, still the picked one
    d.set_field("wll", 8.0)
    d.set_field("wll2", 11.2)
    d.set_field("wll4", 17)
    d.set_field("default", True)
    with pytest.raises(SD.DraftError, match="rows already"):
        d.fill()
    d.select(kind="wire_rope")
    d.fill()
    assert [r.diameter for r in d.rows()] == [d_ for d_, _w, _m in LG.WIRE] and d.lengths_text()
    assert d.problems() == []
    path = d.save(str(tmp_path))
    back = SD.from_standard(SS.read(json.load(open(path, encoding="utf-8")), "mine", path))
    assert back.rows("chain") == d.rows("chain") and back.rows("wire_rope") == d.rows("wire_rope") and not back.dirty


def test_the_draft_adds_every_usual_size_and_goes_on_above_them():
    d = SD.new_draft()
    for kind in ("chain", "wire_rope"):
        d.select(kind=kind)
        for _ in range(12):
            d.add_row()
        assert d.problems() == [] and d.bad_rows() == set()
        assert d.rows()[-1].diameter > SS.usual_rows(kind)[-1].diameter


def test_the_draft_marks_a_size_twice_and_a_wrong_wll():
    d = SD.new_draft()
    d.select(kind="chain")
    d.fill()
    d.select(index=0)
    d.set_field("diameter", 8)
    assert len(d.bad_rows()) == 2 and any("row 2: 8 mm grade 8 is in the table twice" in p for p in d.problems())
    d.remove_row()
    d.set_field("wll", 200)
    assert any("Is it in kg?" in p for p in d.problems())
