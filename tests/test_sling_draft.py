"""The sling table being made (task 0657c, ``core/sling_draft.py``): rows, lengths, refusals in words, the Default tick,
the version raised at every save, a read-only folder said so – no Blender."""

import json
import os
import stat

import pytest

from fresing_render.core import lifting_library as LL
from fresing_render.core import sling_draft as SD
from fresing_render.core import sling_standard as SS


def _draft(name="Example Lifting Ltd slings"):
    return SD.new_draft(name)


def test_a_new_draft_starts_from_en_and_is_fresh():
    d = _draft()
    assert d.fresh and d.std.version == 1 and d.next_version() == 1
    assert [r.wll for r in d.rows()] == [r.wll for r in SS.the_builtin().rows["round_sling"]]
    assert d.problems() == []
    assert d.std.id != SS.BUILTIN_ID


def test_the_draft_is_a_copy_the_builtin_stays_as_it_was():
    d = _draft()
    d.select(index=1)
    d.set_field("colour", "#112233")
    assert SS.the_builtin().rows["round_sling"][1].colour != "#112233"


def test_changing_a_wll_puts_the_row_in_its_place_and_keeps_it_picked():
    d = _draft()
    d.select(index=0)
    d.set_field("wll", 2.5)
    wlls = [r.wll for r in d.rows()]
    assert wlls == sorted(wlls)
    assert d.row().wll == 2.5 and d.sel == wlls.index(2.5)


def test_add_and_remove_a_row():
    d = _draft()
    n = len(d.rows())
    r = d.add_row()
    assert len(d.rows()) == n + 1 and d.row() is r
    assert all(x.wll != r.wll for x in d.rows() if x is not r)
    assert r.colour == SS.en_colour(r.wll)
    d.remove_row()
    assert len(d.rows()) == n


def test_remove_with_no_row_says_so():
    d = _draft()
    d.rows().clear()
    with pytest.raises(SD.DraftError, match="Pick the row"):
        d.remove_row()


def test_a_table_holds_at_most_forty_rows():
    d = _draft()
    with pytest.raises(SD.DraftError, match="at most 40"):
        for _ in range(60):
            d.add_row()


def test_the_default_tick_stays_on_one_row_per_kind():
    d = _draft()
    d.select(index=1)
    d.set_field("default", True)
    d.select(index=3)
    d.set_field("default", True)
    assert [r.default for r in d.rows()].count(True) == 1 and d.row().default
    d.select(kind="web_sling")
    d.set_field("default", True)
    d.select(kind="round_sling")
    assert d.row().default or any(r.default for r in d.rows())     # the web tick did not clear the round one


def test_stripes_minus_one_is_one_per_tonne():
    d = _draft()
    d.select(kind="web_sling", index=0)
    d.set_field("stripes", 3)
    assert d.row().stripes == 3 and d.field("stripes") == 3
    d.set_field("stripes", SD.AUTO)
    assert d.row().stripes is None and d.field("stripes") == SD.AUTO


def test_lengths_read_and_a_text_that_does_not_read_is_kept_and_refused():
    assert SD.read_lengths("1, 1.5, 2 3") == [1, 1.5, 2, 3]
    assert SD.read_lengths("1,5; 2") == [1.5, 2]
    with pytest.raises(SD.DraftError, match="'abc' is not a length"):
        SD.read_lengths("1, abc")
    d = _draft()
    d.set_lengths_text("2, 4, 1")
    assert d.std.lengths["round_sling"] == [1, 2, 4]
    d.set_lengths_text("2, x")
    assert d.lengths_text() == "2, x"                    # kept as typed
    assert any("'x' is not a length" in p for p in d.problems())
    d.set_lengths_text("2, 3")
    assert d.length_error() == "" and d.std.lengths["round_sling"] == [2, 3]


@pytest.mark.parametrize("field,value,words", [
    ("colour", "greenish", "'colour' must be an EN 1492 name"),
    ("width", 2000.0, "'width' must be a number from 5 to 1000"),
    ("thickness", 0.0, "'thickness' must be a number from 1 to 100"),
    ("wll", -1.0, "'wll' must be a number above 0"),
    ("stripes", 99, "'stripes' must be a whole number"),
])
def test_a_wrong_field_is_refused_in_words_and_the_row_is_marked(field, value, words):
    d = _draft()
    d.select(index=2)
    d.set_field(field, value)
    assert any(words in p for p in d.problems()), d.problems()
    assert d.sel in d.bad_rows() or field == "wll"
    with pytest.raises(SD.DraftError, match="Not saved"):
        d.save("/nonexistent-folder-for-this-test")


def test_a_wll_twice_is_refused_and_both_rows_are_marked():
    d = _draft()
    d.select(index=1)
    d.set_field("wll", d.rows()[0].wll)
    assert any("twice" in p for p in d.problems())
    assert {0, 1} <= d.bad_rows()


def test_no_name_and_no_row_are_refused():
    d = _draft(" ")
    assert "Give the table a name." in d.problems()
    d = _draft()
    d.rows("round_sling").clear()
    d.rows("web_sling").clear()
    assert any("at least one row" in p for p in d.problems())


def test_a_colour_that_is_not_ens_gets_a_warning_not_a_refusal():
    d = _draft()
    d.select(index=[r.wll for r in d.rows()].index(2.0))
    d.set_field("colour", "#00A000")
    assert d.problems() == []
    assert any("2 t" in w and "EN 1492" in w for w in d.warnings())


def test_save_writes_the_item_and_reads_back_the_same_table(tmp_path):
    d = _draft()
    d.select(index=1)
    d.set_field("colour", "#1E88E5")
    d.set_field("label", "2 t blue")
    d.set_field("default", True)
    d.set_lengths_text("1, 2, 3")
    path = d.save(str(tmp_path))
    assert os.path.isfile(path) and not d.fresh and d.std.version == 1
    data = json.load(open(path, encoding="utf-8"))
    back = SS.read(data, "mine", path)
    assert back.id == d.std.id and back.name == d.std.name and back.version == 1
    assert back.rows["round_sling"][1].colour == "#1E88E5" and back.rows["round_sling"][1].default
    assert back.lengths["round_sling"] == [1, 2, 3]
    assert [r.to_data() for r in back.rows["web_sling"]] == [r.to_data() for r in d.rows("web_sling")]
    item = LL.read_item(path)                                     # the library takes it too
    assert item.kind == SS.KIND and not item.problems


def test_every_save_raises_the_version_and_keeps_the_id(tmp_path):
    d = _draft()
    d.save(str(tmp_path))
    first = d.std.id
    d.std.rows["round_sling"][0].width = 50.0
    d.save(str(tmp_path))
    assert d.std.version == 2 and d.std.id == first
    again = SD.from_standard(SS.read(json.load(open(d.std.path, encoding="utf-8"))))
    assert again.next_version() == 3
    again.save(str(tmp_path))
    assert json.load(open(d.std.path, encoding="utf-8"))["version"] == 3


def test_a_kind_with_no_rows_is_left_out_of_the_file(tmp_path):
    d = _draft()
    d.rows("web_sling").clear()
    path = d.save(str(tmp_path))
    assert list(json.load(open(path, encoding="utf-8"))["slings"]) == ["round_sling"]


@pytest.mark.skipif(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                    reason="a read-only folder is only read-only to a user who is not root")
def test_a_read_only_folder_is_said_so(tmp_path):
    ro = tmp_path / "Company"
    ro.mkdir()
    ro.chmod(stat.S_IRUSR | stat.S_IXUSR)
    try:
        with pytest.raises(SD.DraftError, match="read-only"):
            _draft().save(str(ro))
    finally:
        ro.chmod(stat.S_IRWXU)


def test_a_folder_that_cannot_be_written_is_said_so_when_the_check_says_no(tmp_path, monkeypatch):
    monkeypatch.setattr(SD.L, "writable", lambda p: False)       # root can write anywhere: the check's answer stands in
    with pytest.raises(SD.DraftError, match=r"cannot be written to \(it is read-only\)"):
        _draft().save(str(tmp_path))
    assert list(tmp_path.iterdir()) == []


def test_no_folder_says_where_to_add_one():
    with pytest.raises(SD.DraftError, match="Fresing Settings > Locations"):
        _draft().save("")
