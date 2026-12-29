"""Task 0479 (Lifting G1): library format 1.1 – rigging sets saved as graphs at Mine / Department / Company, the new
gear kinds, the first set of size classes as SAMPLE built-ins; 1.0 files still read, a 1.1 file in a 1.0 app gets the
usual newer-format words."""

import json
import os

import pytest

from fresing_render.core import lifting_gear as LG
from fresing_render.core import lifting_library as LL
from fresing_render.core import lifting_set as LS


@pytest.mark.parametrize("level", ["Mine", "Department", "Company"])
def test_a_set_is_saved_as_1_1_and_listed_back(tmp_path, level):
    folder = str(tmp_path / level)
    g = LS.template("4 legs", shackle=4.75)
    g.node("n1")["pos"] = [3.5, -1.0]
    w = LL.write_set(g, "Skid set 4 legs", folder, builtin_folder=None)
    data = json.load(open(w.path, encoding="utf-8"))
    assert data["kind"] == "rigging_set" and data["format_version"] == "1.1"
    items = LL.list_items(folder, builtin_folder=None)
    assert len(items) == 1 and items[0].ok and items[0].kind == "rigging_set"
    back = LL.graph_of(items[0])
    assert back.data() == g.data()                         # canvas places too
    assert LG.is_gear(items[0])
    assert LG.find_in_catalogue(items[0].folder, items)


def test_a_bad_set_is_refused_with_its_reasons(tmp_path):
    g = LS.template("2 legs")
    g.link("n3", "n2")                                     # a loop
    with pytest.raises(LL.LibraryError, match="loop"):
        LL.write_set(g, "Bad", str(tmp_path), builtin_folder=None)
    item = LL.from_data(LL.new_item("rigging_set", "", "No graph", rigging={}))
    assert not item.ok and "graph" in item.problems[0]


def test_a_set_with_two_starts_is_kept_by_the_library():
    g = LS.template("1 leg")
    h = g.add("hoist_hook")
    leg = g.add("round_sling", wll=2, length=2)
    e = g.add("lift_point")
    g.link(h, leg), g.link(leg, e)
    item = LL.from_data(LL.new_item("rigging_set", "", "Tandem", rigging={"graph": g.data()}))
    assert item.ok                                         # the format holds it; the solver says "a later version"


def test_a_1_0_file_still_reads_and_is_written_as_1_0(tmp_path):
    d = next(i.data for i in LG.builtins() if i.data["kind"] == "sling")
    assert d["format_version"] == "1.0"
    item = LL.from_data(json.loads(json.dumps(d)))
    assert item.ok and not item.notes
    d2 = dict(d, sample=False, name="My sling", **{"class": "X"})
    d2.pop("derived_from", None)
    w = LL.write_item(d2, str(tmp_path), builtin_folder=None)
    assert json.load(open(w.path, encoding="utf-8"))["format_version"] == "1.0"


def test_a_1_1_file_in_a_1_0_app_gets_the_newer_words(monkeypatch):
    """What an app that reads 1.0 does with a 1.1 rigging set: the newer-format note, the kind shown as 'other' –
    and the gear window's list leaves it out."""
    g = LS.template("2 legs")
    data = LL.new_item("rigging_set", "", "Set", rigging={"graph": g.data()})
    data["format_version"] = LL.version_for(data)
    monkeypatch.setattr(LL, "READS", "1.0")
    monkeypatch.setattr(LL, "KINDS", tuple(k for k in LL.KINDS if k not in LL.KINDS_1_1))
    item = LL.from_data(data)
    words = " ".join(item.notes)
    assert "Made with a newer Fresing Render (format 1.1)" in words
    assert "not one the app knows yet" in words


def test_a_newer_minor_still_reads_here():
    g = LS.template("1 leg")
    data = LL.new_item("rigging_set", "", "Set", rigging={"graph": g.data()}, format_version="1.7")
    item = LL.from_data(data)
    assert item.ok and any("format 1.7" in n for n in item.notes)


def test_the_first_set_of_size_classes():
    items = LG.catalogue()
    data = [i.data for i in items]
    assert all(i.ok for i in items), [p for i in items for p in i.problems][:3]
    assert all(d.get("sample") is True for d in data)
    classes = {d["class"] for d in data}
    for w in LG.SHACKLES_1_1:
        for c in ("SHBS", "SHBW", "SHDS", "SHDW"):
            assert f"{c}-{w:g}" in classes
    assert min(LG.SHACKLES_1_1) == 0.5 and max(LG.SHACKLES_1_1) == 55
    for d in LG.FITTING_SIZES:
        assert f"ML8-{d}" in classes and f"QS8-{d}" in classes and f"ML10-{d}" in classes
    assert min(LG.FITTING_SIZES) == 7 and max(LG.FITTING_SIZES) == 22
    assert "EB-M8" in classes and "EB-M48" in classes and "SP-M20" in classes
    assert {"CH-0.5", "CH-20", "LH-0.75", "LH-6", "BC-1", "BC-10"} <= classes
    kinds = {d["kind"] for d in data}
    assert set(LL.KINDS_1_1) - {"rigging_set", "a_frame"} <= kinds       # (an A-frame is a crane: 0858b)
    assert all(d["format_version"] == LL.version_for(d) for d in data if d["kind"] in LL.KINDS_1_1)
    assert len({i.path for i in items if i.path}) == len([i for i in items if i.path])   # no class twice


def test_master_link_and_quad_set_rate_with_their_legs():
    ml = next(i for i in LG.catalogue() if i.data["class"] == "ML8-10")
    qs = next(i for i in LG.catalogue() if i.data["class"] == "QS8-10")
    assert LL.wll_of(ml) == pytest.approx(1.4 * 3150.0, rel=0.01)
    assert LL.wll_of(qs) == pytest.approx(2.1 * 3150.0, rel=0.01)


def test_today_s_builtins_are_unchanged():
    data = [i.data for i in LG.builtins()]
    assert all(d["format_version"] == "1.0" for d in data)
    assert {d["kind"] for d in data} == {"sling", "shackle", "spreader_beam", "lifting_frame"}


def test_the_sample_files_are_invented():
    for d in LG.catalogue_data():
        assert "invented" in d.get("source", "") and any(t in d.get("source", "") for t in ("0479", "0858g"))
        assert not any(w in json.dumps(d).lower() for w in ("crosby", "green pin", "van beest", "yale", "kito"))
    assert os.path.basename(LL.BUILTIN_DIR)
