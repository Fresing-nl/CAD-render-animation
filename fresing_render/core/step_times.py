"""When each animation step starts and how long it lasts, from its two rules (task 0480b, study 0480 pick A).

No Blender here: ``work_out`` takes the steps top to bottom as plain records and gives every step its start and
length. ``blender/animation.py`` (``resolve_times``) writes them into the steps' typed Start / Duration before Build
and whenever a step changes.

Starts
    AFTER   after the one above: when the step above it ends (the first step: at 0 s)
    WITH    with the one above: when the step above it starts (the first step: at 0 s)
    AT      at a time: the typed Start (every step made before task 0480b reads so – nothing moves by itself)

Lasts
    OWN     its own time: the typed Duration (a G-code program's or an Assembly sequence's length is its own time)
    WHOLE   the whole animation: from its start to the end of the last step that does not last the whole animation
    SAME    as long as the one above

"The one above" is the nearest step above that is on and does not last the whole animation: a camera riding the whole
animation is a background track, so the step under it still follows the lift above it. So no rule can depend on
itself: a step only reads steps above it, and a whole-animation step only reads steps that are not. What can still
not be worked out (a whole-animation step with no other step, or one that starts after the last step ends) keeps its
typed length and says why in ``problem``.
"""

from __future__ import annotations

from dataclasses import dataclass

AFTER, WITH, AT = "AFTER", "WITH", "AT"
OWN, WHOLE, SAME = "OWN", "WHOLE", "SAME"

START_RULES = (AFTER, WITH, AT)
LENGTH_RULES = (OWN, WHOLE, SAME)

NO_OTHER = "Lasts the whole animation, but no other step has a length of its own: it keeps its own time"
AFTER_END = "Starts after the last step ends, so the whole animation leaves it no time: it keeps its own time"
NO_ABOVE = "No step above to take the length from: it keeps its own time"


@dataclass
class Step:
    start: float = 0.0                  # the typed values (used by AT / OWN, and when a rule cannot be worked out)
    duration: float = 0.0
    start_rule: str = AT
    length_rule: str = OWN
    enabled: bool = True
    instant: bool = False               # Show / Hide / Cut to: no length (ends where it starts)
    own_length: bool = False            # its length follows from something else (a G-code program, the parts)


@dataclass
class Times:
    start: float
    duration: float
    problem: str = ""

    @property
    def end(self) -> float:
        return self.start + self.duration


def length_rule_of(st: Step) -> str:
    """The length rule that counts: an instant step or one whose length follows from elsewhere has its own time."""
    if st.instant or st.own_length or st.length_rule not in LENGTH_RULES:
        return OWN
    return st.length_rule


def start_rule_of(st: Step) -> str:
    return st.start_rule if st.start_rule in START_RULES else AT


def work_out(steps: list[Step]) -> list[Times]:
    """Every step's start and length (seconds), in the order given (the list's order, top to bottom)."""
    out: list[Times | None] = [None] * len(steps)
    above: list[int | None] = []
    last = None                                   # the nearest step above that is on and has a length of its own
    for i, st in enumerate(steps):
        above.append(last)
        if st.enabled and length_rule_of(st) != WHOLE:
            last = i

    def start_of(i: int) -> float:
        st, a = steps[i], above[i]
        rule = start_rule_of(st)
        if rule == AT:
            return max(0.0, float(st.start))
        if a is None:
            return 0.0
        return out[a].start if rule == WITH else out[a].end

    for i, st in enumerate(steps):                # 1: every step with a length of its own, top to bottom
        rule = length_rule_of(st)
        if rule == WHOLE:
            continue
        s = start_of(i)
        if st.instant:
            out[i] = Times(s, 0.0)
        elif rule == SAME:
            a = above[i]
            out[i] = Times(s, out[a].duration) if a is not None else Times(s, max(0.0, float(st.duration)), NO_ABOVE)
        else:
            out[i] = Times(s, max(0.0, float(st.duration)))
    ends = [out[i].end for i, st in enumerate(steps) if out[i] is not None and st.enabled]
    last_end = max(ends) if ends else None
    for i, st in enumerate(steps):                # 2: the steps that last the whole animation
        if out[i] is not None:
            continue
        s = start_of(i)
        if last_end is None:
            out[i] = Times(s, max(0.0, float(st.duration)), NO_OTHER)
        elif last_end <= s + 1e-3:                # (stored in 32 bits: the same moment may read a hair later, task 0856g)
            out[i] = Times(s, max(0.0, float(st.duration)), AFTER_END)
        else:
            out[i] = Times(s, last_end - s)
    return [Times(round(t.start, 4), round(t.duration, 4), t.problem) for t in out]


def follows(st: Step) -> tuple[bool, bool]:
    """(the start is set by a rule, the length is set by a rule): the typed fields show the worked-out numbers greyed."""
    return start_rule_of(st) != AT, length_rule_of(st) != OWN
