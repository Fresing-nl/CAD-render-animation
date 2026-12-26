"""Trying to break ``core/cable_run.py`` (task 0879a): written by somebody who did not write it. The truth is worked out here by brute force –
the machine stands every few centimetres along the line, what its digging edge swept is kept as four-sided pieces, and the rest of the tool is
held against them. Invented machines and lines only, no Blender."""

import math

import numpy as np
import pytest

from fresing_render.core import cable_run as C
from fresing_render.core import drive as D
from fresing_render.core import drive_plan
from fresing_render.core.drive_car import Tracked, TrackedSpec
from tests import steady

SPEC = TrackedSpec("Invented", 7.0, 11.0, 9.0, 1.2, top=0.4, acc=0.1, spin=math.radians(4.0))
S = C.Section


# --- invented tools and lines ------------------------------------------------------------------------------------------------------------

def upright(front, rear, thick=0.7, cuts=1.0, low=-6.0, **kw):
    """The same at every depth: a chain with its digging edge ``front + 0.6`` behind … ``front`` and a guide that ends ``rear`` behind."""
    return C.Tool([C.Blade("chain", [(-front, 1), (-front - 0.6, 1), (-front - 0.6, low), (-front, low)], thick, cuts=cuts),
                   C.Blade("guide", [(-front - 0.8, 1), (-rear, 1), (-rear, low), (-front - 0.8, low)], thick)], **{"mouth": (-rear, 0.0), **kw})


def slanted(**kw):
    """Further back the deeper."""
    return C.Tool([C.Blade("chain", [(-6.0, 1), (-7.2, 1), (-12.2, -6), (-11.0, -6)], 0.7, cuts=1.0),
                   C.Blade("guide", [(-7.4, 1), (-8.4, 1), (-14.4, -5.9), (-12.4, -5.9)], 0.7)], **{"mouth": (-14.4, 0.0), **kw})


def wedge():
    """Longer at the ground than at its foot."""
    return C.Tool([C.Blade("chain", [(-3, 1), (-3.6, 1), (-5.6, -6), (-5.0, -6)], 0.6, cuts=1.0),
                   C.Blade("guide", [(-3.8, 1), (-9, 1), (-6.4, -6), (-5.8, -6)], 0.6)], mouth=(-9.0, 0.0))


def beside():
    """0.8 m to the left of the machine's middle line."""
    return C.Tool([C.Blade("chain", [(-4, 1), (-4.6, 1), (-4.6, -6), (-4, -6)], 0.6, 0.8, 1.0),
                   C.Blade("guide", [(-4.8, 1), (-8, 1), (-8, -6), (-4.8, -6)], 0.6, 0.8)], mouth=(-8.0, 0.8))


def ahead():
    """Before the turning point, as a whole."""
    return C.Tool([C.Blade("chain", [(9, 1), (8.4, 1), (8.4, -6), (9, -6)], 0.6, cuts=1.0),
                   C.Blade("guide", [(8.2, 1), (4, 1), (4, -6), (8.2, -6)], 0.6)], mouth=(4.0, 0.0))


def straddle():
    """The edge before the turning point, the guide's end behind it."""
    return C.Tool([C.Blade("chain", [(5, 1), (4.4, 1), (4.4, -6), (5, -6)], 0.5, cuts=1.0),
                   C.Blade("guide", [(4.2, 1), (-4, 1), (-4, -6), (4.2, -6)], 0.5)], mouth=(-4.0, 0.0))


def flip(tool, edge):
    """The same tool for driving backwards: front and back changed."""
    return C.Tool([C.Blade(b.name, b.outline * (-1, 1), b.thickness, b.y, b.cuts, edge) for b in tool.blades], mouth=(-tool.mouth[0], 0.0))


TOOLS = {"straight down": lambda: upright(3, 5), "slanted": slanted, "wedge": wedge, "far behind": lambda: upright(18, 22), "beside": beside,
         "ahead": ahead, "straddles": straddle}


def machine(tool=None, **kw):
    return C.Machine(SPEC, tool or upright(3.0, 5.0), **{"cables": [], "outlines": [], **kw})


def arcs(*rows, lead=15.0, h=1.0):
    """Straight ``lead`` m, then arcs (radius, angle, + left), then straight again; points every ``h`` m."""
    p, a, out = np.zeros(2), 0.0, [np.zeros(2)]
    for radius, turn in [(None, lead), *rows, (None, lead)]:
        n = max(int(math.ceil((turn if radius is None else abs(radius * turn)) / h)), 1)
        for _ in range(n):
            if radius is None:
                p = p + turn / n * np.array([math.cos(a), math.sin(a)])
            else:
                chord, da = 2 * radius * math.sin(abs(turn) / n / 2), turn / n
                p, a = p + chord * np.array([math.cos(a + da / 2), math.sin(a + da / 2)]), a + da
            out.append(p)
    return np.array(out)[1 if lead == 0 else 0:]


# --- the truth ---------------------------------------------------------------------------------------------------------------------------

def _cut(poly, z):
    """Front and rear of a side view at height ``z`` (nan = not there)."""
    x = []
    for (x0, z0), (x1, z1) in zip(poly, np.roll(poly, -1, axis=0)):
        if min(z0, z1) <= z <= max(z0, z1):
            x += [x0, x1] if abs(z1 - z0) < 1e-12 else [x0 + (z - z0) / (z1 - z0) * (x1 - x0)]
    return (max(x), min(x)) if x else (math.nan, math.nan)


def _outside(p, quads):
    """How far each place lies from the nearest four-sided piece (0 = inside one)."""
    d, e = (np.roll(quads, -1, axis=1) - quads)[None], p[:, None, None] - quads[None]
    cross = d[..., 0] * e[..., 1] - d[..., 1] * e[..., 0]
    inside = (cross >= -1e-12).all(-1) | (cross <= 1e-12).all(-1)
    w = np.clip((e * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-18), 0, 1)
    return np.where(inside, 0.0, np.sqrt(((e - w[..., None] * d) ** 2).sum(-1)).min(-1)).min(1)


def _world(xy, h, u, v):
    return np.stack([xy[..., 0] + np.cos(h) * u - np.sin(h) * v, xy[..., 1] + np.sin(h) * u + np.cos(h) * v], -1)


def truth(tool, points, depth, backwards=False, gives=0.0, levels=9, ds=0.08, look=0.4):
    """(metres, most any part of the tool stands in the wall there). ``depth`` a number or a function of the metres. What stands before the
    first digging edge is left out, and the slot begins as a straight hole."""
    c = D.Curve(points)
    s = np.linspace(0, c.length, max(int(math.ceil(c.length / ds)), 4) + 1)
    xy, h, sign = c.point(s), c.heading(s) + (math.pi if backwards else 0.0), -1 if backwards else 1
    dep = np.round([depth(v) for v in s] if callable(depth) else np.full(len(s), float(depth)), 2)
    shapes = {g: tool.at(float(g))[0] for g in np.unique(dep)}
    blades = shapes[dep[0]]
    digs = [j for j, b in enumerate(blades) if b.cuts and b.edge in ("both", "back" if backwards else "front")]
    seen = np.unique(np.r_[np.arange(0, len(s), max(int(look / ds), 1)), len(s) - 1])
    out = np.zeros(len(s))
    for z in np.linspace(0.02, 0.98, levels) * dep.min():
        cuts = {g: [_cut(b.outline, -z) for b in bl] for g, bl in shapes.items()}
        ends = np.array([cuts[g] for g in dep])                                                  # (places, blades, front / rear)
        lead = ends[..., 0] if sign > 0 else ends[..., 1]
        far = float(np.nanmax(ends) - np.nanmin(ends))
        quads, when = [], []
        for j in digs:
            hw, y, a = blades[j].cuts / 2 + gives, blades[j].y, lead[:, j]
            left, right = _world(xy, h, a, y + hw), _world(xy, h, a, y - hw)
            quads.append(np.stack([left[:-1], right[:-1], right[1:], left[1:]], 1))
            when.append(np.arange(1, len(s)))
            back = np.array([a[0], a[0], a[0] - sign * (far + 2), a[0] - sign * (far + 2)])
            quads.append(_world(np.repeat(xy[:1], 4, 0), np.repeat(h[0], 4), back, y + hw * np.array([1, -1, -1, 1]))[None])
            when.append(np.zeros(1, int))
        quads, when = np.concatenate(quads), np.concatenate(when)
        for i in seen:
            first = max(sign * lead[i, j] for j in digs)
            p = []
            for j, b in enumerate(blades):
                if np.isfinite(ends[i, j, 0]):
                    u = np.linspace(ends[i, j, 1], ends[i, j, 0], max(int((ends[i, j, 0] - ends[i, j, 1]) / 0.5), 2) + 1)
                    u = u[sign * u <= first + 1e-9]
                    p += [_world(np.repeat(xy[i:i + 1], len(u), 0), np.repeat(h[i], len(u)), u, b.y + q * b.thickness / 2) for q in (1, -1)]
            near = (when <= i) & (when >= i - int((far * 1.3 + 3) / ds))
            out[i] = max(out[i], _outside(np.concatenate(p), quads[near]).max())
    return s[seen], out[seen]


def slope(d0, d1, at):
    """The depth as the note tells it: 10 cm per metre from the section's start."""
    return lambda s: d0 + math.copysign(min(max(s - at, 0.0) * 0.1, abs(d1 - d0)), d1 - d0)


def in_wall(run):
    return max((f.by for f in run.findings if f.kind == "tool"), default=0.0)


def said(run):
    return [f.words for f in run.findings]


def test_the_truth_itself_on_known_answers():
    """A circle has a formula (the guide's end swings (b² − a²) / 2R, less the room); on a straight line nothing stands in a wall."""
    s, out = truth(upright(3, 5), arcs((20.0, 2.0)), 3.0, levels=1)
    room, by_hand = 0.15, math.hypot(math.hypot(20 + 0.35, 0.0), 5.0) - math.hypot(20.0, 3.0) - 0.5
    assert abs(out[(s > 30) & (s < 45)].max() - by_hand) < 0.006 and by_hand > room
    assert truth(slanted(), [(0, 0), (60, 0)], 5.0)[1].max() < 1e-9
    assert truth(upright(3, 5), arcs((60.0, 1.0)), 3.0, levels=1)[1].max() < 1e-9          # 0.13 m of swing in 0.15 m of room


# --- one depth -----------------------------------------------------------------------------------------------------------------------------

LINES = {"S-bend": lambda R: arcs((R, 1.0), (R, -1.0)), "short bends": lambda R: arcs((R, 0.25), (R, -0.25), (R, 0.25), (R, -0.25), lead=8.0),
         "turn at the start": lambda R: arcs((R, 1.2), lead=0.0)}


@pytest.mark.parametrize("backwards", [False, True], ids=["ahead", "back"])
@pytest.mark.parametrize("line", LINES)
@pytest.mark.parametrize("name", TOOLS)
def test_one_depth_against_the_truth(name, line, backwards):
    """0.55 of the bend it needs: the same metres in the wall as the brute force finds."""
    tool, depth = TOOLS[name](), 5.0
    if backwards:
        tool = flip(tool, "both" if line == "S-bend" else "back")
        if name == "beside":
            tool.mouth = (-tool.mouth[0], 0.8)
    m = machine(tool)
    p = LINES[line](max(0.55 * C.smallest_turn(m, depth, backwards=backwards).radius, 6.0))
    run = C.work_out(C.Route(p, [S(depth=depth)], backwards=backwards), m)
    _s, out = truth(tool, p, depth, backwards, levels=5 if name in ("slanted", "wedge") else 1)
    assert abs(in_wall(run) - out.max()) < max(0.006, 0.09 * out.max()), \
        f"{1000 * in_wall(run):.0f} mm in the wall said, {1000 * out.max():.0f} mm by brute force"


@pytest.mark.parametrize("name", TOOLS)
def test_nothing_in_the_wall_when_no_bend_is_tighter_than_the_rule(name):
    tool = TOOLS[name]()
    m = machine(tool)
    need = C.smallest_turn(m, 5.0).radius
    wide = 1.0
    for _ in range(4):                                       # the curve through the points bends a little more where an arc begins
        p = arcs((wide * need, 0.5), (wide * need, -0.5), h=2.0)
        c = D.Curve(p)
        tightest = 1 / np.abs(c.curvature(np.linspace(0, c.length, 8001))).max()
        wide *= 1.02 * need / tightest
    run = C.work_out(C.Route(p, [S(depth=5.0)]), m)
    assert need < tightest < 1.05 * need
    assert truth(tool, p, 5.0, levels=3, look=1.0)[1].max() < 0.002 and not run.faults


@pytest.mark.parametrize("change", ["turned", "100 km away", "mirrored"])
def test_the_same_answers_wherever_the_line_lies(change):
    p = np.array([(0, 0), (60, 0), (110, 30), (120, 90), (60, 140), (-20, 150), (-60, 90), (40, 60), (150, 70)], float)
    q = [S(0, depth=2), S(120, depth=5), S(300, depth=1)]
    posts = [np.array([(80.0, -20.0), (80.0, 60.0)]), np.array([(0.0, 100.0), (0.0, 200.0)])]
    a, off, flip_y = (1.0, 0.0, 1) if change == "turned" else (0.0, 1e5, 1) if change == "100 km away" else (0.0, 0.0, -1)
    turn = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])

    def rows(move, side):
        m = machine(slanted(), cables=[C.Cable(3.0, "a", side=0.2 * side), C.Cable(20.0, "b", side=-0.2 * side)],
                    outlines=[C.Outline("machine", C.box(7, 8, 5))])
        run = C.work_out(C.Route(move(p), q), m, [C.Thing("fence", move(posts[0])), C.Thing("older cable", move(posts[1]), buried=1.0)])
        return [(f.kind, f.name, round(f.s0, 1), round(f.s1, 1), round(f.by, 3)) for f in run.findings]
    here = rows(lambda x: x, 1)
    assert len(here) > 5 and here == rows(lambda x: (x * (1, flip_y)) @ turn.T + off, flip_y)


# --- the depth changes in a bend -------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name,tool", [("straight down", lambda: upright(3, 5)), ("slanted", slanted), ("wedge", wedge),
                                       ("on a pin", lambda: C.Tool(slanted().blades, mouth=(-14.4, 0.0, -5.9), pin=(-6, 1.0)))])
@pytest.mark.parametrize("d0,d1", [(2.0, 5.0), (5.0, 2.0)])
def test_a_depth_that_changes_in_a_bend(name, tool, d0, d1):
    tool = tool()
    m = machine(tool)
    R = 0.6 * max(C.smallest_turn(m, d).radius for d in (d0, d1))
    p = arcs((R, 70 / R), h=1.5)
    run = C.work_out(C.Route(p, [S(depth=d0), S(25.0, depth=d1)]), m)
    _s, out = truth(tool, p, slope(d0, d1, 25.0), levels=9)
    assert abs(in_wall(run) - out.max()) < max(0.006, 0.09 * out.max()), (in_wall(run), out.max())


COMING_UP = [("chain on a pin", lambda: C.Tool(upright(3, 5).blades, mouth=(-5, 0.0, -5.9), pin=(-1, 1.0)), 5.0, 3.0),
             ("slanted on a pin", lambda: C.Tool(slanted().blades, mouth=(-14.4, 0.0, -5.9), pin=(-6, 1.0)), 5.0, 1.0)]


@pytest.mark.parametrize("name,tool,d0,d1", COMING_UP, ids=[row[0] for row in COMING_UP])
def test_the_rule_also_holds_while_the_tool_comes_up(name, tool, d0, d1):
    """Was a fault: a bend 2 % wider than what EVERY depth it passes needs still put the tool in the wall. ``smallest_turn(…, to=)`` is the rule for a
    depth that changes: it asks for more than any one depth, and then it holds."""
    tool = tool()
    m = machine(tool)
    one = max(C.smallest_turn(m, d).radius for d in np.linspace(d0, d1, 9))
    need = C.smallest_turn(m, d0, to=d1).radius
    assert need > 1.05 * one
    R = 1.02 * need
    p = arcs((R, 70 / R), lead=20.0, h=2.0)
    run = C.work_out(C.Route(p, [S(depth=d0), S(30.0, depth=d1)]), m)
    out = truth(tool, p, slope(d0, d1, 30.0), levels=9, look=0.25)[1].max()
    assert out < 0.002, f"in a bend of {R:.0f} m, wider than smallest_turn from {d0} to {d1} m, the tool stands {1000 * out:.0f} mm " \
                        f"in the wall by brute force; the module: {said(run)}"


@pytest.mark.parametrize("name,tool,d0,d1", COMING_UP, ids=[row[0] for row in COMING_UP])
def test_a_finding_does_not_contradict_itself(name, tool, d0, d1):
    """Was a fault: "the bend is 129 m; the guide needs 113 m or more. It would stand in the slot's wall." – the bend is wide enough by its own words."""
    m = machine(tool())
    R = 1.02 * max(C.smallest_turn(m, d).radius for d in np.linspace(d0, d1, 9))
    run = C.work_out(C.Route(arcs((R, 70 / R), lead=20.0, h=2.0), [S(depth=d0), S(30.0, depth=d1)]), m)
    odd = [f.words for f in run.findings if f.kind == "tool" and f.radius > 1.01 * f.needs]
    assert not odd, f"the bend is wider than what it says is needed, and yet too tight: {odd}"


# --- what is said about the tool ---------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("depth", [7.5, 50.0])
def test_a_tool_that_is_too_short_for_the_depth_is_said(depth):
    """Was a fault: the tool is drawn 7 m tall. 50 m deep it is wholly under the ground, and nothing is said."""
    m = machine()
    try:
        run = C.work_out(C.Route([(0, 0), (50, 0)], [S(depth=depth)]), m)
    except C.RunError:
        return
    assert run.findings or C.problems(m, depth), f"{depth} m deep with a tool drawn 7 m tall: no finding, no problem; smallest_turn says " \
                                                 f"'{C.smallest_turn(m, depth).words}'"


@pytest.mark.parametrize("cable", [dict(thickness=2.0), dict(side=2.0)], ids=["2 m thick", "2 m beside"])
def test_a_cable_that_does_not_fit_in_the_slot_is_said(cable):
    """Was a fault: the slot is 1 m wide."""
    m = machine(cables=[C.Cable(3.0, "cable", **cable)])
    try:
        run = C.work_out(C.Route([(0, 0), (50, 0)], [S(depth=3)]), m)
    except C.RunError:
        return
    assert run.findings or C.problems(m, 3.0), f"a cable with {cable} m in a slot 1 m wide: nothing is said"


# --- marks, gaps, the line over itself ----------------------------------------------------------------------------------------------------------

def shortest(p, h, q, g, r):
    """The shortest way from place and heading to place and heading with no bend under ``r`` (my own: two arcs with a straight, or three)."""
    best = math.inf

    def go(x, y, a, t, n):
        if t == 0:
            return x + n * math.cos(a), y + n * math.sin(a), a
        return x + t * r * (math.sin(a + t * n / r) - math.sin(a)), y - t * r * (math.cos(a + t * n / r) - math.cos(a)), a + t * n / r
    full = 2 * math.pi
    for t in (1, -1):
        c = np.array([p[0] - t * r * math.sin(h), p[1] + t * r * math.cos(h)])
        for w in (1, -1):
            e = np.array([q[0] - w * r * math.sin(g), q[1] + w * r * math.cos(g)]) - c
            d, b = math.hypot(*e), math.atan2(e[1], e[0])
            if t == w or d >= 2 * r:
                a = b if t == w else b + t * math.asin(2 * r / d)
                best = min(best, r * ((t * (a - h)) % full + (w * (g - a)) % full) + math.sqrt(max(d * d - (0 if t == w else 4 * r * r), 0)))
            if t == w and d < 4 * r:
                for k in (1, -1):
                    b3 = b + k * math.acos(d / 4 / r)
                    o = c + 2 * r * np.array([math.cos(b3), math.sin(b3)])
                    a1 = b3 + t * math.pi / 2
                    a2 = math.atan2(*(c + e - o)[::-1]) - t * math.pi / 2
                    n = [r * ((t * (a1 - h)) % full), r * ((-t * (a2 - a1)) % full), r * ((t * (g - a2)) % full)]
                    x = go(*go(*go(*p, h, t, n[0]), -t, n[1]), t, n[2])
                    if math.hypot(x[0] - q[0], x[1] - q[1]) < 1e-6:
                        best = min(best, sum(n))
    return best


@pytest.mark.parametrize("bend", [1.0, 3.0, 12.0])
def test_the_open_length_of_the_cable_at_a_mark(bend):
    for deg in range(-176, 180, 11):
        a = math.radians(deg)
        m = machine(cables=[C.Cable(bend)])
        run = C.work_out(C.Route([(0, 0), (50, 0), (50 + 50 * math.cos(a), 50 * math.sin(a))], [S(depth=3)], marks=(1,)), m)
        mine = shortest((45.0, 0.0), 0.0, (50 - 5 * math.cos(a), -5 * math.sin(a)), a, bend)
        assert abs(run.gaps[0].cable - mine) < 0.01, (deg, bend, run.gaps[0].cable, mine)
        assert abs(run.gaps[0].turn - a) < 1e-6 or abs(abs(run.gaps[0].turn) - abs(a)) < 1e-6


def eight(d1, d2):
    """Out 100 m, a round loop to the left, and square over the first straight at x = 10."""
    a = np.linspace(0, 1.5 * math.pi, 80)
    p = np.vstack([[(x, 0) for x in np.arange(-100, 100, 10.0)], np.stack([100 + 90 * np.sin(a), 90 - 90 * np.cos(a)], 1),
                   [(10, 90 - 10 * k) for k in range(1, 18)]])
    return C.work_out(C.Route(p, [S(depth=d1), S(300, depth=d2)]), machine(upright(3, 5, cuts=1.4), cables=[C.Cable(3.0)]))


@pytest.mark.parametrize("d1,d2,through", [(3.0, 3.0, True), (2.0, 4.0, True), (5.0, 3.0, False), (4.0, 3.0, False), (3.0, 2.2, False)])
def test_a_line_that_crosses_itself(d1, d2, through):
    """Was a fault where the slot is dug 0.8 … 1 m above the cables: "digs through the cables it laid" is not true then."""
    words = [f.words for f in eight(d1, d2).findings if f.kind == "crosses"]
    lies = [w for w in words if "through" in w]
    assert bool(lies) == through, f"cables laid {d1} m deep, the slot over them {d2} m deep: {words}"


def along(gap, side):
    """Out 100 m, ``gap`` beside itself back again."""
    m = machine(cables=[C.Cable(3.0, side=side)])
    return C.work_out(C.Route([(0, 0), (100, 0), (100, gap), (0, gap)], [S(depth=3)], marks=(1, 2)), m)


@pytest.mark.parametrize("gap,side,hit", [(0.3, 0.0, True), (0.6, 0.3, True), (0.9, 0.0, False), (1.2, 0.3, False), (0.8, -0.3, False),
                                          (0.6, -0.3, False)])
def test_a_line_that_runs_back_beside_itself(gap, side, hit):
    """Was a fault with the cable on the far side of the slot: it lies at y = −0.3, the new slot (1 m wide) begins at y = gap − 0.5."""
    words = [f.words for f in along(gap, side).findings if f.kind == "crosses"]
    assert bool(words) == hit, f"the cable lies at y = {side}, the slot beside it from y = {gap - 0.5:.2f}: {words}"


# --- things ---------------------------------------------------------------------------------------------------------------------------------

def test_a_narrow_boom_that_sweeps_over_a_post():
    """Was a fault: a boom 30 cm wide turns 90° on the spot; a post 14.5 m away stands in its way at every angle between."""
    m = machine(outlines=[C.Outline("boom", C.box(15, 0, 0.15))])
    missed = []
    for deg in np.arange(20.0, 70.0, 0.5):
        post = (50 + 14.5 * math.cos(math.radians(deg)), 14.5 * math.sin(math.radians(deg)))
        run = C.work_out(C.Route([(0, 0), (50, 0), (50, 50)], marks=(1,)), m, [C.Thing("post", [post], width=0.05)])
        missed += [] if any(f.kind == "over" for f in run.findings) else [float(deg)]
    assert not missed, f"a post in the way of the boom at these angles of the turn is not found: {missed}"


def test_two_things_with_the_same_name():
    """Was a fault: two older cables 3 m apart, both dug through, only one is said."""
    old = [C.Thing("older cable", [(x, -9), (x, 9)], buried=1.0, width=0.1) for x in (40, 43)]
    m, r = machine(), C.Route([(0, 0), (40, 0), (80, 0)], [S(depth=5)])
    assert all(len([f for f in C.work_out(r, m, [t]).findings if f.kind == "digs"]) == 1 for t in old)
    assert len([f for f in C.work_out(r, m, old).findings if f.kind == "digs"]) == 2, said(C.work_out(r, m, old))


def _depth_in(p, poly):
    """How deep places lie in an outline (0 = outside)."""
    a, b = np.asarray(poly, float), np.roll(np.asarray(poly, float), -1, 0)
    inside, d = np.zeros(len(p), bool), np.full(len(p), math.inf)
    for (x0, y0), (x1, y1) in zip(a, b):
        if y0 != y1:
            inside ^= ((y0 > p[:, 1]) != (y1 > p[:, 1])) & (p[:, 0] < x0 + (p[:, 1] - y0) * (x1 - x0) / (y1 - y0))
        e = np.array([x1 - x0, y1 - y0])
        u = np.clip(((p - (x0, y0)) @ e) / (e @ e), 0, 1)
        d = np.minimum(d, np.hypot(*(p - (x0, y0) - u[:, None] * e).T))
    return np.where(inside, d, 0.0)


@pytest.mark.parametrize("seed", range(12))
def test_what_it_swings_over(seed):
    """A fence somewhere, a random line with a turn on the spot: how far the outline reaches over it, by standing everywhere."""
    r = np.random.default_rng(seed)
    a, p, back = r.uniform(-3, 3), [r.uniform(-9, 9, 2)], bool(seed % 2)
    for _ in range(3):
        p.append(p[-1] + r.uniform(15, 40) * np.array([math.cos(a), math.sin(a)]))
        a += r.uniform(-2.5, 2.5)
    outline = [C.box(7, 8, 5), C.reach(r.uniform(-5, 5), 2, 9, -0.6, 1.2), C.box(12, 3, 1.5)][seed % 3]
    a = r.uniform(0, 6)
    f0 = np.mean(p, 0) + r.uniform(-12, 12, 2)
    f1 = f0 + r.uniform(0.2, 40) * np.array([math.cos(a), math.sin(a)])
    run = C.work_out(C.Route(p, marks=(1,), backwards=back), machine(outlines=[C.Outline("machine", outline)]), [C.Thing("fence", [f0, f1])])
    q = f0 + np.linspace(0, 1, int(math.dist(f0, f1) / 0.05) + 2)[:, None] * (f1 - f0)
    pose, last = [], None
    for leg in (p[:2], p[1:]):
        c = D.Curve(leg)
        s = np.linspace(0, c.length, int(c.length / 0.08) + 2)
        h = c.heading(s) + (math.pi if back else 0.0)
        if last is not None:
            pose += [(*leg[0], last + v) for v in np.arange(0, 1, 0.003) * float(D.wrap(h[0] - last))]
        pose += [(x, y, v) for (x, y), v in zip(c.point(s), h)]
        last = h[-1]
    best = 0.0
    for x, y, h in pose:
        e = q - (x, y)
        best = max(best, _depth_in(np.stack([e @ (math.cos(h), math.sin(h)), e @ (-math.sin(h), math.cos(h))], 1), outline).max())
    assert abs(max((f.by for f in run.findings if f.kind == "over"), default=0.0) - best) < 0.12


# --- mend ---------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("how,keep", [("round", False), ("round", True), ("lift", False), ("lift", True)])
@pytest.mark.parametrize("tool,depth", [("straight down", 5.0), ("wedge", 4.0), ("beside", 3.0)])
def test_a_mended_line_has_no_fault_by_brute_force(how, keep, tool, depth):
    k = 0.5 if tool == "straight down" else 1.0                                       # room enough to round it, too tight as it is
    p = [(0, 0), (120, 0), (190, 90), (320, 90), (420, 150)]
    if keep and how == "round":
        p = [(0, 0), (250 * k, 0), (330 * k, 240 * k), (580 * k, 240 * k)]
    m = machine(TOOLS[tool](), cables=[C.Cable(3.0)])
    route = C.Route(p, [S(depth=depth), S(200.0, "Inland", depth=depth)])
    md = C.mend(route, m, how=how, keep_points=keep, beside=60)
    before = C.work_out(route, m)
    assert before.faults and not md.run.faults and not md.left, md.left
    legs = [0, *md.route.marks, len(md.route.points) - 1]
    for a, b in zip(legs[:-1], legs[1:]):
        out = truth(m.tool, md.route.points[a:b + 1], depth, levels=1, ds=0.2, look=2.0)[1]
        assert out.max() < 0.004, (how, keep, tool, out.max())
    if keep:
        assert max(np.hypot(*(md.run.xy - q).T).min() for q in p) < 0.15
    old, new = before.place(200.0)[0], md.run.place(md.route.sections[1].start)[0]
    assert math.dist(old, new) < np.hypot(*(md.run.xy - old).T).min() + 1.0, "the section begins somewhere else"


@pytest.mark.parametrize("points,at,keep", [
    ([(0, 0), (100, 0), (105, 5), (105, 100), (110, 105), (250, 105)], 100.0, False),
    ([(0, 0), (100, 0), (105, 5), (105, 100), (110, 105), (250, 105)], 200.0, False),
    ([(0, 0), (150, 0), (150, 150), (300, 150)], 150.0, True)])
def test_mending_one_place_makes_no_new_one(points, at, keep):
    """Was a fault: a stretch that was all right is too tight afterwards, and ``left`` is empty."""
    m = machine(cables=[C.Cable(3.0)])
    route = C.Route(points, [S(depth=3)])
    old, md = C.work_out(route, m), C.mend(route, m, at=at, keep_points=keep, beside=60)
    new = []
    for f in md.run.faults:
        i = int(np.hypot(*(old.xy - f.at).T).argmin())
        if not any(q.s0 - 3.0 < old.s[i] < q.s1 + 3.0 for q in old.faults):
            new.append(f.words)
    assert not new, f"too tight now, was not before: {new}; left: {md.left}"


def test_what_could_not_be_mended_is_said_and_stays_as_it_was():
    """Was a fault: "the old bend is left there as it was" – mending the third bend makes the second, which it could not mend, tighter, and at the
    line's end a new place is too tight without a word."""
    m = machine(wedge())
    route = C.Route([(0, 0), (120, 0), (190, 90), (320, 90), (420, 150)], [S(depth=4)])
    old, md = C.work_out(route, m), C.mend(route, m, keep_points=True, beside=60)
    told = [float(w.split()[1]) for w in md.left]
    worse = [f"{f.words} Before: {g.radius:.1f} m." for f in md.run.faults for g in old.faults
             if math.dist(f.at, g.at) < 5 and f.radius < g.radius - 1]
    unsaid = [f.words for f in md.run.faults if not any(f.s0 - 5 < t < f.s1 + 5 for t in told)]
    assert not worse and not unsaid, f"tighter than before: {worse}; too tight and not in left: {unsaid}"


def test_what_mend_says_is_true():
    """Was a fault: "At 50 m the bend is 121 m wide now instead of 130.0 m" – narrower, and called mended."""
    m = machine(COMING_UP[0][1]())
    md = C.mend(C.Route(arcs((130.0, 0.5), lead=20.0, h=2.0), [S(depth=5), S(30, depth=3)]), m)
    wrong = []
    for w in md.done:
        if "wide now instead of" in w:
            new, old = (float(x.replace("\u00a0", " ").split()[0]) for x in (w.split("bend is ")[1], w.split("instead of ")[1]))
            wrong += [w] if new < old else []
    assert not wrong, f"a bend made NARROWER is said to be the cure: {wrong}"


# --- speeds, the film -----------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("backwards", [False, True])
def test_the_track_speeds_drive_the_line(backwards):
    tool = flip(upright(3, 5), "back") if backwards else upright(3, 5)
    p = arcs((25.0, 1.2), (18.0, -1.5), h=2.0)
    r = C.Route([*p, p[-1] + (0, 40)], [S(depth=0), S(20, depth=2, speed=0.2), S(70, depth=3)], marks=(len(p) - 1,), backwards=backwards)
    run = C.work_out(r, machine(tool))
    v = run.speeds()
    assert max(np.abs(v.left).max(), np.abs(v.right).max()) / 60 < SPEC.top + 1e-6
    left, right, dt = v.left / 60, v.right / 60, np.diff(v.t)
    u, w = (left + right) / 2, (right - left) / 7.0
    h = run.heading[0] + np.r_[0, np.cumsum((w[1:] + w[:-1]) / 2 * dt)]
    um, hm = (u[1:] + u[:-1]) / 2, (h[1:] + h[:-1]) / 2
    end = run.xy[0] + (np.sum(um * np.cos(hm) * dt), np.sum(um * np.sin(hm) * dt))
    assert abs(np.abs(um) @ dt - run.length) < 0.05 and math.dist(end, run.xy[-1]) < 0.1


@pytest.mark.parametrize("points,sections", [
    ([(0, 0), (60, 0), (60, 60)], [S(depth=3)]),
    ([(0, 0), (60, 0), (60, 60)], [S(depth=0), S(59, depth=3)]),
    ([(0, 0), (60, 0), (60, 60)], [S(depth=3), S(30, depth=0)]),
    ([(0, 0), (100, 0), (200, 60), (300, 60)], [S(depth=3), S(180, depth=0), S(195, depth=3)])])
def test_the_film_drives_the_line_that_was_worked_out(points, sections):
    """Was a fault as soon as the tool goes in or out between two points: the pieces of the Drive bend otherwise than the line that was checked."""
    run = C.work_out(C.Route(points, sections), machine())
    way = drive_plan.plan(run.drive(), Tracked(SPEC), fps=5.0)
    off = [float(np.hypot(*(run.xy - q).T).min()) for q in np.stack([way.x, way.y], 1)[::5]]
    assert math.dist((way.x[-1], way.y[-1]), run.xy[-1]) < 0.05 and abs(way.seconds / run.speeds().t[-1] - 1) < 0.03
    assert max(off) < 0.1, f"the film's machine drives up to {max(off):.1f} m beside the line that was worked out"


# --- odd input ----------------------------------------------------------------------------------------------------------------------------------

LINE = [(0, 0), (60, 0)]
BLADE = [(-3, 1), (-4, 1), (-4, -6), (-3, -6)]
THIN = TrackedSpec("x", 0.0, 11, 9, 1.2, 0.4, 0.1, 0.07)
ODD = {
    "straight back on itself": lambda: C.work_out(C.Route([(0, 0), (60, 0), (0, 0)], [S(depth=3)]), machine()),
    "straight back on itself, mend": lambda: C.mend(C.Route([(0, 0), (60, 0), (0, 0)], [S(depth=3)]), machine()),
    "no tool": lambda: C.work_out(C.Route(LINE, [S(depth=3)]), C.Machine(SPEC, None)),
    "tracks on one line": lambda: C.work_out(C.Route(LINE, [S(depth=3)]), C.Machine(THIN, upright(3, 5))),
    "height as text": lambda: C.work_out(C.Route(LINE), machine(outlines=[C.Outline("m", C.box(7, 8, 5))]), [C.Thing("a", LINE, height="1.5")]),
    "buried as text": lambda: C.work_out(C.Route(LINE, [S(depth=3)]), machine(), [C.Thing("a", LINE, buried="1.5")]),
    "no sections": lambda: C.work_out(C.Route(LINE, None), machine()),
    "mend at a word": lambda: C.mend(C.Route([(0, 0), (60, 0), (60, 60)], [S(depth=3)]), machine(), at="there"),
    "one point": lambda: C.work_out(C.Route([(0, 0)], [S(depth=3)]), machine()),
    "a place that is not a number": lambda: C.work_out(C.Route([(0, 0), (math.nan, 0)], [S(depth=3)]), machine()),
    "a depth that is not a number": lambda: C.work_out(C.Route(LINE, [S(depth=math.nan)]), machine()),
    "a blade of no thickness": lambda: C.work_out(C.Route(LINE, [S(depth=3)]), machine(C.Tool([C.Blade("a", BLADE, 0.0, cuts=1.0)]))),
}


@pytest.mark.parametrize("name", ODD)
def test_what_cannot_be_is_a_sentence(name):
    """Was a fault where another error than ``RunError`` comes out (RUN-API.md: "What cannot be raises RunError")."""
    try:
        ODD[name]()
    except C.RunError as e:
        assert str(e).strip().endswith((".", "?")) and len(str(e).split()) > 3, str(e)
    except Exception as e:
        pytest.fail(f"{name}: {type(e).__name__}: {e}")


@pytest.mark.parametrize("points", [[(0, 0), (0.01, 0)], [(0, 0), (0, 0), (50, 0), (50, 0), (90, 10)], [(0, 0), (50, 0), (1, 1)],
                                    [(1e6, 1e6), (1e6 + 80, 1e6)]], ids=["1 cm", "doubled", "hairpin", "1000 km away"])
def test_odd_lines_are_worked_out(points):
    run = C.work_out(C.Route(points, [S(depth=3)]), machine(cables=[C.Cable(3.0)], outlines=[C.Outline("machine", C.box(7, 8, 5))]))
    v = run.speeds()
    assert all(np.isfinite(a).all() for a in (run.xy, run.heading, v.t, v.left, v.right)) and not any("nan" in w for w in said(run))
    assert math.dist(run.xy[-1], points[-1]) < 1e-6


# --- time ---------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("fence", [0, 300], ids=["no things", "a fence of 300 points"])
def test_two_kilometres_within_two_seconds(fence):
    """Was a fault with a fence as a map gives it, 10 m beside a winding line (the brief: 2 km worked out within 2 s)."""
    a = np.linspace(0, 1700, 90)
    m = machine(cables=[C.Cable(3 + i, f"cable {i}", side=0.1 * i) for i in range(4)],
                outlines=[C.Outline("machine", C.box(7, 8, 5)), C.Outline("crane", C.reach(0, 0, 14))])
    route = C.Route(np.stack([a, 45 * np.sin(a / 50)], 1), [S(depth=3), S(500, "Beach", 5), S(900, "Dune gap", 2), S(1200, "Inland", 5)])
    things = [C.Thing("fence", np.stack([np.linspace(0, 1700, fence), np.full(fence, 10.0)], 1))] if fence else []
    t, y = steady.best(lambda: C.work_out(route, m, things), 3)
    assert steady.scaled(t, y) < 2.0, f"{steady.scaled(t, y):.1f} s"
