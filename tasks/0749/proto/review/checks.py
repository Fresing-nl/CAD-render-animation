"""Study 0749 – the checks of one motion as plain arithmetic (DESIGN.md sections 5 and 6). No Blender.

A ``Check`` is plain data: {"id", "level": fine | look | problem, "says", "things": [Link], "numbers": {…}}.
Everything here takes numbers a scene already measured (``motions_bpy`` does the measuring with the app's own
functions) and answers in words – never a score.
"""
from __future__ import annotations

import hashlib
import json
import math

FINE, LOOK, PROBLEM = "fine", "look", "problem"
LEVELS = (FINE, LOOK, PROBLEM)
IDS = ("left_behind", "limits", "clash_on_the_way", "rod_stroke", "against", "way_round", "nothing_moves")

NEAR = 0.15            # m – 0593's rule: a part this close to the moved parts is taken to belong with them
FACTOR, EXTRA = 3.0, 0.1   # … and is "left behind" when it is afterwards more than 3 x + 100 mm away
CLASH_DEPTH = 0.0005   # m – the app's own "Clash depth" default: deeper than at the start by this much = a clash


def plural(n: int, word: str) -> str:
    try:
        from fresing_render.core.words import plural as p
        return p(n, word)
    except Exception:  # noqa: BLE001 – the pure tests may run without the app on the path
        return f"{n} {word}" + ("" if n == 1 else "s")


def check(id: str, level: str, says: str, things=(), numbers: dict | None = None) -> dict:
    assert id in IDS, id
    assert level in LEVELS, level
    return {"id": id, "level": level, "says": says, "things": list(things), "numbers": dict(numbers or {})}


def fine(id: str, says: str, numbers: dict | None = None) -> dict:
    return check(id, FINE, says, (), numbers)


def says_something(checks) -> bool:
    """True when any check is not "fine" (the list's filter "where a check says something")."""
    return any(c["level"] != FINE for c in checks)


def worst(checks) -> str:
    return max((c["level"] for c in checks), key=LEVELS.index, default=FINE)


def listed(names, most: int = 3) -> str:
    """'the trolley, the hook and 2 more' – names as a person reads them."""
    names = list(names)
    if not names:
        return ""
    head = [f"'{n}'" for n in names[:most]]
    rest = len(names) - len(head)
    if rest > 0:
        return ", ".join(head) + f" and {rest} more"
    if len(head) == 1:
        return head[0]
    return ", ".join(head[:-1]) + " and " + head[-1]


def show(kind: str, value: float, digits: int = 1) -> str:
    """A joint value in the unit a person reads: rad -> '75°', m -> '120 mm' (kind: ROTATE | SLIDE)."""
    if kind == "ROTATE":
        v = math.degrees(value)
        return f"{round(v, digits):g}°"
    v = value * 1000.0
    return f"{round(v, digits):g} mm"


def show_pair(kind: str, a: float, b: float) -> tuple:
    """Two values in words. Two numbers that differ are never printed the same: as many decimals as it takes to
    tell them apart (at most 6) – '34.96°' and '35°', never '35°' twice."""
    x = y = ""
    for digits in range(1, 7):
        x, y = show(kind, a, digits), show(kind, b, digits)
        if x != y or a == b:
            break
    return x, y


# ---------------------------------------------------------------------------------------------- left behind (0593)

def left_behind_names(gap_before: dict, gap_after: dict, near: float = NEAR, factor: float = FACTOR,
                      extra: float = EXTRA) -> list:
    """0593's rule on measured gaps (m): {part: nearest distance to the moved parts} before and after the move.
    A part within ``near`` before and further than ``factor`` x + ``extra`` after stayed behind."""
    out = []
    for name, g0 in gap_before.items():
        g1 = gap_after.get(name)
        if g1 is None or g0 >= near:
            continue
        if g1 > factor * g0 + extra:
            out.append(name)
    return sorted(out)


def left_behind(motion: str, gap_before: dict, gap_after: dict, labels: dict | None = None) -> dict:
    names = left_behind_names(gap_before, gap_after)
    if not names:
        return fine("left_behind", "Nothing that was close stays behind",
                    {"near_parts": sum(1 for g in gap_before.values() if g < NEAR)})
    shown = sorted({(labels or {}).get(n, n) for n in names})
    worst_one = max(names, key=lambda n: gap_after[n])
    verb = "stays where it was" if len(shown) == 1 else "stay where they were"
    return check("left_behind", PROBLEM, f"Left behind: {listed(shown)} {verb} when '{motion}' moves",
                 (), {"parts": len(names), "names": shown[:20],
                      "gap_before_mm": round(1000 * gap_before[worst_one]),
                      "gap_after_mm": round(1000 * gap_after[worst_one])})


# ---------------------------------------------------------------------------------------------- limits

def limits_settings(name: str, kind: str, use_limits: bool, lo: float, hi: float, value: float | None = None) -> list:
    """The limits by themselves: the wrong way round, the same, or the value now beyond them."""
    out = []
    if not use_limits:
        return out
    if lo > hi + 1e-9:
        out.append(check("limits", PROBLEM,
                         f"'{name}': the lowest value ({show(kind, lo)}) is above the highest ({show(kind, hi)}) – "
                         "the two are the wrong way round",
                         (), {"min": lo, "max": hi}))
    elif abs(hi - lo) <= (1e-6 if kind == "ROTATE" else 1e-7):
        out.append(check("limits", PROBLEM, f"'{name}': lowest and highest value are the same ({show(kind, lo)}) – "
                                            "it cannot move", (), {"min": lo, "max": hi}))
    if value is not None:
        a, b = min(lo, hi), max(lo, hi)
        tol = 1e-6 if kind == "ROTATE" else 1e-7
        if value < a - tol or value > b + tol:
            out.append(check("limits", LOOK, f"'{name}' stands at {show_pair(kind, value, a if value < a else b)[0]}, beyond its limits "
                                             f"({show(kind, a)} … {show(kind, b)})", (), {"value": value}))
    return out


def limits_wanted(name: str, kind: str, use_limits: bool, lo: float, hi: float, wants) -> list:
    """``wants`` = [(who asks, value, thing link or None)]: a step's target, a lead motion's row, a built program.
    One check per asker that goes beyond the limits: the limit is too small for what the film asks (or the film
    asks too much – the words say both numbers and leave the choice to the person)."""
    out = []
    if not use_limits:
        return out
    a, b = min(lo, hi), max(lo, hi)
    tol = 1e-6 if kind == "ROTATE" else 1e-7
    for who, v, thing in wants:
        if v < a - tol or v > b + tol:
            stop = a if v < a else b
            out.append(check("limits", PROBLEM,
                             "Limit too small: {} takes '{}' to {}, its limit stops it at {}".format(
                                 who, name, *show_pair(kind, v, stop)),
                             [thing] if thing else (), {"wanted": v, "limit": stop, "min": a, "max": b}))
    return out


def follower_limits(name: str, kind: str, use_limits: bool, lo: float, hi: float, reach) -> list:
    """A joint that follows another is never stopped by its own limits (the app only warns): say when its leader's
    range takes it beyond them. ``reach`` = (lowest, highest value it gets)."""
    if not use_limits or reach is None:
        return []
    a, b = min(lo, hi), max(lo, hi)
    r0, r1 = min(reach), max(reach)
    tol = 1e-6 if kind == "ROTATE" else 1e-7
    if r0 < a - tol or r1 > b + tol:
        return [check("limits", LOOK, f"'{name}' follows another joint and is taken to {show(kind, r0)} … "
                                      f"{show(kind, r1)}, beyond its own limits ({show(kind, a)} … {show(kind, b)}) "
                                      "– a follower is not stopped by them", (), {"reach": [r0, r1]})]
    return []


# ---------------------------------------------------------------------------------------------- against each other

def overlapping(windows) -> list:
    """``windows`` = [(joint, who, t0, t1)] (seconds or %): every pair that moves one joint at the same time.
    -> [(joint, who a, who b, from, to)]"""
    out = []
    ws = sorted(windows, key=lambda w: (w[0], w[2], w[3]))
    for i, (ja, wa, a0, a1) in enumerate(ws):
        for jb, wb, b0, b1 in ws[i + 1:]:
            if jb != ja:
                break
            lo, hi = max(a0, b0), min(a1, b1)
            if hi - lo > 1e-6:
                out.append((ja, wa, wb, lo, hi))
    return out


def against_steps(windows, unit: str = "s", things: dict | None = None) -> list:
    out = []
    for j, wa, wb, lo, hi in overlapping(windows):
        ths = [t for t in ((things or {}).get(wa), (things or {}).get(wb)) if t]
        out.append(check("against", PROBLEM,
                         f"Two motions work against each other: {wa} and {wb} both move '{j}' between "
                         f"{round(lo, 2):g} {unit} and {round(hi, 2):g} {unit} – the later one takes over",
                         ths, {"from": lo, "to": hi}))
    return out


def against_follower(step_words: str, joint: str, leader: str, thing=None) -> dict:
    return check("against", PROBLEM,
                 f"{step_words} moves '{joint}', but '{joint}' follows '{leader}' and moves with it: the step does "
                 f"nothing – move '{leader}' instead", [thing] if thing else ())


# ---------------------------------------------------------------------------------------------- the way round

UP, DOWN, OUT, IN, PLUS_X, PLUS_Y, PLUS_Z = "up", "down", "out", "in", "+x", "+y", "+z"
ROLE_WAYS = {"luff": UP, "jib": UP, "knuckle": UP, "telescope": OUT, "extension": OUT, "outrigger": OUT,
             "hoist": DOWN, "jack": DOWN}
_WORDS = ((UP, ("up", "lift", "lifts", "raise", "raises", "rises", "luff", "higher")),
          (DOWN, ("down", "lower", "lowers")),
          (OUT, ("out", "extend", "extends", "outwards")),
          (IN, ("in", "retract", "retracts", "inwards")))


def way_in_words(text: str) -> str:
    """What a name or a step's label promises about "+": 'Boom goes up' -> up, 'Trolley out' -> out, 'X' -> +x."""
    t = (text or "").strip().lower()
    if t in ("x", "y", "z") or (len(t) > 1 and t[0] in "xyz" and t[1] in " .-_" and "axis" in t):
        return "+" + t[0]
    words = [w.strip(".,:;()'\"") for w in t.replace("-", " ").split()]
    for way, keys in _WORDS:
        if any(w in keys for w in words):
            return way
    return ""


def way_done(d, away: float, tol: float = 1e-4) -> dict:
    """What a small + move did, measured: ``d`` = how far the moved parts' middle went (x, y, z in m), ``away`` =
    how much further it is from what it sits on (m). -> {"up": …, "out": …, "+x": …} each +1 / −1 / 0."""
    def sign(v):
        return 0 if abs(v) <= tol else (1 if v > 0 else -1)
    return {UP: sign(d[2]), DOWN: -sign(d[2]), OUT: sign(away), IN: -sign(away),
            PLUS_X: sign(d[0]), PLUS_Y: sign(d[1]), PLUS_Z: sign(d[2])}


WAY_SAYS = {UP: "up", DOWN: "down", OUT: "out (away from what it sits on)", IN: "in (towards what it sits on)",
            PLUS_X: "towards +X", PLUS_Y: "towards +Y", PLUS_Z: "towards +Z (up)"}
OPPOSITE = {UP: "down", DOWN: "up", OUT: "in", IN: "out", PLUS_X: "towards −X", PLUS_Y: "towards −Y",
            PLUS_Z: "towards −Z (down)"}


def plus_words(kind: str, done: dict, d, away: float) -> str:
    """The card's line "what + does", for a person: '+ lifts', '+ moves towards +X', '+ moves out'."""
    size = (d[0] ** 2 + d[1] ** 2 + d[2] ** 2) ** 0.5
    if size <= 1e-4:
        return "+ " + ("turns in place" if kind == "ROTATE" else "moves nothing that can be measured")
    parts = []
    big = max(range(3), key=lambda i: abs(d[i]))
    if abs(d[2]) >= 0.5 * size:
        parts.append("lifts" if d[2] > 0 else "lowers")
    else:
        parts.append(f"moves towards {'+' if d[big] > 0 else '−'}{'XYZ'[big]}")
    if abs(away) >= 0.7 * size and abs(d[2]) < 0.9 * size:
        parts.append("out, away from what carries it" if away > 0 else "in, towards what carries it")
    return "+ " + " and ".join(parts)


def way_round(name: str, promises, done: dict) -> list:
    """``promises`` = [(who says it, way, thing link or None, sign)]: the joint's own name or role (sign +1), a
    step or lead row that takes the joint towards + (sign +1) or − (sign −1) and whose words say where it should
    go. One check per broken promise; an empty list when nothing promises anything (the card still says what +
    does, for the person to judge)."""
    out = []
    for who, way, thing, sign in promises:
        got = done.get(way, 0) * (1 if sign >= 0 else -1)
        if got < 0:
            out.append(check("way_round", PROBLEM,
                             f"The wrong way round: {who} should go {WAY_SAYS[way]}, but '{name}' goes "
                             f"{OPPOSITE[way]}", [thing] if thing else (), {"way": way}))
        elif got == 0 and way in (UP, DOWN, OUT, IN):
            out.append(check("way_round", LOOK,
                             f"{who} should go {WAY_SAYS[way]}, but '{name}' does not move that way at all",
                             [thing] if thing else (), {"way": way}))
    return out


# ---------------------------------------------------------------------------------------------- rod and stroke

def rod_stroke(cyl: str, full: float, strokes, joint: str = "", kind: str = "ROTATE") -> dict:
    """``strokes`` = [(the arm joint's value, how far the rod is out (m))] over the motion. The rod must stay
    between 0 (fully in) and ``full`` (the cylinder's stroke)."""
    tol = 1e-5 + 1e-4 * max(full, 0.0)          # a tenth of a mm per metre of stroke: the limits are worked out
    under = [(v, s) for v, s in strokes if s < -tol]             # from this very stroke and round a hair
    over = [(v, s) for v, s in strokes if s > full + tol]
    nums = {"full_mm": round(full * 1000, 1), "least_mm": round(min(s for _v, s in strokes) * 1000, 1),
            "most_mm": round(max(s for _v, s in strokes) * 1000, 1)} if strokes else {}
    if over:
        v, s = max(over, key=lambda x: x[1])
        at = f" when '{joint}' is at {show(kind, v)}" if joint else ""
        return check("rod_stroke", PROBLEM,
                     f"Rod past its stroke: '{cyl}' has to come out {round(s * 1000):g} mm{at}, its stroke is "
                     f"{round(full * 1000):g} mm – the rod leaves the barrel", (), nums)
    if under:
        v, s = min(under, key=lambda x: x[1])
        at = f" when '{joint}' is at {show(kind, v)}" if joint else ""
        return check("rod_stroke", PROBLEM,
                     f"Rod pushed in too far: '{cyl}' would have to be {round(-s * 1000):g} mm shorter than fully "
                     f"in{at}", (), nums)
    return fine("rod_stroke", f"The rod of '{cyl}' stays inside its stroke "
                              f"({nums.get('least_mm', 0):g} … {nums.get('most_mm', 0):g} of {round(full * 1000):g} mm)"
                if strokes else f"'{cyl}': no motion to check", nums)


# ---------------------------------------------------------------------------------------------- clashes on the way

def clash_rows(rows, depth: float = CLASH_DEPTH) -> list:
    """``rows`` = [(part that moves, part that does not, value, depth now (m), depth at the start (m))] – every
    pair looked at. -> the pairs that go ``depth`` deeper into each other than at the start, the deepest moment
    of each: [(moves, stands, value, how much deeper (m))], deepest first."""
    best = {}
    for a, b, v, d, d0 in rows:
        more = d - d0
        if more > depth and more > best.get((a, b), (None, 0.0))[1]:
            best[(a, b)] = (v, more)
    return sorted(((a, b, v, m) for (a, b), (v, m) in best.items()), key=lambda r: -r[3])


def clash_on_the_way(motion: str, kind: str, rows, moments: int, labels: dict | None = None,
                     depth: float = CLASH_DEPTH) -> dict:
    hits = clash_rows(rows, depth)
    if not hits:
        return fine("clash_on_the_way", f"Runs into nothing on the way ({plural(moments, 'moment')} looked at)",
                    {"moments": moments, "pairs": len({(r[0], r[1]) for r in rows})})
    lab = labels or {}
    a, b, v, more = hits[0]
    rest = f" – and {plural(len(hits) - 1, 'more pair')}" if len(hits) > 1 else ""
    return check("clash_on_the_way", PROBLEM,
                 f"Runs into something on the way: '{lab.get(a, a)}' goes {round(more * 1000, 1):g} mm into "
                 f"'{lab.get(b, b)}' at {show(kind, v)}{rest}", (),
                 {"moments": moments, "pairs": [[lab.get(x, x), lab.get(y, y), round(m * 1000, 2)]
                                                for x, y, _v, m in hits[:20]], "clashes": len(hits)})


def nothing_moves(name: str, moved: int, shown: int) -> dict:
    if moved == 0:
        return check("nothing_moves", LOOK, f"'{name}' moves no part")
    if shown == 0:
        return check("nothing_moves", LOOK, f"'{name}' moves {plural(moved, 'part')}, but none of them can be seen "
                                            "(all hidden)")
    return fine("nothing_moves", f"Moves {plural(moved, 'part')}", {"parts": moved, "shown": shown})


# ---------------------------------------------------------------------------------------------- the mark's print

PRINT_PARTS = ("axis", "limits", "follows", "parts", "places", "below", "values")
PART_WORDS = {"axis": "its axis or pivot changed", "limits": "its limits changed",
              "follows": "what it follows, or the ratio, changed", "parts": "the parts it moves changed",
              "places": "one of its parts was moved or replaced in the model",
              "below": "what it sits on changed its axis", "values": "its values changed"}


def rounded(x, step: float = 1e-5):
    """Numbers as the print sees them (DESIGN section 6: 0.01 mm / 0.001°; 1e-5 m and 1e-5 rad = 0.0006°)."""
    if isinstance(x, bool) or x is None or isinstance(x, str):
        return x
    if isinstance(x, (int,)):
        return x
    if isinstance(x, float):
        v = round(x / step) * step
        return 0.0 if abs(v) < step / 2 else float(f"{v:.6f}")
    if isinstance(x, dict):
        return {str(k): rounded(v, step) for k, v in sorted(x.items())}
    return [rounded(v, step) for v in x]


def _h(obj) -> str:
    return hashlib.sha1(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()[:8]


def print_of(inputs: dict) -> dict:
    """``inputs`` = {"kind": …, "axis": …, "limits": …, "follows": …, "parts": …, "places": …, "below": …,
    "values": …} (any may be missing). -> {"print": one short hash, "parts": {name: its own short hash}} – the
    parts let a fallen mark say WHY in words without a check in any button."""
    parts = {k: _h(rounded(inputs[k])) for k in PRINT_PARTS if k in inputs}
    return {"print": _h([inputs.get("kind", ""), parts]), "parts": parts}


def why_fell(old: dict, new: dict) -> list:
    """The words for every part of the print that differs (old / new = ``print_of`` results' "parts")."""
    out = [PART_WORDS[k] for k in PRINT_PARTS if old.get(k) != new.get(k)]
    return out or ["it changed"]
