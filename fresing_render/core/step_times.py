"""When each animation step starts and how long it lasts, from its two rules (task 0480b, study 0480 pick A).

No Blender here: ``work_out`` takes the steps top to bottom as plain records and gives every step its start and
length. ``blender/animation.py`` (``resolve_times``) writes them into the steps' typed Start / Duration before Build
and whenever a step changes.

Starts
    AFTER   after the one above: when the step above it ends (the first step: at 0 s)
    WITH    with the one above: when the step above it starts (the first step: at 0 s)
    AT      at a time: the typed Start (every step made before task 0480b reads so – nothing moves by itself)
    STATE   from the state before (task 0856e): when the last step before it that moves the same ends – that camera, that
            view, that pose –, wherever it stands in the list. What moves the same is ``key_states.related``'s answer.
            "Before" goes by the starts as they are: a step that gets longer pushes the ones after it along

Lasts
    OWN     its own time: the typed Duration (a G-code program's or an Assembly sequence's length is its own time)
    WHOLE   the whole animation: from its start to the end of the last step that does not last the whole animation
    SAME    as long as the one above
    REAL    at real speed (task 0856e): as long as its slowest joint needs (``Step.real``, worked out by the caller)

"The one above" is the nearest step above that is on and does not last the whole animation: a camera riding the whole
animation is a background track, so the step under it still follows the lift above it. So no rule can depend on
itself: a step only reads steps above it, and a whole-animation step only reads steps that are not. What can still
not be worked out (a whole-animation step with no other step, or one that starts after the last step ends) keeps its
typed length and says why in ``problem``.

"From state before" may look down the list too. A step that itself hangs on this one (it starts with it, or after
it) is never the state before it, so no circle can come of it.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

AFTER, WITH, AT, STATE = "AFTER", "WITH", "AT", "STATE"
OWN, WHOLE, SAME, REAL = "OWN", "WHOLE", "SAME", "REAL"

START_RULES = (AFTER, WITH, AT, STATE)
LENGTH_RULES = (OWN, WHOLE, SAME, REAL)

NO_OTHER = "Lasts the whole animation, but no other step has a length of its own: it keeps its own time"
AFTER_END = "Starts after the last step ends, so the whole animation leaves it no time: it keeps its own time"
NO_ABOVE = "No step above to take the length from: it keeps its own time"
NO_TRACK = "It moves nothing that another step moves too, so there is no state before it: it keeps the time it has"
NO_SPEED = "No joint it moves has a real speed: it keeps its own time"
OWN_SPEED = "It turns at the speed you gave it, for as long as you like: it keeps its own time"


@dataclass
class Step:
    start: float = 0.0                  # the typed values (used by AT / OWN, and when a rule cannot be worked out)
    duration: float = 0.0
    start_rule: str = AT
    length_rule: str = OWN
    enabled: bool = True
    instant: bool = False               # Show / Hide / Cut to: no length (ends where it starts)
    own_length: bool = False            # its length follows from something else (a G-code program, the parts)
    real: float | None = None           # REAL: the seconds the machine needs (None: no speed is known, or …
    why: str = NO_SPEED                 # … this is why it has no such length)
    span: object = None                 # STATE: what it moves (a ``key_states.Span``; None: its kind does not say)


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


def work_out(steps: list[Step], fps: int = 25) -> list[Times]:
    """Every step's start and length (seconds), in the order given (the list's order, top to bottom). ``fps`` is asked
    only by "From state before" (a view that arrives together with a pose starts one frame after it)."""
    steps = [_real(st) for st in steps]
    if any(start_rule_of(st) == STATE for st in steps):
        return _with_states(steps, fps)
    return _down(steps)


def _real(st: Step) -> Step:
    """At real speed = its own time, once the seconds are known."""
    if length_rule_of(st) != REAL or not st.real or st.real <= 0.0:
        return st
    return replace(st, length_rule=OWN, duration=st.real)


def _down(steps: list[Step]) -> list[Times]:
    """The rules that only look up the list."""
    out: list[Times | None] = [None] * len(steps)
    above = _above(steps)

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
            out[i] = Times(s, max(0.0, float(st.duration)), st.why if rule == REAL else "")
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


def _above(steps: list[Step]) -> list:
    """Per step the nearest one above it that is on and has a length of its own (None: there is none)."""
    out: list[int | None] = []
    last = None
    for i, st in enumerate(steps):
        out.append(last)
        if st.enabled and length_rule_of(st) != WHOLE:
            last = i
    return out


def _with_states(steps: list[Step], fps: int) -> list[Times]:
    """"From state before" as a typed start, worked out until nothing moves any more: a step that is pushed past the
    start of another one has that one before it from then on."""
    now = list(steps)
    seen = None
    for _ in range(len(steps) + 2):
        times = _states_once(steps, now, fps)
        starts = [t.start for t in times]
        if starts == seen:
            break
        seen = starts
        now = [replace(st, start=t.start, duration=t.duration) for st, t in zip(steps, times)]
    return times


def _states_once(steps: list[Step], now: list[Step], fps: int) -> list[Times]:
    """``now``: the steps with the starts and lengths they have, which say what comes before what."""
    from . import key_states as KS                 # (it imports this module)
    above = _above(steps)
    n = len(steps)

    def end(k: int) -> float:
        return now[k].start + (0.0 if steps[k].instant else now[k].duration)

    order = sorted(range(n), key=lambda k: (now[k].start, k))          # (as Build takes them)
    place = {k: p for p, k in enumerate(order)}
    hangs: dict[int, list] = {}                    # a step -> the ones its times hang on
    for i, st in enumerate(steps):
        up = above[i]
        hangs[i] = [up] if up is not None and (start_rule_of(st) in (AFTER, WITH) or length_rule_of(st) == SAME) else []

    def on(k: int, me: int) -> bool:
        """Do the times of ``k`` hang on ``me``?"""
        todo, been = [k], set()
        while todo:
            x = todo.pop()
            if x == me:
                return True
            if x not in been:
                been.add(x)
                todo += hangs[x]
        return False

    before: dict[int, list] = {}
    for i in order:                                # in time, so that a circle can only close through ``on``
        me = steps[i]
        if start_rule_of(me) != STATE or me.span is None or not me.span.track:
            continue
        before[i] = []
        for k in order[:place[i]]:
            o = steps[k]
            if o.enabled and o.span is not None and length_rule_of(o) != WHOLE and KS.related(me.span, o.span) \
                    and not on(k, i):
                before[i].append(k)
        hangs[i] = hangs[i] + before[i]

    todo = list(range(n))
    done: dict[int, Times] = {}
    typed = list(steps)
    while todo:                                    # each round works out what hangs on nothing open
        ready = [i for i in todo if not any(k in todo for k in hangs[i])]
        if not ready:                              # (cannot be: ``on`` keeps circles out)
            break
        for i in ready:
            if start_rule_of(steps[i]) != STATE:
                continue
            if i not in before:
                typed[i] = replace(steps[i], start_rule=AT)
                continue
            start = 0.0
            for k in before[i]:
                a, b = steps[k].span, steps[i].span
                together = KS.covers(a, b) and not steps[i].instant and a.role == b.role == KS.STATE \
                    and abs(end(k) - end(i)) < 0.5 / fps and now[k].start < now[i].start < end(i)
                if together:                       # a pose and a view that arrive together: the view one frame later
                    t = done[k].start + 1.0 / fps
                elif steps[k].own_length:          # (its last key lies at that very moment: the next whole frame)
                    t = KS.seconds_of(KS.frames_of(done[k].start, done[k].duration, fps, True)[1], fps)
                else:
                    t = done[k].end
                start = max(start, t)
            typed[i] = replace(steps[i], start_rule=AT, start=start)
        times = _down(typed)
        for i in ready:
            done[i] = times[i]
        todo = [i for i in todo if i not in ready]
    out = _down(typed)
    for i, st in enumerate(steps):
        if start_rule_of(st) == STATE and i not in before and not out[i].problem:
            out[i].problem = NO_TRACK
    return out


def follows(st: Step) -> tuple[bool, bool]:
    """(the start is set by a rule, the length is set by a rule): the typed fields show the worked-out numbers greyed."""
    return start_rule_of(st) != AT, length_rule_of(st) != OWN
