"""The words and numbers of the "Making the Learning hub" progress card (task 0275). No Blender: tested alone.

The card itself (drawing, clicks) is ``blender/hub_progress.py``; the build's own progress is read by
``tour.read_progress`` (``done`` projects of ``total``, the ``step`` being made)."""

from __future__ import annotations

STEP = 30.0                  # seconds: the time left is shown in steps of this size and moves slowly
PRIOR = 8                    # projects: how much the expected time weighs against what was measured so far


def fraction(done: int, total: int) -> float:
    """How full the bar is: the projects finished, 0 … 1."""
    if total <= 0:
        return 0.0
    return max(0.0, min(1.0, done / total))


def project_line(done: int, total: int, step: str = "") -> str:
    """"project 4 of 23 – Crane" (the one being made = done + 1)."""
    total = max(total, 1)
    now = min(max(done, 0) + 1, total)
    return f"project {now} of {total}" + (f" – {step}" if step else "")


def button_text(done: int, total: int) -> str:
    """The Learning hub button while the hub is still being made (task 0713, 0436 B-row 10): the click does not open a
    window, so the button says why – "Still being made – 28 of 71" (the projects finished of all of them)."""
    total = max(int(total), 1)
    return f"Learning hub still being made – {min(max(int(done), 0), total)} of {total}"


def seconds_left(done: int, total: int, elapsed: float, expected_total: float, first: tuple = (0.0, 0)) -> float:
    """What is left, from the time per project made so far; before one is made, from the expected total.
    ``first`` = (elapsed, done) when the build first said how far it was: the start of its Blender is no project's
    time (task 0852f). The first ``PRIOR`` projects' worth of the expectation steadies the first few."""
    total = max(total, 1)
    made = done - first[1]
    if made <= 0 or elapsed <= first[0]:
        return max(0.0, expected_total - max(elapsed, 0.0))
    per = (PRIOR * expected_total / total + elapsed - first[0]) / (PRIOR + made)
    return max(0.0, per * (total - done))


def settle(new: float, previous: float | None) -> float:
    """The number to show: in steps of ``STEP`` and going down (B1 row 11: "about 1 min left" grew to 2). It goes up
    only when what was shown is far off – by half and two minutes –, else it would stand still until the build has
    caught up with it (task 0852f: "about 3 minutes" for ten)."""
    new = STEP * -(-max(new, 0.0) // STEP)                 # round up to a step
    if previous is None or (new >= previous * 1.5 and new - previous >= 120.0):
        return new
    return min(new, previous)


def left_text(seconds: float) -> str:
    if seconds < 45:
        return "less than a minute left"
    return f"about {max(1, round(seconds / 60))} min left"


def intro(minutes: int) -> str:
    n = max(1, minutes)
    return ("Fresing Render is building small sample projects with every function set up – about "
            f"{n} minute{'s' if n != 1 else ''} on a PC like yours.")


KEEP_WORKING = "You can keep working. The progress also shows in the bottom-left corner."
STOP_ASK = "Stop making the Learning hub? The projects made so far are kept; make it again to finish the rest."
