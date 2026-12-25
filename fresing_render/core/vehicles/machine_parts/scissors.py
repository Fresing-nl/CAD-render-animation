"""A scissor lift (task 0891a): pairs of arms that cross, a platform on top that stays level over the same place.

Each arm hangs on the end of the one below it, on the fixed side: all of them turn by the same angle, up or down, so one number moves them all.
"""
from __future__ import annotations

from ..kit import Model
from ._kit import SIDE, Arm, Bench, Field, Move, Node, Number, Option, Put, Ram, Rig, Shape, hose, math, np, pinned, plate, rbox, rounded, tube  # noqa: F401

LEAST = 4.0                             # degrees when it is down


def size(v) -> tuple:
    x0, _y, z0 = v.arm
    L = round(v.face - x0, 3)
    return x0, z0, L


def work(v):
    _x, z0, L = size(v)
    bad, want = [], v.height or round(dict(v.n).get("lift", 5.6), 1)
    per = L * (math.sin(math.radians(62)) - math.sin(math.radians(LEAST)))
    n = math.ceil((want - .10 - z0) / per - 1e-6)
    if n > 8:
        bad.append((f"With arms of {L:.2f} m this one goes up to {z0 + 8 * per:.1f} m, not {want:g}", ("height",)))
        n, want = 8, math.floor((z0 + 8 * per) * 10) / 10
    n = max(n, 2)
    return {"height": want, "pairs": n}, bad


def high(v) -> float:
    _x, z0, L = size(v)
    n = work(v)[0]["pairs"]
    return z0 + n * L * math.sin(math.radians(LEAST)) + .15 + 1.10


def rig(v, base) -> Rig:
    x0, z0, L = size(v)
    n = work(v)[0]["pairs"]
    w = v.arm_wide
    low = n * L * math.sin(math.radians(LEAST))
    top = max(v.height - .10 - z0, low + .05)

    def angle(p):
        return math.degrees(math.asin(min(.95, (low + p["lift"]) / (n * L))))
    most = round(top - low, 2)
    nodes, puts, rams = [], [], []
    d = {"long": L, "high": .10, "thick": .045}
    for k in range(n):
        a, b = f"scissor_{k + 1}a", f"scissor_{k + 1}b"
        nodes.append(Node(a, f"Scissor arm {k + 1}, outer", base if k == 0 else f"scissor_{k}b", (x0, 0.0, z0), "y", (lambda p, at: angle(p)) if k == 0 else (lambda p, at: 2 * angle(p))))
        nodes.append(Node(b, f"Scissor arm {k + 1}, inner", a, (x0 + L / 2, 0.0, z0), "y", lambda p, at: -2 * angle(p)))
        puts += [Put("scissor_arm", {**d, "wide": round(w, 3), "part": 0}, a, (x0, 0.0, z0), "arm"), Put("scissor_arm", {**d, "wide": round(w - .12, 3), "part": 1}, b, (x0, 0.0, z0), "arm")]
    nodes += [Node("platform", "Platform", f"scissor_{n}b", (x0, 0.0, z0), "y", lambda p, at: angle(p)), Node("deck_out", "Platform's end that slides out", "platform", (x0 + L, 0.0, z0 + .12), "slide", lambda p, at: p["deck"], (1.0, 0.0, 0.0))]
    puts += [Put("platform", {"long": round(L + .14, 3), "wide": round(v.width, 3), "high": 1.10, "part": 0}, "platform", (x0 - .07, 0.0, z0 + .06), "arm"),
             Put("platform", {"long": round(min(.95, L * .5), 3), "wide": round(v.width - .10, 3), "high": 1.06, "part": 1}, "deck_out", (x0 + L + .05 - min(.95, L * .5), 0.0, z0 + .085), "arm")]
    y = .10
    rams.append(Ram("lift", "Lifting cylinder", ("scissor_1a", (x0 + .16 * L, y, z0)), ("scissor_2a", (x0 + .74 * L, y, z0)), .045))
    puts += [Put("cross_pin", {"wide": round(w - .02, 3), "r": .022}, "scissor_1a", (x0 + .16 * L, 0.0, z0), "arm"), Put("cross_pin", {"wide": round(w - .02, 3), "r": .022}, "scissor_2a", (x0 + .74 * L, 0.0, z0), "arm")]
    moves = [Move("lift", "Platform up", 0.0, most, "m", .05), Move("deck", "End slid out", 0.0, round(min(.95, L * .5) - .10, 2), "m", .05)]
    marks = [("platform", (x0 - .07, 0.0, z0 + .06 + 1.14)), ("deck_out", (x0 + L + .07, 0.0, z0 + .5))]
    return Rig(moves, nodes, puts, rams, [], ("platform", (x0 + L / 2, 0.0, z0 + .12)), marks)


MOVES = (Move("lift", "Platform up", 0.0, 20.0, "m", .05), Move("deck", "End slid out", 0.0, 1.5, "m", .05))


def arm(v):
    """One pair of arms side by side, along x from the pin at 0 to the one at ``long``; ``part`` 0 = the outer pair (it has the middle pin)."""
    b, L, h, t, w = Bench(v), v.long, v.high / 2, v.thick, v.wide / 2
    for s in (1, -1):
        b.add(plate("SCISSOR ARM", "body", rounded([(-h, -h), (L + h, -h), (L + h, h), (-h, h)], h * .9, v.pick(8, 5, 1)), SIDE, s * (w - t / 2) - t / 2, s * (w - t / 2) + t / 2, .003 if v.near else 0))
    b.add(*(pinned(v, "SCISSOR PIN", (x, 0, 0), w + (.01 if x else .01), .020) for x in ((0, L / 2, L) if v.part == 0 else (0, L))))
    if v.part:                                                        # tubes keep the inner pair apart
        b.add(*(tube("SCISSOR CROSS", "body", [(x, -w + t, 0), (x, w - t, 0)], .028, v.pick(16, 10, 5)) for x in (.07 * L, .93 * L)))
    b.boxes = [((L, 2 * w, 2 * h), (L / 2, 0, 0))]
    return b.done()


def platform(v):
    """A floor with its railing, x from 0, z = 0 its underside; ``part`` 1 = the end that slides out over the other."""
    b, L, w, h = Bench(v), v.long, v.wide / 2, v.high
    b.add(rbox("PLATFORM", "body" if v.part == 0 else "steel", (L, 2 * w, .06 if v.part == 0 else .02), (L / 2, 0, .03 if v.part == 0 else .045), .005, 1))
    r, n = .018, 8
    posts = [0.02, L - .02] if v.part else [.02, L / 2, L - .02]
    z0 = .055
    for s in (1, -1):
        y = s * (w - .02)
        for z in (h, h * .55):
            b.rail("RAILING", "body", [(.02, y, z), (L - .02, y, z)], r, n)
        for x in posts:
            b.rail("RAILING", "body", [(x, y, z0), (x, y, h)], r, n)
        b.add(rbox("TOE BOARD", "steel", (L, .006, .12), (L / 2, y, z0 + .06), .001, 0))
    x = .02 if v.part == 0 else L - .02
    for z in (h, h * .55):
        b.rail("RAILING", "body", [(x, -w + .02, z), (x, w - .02, z)], r, n)
    if v.part == 0 and v.near:
        b.add(rbox("CONTROL BOX", "black", (.16, .22, .16), (L * .25, -w + .145, h - .06), .015, 1), tube("LEVER", "black", [(L * .25, -w + .145, h), (L * .25, -w + .145, h + .08)], .012, 8))
    b.boxes = [((L, 2 * w, .10), (L / 2, 0, .05))] + ([((L, .03, .05), (L / 2, s * (w - .02), h)) for s in (1, -1)] if v.part == 0 else [])
    return b.done()


MODULES = (Arm("scissor", "Scissor", None, asks=("arm", "face", "arm_wide", "width", "n"), work=work, rig=rig, moves=MOVES, head="deck", high=high, gives=("lifts_people",), stands={"half": {"lift": .5}, "up": {"lift": 1.0}, "out": {"lift": .8, "deck": 1.0}},
               fields=(Number("height", "Platform up to", 3.0, 20.0, .1),)),
           Shape("scissor_arm", "Scissor arms", arm, asks=("long", "high", "thick", "wide", "part")), Shape("platform", "Platform", platform, asks=("long", "wide", "high", "part")))
