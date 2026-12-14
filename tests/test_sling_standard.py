"""Task 0657 (prep prototype): a company's own sling colours and sizes – the table, its checks, the stamp in a node,
and every reader taking the stamped values (wrap core, shapes, pictures, Rigging's gear)."""

import copy
import json

import pytest

from fresing_render.core import gear_points as GP
from fresing_render.core import lifting_gear as LG
from fresing_render.core import lifting_library as LL
from fresing_render.core import lifting_pictures as LP
from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_shapes as SH
from fresing_render.core import lifting_wrap as LW
from fresing_render.core import sling_standard as SS

EXAMPLE = {
    "format": "fresing-lifting-equipment", "format_version": "1.1", "kind": "sling_standard", "class": "",
    "name": "Example Lifting Ltd slings", "id": "example-0657", "version": 2, "units": {"mass": "t", "length": "m"},
    "source": "invented example (task 0657 prep)",
    "slings": {
        "round_sling": {"rows": [{"wll": 1, "colour": "violet", "width": 40, "thickness": 6},
                                 {"wll": 2, "colour": "green", "width": 55, "thickness": 8},
                                 {"wll": 3.2, "colour": "#1E88E5", "width": 62, "thickness": 9, "label": "3.2 t blue"},
                                 {"wll": 5, "colour": "red", "width": 80, "thickness": 11}],
                        "lengths": [1, 2, 3, 4, 6]},
        "web_sling": {"rows": [{"wll": 2, "colour": "#2E7D32", "width": 50, "thickness": 7, "eye": 300, "stripes": 2},
                               {"wll": 4, "colour": "grey", "width": 100, "thickness": 7}],
                      "lengths": [1, 2, 3]}},
}


def std():
    return SS.read(copy.deepcopy(EXAMPLE), level="company", path="/lib/Example/Example.json")


def test_builtin_is_todays_en_code():
    b = SS.the_builtin()
    assert [(r.wll, r.colour) for r in b.rows["round_sling"]] == list(LG.ROUND_COLOURS)
    assert [(r.wll, r.width, r.colour) for r in b.rows["web_sling"]] == [(w, x, c) for w, x, c in LG.WEB_SLINGS]
    r = b.row("round_sling", 3.0)
    assert (r.width, r.thickness) == LG.ROUND_LAY[2][1:3]


def test_example_reads_sorted_with_its_warning():
    s = std()
    assert s.version == 2 and s.level == "company"
    assert [r.wll for r in s.rows["round_sling"]] == [1.0, 2.0, 3.2, 5.0]
    assert s.lengths["web_sling"] == [1.0, 2.0, 3.0]
    assert s.warnings == []             # 3.2 t is no EN step: its blue warns nobody
    d = copy.deepcopy(EXAMPLE)
    d["slings"]["round_sling"]["rows"][1]["colour"] = "yellow"       # 2 t yellow: EN's 3 t colour
    w = SS.read(d).warnings
    assert len(w) == 1 and "2 t is yellow" in w[0] and "green" in w[0]


@pytest.mark.parametrize("change, words", [
    (lambda d: d["slings"].pop("round_sling") and d["slings"].pop("web_sling"), "needs 'slings'"),
    (lambda d: d["slings"].update(chain={"rows": []}), "'chain' is not a sling"),
    (lambda d: d["slings"]["round_sling"]["rows"][0].update(wll=0), "'wll' must be a number above 0"),
    (lambda d: d["slings"]["round_sling"]["rows"][1].update(wll=1), "1 t is in the table twice"),
    (lambda d: d["slings"]["round_sling"]["rows"][0].update(colour="purple"), "'colour' must be"),
    (lambda d: d["slings"]["round_sling"]["rows"][0].update(colour="#12345"), "'colour' must be"),
    (lambda d: d["slings"]["round_sling"]["rows"][0].update(width=2), "'width' must be"),
    (lambda d: d["slings"]["round_sling"]["rows"][0].update(thickness=float("nan")), "'thickness' must be"),
    (lambda d: d["slings"]["web_sling"]["rows"][0].update(stripes=2.5), "'stripes' must be"),
    (lambda d: d["slings"]["web_sling"].update(lengths=[0.1]), "'lengths' must be"),
    (lambda d: d.update(version=1.5), "'version' must be a whole number"),
])
def test_a_broken_table_is_refused_in_words(change, words):
    d = copy.deepcopy(EXAMPLE)
    change(d)
    with pytest.raises(SS.StandardError) as e:
        SS.read(d)
    assert words in str(e.value)
    item = LL.validate(d)                            # the library refuses it with the same words
    assert any(words in p for p in item.problems)


def test_the_library_reads_the_table_as_a_1_1_item():
    item = LL.validate(copy.deepcopy(EXAMPLE))
    assert not item.problems and not item.notes
    assert LL.version_for(EXAMPLE) == "1.1"


def test_colours_names_and_hex():
    assert SS.screen_hex("Green") == SS.NAMES["green"]
    assert SS.screen("#FF0000") == (1.0, 0.0, 0.0)
    lin = SS.linear("#808080")
    assert abs(lin[0] - 0.2158605) < 1e-6
    assert SS.linear("plaid") is None and SS.screen_hex(None) == ""


def test_choose_company_first_then_chosen_and_versions():
    s = std()
    mine = SS.read({**copy.deepcopy(EXAMPLE), "id": "mine-1", "name": "My slings"}, level="mine")
    newer = SS.read({**copy.deepcopy(EXAMPLE), "version": 3}, level="company")
    assert SS.choose([]).builtin
    assert SS.choose([mine, s]) is s
    assert SS.choose([mine, s, newer]) is newer
    assert SS.choose([mine, s], chosen="mine-1") is mine
    assert SS.choose([mine, s], chosen=SS.BUILTIN_ID).builtin
    assert SS.choose([mine, s], chosen="gone") is s        # a chosen table that is gone: the company's


def test_stamp_writes_the_row_and_the_table():
    n = {"id": "n3", "kind": "round_sling", "wll": 2.0, "length": 2.0}
    out = SS.stamp(n, "round_sling", 3.2, std(), length=4.0)
    assert out["wll"] == 3.2 and out["colour"] == "#1E88E5" and out["width"] == 62 and out["length"] == 4.0
    assert out["std"] == {"id": "example-0657", "name": "Example Lifting Ltd slings", "version": 2}
    assert n == {"id": "n3", "kind": "round_sling", "wll": 2.0, "length": 2.0}      # a new dict
    with pytest.raises(SS.StandardError, match="has no round sling of 2.5 t"):
        SS.stamp(n, "round_sling", 2.5, std())
    back = SS.stamp(out, "round_sling", 2.0, SS.the_builtin())                     # back to EN: no std left
    assert "std" not in back and back["colour"] == "green" and back["width"] == 50.0


def test_look_node_first_then_table_then_en():
    s = std()
    stamped = SS.stamp({"kind": "round_sling"}, "round_sling", 3.2, s)
    assert SS.look("round_sling", stamped)["colour"] == "#1E88E5"               # no table needed: the node keeps it
    assert SS.look("round_sling", {"wll": 3.2}, s)["width"] == 62
    assert SS.look("round_sling", {"wll": 2.5})["colour"] == "green"            # EN step below (finding F1)
    assert SS.look("round_sling", {"wll": 3.0})["colour"] == "yellow"


def test_newer_table_only_when_the_row_changed():
    s = std()
    node = {"kind": "round_sling", **SS.stamp({}, "round_sling", 2.0, s)}
    same = SS.read({**copy.deepcopy(EXAMPLE), "version": 3})
    assert SS.newer(node, [s, same]) is None
    d = copy.deepcopy(EXAMPLE)
    d["version"] = 4
    d["slings"]["round_sling"]["rows"][1]["colour"] = "#00A000"
    changed = SS.read(d)
    assert SS.newer(node, [s, same, changed]) is changed
    assert SS.newer({"kind": "round_sling", "wll": 2.0}, [changed]) is None    # never stamped: EN as before


def test_the_wrap_core_takes_the_stamped_sizes_and_colour():
    node = {"kind": "web_sling", "length": 2.0, **SS.stamp({}, "web_sling", 2.0, std())}
    s = LW.sling_of(node)
    assert s.colour == "#2E7D32" and abs(s.strand_width - 0.050) < 1e-9 and abs(s.thickness - 0.007) < 1e-9
    assert abs(s.eye - 0.300) < 1e-9
    plain = LW.sling_of({"kind": "web_sling", "wll": 2.0, "length": 2.0})
    assert plain.colour == "green" and abs(plain.strand_width - 0.060) < 1e-9


def test_the_shapes_draw_a_hex_colour():
    assert SH.sling_colour({"colour": "#2E7D32"}) == SS.linear("#2E7D32")
    assert SH.sling_colour({"colour": "green"}) == SH.SLING_COLOURS["green"]      # EN names as before


def test_the_picture_follows_the_stamped_colour():
    node = {"kind": "round_sling", **SS.stamp({}, "round_sling", 3.2, std())}
    assert LP.key_of("round_sling", node) == "round_sling/colour=#1e88e5"
    assert LP.key_of("round_sling", {"wll": 2.0}) == "round_sling/colour=green"     # today's key: no new pictures
    (mesh, rgb), = LP.parts_of("round_sling", node)
    assert rgb == SS.screen("#1E88E5")


def test_rigging_gear_of_a_set_takes_the_colour():
    g = LS.template("1 leg", material="round")
    leg = next(n for n in g.nodes if n["kind"] == "round_sling")
    leg.update(SS.stamp(leg, "round_sling", 3.2, std()))
    sling, _sh, _sp = GP.as_gear(g, LS.default_lookup)
    assert sling.colour == "#1E88E5"
    g2 = LS.template("1 leg", material="round")
    next(n for n in g2.nodes if n["kind"] == "round_sling")["wll"] = 2.5
    assert GP.as_gear(g2, LS.default_lookup)[0].colour == "green"               # was "" (finding F1)


def test_a_stamped_set_survives_json_and_an_old_reader():
    g = LS.template("1 leg", material="round")
    leg = next(n for n in g.nodes if n["kind"] == "round_sling")
    leg.update(SS.stamp(leg, "round_sling", 3.2, std()))
    g2 = LS.Graph.from_json(g.to_json())
    assert json.loads(g2.to_json()) == json.loads(g.to_json())
    nm = LS.numbers(next(n for n in g2.nodes if n["kind"] == "round_sling"))
    assert nm.wll == 3200.0 and not nm.problems                                # the rating ignores the look keys
