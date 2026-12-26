"""Task 0547: the printed plan's gear list – names without codes, one row per kind of item with repeats counted, the
use % of the window's rating, the weakest marked, over 100 % red, a set with a problem, a long set on page 2."""

from __future__ import annotations

import re
import zlib

from fresing_render.core import lifting_gear_list as GL
from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_sheet as SH


def _row(gr, label):
    return next(i for i in gr.items if i.label.startswith(label))


def test_four_leg_card_counts_repeats():
    g = LS.template("4 legs")
    gr = GL.gear(g, 30.0, 1100.0)
    assert gr.name == "4-leg chain set"
    assert _row(gr, "Chain leg").count == 4 and _row(gr, "Bow shackle").count == 4
    assert all(i.kind != "crane_hook" for i in gr.items)      # task 0690: the crane's own hook is not gear
    legs = _row(gr, "Chain leg")
    assert legs.wll == 3150.0 and 0.0 < legs.use < 1.0 and legs.weakest
    assert sum(1 for i in gr.items if i.weakest) == 1
    rows = GL.rows(gr)
    assert any(r[0].endswith("(weakest)") and r[3] == "4" for r in rows)
    assert GL.marks(gr).count("weakest") == 1 and "bad" not in GL.marks(gr)


def test_spreader_and_hoist_sets():
    sp = GL.gear(LS.template("spreader"), 30.0, 1100.0)
    assert sp.name.startswith("Spreader set") and _row(sp, "Spreader").count == 1
    hs = GL.gear(LS.template("hoist"), 30.0, 1100.0)
    assert _row(hs, "Chain hoist").wll == 5000.0 and hs.name.startswith("Hoist set")


def test_names_never_hold_a_code_or_a_path():
    for bad in ("builtin:CH8-2L-10", "own:12", "C:\\Users\\me\\Sets\\Two legs.json", "/home/x/sets/2 legs.json"):
        g = LS.template("2 legs")
        g.extra["name"] = bad
        n = GL.gear(g, 30.0, None).name
        assert "builtin" not in n and "/" not in n and "\\" not in n and ":" not in n and n
    g = LS.template("2 legs")
    g.extra["name"] = "Two legs, IBC"
    assert GL.gear(g).name == "Two legs, IBC"
    for c in ("1 leg", "2 legs", "4 legs", "spreader", "hoist", "frame on 2 legs"):
        gr = GL.gear(LS.template(c), 30.0, 1000.0)
        for r in GL.rows(gr) + [[gr.name, GL.words(gr)]]:
            assert not any("builtin:" in str(x) or "/" in str(x) for x in r), r


def test_over_100_percent_is_red_and_a_problem_has_no_use():
    gr = GL.gear(LS.template("4 legs"), 30.0, 20000.0)       # far over the rating
    assert "bad" in GL.marks(gr) and _row(gr, "Chain leg").use > 1.0
    assert GL.use_text(1.234) == "123 %" and GL.use_text(None) == "–"
    g = LS.template("2 legs")
    bad = GL.gear(g, 80.0, 1000.0)                           # a leg beyond 60 degrees is not rated
    assert bad.problem and all(i.use is None for i in bad.items)
    assert all(r[2] == "–" for r in GL.rows(bad))
    empty = GL.gear(LS.Graph(), 30.0, 1000.0)
    assert empty.items == [] and GL.words(empty, "not rigged") == "not rigged"


def test_words_name_the_set_and_what_is_in_it():
    gr = GL.gear(LS.template("4 legs"), 30.0, 1100.0)
    w = GL.words(gr)
    assert w.startswith("4-leg chain set – ") and "items" in w and "kg" in w


def _text(pdf_bytes: bytes) -> str:
    out = []
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", pdf_bytes, re.S):
        try:
            out.append(zlib.decompress(m.group(1)).decode("latin-1"))
        except zlib.error:
            out.append(m.group(1).decode("latin-1"))
    return "\n".join(out)


def _words(data: bytes) -> str:
    # text as drawn: hex strings of UTF-16 or plain – read what the page writes, either way
    t = _text(data)
    got = []
    for m in re.finditer(r"<([0-9A-Fa-f]+)>\s*Tj|\((.*?)(?<!\\)\)\s*Tj", t):
        if m.group(1):
            b = bytes.fromhex(m.group(1))
            got.append(b.decode("utf-16-be", "ignore") if b[:2] == b"\xfe\xff" or b.count(0) > len(b) / 3 else b.decode("latin-1"))
        else:
            got.append(m.group(2))
    return "\n".join(got).replace("\\(", "(").replace("\\)", ")")


def test_the_sheet_prints_the_name_and_the_table(monkeypatch):
    gr = GL.gear(LS.template("4 legs"), 30.0, 1100.0)
    info = SH.Info(title="Lift plan – IBC", rigging=GL.words(gr), gear=gr)
    data = SH.sheet_pdf(info, [], "A4")
    text = _words(data)
    assert "Lifting gear" in text and "4-leg chain set" in text and "Chain leg 10 mm" in text and "weakest" in text
    assert "builtin:" not in text
    assert data.startswith(b"%PDF")


def test_a_long_set_continues_on_page_two_with_the_head_repeated():
    g = LS.Graph()
    top = g.add("crane_hook", wll=10.0)
    for k in range(40):                                       # 40 different kinds of leg: 40 rows
        leg = g.add("chain", diameter=6 + k * 0.5, length=2.0, grade=8, wll=1.0 + k)
        g.link(top, leg)
    gr = GL.gear(g, 30.0, None)
    assert len(gr.items) > 30
    info = SH.Info(title="Lift plan – long", gear=gr)
    data = SH.sheet_pdf(info, [], "A4")
    pages = len(re.findall(rb"/Type\s*/Page[^s]", data))
    assert pages >= 2
    text = _words(data)
    assert text.count("Use") >= 2 and "(continued)" in text


def test_a_set_name_with_a_colon_keeps_its_words():
    """Task 0690 (0667 gear 0547 #1): only the library's own codes lose their prefix, never "Skid: 4 legs"."""
    for given, shown in (("Skid: 4 legs", "Skid: 4 legs"), ("AT-40: tandem", "AT-40: tandem"), ("Job12:west", "Job12:west"),
                         ("builtin:CH8-2L-10", "CH8-2L-10"), ("own:12", "12"), ("project:Two legs", "Two legs")):
        assert GL.clean(given) == shown, given


def test_one_item_is_not_items_and_the_crane_hook_is_not_counted():
    """Task 0690 (0547 #2, #3): "1 item", and nine pieces of gear are nine items, not ten."""
    g = LS.template("4 legs")
    gr = GL.gear(g, 30.0, 1100.0)
    n = sum(i.count for i in gr.items)
    assert n == sum(1 for x in g.nodes if x.get("kind") not in GL.SKIP and x.get("kind") != "crane_hook")
    assert f"– {n} items" in GL.words(gr)
    one = GL.Gear(name="Hook only", items=[GL.Item("hoist_hook", "Hoist hook", None, 1, None, 0.0, False)])
    assert GL.words(one) == "Hook only – 1 item"


def test_a_chain_name_keeps_millimetres_in_imperial():
    """Task 0690 (0547 #4): a product's name keeps its size in mm whatever the user's units."""
    from fresing_render.core import units
    old = units.current()
    units.set_current(units.IMPERIAL_CHOICE)
    try:
        assert GL.label("chain", {"diameter": 10}) == "Chain leg 10 mm"
    finally:
        units.set_current(old)
