"""The motion checks in words (task 0778, review RV2; study 0749 DESIGN sections 5 and 6, v2 / v3). No Blender.

Every motion of a project – a joint, a coupling, a cylinder, a mechanism, a lead motion, an animation's motion step – is
checked without AI and the answer is a sentence, never a score::

    Check = {"id": "left_behind", "level": "fine" | "look" | "problem",
             "says": "Left behind: 'WHEEL' stays where it was when 'Trolley' moves",
             "things": [Link, …], "numbers": {"gap_before_mm": 74, "gap_after_mm": 736}}

The seven checks (``IDS``): ``left_behind`` (0593's rule: within 150 mm before, more than 3 x + 100 mm after),
``limits`` (a value, a step's target, a lead row or a program beyond the joint's limits; limits the wrong way round or
the same), ``clash_on_the_way`` (this motion's parts against what does not move with them AND against each other, a
few moments, a budget), ``rod_stroke`` (the rod out of its barrel or pushed in too far), ``against`` (two motions on
one joint at once, a step on a follower, two lead rows), ``way_round`` ("+" against what its name, role, steps, the
CNC machine or the mechanism say) and ``nothing_moves`` (no part, or none that can be seen).

**Three levels.** A remark inside what the film and the lead motions ask is a **problem**; one that only the limits
allow is **look** ("… – only beyond what the film and the lead motions use (0° … 15°); its limits allow it"); the rest
is **fine**. Several remarks of one kind on one motion become one line (``merged``). **From the base outwards:** the
list goes from the standing model out (``base_outwards``), and a remark that a motion lower in the chain already made
is said there only (``said_once``) – the later motion says "Said at …".

Numbers in a sentence are shown so two that differ never read the same (``show_pair``). The "checked" mark (section 6)
is a print of seven parts (``print_of``), so a fallen mark says why (``why_fell``).

Everything here takes numbers a scene already measured – ``blender/review_motions.py`` measures them with the app's own
functions.
"""

from __future__ import annotations

import hashlib
import json
import math

FINE, LOOK, PROBLEM = "fine", "look", "problem"
LEVELS = (FINE, LOOK, PROBLEM)
IDS = ("left_behind", "limits", "clash_on_the_way", "rod_stroke", "against", "way_round", "nothing_moves")
ID_WORDS = {"left_behind": "Left behind", "limits": "Limits", "clash_on_the_way": "Clashes on the way",
            "rod_stroke": "Rod and stroke", "against": "Against each other", "way_round": "The way round",
            "nothing_moves": "What it moves"}
KINDS = ("joint", "coupling", "cylinder", "mechanism", "lead", "step")
KIND_WORDS = {"joint": "joint", "coupling": "coupling (a joint that follows another)", "cylinder": "cylinder",
              "mechanism": "mechanism", "lead": "lead motion", "step": "animation step"}
LINK_KIND = {"coupling": "joint"}          # a review step's kind -> the kind of its link (core/review_things.KINDS)

NEAR = 0.15            # m – 0593's rule: a part this close to the moved parts is taken to belong with them
FACTOR, EXTRA = 3.0, 0.1   # … and is "left behind" when it is afterwards more than 3 x + 100 mm away
CLASH_DEPTH = 0.0005   # m – the app's own "Clash depth" default: deeper than at the start by this much = a clash
ANGLE_TOL = 1e-6       # rad: a value "at" a limit
SLIDE_TOL = 1e-7       # m
MERGE = ("limits", "way_round", "against")  # kinds whose several remarks on one motion become one line
MOST_THINGS = 8        # links a check keeps
MOST_MORE = 20         # merged remarks kept in a check's numbers


def plural(n: int, word: str) -> str:
    from .words import plural as p
    return p(n, word)


def check(id: str, level: str, says: str, things=(), numbers: dict | None = None) -> dict:
    if id not in IDS:
        raise ValueError(f"no check {id!r}")
    if level not in LEVELS:
        raise ValueError(f"no level {level!r}")
    return {"id": id, "level": level, "says": says, "things": [t for t in things if t][:MOST_THINGS],
            "numbers": dict(numbers or {})}


def fine(id: str, says: str, numbers: dict | None = None) -> dict:
    return check(id, FINE, says, (), numbers)


def says_something(checks) -> bool:
    """True when any check is not "fine" (the list's filter "where a check says something")."""
    return any(c["level"] != FINE for c in checks)


def worst(checks) -> str:
    return max((c["level"] for c in checks), key=LEVELS.index, default=FINE)


def capital(s: str) -> str:
    return s[:1].upper() + s[1:]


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
    if not math.isfinite(value):
        return "?"
    v = round(math.degrees(value) if kind == "ROTATE" else value * 1000.0, digits)
    t = f"{0.0 if v == 0 else v:.{digits}f}".rstrip("0").rstrip(".")      # never :g – it keeps only 6 digits
    return f"{t}°" if kind == "ROTATE" else f"{t} mm"


def show_pair(kind: str, a: float, b: float) -> tuple:
    """Two values in words. Two numbers that differ are never printed the same: as many decimals as it takes to tell
    them apart (at most 6) – '34.96°' and '35°', never '35°' twice (v3)."""
    x = y = ""
    for digits in range(1, 7):
        x, y = show(kind, a, digits), show(kind, b, digits)
        if x != y or a == b:
            break
    return x, y


def tol_of(kind: str) -> float:
    return ANGLE_TOL if kind == "ROTATE" else SLIDE_TOL


# ---------------------------------------------------------------------------------------------- the three levels

def inside(v: float, rng: tuple, span: float) -> bool:
    """``v`` lies in what the film and the lead motions ask (``rng``), with a hair of the swept ``span``."""
    return rng[0] - 1e-6 - 1e-3 * span <= v <= rng[1] + 1e-6 + 1e-3 * span


def beyond(c: dict, kind: str, rng: tuple) -> dict:
    """A remark that only holds beyond what the film asks: something to look at, said so (v2's level rule)."""
    c = dict(c, numbers=dict(c.get("numbers") or {}))
    c["level"] = LOOK
    if abs(rng[1] - rng[0]) < 1e-9:
        c["says"] += " – no film or lead motion moves it yet; its limits allow it"
    else:
        c["says"] += (f" – only beyond what the film and the lead motions use ({show(kind, rng[0])} … "
                      f"{show(kind, rng[1])}); its limits allow it")
    c["numbers"]["beyond_the_film"] = True
    return c


# ---------------------------------------------------------------------------------------------- left behind (0593)

def left_behind_names(gap_before: dict, gap_after: dict, near: float = NEAR, factor: float = FACTOR,
                      extra: float = EXTRA) -> list:
    """0593's rule on measured gaps (m): {part: nearest distance to the moved parts} before and after the move.
    A part within ``near`` before and further than ``factor`` x + ``extra`` after stayed behind."""
    out = []
    for name, g0 in gap_before.items():
        g1 = gap_after.get(name)
        if g1 is None or not math.isfinite(g0) or g0 >= near:
            continue
        if g1 > factor * g0 + extra:
            out.append(name)
    return sorted(out)


def left_behind(motion: str, gap_before: dict, gap_after: dict, labels: dict | None = None,
                at: str = "") -> dict:
    names = left_behind_names(gap_before, gap_after)
    if not names:
        return fine("left_behind", "Nothing that was close stays behind",
                    {"near_parts": sum(1 for g in gap_before.values() if g < NEAR)})
    lab = labels or {}
    shown = sorted({lab.get(n, n) for n in names})
    worst_one = max(names, key=lambda n: gap_after[n])
    verb = "stays where it was" if len(shown) == 1 else "stay where they were"
    return check("left_behind", PROBLEM, f"Left behind: {listed(shown)} {verb} when '{motion}' moves"
                 + (f" (at {at})" if at else ""),
                 (), {"parts": len(names), "names": shown[:MOST_MORE],
                      "gap_before_mm": round(1000 * gap_before[worst_one], 1),
                      "gap_after_mm": round(1000 * gap_after[worst_one], 1)})


# ---------------------------------------------------------------------------------------------- limits

def limits_settings(name: str, kind: str, use_limits: bool, lo: float, hi: float, value: float | None = None) -> list:
    """The limits by themselves: the wrong way round (the app sorts them silently), the same, or the value now
    beyond them."""
    out = []
    if not use_limits:
        return out
    tol = tol_of(kind)
    if lo > hi + 1e-9:
        out.append(check("limits", PROBLEM,
                         f"'{name}': the lowest value ({show(kind, lo)}) is above the highest ({show(kind, hi)}) – "
                         "the two are the wrong way round", (), {"min": lo, "max": hi}))
    elif abs(hi - lo) <= tol:
        out.append(check("limits", PROBLEM, f"'{name}': lowest and highest value are the same ({show(kind, lo)}) – "
                                            "it cannot move", (), {"min": lo, "max": hi}))
    if value is not None and math.isfinite(value):
        a, b = min(lo, hi), max(lo, hi)
        if value < a - tol or value > b + tol:
            edge = a if value < a else b
            out.append(check("limits", LOOK, f"'{name}' stands at {show_pair(kind, value, edge)[0]}, beyond its "
                                             f"limits ({show(kind, a)} … {show(kind, b)})", (), {"value": value}))
    return out


def limits_wanted(name: str, kind: str, use_limits: bool, lo: float, hi: float, wants) -> list:
    """``wants`` = [(who asks, value, link or None)]: a step's target, a lead motion's row, a program's travel. One
    check per asker that goes beyond the limits – the words say both numbers and leave the choice to the person."""
    out = []
    if not use_limits:
        return out
    a, b = min(lo, hi), max(lo, hi)
    tol = tol_of(kind)
    for who, v, thing in wants:
        if not math.isfinite(v):
            continue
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
    tol = tol_of(kind)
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


def against_steps(windows, unit: str = "s", things: dict | None = None, where: str = "") -> list:
    out = []
    for j, wa, wb, lo, hi in overlapping(windows):
        ths = [t for t in ((things or {}).get(wa), (things or {}).get(wb)) if t]
        out.append(check("against", PROBLEM,
                         f"Two motions work against each other: {wa} and {wb} both move '{j}' between "
                         f"{round(lo, 2):g} {unit} and {round(hi, 2):g} {unit} – the later one takes over" + where,
                         ths, {"from": lo, "to": hi}))
    return out


def against_follower(step_words: str, joint: str, leader: str, thing=None) -> dict:
    return check("against", PROBLEM,
                 f"{capital(step_words)} moves '{joint}', but '{joint}' follows '{leader}' and moves with it: the step "
                 f"does nothing – move '{leader}' instead", [thing] if thing else ())


def against_ring(step_words: str, joint: str, why: str, thing=None) -> dict:
    """A step or row on a joint its closed ring works out (task 0857f); ``why``: ``loops.why_not``."""
    return check("against", PROBLEM, f"{capital(step_words)} moves '{joint}', but {why}", [thing] if thing else ())


# ---------------------------------------------------------------------------------------------- the way round

UP, DOWN, OUT, IN, PLUS_X, PLUS_Y, PLUS_Z = "up", "down", "out", "in", "+x", "+y", "+z"
OUT_ROLES = ("telescope", "extension", "outrigger")   # where "out" in a name or a step is clear: away from the base
ROLE_WAYS = {"luff": UP, "jib": UP, "knuckle": UP, "telescope": OUT, "extension": OUT, "outrigger": OUT,
             "hoist": DOWN, "jack": DOWN}          # the crane roles' own "+ = …" (props.FRJoint.role)
BY_NAME = ""         # ``way_round``'s "who" for the joint's own name: a name is no promise (owner, 22 Dec 2026), only "look"
# English, Dutch, German. Never "luff" (it goes both ways), "lower" ("the lower boom" names a place) or "op" / "auf"
_WORDS = ((UP, "up upwards lifts raise raises rises higher omhoog opwaarts stijgt heffen hijsen hijst "
               "hoch rauf herauf hinauf aufwärts hebt heben anheben hochfahren hochklappen"),
          (DOWN, "down downwards lowers omlaag neer neerwaarts zakt zakken daalt dalen neerlaten "
                 "runter herunter hinunter abwärts senkt senken absenken herunterfahren runterfahren herunterlassen"),
          (OUT, "out extend extends outwards uit uitwaarts uitschuiven uitschuift aus raus heraus hinaus auswärts ausfahren"),
          (IN, "in retract retracts inwards inwaarts inschuiven inschuift intrekken ein rein herein hinein einwärts "
               "einfahren einziehen"))
_WAY = {w: way for way, words in _WORDS for w in words.split()}
_TWO = {("naar", "boven"): UP, ("nach", "oben"): UP, ("naar", "beneden"): DOWN, ("nach", "unten"): DOWN,
        ("naar", "buiten"): OUT, ("nach", "außen"): OUT, ("nach", "aussen"): OUT,
        ("naar", "binnen"): IN, ("nach", "innen"): IN}
_LITTLE = set("in ein out aus uit".split())       # also "in the cradle", "uit de houder": a way only at the end or before …
_AFTER = set("again fully slowly first now then slightly weer langzaam eerst wieder ganz langsam zuerst by to".split())
# words that go with "up" or "down" and then say no way: pick up, set up, hold down, shut down …
_WITH = set("pick set clean warm start power line speed close hook lock boot shut slow cool break tie clamp hold keep "
            "stay count".split())
_HOLD = set("hold holds holding keep keeps keeping stay stays staying houden houdt vasthouden blijft blijven halten hält "
            "festhalten bleibt bleiben".split())             # "keep the boom up": it stays where it is
# from here on the words say when or from where, not which way: "slew with the boom up", "from up"
_CUT = set("with when while after before until from met terwijl wanneer als nadat voordat tot van vanaf mit wenn während "
           "nachdem bevor bis von vom".split())


def _bare(word: str) -> set:
    """'picks', 'picking', 'setting' -> with 'pick', 'set' beside it."""
    out = {word}
    if word.endswith("s"):
        out.add(word[:-1])
    if word.endswith("ing"):
        out |= {word[:-3], word[:-4], word[:-3] + "e"}
    return out


def way_in_words(text: str) -> str:
    """What a name or a step's label promises about "+": 'Boom goes up' -> up, 'Giek omlaag' -> down. Two promises that
    disagree ('up and down') promise nothing; nor does a word that belongs to another one ('Hold down lever', 'Pick up
    arm', 'Set up slide') or that says when ('Slew with the boom up')."""
    t = (text or "").strip().lower()
    words = [w.strip(".,:;()'\"!?") for w in t.replace("_", " ").replace("/", " ").split()]   # "set-up" is no "up"
    words = [w for w in words if w]
    end = next((i for i, w in enumerate(words) if w in _CUT), len(words))
    if any(w in _HOLD for w in words[:end]):
        return ""
    found = set()
    for i, w in enumerate(words[:end]):
        before, after = words[i - 1] if i else "", words[i + 1] if i + 1 < len(words) else ""
        way = _TWO.get((before, w)) or _WAY.get(w, "")
        if not way or w in ("up", "down") and _bare(before) & _WITH or w in _LITTLE and after and after not in _AFTER \
                and after not in _CUT and after not in ("and", "or", "en", "of", "und", "oder"):
            continue
        found.add(way)
    return found.pop() if len(found) == 1 else ""


def way_done(d, away: float, tol: float = 1e-4) -> dict:
    """What a small + move did, measured: ``d`` = how far the moved parts' middle went (x, y, z in m), ``away`` =
    how much further it is from what it sits on (m). -> {"up": …, "out": …, "+x": …} each +1 / −1 / 0."""
    def sign(v):
        return 0 if abs(v) <= tol else (1 if v > 0 else -1)
    size = (d[0] ** 2 + d[1] ** 2 + d[2] ** 2) ** 0.5
    radial = sign(away) if abs(away) >= 0.5 * size else 0          # "out" only when the move is mostly away
    return {UP: sign(d[2]), DOWN: -sign(d[2]), OUT: radial, IN: -radial,
            PLUS_X: sign(d[0]), PLUS_Y: sign(d[1]), PLUS_Z: sign(d[2])}


WAY_SAYS = {UP: "up", DOWN: "down", OUT: "out (away from what it sits on)", IN: "in (towards what it sits on)",
            PLUS_X: "towards +X", PLUS_Y: "towards +Y", PLUS_Z: "towards +Z (up)"}
OPPOSITE = {UP: "down", DOWN: "up", OUT: "in", IN: "out", PLUS_X: "towards −X", PLUS_Y: "towards −Y",
            PLUS_Z: "towards −Z (down)"}


def plus_words(kind: str, d, away: float) -> str:
    """The card's line "what + does", for a person: '+ lifts', '+ moves towards +X', '+ moves out'."""
    size = (d[0] ** 2 + d[1] ** 2 + d[2] ** 2) ** 0.5
    if size <= 1e-4:
        return "+ " + ("turns in place" if kind == "ROTATE" else "moves nothing that can be measured")
    big = max(range(3), key=lambda i: abs(d[i]))
    parts = ["lifts" if d[2] > 0 else "lowers"] if abs(d[2]) >= 0.5 * size else \
        [f"moves towards {'+' if d[big] > 0 else '−'}{'XYZ'[big]}"]
    if abs(away) >= 0.7 * size and abs(d[2]) < 0.9 * size:
        parts.append("out, away from what carries it" if away > 0 else "in, towards what carries it")
    return "+ " + " and ".join(parts)


def way_round(name: str, promises, done: dict) -> list:
    """``promises`` = [(who says it, way, link or None, sign)]: the joint's own name or role (sign +1), a step or
    lead row that takes the joint towards + (sign +1) or − (sign −1) and whose words say where it should go. One
    check per broken promise; an empty list when nothing promises anything. Who = ``BY_NAME``: only the joint's name
    says it – something to look at, never a problem."""
    out = []
    for who, way, thing, sign in promises:
        got = done.get(way, 0) * (1 if sign >= 0 else -1)
        if got < 0 and who == BY_NAME:
            out.append(check("way_round", LOOK, f"The way round: '{name}' has \"{WAY_SAYS[way].split(' (')[0]}\" in its "
                                                f"name, but + goes {OPPOSITE[way]} – fine if that is only its name",
                             [thing] if thing else (), {"way": way}))
        elif got < 0:
            out.append(check("way_round", PROBLEM,
                             f"The wrong way round: {who} should go {WAY_SAYS[way]}, but '{name}' goes "
                             f"{OPPOSITE[way]}", [thing] if thing else (), {"way": way}))
    return out          # a move that is not clearly that way (0) says nothing: a promise in words is not a measure


# ---------------------------------------------------------------------------------------------- rod and stroke

def ball_rod(name: str, strokes, joint: str = "", kind: str = "ROTATE") -> dict:
    """Task 0857a: a rod of one part between two balls over the motion. ``strokes`` = [(the joint's value, the distance
    between the balls less the rod's own length (m))]: it must stay 0."""
    from . import ball_ends as B
    strokes = [(v, s) for v, s in strokes if math.isfinite(s)]
    if not strokes:
        return fine("rod_stroke", f"'{name}': no motion to check")
    v, s = max(strokes, key=lambda x: abs(x[1]))
    nums = {"least_mm": round(min(x for _v, x in strokes) * 1000, 2), "most_mm": round(max(x for _v, x in strokes) * 1000, 2)}
    over = B.beyond(s, 0.0, True)
    if over:
        at = f" when '{joint}' is at {show(kind, v)}" if joint else ""
        return check("rod_stroke", PROBLEM, B.reach_words(name, over, True, at), (), nums)
    return fine("rod_stroke", f"'{name}' reaches both its balls all the way")


def rod_stroke(cyl: str, full: float, strokes, joint: str = "", kind: str = "ROTATE") -> dict:
    """``strokes`` = [(the arm joint's value, how far the rod is out (m))] over the motion. The rod must stay between
    0 (fully in) and ``full`` (the cylinder's stroke)."""
    strokes = [(v, s) for v, s in strokes if math.isfinite(s)]
    tol = 1e-5 + 1e-4 * max(full, 0.0)          # a tenth of a mm per metre of stroke: limits worked out from this
    under = [(v, s) for v, s in strokes if s < -tol]             # very stroke round a hair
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
    if not strokes:
        return fine("rod_stroke", f"'{cyl}': no motion to check", nums)
    return fine("rod_stroke", f"The rod of '{cyl}' stays inside its stroke "
                              f"({nums['least_mm']:g} … {nums['most_mm']:g} of {round(full * 1000):g} mm)", nums)


# ---------------------------------------------------------------------------------------------- clashes on the way

def clash_rows(rows, depth: float = CLASH_DEPTH) -> list:
    """``rows`` = [(part a, part b, value, depth now (m), depth at the start (m))] – every pair looked at. -> the
    pairs that go ``depth`` deeper into each other than at the start, the deepest moment of each:
    [(a, b, value, how much deeper (m))], deepest first."""
    best: dict = {}
    for a, b, v, d, d0 in rows:
        more = d - d0
        key = (a, b) if a <= b else (b, a)
        if more > depth and more > best.get(key, (None, 0.0, a, b))[1]:
            best[key] = (v, more, a, b)
    return sorted(((a, b, v, m) for v, m, a, b in best.values()), key=lambda r: -r[3])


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
                 {"moments": moments, "pairs": [f"{lab.get(x, x)} / {lab.get(y, y)}: {round(m * 1000, 2):g} mm"
                                                for x, y, _v, m in hits[:MOST_MORE]], "clashes": len(hits)})


def nothing_moves(name: str, moved: int, shown: int, why: str = "") -> dict:
    if moved == 0:
        return check("nothing_moves", LOOK, f"'{name}' moves no part" + (f": {why}" if why else ""))
    if shown == 0:
        return check("nothing_moves", LOOK, f"'{name}' moves {plural(moved, 'part')}, but none of them can be seen "
                                            "(all hidden)")
    return fine("nothing_moves", f"Moves {plural(moved, 'part')}", {"parts": moved, "shown": shown})


# ---------------------------------------------------------------------------------------------- one motion's list

def merged(cs: list) -> list:
    """Several remarks of one kind and level on one motion become one line ("– and 8 more remarks like it"); the
    others stay readable in its numbers. A fine line of a kind that also has a remark is left out."""
    out, at = [], {}
    said = {c["id"] for c in cs if c["level"] != FINE}
    for c in cs:
        if c["level"] == FINE and c["id"] in said:
            continue
        key = (c["id"], c["level"])
        if c["level"] == FINE or c["id"] not in MERGE or key not in at:
            at.setdefault(key, len(out))
            out.append(dict(c, numbers=dict(c.get("numbers") or {}), things=list(c.get("things") or [])))
            continue
        first = out[at[key]]
        first["numbers"].setdefault("more", []).append(c["says"])
        for t in c.get("things") or []:
            if t and t not in first["things"] and len(first["things"]) < MOST_THINGS:
                first["things"].append(t)
    for c in out:
        more = c["numbers"].get("more")
        if more:
            c["says"] += f" – and {plural(len(more), 'more remark')} like it"
            c["numbers"]["more"] = more[:MOST_MORE]
    return out


# ---------------------------------------------------------------------------------------------- from the base outwards

def base_outwards(joints: list, carrier: dict, follows: dict, arms: dict | None = None, loose_cylinders=(),
                  loose_mechanisms=()) -> list:
    """The order of the motions, from the standing model out (B5): a joint comes after the joint that carries it
    (``carrier[name]`` = the nearest joint below its arrow, '' on the standing model) and after the joint it follows;
    right after a joint come the mechanism it drives and the cylinders on it, then what rides on it. -> [(kind,
    name, depth)] with kind joint / coupling / mechanism / cylinder. A loop (never made by the app) is still
    listed, once."""
    arms = arms or {}
    names = list(joints)
    known = set(names)
    kids: dict = {}
    for n in names:
        kids.setdefault(carrier.get(n, "") if carrier.get(n, "") in known else "", []).append(n)
    out, done = [], set()

    def depth_of(n):
        d, seen = 0, set()
        while carrier.get(n) in known and n not in seen:
            seen.add(n)
            n = carrier[n]
            d += 1
        return d

    def walk(n, depth):
        if n in done:
            return
        f = follows.get(n, "")
        if f and f in known and f not in done and f != n:
            return                                    # after the joint it follows (taken up again below)
        done.add(n)
        out.append(("coupling" if f else "joint", n, depth))
        for m in arms.get(n, {}).get("m", []):
            out.append(("mechanism", m, depth))
        for c in arms.get(n, {}).get("c", []):
            out.append(("cylinder", c, depth))
        for k in kids.get(n, []):
            walk(k, depth + 1)

    for _round in range(len(names) + 1):
        before = len(done)
        for n in names:
            c = carrier.get(n, "")
            if n not in done and (c not in known or c in done):
                walk(n, depth_of(n))
        if len(done) == before:
            break
    for n in names:
        if n not in done:
            done.add(n)
            out.append(("coupling" if follows.get(n) else "joint", n, depth_of(n)))
            for m in arms.get(n, {}).get("m", []):
                out.append(("mechanism", m, depth_of(n)))
            for c in arms.get(n, {}).get("c", []):
                out.append(("cylinder", c, depth_of(n)))
    out += [("cylinder", c, 0) for c in loose_cylinders]
    out += [("mechanism", m, 0) for m in loose_mechanisms]
    return out


def said_once(results: list) -> list:
    """``results`` = [{"step": {…, "words", "below": [words of the motions it hangs on]}, "checks": [unmerged]}] in
    the order of the list (from the base outwards). A remark a motion earlier in the list already made (the same
    kind, the same sentence – a rod, a mechanism, a step's limit said at its joint) is said there only: here it
    becomes fine, "Said at …". A problem of a motion whose carrier or leader has a problem too names that root:
    "… – look at 'Boom' first: it carries this one and has a problem too"."""
    first: dict = {}
    bad: dict = {}
    out = []
    for r in results:
        st = r["step"]
        cs = []
        for c in r["checks"]:
            if c["level"] == FINE:
                cs.append(c)
                continue
            key = (c["id"], c["says"])
            if key in first and first[key] != st["words"]:
                cs.append(dict(c, level=FINE, says=f"Said at the {first[key]}: {c['says']}",
                               numbers=dict(c.get("numbers") or {}, said_at=first[key], level_there=c["level"])))
                continue
            first.setdefault(key, st["words"])
            cs.append(c)
        mine = [c for c in cs if c["level"] == PROBLEM]
        root = next((b for b in st.get("below", ()) if bad.get(b)), "")
        if root and mine:
            for i, c in enumerate(cs):
                if c["level"] == PROBLEM:
                    cs[i] = dict(c, says=c["says"] + f" – look at '{root}' first: it carries this one and has a "
                                                      "problem too", numbers=dict(c.get("numbers") or {}, root=root))
        if st.get("kind") in ("joint", "coupling", None):      # only a joint carries or leads another
            bad[st.get("name", st["words"])] = bool(mine)
        out.append(dict(r, checks=cs))
    return out


def summary(results: list) -> str:
    """One line for the list: "27 motions: 2 with a problem, 3 to look at" / "27 motions: nothing to say"."""
    n = len(results)
    p = sum(1 for r in results if worst(r["checks"]) == PROBLEM)
    k = sum(1 for r in results if worst(r["checks"]) == LOOK)
    head = plural(n, "motion")
    if not p and not k:
        return f"{head}: nothing to say"
    parts = ([f"{p} with a problem"] if p else []) + ([f"{k} to look at"] if k else [])
    return f"{head}: " + ", ".join(parts)


# ---------------------------------------------------------------------------------------------- the record (store)

def _short_link(lk) -> str | None:
    """A link a check names, as one text 'kind:id:name' (in 'animation' – its full link is the line's ``thing``)."""
    if not isinstance(lk, dict) or not lk.get("kind"):
        return None
    out = f'{lk["kind"]}:{lk.get("id") or lk.get("pid") or ""}:{lk.get("name", "")}'
    if isinstance(lk.get("in"), dict):
        out += f' in {lk["in"].get("name", "")}'
    return out[:200]


def _flat_numbers(nums: dict) -> dict:
    """Numbers a line may keep: plain values and short lists of plain values (nested deeper = left out)."""
    out = {}
    for k, v in list((nums or {}).items())[:32]:
        if isinstance(v, bool) or v is None or isinstance(v, (int, str)):
            out[str(k)] = v
        elif isinstance(v, float):
            if math.isfinite(v):
                out[str(k)] = round(v, 9)
        elif isinstance(v, (list, tuple)):           # a list as one text: the review folder keeps lines shallow
            vs = [str(round(x, 9) if isinstance(x, float) else x) for x in v[:MOST_MORE]
                  if isinstance(x, (int, str, bool)) or (isinstance(x, float) and math.isfinite(x))]
            out[str(k)] = " | ".join(vs)[:2000]
    return out


def check_body(thing: dict, checks: list, print_: dict, ms: float = 0.0, cut: bool = False) -> dict:
    """The body of a ``check`` line in the review folder (``core/review_store.Store.append("check", …)``): what was
    checked (its link), the print it was checked at, the worst level, every check in words with flat numbers."""
    return {"thing": thing, "print": print_.get("print", ""), "parts": dict(print_.get("parts", {})),
            "level": worst(checks), "ms": round(float(ms), 1), "cut_short": bool(cut),
            "checks": [{"id": c["id"], "level": c["level"], "says": c["says"],
                        "things": [x for x in (_short_link(t) for t in c.get("things") or []) if x],
                        "numbers": _flat_numbers(c.get("numbers") or {})} for c in checks[:64]]}


def about(thing: dict, prefix: str = "c") -> str:
    """The id a thing's check / mark lines are about: 'c-<kind>-<id>' (a name only while the thing has no id)."""
    tid = thing.get("id") or ""
    if not tid:
        tid = "n" + hashlib.sha1(str(thing.get("name", "")).encode("utf-8")).hexdigest()[:12]
    inner = ""
    if isinstance(thing.get("in"), dict):
        inner = (thing["in"].get("id") or "")[:12]
    return f"{prefix}-{thing.get('kind', '')}-{inner + '.' if inner else ''}{tid}"[:64]


# ---------------------------------------------------------------------------------------------- the mark's print

PRINT_PARTS = ("axis", "limits", "follows", "parts", "places", "below", "values", "on")
PART_WORDS = {"axis": "its axis or pivot changed", "limits": "its limits changed",
              "follows": "what it follows, or the ratio, changed", "parts": "the parts it moves changed",
              "places": "one of its parts was moved or replaced in the model",
              "below": "what it sits on changed its axis", "values": "its values changed",
              "on": "what it works on changed (the axis or limits of the joint it moves or follows, or a cylinder's "
                    "stroke)"}


def rounded(x, step: float = 1e-5):
    """Numbers as the print sees them (DESIGN section 6: 0.01 mm / 0.001°; 1e-5 m and 1e-5 rad = 0.0006°)."""
    if isinstance(x, bool) or x is None or isinstance(x, str):
        return x
    if isinstance(x, int):
        return x
    if isinstance(x, float):
        if not math.isfinite(x):
            return str(x)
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
