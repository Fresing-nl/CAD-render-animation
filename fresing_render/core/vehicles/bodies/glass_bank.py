"""The truck for glass banks and underground containers (0894e): an open tub in two or three chambers that tips over its rear end. At work a bank hangs from the truck's own
loader crane, its floor open: a bell for bottles, or the steel box that stands in a pit under a pillar. Sizes: ``tasks/0894/REF-special.md``. Places: ``(d, y, z)``."""
from __future__ import annotations

from types import SimpleNamespace

from ..modular import Fact
from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._open import GUARDED, OVER_THE_REAR
from ._special import SUB, loft
from ._vessel import within, zones
from ._works import math, noise, np, rect, rounded, turn

W, FL, RIM = 1.25, SUB + .17, SUB + 1.72                                               # half its width, the tub's floor and rim
TIP = 46.0
GLASS = ("shard_green", "shard_brown", "shard_white")
TALL = {"bell": (1.52, .50), "pit": (3.02, .74)}                                      # a bank from its ring to its floor; what its open floor hangs below that


def _hook(lay):
    """Where the crane's hook hangs, as (d, y, z) of the body: only a crane that works with a hook."""
    if not lay.crane or lay.crane.id != "loader" or lay.crane_v.pose != "work" or lay.crane_v.tool not in ("hook", "winch"):
        return ()
    from ..cranes import _numbers as N
    from ..cranes.loader import axis
    p = N.plan(lay.crane_v)
    x = lay.crane_x - axis(lay.crane_v) + p.tip[0] * math.cos(p.turn)
    return (lay.body_front - x, p.side + p.tip[0] * math.sin(p.turn), lay.crane_z + p.tip[1] - N.hang(lay.crane_v))


FACTS = {"hook": Fact("where the hook of a loader crane at work hangs: metres behind the body's front, to the left, above the frame; () = there is none", _hook, (1.6, .0, 6.6))}


def shape(v):
    g = SimpleNamespace(L=v.length, d0=.05, c=v.length - .06, tip=v.pose == "tipped", work=v.pose == "work")
    n = {"three": 3, "two": 2}[v.chambers]
    g.walls = np.linspace(g.d0, g.c, n + 1)
    m = max(2, round((g.c - g.d0) / n / .62))
    g.ribs = [a + (e - a) * k / m for a, e in zip(g.walls, g.walls[1:]) for k in range(m)][1:]
    g.pivot = (g.L - .28, 0.0, SUB + .05)
    return g


def broken(b, name, mat, d, y, z, n, size=.05, seed=1):
    """Single splinters: thin three-cornered pieces lying as they fell."""
    rng = np.random.default_rng(seed)
    at = np.column_stack([-rng.uniform(*d, n), rng.uniform(*y, n), np.zeros(n)])
    at[:, 2] = z(-at[:, 0], at[:, 1]) + rng.uniform(0, .014, n)
    a, e = rng.normal(0, 1, (n, 3)), rng.normal(0, 1, (n, 3))
    k = size * rng.uniform(.5, 1.3, n)[:, None]
    a, e = a / np.linalg.norm(a, axis=1)[:, None] * k, e / np.linalg.norm(e, axis=1)[:, None] * k
    N = np.cross(a, e)
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    V = np.stack([at, at + a, at + e], 1).reshape(-1, 3)
    T = np.arange(3 * n).reshape(-1, 3)
    from ..kit import Part
    b.add(Part(name, mat, np.concatenate([V, V]), np.concatenate([T, T[:, ::-1] + 3 * n]), np.concatenate([np.repeat(N, 3, 0), -np.repeat(N, 3, 0)])))


def bottle(b, mat, at, look, k=1.0, jar=False):
    """One bottle (or a jar), lying as ``look`` says."""
    from ._works import onto
    mat = "clear" if mat == "shard_white" else mat
    r, h = (.043, .11) if jar else (.038, .30)
    p = [(0, 0), (r, .004), (r, h * .92), (r * .86, h), (0, h)] if jar else [(0, 0), (r, .005), (r, h * .60), (r * .38, h * .78), (r * .38, h), (0, h)]
    with b.set_at(at, onto(look)):
        b.lathe("BOTTLE", mat, [(q * k, z * k) for q, z in p], (0, 0, 0), "x", 9)


def glass(b, v, g):
    """What lies in every chamber: a heap of broken glass with whole bottles on it; tipped, the last chamber runs empty."""
    if v.carries == "empty":
        return
    n = len(g.walls) - 1
    seen = v.top != "net" or g.work or g.tip
    for q, (a, e) in enumerate(zip(g.walls, g.walls[1:])):
        mat = GLASS[q % 3] if n == 3 else (GLASS[0], GLASS[2])[q]
        full = (.95, .72, .84)[q % 3]
        a, e = a + .012, e - .012
        i, j = b.v.pick(34, 9, 3), b.v.pick(40, 11, 4)
        last = g.tip and q == n - 1

        def top(d, y, a=a, e=e, q=q, full=full, last=last):
            t = (d - a) / (e - a)
            heap = .24 * np.exp(-((t - .5) / .34) ** 2 - (y / .75) ** 2)
            z = FL + 1.02 * full + heap + (noise(t * 3 + q, y * 2.4, 3 + q) - .5) * .20 + (noise(t * 13, y * 9, 9 + q, 2) - .5) * .13
            return FL + .03 + (z - FL) * np.clip(-.35 + 1.25 * t, 0, 1) * np.clip((1.0 - t) / .16, .03, 1) ** .7 if last else z                # it slides to the open gate
        D, Y = np.meshgrid(np.linspace(a, e, i), np.linspace(-W + .062, W - .062, j), indexing="ij")
        P = np.stack([-D, Y, top(D, Y)], 2)
        low = P.copy()
        low[..., 2] = FL + .012
        b.add(loft("GLASS", mat, np.concatenate([P, low[:, ::-1]], 1), True, 60))
        if not b.near:
            continue
        rng = np.random.default_rng(20 + q)
        broken(b, "SPLINTER", mat, (a + .04, e - .04), (-W + .10, W - .10), top, (420 if seen else 120) if b.close else 70, .055 if b.close else .09, q + 3)
        for k in range((64 if seen else 14) if b.close else 5):
            d, y = rng.uniform(a + .20, e - .20), rng.uniform(-W + .37, W - .37)
            t = rng.uniform(0, 2 * math.pi)
            bottle(b, mat, (d, y, float(top(d, y)) + .03), (math.cos(t), math.sin(t), rng.uniform(-.3, .3)), 1.0, k % 4 == 3)


def tub(b, v, g):
    d0, c, ribs = g.d0, g.c, v.sides == "ribs"
    t = .055 if ribs else .035
    b.box("TUB FLOOR", "body", (d0, c), (-W + .02, W - .02), (FL - .012, FL), 0)
    for d in np.linspace(d0 + .15, c - .15, max(4, round((c - d0) / .45))) if b.near else ():
        b.box("FLOOR BEAM", "body", (d - .03, d + .03), (-W + .03, W - .03), (FL - .075, FL - .012), 0)
    b.beam("TUB RUNNER", "body", (d0, .43, FL - .115), (c - .02, .43, FL - .115), .10, .085, .008, both=True)
    for s in (1, -1):
        G = np.array([[(-d, s * y, z) for y, z in ((W - t - .05, FL - .01), (W - t, FL + .06), (W - t, RIM - .02))] for d in (d0, c)])
        b.bent_plate("TUB SIDE", G, .006, "body", away=(-c / 2, 0, FL + 1), angle=30)
    b.beam("TUB RIM", "body", (d0 - .04, W - .045, RIM), (c + .01, W - .045, RIM), .088, .10, .014, both=True)
    b.box("TUB SOLE", "body", (d0, c), (W - .075, W), (FL - .085, FL + .035), .010, 2, both=True)
    z0, z1 = FL + .03, RIM - .045
    if ribs:
        for d in g.ribs:
            w = .070 if min(abs(d - q) for q in g.walls) < .02 else .045
            b.sheet("TUB RIB", "body", [(d - w, W - t - .004), (d + w, W - t - .004), (d + w * .62, W - .004), (d - w * .62, W - .004)], "top", z0, z1, .003, both=True)
        b.box("TUB RAIL", "body", (d0, c), (W - t - .004, W - .018), (.5 * (z0 + z1) - .03, .5 * (z0 + z1) + .03), .010, 2, both=True) if b.near else None
    else:
        b.box("TUB SKIN", "body", (d0 + .004, c - .004), (W - .036, W - .008), (z0, z1), .012, 2, both=True)
        for d in g.walls[1:-1]:
            b.box("TUB SEAM", "body", (d - .05, d + .05), (W - .036, W - .001), (z0, z1), .008, 2, both=True)
    for d in (d0, c - .05):
        b.box("TUB POST", "body", (d, d + .06), (W - .075, W), (FL, RIM - .04), .008, 2, both=True)
    b.sheet("TUB FRONT", "body", [(-W + .03, FL - .01), (W - .03, FL - .01), (W - .03, RIM + .26), (W - .22, RIM + .42), (-W + .22, RIM + .42), (-W + .03, RIM + .26)], "front", d0 - .006, d0 + .002)
    b.beam("TUB RIM", "body", (d0 - .01, -W + .22, RIM + .42), (d0 - .01, W - .22, RIM + .42), .06, .05, .010)
    for y in (-.8, -.27, .27, .8) if b.near else ():
        b.box("FRONT RIB", "body", (d0 - .052, d0 - .006), (y - .035, y + .035), (FL, RIM + .40), .008)
    # walls between the colours hang from pins at the rim: the driver lets them go one after another
    for k, d in enumerate(g.walls[1:-1]):
        with b.move(f"wall_{k + 1}", (d, 0, RIM - .02), "y", 60.0, 26.0 if g.tip and k == len(g.walls) - 3 else 0.0):
            b.box("CHAMBER WALL", "body", (d - .004, d + .004), (-W + .066, W - .066), (FL + .02, RIM - .03), 0)
            b.beam("WALL BAR", "body", (d, -W + .066, RIM - .02), (d, W - .066, RIM - .02), .06, .06, .008)
            for z in (FL + .5, FL + 1.0) if b.near else ():
                b.box("WALL RIB", "body", (d - .03, d + .03), (-W + .07, W - .07), (z - .03, z + .03), .006)
        b.box("WALL LATCH", "steel", (d - .07, d + .07), (W - .004, W + .012), (FL + .06, FL + .15), .008, both=True) if b.near else None
        b.lathe("WALL PIN", "steel", [(0, 0), (.036, 0), (.036, .02), (.030, .028), (0, .028)], (d, W - .005, RIM - .02), "y", 14, both=True) if b.near else None


def gate(b, v, g):
    c = g.c
    with b.move("rear_gate", (c + .03, 0, RIM + .06), "y", 85.0, 52.0 if g.tip else 0.0):
        b.sheet("REAR GATE", "body", rounded(rect(-W + .02, FL - .06, W - .02, RIM - .01, 0), .02, 2), "front", c + .014, c + .024)
        b.frame_loop("GATE FRAME", "body", [(-W + .01, FL - .07), (W - .01, FL - .07), (W - .01, RIM), (-W + .01, RIM)], "front", c + .02, c + .085, .09)
        for y in (-.62, 0, .62) if b.near else ():
            b.box("GATE RIB", "body", (c + .022, c + .075), (y - .04, y + .04), (FL, RIM - .08), .008)
        b.box("GATE BAR", "body", (c + .022, c + .080), (-W + .08, W - .08), (FL + .68, FL + .76), .008) if b.near else None
        for s in (1, -1):
            b.sheet("GATE ARM", "body", rounded([(c - .10, RIM + .02), (c + .09, RIM - .06), (c + .09, RIM + .04), (c + .03, RIM + .10), (c - .10, RIM + .08)], .02, 2), "side", s * (W - .10) - .012, s * (W - .10) + .012)
        b.stripes("front", (-W + .10, -.70), (FL - .055, FL + .055), c + .0865, lean=-1, out=-1)
        b.stripes("front", (.70, W - .10), (FL - .055, FL + .055), c + .0865, lean=1, out=-1)
    for s in (1, -1):
        b.sheet("GATE LUG", "body", rounded([(c - .06, RIM), (c + .06, RIM), (c + .06, RIM + .10), (c, RIM + .12), (c - .05, RIM + .08)], .02, 2), "side", s * (W - .055) - .010, s * (W - .055) + .010)
        b.pipe("GATE PIN", "steel", [(c + .03, s * (W - .02), RIM + .06), (c + .03, s * (W - .14), RIM + .06)], .022, 12)
        b.box("GATE CLAW", "steel", (c + .02, c + .11), (s * (W - .30) - .03, s * (W - .30) + .03), (FL - .13, FL - .05), .010) if b.near else None


def net(b, v, g):
    """A net on two ropes keeps the splinters in; at work it lies rolled up before the front."""
    if v.top != "net":
        return
    z = RIM + .075
    if g.work or g.tip:
        b.pipe("NET ROLL", "black", [(g.d0 + .16, -W + .10, z + .03), (g.d0 + .16, W - .10, z + .03)], .085, 12)
        return
    step = .11 if b.close else .30
    for y in np.arange(-W + .06, W - .05, step):
        b.quad("NET", "black", [(g.d0, y - .003, z), (g.d0, y + .003, z), (g.c, y + .003, z), (g.c, y - .003, z)], .003) if b.near else None
    for d in np.arange(g.d0 + .02, g.c, step) if b.near else ():
        b.quad("NET", "black", [(d - .003, -W + .04, z + .003), (d + .003, -W + .04, z + .003), (d + .003, W - .04, z + .003), (d - .003, W - .04, z + .003)], .003)
    for s in (1, -1):
        b.pipe("NET ROPE", "black", [(g.d0, s * (W - .045), z), (g.c, s * (W - .045), z)], .009, 6)


# --------------------------------------------------------------------------------------------- the banks
def rigging(b, at, drop):
    """From the crane's hook: a shackle, a cross bar with two hooks – one carries the bank, the other pulls its floor open."""
    d, y, z = at
    ring = [(d, y + .055 * math.cos(t), z - .018 + .075 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 15)]
    b.pipe("CRANE RING", "steel", ring, .013, 7)
    b.box("CROSS BAR", "yellow_hose", (d - .24, d + .24), (y - .035, y + .035), (z - .22, z - .13), .010)
    b.box("CROSS BAR", "yellow_hose", (d - .035, d + .035), (y - .05, y + .05), (z - .15, z - .075), .010)
    for q in (-.17, .17):
        b.pipe("CROSS HOOK", "steel", [(d + q, y, z - .20), (d + q, y, z - .30), (d + q + .045, y, z - .345), (d + q + .075, y, z - .30)], .014, 8, bend=.03)
    b.pipe("BANK SLING", "galv", [(d - .17, y, z - .33), (d - .10, y, z - drop)], .013, 7)
    b.pipe("BANK SLING", "galv", [(d + .19, y, z - .33), (d + .10, y, z - drop)], .013, 7)


def bell(b, v, at):
    """A bell of glass fibre: round holes in rubber rosettes, a steel floor in two halves that swings open."""
    d, y, top = at
    z0 = top - TALL["bell"][0]
    r = .78
    b.lathe("BANK BELL", "body", [(.70, .0), (r, .02), (r + .012, .10), (r + .012, .16), (r - .004, .19), (r - .02, .78), (r - .04, .98), (.60, 1.22), (.44, 1.34), (.20, 1.41), (0, 1.42)], (d, y, z0), "z", 40, angle=40)
    b.lathe("BANK FOOT", "galv", [(.66, -.02), (r + .004, -.02), (r + .016, .0), (r + .016, .05), (.66, .05)], (d, y, z0), "z", 40)
    b.lathe("BANK RING", "galv", [(0, 0), (.16, 0), (.16, .025), (.05, .03), (.05, .10), (0, .10)], (d, y, z0 + 1.415), "z", 18)
    for k, a in enumerate((0, 120, 240)):
        t = math.radians(a + 90)
        with b.set_at((d - .735 * math.cos(t), y + .735 * math.sin(t), z0 + 1.02), turn("z", a + 90) @ turn("y", -12)):
            b.lathe("ROSETTE", "rubber", [(.10, 0), (.175, 0), (.185, .012), (.175, .024), (.11, .028), (.10, .016)], (0, 0, 0), "x", 24)
            b.lathe("ROSETTE HOLE", "black", [(0, .0), (.105, .0), (.105, .008), (0, .008)], (0, 0, 0), "x", 18)
        if b.near:                                                                   # what goes in: a round sign
            with b.set_at((d - .772 * math.cos(t), y + .772 * math.sin(t), z0 + .52), turn("z", a + 90) @ turn("y", -1.5)):
                b.lathe("BANK SIGN", "plate_white", [(0, -.002), (.17, -.002), (.17, .004), (0, .004)], (0, 0, 0), "x", 26)
                b.lathe("BANK SIGN", GLASS[k], [(0, .003), (.13, .003), (.13, .008), (0, .008)], (0, 0, 0), "x", 26)
    floor_open(b, d, y, z0, .70, True)


def pit(b, v, at):
    """The underground kind: pillar with its hatch, the walking floor of chequer plate, the steel box below."""
    d, y, top = at
    z0 = top - TALL["pit"][0]
    zp = z0 + 1.92                                                                    # the platform
    b.box("PIT PILLAR", "body", (d - .28, d + .28), (y - .28, y + .28), (zp + .02, zp + .98), .07, 4)
    b.box("PILLAR HEAD", "stainless", (d - .29, d + .29), (y - .29, y + .29), (zp + .96, zp + 1.02), .05, 3)
    b.lathe("ROSETTE", "rubber", [(0, 0), (.16, 0), (.17, .012), (.16, .024), (.10, .026), (.10, .008), (0, .008)], (d, y + .279, zp + .70), "y", 24)
    b.lathe("ROSETTE", "rubber", [(0, 0), (.16, 0), (.17, .012), (.16, .024), (.10, .026), (.10, .008), (0, .008)], (d, y - .279, zp + .70), (0, -1, 0), 24)
    b.lathe("BANK RING", "galv", [(0, 0), (.09, 0), (.09, .05), (.05, .06), (.05, .09), (0, .09)], (d, y, zp + 1.01), "z", 16)
    b.box("PIT PLATFORM", "galv", (d - .86, d + .86), (y - .86, y + .86), (zp - .06, zp + .016), .008)
    if b.near:
        for a, e in (((d - .84, d + .84), (y + .30, y + .84)), ((d - .84, d + .84), (y - .84, y - .30))):
            b.chequer(a, e, zp + .0165, "alu", pitch=.09)
    w = .70
    for s in (1, -1):
        b.box("PIT BOX", "galv", (d - w, d + w), (y + s * w - .003, y + s * w + .003), (z0, zp - .06), 0)
        b.box("PIT BOX", "galv", (d + s * w - .003, d + s * w + .003), (y - w, y + w), (z0, zp - .06), 0)
        for z in (z0 + .06, z0 + .66, z0 + 1.26, zp - .12) if b.near else (z0 + .06,):
            b.box("PIT RIB", "galv", (d - w - .035, d + w + .035), tuple(sorted((y + s * w, y + s * (w + .035)))), (z - .035, z + .035), .008)
            b.box("PIT RIB", "galv", tuple(sorted((d + s * w, d + s * (w + .035)))), (y - w, y + w), (z - .035, z + .035), .008)
        for q in (1, -1):
            b.beam("PIT POST", "galv", (d + s * (w - .004), y + q * (w - .004), z0), (d + s * (w - .004), y + q * (w - .004), zp - .06), .07, .07, .006)
    floor_open(b, d, y, z0, w, False)


def floor_open(b, d, y, z0, w, round_):
    """Two halves on hinges at the outside hang down; a rod from the second hook goes through the middle."""
    for s in (1, -1):
        name = "bank_floor.L" if s > 0 else "bank_floor.R"
        with b.move(name, (d, y + s * w, z0), "x", s * 80.0, s * 72.0):
            if round_:
                a = np.linspace(0, math.pi, 15 if b.close else 7)
                o = [(d + w * .97 * math.cos(t), y + s * (w * .97 * math.sin(t) * .985 + .008)) for t in a]
            else:
                o = [(d - w + .02, y + s * .008), (d + w - .02, y + s * .008), (d + w - .02, y + s * (w - .01)), (d - w + .02, y + s * (w - .01))]
            b.sheet("BANK FLOOR", "galv", o if s > 0 else o[::-1], "top", z0 - .012, z0 - .004)
            for q in (-.5, 0, .5) if b.near else ():
                b.box("BANK FLOOR RIB", "galv", (d + q * w - .02, d + q * w + .02), tuple(sorted((y + s * .03, y + s * w * .78))), (z0 - .045, z0 - .012), .004)
    b.pipe("BANK ROD", "galv", [(d + .10, y, z0 + .5), (d + .10, y, z0 - .06)], .016, 8) if b.near else None


def hanging(b, v, g):
    d, y, z = v.hook
    kind = v.bank
    drop = max(.72, z - (RIM + .20 + sum(TALL[kind])))                                 # let down until its floor just swings clear of the edge
    rigging(b, (d, y, z), drop - .06)
    (bell if kind == "bell" else pit)(b, v, (d, y, z - drop + .10))
    if not b.near:
        return
    q = int(np.clip(np.searchsorted(g.walls, d) - 1, 0, len(g.walls) - 2))
    mat = GLASS[q % 3] if len(g.walls) == 4 else (GLASS[0], GLASS[2])[q]
    z1 = z - drop + .10 - TALL[kind][0]
    rng = np.random.default_rng(11)
    lo = RIM - .30
    for k in range(34 if b.close else 9):                                             # and the glass comes down
        t = rng.normal(0, 1, 3)
        bottle(b, mat, (d + rng.normal(0, .20), y + rng.normal(0, .17), rng.uniform(lo, max(lo + .1, z1 - .02))), t / np.linalg.norm(t), 1.0, k % 5 == 4)
    broken(b, "SPLINTER", mat, (d - .35, d + .35), (y - .30, y + .30), lambda a, c: rng.uniform(lo, max(lo + .1, z1), len(a)), 90 if b.close else 20, .06, 8)


@within
def make(b, v):
    g = shape(v)
    b.keep = ("TUB SIDE", "TUB RIB", "TUB SKIN", "GLASS", "REAR GATE", "BANK BELL", "PIT BOX", "TUB RIM") if b.near else ()
    b.subframe(.02, g.L - .10)
    b.box("PIVOT BEAM", "chassis", (g.pivot[0] - .07, g.pivot[0] + .07), (-.56, .56), (SUB - .12, SUB - .01), .01)
    for s in (1, -1):
        b.lathe("PIVOT", "steel", [(0, -.05), (.05, -.05), (.05, .05), (0, .05)], (g.pivot[0], s * .50, g.pivot[2]), "y", 16)
    with b.move("tub", g.pivot, "y", -TIP, -TIP if g.tip else 0.0):
        tub(b, v, g)
        gate(b, v, g)
        net(b, v, g)
        glass(b, v, g)
        if v.used != "new":
            scratched(b, v, g)
        b.beacon(g.d0 - .02, W - .42, RIM + .44, "body_beacon", both=True)
        b.side_markers(W + .001, FL - .025, .4, g.c - .3)
        b.tape(g.d0 + .05, g.c - .05, W + .0015, FL + .012, .045)
    q = turn("y", -TIP if g.tip else 0.0)
    e = q @ np.array([-(1.15 - g.pivot[0]), 0, FL - .10 - g.pivot[2]]) + [-g.pivot[0], 0, g.pivot[2]]
    if g.tip:
        b.ram_stages((1.65, 0, SUB - .12), (-float(e[0]), 0, float(e[2])), 1.0)
        if b.near and v.carries != "empty":                                                         # it runs out under the gate onto a heap behind the truck
            p = q @ np.array([-(g.c + .04 - g.pivot[0]), 0, FL + .05 - g.pivot[2]]) + [-g.pivot[0], 0, g.pivot[2]]
            zr, rng = -v.frame_z, np.random.default_rng(31)
            mat = GLASS[2]
            P = b.heap("GLASS HEAP", mat, (-p[0] + .16, 0, zr), .70, 1.1, .36)
            for n in range(60 if b.close else 8):
                t, fall = rng.normal(0, 1, 3), n % 2
                at = (-p[0] + .06 + rng.uniform(0, .16), rng.uniform(-.8, .8), rng.uniform(zr + .3, p[2])) if fall else tuple(P[rng.integers(0, len(P))] + (0, 0, .03))
                bottle(b, mat, at, t / np.linalg.norm(t), 1.0, n % 4 == 3)
    else:
        b.lathe("TIP RAM", "body", [(0, -.40), (.095, -.40), (.095, .40), (0, .40)], (1.55, 0, SUB - .02), "x", 18)
    if g.work:
        hanging(b, v, g)
    if not g.tip:
        b.boxes = [((g.c, 2 * W, RIM - FL), (-g.c / 2, 0, (RIM + FL) / 2))]
        b.logo = [(s, -g.c / 2, (RIM + FL) / 2, .5 * g.c, .5, W + .002) for s in (1, -1)]
    second = 5 if v.livery == "frame" else 4
    return zones(b.done(1), [("BANK BELL", 6), ("PIT PILLAR", 6), ("TUB RIB", second), ("TUB RIM", second), ("TUB SOLE", second), ("TUB POST", second), ("TUB RAIL", second), ("TUB SEAM", second),
                             ("REAR GATE", 5 if v.livery == "gate" else 4), ("GATE", 5 if v.livery != "plain" else 4), ("", 4)])


def scratched(b, v, g):
    """Bare streaks where the banks strike the rim, rust from them, glass dust on the sole."""
    much = .34 if v.used == "worked" else .62
    for s in (1, -1):
        G = np.array([[(-d, s * (W + .0010), z) for d in np.linspace(g.d0, g.c, 41)] for z in np.linspace(RIM + .048, RIM - .046, 4)])
        b.crust(G, np.full(G.shape, [0, s, .0], float), much, .0010, 5 + s, .07, lambda u, w: 1 - .7 * u, "steel", name="SCRAPED RIM", run=.7)
        G = np.array([[(-d, s * y, RIM + .0510) for d in np.linspace(g.d0, g.c, 41)] for y in np.linspace(W - .085, W - .005, 4)])
        b.crust(G, np.full(G.shape, [0, 0, 1.0]), much + .16, .0010, 8 + s, .07, None, "steel", name="SCRAPED RIM", run=.7)
        if v.sides != "ribs" and b.close:
            G = np.array([[(-d, s * (W - .0068), z) for d in np.linspace(g.d0 + .1, g.c - .1, 61)] for z in np.linspace(RIM - .06, RIM - .55, 9)])
            b.runs(G, np.full(G.shape, [0, s, 0], float), much * .4, 15 + s, None, "rust", name="RUST RUN", width=.03)


def check(v, lay):
    if v.pose != "work":
        return ()
    if not v.hook:
        return (("A glass bank hangs from the truck's own crane: it needs a loader crane at work with a hook on its boom", ("body_pose", "crane", "crane_pose", "crane_tool")),)
    d, y, z = v.hook
    if not .55 < d < v.length - .6 or abs(y) > .55:
        return (("The crane's hook hangs beside the tub: turn it to 0° and set its reach so that it hangs over a chamber", ("body_pose", "crane_turn", "crane_reach")),)
    need = RIM + .15 + sum(TALL[v.bank]) + .62
    if z < need:
        return ((f"The bank would stand in the tub: the crane's hook must hang at least {math.ceil((need + v.frame_z) * 2) / 2:.1f} m above the road; this one gets to {z + v.frame_z:.1f} m", ("body_pose", "crane_lift", "crane_size", "body_bank", "crane_reach")),)
    return ()


def letters(v):
    g = shape(v)
    return [] if v.sides == "ribs" else [["side", -(a + .5 * (e - a) + .45 * (e - a) - .12), -(a + .12), FL + .45, FL + 1.05, W - .006] for a, e in zip(g.walls[:1], g.walls[1:])]


def _ready(key, label, cab, tub_, second, bank, livery="plain", sides="ribs", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": tub_, "vessel": tub_, "second": second, "works": bank, **more}, {"livery": livery, "sides": sides})


READY = (
    _ready("green", "All green", "RAL 6002", "RAL 6002", "RAL 6002", "RAL 6029", frame="RAL 7021"),
    _ready("blue_grey", "Blue, grey tub", "RAL 5010", "RAL 7042", "RAL 5010", "RAL 6005", "frame", frame="RAL 7021"),
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", "RAL 2011", "RAL 6002", "plain", "smooth", frame="RAL 7043"),
    _ready("white_green", "White, green frames", "RAL 9016", "RAL 9016", "RAL 6018", "RAL 9002", "frame", "smooth", frame="RAL 7016"),
    _ready("red_white", "Red cab, white tub, red gate", "RAL 3020", "RAL 9010", "RAL 3020", "RAL 5015", "gate", "smooth", frame="RAL 7021"),
    _ready("yellow_black", "Yellow, black frames", "RAL 1023", "RAL 1023", "RAL 9005", "RAL 6029", "frame", "ribs", frame="RAL 9005"),
)
O = Option
MODULE = Body("glass_bank", "Glass and bottle banks", make, weight=1, length=(4.4, 6.8, .05, 5.6), high=lambda v: RIM + .64, width=lambda v: 2.55, usual=GUARDED, gives=("open", "tips"),
              needs=OVER_THE_REAR, least=lambda v: 5.0, standing=lambda v: v.pose != "road", letters=letters, check=check, ready=READY, painted={"vessel": "Tub", "second": "Second colour", "works": "The bank on the hook"},
              fields=(Field("chambers", "Chambers", (O("three", "Three: green, brown, white", 6), O("two", "Two: coloured, white", 4))), Field("carries", "Glass", (O("glass", "Loaded", 7), O("empty", "Empty", 3))),
                      Field("sides", "The tub's sides", (O("ribs", "Ribs in sight", 6), O("smooth", "Smooth", 4))),
                      Field("livery", "Paint", (O("plain", "One colour", 6), O("frame", "Ribs and rims in the second colour", 4), O("gate", "Rear gate in the second colour", 3))),
                      Field("top", "On top", (O("open", "Open", 6), O("net", "A net", 5))),
                      Field("pose", "Stands", (O("road", "On the road", 9), O("work", "Emptying a bank with its crane", 0), O("tipped", "Tipped, gate open", 0))),
                      Field("bank", "The bank on the hook", (O("bell", "A bell for bottles", 6), O("pit", "An underground container", 5))),
                      Field("used", "Scratches", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 2)))),
              mass=lambda v: 1.4 + .42 * v.bed, asks=("bed", "frame_z", "hook"))
