"""Task 0878b: what the app says about the render server (core/server_words.py)."""

from fresing_render.core import queue_words as QW
from fresing_render.core import server_words as SW

HELLO = {"protocol": 1, "user": "anna", "cards": 2, "apps": {"0.3.1": "5.2.3 LTS"}, "free_gb": 1234.5}


def test_the_connection_in_words():
    ok, lines = SW.hello_lines(HELLO, "0.3.1", "5.2.3 LTS")
    assert ok and lines == ["It answers: 2 graphics cards, 1,234 GB free", "It has your version of the app (0.3.1)"]
    ok, lines = SW.hello_lines(dict(HELLO, cards=1), "0.3.2", "5.2.3 LTS")
    assert not ok and "1 graphics card," in lines[0] and "does not have your version of the app (0.3.2), only: 0.3.1" in lines[1]
    ok, lines = SW.hello_lines(HELLO, "0.3.1", "5.2.4 LTS")
    assert not ok and "it has Blender 5.2.3 LTS, this PC has 5.2.4 LTS" in lines[1]
    assert SW.hello_lines({"error": "No"}, "1", "1") == (False, ["No"])
    assert SW.hello_lines({}, "1", "1") == (False, ["What answers at this address is not a Fresing Render server"])
    assert SW.hello_lines({"cards": 1, "apps": None}, "1", "1")[1][1].endswith("only: none. It refuses projects until it "
                                                                              "has the same")


def test_what_goes_there():
    assert SW.goes_line(312.4e6, False) == ("Up to 312 MB go to the server. It is deleted there when everything is back, the "
                                            "rest after 7 days")
    assert SW.goes_line(1.26e9, True) == "Up to 1.3 GB go to the server. All of it is deleted there when everything is back"
    assert SW.goes_line(None, False).startswith("The project and its files go to the server. ")
    assert SW.size_words(3e5) == "less than 1 MB"


def test_what_is_sent_out_of_the_senders_line():
    assert SW.sending("Sending the project to the server: 12 of 340 MB") == (12, 340)
    assert SW.sending("Frame 12 of 340 on the server") is None and SW.sending("") is None


LOG = """--- log_0.txt
frame 3: render 1.2 s, save 0.1 s
[a1] 12% Frame 3 of 9 on GPU (1.3 s per frame, about 8 s left)
[a1] 13% Frame 3 of 9 on GPU (1.3 s per frame, about 8 s left)
frame 5: render 1.2 s, save 0.1 s
[a1] 40% Frame 5 of 9 on GPU (1.3 s per frame, about 8 s left)
frame 1: render 1.0 s, save 0.1 s
[b2] 40% Frame 1 of 2 on GPU (1.3 s per frame, about 8 s left)
frame 2: render 1.0
--- log_1.txt
frame 4: render 2.2 s, save 0.1 s
[a1] 40% Frame 4 of 9 on GPU (2.3 s per frame, about 8 s left)
"""


def test_which_card_made_which_frame():
    got = SW.frames_by_card(LOG)
    assert got == {"a1": {0: {3, 5}, 1: {4}}, "b2": {0: {1}}}
    assert SW.cards_line(got["a1"]) == "Card 1: 2 frames, card 2: 1 frame"
    assert SW.cards_line(got["a1"], 3) == "Card 1: 2 frames, card 2: 1 frame"
    assert SW.cards_line(got["a1"], 7) == "Of 3 frames seen – card 1: 2, card 2: 1"      # the log's beginning is gone
    assert SW.cards_line({}) == SW.cards_line(None) == "Frames per card: not known yet"
    seen = {}
    SW.add_frames(seen, got)
    SW.add_frames(seen, {"a1": {1: {4, 5, 6}}})
    assert seen["a1"] == {0: {3, 5}, 1: {4, 6}}               # never counted twice
    assert SW.frames_by_card("") == {} and SW.frames_there("Frame 7 of 9 on the server (…)") == 7


def test_refusals():
    for text in ("The server refused: it does not know this PC's key", "The key of the render server is not a whole one",
                 "Picture 3 stopped the server's Blender 3 times", "…: the server cannot render it. Render it on this PC"):
        assert SW.is_refusal(text), text
    assert not SW.is_refusal("The animation was deleted") and not SW.is_refusal("")


def test_the_row_while_the_server_opens_the_project():
    assert QW.picture_state("Waiting on the server", 0.0) == "starting"
