"""Lesson mistakes and files that belong to the learner (0988)."""
from types import SimpleNamespace

import pytest

from test_lessons import blender, LESSONS  # noqa: F401
from fresing_render.core import functions


@pytest.fixture
def practice(blender, tmp_path, monkeypatch):
    from fresing_render.blender import lesson
    monkeypatch.setattr(lesson, "lessons_folder", lambda: str(tmp_path))
    monkeypatch.setenv("FRESING_PRACTICE_DIR", str(tmp_path))
    files = {tmp_path / name: bytes([i, 255]) for i, name in enumerate(
        ["How the app works.blend", "How the app works.blend1"] + [f"note{i}" for i in range(8)])}
    for path, data in files.items():
        path.write_bytes(data)
    yield lesson
    lesson.stop(forget=True)
    assert {p: p.read_bytes() for p in files} == files


def test_demo_cancel_retry(blender, tmp_path):
    from fresing_render.blender import demo
    target = tmp_path / "9.0"
    target.mkdir()
    files = [target / f"note{i}" for i in range(10)]
    for p in files:
        p.write_bytes(b"keep")

    def cancel(*args):
        raise demo.Cancelled()

    for _ in range(2):
        with pytest.raises(demo.Cancelled):
            demo.build_project(str(tmp_path), "9.0", small=True, progress=cancel)
        assert all(p.read_bytes() == b"keep" for p in files)


def test_demo_open_only_completed_builds(blender, tmp_path):
    from pathlib import Path
    from fresing_render.blender import demo, ops_demo
    folder = str(tmp_path)
    version = "9.0"
    old = Path(demo.project_path(folder, version))
    old.parent.mkdir()
    old.write_bytes(b"old")
    new = demo.build_folder(folder)
    path = Path(demo.project_path(new, version))
    path.parent.mkdir()
    path.write_bytes(b"new")
    (path.parent / "demo.json").write_text("{}")
    progress = path.parent / "making.json"
    progress.write_text("{}")
    assert demo.project_path(folder, version) == str(old)
    progress.unlink()
    assert demo.project_path(folder, version) == str(path)
    retry = demo.build_folder(folder)
    unfinished = Path(retry) / version
    unfinished.mkdir()
    (unfinished / "making.json").write_text("{}")
    ops_demo._BUILD.update(folder=retry, version=version, private=True, cancel_at=1)
    ops_demo.wrap_up(None, lambda *args: None)
    assert not unfinished.exists()
    assert demo.project_path(folder, version) == str(path)
    assert path.read_bytes() == b"new" and old.read_bytes() == b"old"


def test_repeat_save(practice, tmp_path):
    from fresing_render.blender.lessons import basics
    for _ in range(2):
        basics._save(practice.new_project("basics_app"))
    assert len(list(tmp_path.glob("*.blend"))) == 3


def test_wrong_queue_job(practice, tmp_path):
    from fresing_render.blender import queue
    queue.use_store(str(tmp_path / "jobs.json"), pc=True)
    try:
        sc = practice.new_project("film")
        practice.start(sc, "film", "BUILD", at=11)
        queue.add_job(sc, "STILL")
        mine = sc.fresing.queue[-1].job_id
        assert mine not in practice.jobs_at_exit()
        assert practice.do_step(sc)
        assert len(practice.jobs_at_exit()) == 1
        practice.stop(forget=True)
        assert [j.job_id for j in sc.fresing.queue] == [mine]
    finally:
        queue.use_store("", pc=None)


def test_missing_stop(blender, tmp_path, monkeypatch):
    from fresing_render.blender import ops_tour, tour
    folder = str(tmp_path)
    monkeypatch.setattr(tour, "tour_of_file", lambda sc: (folder, "9"))
    before = tour.load_results(folder, "9").get("current")
    op = SimpleNamespace(stop="find_joints", report=lambda *args: None)
    assert ops_tour.FRESING_OT_tour_go.execute(op, blender.context) == {"CANCELLED"}
    assert tour.load_results(folder, "9").get("current") == before


def test_dirty_hub(blender, monkeypatch):
    from fresing_render.blender import ops_tour, tour
    monkeypatch.setattr(ops_tour, "bpy", SimpleNamespace(data=SimpleNamespace(is_dirty=True, filepath="old")))
    monkeypatch.setattr(tour, "tour_of_file", lambda sc: ("samples", "9"))
    op = SimpleNamespace(stop="find_joints", execute=lambda ctx: pytest.fail("discarded edits"))
    ctx = SimpleNamespace(scene=None, window_manager=SimpleNamespace(invoke_confirm=lambda *a, **k: {"RUNNING_MODAL"}))
    assert ops_tour.FRESING_OT_tour_go.invoke(op, ctx, None) == {"RUNNING_MODAL"}


def test_wrong_film(practice):
    from fresing_render.blender.lessons import film as f
    sc = practice.new_project("film")
    practice.run(sc, "film", all_steps=True)
    a = f.anim(sc)
    assert len(f.path_step(sc).path_points) == 3
    assert f._queued(sc)
    wrong = []
    for obj, field, value, check in [
            (a, "name", "Animation", f._anim_done),
            (f.path_step(sc), "duration", 1, f._path_done),
            (f.down_step(sc), "duration", 15, f._down_done),
            (practice.own_jobs(sc)[-1], "quality", "final", f._queued),
            *((block, "enabled", False, check) for block, check in zip(
                a.blocks, [f._path_done, f._up_done, f._cut_done, f._down_done]))]:
        old = getattr(obj, field)
        setattr(obj, field, value)
        if check(sc) or f._queued(sc):
            wrong.append((check.__name__, field))
        setattr(obj, field, old)
    assert not wrong


def test_page(practice, tmp_path):
    from fresing_render.blender import web3d
    from fresing_render.blender.lessons import lay_film
    sc = practice.new_project("lay_film")
    sc.fresing.out_folder = str(tmp_path)
    practice.run(sc, "lay_film", until=11, all_steps=True)
    w = web3d.settings(sc)
    w.hide_names = False
    w.film_captions = w.film_labels = False
    w.light = "LIVE"
    import bpy
    assert bpy.ops.fresing.web3d_export(filepath=str(tmp_path / "wrong.html"), asked=True) == {"FINISHED"}
    w.film_captions = True
    assert not lay_film._page_done(sc)
    w.film_labels = True
    assert not lay_film._page_done(sc)


@pytest.mark.parametrize("hide_names", [True, False])
def test_sample_export_restores_privacy_even_on_failure(blender, tmp_path, monkeypatch, hide_names):
    from fresing_render.blender import web3d
    from fresing_render.blender.lessons import lay_film
    sc = blender.context.scene
    w = web3d.settings(sc)
    w.hide_names = hide_names
    monkeypatch.setattr(web3d, "default_page_path", lambda sc: str(tmp_path / "film.html"))

    def export(**kwargs):
        assert not w.hide_names and w.film_captions and w.film_labels
        raise RuntimeError("export failed")

    ops = SimpleNamespace(web3d_export=export)
    monkeypatch.setattr(lay_film, "bpy", SimpleNamespace(ops=SimpleNamespace(fresing=ops)))
    with pytest.raises(RuntimeError, match="export failed"):
        lay_film._page(sc)
    assert w.hide_names == hide_names


def test_lesson_export_keeps_all_companion_files(blender, tmp_path, monkeypatch):
    from fresing_render.blender import web3d
    from fresing_render.blender.lessons import lay_film
    monkeypatch.setattr(web3d, "default_page_path", lambda sc: str(tmp_path / "film.html"))
    monkeypatch.setattr(web3d, "glb_for_page", lambda sc, p: p[:-5] + ".glb")
    sent = []
    ops = SimpleNamespace(web3d_export=lambda **kw: sent.append(kw["filepath"]) or {"FINISHED"})
    monkeypatch.setattr(lay_film, "bpy", SimpleNamespace(ops=SimpleNamespace(fresing=ops)))
    for name in ("film.zip", "film (2).glb", "film (3).html"):
        (tmp_path / name).write_bytes(b"keep")
    lay_film._page(blender.context.scene)
    assert sent == [str(tmp_path / "film (4).html")]


def test_wrong_bit(practice):
    from fresing_render.blender.lessons import mill
    sc = practice.new_project("mill")
    practice.run(sc, "mill", until=3)
    st = practice.LESSONS["mill"].steps[3]
    from dataclasses import replace
    practice.do(sc, replace(st, select=("BALL MILL D6",)))
    assert not practice.is_done(sc, st)
    practice.do(sc, st)
    assert practice.is_done(sc, st)


def test_signed_place(practice):
    from fresing_render.blender import place
    sc = practice.new_project("basics_place")
    practice.run(sc, "basics_place", until=2)
    place.field_set(0, -101)
    place.field_set(5, -6)
    assert [practice.is_done(sc, st) for st in practice.LESSONS["basics_place"].steps[2:4]] == [False, False]


def test_early_release(practice):
    from fresing_render.blender import paths
    from fresing_render.blender.lessons import second_end as end
    sc = practice.new_project("second_end")
    practice.run(sc, "second_end", until=5)
    sc.frame_set(500)
    paths.let_go(sc, end.cable(sc), "a", 500)
    assert not end._let_go_done(sc)
    end._let_go(sc)
    assert paths.let_go_frame(end.cable(sc), "a") == 511


def test_absent_demo(blender, tmp_path, monkeypatch):
    from fresing_render.blender import demo, tour
    from fresing_render.pccheck import core, tour as pc
    monkeypatch.setattr(demo, "default_folder", lambda: str(tmp_path))
    monkeypatch.setattr(tour, "open_set", lambda *args: None)
    monkeypatch.setattr(tour, "apply", lambda *args: [])
    with pytest.raises(core.Skipped):
        pc.run_stop(SimpleNamespace(work=str(tmp_path)), tour.find("demo"))


def test_stop_panels(blender):
    from fresing_render.blender import tour
    assert [tour.panel_of(tour.find(key)) for key in ("travel_check", "drive_device")] == [
        "FRESING_PT_web3d", "FRESING_PT_drive"]


@pytest.mark.parametrize("lid", sorted(functions.read_lessons(LESSONS)))
def test_each_card_waits_for_its_own_answer(practice, lid, tmp_path):
    """Do the wrong thing first, then use Do it for me. Auto-imports start completed."""
    import time
    from fresing_render.core import practice as marks
    sc = practice.new_project(lid)
    sc.fresing.out_folder = str(tmp_path)
    practice.start(sc, lid, "BUILD")
    steps = practice.LESSONS[lid].steps
    for i, st in enumerate(steps):
        if i == 0 and practice.state()["step"] == 1:
            assert practice.is_done(sc, st)
            continue
        assert practice.step() == st
        # A mark for another card and an unrelated change must never count.
        practice.mark(sc, "other.lesson")
        sc.render.film_transparent = not sc.render.film_transparent
        practice.tick(sc, now=time.time() + 30)
        assert practice.state()["phase"] == "wait", st.title
        assert not marks.ticked(marks.read(str(tmp_path)), lid)
        assert practice.do_step(sc), (st.title, practice.state()["failed"])
        practice.tick(sc, now=time.time() + practice.DONE_PAUSE + 0.1)
    assert practice.step() is None
    if lid == "lay_film":
        from fresing_render.blender import web3d
        assert web3d.settings(sc).hide_names


def test_import_cards_reject_an_empty_project(practice, blender):
    blender.ops.wm.read_homefile(use_empty=True)
    sc = blender.context.scene
    sc.fresing.groups.add().name = "A group without a model"
    for les in practice.LESSONS.values():
        st = les.steps[0]
        if st.function == "import.step":
            assert not practice.is_done(sc, st), les.title
