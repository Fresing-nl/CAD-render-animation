"""Task 0926: what the second AI's review of 0656a found in the numbers of a set with slings round a part and lift points: the
offered length as it reads, a sling's own end in a hole, an older hang's row. 200 random sets in every unit choice: the
first 50 here, the others in ``_b``, ``_c`` and ``_d`` (time)."""

import copy

import pytest

import lifting_said_lengths as S
from fresing_render.core import lifting as C
from fresing_render.core import lifting_mixed as X
from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_snap as SN
from fresing_render.core import units as U
from test_lifting_mixed import _end, _point


def test_the_offered_lengths_level_the_load_as_they_read():
    got = S.sweep(range(0, 50), list(S.CHOICES))
    assert got["bad"] == [] and got["off"] >= 30 and got["offered"] >= 200, got
    assert got["none"] > 0 and got["links"] > 0, got


@pytest.mark.parametrize("name, extra", [("mm", 0), ("m, 0 decimals", 3), ("m, 2 decimals", 1), ("km", 3),
                                         ("km, 0 decimals", 6), ("inches", 1), ("feet", 2),
                                         ("feet + inches", 1), ("feet + half inches", 4)])
def test_length_search_stops_at_the_first_step_of_a_millimetre_or_finer(name, extra):
    with U.using(S.CHOICES[name]):
        assert list(X._length_steps()) == list(range(extra + 1))


def test_whole_kilometres_still_find_the_two_lengths_to_a_millimetre():
    ends = [_end("A", -1.0, 3.4)]
    pts = [_point("1", 1.2, 0.12, L=3.0, pitch=0.0), _point("2", 1.4, -0.12, L=2.7, pitch=0.0)]
    with U.using(S.CHOICES["km, 0 decimals"]):
        mx = S.hang(ends, pts)
        words = X.tilt_words(mx)
        said = S.lengths_in(words, U.current())
        assert said == pytest.approx({"1": 2.025, "2": 2.146}), words
        assert said == mx.levels
        assert S.off_after(ends, pts, said) <= X.TILT_SAID


def test_off_centre_point_alone_cannot_level_the_load():
    # Without the second point across the beam, changing length cannot correct the sideways tilt.
    ends = [_end("A", -1.0, 3.4)]
    pts = [_point("1", 1.2, 0.12, L=3.0, pitch=0.0)]
    for name in ("inches", "km, 0 decimals"):
        with U.using(S.CHOICES[name]):
            mx = S.hang(ends, pts)
            assert not mx.problems and mx.tilt > X.TILT_SAID
            assert not mx.levels and not mx.said and "no length" in X.tilt_words(mx)


def test_the_reviews_case_is_said_with_the_decimals_it_needs():
    """Two lengths tried in millimetres and said in centimetres left the load off level: over many near-by lifts, the words
    with 2 decimals where those do, more where they do not – never fewer than the user's own."""
    seen = set()
    for i in range(12):
        ends = [_end("A", -1.0, 3.4)]
        pts = [_point("1", 1.2, 0.12, L=3.0 + i / 40, pitch=0.0), _point("2", 1.21 + i / 60, -0.12, L=2.7, pitch=0.0)]
        mx = S.hang(ends, pts)
        words = X.tilt_words(mx)
        if "would level it" not in words:
            continue
        said = S.lengths_in(words, U.current())
        assert S.off_after(ends, pts, said) <= X.TILT_SAID, words
        assert said == pytest.approx(mx.levels)            # 0852m's one click puts exactly what is said in the field
        seen |= {len(w.split(".")[1].split()[0]) for w in mx.said.values()}
    assert seen and min(seen) == 2


@pytest.mark.parametrize("name", ["m, 0 decimals", "feet + half inches"])
def test_a_coarse_choice_says_more_and_reads_back(name):
    ends, pts = [_end("A", -0.8)], [_point("1", 1.2, L=2.6, pitch=0.0)]
    with U.using(S.CHOICES[name]):
        mx = S.hang(ends, pts)
        words = X.tilt_words(mx)
        assert "would level it" in words, words
        assert S.off_after(ends, pts, S.lengths_in(words, U.current())) <= X.TILT_SAID, words


@pytest.mark.parametrize("kind, size, through", [("chain", 0.012, True), ("chain", 0.030, False), ("web_sling", 0.030, False),
                                                 ("wire", 0.016, True), ("web_sling", 0.0, True)])
def test_an_end_that_does_not_go_through_the_hole_is_red(kind, size, through):
    p = _point("1", 1.2, shackle=None)
    p.kind, p.end = kind, size                             # (its hole is 22 mm)
    row = X.solve([_end("A", -0.8)], [p], S.MASS, S.COG, S.HOOK).rows[0]
    said = " ".join(row["reds"])
    assert (row["status"] != "bad") == through and ("does not go through the hole" in said) != through
    assert through or ("put a shackle between" in said and X.END_WORDS[kind] in said)


def test_the_size_of_a_slings_end():
    def size(kind, **kw):
        g = LS.Graph()
        return X.end_size(kind, LS.numbers(g.node(g.add(kind, **kw))))
    assert size("chain", grade=8, diameter=10, length=2.0) == pytest.approx(0.012)
    assert size("wire", diameter=16, length=2.0) == pytest.approx(0.016)
    assert 0.01 < size("web_sling", wll=2.0, length=2.0) < 0.06
    assert size("web_sling", wll=2.0, length=2.0) < size("web_sling", wll=8.0, length=2.0)
    assert size("shackle", wll=2.0) == 0.0


def test_only_a_set_without_a_shackle_has_an_end_to_judge():
    for shackle in (True, False):
        g = LS.Graph()
        hook, link = g.add("crane_hook"), g.add("master_link", wll=5.0, mass=2.0)
        c, p = g.add("chain", grade=8, diameter=10, length=2.0), g.add("lift_point", name="1")
        g.link(hook, link), g.link(link, c, 0)
        s = g.add("shackle", wll=2.0, style="bow") if shackle else None
        for a, b in ((c, s), (s, p)) if shackle else ((c, p),):
            g.link(a, b)
        [pl] = X.point_legs(g, {p: SN.LiftPoint("1", (1.0, 0.0, 0.36), (0.0, 1.0, 0.0), 0.022, 0.016)})
        assert (pl.end > 0) != shackle and (pl.shackle is not None) == shackle


def _stored(slack_status=C.OK, **row):
    parts = [{"title": "sling on point 1", "use": 0.4, "status": C.OK, "message": "0.85 t at 5°"},
             {"title": "sling on point 2", "use": 0.0, "status": slack_status, "message": X.SLACK}]
    return {"off_level": "The load hangs 3.2° off level – a sling of 2.02 m on point 1 would level it",
            "checks": [{"check": "C4", "title": "Lift points", "status": C.OK, "words": "OK", "message": "", "parts": parts,
                        **row}, {"check": "C3", "title": "Slings", "status": C.OK, "parts": []}]}


def test_a_hang_of_an_older_version_is_read_right():
    r = X.read_row(_stored())
    row = r["checks"][0]
    assert [x["status"] for x in row["parts"]] == [C.OK, C.AMBER] and row["status"] == C.AMBER
    assert row["words"] == C.STATUS_WORDS[C.AMBER] and r["checks"][1]["status"] == C.OK
    assert "3.2° off level" in r["off_level"] and "2.02" not in r["off_level"] and "Hang on the hook again" in r["off_level"]
    assert X.read_row(copy.deepcopy(r)) == r               # once is enough
    red = _stored()
    red["checks"][0]["status"] = red["checks"][0]["parts"][0]["status"] = C.RED
    assert X.read_row(red)["checks"][0]["status"] == C.RED
    new = _stored(rule=X.RULE)
    assert X.read_row(copy.deepcopy(new)) == new and X.read_row(None) is None and X.read_row({}) == {}
