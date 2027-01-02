"""Task 0537c: one search inside the app – the index over functions, the guide's sections and the lessons
(``core/app_search.py``, the guide's own rules from ``core/guide_search.py``) and the window's buttons
(``blender/search_window.py``)."""

import json
import os
import re
import sys
import time

import pytest

import search_judge as SJ

from fresing_render.core import app_search as A
from fresing_render.core import functions as F
from fresing_render.core import guide_search as GS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
QUESTIONS = os.path.join(ROOT, "tests", "data", "guide_questions.json")
sys.path.insert(0, os.path.join(ROOT, "tools"))


@pytest.fixture(scope="module")
def sections():
    import build_guide
    _title, body = build_guide.body_html(build_guide.read_source())
    entries, _ = build_guide.index_entries(body)
    return entries


@pytest.fixture(scope="module")
def idx(sections):
    return A.Index(sections, F.FUNCTIONS.values(), _steps())


def _steps():
    """Lesson steps as the window makes them – from the lessons themselves when Blender's module is there."""
    try:
        from fresing_render.blender import search_window
        return search_window.lesson_steps()
    except ImportError:
        return [A.LessonStep("crane", "The crane", 1, 3, "The boom turns: a rotate joint", "joints.rotate",
                             "Click the boom, then Add joint")]


def _rank(rows, want) -> int:
    for n, r in enumerate(rows, 1):
        if r.guide in want or (r.fid and F.FUNCTIONS[r.fid].guide in want):
            return n
    return 0


def _app_failures(index, sections, questions) -> list:
    """A message for every question whose function or section is not in the app's top 3 (task 0880c)."""
    out = []
    for q, want in questions:
        rows = index.find(q)
        where = _rank(rows, want) or SJ.NOT_FOUND
        if where <= SJ.TOP:
            continue
        front = [f"{r.kind} “{r.title[:40]}” (#{r.guide}, {r.score} points)" for r in rows[:min(where - 1, SJ.TOP)]]
        fixed = A.Index(SJ.with_line(sections, q, want), F.FUNCTIONS.values(), index.steps)
        out.append(SJ.report(q, want, where, front, _rank(fixed.find(q), want) or SJ.NOT_FOUND))
    return out


def test_every_question_finds_its_function_or_section_in_the_top_3(idx, sections):
    qs = json.load(open(QUESTIONS, encoding="utf-8"))
    assert len(qs) >= 72
    bad = _app_failures(idx, sections, qs)
    assert not bad, f"not in the app's top 3:{''.join(bad)}"


def test_the_first_row_is_the_guides_own_first_answer(idx, sections):
    g = GS.Search(sections)
    for q, _want in json.load(open(QUESTIONS, encoding="utf-8")):
        first, top = idx.find(q)[0], g.find(q, 1)[0]
        assert first.guide in (top.id,) or first.guide == next((e.get("alias") for e in sections
                                                                if e["id"] == first.guide), None), (q, first, top.id)


def test_guide_rows_keep_the_guides_order(idx, sections):
    """App order = guide order: the guide rows (and the sections of the function rows) come in the order the guide's
    own search gives them."""
    g = GS.Search(sections)
    qs = [q for q, _ in json.load(open(QUESTIONS, encoding="utf-8"))] + ["render", "joint", "sea", "cable", "camera"]
    for q in qs:
        page = [r.id for r in g.find(q, A.FIND)]
        rows = idx.find(q)
        guide_only = [r.guide for r in rows if r.kind == "guide"]
        assert guide_only == [a for a in page if a in guide_only], q
        fn_sections = []
        for r in rows:
            sec = idx.alias.get(r.guide, r.guide)          # a stacked anchor is its section (0508's "assets-window")
            if r.kind == "function" and sec not in fn_sections:
                fn_sections.append(sec)
        assert fn_sections == [a for a in page if a in fn_sections], q


def test_groups_functions_first_then_guide_then_lessons(idx):
    rows = idx.find("joint")
    kinds = [r.kind for r in rows]
    assert kinds[0] == "function"
    assert kinds == sorted(kinds, key=A.KINDS.index)
    assert [t for t, _ in A.groups(rows)][0] == "Functions"
    assert len(rows) <= A.LIMIT


def test_a_reading_section_that_answers_best_comes_first(idx):
    rows = idx.find("where are my renders")
    assert rows[0].kind == "guide" and rows[0].guide == "renders-folder"
    assert [t for t, _ in A.groups(rows)][0] == "User guide"


def test_typos_only_when_exact_finds_little(idx):
    exact = idx.find("turntable")
    assert exact and not any(r.typo for r in exact)
    slip = idx.find("turntabel")
    assert slip[0].kind == "function" and slip[0].guide == "turntable"
    assert slip[0].typo and "turntable" in slip[0].close


def test_own_words_list_reaches_the_app(idx):
    rows = idx.find("spin")                                   # docs/SEARCH-WORDS.md: spin -> #turntable
    assert 0 < _rank(rows, ["turntable"]) <= 3
    assert _rank(idx.find("find a function"), ["app-search"]) == 1


def test_rows_never_show_an_internal_name(idx):
    internal = re.compile(r"FRESING_|TOPBAR_|VIEW3D_|fresing\.[a-z_]+|\bfr_[a-z_]+")
    ids = {f.id for f in F.FUNCTIONS.values()}
    for q in ("turntable", "joint", "hose", "settings", "lesson", "sea", "render", "label", "clash", "keys"):
        for r in idx.find(q):
            for text in (r.title, r.where):
                assert not internal.search(text), (q, text)
                assert text not in ids, (q, text)


def test_a_function_row_says_where_it_sits(idx):
    r = next(r for r in idx.find("turntable") if r.kind == "function")
    assert r.where.startswith("Side panel: ") and ">" in r.where
    m = next(r for r in idx.find("my usage") if r.kind == "function" and r.fid == "usage.my_usage")
    assert m.where == F.MENUS["TOPBAR_MT_fresing"]


def test_lesson_steps_are_found(idx):
    if not idx.steps:
        pytest.skip("no lessons")
    s = idx.steps[0]
    rows = idx.find(s.title)
    lessons = [r for r in rows if r.kind == "lesson"]
    assert lessons and lessons[0].lesson == f"{s.lesson}:{s.number}"
    assert lessons[0].where.startswith("Lesson “") and f"step {s.number} of {s.count}" in lessons[0].where
    assert len(lessons) <= A.LESSONS_MAX


def test_without_the_guides_index_the_functions_are_still_found():
    """A developer checkout without the built guide: the functions' own titles."""
    bare = A.Index([], F.FUNCTIONS.values())
    rows = bare.find("turntable")
    assert rows and all(r.kind == "function" for r in rows)
    assert any(r.fid == "scene.turntable" or "Turntable" in r.title for r in rows[:3])
    assert bare.find("") == [] and bare.find("the and of") == []


def test_speed(sections):
    steps = _steps()
    t0 = time.perf_counter()
    idx = A.Index(sections, F.FUNCTIONS.values(), steps)
    build = time.perf_counter() - t0
    qs = [q for q, _ in json.load(open(QUESTIONS, encoding="utf-8"))]
    times = []
    for q in qs:
        t = time.perf_counter()
        idx.find(q)
        times.append(time.perf_counter() - t)
    times.sort()
    print(f"index {build * 1000:.0f} ms, a search median {times[len(times) // 2] * 1000:.1f} ms, "
          f"at most {times[-1] * 1000:.1f} ms")
    assert build < 2.0
    assert times[len(times) // 2] < 0.05                    # ≤ 50 ms a search (web machine: ~4 ms, at most ~13)


# ---------------------------------------------------------------------------------------------- in Blender

bpy_mark = pytest.mark.skipif("bpy" not in sys.modules and not __import__("importlib").util.find_spec("bpy"),
                              reason="Blender's module")


class Layout:                                       # a stand-in that takes every call (no window in a test)
    def __init__(self, log=None):
        object.__setattr__(self, "log", log if log is not None else [])

    def __getattr__(self, name):
        def call(*a, **k):
            self.log.append((name, a, k))
            return Layout(self.log)
        return call

    def __setattr__(self, name, value):
        pass


@pytest.fixture(scope="module")
def addon(tmp_path_factory):
    bpy = pytest.importorskip("bpy")
    import fresing_render
    from fresing_render.core import usage as U
    d = tmp_path_factory.mktemp("search")
    os.environ["FRESING_WORKSPACES_DIR"] = str(d / "Workspaces")
    os.environ["FRESING_USAGE_FILE"] = str(d / U.FILE_NAME)
    os.environ[U.TEST_ENV] = "1"
    fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    yield bpy
    fresing_render.unregister()
    for k in ("FRESING_WORKSPACES_DIR", "FRESING_USAGE_FILE", U.TEST_ENV):
        os.environ.pop(k, None)


def test_the_window_and_its_menu_line_are_registered(addon):
    bpy = addon
    from fresing_render.blender import form_window, lock, ui_topbar
    assert hasattr(bpy.ops.fresing, "search") and bpy.ops.fresing.search.get_rna_type()
    assert "fresing.search" in ui_topbar.entries() and "fresing.search" in form_window.WINDOWS
    for op in ("fresing.search", "fresing.search_do", "fresing.search_key"):
        assert lock.allowed(op)                              # the Client view may search
    assert hasattr(bpy.types.WindowManager, "fresing_search_hub")


def test_the_index_reads_the_shipped_file_then_the_page(addon, tmp_path, sections):
    from fresing_render.blender import search_window as S
    assert S.read_sections(str(tmp_path)) == ([], "")
    page = "<html>" + GS.page_index_block(sections[:5]) + "</html>"
    (tmp_path / "user_guide.html").write_text(page, encoding="utf-8")
    got, src = S.read_sections(str(tmp_path))
    assert src == "page" and [e["id"] for e in got] == [e["id"] for e in sections[:5]]
    (tmp_path / S.INDEX_FILE).write_text(json.dumps(sections[:3]), encoding="utf-8")
    got, src = S.read_sections(str(tmp_path))
    assert src == "index" and len(got) == 3


def test_build_guide_writes_the_index_beside_the_page(tmp_path):
    import build_guide
    out = build_guide.build(str(tmp_path / build_guide.GUIDE_FILE))
    idx = json.load(open(os.path.join(os.path.dirname(out), build_guide.INDEX_FILE), encoding="utf-8"))
    assert idx == GS.read_page_index(open(out, encoding="utf-8").read())
    assert any(e["id"] == "app-search" for e in idx)


def test_the_window_draws_its_rows_and_buttons(addon, sections):
    bpy = addon
    from fresing_render.blender import search_window as S
    S._IDX["idx"] = A.Index(sections, F.FUNCTIONS.values(), S.lesson_steps())
    log = []
    S.draw_window(Layout(log), bpy.context, "turntabel")
    ops = [(c[1][0], c[2].get("text")) for c in log if c[0] == "operator"]
    assert ("fresing.search_do", "Go there") in ops and ("fresing.search_do", "Guide") in ops
    labels = [c[2].get("text", "") for c in log if c[0] == "label"]
    assert any(t.startswith("Nothing exact – close to:") for t in labels), labels
    assert "Functions" in labels
    log.clear()
    S.draw_window(Layout(log), bpy.context, "")
    assert not [c for c in log if c[0] == "operator"]


def test_the_buttons(addon, monkeypatch, sections):
    bpy = addon
    from fresing_render.blender import learning, ops_learning, usage
    from fresing_render.blender import search_window as S
    S._IDX["idx"] = A.Index(sections, F.FUNCTIONS.values(), S.lesson_steps())
    opened, went, lessons = [], [], []
    monkeypatch.setattr(learning, "open_guide", lambda a: opened.append(a) or "file")
    monkeypatch.setattr(usage, "go", lambda ctx, fid: went.append(fid) or "shown")
    monkeypatch.setattr(ops_learning, "_open_later", lambda les, mode, at=None: lessons.append((les, mode, at)))
    assert bpy.ops.fresing.search_do("EXEC_DEFAULT", how="GUIDE", anchor="turntable") == {"FINISHED"}
    assert opened == ["turntable"]
    assert bpy.ops.fresing.search_do("EXEC_DEFAULT", how="GO", fid="scene.turntable") == {"FINISHED"}
    assert went == ["scene.turntable"]
    step = S.lesson_steps()[1]
    assert bpy.ops.fresing.search_do("EXEC_DEFAULT", how="SHOW", lesson=f"{step.lesson}:{step.number}",
                                     fid=step.function) == {"FINISHED"}
    assert lessons == [(step.lesson, "SHOW", step.number - 1)]


def test_go_there_says_which_workspace_shows_a_hidden_function(addon, monkeypatch):
    bpy = addon
    from fresing_render.blender import search_window as S
    from fresing_render.blender import workspaces
    scene = bpy.context.scene
    workspaces.switch(scene, "CNC & machining")
    try:
        fid = "sea.surface" if "sea.surface" in F.FUNCTIONS else next(
            f.id for f in F.FUNCTIONS.values() if not f.shown_in("cnc") and f.panel.startswith("FRESING_PT_"))
        assert not S.shown(bpy.context, fid)
        why = S.go_there(bpy.context, fid)
        assert "not shown in the workspace “CNC & machining”" in why and "shows it" in why
    finally:
        workspaces.switch(scene, "All functions")


def test_client_view_refuses_show_me(addon, monkeypatch):
    bpy = addon
    from fresing_render.blender import search_window as S
    monkeypatch.setattr(S, "locked", lambda ctx: True)
    why = S.show_me(bpy.context, "crane:1", "joints.rotate")
    assert why.startswith("Not in the Client view")


def test_the_keys_pick_a_row(addon, monkeypatch, sections):
    bpy = addon
    from fresing_render.blender import search_window as S
    S._IDX["idx"] = A.Index(sections, F.FUNCTIONS.values(), [])
    rows = S.find("render")
    assert len(rows) > 3 and S._STATE["pick"] == 0
    monkeypatch.setattr(S.FRESING_OT_search_key, "poll", classmethod(lambda cls, ctx: True))
    for _ in range(3):
        bpy.ops.fresing.search_key("EXEC_DEFAULT", key="DOWN")
    bpy.ops.fresing.search_key("EXEC_DEFAULT", key="UP")
    assert S._STATE["pick"] == 2
    S.find("render again")                                   # new words: the pick goes back to the first row
    assert S._STATE["pick"] == 0


@pytest.mark.parametrize("word,fid", [("Units", "help.units"), ("Look", "settings.look"), ("Keys", "settings.keys")])
def test_search_finds_the_settings_page(idx, word, fid):
    row = next(r for r in idx.find(word) if r.fid == fid)
    assert row.where == "Fresing > Settings… > " + word
    from fresing_render.blender import ui_settings, usage
    assert A.SETTINGS_PAGES[fid][1] in ui_settings.KEYS
    assert usage.open_menu(None, fid) == row.where
