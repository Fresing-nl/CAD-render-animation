"""Task 0513: the time before a Make starts (V3), the From – to piece (V2) and the 4:5 size (V8) – pure Python."""

import pytest

from fresing_render.core import estimate as E
from fresing_render.core import presets


def test_upright_4_5_is_1080_by_1350_and_keeps_every_stored_number():
    size = presets.compute("upright", "hd")
    assert (size.width, size.height) == (1080, 1350)
    assert "LinkedIn" in presets.FORMATS["upright"]["label"]
    keys = list(presets.FORMATS)
    assert keys.index("upright") == keys.index("social") + 1, "shown next to 9:16"
    # a project keeps the number: the old formats keep theirs, the new one comes last
    assert presets.FORMAT_NUMBERS[:13] == ("presentation", "widescreen", "classic", "photo", "square", "social",
                                           "web_banner", "brochure_a4", "flyer_a5", "poster_a3", "poster_a2",
                                           "letter", "custom")
    assert set(presets.FORMAT_NUMBERS) == set(presets.FORMATS) and presets.FORMAT_NUMBERS[-1] == "upright"


@pytest.mark.parametrize("secs, words", [
    (None, ""), (12, "under a minute on this PC"), (60, "about 1 min on this PC"), (14 * 60 + 10, "about 14 min on this PC"),
    (3600, "about 1 h on this PC"), (2.5 * 3600, "about 2 h 30 min on this PC"), (4.5 * 3600 + 120, "about 4 h 30 min on this PC"),
    (11.2 * 3600, "about 11 h on this PC")])
def test_the_time_in_words(secs, words):
    assert E.words(secs) == words


def test_short_words_for_the_question():
    assert E.short(30) == "under 1 min"
    assert E.short(2.5 * 3600) == "2 h 30 min"
    assert E.short(None) == ""


def test_when_it_asks_and_when_it_says_nothing():
    assert not E.says(20) and E.says(90)
    assert not E.asks(False, 9 * 60) and E.asks(False, 11 * 60), "a picture over ~10 min asks"
    assert not E.asks(True, 50 * 60) and E.asks(True, 61 * 60), "a video over ~1 h asks"
    assert not E.asks(True, None)


def test_a_video_is_its_first_frame_plus_every_other_frame():
    sp = E.Speed(setup=10.0, warm=1.0, rate=2.0, tail=0.5, frame_work=3.0)
    w, h, samples = 1000, 1000, 48                     # 1 MP
    frame = 1.0 + (2.0 * 48 * E.ADAPTIVE + 0.5)
    assert sp.frame(samples, w, h) == pytest.approx(frame)
    assert E.picture_seconds(sp, samples, w, h) == pytest.approx(10.0 - 1.0 + frame)
    one = E.video_seconds(sp, samples, w, h, 1, queued=False)
    assert one == pytest.approx(E.picture_seconds(sp, samples, w, h))
    assert E.video_seconds(sp, samples, w, h, 101, queued=False) == pytest.approx(one + 100 * (frame + 3.0))
    assert E.video_seconds(sp, samples, w, h, 101) == pytest.approx(E.START + one + 100 * (frame + 3.0))
    # a quarter of the pixels: a quarter of the sampling
    assert sp.frame(samples, 500, 500) == pytest.approx(1.0 + frame / 4 - 0.25)


def test_eevee_counts_whole_frames():
    sp = E.Speed(setup=4.0, warm=0.0, rate=0.5, eevee=True)
    assert sp.frame(0, 2000, 1000) == pytest.approx(1.0)


def test_the_piece_in_frames_and_words():
    frames = E.total_frames(20.0, 24)                 # 481 frames: frame f is at (f - 1) / 24 s
    assert frames == 481
    assert E.piece_frames(12.0, 14.5, 24, frames) == (289, 348)
    assert E.piece_words(12.0, 14.5, 24, frames) == "Renders 12.0 – 14.5 s (60 frames)"
    assert E.piece_suffix(289, 348, 24, frames) == "_12.0-14.5s"
    # the other way round, past the end, the end of the film
    assert E.piece_frames(14.5, 12.0, 24, frames) == (289, 348)
    assert E.piece_frames(18.0, 99.0, 24, frames) == (433, 481)
    assert E.piece_words(18.0, 20.0, 24, frames) == "Renders 18.0 – 20.0 s (49 frames)"
    assert E.is_whole(*E.piece_frames(0.0, 20.0, 24, frames), frames)
    assert E.piece_suffix(1, frames, 24, frames) == ""
    # a half frame always rounds up (Python's round() would give 12 for 12.5 and 14 for 13.5)
    assert E.piece_frames(0.4, 0.5, 25, 26) == (11, 13)
    assert E.piece_frames(0.42, 0.54, 25, 26) == (12, 14)
    # never empty
    assert E.piece_frames(5.0, 5.0, 25, 251) == (126, 126)
    assert E.piece_words(5.0, 5.0, 25, 251).endswith("(1 frame)")


def test_the_timeline_fills_from_to():
    assert E.timeline_piece(289, 348, 24, 20.0) == (12.0, 14.5)
    assert E.timeline_piece(1, 9999, 24, 20.0) == (0.0, 20.0), "kept inside the film"
    assert E.timeline_piece(500, 400, 24, 20.0) == (0.0, 20.0), "a backwards range: the whole film"


def test_a_time_tests_words_read_back():
    assert E.per_frame_of_test("2.3 s per frame on CPU: about 5 min for 126 frames at 1920x1080") == 2.3
    assert E.per_frame_of_test("Time test: 7 s for the only frame") == 7.0
    assert E.per_frame_of_test("waiting in the queue") is None


def test_make_it_smaller_offers_piece_draft_and_half_size_with_their_times():
    asked = []

    def secs(**change):
        asked.append(change)
        return {"piece": 600.0, "quality": 1200.0, "resolution": 1800.0}[next(iter(change))]

    out = E.smaller(True, secs, "final", "hd", ("Only 12.0 – 14.5 s", (289, 348)))
    assert [(c.key, c.label, c.seconds) for c in out] == [
        ("PIECE", "Only 12.0 – 14.5 s", 600.0), ("DRAFT", "Draft", 1200.0), ("HALF", "Half size (540p)", 1800.0)]
    assert asked == [{"piece": (289, 348)}, {"quality": "draft"}, {"resolution": "preview"}]
    # a picture has no piece; Draft is not offered twice; the smallest size has no half
    out = E.smaller(False, secs, "draft", "preview", ("x", (1, 2)))
    assert out == []
    out = E.smaller(False, lambda **c: None, "final", "4k", None)
    assert out == [], "a choice without a time is left out"
