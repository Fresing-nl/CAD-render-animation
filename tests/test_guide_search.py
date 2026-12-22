"""Task 0537a: the user guide's own search – the rules (``fresing_render/core/guide_search.py``) and their JavaScript
twin in the page (``tools/guide_search.js``, run by node: the same sections in the same order for every question and
~200 made-up queries)."""

import json
import os
import random
import shutil
import subprocess
import sys

import pytest

from fresing_render.core import guide_search as GS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TOOLS = os.path.join(ROOT, "tools")
JS = os.path.join(TOOLS, "guide_search.js")
QUESTIONS = os.path.join(ROOT, "tests", "data", "guide_questions.json")
sys.path.insert(0, TOOLS)


def node() -> str:
    """node must be there (GitHub's runners have it): this test may not skip in CI."""
    path = shutil.which("node")
    if not path:
        pytest.fail("node is needed to run the guide's JavaScript search (GitHub's runners have it; on a web "
                    "machine: /opt/node22/bin)")
    return path


def entry(id, t, x="", l=3, k="", o="", p="Chapter"):
    return {"id": id, "l": l, "t": t, "p": p, "k": k, "o": o, "x": x, "img": ""}


# ---------------------------------------------------------------------------------------------- words and typos

def test_words():
    assert GS.words("G-code and X-ray") == ["gcode", "xray"]
    assert GS.words("Hoses, assemblies, press, gas") == ["hose", "assembly", "press", "gas"]
    assert GS.words("Where are my renders?") == ["render"]
    assert GS.words("Café Größe") == ["cafe", "gro", "e"]          # accents off; ß is not a letter a–z
    assert GS.words("4K – 1920×1080") == ["4k", "1920", "1080"]


def test_near_is_one_letter():
    assert GS.near("turntabel", "turntable")            # two swapped
    assert GS.near("cylnder", "cylinder")               # one missing
    assert GS.near("weather", "weathers") and GS.near("mesure", "measure")
    assert GS.near("dreag", "dread")                    # one wrong
    assert not GS.near("drag", "drag") and not GS.near("drag", "draw-chain")
    assert not GS.near("abcde", "badce")


def test_plain_text_has_no_space_before_a_full_stop():
    assert GS.plain("<p>Press <b>Render</b>. Then <code>x</code>, done</p>") == "Press Render. Then x, done"
    assert GS.plain('<p>A <img alt="a > b" src="x.png"> picture</p>') == "A picture"


# ---------------------------------------------------------------------------------------------------- the tiers

def test_tiers_and_fields_rank_in_order():
    entries = [entry("text", "Other", x="the turntable is here"),
               entry("start", "Turntables and more"),
               entry("own", "Something", o="turntable"),
               entry("title", "Turntable"),
               entry("fn", "Spinning", k="Turntable video")]
    ids = [r.id for r in GS.find(entries, "turntable")]
    assert ids == ["title", "start", "fn", "own", "text"]


def test_every_word_must_match():
    entries = [entry("a", "Camera path"), entry("b", "Camera"), entry("c", "Path")]
    assert [r.id for r in GS.find(entries, "camera path")] == ["a"]


def test_same_points_keep_the_guides_order():
    entries = [entry(f"s{i}", "Weld", l=3) for i in range(5)]
    assert [r.id for r in GS.find(entries, "weld")] == ["s0", "s1", "s2", "s3", "s4"]
    assert [r.id for r in GS.find(list(reversed(entries)), "weld")] == ["s4", "s3", "s2", "s1", "s0"]


def test_typos_only_when_exact_finds_little():
    entries = [entry("chain", "Draw a drag chain", x="drag the arrows"), entry("hose", "Drag a hose"),
               entry("draw", "Draw on the view", x="draw drawing"), entry("drug", "Drugs"),
               entry("t", "Turntable video"), entry("t2", "Turn the table")]
    res = GS.find(entries, "drag")
    assert [r.id for r in res] == ["hose", "chain"]          # "Drag a hose": more of its title typed
    # "drag" has exact hits: never the typo tier – nothing for "draw", nothing marked "draw"
    assert all(not r.typo and "draw" not in r.marked for r in res) and "draw" not in [r.id for r in res]
    # only 2 entries with "drag": below the gate (3) the typo tier is asked, but "drag" (4 letters) is too short for it
    assert GS.TYPO_GATE == 3 and GS.TYPO_MIN == 5
    res = GS.find(entries, "turntabel")
    assert res[0].id == "t" and res[0].typo and res[0].close == ["turntable"]


def test_typo_results_come_after_exact_ones():
    entries = [entry("a", "Cable kinds"), entry("b", "Cables"), entry("c", "Table look")]
    res = GS.find(entries, "cable")
    assert [r.id for r in res][:2] == ["b", "a"]               # all of "Cables" typed, half of "Cable kinds"
    assert [r.typo for r in res] == [False, False, True] and res[2].id == "c" and res[2].close == ["table"]


def test_nothing_for_all_words_gives_the_closest_marked_partial():
    entries = [entry("a", "Camera"), entry("b", "Weather")]
    res = GS.find(entries, "camera weather zebra")
    assert {r.id for r in res} == {"a", "b"} and all(r.partial for r in res)
    assert GS.find(entries, "the of a") == [] and GS.find(entries, "") == []


def test_an_alias_is_found_as_its_section_only():
    entries = [{"id": "cutaway", "alias": "slice"}, entry("slice", "Slice", x="cut a slice")]
    assert [r.id for r in GS.find(entries, "slice")] == ["slice"]
    rows = GS.read_own_words("| people type | it means |\n| --- | --- |\n| section view | #cutaway |\n")
    assert GS.attach_own_words(entries, rows) == [] and entries[1]["o"] == "section view"


# --------------------------------------------------------------------------------------------- the own words list

def test_own_words_attach_by_title_words_or_anchor():
    entries = [entry("labels", "Labels"), entry("lab2", "Label look", k="Labels with lines"),
               entry("other", "Arrows"), entry("x", "Export mesh")]
    rows = GS.read_own_words("intro\n\n| people type | it means |\n| --- | --- |\n| arrow, pointer | label |\n"
                             "| stl | #x |\n| nothing | #nope, no such words |\n")
    assert rows[0] == (["arrow", "pointer"], ["label"])
    unused = GS.attach_own_words(entries, rows)
    assert unused == ["#nope", "no such words"]
    assert entries[0]["o"] == entries[1]["o"] == "arrow, pointer" and entries[2]["o"] == "" and entries[3]["o"] == "stl"
    assert [r.id for r in GS.find(entries, "pointer")] == ["labels", "lab2"]


def test_the_lists_own_rows_all_fit_a_section():
    import build_guide
    _title, body = build_guide.body_html(build_guide.read_source())
    entries, unused = build_guide.index_entries(body)
    assert unused == [], f"docs/SEARCH-WORDS.md: these meanings fit no section of the guide: {unused}"
    rows = GS.read_own_words(open(os.path.join(ROOT, "docs", "SEARCH-WORDS.md"), encoding="utf-8").read())
    # what is too much (task 0792; before it a number tasks raised, 80 -> 110): the list is for sections whose everyday
    # word is not in the title – a row for half of all sections means the titles are wrong, not that words are missing
    assert 30 <= len(rows) <= len(entries) / 2, (len(rows), len(entries))


# ------------------------------------------------------------------------------------------- sections of a page

PAGE = """<h1>T</h1>
<a id="ch"></a>
<h2>2 Structure – find parts</h2><p>Intro text.</p>
<a id="sec"></a>
<h3>Place</h3><p>Move a part.</p>
<a id="spot"></a>
<p><strong>Update to a new revision</strong></p><p>Text of it <img src="img/a.png" alt="x"></p>
<a id="spot2"></a>
<p><strong>Finished</strong> pictures go to a folder.</p>
<a id="al"></a>
<a id="h4"></a><h4>Sub</h4><p>Deep.</p>
"""


def test_sections_of_a_page():
    es = GS.sections(PAGE, {"sec": ["Move, turn and remove"]})
    by = {e["id"]: e for e in es}
    assert [e["id"] for e in es] == ["ch", "sec", "spot", "spot2", "al", "h4"]
    assert by["ch"]["l"] == 2 and by["ch"]["p"] == "" and by["ch"]["x"] == "Intro text."
    assert by["sec"]["p"] == "2 Structure – find parts" and by["sec"]["k"] == "Move, turn and remove"
    assert "Update to a new revision" in by["sec"]["x"]            # a heading's text runs over its paragraphs
    assert by["spot"]["l"] == GS.SPOT and by["spot"]["t"] == "Update to a new revision"
    assert by["spot"]["img"] == "img/a.png" and by["spot"]["p"] == "2 Structure – find parts › Place"
    assert by["spot2"]["t"] == "Finished pictures go to a folder"      # bold words a sentence goes on from
    assert by["al"] == {"id": "al", "alias": "h4"} and by["h4"]["l"] == 4


def test_the_page_index_reads_back():
    es = GS.sections(PAGE)
    block = GS.page_index_block(es + [entry("z", "a </script> b")])
    assert "</script> b" not in block
    assert GS.read_page_index("<html>" + block + "</html>")[-1]["t"] == "a </script> b"


# ------------------------------------------------------------------------------- task 0710: the search reads sentences

STEMS = {"flying": "fly", "hitting": "hit", "spinning": "spin", "moved": "mov", "rotating": "rotat", "filled": "fill",
         "added": "add", "string": "string", "thing": "thing", "speed": "speed", "used": "used", "settings": "set",
         "housing": "hous", "dragged": "drag", "hoses": "hose", "press": "press"}


def test_ing_and_ed_come_off():
    for w, want in STEMS.items():
        assert GS.words(w) == [want], (w, GS.words(w), want)


def test_the_fillers_of_a_sentence_are_left_out():
    assert GS.words("put our logo on the machine") == ["logo", "machine"]
    assert GS.words("where did my video go") == ["video"]
    assert GS.words("parts hitting each other") == ["part", "hit"]


def test_one_letter_gives_nothing():
    entries = [entry("e", "E chapter", "e x é"), entry("x", "X-ray", "x")]
    for q in ("e", "é", "x", " x ", "-"):
        assert GS.find(entries, q) == [], q
    assert [r.id for r in GS.find(entries, "xray")] == ["x"]


def test_move_finds_moving_and_moved():
    entries = [entry("a", "Moving parts"), entry("b", "Parts that moved"), entry("c", "Colours")]
    assert sorted(r.id for r in GS.find(entries, "move")) == ["a", "b"]
    assert sorted(r.id for r in GS.find(entries, "moving")) == ["a", "b"]


def test_a_word_most_sections_hold_need_not_be_found():
    """'machine' stands in most sections: a sentence with it still finds the section that has the rarer words."""
    entries = [entry(f"m{n}", f"Thing {n}", "the machine") for n in range(6)] + [entry("cam", "Camera path", "fly")]
    assert [r.id for r in GS.find(entries, "camera flying round the machine")][:1] == ["cam"]
    assert all(not r.partial for r in GS.find(entries, "camera fly machine"))


def test_a_whole_own_words_line_puts_its_section_first():
    entries = [entry("a", "Video export", "video video video", l=2), entry("b", "Where renders go", o="where did my video go")]
    assert [r.id for r in GS.find(entries, "video")][0] == "a"
    assert [r.id for r in GS.find(entries, "Where did my video go?")][0] == "b"


# -------------------------------------------------------------------------------------- Python = the page (node)

@pytest.fixture(scope="module")
def index(tmp_path_factory):
    import build_guide
    _title, body = build_guide.body_html(build_guide.read_source())
    entries, _ = build_guide.index_entries(body)
    path = tmp_path_factory.mktemp("idx") / "index.json"
    path.write_text(json.dumps(entries), encoding="utf-8")
    return entries, str(path)


def made_up_queries(entries, n=200) -> list:
    """Single title words, word starts, one-letter typos and pairs – the same list every run."""
    rnd = random.Random(537)
    vocab = sorted({w for e in entries if "alias" not in e for w in GS.words(e["t"]) if len(w) >= 3})
    out = []
    for w in rnd.sample(vocab, 60):
        out.append(w)
    for w in rnd.sample(vocab, 40):
        out.append(w[:max(3, len(w) - 2)])
    long = [w for w in vocab if len(w) >= 5]
    for w in rnd.sample(long, 60):
        i = rnd.randrange(1, len(w) - 1)
        kind = rnd.randrange(3)
        out.append(w[:i] + w[i + 1] + w[i] + w[i + 2:] if kind == 0 else w[:i] + w[i + 1:] if kind == 1
                   else w[:i] + "x" + w[i + 1:])
    for _ in range(40):
        out.append(" ".join(rnd.sample(vocab, 2)))
    return out[:n]


JS_RUN = r"""
const fs = require("fs");
const FR = require(process.argv[2]);
const entries = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const qs = JSON.parse(fs.readFileSync(process.argv[4], "utf8"));
const s = new FR.Search(entries);
process.stdout.write(JSON.stringify(qs.map((q) => s.find(q, 10).map((r) =>
  [r.id, r.typo, r.partial, r.score, r.close, r.marked, r.line]))));
"""


def test_python_and_the_page_give_the_same_results(index, tmp_path):
    entries, path = index
    questions = [q for q, _ in json.load(open(QUESTIONS, encoding="utf-8"))]
    queries = questions + made_up_queries(entries) + list(STEMS) + [
        "e", "é", "x", "3", "-", "a b", "move", "moving", "moved the arm", "kabel", "where did my video go",
        "camera flying around the machine", "Where did my video go?", "put our logo on the machine"]   # task 0710
    assert len(queries) >= 240
    (tmp_path / "q.json").write_text(json.dumps(queries), encoding="utf-8")
    (tmp_path / "run.js").write_text(JS_RUN, encoding="utf-8")
    r = subprocess.run([node(), str(tmp_path / "run.js"), JS, path, str(tmp_path / "q.json")], capture_output=True,
                       text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    js = json.loads(r.stdout)
    s = GS.Search(entries)
    differ, typo_seen = [], 0
    for q, got in zip(queries, js):
        py = [[x.id, x.typo, x.partial, x.score, x.close, x.marked, x.line] for x in s.find(q, 10)]
        typo_seen += any(x[1] for x in py)
        if py != got:
            differ.append((q, py[:3], got[:3]))
    assert not differ, f"{len(differ)} of {len(queries)} queries differ, e.g. {differ[:2]}"
    assert typo_seen >= 20                               # the made-up typos really reach the typo tier


def test_the_js_file_is_the_one_in_the_page():
    import build_guide
    page, _ = build_guide.render("# T\n\n<a id=\"a\"></a>\n## A\n\ntext\n", ROOT, "0", "today")
    assert open(JS, encoding="utf-8").read() in page
    assert GS.read_page_index(page)[0]["id"] == "a"
