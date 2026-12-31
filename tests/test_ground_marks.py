"""The styles of the marks in the cut ground (task 0869b, round 2), without Blender: ``core/ground_marks.py``."""

import json

import pytest

from fresing_render.core import ground_marks as GM


def luminance(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def test_the_four_styles_are_whole_and_readable():
    assert [v[0] for v in GM.STYLES.values()] == ["Technical", "Clean", "Bold for film", "My brand kit"]
    for name, _about, v in GM.STYLES.values():
        assert set(v) == set(GM.LOOK) and all(GM.good(k, x) == x for k, x in v.items()), name
        assert v["plate"] != "NONE"
        for c in (v["text_colour"], v["line_colour"]):                    # (what stands behind it is far lighter or darker)
            a, b = sorted((luminance(c), luminance(v["plate_colour"])))
            assert (b + 0.05) / (a + 0.05) > 7.0, name
    full = {k: ("LEFT" if k == "mark_side" else True) for k in GM.SHOWN}
    for k, (_n, _a, v) in GM.STYLES.items():
        assert [q for q in GM.STYLES if GM.same({**full, **v}, q)] == [k]


def test_a_saved_style_comes_back():
    v = {**{k: ("RIGHT" if k == "mark_side" else False) for k in GM.SHOWN}, **GM.STYLES["BOLD"][2]}
    new, notes = GM.read(GM.text("Tender é", v))
    assert notes == [] and new.keys() == v.keys()
    assert all(new[k] == (pytest.approx(v[k], abs=1e-4) if GM.ALL[k] == "colour" else v[k]) for k in v)


@pytest.mark.parametrize("words", ["", "{", "[]", "3", '{"format": "fresing-sea"}', '{"format": "fresing-ground-marks", "marks": 4}',
                                   '{"format": "fresing-ground-marks", "marks": {"nothing": 1}}', "[" * 100_000])
def test_a_broken_file_is_refused_in_words(words):
    with pytest.raises(GM.StyleError):
        GM.read(words)


def test_what_is_wrong_in_a_file_is_left_out():
    d = {"format": GM.FORMAT, "marks": {"mark_size": 1e9, "bold": 1, "plate": "GOLD", "text_colour": [1, "a", 0], "line_thick": float("nan"),
                                        "line_colour": [2, 0.5, -1], "names": True, "later": 5}}
    new, notes = GM.read(json.dumps(d))
    assert new == {"mark_size": 500.0, "line_colour": (1.0, 0.5, 0.0), "names": True}
    assert len(notes) == 1 and all(k in notes[0] for k in ("bold", "plate", "text_colour", "line_thick", "later"))


@pytest.mark.parametrize("thick, deep, high", [([0.7, 0.9, 0.4, 2.0], 2.6, 0.3), ([0.05, 0.05, 0.05, 0.05, 9.0], 2.0, 0.3),
                                               ([2.0, 0.05, 0.05, 0.05, 0.1], 2.2, 0.3), ([1.0], 0.3, 0.05), ([5.0, 1.0], 1.0, 0.2)])
def test_names_never_lie_on_each_other(thick, deep, high):
    got = GM.rows(thick, deep, high)
    assert got and [r[0] for r in got] == sorted({r[0] for r in got})
    at = [r[2] for r in got]
    assert all(b - a > high - 1e-9 for a, b in zip(at, at[1:]))
    assert at[0] > 0.0 and at[-1] < deep
    top = [sum(thick[:k]) for k, _m, _a in got]
    assert all(t < m < deep for t, (_k, m, _a) in zip(top, got))              # (its line ends in its own layer)


def test_too_many_names_for_a_shallow_cut_still_stand_in_order():
    at = [r[2] for r in GM.rows([0.1, 0.1, 0.1, 0.1, 1.0], 0.6, 0.4)]
    assert at == sorted(at) and 0.0 < at[0] and at[-1] < 0.6


def test_numbers():
    assert [GM.number(v) for v in (0.9, 1.25, 2.0, 0.333)] == ["0.9", "1.25", "2.0", "0.33"]
