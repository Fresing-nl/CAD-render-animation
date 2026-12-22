"""Task 0766: the practice path – its lessons exist, the ticks are kept, Show me never takes a Build tick away, and a
Build it yourself lesson that reaches its end ticks itself."""

import importlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fresing_render.core import practice  # noqa: E402


def test_the_path_is_the_leads_order():
    ids = [lid for lid, *_ in practice.PATH]
    assert ids == ["basics_animate", "crane", "film", "mill",
                   "winch", "drums", "tensioner", "lay", "into_sea", "ship_at_sea",
                   "second_end", "lay_film"]                                                  # task 0771 / 0772: Cable lay
    assert practice.part_starting("winch") == "Cable lay" and practice.part_starting("drums") is None
    assert all(how == "BUILD" and m > 0 for _l, how, m, _n in practice.PATH)
    assert practice.total_minutes() == sum(m for _l, _h, m, _n in practice.PATH)


def test_ticks_are_kept(tmp_path):
    folder = str(tmp_path)
    st = practice.read(folder)
    assert st == {"done": {}}
    st = practice.finished(st, "crane", "BUILD", 61 * 20, "2026-12-17")
    practice.write(folder, st)
    st = practice.read(folder)
    assert practice.ticked(st, "crane") and st["done"]["crane"]["minutes"] == 20
    st = practice.finished(st, "crane", "SHOW", 60, "2026-12-18")      # Show me only watches: the tick stays
    assert st["done"]["crane"]["mode"] == "BUILD"
    st = practice.finished(st, "film", "SHOW", 60, "2026-12-18")
    assert not practice.ticked(st, "film")


def test_a_broken_file_reads_as_empty(tmp_path):
    p = tmp_path / practice.FILE
    p.write_text("{not json")
    assert practice.read(str(tmp_path)) == {"done": {}}
    p.write_text(json.dumps({"done": {"crane": {"mode": "x"}, "mill": {"mode": "BUILD", "minutes": "9e99"}}}))
    assert practice.read(str(tmp_path)) == {"done": {"mill": {"mode": "BUILD", "minutes": 0, "on": ""}}}


def test_every_lesson_and_sample_of_the_path_exists():
    from fresing_render.blender import lesson, tour
    importlib.import_module("fresing_render.blender.lessons")
    tour.load_sets() if hasattr(tour, "load_sets") else None
    assert practice.problems(set(lesson.LESSONS), set(tour.SETS)) == []


def test_a_finished_build_lesson_ticks_itself(tmp_path, monkeypatch):
    from fresing_render.blender import lesson
    monkeypatch.setenv("FRESING_PRACTICE_DIR", str(tmp_path))
    lesson.practice_finished("basics_animate", "BUILD", 300)
    assert practice.ticked(practice.read(str(tmp_path)), "basics_animate")


def test_minutes_left_drop_as_lessons_are_ticked():
    """Task 0766 (the independent tester): the header said "about 88 min in all" however many rows were ticked."""
    from fresing_render.core import practice
    state = {"done": {}}
    assert practice.minutes_left(state) == practice.total_minutes()
    first, _how, minutes, _note = practice.PATH[0]
    state = practice.finished(state, first, "BUILD", 120.0, "2026-12-16")
    assert practice.minutes_left(state) == practice.total_minutes() - minutes
    second = practice.PATH[1][0]
    state = practice.finished(state, second, "SHOW", 60.0, "2026-12-16")      # Show me only watches: no tick
    assert practice.minutes_left(state) == practice.total_minutes() - minutes
