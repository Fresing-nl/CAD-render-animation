"""0667 lead – 0551d `core/hand_keys.carry`: a hand key BEFORE its step, the step moved to start at 0 s (frame 1).

The docstring: "before the first it is spread between frame 1 and the window's new start (frame 1 stays frame 1) …
when a step moved to the very start leaves no room for the keys before it … None (they stay where they are)".
With the step's window 10–20 moved to 1–11, a key at frame 5 (before the motion) has no room: carry should give None.
It gives [5.0] – the key stays on frame 5, now INSIDE the moved step (its motion runs 1–11), so Build lays the
pre-motion value in the middle of the motion. With a second key inside the step (15) the result is [5, 6]: order kept,
so the 0551d order check does not catch it.

Run: ~/venv/bin/python -m pytest -q tasks/0667/lead/proofs/test_carry_before_window.py   (fails = the finding holds)
"""

from fresing_render.core.hand_keys import carry


def test_a_key_before_a_step_moved_to_the_start_has_no_room():
    assert carry([5], [["s", 10, 20]], {"s": (1, 11)}) is None


def test_a_key_before_and_one_inside():
    out = carry([5, 15], [["s", 10, 20]], {"s": (1, 11)})
    # the key at 5 was before the motion; any answer must keep it at or before the step's new start (frame 1) – or None
    assert out is None or out[0] <= 1.0, out
