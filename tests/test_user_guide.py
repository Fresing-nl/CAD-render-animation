"""User guide (task 0021): the page builds with every chapter and picture, the Help-menu entry of the app
template finds and opens it, and the tooltip check reads every button and setting of the side panel. Task 0537a: the
page's own search finds every test question in its top 3 and beats MiniSearch over all of them, every anchor is in its
index, the contents fold and fit one screen."""

import importlib.util
import json
import os
import re
import sys
import types

import pytest

import search_judge as SJ

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TOOLS = os.path.join(ROOT, "tools")
DOCS = os.path.join(ROOT, "docs")
sys.path.insert(0, TOOLS)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(__file__))

CHAPTERS = ["layout", "how-do-i", "start-here", "learn", "usage", "start", "import", "structure", "looks", "motion", "scene", "animation", "queue", "lifting", "tour", "demo", "lifting-equipment", "tips",
            "about-licences", "troubleshooting"]


def _markdown_or_fail():
    try:
        import markdown  # noqa: F401
    except ImportError:
        pytest.fail("The user guide needs the package 'markdown': ~/venv/bin/pip install markdown "
                    "(CLAUDE.md section 4)")


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    _markdown_or_fail()
    import build_guide
    out = tmp_path_factory.mktemp("guide") / "user_guide.html"
    build_guide.build(str(out))
    return out.read_text(encoding="utf-8")


def test_guide_has_every_chapter_in_order_and_in_the_contents(page):
    found = re.findall(r'<a id="([^"]+)"></a>\s*<h2', page)
    assert found == CHAPTERS
    for anchor in CHAPTERS:
        assert f'href="#{anchor}"' in page                     # contents list on the left


def test_guide_is_one_file_with_the_pictures_inside(page):
    assert 'src="img/' not in page                            # every picture embedded
    assert page.count("data:image/") >= 20
    import build_guide
    assert f"version {build_guide.version()}" in page


def test_notes_for_the_chats_stay_out_of_the_guide(page):
    assert "TOOLTIP STYLE GUIDE" not in page and "NOTES FOR THE CHATS" not in page
    src = open(os.path.join(DOCS, "guide", "README.md"), encoding="utf-8").read()
    assert "TOOLTIP STYLE GUIDE" in src                                          # CLAUDE.md points here (task 0537b)


def test_every_picture_is_used_and_small():
    from fresing_render.core import guide_source
    src = guide_source.text(ROOT)                             # task 0537b: docs/guide/ joined
    used = set(re.findall(r'src="img/([^"]+)"', src))
    on_disk = set(os.listdir(os.path.join(DOCS, "img")))
    assert used <= on_disk, f"missing pictures: {used - on_disk}"
    assert on_disk <= used, f"pictures no chapter uses: {on_disk - used}"
    for name in on_disk:                                      # the guide must stay small enough to e-mail
        assert os.path.getsize(os.path.join(DOCS, "img", name)) < 250_000, name


def test_missing_picture_is_an_error(tmp_path):
    _markdown_or_fail()
    import build_guide
    md = tmp_path / "guide.md"
    md.write_text('# T\n\n<a id="x"></a>\n## X\n\n<img class="panel" src="img/nope.png" alt="">\n', encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="nope.png"):
        build_guide.build(str(tmp_path / "out.html"), source=str(md))


# ---- the guide's own search and its contents (task 0537a) -------------------------------------------------------

QUESTIONS = os.path.join(ROOT, "tests", "data", "guide_questions.json")


@pytest.fixture(scope="module")
def entries(page):
    from fresing_render.core import guide_search as GS
    return GS.read_page_index(page)


def test_every_internal_link_and_function_anchor_resolves(page):
    html_only = re.sub(r"<script\b.*?</script>", "", page, flags=re.S)
    ids = set(re.findall(r'<a id="([^"]+)"></a>', html_only))
    links = set(re.findall(r'href="#([^"]*)"', html_only))
    assert not links - ids, f"links to no anchor: {sorted(links - ids)}"
    from fresing_render.core import functions as F
    missing = sorted({f.guide for f in F.FUNCTIONS.values() if f.guide and f.guide not in ids})
    assert not missing, f"function anchors not in the guide: {missing}"


def test_every_section_is_in_the_index(page, entries):
    ids = re.findall(r'<a id="([^"]+)"></a>', re.sub(r"<script\b.*?</script>", "", page, flags=re.S))
    got = [e["id"] for e in entries]
    assert got == ids, f"not in the index: {sorted(set(ids) - set(got))}"
    from fresing_render.core import functions as F            # never a function's or a lesson's id in a result row
    lessons = F.read_lessons(os.path.join(ROOT, "fresing_render", "blender", "lessons"))
    internal = [n for n in list(F.FUNCTIONS) + list(lessons) if "." in n or "_" in n]
    assert "basics_animate" in internal and "panel.workspace" in internal
    for e in entries:
        if "alias" in e:
            assert e["alias"] in got
            continue
        assert e["t"] and e["l"] in (2, 3, 4, 5), e["id"]
        shown = " ".join((e["t"], e["p"], e["k"], e["o"]))
        assert not [n for n in internal if n in shown], f"an internal name in {e['id']}: {e['k']}"
        assert " ." not in e["x"] and " ," not in e["x"], e["id"]
        assert "data:" not in e.get("img", "")


def test_the_page_carries_no_outside_search_code(page):
    assert "minisearch" not in page.lower()
    assert open(os.path.join(TOOLS, "guide_search.js"), encoding="utf-8").read() in page


def test_page_size(page):
    import build_guide
    size = len(page.encode("utf-8"))
    if size > build_guide.SIZE_WARN:                        # warns, never fails: pictures may make it grow
        import warnings
        warnings.warn(f"the user guide is {size / 1e6:.1f} MB (above {build_guide.SIZE_WARN / 1e6:.0f} MB): too big "
                      "to e-mail? Make big pictures smaller (tools/guide_screens.py)")


def _questions():
    return json.load(open(QUESTIONS, encoding="utf-8"))


def test_questions_cover_every_chapter():
    import build_guide
    from fresing_render.core import guide_search as GS
    _t, body = build_guide.body_html(build_guide.read_source())
    entries, _ = build_guide.index_entries(body)
    chapter, of = None, {}
    for e in entries:
        if e.get("l") == 2:
            chapter = e["id"]
        of[e["id"]] = chapter
    qs = _questions()
    assert len(qs) >= 40 and len({q for q, _ in qs}) == len(qs)
    for q, want in qs:
        assert want and all(a in of for a in want), f"{q}: {want} is no anchor of the guide"
    assert {of[a] for _q, want in qs for a in want} >= set(CHAPTERS)
    assert any(r.typo for q, _ in qs for r in GS.find(entries, q)[:1])      # typos among the questions


def test_every_question_finds_its_section_in_the_top_3(entries):
    bad = SJ.guide_failures(entries, _questions())
    assert not bad, f"not in the top 3:{''.join(bad)}"


def _minisearch_places(entries, folder) -> tuple:
    """(our places, MiniSearch's places) for every question, over the same index (tests/guide_yardstick.js)."""
    import shutil
    import subprocess
    from outside_code import minisearch
    node = shutil.which("node")
    assert node, "node is needed (GitHub's runners have it)"
    (folder / "index.json").write_text(json.dumps(entries), encoding="utf-8")
    r = subprocess.run([node, os.path.join(ROOT, "tests", "guide_yardstick.js"), minisearch(),
                        os.path.join(TOOLS, "guide_search.js"), str(folder / "index.json"), QUESTIONS],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    return [p for p, _ids in out["ours"]], [p for p, _ids in out["minisearch"]]


@pytest.fixture(scope="module")
def yardstick(entries, tmp_path_factory):
    return _minisearch_places(entries, tmp_path_factory.mktemp("yardstick"))


def test_our_search_beats_minisearch(yardstick):
    """The owner's yardstick (0537 note): MiniSearch – fetched pinned at test time, never shipped – over the same
    index with the study's settings. Over all questions together ours is better (task 0880c: one question a place
    behind while still in the top 3 only warns – every new section shifts the weights a little)."""
    failures, warns = SJ.against_yardstick(_questions(), *yardstick)
    if warns:
        import warnings
        warnings.warn("MiniSearch places these higher (ours still in the top 3): " + "; ".join(warns))
    assert not failures, "\n".join(failures)


# Task 0880c, the test of the test: what another task's new sections look like to the search. Invented features in
# the words of the app.
EXTRA = [("Lantern posts", "Put lantern posts along the quay and the road. Each lamp shows in the camera picture."),
         ("Bird flocks", "Birds fly past the camera in the video. Choose how many and how high."),
         ("Fireworks", "Fireworks above the sea in a film. The animation times each burst with the waves."),
         ("Name banner", "A banner with your text hangs on the crane or on a wall of the hall."),
         ("Pet robots", "A small robot walks round the machine. Its joint moves turn with each step."),
         ("Snow drifts", "Snow lies on parts and on the ground. The weather settings say how much."),
         ("Paper plans", "Print the set-up as paper pages with a picture of every part."),
         ("Voice notes", "Record a note on a part and play it when the video runs."),
         ("Tide tables", "Read a table of water levels for the sea and the quay."),
         ("Kite lines", "A kite on a long rope; the wire follows the wind like a cable."),
         ("Balloon rigs", "Balloons lift a load. The sling and hook hang as in lifting."),
         ("Steam vents", "Steam comes out of a pipe or hose end in the render."),
         ("Mirror balls", "A ball of mirrors turns in the hall under the lights."),
         ("Sand clocks", "A sand clock on the screen counts the time of the film."),
         ("Ice sheets", "Ice floats on the pond; the ship breaks it on her way."),
         ("Garden gnomes", "Small figures for scale on the terrain beside the trees."),
         ("Echo maps", "A map of where sound goes in the workshop."),
         ("Colour wheels", "A wheel of colours to pick paint for a group of parts."),
         ("Stamp marks", "Stamp a mark on a drawing sheet with the date."),
         ("Quiz cards", "Cards with a question about your project for a lesson.")]


@pytest.fixture(scope="module")
def grown(tmp_path_factory):
    """The guide with twenty invented sections more, as entries."""
    import build_guide
    extra = "".join(f'\n\n<a id="invented-{n}"></a>\n## {title}\n\n{text}\n' for n, (title, text) in enumerate(EXTRA))
    _t, body = build_guide.body_html(build_guide.read_source() + extra)
    found, _unused = build_guide.index_entries(body)
    assert sum(e["id"].startswith("invented-") for e in found) == len(EXTRA) == 20
    return found


def test_twenty_new_sections_still_pass(grown, tmp_path):
    bad = SJ.guide_failures(grown, _questions())
    assert not bad, f"not in the top 3:{''.join(bad)}"
    failures, _warns = SJ.against_yardstick(_questions(), *_minisearch_places(grown, tmp_path))
    assert not failures, "\n".join(failures)


def test_a_search_made_worse_still_fails(entries, yardstick, monkeypatch):
    from fresing_render.core import guide_search as GS
    monkeypatch.setattr(GS, "WEIGHT", {"t": 1, "k": 1, "o": 1, "x": 1})      # a title counts no more than the text
    monkeypatch.setattr(GS, "LEVEL", {2: 0, 3: 0, 4: 0, 5: 0})
    monkeypatch.setattr(GS, "PHRASE", 0)
    bad = SJ.guide_failures(entries, _questions())
    assert bad and "docs/SEARCH-WORDS.md" in bad[0] and "in front of it" in bad[0]
    search = GS.Search(entries)
    ours = [where for _q, _w, where, _r in SJ.guide_places(search, _questions())]
    failures, _warns = SJ.against_yardstick(_questions(), ours, yardstick[1])
    assert any("over all" in f for f in failures), failures


def test_print_shows_the_full_contents_and_no_search(page):
    css = re.search(r"@media print \{(.*?)\n\}", page, re.S).group(1)
    assert "#fr-search" in css and ".toc.fold" in css and "display: none" in css
    assert ".toc.print { display: block; }" in css
    plain_toc = re.search(r'<ol class="toc print">(.*?)</ol>', page, re.S).group(1)
    assert plain_toc.count("<li") == len(re.findall(r'<a id="[^"]+"></a>\s*<h[23]', page))


BROWSER_CHECK = r"""<script>
window.addEventListener("load", function () { setTimeout(function () {
  var out = {}, q = document.getElementById("fr-q"), res = document.getElementById("fr-res");
  function key(k, o) { var e = new KeyboardEvent("keydown", Object.assign({key: k, bubbles: true, cancelable: true}, o || {}));
                       (document.activeElement || document.body).dispatchEvent(e); }
  document.body.focus(); key("k", {ctrlKey: true}); out.ctrlk = document.activeElement === q;
  q.blur(); key("/"); out.slash = document.activeElement === q;
  function type(t) { q.value = t; q.dispatchEvent(new Event("input")); return Array.prototype.map.call(res.querySelectorAll("a"), function (a) { return a.dataset.id; }); }
  out.turntabel = type("turntabel"); out.also = (res.querySelector(".also") || {}).textContent || "";
  var qb = q.getBoundingClientRect(), rb = res.getBoundingClientRect();
  out.below = rb.top >= qb.bottom; out.lines = Array.prototype.map.call(res.querySelectorAll(".s"), function (s) { return s.textContent; });
  out.drag = type("drag"); out.dragMarks = Array.prototype.map.call(res.querySelectorAll("mark"), function (m) { return m.textContent.toLowerCase(); });
  type("turntabel"); key("ArrowDown"); key("Enter"); out.hash = location.hash; out.hidden = res.hidden;
  type("camera"); key("Escape"); out.escHidden = res.hidden;
  var fits = {};
  document.querySelectorAll(".toc.fold details").forEach(function (d) {
    document.querySelectorAll(".toc.fold details").forEach(function (o) { o.open = o === d; });
    var nav = document.querySelector("nav"); fits[d.querySelector("a").getAttribute("href")] = nav.scrollHeight;
  });
  out.navHeights = fits;
  location.hash = "cylinders"; window.FR_FOLLOW();
  out.open = Array.prototype.map.call(document.querySelectorAll(".toc.fold details[open] > summary a"), function (a) { return a.getAttribute("href"); });
  out.here = Array.prototype.map.call(document.querySelectorAll(".toc.fold a.here"), function (a) { return a.getAttribute("href"); });
  document.documentElement.setAttribute("data-fr-test", JSON.stringify(out));
}, 200); });
</script>"""


def test_the_box_and_the_contents_in_a_browser(page, tmp_path):
    """Chrome without a window at 1920 x 1080: Ctrl+K and / reach the box, results under the box, typo line, Enter
    opens, Esc closes, every chapter's open contents fit one screen, reading Cylinders opens 4 Motion and marks it."""
    import html as H
    import subprocess
    from fresing_render.core import web3d_env
    browser = web3d_env.find_browser()
    if not browser:
        if os.environ.get("GITHUB_ACTIONS"):
            pytest.fail("no Chrome on the runner")
        pytest.skip("no Chromium-family browser on this machine")
    path = tmp_path / "guide.html"
    path.write_text(page.replace("</body>", BROWSER_CHECK + "</body>"), encoding="utf-8")
    r = subprocess.run([browser, "--headless", "--no-sandbox", "--disable-gpu", "--window-size=1920,1080",
                        "--virtual-time-budget=8000", "--dump-dom", path.as_uri()],
                       capture_output=True, text=True, timeout=180)
    m = re.search(r'data-fr-test="([^"]*)"', r.stdout)
    assert m, r.stderr[-2000:]
    out = json.loads(H.unescape(m.group(1)))
    assert out["ctrlk"] and out["slash"]
    assert out["turntabel"][0] == "turntable" and "turntable" in out["also"] and out["below"]
    assert all(not re.search(r" [.,;:]", s) for s in out["lines"])
    assert "draw" not in out["drag"] and "draw" not in out["dragMarks"] and out["drag"]
    assert out["hash"] == "#" + out["turntabel"][1] and out["hidden"] and out["escHidden"]
    tall = {k: v for k, v in out["navHeights"].items() if v > 1080 - 48}
    top3 = dict(sorted(out["navHeights"].items(), key=lambda kv: -kv[1])[:3])
    assert not tall, f"the contents with these chapters open do not fit one screen: {tall} (tallest: {top3})"
    assert out["open"] == ["#motion"] and out["here"] == ["#cylinders"]


# ---- Help > Fresing Render user guide (app template) --------------------------------------------------

bpy = pytest.importorskip("bpy")


def _template():
    path = os.path.join(ROOT, "app_template", "fresing_render", "__init__.py")
    spec = importlib.util.spec_from_file_location("fr_app_template_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_help_menu_entry_opens_the_guide_of_the_installed_extension(tmp_path, monkeypatch):
    tpl = _template()
    pkg = tmp_path / "bl_ext" / "user_default" / "fresing_render"
    (pkg / "guide").mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "guide" / "user_guide.html").write_text("<h1>Fresing Render user guide</h1>", encoding="utf-8")
    fake = types.SimpleNamespace(__name__="bl_ext.user_default.fresing_render", __file__=str(pkg / "__init__.py"))
    import addon_utils
    monkeypatch.setattr(addon_utils, "modules", lambda *a, **k: [fake])
    opened = []
    monkeypatch.setattr(tpl, "open_path", opened.append)
    tpl.register()
    try:
        assert tpl._draw_help_menu in bpy.types.TOPBAR_MT_help._dyn_ui_initialize()
        assert tpl.guide_path() == str(pkg / "guide" / "user_guide.html")
        assert bpy.ops.fresing.user_guide() == {"FINISHED"}
        assert opened == [str(pkg / "guide" / "user_guide.html")]
        tpl.register()                                         # registered twice: still one menu entry
        assert bpy.types.TOPBAR_MT_help._dyn_ui_initialize().count(tpl._draw_help_menu) == 1
    finally:
        tpl.unregister()
    assert tpl._draw_help_menu not in bpy.types.TOPBAR_MT_help._dyn_ui_initialize()


def test_help_menu_entry_without_a_guide_says_what_to_do(monkeypatch):
    tpl = _template()
    import addon_utils
    monkeypatch.setattr(addon_utils, "modules", lambda *a, **k: [])
    opened = []
    monkeypatch.setattr(tpl, "open_path", opened.append)
    tpl.register()
    try:
        assert tpl.guide_path() == ""
        with pytest.raises(RuntimeError, match="Install.bat"):
            bpy.ops.fresing.user_guide()
        assert opened == []
    finally:
        tpl.unregister()


# ---- tooltip check ------------------------------------------------------------------------------------


def test_tooltip_verdicts():
    import tooltip_report as t
    assert t.judge("Max size (mm)", "Smaller than", "Size in mm")[0] == "weak"
    assert t.judge("Open", "Open file", "Open")[0] == "weak"
    assert t.judge("Hide", "Hide", "")[0] == "missing"
    assert t.judge("", "Remove", "(undocumented operator)")[0] == "missing"
    assert t.judge("Hide", "Hide", "Hide the selected parts (also in renders). Use Show all to bring them back")[0] == "ok"


def test_tooltip_check_reads_every_section():
    import tooltip_report as t
    items = t.collect()
    panels = {i.panel for i in items}
    for p in ("1 Import", "2 Structure", "3 Looks", "4 Motion", "5 Scene & Render", "6 Animation", "7 Render queue"):
        assert p in panels
    assert len(items) > 150 and all(i.verdict in ("missing", "weak", "ok") for i in items)
    by = {i.ident: i for i in items}
    hide = by["fresing.hide_selected"]                         # a known good one
    assert hide.verdict == "ok" and "Show all" in hide.tooltip
    # one operator on two buttons with one text: weak, so the lane gives each its own text
    stops = [i for i in items if i.ident.startswith("fresing.queue_stop")]
    assert len(stops) == 2 and (all(i.verdict == "weak" for i in stops)
                                or stops[0].tooltip != stops[1].tooltip)
    text = t.report(items, show_all=False)
    assert text.startswith("Buttons and settings found:")
    # sections are listed when something is missing or weak (since 0.2.16: nothing), and always with --all
    assert ("### " in text) == any(i.verdict != "ok" for i in items)
    assert "### 4 Motion" in t.report(items, show_all=True)


# ---- anchors on every section (task 0124) --------------------------------------------------------------------

OLD_ANCHORS = ["layout", "start", "updates", "import", "structure", "looks", "rule-sets", "faces", "decals", "find",
               "cutaway", "rules", "schemes", "motion", "scene", "animation", "clash", "queue", "lifting", "tour", "demo", "tips",
               "troubleshooting", "pc-check"]          # the 23 anchors before task 0124: links to them keep working


def test_old_anchors_still_work_and_find_is_on_find_and_sort(page):
    for a in OLD_ANCHORS:
        assert page.count(f'id="{a}"') == 1, a
    assert re.search(r'<a id="find"></a>\s*<h3[^>]*>Find &amp; sort parts</h3>', page)
    assert re.search(r'<a id="xray"></a>\s*<h3[^>]*>X-ray look</h3>', page)


def test_contents_list_shows_the_sections(page):
    toc = re.search(r'<ol class="toc print">(.*?)</ol>', page, re.S).group(1)
    subs = re.findall(r'<li class="toc3"><a href="#([^"]+)">', toc)
    assert len(subs) >= 50
    assert "cylinders" in subs and "light-look" in subs and "product-video" in subs
    assert "real-place" in subs, "the map section after Outdoor must also appear in the printed contents"
    ids = set(re.findall(r'id="([^"]+)"', page))
    assert set(subs) <= ids
    order = re.findall(r'href="#([^"]+)"', toc)
    assert order.index("motion") < order.index("cylinders") < order.index("scene")    # under their chapter


def test_the_report_never_fails():
    """Task 0537a: ``build_guide.py --report`` lists stale sections and sections without a picture, and never fails."""
    import build_guide
    text = build_guide.report()
    assert "Sections behind their function" in text and "without a picture" in text
    assert build_guide.main(["--report"]) == 0


def test_contents_rows_have_a_fixed_height(page):
    """The folding contents' height must not depend on the PC's fonts: GitHub's Chrome drew "Start here" 17 px taller
    than the web machine (1036 against 1019 px). Every row has a pixel line height, section rows never wrap."""
    css = re.search(r"<style>(.*?)</style>", page, re.S).group(1)
    row = re.search(r"\.toc\.fold li a \{([^}]*)\}", css).group(1)
    sec = re.search(r"\.toc\.fold li\.toc3 a \{([^}]*)\}", css).group(1)
    assert re.search(r"line-height: \d+px", row) and re.search(r"line-height: \d+px", sec)
    assert "white-space: nowrap" in sec and "text-overflow: ellipsis" in sec
