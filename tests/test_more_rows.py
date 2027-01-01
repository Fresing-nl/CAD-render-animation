"""Task 0856f: More rows / Fewer rows on the time line – how many rows and how high, the edge between two areas in rounds of
strips, what is remembered. Blender's windows themselves: ``tools/ui_test_more_rows.py`` (real app)."""

from __future__ import annotations

import json
import random

import pytest

from fresing_render.core import add_drag as D
from fresing_render.core import anim_bars as C
from fresing_render.core import key_states as K

HEADER = 27


def state(i, start, end, track):
    return C.Bar(i, start, end - start, f"State {i}", kind="POSE", role=K.STATE, track=track)


def film(n):
    """``n`` joints that move one after another (one kind of track)."""
    return [state(i, 2.0 * i, 2.0 * i + 2, ("motion", f"joint {i}")) for i in range(n)]


# -- rows and heights --------------------------------------------------------

def test_a_row_per_track_only_where_there_is_room_for_full_rows():
    bars = film(5)
    assert C.state_rows(bars, 20.0, 50.0) == [0] * 5                       # the app's low time line: as before
    assert C.state_rows(bars, 5 * 13.0 - 2, 50.0) == [0] * 5
    assert C.state_rows(bars, 5 * 13.0 - 1, 50.0) == [0, 1, 2, 3, 4]


@pytest.mark.parametrize("scale", [1.0, 1.25, 1.5, 2.0])
@pytest.mark.parametrize("tracks", [1, 5, 15, 24])
def test_more_height_shows_every_track_and_everything_else(tracks, scale):
    bars = film(tracks)
    extras = [C.Bar(C.EXTRA, -2.0, 2.0, "Title card", kind="TITLE"), C.Bar(C.EXTRA - 1, 0.0, 9.0, "Music", kind="MUSIC"),
              C.Bar(C.EXTRA - 2, 1.0, 3.0, "Card", kind="CARD")]
    x_of = lambda t: 40.0 + 50.0 * t                                                             # noqa: E731
    n = C.rows_wanted(bars, extras, True, 50.0, scale)
    assert n == tracks + 2
    high = C.more_height(n, HEADER * scale, 3000, scale)
    assert high >= 280 * scale
    lay = C.lay_out_states(bars, x_of, high - HEADER * scale, scale, extras=extras)
    assert not lay.hidden and not lay.unseen and lay.text and lay.rows == tracks
    assert len({p.row for p in lay.placed}) == tracks


def test_never_over_half_the_window_and_what_does_not_fit_is_said():
    bars = film(60)
    assert C.more_height(C.rows_wanted(bars, (), True, 50.0), HEADER, 1200) == 600
    lay = C.lay_out_states(bars, lambda t: 40 + 50.0 * t, 600 - HEADER)
    assert lay.text                                                          # too many tracks: packed by kind, with names
    many = [state(i, 0.0, 5.0, ("motion", str(i))) for i in range(60)]       # all at once: nothing can be packed
    lay = C.lay_out_states(many, lambda t: 40 + 50.0 * t, 300 - HEADER)
    assert lay.hidden


def test_moves_need_the_rows_they_are_packed_in():
    bars = [C.Bar(i, 0.0, 3.0, str(i)) for i in range(7)]
    assert C.rows_wanted(bars, (), False, 50.0) == 7
    assert C.rows_wanted([], (), False, 50.0) == 0 and C.rows_wanted([], (), True, 50.0) == 0
    assert C.more_height(0, HEADER, 1200) == 280


def test_the_words_of_a_drag_name_the_button():
    assert "More rows" in D.NO_ROOM and "More rows" in D.FOLDED


# -- the edge ----------------------------------------------------------------

pytest.importorskip("bpy")
from fresing_render.blender import areas, more_rows  # noqa: E402


def test_the_edge_reaches_every_height_with_strips_blender_can_make():
    """Each round is a strip no lower than Blender allows and small enough that Blender makes IT new, not the area."""
    rng = random.Random(856)
    for _ in range(3000):
        least = 32 * rng.choice((1, 1.25, 1.5, 2))
        window = rng.randint(700, 2100)
        now, want = rng.randint(60, window // 2), rng.randint(60, window // 2)
        above = window - now
        for n in range(13):
            px = areas.next_strip(now, want, above, least)
            if not px:
                break
            assert abs(px) >= least
            assert abs(px) <= areas.SHARE * (above if px > 0 else now)
            now, above = now + px, above - px
        if want >= 1.1 * least:                  # (lower is a time line folded to its header)
            assert n < 9 and abs(now - want) <= 1, (now, want, least)


# -- what is remembered ------------------------------------------------------

@pytest.fixture
def kept(tmp_path, monkeypatch):
    monkeypatch.setattr(more_rows, "_path", lambda: str(tmp_path / more_rows.FILE_NAME))
    monkeypatch.setattr(more_rows, "_KEPT", [None])
    return tmp_path / more_rows.FILE_NAME


def test_the_choice_is_kept_in_a_file_and_a_broken_one_is_never_pressed(kept):
    assert more_rows.load() == {"more": None, "low": C.LOW}
    more_rows.save(more=True, low=120.0)
    assert json.loads(kept.read_text()) == {"more": True, "low": 120.0}
    more_rows._KEPT[0] = None
    assert more_rows.load() == {"more": True, "low": 120.0}
    for text in ("", "[1]", '{"more": 5, "low": "x"}', '{"low": 1e9}', '{"low": null}'):
        kept.write_text(text)
        more_rows._KEPT[0] = None
        assert more_rows.load() == {"more": None, "low": C.LOW}, text


def test_nothing_happens_without_windows(kept):
    """The queue, the PC check and the kit have none."""
    import bpy
    assert more_rows.time_line() == (None, None)
    assert not bpy.ops.fresing.more_rows.poll() if hasattr(bpy.types, "FRESING_OT_more_rows") else True
    more_rows.save(more=True)
    assert more_rows.follow() is False
