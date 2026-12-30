"""Task 0781: what AI may see of a project – the rules (``core/ai_level.py``), without Blender."""
import datetime

import pytest

from fresing_render.core import ai_level as A
from fresing_render.core import helper_tools as H

TODAY = datetime.date(2026, 12, 30)


@pytest.mark.parametrize("level", H.AI_LEVELS)
def test_a_customers_model_without_an_answer_is_at_no_ai(level):
    assert A.effective(level, True, "") == H.NO_AI
    assert A.effective(level, True, "30-12-2026") == H.NO_AI           # not as it is stored: never guessed at
    assert A.effective(level, True, "2026-02-30") == H.NO_AI
    assert A.effective(level, True, "2026-12-30") == level
    assert A.effective(level, False, "") == level


def test_a_level_nobody_knows_is_no_ai():
    for odd in ("", "all", None, "TEXT"):
        assert A.effective(odd, False, "") == H.NO_AI
        assert A.strictest([H.PICTURES, odd]) == H.NO_AI


def test_the_most_closed_scene_counts():
    assert A.strictest([]) == H.TEXT
    assert A.strictest([H.PICTURES, H.TEXT]) == H.TEXT
    assert A.strictest([H.PICTURES, H.NO_AI, H.TEXT]) == H.NO_AI


@pytest.mark.parametrize("typed", ["30-12-2026", "30.12.2026", "30/12/2026", "30 12 2026", " 30  Dec 2026 ",
                                   "30 december 2026", "30 Dec. 2026", "2026-12-30"])
def test_a_date_as_a_person_types_it(typed):
    assert A.read_date(typed, TODAY) == "2026-12-30"


@pytest.mark.parametrize("typed", ["", "yes", "31-12-2026", "30-2-2026", "12-30-2026", "30-12-26", "30-12-0026", "1-1-2019",
                                   "٣٠-12-2026", "30-12-2026; ok"])
def test_what_is_no_date_is_said_in_words(typed):
    with pytest.raises(ValueError) as e:
        A.read_date(typed, TODAY)
    assert len(str(e.value)) > 20


def test_choosing():
    assert A.choose(H.PICTURES, False, "30-12-2026", TODAY) == (H.PICTURES, False, "")
    assert A.choose(H.NO_AI, True, "", TODAY) == (H.NO_AI, True, "")
    assert A.choose(H.NO_AI, True, "1-12-2026", TODAY) == (H.NO_AI, True, "2026-12-01")
    assert A.choose(H.TEXT, True, "1-12-2026", TODAY) == (H.TEXT, True, "2026-12-01")
    for level in (H.TEXT, H.PICTURES):
        with pytest.raises(ValueError):
            A.choose(level, True, " ", TODAY)
    with pytest.raises(ValueError):
        A.choose("all", False, "", TODAY)


def test_a_model_of_another_project_closes_this_one_as_far():
    own, yes = (H.PICTURES, False, ""), "2026-12-01"
    assert A.together(own, (H.TEXT, True, "")) == (H.NO_AI, True, "")
    assert A.together(own, (H.TEXT, True, yes)) == (H.TEXT, True, yes)
    assert A.together((H.TEXT, True, yes), own) == (H.TEXT, True, yes)
    for mine in ((H.PICTURES, True, yes), own, (H.NO_AI, False, "")):
        for theirs in ((H.TEXT, True, yes), (H.TEXT, True, ""), own):
            new = A.together(mine, theirs)
            assert H.AI_LEVELS.index(A.effective(*new)) <= min(H.AI_LEVELS.index(A.effective(*t)) for t in (mine, theirs))


def test_two_customers_one_date_never_stands_for_both():
    """Task 1007h, finding 2: with one answer missing the project said "the customer answered on 1 Dec 2026"."""
    yes, later = "2026-12-01", "2026-12-20"
    a, b, none = (H.PICTURES, True, yes), (H.TEXT, True, later), (H.TEXT, True, "")
    for x, y, want in ((a, none, (H.NO_AI, True, A.PART)), (a, b, (H.TEXT, True, A.SEVERAL)), (none, none, (H.NO_AI, True, "")),
                       (a, (H.TEXT, True, yes), (H.TEXT, True, yes)), ((H.TEXT, True, A.SEVERAL), none, (H.NO_AI, True, A.PART)),
                       ((H.NO_AI, True, A.PART), a, (H.NO_AI, True, A.PART)), ((H.TEXT, True, A.SEVERAL), a, (H.TEXT, True, A.SEVERAL))):
        assert A.together(x, y) == A.together(y, x) == want
        assert A.effective(*want) == want[0]
        if want[2] in A.MARKS:
            said = A.line(*want)
            assert "2026" not in said and "more than one customer" in said and A.in_words(want[2]) == ""
    assert "not all have answered" in A.line(H.NO_AI, True, A.PART)


def test_with_two_customers_more_needs_a_new_date():
    for was in ((H.NO_AI, True, A.PART), (H.TEXT, True, A.SEVERAL)):
        assert A.choose(H.NO_AI, True, "", TODAY, was=was) == (H.NO_AI, True, was[2])
        assert A.choose(was[0], True, " ", TODAY, was=was) == was
        with pytest.raises(ValueError, match="all of them"):
            A.choose(H.PICTURES, True, "", TODAY, was=was)
        assert A.choose(H.PICTURES, True, "30-12-2026", TODAY, was=was) == (H.PICTURES, True, "2026-12-30")
        assert A.choose(H.TEXT, False, "", TODAY, was=was) == (H.TEXT, False, "")


def test_every_level_has_its_words():
    for level in H.AI_LEVELS:
        assert A.SHORT[level].startswith("AI: ") and A.line(level, False, "")
        assert "1 Dec 2026" in A.line(level, True, "2026-12-01")
        assert "no answer" in A.line(level, True, "")
