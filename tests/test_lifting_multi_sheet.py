"""Task 0612: a multi-crane lift's plan sheets, the core (core/lifting_multi_sheet.py and the multi-crane views of
core/lifting_drawing.py) – no Blender. Fake lifts from 0609's tests: study 0573's column upended by two cranes, and a
deck module on three; the sheets' pages, the tandem limit line (red above it), "not entered" and the refused
signature, the hand-over band, the worst moments, renamed events, the drawings per event and their DXF."""

import math
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_multi as T  # noqa: E402

from fresing_render.core import lifting as L  # noqa: E402
from fresing_render.core import lifting_drawing as LD  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402
from fresing_render.core import lifting_multi_sheet as S  # noqa: E402
from fresing_render.core import lifting_sheet as LS  # noqa: E402
from fresing_render.core import pdf  # noqa: E402

INFO = LS.Info(project="demo", lift="", date="2026-12-12", version="0.2.x")


def _data(lift, views=True):
    d = S.gather(lift, INFO)
    if views:
        d.views = S.event_views(lift, d.events)
    return d


@pytest.fixture(scope="module")
def two():
    lift = T.column(plumb_limit=2.0, plumb_by="J. Smit", apart_m=3.05, apart_by="J. Smit")
    MM.propose(lift, T.upend(lift))
    first = lift.find_events()[0]
    lift.names = {first.data["id"]: "Column free of the saddles"}
    return lift, _data(lift)


@pytest.fixture(scope="module")
def three():
    corners = [(x, y, 0.0) for x in (-5, 5) for y in (-2.5, 2.5)]
    load = MM.Load("Deck module", 30000.0, (0.0, 0.0, 1.0),
                   supports=[MM.Support(c) for c in corners] + [MM.Support(c, at="end") for c in corners])
    cs = [T.crane("Crane A", "CC-300", (-6.0, -16.0), 0.75, "J. Smit"),
          T.crane("Crane B", "AT-100", (9.0, -11.0), None, ""),
          T.crane("Crane C", "AT-100", (2.0, 13.0), 0.75, "J. Smit")]
    holds = [MM.Hold("Crane A", (-5.0, -2.0, 2.0), 6.0), MM.Hold("Crane B", (5.0, -2.0, 2.0), 6.0),
             MM.Hold("Crane C", (1.0, 2.5, 2.0), 6.0)]
    lift = MM.Lift("Module on three cranes", load, cs, holds)
    MM.propose(lift, MM.tandem_poses(lift, lift_by=1.0, travel=(2.0, 1.0), turn_deg=10.0))
    return lift, _data(lift)


def _all(doc):
    return " ".join(S.texts(doc))


def test_one_sheet_per_crane_and_a_combined_one_with_a_drawing_page_per_event(two, three):
    for lift, d in (two, three):
        assert [c.key for c in d.cranes] == [c.key for c in lift.cranes]
        assert d.events and len(d.views) == len(d.events)
        for c in d.cranes:
            doc = S.crane_pdf(d, c.key)
            assert len(doc.pages) >= 1
            words = _all(doc)
            k = [x.key for x in d.cranes].index(c.key) + 1
            assert f"Crane {k} of {len(d.cranes)}" in words
            assert pdf.Document.to_bytes(doc).startswith(b"%PDF")
        comb = S.combined_pdf(d)
        assert len(comb.pages) == 1 + len(d.events)
        assert "Not checked here: the clearance to a ship" in _all(comb).replace("\n", " ")      # task 0852l
        for i, (_at, name, _id, _t) in enumerate(d.events):
            assert f"Event {i + 1} of {len(d.events)}: {name}" in S.texts(comb, 1 + i)
        a3 = S.combined_pdf(d, paper="A3")
        assert a3.pages[0].w > comb.pages[0].w


def test_the_tandem_limit_line_and_red_above_it(two):
    lift, d = two
    k = d.cranes[0].key
    page = pdf.Page(297.0, 210.0)
    lim = d.cranes[0].limit * 100
    lo = S.chart(page, (10, 10, 120, 60), d.xs, [(k, [lim * 0.5] * len(d.xs), (0, 0, 1), False)], "Use", "%", d,
                 limit=(lim, "limit"), red_above=True)
    assert lo["red"] == 0
    ys = [lim * 0.5 + lim * x / 100.0 for x in d.xs]                    # crosses the limit half way along
    hi = S.chart(page, (10, 10, 120, 60), d.xs, [(k, ys, (0, 0, 1), False)], "Use", "%", d,
                 limit=(lim, "limit"), red_above=True)
    assert hi["red"] == 1 and hi["top"] >= max(ys) * 0.99
    assert hi["ticks"] == len(S.together(d.events))
    words = _all(S.crane_pdf(d, k))
    assert "75 % of its chart, entered by J. Smit" in words
    assert S.CANNOT_SIGN.format(crane=k) not in words


def test_a_crane_without_a_tandem_limit_says_not_entered_and_cannot_be_signed(three):
    lift, d = three
    words = _all(S.crane_pdf(d, "Crane B"))
    assert S.NOT_ENTERED in words
    assert S.CANNOT_SIGN.format(crane="Crane B") in words
    assert S.CANNOT_SIGN.format(crane="Crane A") not in _all(S.crane_pdf(d, "Crane A"))
    assert S.CANNOT_SIGN.format(crane="Crane B") in _all(S.combined_pdf(d))
    # the rope and the distance limits, not entered here, say so too
    assert d.plumb_limit is None and d.apart_limit is None
    assert _all(S.combined_pdf(d)).count(S.NOT_ENTERED) >= 3


def test_the_hand_over_band_is_drawn_with_its_words(two):
    lift, d = two
    assert d.bands, "study 0573's upending hands the load over in a band"
    a, b, most, words = d.bands[0]
    assert 0 <= a < b <= 100 and most > MM.BAND_KG and words          # 10 cm of hook moves more than BAND_KG
    page = pdf.Page(297.0, 210.0)
    got = S.chart(page, (10, 10, 120, 60), d.xs, [(c.key, d.share[c.key], (0, 0, 1), False) for c in d.cranes],
                  "Share", "t", d)
    assert got["band"] == [(a, b)]
    assert words in _all(S.combined_pdf(d))
    assert not S.chart(page, (10, 10, 120, 60), d.xs, [], "x", "", d, band=False)["band"]


def test_the_worst_moments_are_each_checks_worst_in_the_tables_order(two):
    lift, d = two
    for c in d.cranes:
        rows = S.worst_rows(d, c.key)
        assert [r[0] for r in rows] == [r.title for r in d.worst[c.key]]
        assert [r.id for r in d.worst[c.key]] == [r.id for r in MM.ordered(d.worst[c.key])]
        use = next(r for r in d.worst[c.key] if r.id == "C1")
        # the worst use is the highest use along the slider (the sheet's chart and table agree)
        assert use.t is not None and max(d.use[c.key]) * 0.95 <= S._at(d.xs, d.use[c.key], use.t) + 1.0


def test_a_renamed_event_shows_its_name_everywhere(two):
    lift, d = two
    name = "Column free of the saddles"
    assert d.events[0][1] == name
    assert name in _all(S.combined_pdf(d))
    assert any(name in r[1] for r in S.event_rows(d)[1])
    assert name in " ".join(r[5] for c in d.cranes for r in S.worst_rows(d, c.key)) or len(d.events) > 1
    assert S.together([(10, "a", 1, ""), (11, "b", 2, ""), (40, "c", 3, "")]) == [(10, "a · b"), (40, "c")]


def test_the_combined_sheet_says_the_study_sentence_and_who_directs(two):
    lift, d = two
    words = _all(S.combined_pdf(d))
    assert MM.SHEET_DIRECTED in words and MM.SHEET_DIRECTOR_LINE in words
    for bad in ("safe", "20 %", "75 % rule"):
        assert not re.search(rf"\b{re.escape(bad)}\b", words, re.I)


def test_the_distance_between_the_cranes_is_measured_in_the_views(two, three):
    for lift, d in (two, three):
        for ms in d.views:
            m = LD.multi_measures(ms)
            ap = m["apart"]
            assert ap is not None and ap["m"] > 0 and ap["a"] != ap["b"]
            assert set(m["cranes"]) == {c.key for c in lift.cranes}
            # the nearest two segments: no other pair of segments of two cranes is nearer
            for a, sa in ms.segments.items():
                for b, sb in ms.segments.items():
                    if a < b:
                        for _pa, p1, q1 in sa:
                            for _pb, p2, q2 in sb:
                                x, y, *_ = LD._closest(p1, q1, p2, q2)
                                assert math.dist(x, y) >= ap["m"] - 1e-6


def test_each_event_drawing_reads_back_from_its_dxf(two):
    lift, d = two
    for ms in d.views:
        for make in (LD.multi_plan_view, LD.multi_side_view):
            dr = make(ms, (180.0, 140.0), "m")
            text = LD.to_dxf(dr)
            assert text.startswith("  0") and text.rstrip().endswith("EOF")
            layers = set(re.findall(r"\r?\n  8\r?\n([^\r\n]+)", text))
            assert {"CRANE", "LOAD"} <= layers
            assert dr.scale > 0
            for c in lift.cranes:
                assert c.key in text
        assert any("apart" in x.text for x in LD.multi_plan_view(ms, (180.0, 140.0), "m").dims)


def test_the_events_fall_back_to_start_and_end_when_none_were_found(two):
    lift, _d = two
    views = S.event_views(lift, [])
    assert [v.title for v in views] == ["Start", "End"]
