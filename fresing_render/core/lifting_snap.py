"""Putting a set of lifting gear on the load (task 0479, Lifting G1; study 0458 section C, owner's picks 5–7) – plain
Python + NumPy, no Blender.

**Input: points as plain numbers.** A lift point is its hole's middle, the hole's axis, the hole's diameter and the
plate's thickness along that axis (``LiftPoint``) – one set of numbers per POINT, never per object, so a padeye on a
merged object (task 0341: one object per sub-assembly) is as good as one on a part of its own. G2 reads them from the
model (the round face a click in the hole finds: its axis, radius and length).

**What happens** (``place``):

1. The set's ends go to the points by angle round the CoG (``name_points``: A, B, C … counter-clockwise seen from
   above, starting behind the CoG on the −x side); ``swap`` puts an end on another point by name.
2. Each end's shackle goes on with its **pin through the padeye's hole** (★, pick 6): pin on the hole's axis, the plate
   in the middle of the jaw, the bow turned in the padeye's plane towards its leg. A per-point switch (``pin_through``
   False) turns it round: the bow through the hole, the pin at the leg. What the padeye's plane cannot follow is the
   **side angle** – the leg out of the bow's plane – and by the maker table it leaves a share of the shackle's WLL
   (pick 7: 0–5° 100 %, to 45° 70 %, to 90° 50 %, steps on the safe side; a library file may carry its own table).
   The padeye's own side load is the engineer's to check: the app says so and does not check it.
3. The **smallest shackle that carries and fits**: pin through the hole and not loose in it, plate in the jaw and
   filling at least 75 % of it; when none fits, the reason ("a bushing or cheek plates").
4. Lengths: **Level** (★, pick 5) – each leg from the hook over the CoG to its point, rounded UP to whole links (a
   chain's shortening clutch, pitch 3 d) or to the sling's length step; **Equal** – the set's own lengths. Either way
   the hang solver (``core/lifting_hang``) says where the load comes to rest: its tilt, slack legs.

Sources of the side-load table: the familiar 3-point table of shackle makers (0° 100 %, 45° 70 %, 90° 50 % – e.g. Van
Beest Green Pin's user manual) read as steps, with the first 5° free as Washington State's WAC 296-155-33905 table
(0–5° none, 6–45° 30 % off, 46–90° 50 % off) and the app's own 5° flag (``lifting.SIDE_LOAD_ANGLE``). Crosby's
finer bands (to 10° 100 %, to 20° 85 %, to 30° 75 %, to 45° 70 %, to 90° 50 %) can be given as a file's own table.
The 75 % fill and the loose-pin rule (hole more than max(3 mm, 6 % of the pin) bigger) are common padeye design rules
the app uses as its own numbers (study 0458).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import lifting
from . import lifting_hang as HG
from . import units_text as ut

G = lifting.G
# (up to this angle out of the bow's plane in degrees, share of the WLL) – steps, the first row from 0°
SIDE_TABLE = ((5.0, 1.0), (45.0, 0.7), (90.0, 0.5))
LOOSE_MM = 3.0
LOOSE_REL = 0.06
FILL = 0.75
SHACKLES = (0.5, 0.75, 1.0, 1.5, 2.0, 3.25, 4.75, 6.5, 8.5, 9.5, 12.0, 13.5, 17.0, 25.0, 35.0, 55.0)
PADEYE_NOTE = ("The padeye's own side load (out of its plane) is not checked by Fresing Render – the engineer checks "
               "the padeye.")


@dataclass
class LiftPoint:
    """One lift point as plain numbers: hole middle (world, m), hole axis, hole diameter (m), plate thickness (m);
    ``rim`` = from the hole's middle to the plate's edge towards the leg (m, 0 = not known); ``pin_through`` = the
    shackle's pin through the hole (False: turned round, the bow through the hole)."""
    name: str
    centre: np.ndarray
    axis: np.ndarray
    hole: float
    plate: float
    rim: float = 0.0
    pin_through: bool = True

    def __post_init__(self):
        self.centre = np.asarray(self.centre, float)
        a = np.asarray(self.axis, float)
        n = float(np.linalg.norm(a))
        if n < 1e-12:
            raise ValueError(f"Lift point {self.name}: its hole has no axis.")
        self.axis = a / n


@dataclass
class Shackle:
    """A shackle's sizes (m) and WLL (kg)."""
    wll: float
    pin: float
    jaw: float                    # inside width
    inside: float                 # inside length: pin middle to the bow's inner crown
    bar: float = 0.0
    style: str = "bow"
    side_table: tuple = SIDE_TABLE

    @classmethod
    def of_wll(cls, wll_t: float, style: str = "bow") -> "Shackle":
        from . import lifting_gear as LG
        r = LG.shackle_numbers(wll_t, style)
        return cls(wll_t * 1000.0, r["pin"] / 1000.0, r["inside_width"] / 1000.0, r["inside_length"] / 1000.0,
                   r["bow"] / 1000.0, style)

    @classmethod
    def of_item(cls, data: dict) -> "Shackle":
        """From a library file's data (kind shackle); its own ``side_table`` [[angle, share], …] when it has one."""
        from . import lifting_library as LL
        fm = lifting.MASS_UNITS[LL.units_of(data)[0]]
        r = data.get("rigging") or {}
        w = data.get("wll")
        if isinstance(w, dict):
            w = w.get("straight", next(iter(w.values())))
        pin = float(r.get("pin", 20.0)) / 1000.0
        t = r.get("side_table")
        table = tuple((float(a), float(f)) for a, f in t) if isinstance(t, list) and t else SIDE_TABLE
        return cls(float(w) * fm, pin, float(r.get("inside_width", 1.6 * pin * 1000)) / 1000.0,
                   float(r.get("inside_length", 3.9 * pin * 1000)) / 1000.0,
                   float(r.get("bow", 0.85 * pin * 1000)) / 1000.0, str(r.get("style", "bow")), table)


def side_share(angle: float, table=SIDE_TABLE) -> float:
    """The share of a shackle's WLL left at ``angle`` degrees out of its bow's plane (steps: the first row at or above
    the angle). Beyond the table: 0 (not allowed)."""
    for top, share in table:
        if angle <= top + 1e-9:
            return float(share)
    return 0.0


def shackle_of_node(node: dict, lookup=None) -> Shackle:
    """The shackle of a set's node: its library item, else its own WLL."""
    from . import lifting_set as LS
    data = (lookup or LS.default_lookup)(node["ref"]) if node.get("ref") else None
    return (Shackle.of_item(data) if data else
            Shackle.of_wll(float(node.get("wll", 4.75)), node.get("style", "bow")))


def side_pull(axis, leg, table=SIDE_TABLE) -> tuple[float, float]:
    """(degrees the leg pulls out of the bow's plane, the share of the WLL left) of a shackle whose pin lies along
    ``axis`` and whose leg runs along ``leg``: the one sum for Put on the load and the plan's C4 row (task 0833b)."""
    a, u = np.asarray(axis, float), np.asarray(leg, float)
    s = abs(float(a @ u)) / (float(np.linalg.norm(a)) * float(np.linalg.norm(u)))
    angle = math.degrees(math.asin(min(1.0, s)))
    return angle, side_share(angle, table)


@dataclass
class Snap:
    point: str
    frame: np.ndarray             # 4 x 4: x = pin axis, z = towards the leg, y = z × x; origin = the pin's middle
    crown: np.ndarray             # where the leg starts (m, world)
    side_angle: float             # degrees: the leg out of the bow's plane
    share: float                  # of the shackle's WLL left
    fit: list                     # (status, words)
    padeye_angle: float = 0.0     # degrees: the leg out of the padeye's plane (the engineer's)


def fit_words(p: LiftPoint, s: Shackle) -> list:
    """(status, words) of what does not fit: red = it cannot go on, amber = it goes on but badly."""
    out = []
    mm = lambda x: ut.mm(x, 0)                  # noqa: E731
    if p.pin_through:
        if s.pin > p.hole + 1e-6:
            out.append(("red", f"{p.name}: the pin ({mm(s.pin)}) does not go through the hole ({mm(p.hole)}) – a "
                               "smaller shackle, or a bigger hole."))
        elif p.hole - s.pin > max(LOOSE_MM / 1000.0, LOOSE_REL * s.pin):
            out.append(("amber", f"{p.name}: the hole ({mm(p.hole)}) is {mm(p.hole - s.pin)} larger than the pin "
                                 f"({mm(s.pin)}) – loose: a bigger shackle, or a bushing in the hole."))
        if p.plate > s.jaw + 1e-6:
            out.append(("red", f"{p.name}: the plate ({mm(p.plate)}) is thicker than the jaw ({mm(s.jaw)}) – a bigger "
                               "shackle."))
        elif p.plate < FILL * s.jaw:
            out.append(("amber", f"{p.name}: the plate ({mm(p.plate)}) fills {p.plate / s.jaw:.0%} of the jaw "
                                 f"({mm(s.jaw)}) – spacers or cheek plates keep the shackle in line."))
        if p.rim and p.rim + s.pin / 2 > s.inside - 0.1 * s.pin:
            out.append(("red", f"{p.name}: the padeye's rim ({mm(p.rim)} from the hole) does not fit inside the bow "
                               f"({mm(s.inside)})."))
    else:                                       # turned round: the bow's bar through the hole
        bar = s.bar or 0.85 * s.pin
        if bar > p.hole + 1e-6:
            out.append(("red", f"{p.name}: the bow ({mm(bar)}) does not go through the hole ({mm(p.hole)}) – turn the "
                               "shackle back (pin through the hole), or a smaller shackle."))
        if p.plate > s.jaw * (1.55 if s.style == "bow" else 1.0) + 1e-6:
            out.append(("red", f"{p.name}: the plate ({mm(p.plate)}) does not fit inside the bow."))
    return out


def snap(p: LiftPoint, s: Shackle, toward) -> Snap:
    """The shackle on a lift point, its bow turned towards ``toward`` (the leg's other end, world m) as far as the
    padeye's plane lets it."""
    a = p.axis
    leg = np.asarray(toward, float) - p.centre
    n = float(np.linalg.norm(leg))
    if n < 1e-12:
        raise ValueError(f"Lift point {p.name}: the leg has no length.")
    leg /= n
    inplane = leg - a * float(leg @ a)
    m = float(np.linalg.norm(inplane))
    if m < 1e-9:                                # the leg runs along the hole: the worst case
        z = np.cross(a, [0.0, 0.0, 1.0] if abs(a[2]) < 0.9 else [1.0, 0.0, 0.0])
        z /= np.linalg.norm(z)
    else:
        z = inplane / m
    out_of_plane = side_pull(a, leg)[0]
    if p.pin_through:
        x = a
        y = np.cross(z, x)
        origin = p.centre
        crown = p.centre + z * s.inside
        side = out_of_plane
    else:                                       # the bow in the hole: the shackle hangs in line with its leg
        z = leg
        x = np.cross(a, z)
        if np.linalg.norm(x) < 1e-9:
            x = np.cross([0.0, 0.0, 1.0], z)
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        crown = p.centre + z * (s.inside + 0.5 * (s.bar or 0.85 * s.pin))
        origin = crown
        side = 0.0
    F = np.eye(4)
    F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = x, y, z, origin
    return Snap(p.name, F, crown, side, side_share(side, s.side_table), fit_words(p, s), out_of_plane)


def best_shackle(p: LiftPoint, force_kg: float, toward=None, style: str = "bow", sizes=SHACKLES):
    """The smallest shackle that carries ``force_kg`` (after its side-angle share, when ``toward`` is given) and fits
    the point: (Shackle or None, words). When none fits without a word, the smallest that goes on (amber only) with its
    words and the way out; none at all: None and why."""
    tried = []
    for w in sizes:
        s = Shackle.of_wll(w, style)
        share = snap(p, s, toward).share if toward is not None else 1.0
        if s.wll * share < force_kg:
            continue
        f = fit_words(p, s)
        if not f:
            return s, []
        tried.append((s, f))
    ok = [(s, f) for s, f in tried if not any(st == "red" for st, _ in f)]
    if ok:
        s, f = ok[0]
        return s, [w for _, w in f] + [f"{p.name}: no shackle fits the padeye cleanly – a bushing or cheek plates."]
    if not tried:
        return None, [f"{p.name}: no shackle up to {ut.t(sizes[-1])} carries {ut.t(force_kg / 1000, 2)}."]
    return None, [f"{p.name}: no shackle carries {ut.t(force_kg / 1000, 2)} and fits the padeye (hole "
                  f"{ut.mm(p.hole, 0)}, plate {ut.mm(p.plate, 0)}) – a bushing or cheek plates."]


# ---------------------------------------------------------------------------------------------------------------------
# points and ends

def name_points(points, cog) -> list:
    """The points in the order A, B, C …: by their angle round the CoG seen from above, counter-clockwise, starting at
    −180° (behind the CoG on the −x side). Each point's ``name`` is set."""
    c = np.asarray(cog, float)

    def angle(p):                               # −180° … +180°, the −x side itself counted as −180° (first)
        a = math.atan2(float(p.centre[1] - c[1]), float(p.centre[0] - c[0]))
        return a - 2 * math.pi if a > math.pi - 1e-12 else a
    pts = sorted(points, key=angle)
    for i, p in enumerate(pts):
        p.name = chr(ord("A") + i) if i < 26 else f"P{i + 1}"
    return pts


def assign(ends: list, points: list, swap: dict | None = None) -> dict:
    """{end id: point} – the ends (in the set's order) to the points (named by ``name_points``); ``swap`` = {end id:
    point name} moves an end onto another point (and the end that had it onto its old one)."""
    if len(ends) != len(points):
        raise ValueError(f"The set has {len(ends)} ends for {len(points)} points: pick which {len(ends)}.")
    out = {e: p for e, p in zip(ends, points)}
    by_name = {p.name: p for p in points}
    for e, name in (swap or {}).items():
        if e not in out:
            raise ValueError(f"The set has no end '{e}'.")
        if name not in by_name:
            raise ValueError(f"No lift point '{name}'.")
        other = next(k for k, v in out.items() if v.name == name)
        out[e], out[other] = by_name[name], out[e]
    return out


# ---------------------------------------------------------------------------------------------------------------------
# lengths

def round_up(length: float, nominal: float, pitch: float = 0.0, step: float = 0.0) -> float:
    """A leg's length as the gear can give it, never shorter than ``length``: a chain of ``nominal`` length shortened
    by whole links (``pitch``), or a sling in length steps (``step``); neither: as it is."""
    if pitch > 0:
        k = math.floor((nominal - length) / pitch + 1e-9)
        return nominal - max(0, k) * pitch
    if step > 0:
        return math.ceil(length / step - 1e-9) * step
    return length


def level_hook(crowns, cog, longest: float) -> np.ndarray:
    """The hook over the CoG at the height where the farthest leg is ``longest`` long (m)."""
    c = np.asarray(cog, float)
    best = None
    for q in crowns:
        q = np.asarray(q, float)
        h2 = (q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2
        if h2 > longest ** 2:
            raise ValueError(f"A leg of {ut.m(longest, 2)} cannot reach from over the CoG to a point "
                             f"{ut.m(math.sqrt(h2), 2)} away: longer legs.")
        z = q[2] + math.sqrt(longest ** 2 - h2)
        best = z if best is None else min(best, z)
    return np.array([c[0], c[1], best])


def level_lengths(crowns, hook, nominal: float, pitch: float = 0.0, step: float = 0.0) -> list:
    """Level (★): each leg = hook to its crown, rounded up to what the gear can give."""
    return [round_up(float(np.linalg.norm(np.asarray(hook) - np.asarray(q))), nominal, pitch, step) for q in crowns]


def level_fit(crowns, hook, nominal: float, pitch: float = 0.0, step: float = 0.0):
    """Level with whole links: the hook (over the CoG, at most as high as ``hook``) where the legs' lengths, rounded up
    to what the gear can give, are nearest to what each leg needs – so the load still hangs level (a leg 0.3 mm too
    long for its link would otherwise get a whole link more). Tries the heights down to one link / step lower at which
    one leg needs a length the gear has exactly; the highest of the best (within 0.1 mm). Returns (hook, lengths)."""
    hook = np.asarray(hook, float)
    unit = pitch if pitch > 0 else step
    if unit <= 0:
        return hook, level_lengths(crowns, hook, nominal)
    cr = [np.asarray(q, float) for q in crowns]
    h2 = [float((q[0] - hook[0]) ** 2 + (q[1] - hook[1]) ** 2) for q in cr]
    zs = {float(hook[2])}
    for q, hh in zip(cr, h2):
        need = math.sqrt(hh + (hook[2] - q[2]) ** 2)
        base = round_up(need, nominal, pitch, step)
        for L in (base - unit, base - 2 * unit):
            if L * L <= hh:
                break
            z = float(q[2] + math.sqrt(L * L - hh))
            if hook[2] - unit - 1e-12 <= z <= hook[2] + 1e-12:
                zs.add(z)
    best = None
    for z in sorted(zs, reverse=True):
        H = np.array([hook[0], hook[1], z])
        needs = [float(np.linalg.norm(H - q)) for q in cr]
        lens = [round_up(n, nominal, pitch, step) for n in needs]
        err = max(L - n for L, n in zip(lens, needs))
        if best is None or err < best[0] - 1e-4:
            best = (err, H, lens)
    return best[1], best[2]


# ---------------------------------------------------------------------------------------------------------------------
# the whole: a set on a load

@dataclass
class Placed:
    """A set on the load: which end on which point, the shackles, the legs' lengths, the hang and the rating."""
    ends: dict                    # end id -> point name
    snaps: dict                   # point name -> Snap
    shackles: dict                # point name -> Shackle
    lengths: list                 # m, per leg in the order of ``legs``
    legs: list                    # leg node ids
    hook: np.ndarray
    hang: object                  # lifting_hang.Hang
    rating: object                # lifting_set.Rating (with each shackle's side share)
    words: list = field(default_factory=list)      # fit and solver words (amber / red reasons)
    notes: list = field(default_factory=list)

    @property
    def tilt(self) -> float:
        return float(self.hang.tilts[0])

    def slack(self) -> list:
        return [lg.name for lg in self.hang.legs if not lg.taut]


def place(graph, points, mass: float, cog, mode: str = "level", hook=None, swap=None, pick_shackles: bool = False,
          lookup=None, groups=None, multi: str = "rigid") -> Placed:
    """Put a set whose legs meet at one node (1–4 legs; a shackle or a hook at each end, or nothing) on lift points.

    ``points``: LiftPoints (named here by ``name_points``); ``mass`` kg and ``cog`` (world m) of the load; ``mode``
    "level" (lengths solved, rounded up) or "equal" (the set's lengths); ``hook``: world point of the hook (default: over
    the CoG, as high as the longest leg lets it); ``pick_shackles``: the smallest shackle that carries and fits per point
    instead of the set's own. ``multi`` (task 0689): the "3 / 4 legs" rule of the plan's C3 (``lifting_set.rate``).
    Refuses (ValueError, plain words) what ``lifting_set.problems`` refuses."""
    from . import lifting_set as LS
    g = LS.flatten(graph, groups)
    probs = LS.problems(g, len(points), solving=True, groups=groups, lookup=lookup)
    if probs:
        raise ValueError(probs[0])
    if any(g.kind(n["id"]) == "spreader" for n in g.nodes):
        raise ValueError("A set with a spreader is put on the load by place_spreader.")
    pts = name_points(list(points), cog)
    ends = [e["id"] for e in LS.ends_of(g)]
    where = assign(ends, pts, swap)
    legs, fittings, words, notes = [], {}, [], []
    for e in ends:
        up = LS.path_up(g, e)[1:]
        leg = next((x for x in up if g.kind(x) in LS.LEGS), None)
        if leg is None:
            raise ValueError(f"The end {g.title(e)} has no leg above it.")
        legs.append(leg)
        fit = next((x for x in up[:up.index(leg)] if g.kind(x) == "shackle"), None)
        fittings[e] = fit
    nums = {x: LS.numbers(g.node(x), lookup) for x in legs}
    nominal = max(nums[x].nominal for x in legs)
    # shackles: the set's own, or the smallest that fits (by the uniform view's leg share first)
    shackles = {}
    for e in ends:
        p = where[e]
        f = fittings[e]
        if f is None:
            shackles[p.name] = None
            continue
        shackles[p.name] = shackle_of_node(g.node(f), lookup)
    hk0 = np.asarray(hook, float) if hook is not None else None

    def crowns_for(hk):
        out = []
        for e in ends:
            p = where[e]
            s = shackles[p.name]
            out.append(snap(p, s, hk).crown if s is not None else p.centre.copy())
        return out

    hk = hk0 if hk0 is not None else level_hook([where[e].centre for e in ends], cog, nominal)
    for _ in range(3):                              # the crowns depend on where the hook is, and back
        cr = crowns_for(hk)
        if hk0 is not None:
            break
        hk = level_hook(cr, cog, nominal)
    leg_num = nums[legs[0]]
    if mode == "level":
        if hk0 is None:
            for _ in range(2):                  # the hook a hair lower where whole links fit better; crowns follow
                hk, lengths = level_fit(cr, hk, nominal, leg_num.pitch, 0.0 if leg_num.pitch else 0.1)
                cr = crowns_for(hk)
            lengths = level_lengths(cr, hk, nominal, leg_num.pitch, 0.0 if leg_num.pitch else 0.1)
        else:
            lengths = level_lengths(cr, hk, nominal, leg_num.pitch, 0.0 if leg_num.pitch else 0.1)
    elif mode == "equal":
        lengths = [nums[x].length for x in legs]
    else:
        raise ValueError(f"Unknown way to set the lengths '{mode}': level or equal.")
    hang = HG.single(mass, cog, cr, lengths, hk, [where[e].name for e in ends])
    if pick_shackles:
        for e, lg in zip(ends, hang.legs):
            p = where[e]
            if fittings[e] is None:
                continue
            s, w = best_shackle(p, lg.force / G, hk)
            if s is not None:
                shackles[p.name] = s
            words += w
        cr = crowns_for(hk)
        hang = HG.single(mass, cog, cr, lengths, hk, [where[e].name for e in ends])
    snaps = {}
    derate = {}
    for e, f in fittings.items():
        p = where[e]
        s = shackles[p.name]
        if s is None:
            continue
        sn = snap(hanging(p, hang.poses[0]), s, hk)       # the side angle as it hangs, not at rest
        snaps[p.name] = sn
        words += [w for _, w in sn.fit]
        derate[f] = sn.share
        if sn.padeye_angle > lifting.SIDE_LOAD_ANGLE + 1e-9 and PADEYE_NOTE not in notes:
            notes.append(PADEYE_NOTE)
    words += hang.problems
    notes += hang.notes
    # the rating at the hang's angles, each shackle at its side share; shackles picked here count with their own WLL
    angles = {x: lg.angle for x, lg in zip(legs, hang.legs)}
    g2 = LS.Graph(g.data())
    for e, f in fittings.items():
        if f is not None:
            nd = g2.node(f)
            s = shackles[where[e].name]
            nd.pop("ref", None)
            nd["wll"] = s.wll / 1000.0
    rating = LS.rate(g2, angles, load=mass, lookup=lookup, derate=derate, multi=multi)
    return Placed({e: where[e].name for e in ends}, snaps, shackles, lengths, legs, hk, hang, rating, words, notes)


def hanging(p: LiftPoint, pose) -> LiftPoint:
    """A lift point moved with its load (``pose``: rest -> hanging, 4 x 4)."""
    M = np.asarray(pose, float)
    return LiftPoint(p.name, (M @ np.r_[p.centre, 1.0])[:3], M[:3, :3] @ p.axis, p.hole, p.plate, p.rim, p.pin_through)


def spreader_points(bottom, pose, hole: float, plate: float, axis=(0.0, 1.0, 0.0), names=None) -> list:
    """A spreader's bottom padeyes as lift points for the legs below it (``pose``: the spreader's 4 x 4 in the world;
    ``bottom``: its padeyes in its own frame)."""
    M = np.asarray(pose, float)
    out = []
    for i, b in enumerate(bottom):
        c = (M @ np.r_[np.asarray(b, float), 1.0])[:3]
        a = M[:3, :3] @ np.asarray(axis, float)
        out.append(LiftPoint(names[i] if names else f"S{i + 1}", c, a, hole, plate))
    return out


def place_spreader(graph, points, mass: float, cog, hook=None, height: float | None = None, lookup=None,
                   groups=None) -> Placed:
    """Put a set with ONE spreader (a start, the spreader – its top slings ``top_length`` m –, and one leg per bottom
    padeye down to a lift point) on the load: the spreader level over the CoG, its bottom padeyes to the points by angle
    round the CoG (A, B … as ``name_points``), each end's shackle on its point turned towards its padeye, the legs at
    their own lengths; the hang of load + spreader (``lifting_hang.with_spreader``) and the rating at its angles.
    ``height``: the spreader's bottom above the highest point at rest (default: the legs' length; the hang moves it)."""
    from . import lifting_set as LS
    g = LS.flatten(graph, groups)
    probs = LS.problems(g, len(points), solving=True, groups=groups, lookup=lookup)
    if probs:
        raise ValueError(probs[0])
    sps = [n for n in g.nodes if g.kind(n["id"]) == "spreader"]
    if len(sps) != 1:
        raise ValueError("place_spreader takes a set with one spreader." if sps else "The set has no spreader: place.")
    sp = sps[0]
    nd = dict(sp)
    if sp.get("ref"):
        d = (lookup or LS.default_lookup)(sp["ref"]) or {}
        r = dict(d.get("rigging") or {})
        nd = {**r, **{k: v for k, v in sp.items() if k not in ("ref",)}}
        if "mass" not in nd:                         # (task 0833a: a library item's mass is in t, a node's in kg)
            nd["mass"] = LS.numbers(sp, lookup).mass
    bottom = [np.asarray(b, float) for b in LS.spreader_bottom(sp, lookup)]
    top = [np.asarray(t, float) for t in (nd.get("top") or [[0.0, 0.0, float(nd.get("height", 0.3)) / 2]])]
    sp_cog = np.asarray(nd.get("cog") or [0.0, 0.0, 0.0], float)
    sp_mass = float(nd.get("mass") or 0.0)
    top_len = float(nd.get("top_length") or 2.0)
    # task 0545: a frame hung by two (or more) legs – those legs, each on its top padeye, are the top slings
    uppers = [k["from"] for k in LS.ins_in_order(g, sp["id"]) if g.kind(k["from"]) in LS.LEGS]
    if len(uppers) > 1:
        if len(uppers) > len(top):
            raise ValueError(f"The spreader hangs from {len(uppers)} legs but has {len(top)} top padeyes.")
        ins = {k["from"]: k.get("in") for k in g.ins(sp["id"])}
        top = [top[ins[u]] if isinstance(ins[u], int) and ins[u] < len(top) else top[i] for i, u in enumerate(uppers)]
        top_len = [LS.numbers(g.node(u), lookup).length for u in uppers]
    pts = name_points(list(points), cog)
    c = np.asarray(cog, float)
    # ends by the spreader's port, and the legs below each port
    ends = [e["id"] for e in LS.ends_of(g)]
    port_of, legs, fittings = {}, [], {}
    for e in ends:
        up = LS.path_up(g, e)
        k = up.index(sp["id"])
        child = up[k - 1]
        link = next(ln for ln in g.links if ln["from"] == sp["id"] and ln["to"] == child)
        port_of[e] = int(link.get("port", 0))
        below = up[1:k]
        leg = next((x for x in below if g.kind(x) in LS.LEGS), None)
        if leg is None:
            raise ValueError(f"The end {g.title(e)} has no leg under the spreader.")
        legs.append(leg)
        fittings[e] = next((x for x in below[:below.index(leg)] if g.kind(x) == "shackle"), None)
    nums = {x: LS.numbers(g.node(x), lookup) for x in legs}
    lengths = [nums[x].length for x in legs]
    # the spreader at rest: level, its CoG over the load's, its bottom ``height`` over the highest point
    zb = min(float(b[2]) for b in bottom)
    lift = max(float(p.centre[2]) for p in pts) + (height if height is not None else max(lengths))
    shift = np.array([c[0] - sp_cog[0], c[1] - sp_cog[1], lift - zb])
    b_world = [b + shift for b in bottom]
    t_world = [t + shift for t in top]
    # bottom padeyes to points: both sorted by angle round the CoG
    ang = lambda q: math.atan2(float(q[1] - c[1]), float(q[0] - c[0]))     # noqa: E731
    order = sorted(range(len(b_world)), key=lambda i: ang(b_world[i]))
    if len(order) == len(pts):                           # task 0833a: a beam lies on the ±180° seam – no crossed drops
        far = lambda o: sum(float(np.linalg.norm((b_world[i] - p.centre)[:2])) for i, p in zip(o, pts))   # noqa: E731
        order = min((order[k:] + order[:k] for k in range(len(order))), key=lambda o: round(far(o), 6))
    point_of_port = {port: pts[i] for i, port in enumerate(order)}
    where = {e: point_of_port[port_of[e]] for e in ends}
    shackles, words, notes, snaps, derate = {}, [], [], {}, {}
    for e in ends:
        f = fittings[e]
        p = where[e]
        if f is None:
            shackles[p.name] = None
            continue
        shackles[p.name] = shackle_of_node(g.node(f), lookup)
    crowns = []
    for e in ends:
        p = where[e]
        s = shackles[p.name]
        crowns.append(snap(p, s, b_world[port_of[e]]).crown if s is not None else p.centre.copy())
    hk = (np.asarray(hook, float) if hook is not None else
          np.array([c[0], c[1], max(float(t[2]) for t in t_world) + float(np.max(top_len))]))
    names = [where[e].name for e in ends]
    top_names = [f"top {u}" for u in uppers] if len(uppers) > 1 else None
    hang = HG.with_spreader(mass, cog, crowns, lengths, sp_mass, tuple(sp_cog + shift),
                            t_world, [b_world[port_of[e]] for e in ends], top_len, hk, names, top_names)
    pose = hang.poses[1]
    for e in ends:
        f = fittings[e]
        p = where[e]
        s = shackles[p.name]
        if s is None:
            continue
        sn = snap(hanging(p, hang.poses[0]), s, (pose @ np.r_[b_world[port_of[e]], 1.0])[:3])
        snaps[p.name] = sn
        words += [w for _, w in sn.fit]
        derate[f] = sn.share
        if sn.padeye_angle > lifting.SIDE_LOAD_ANGLE + 1e-9 and PADEYE_NOTE not in notes:
            notes.append(PADEYE_NOTE)
    words += hang.problems
    notes += hang.notes
    by_name = {lg.name: lg for lg in hang.legs}
    angles = {x: by_name[nm].angle for x, nm in zip(legs, names)}
    if top_names:
        angles.update({u: by_name[nm].angle for u, nm in zip(uppers, top_names)})
    g2 = LS.Graph(g.data())
    for e, f in fittings.items():
        if f is not None:
            n = g2.node(f)
            n.pop("ref", None)
            n["wll"] = shackles[where[e].name].wll / 1000.0
    rating = LS.rate(g2, angles, load=mass, lookup=lookup, derate=derate)
    return Placed({e: where[e].name for e in ends}, snaps, shackles, lengths, legs, hk, hang, rating, words, notes)
