"""Look through my film (1040d)."""
import pytest

from fresing_render.core import review_remarks as R


def test_stretches_rank_ignore_and_other_places():
    report = R.Report({"dark": None, "small": 10})
    for i in range(50):
        report.test("edge", i / 2, 20, "Boom", subject="boom", gap=.5)
        report.test("small", i / 2, 12)
        report.test("dark", i / 2, 100)
    report.test("edge", 30, 20, "Boom", subject="boom")
    report.test("edge", 1, 20, "Hook", subject="hook")
    top = report.top([])
    assert [(r.start, r.end) for r in top] == [(0, 24.5), (1, 1), (30, 30)]
    ignored = dict(source="app:edge", subject="boom", state="ignored", start=0, end=24.5)
    assert report.top([ignored]) == top[1:]
    for i in range(50):
        report.test("pause", i * 10, 5)
    report.test("limit", 501, 10)
    assert len(report.top([])) == 12 and report.top([])[0].rule == "limit"


def test_time_and_label():
    report = R.Report()
    report.timing([(2, 4), (0, 3), (8, 10)], 10)
    report.label(0, .4, "A long sentence that no one can read in time")
    assert {r.rule for r in report.top([])} == {"pause", "end", "short"}
    report = R.Report({"pause": 5})
    report.timing([(0, 5), (9, 10)], 11)
    assert not report.top([])
