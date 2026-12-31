"""Great bridges (task 1035e): which kind stands where a road crosses something wide, how big every piece of it is, and why. No Blender.

``plan(key, line, tags, over=…)`` gives a ``Plan``: the kind it proposes (or the one that is asked for), the numbers with a sentence each that says where they come from, the
road's height all along it, where it stands on the ground, the way that stays free for ships. ``Plan.reason`` is a sentence when it cannot be built; ``Plan.offers`` tells it for
every kind. ``bridge_build.build(plan)`` makes the shapes. Usual proportions only: **no proof of strength** (``NO_PROOF``). The note: ``tasks/1035/e-API.md``."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import bridge_kinds

NO_PROOF = "Drawn with the usual proportions of such bridges. It is a picture, not a proof of strength."
FEW, MOST = 12.0, 6000.0         # m: the lengths it takes

# waterway class: (a ship's beam m, free height m under a fixed bridge). The CEMT table of 1992 (its lowest of several heights where the class has several, 7.00 m from IV
# on for containers); "sea" and "ocean": a coaster and a big container ship, by what is free under the Severn (47 m), Normandy (52 m) and Great Belt (65 m) bridges
WATERWAYS = {"RA": (2.0, 2.0), "RB": (3.0, 3.25), "RC": (4.0, 4.0), "RD": (4.0, 30.0), "I": (5.05, 4.0), "II": (6.6, 5.0), "III": (8.2, 5.0), "IV": (9.5, 7.0), "Va": (11.4, 7.0),
             "Vb": (11.4, 9.1), "VIa": (22.8, 9.1), "VIb": (22.8, 9.1), "VIc": (34.2, 9.1), "VII": (34.2, 9.1), "sea": (24.0, 47.0), "ocean": (50.0, 65.0)}
FREE = {"road": 4.7, "rail": 6.2, "path": 2.6, "water": 1.5}               # m free over what else it crosses (road and path as core/place_extras, a railway with its wire)
# road class: (lanes, two carriageways, the steepest it climbs, a footway m on each side)
ROADS = {"motorway": (4, True, 0.04, 0.0), "trunk": (4, True, 0.05, 0.0), "primary": (2, False, 0.055, 2.0), "secondary": (2, False, 0.06, 2.0), "tertiary": (2, False, 0.065, 1.8),
         "unclassified": (2, False, 0.07, 1.5), "residential": (2, False, 0.07, 1.8), "cycleway": (1, False, 0.05, 0.0), "footway": (1, False, 0.05, 0.0), "canal": (1, False, 0.0, 1.2)}
STRUCTURES = {"beam": "box", "arch": "", "truss": "truss", "cantilever": "truss", "suspension": "suspension", "simple-suspension": "", "cable-stayed": "stayed", "floating": "",
              "humpback": "viaduct", "trestle": "causeway"}
MOVABLE = {"bascule": "bascule", "swing": "swing", "lift": "lift", "drawbridge": "draw"}


@dataclass(frozen=True)
class Over:
    """Something the bridge crosses, from ``a`` to ``b`` m along it: its top or its water at ``level``. For water: its class (``WATERWAYS``; "" = no ships), where the middle of
    the ships' way lies (``at``, m along; None = in the middle), a free height and width that are asked for (0 = by the class)."""
    kind: str
    a: float
    b: float
    level: float
    cls: str = ""
    at: float | None = None
    high: float = 0.0
    wide: float = 0.0


@dataclass
class Deck:
    """What lies across, from the middle out, the same on both sides: half the road, the kerb with the guard rail, the strip the cables stand in, the footway, the edge."""
    road: float
    lanes: int
    dual: bool = False
    guard: float = 0.60
    plane: float = 0.0
    foot: float = 0.0
    edge: float = 0.30
    water: bool = False          # it carries a canal

    @property
    def half(self) -> float:
        return 0.5 * self.road + self.guard + self.plane + self.foot + self.edge

    @property
    def cable(self) -> float:
        """m from the middle to the strip's middle."""
        return 0.5 * self.road + self.guard + 0.5 * self.plane


@dataclass(frozen=True)
class Number:
    """A size of a kind that can be typed: its words, the usual value and its limits as functions of the plan, where the rule comes from."""
    key: str
    words: str
    usual: object
    least: object
    most: object
    source: str = "guess"
    unit: str = "m"
    whole: bool = False


@dataclass
class Plan:
    key: str
    line: np.ndarray
    deck: Deck
    tags: dict
    over: tuple = ()
    country: str = ""
    year: int = 2000
    seed: int = 0
    edits: dict = field(default_factory=dict)
    ground: object = None
    grade: float = 0.05
    kind: str = ""
    why: str = ""
    reason: str = ""
    span: float = 0.0
    v: dict = field(default_factory=dict)          # every number of its kind
    says: dict = field(default_factory=dict)       # number -> where it comes from
    guesses: list = field(default_factory=list)
    offers: dict = field(default_factory=dict)     # kind -> "" or why not
    a: float = 0.0                                 # the great opening, m along
    b: float = 0.0
    supports: list = field(default_factory=list)   # what the great part stands on, m along
    piers: list = field(default_factory=list)      # the approaches' piers
    hump: float = 0.0
    mid: float = 0.0
    wide: float = 1.0
    short: float = 0.0                             # the approaches' spans are at most this long (0 = the usual rule): thinner where a road passes under them

    # ---- along it -------------------------------------------------------------------------------------------------------
    @property
    def name(self) -> str:
        return f"bridge/{self.key}"

    @property
    def spec(self):
        return bridge_kinds.KINDS[self.kind]

    @property
    def L(self) -> float:
        return self._way[-1]

    @property
    def _way(self):
        d = np.linalg.norm(np.diff(self.line[:, :2], axis=0), axis=1)
        return np.concatenate([[0.0], np.cumsum(d)])

    def road(self, x):
        """The road's height in its middle at ``x`` m along."""
        x = np.asarray(x, float)
        z0, z1 = self.line[0, 2], self.line[-1, 2]
        return z0 + (z1 - z0) * np.clip(x / self.L, 0.0, 1.0) + self.hump * bump((x - self.mid) / self.wide)

    def at(self, x):
        """(places (n, 2), left (n, 2)) at ``x`` m along; before and behind it straight on."""
        x = np.atleast_1d(np.asarray(x, float))
        s = self._way
        P = self.line[:, :2]
        u = np.gradient(P, s, axis=0) if len(P) > 2 else np.repeat((P[1:] - P[:1]) / max(s[-1], 1e-9), 2, 0)
        q = np.clip(x, 0.0, s[-1])
        p = np.stack([np.interp(q, s, P[:, i]) for i in (0, 1)], 1)
        t = np.stack([np.interp(q, s, u[:, i]) for i in (0, 1)], 1)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        return p + t * (x - q)[:, None], np.stack([-t[:, 1], t[:, 0]], 1)

    def world(self, V):
        """Points (m along, m to the left, height) -> the world."""
        V = np.asarray(V, float)
        p, n = self.at(V[:, 0])
        return np.column_stack([p + n * V[:, 1:2], V[:, 2]])

    def low(self, x, half=None) -> np.ndarray:
        """The lowest ground across the bridge at ``x``."""
        x = np.atleast_1d(np.asarray(x, float))
        if self.ground is None:
            return np.full(len(x), min(self.line[0, 2], self.line[-1, 2]) - 6.0)
        half = self.deck.half if half is None else half
        y = np.linspace(-half, half, 5)
        q = self.world(np.stack([np.repeat(x, 5), np.tile(y, len(x)), np.zeros(5 * len(x))], 1))
        z = np.asarray(self.ground(q[:, 0], q[:, 1]), float).reshape(len(x), 5)
        return np.nanmin(np.where(np.isfinite(z), z, np.nan), axis=1)

    # ---- the water ------------------------------------------------------------------------------------------------------
    @property
    def ships(self):
        """The way ships take: the widest or highest one asked for, or None."""
        q = [o for o in self.over if o.kind == "water" and (o.cls or o.high or o.wide)]
        return max(q, key=lambda o: (clear_of(o)[0], clear_of(o)[1])) if q else None

    def water(self, x: float):
        """The water's height at ``x`` or None on land."""
        return next((o.level for o in self.over if o.kind == "water" and o.a <= x <= o.b), None)

    def way(self, open_=False) -> tuple:
        """(from, to) of the ships' way, m along."""
        o = self.ships
        if o is None:
            return (self.mid, self.mid)
        w = clear_of(o, open_)[1]
        c = o.at if o.at is not None else 0.5 * (o.a + o.b)
        return (c - 0.5 * w, c + 0.5 * w)

    def blocked(self) -> list:
        """[(from, to)] where no pier may stand."""
        out = [(o.a - 1.2, o.b + 1.2) for o in self.over if o.kind != "water"]
        if self.ships is not None:
            out.append(self.way(self.spec.moves))
        return sorted(out)

    def ends(self) -> list:
        """What 1020i joins on to at both ends."""
        out = []
        for x, sg in ((0.0, -1.0), (self.L, 1.0)):
            z = float(self.road(x))
            h = 0.5 * self.deck.road
            p = self.world(np.array([(x, h, z), (x, -h, z)]))
            _q, n = self.at(x)
            out.append(dict(line=p.tolist(), level=z, width=self.deck.road, crossfall=0.02, direction=[float(n[0, 1] * sg), float(-n[0, 0] * sg)],
                            surface="water" if self.deck.water else "asphalt", footway=self.deck.foot))
        return out


# ------------------------------------------------------------------------------------------------------------------ small rules

_Q = np.linspace(0.0, 1.0, 201)
_G = np.where(_Q < 0.40, _Q / 0.40, np.where(_Q < 0.75, 1.0, (1.0 - _Q) / 0.25))
_B = np.concatenate([[0.0], np.cumsum(0.5 * (_G[1:] + _G[:-1]) * np.diff(_Q))])
STEEP = float(_B[-1])            # a hump of height 1 and half width 1 climbs 1 / STEEP


def bump(q):
    """A hump of height 1: round on top, straight slopes, round at its feet."""
    return 1.0 - np.interp(np.abs(q), _Q, _B) / STEEP


def clear_of(o: Over, open_=False) -> tuple:
    """(free height, free width) ships need: what is asked, else by the class. Two ships meet under a fixed bridge (4 beams), one passes an open one (1.35 beams + 1 m)."""
    beam, high = WATERWAYS.get(o.cls, (0.0, FREE["water"]))
    return o.high or high, o.wide or (1.35 * beam + 1.0 if open_ else 4.0 * beam)


def _num(tags, key):
    try:
        return float(str(tags.get(key, "")).replace(",", ".").split(";")[0].split(" ")[0])
    except ValueError:
        return None


def deck_of(tags: dict, edits: dict) -> tuple:
    """(Deck, the steepest climb) from the map's tags, by the road's class where they are silent."""
    cls = str(tags.get("highway", "")).replace("_link", "") or ("canal" if tags.get("waterway") or tags.get("bridge") == "aqueduct" else "secondary")
    if cls in ("path", "pedestrian", "steps", "bridleway", "track"):
        cls = "footway"
    n, dual, grade, foot = ROADS.get(cls, ROADS["unclassified"])
    lanes = _num(tags, "lanes")
    lanes = int(np.clip(lanes, 1, 12)) if lanes else n
    dual = dual and lanes >= 4
    wide = _num(tags, "width")
    if cls in ("cycleway", "footway"):
        road = wide or 4.0
    elif cls == "canal":
        road = wide or 3.6                                 # (Pontcysyllte's trough: 3.61 m)
    else:
        road = wide if wide and wide >= 3.0 else lanes * 3.5 + (2 * 3.0 + 2.6 if dual else 1.0)
    side = str(tags.get("sidewalk", "")).lower()
    foot = 0.0 if side in ("no", "none") else max(foot, 2.0) if side in ("both", "left", "right", "yes") else foot
    if tags.get("cycleway") in ("track", "lane") or tags.get("bicycle") in ("designated",) and cls in ("primary", "secondary", "trunk"):
        foot = max(foot, 3.2)
    foot = edits.get("foot", foot)
    road = float(np.clip(edits.get("road", road), 2.0, 60.0))
    return Deck(road, lanes, dual, guard=0.25 if cls in ("cycleway", "footway") else 0.60, foot=float(np.clip(foot, 0.0, 8.0)), water=cls == "canal"), grade


def _line(line):
    P = np.asarray(line, float)
    if P.ndim != 2 or P.shape[1] < 2 or len(P) < 2 or not np.isfinite(P).all():
        return None
    if P.shape[1] == 2:
        P = np.column_stack([P, np.zeros(len(P))])
    keep = np.concatenate([[True], np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1) > 1e-3])
    P = P[keep]
    return P if len(P) > 1 else None


def _smooth(P):
    """A bent line cut into short even pieces with its corners rounded a little."""
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))])
    n = max(3, int(s[-1] / 4.0) + 1)
    q = np.linspace(0.0, s[-1], n)
    R = np.stack([np.interp(q, s, P[:, i]) for i in range(3)], 1)
    for _ in range(12):
        R[1:-1] = 0.25 * R[:-2] + 0.5 * R[1:-1] + 0.25 * R[2:]
    return R


def _off(P) -> float:
    """How far a line lies beside the straight way between its ends, at most."""
    d = P[-1, :2] - P[0, :2]
    n = np.linalg.norm(d)
    if n < 1e-6:
        return math.inf
    v = P[:, :2] - P[0, :2]
    return float(np.abs(v[:, 0] * d[1] - v[:, 1] * d[0]).max() / n)


def _bend(P) -> float:
    """The tightest radius along a line."""
    if len(P) < 3:
        return math.inf
    d = np.diff(P[:, :2], axis=0)
    a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    s = np.linalg.norm(d, axis=1)
    k = np.abs(np.diff(a)) / np.maximum(0.5 * (s[1:] + s[:-1]), 1e-6)
    return float(1.0 / max(k.max(), 1e-9))


# ------------------------------------------------------------------------------------------------------------------ the plan

def plan(key, line, tags=None, over=(), *, ground=None, country="", year=None, seed=0, edits=None) -> Plan:
    """The bridge along ``line`` [(x, y, z), …] (its ends' heights = the finished road's). ``tags``: the map's; ``edits``: what the user chose: "kind", "span", any number of the
    kind, "road", "foot", "look", "delete" … It always wins. The same input gives the same bridge."""
    tags, edits = dict(tags or {}), dict(edits or {})
    deck, grade = deck_of(tags, edits)
    P = _line(line)
    y = year if year is not None else _num({"y": str(tags.get("start_date", ""))[:4]}, "y")
    base = Plan(str(key), P if P is not None else np.zeros((2, 3)), deck, tags, tuple(over), country.upper(), int(y) if y else 2000, int(seed), edits, ground,
                float(edits.get("grade", grade)))
    if not y:
        base.guesses.append("Its year is not known: drawn as one of about 2000.")
    if P is None:
        base.reason = "Its line has no length."
        return base
    length = base.L
    if edits.get("delete"):
        base.reason = "Taken away by hand."
        return base
    if not FEW <= length <= MOST:
        base.reason = f"It is {length:,.0f} m long: great bridges are drawn from {FEW:.0f} to {MOST:,.0f} m."
        return base
    bad = [o for o in base.over if not (np.isfinite([o.a, o.b, o.level]).all() and o.b > o.a)]
    if bad:
        base.reason = f"The {bad[0].kind} it crosses has no width."
        return base
    asked = edits.get("kind")
    if asked and asked not in bridge_kinds.KINDS:
        base.reason = f"There is no kind of bridge called \"{asked}\"."
        return base
    tried = {k: _try(base, k, edits if k == asked or not asked else {q: v for q, v in edits.items() if q in ("road", "foot", "grade", "look")}) for k in bridge_kinds.KINDS}
    offers = {k: p.reason for k, p in tried.items()}
    order = [(asked, "Chosen by hand.")] if asked else propose(base)
    got = next((k for k, _w in order if not offers[k]), order[0][0])
    out = tried[got]
    out.why = next(w for k, w in order if k == got)
    if not asked and got != order[0][0] and not out.reason:
        out.why += f" ({bridge_kinds.KINDS[order[0][0]].name} would be usual, but: {offers[order[0][0]]})"
    if not asked and not any(tags.get(k) for k in ("bridge:structure", "bridge:movable")):
        out.guesses.append("Its kind is not on the map: proposed by its width, height, road and age.")
    out.offers = offers
    return out


def propose(p: Plan) -> list:
    """[(kind, why)], the best first."""
    K = bridge_kinds.KINDS
    first = []
    t = str(p.tags.get("bridge:movable", "")).split(";")[0]
    if t in MOVABLE:
        first.append((MOVABLE[t], "The map says so."))
    t = str(p.tags.get("bridge:structure", "")).split(";")[0]
    mat = str(p.tags.get("bridge:material", p.tags.get("material", ""))).lower()
    L = p.L
    ship = p.ships
    high, need = clear_of(ship) if ship else (0.0, 0.0)
    wet = max((o.b - o.a for o in p.over if o.kind == "water"), default=0.0)
    p0 = min(p.line[0, 2], p.line[-1, 2])
    floor = min([o.level for o in p.over] or [float(p.low(0.5 * L)[0])])
    deep = p0 - floor
    if STRUCTURES.get(t):
        first.append((STRUCTURES[t], "The map says so."))
    elif t == "arch":
        first.append(("viaduct" if mat in ("stone", "brick", "masonry") or p.year < 1880 else "concrete_arch" if mat == "concrete" and deep > 0.2 * L else "steel_arch", "The map says an arch."))
    if p.tags.get("bridge") == "aqueduct" or p.deck.water:
        first.append(("viaduct" if p.year < 1900 or deep > 8 else "box", "It carries water."))
    if p.tags.get("bridge") == "viaduct" and p.year < 1900:
        first.append(("viaduct", "The map says a viaduct, and it is old."))
    rest = []
    say = lambda k, w: rest.append((k, w))                                                      # noqa: E731
    can = 0.95 * STEEP * p.grade * 0.5 * L
    if ship and floor + high + 0.02 * need + 1.5 > 0.5 * (p.line[0, 2] + p.line[-1, 2]) + can:   # a fixed one is too low for the ships: it opens
        _h, one = clear_of(ship, True)
        old = p.year < 1935
        w = f"Ships need {high:.0f} m and the road cannot climb so high here: it opens."
        if one <= 13 and (old or p.country == "NL" and p.deck.lanes <= 2):
            say("draw", w)
        if old and one > 24:
            say("swing", w)
        if one <= 58:
            say("bascule", w)
        say("lift", w)
        say("swing", w)
        say("draw", w)
    share = max(need, 0.55 * wet if wet > 120 else 0.0)
    if p.year < 1880:
        say("viaduct", "Its age: stone arches.")
    if L > 700 and share < 60 or L > 500 and deep < 7 and need < 40:
        say("causeway", "Long and low over shallow water: many equal spans.")
    if deep > 0.16 * L and 60 <= L <= 420:
        say("concrete_arch" if p.year < 1935 or L < 260 or p.country in ("CH", "AT", "IT") else "steel_arch", "A deep valley with firm sides: one arch.")
    if share > 850:
        say("suspension", f"An opening of {share:.0f} m: only a suspension bridge reaches so far.")
    if share > 170:
        say("stayed" if p.year >= 1965 else "suspension" if share > 330 or p.year > 1925 and p.country in ("US", "GB") else "truss", f"An opening of about {share:.0f} m, for its age.")
        say("suspension", "A wide opening.")
    if p.year < 1945:
        say("truss", "Its age: a lattice of steel.")
    if 60 <= max(share, 0.4 * L) and L <= 330 and deep < 0.16 * L:
        say("steel_arch", "One wide opening with the road low over it: an arch over the road.")
    say("box", "The usual one for its width: a concrete box built out from its piers.")
    say("truss", "A lattice of steel.")
    say("causeway", "Many equal spans.")
    say("viaduct", "Stone arches.")
    out, seen = [], set()
    for k, w in first + rest + [(k, K[k].name + " fits.") for k in K]:
        if k not in seen:
            seen.add(k)
            out.append((k, w))
    return out


def _try(base: Plan, kind: str, edits: dict) -> Plan:
    """The plan as one kind; its ``reason`` when it cannot stand."""
    import copy
    p = copy.copy(base)
    p.kind, p.edits, p.v, p.says, p.guesses = kind, edits, {}, {}, list(base.guesses)
    p.supports, p.piers, p.deck = [], [], copy.copy(base.deck)
    K, mod = p.spec, bridge_kinds.module(kind)
    p.reason = _shape(p, K, mod)
    return p


def _shape(p: Plan, K, mod) -> str:
    L = p.L
    P = p.line
    if K.bends:
        if len(P) > 2:
            p.line = _smooth(P)
            r = _bend(p.line)
            if r < 60.0:
                return f"The road bends too sharply on it (about {r:.0f} m): 60 m at least."
    else:
        off = _off(P)
        if off > max(0.4, L / 400.0):
            return f"The road bends on it ({off:.1f} m beside the straight way): {K.name.lower()} has to be straight."
        p.line = P[[0, -1]]
    L = p.L
    if p.deck.water and not getattr(mod, "WATER", False):
        return f"{K.name} does not carry a canal here."
    ship = p.ships
    p.mid = float(np.clip(0.5 * sum(p.way(K.moves)), 0.02 * L, 0.98 * L)) if ship else 0.5 * L
    if "at" in edits_of(p):
        p.mid = float(np.clip(p.edits["at"], 0.02 * L, 0.98 * L))
    p.wide = max(min(p.mid, L - p.mid), 1.0)
    if hasattr(mod, "deck"):
        mod.deck(p)
    need = clear_of(ship, K.moves)[1] if ship else 0.0
    told = p.edits.get("span")
    if told is not None and not (isinstance(told, (int, float)) and math.isfinite(told)):
        return "The span is no number."
    wet = max((o.b - o.a for o in p.over if o.kind == "water"), default=0.0)
    lo = K.least
    usual = mod.span(p, need, wet) if hasattr(mod, "span") else K.share * L
    p.span = float(told) if told is not None else float(np.clip(max(usual, need * 1.08 + 2.0 if need else 0.0), lo, max(K.most, lo)))
    p.says["span"] = "typed" if told is not None else (f"from its length and the {need:.0f} m ships need" if need else "from its length")
    if not lo - 1e-6 <= p.span <= K.most + 1e-6:
        return f"A span of {p.span:,.0f} m is outside what {K.name.lower()} is built for: {lo:,.0f} to {K.most:,.0f} m."
    if need and p.span < need + 1.0:
        return f"Ships need {need:.0f} m between the piers; {K.name.lower()} spans {min(p.span, K.most):,.0f} m here."
    room = getattr(mod, "room", None) or (lambda q: (0.5 * (K.around - 1.0) * q.span,) * 2)
    beside = room(p)
    if p.span + sum(beside) > L + 1e-6:
        for _ in range(30 if told is None else 0):
            if p.span + sum(beside) <= L or p.span <= max(lo, need + 1.0):
                break
            p.span = max(p.span * min(0.97, L / (p.span + sum(beside))), lo, need + 1.0)
            beside = room(p)
        if p.span + sum(beside) > L + 1e-6:
            return f"It needs {p.span + sum(beside):,.0f} m of length with its sides for a span of {p.span:,.0f} m; there are {L:,.0f} m."
    half = 0.5 * p.span
    p.mid = float(np.clip(p.mid, half + beside[0], max(L - half - beside[1], half + beside[0])))
    p.a, p.b = p.mid - half, p.mid + half
    p.wide = max(min(p.mid, L - p.mid), 1.0)
    if ship:
        f, t = p.way(K.moves)
        if (f < p.a + 0.4 or t > p.b - 0.4) and not (K.moves and hasattr(mod, "ways")):
            return "The ships' way lies too near an end: its great opening cannot be over it."
    for n in mod.NUMBERS:                                  # every number: typed, else the usual one
        lo_, hi_ = float(n.least(p)), float(n.most(p))
        v = p.edits.get(n.key)
        if v is None:
            v = float(np.clip(n.usual(p), lo_, hi_))
            p.says[n.key] = n.source
            if n.source.startswith("guess"):
                p.guesses.append(f"{n.words}: a guess.")
        else:
            if not (isinstance(v, (int, float)) and math.isfinite(v)):
                return f"{n.words} is no number."
            if not lo_ - 1e-6 <= v <= hi_ + 1e-6:
                w = "low" if v < lo_ else "much"
                return f"{n.words}: {v:,.4g} {n.unit} is too {'little' if w == 'low' else w} for a span of {p.span:,.0f} m; {lo_:,.4g} to {hi_:,.4g} {n.unit} would stand."
            p.says[n.key] = "typed"
        p.v[n.key] = int(round(v)) if n.whole else float(v)
    # the road's height: over the ships, over what else lies there
    can = STEEP * p.grade * p.wide
    want = 0.0
    if ship:
        high = clear_of(ship)[0]
        if K.moves:
            f, t = p.a, p.b
            least = max(0.8, min(1.2, high))
            high = float(p.edits.get("closed", least))
        else:
            f, t = p.way()
        want = _raise(p, f, t, ship.level + high + mod.depth(p))
        if want > can * 1.001:
            if K.moves:
                return f"The road lies too low over the water: its beams would hang in it ({want - can:.1f} m short)."
            return f"Ships need {high:.1f} m under it: the road would have to climb {want:.1f} m, and at {100 * p.grade:.0f} % it reaches {can:.1f} m. One that opens would do."
    wet_rows = [o for o in p.over if o is not ship]
    aside = [o for o in wet_rows if o.kind != "water" and not (o.b > p.a and o.a < p.b)]
    for o in aside:                                        # a road under an approach close to its end: shorter, thinner spans there
        if _raise(p, max(o.a, 0.0), min(o.b, L), o.level + (o.high or FREE.get(o.kind, 4.7)) + approach_depth(p)) > can * 1.001:
            p.short = max([12.0, *[q.b - q.a + 5.0 for q in aside]])
    ap = approach_depth(p)
    for o in wet_rows:
        d = mod.depth(p) if o.b > p.a and o.a < p.b else ap
        if o.kind == "water" and not o.high:
            got = min(FREE["water"], 0.6)
        else:
            got = o.high or FREE.get(o.kind, 4.7)
        r = _raise(p, max(o.a, 0.0), min(o.b, L), o.level + got + d)
        if r > can * 1.001 and o.kind != "water":
            return f"A {o.kind} below needs {got:.1f} m: the road would have to climb {r:.1f} m and reaches {can:.1f} m."
        want = max(want, min(r, can))
    p.hump = float(np.clip(max(want, min(L / 220.0, can) * (0.0 if K.id == "viaduct" else 1.0)), 0.0, max(can, 0.0)))
    if "hump" in p.edits:
        p.hump = float(np.clip(p.edits["hump"], want, can))
    said = mod.lay(p)
    if said:
        return said
    for x in [*p.supports, *p.piers]:
        for f, t in p.blocked():
            if f < x < t:
                return "A pier would stand in the ships' way or on a road below."
    return ""


def edits_of(p):
    return p.edits


def _raise(p, a, b, level) -> float:
    """How high the hump has to be for the road to reach ``level`` everywhere from ``a`` to ``b``."""
    x = np.linspace(a, b, 9)
    z0, z1 = p.line[0, 2], p.line[-1, 2]
    base = z0 + (z1 - z0) * np.clip(x / p.L, 0, 1)
    f = np.maximum(bump((x - p.mid) / p.wide), 1e-3)
    return float(np.maximum((level - base) / f, 0.0).max())


def approach_step(p) -> float:
    """m from pier to pier beside the great part."""
    h = max(float(p.road(p.a) - np.min(p.low([0.5 * p.a + 0.5, p.a]))), 3.0)
    return min(float(np.clip(2.0 * h, 16.0, 45.0)), p.short or 99.0)


def approach_depth(p) -> float:
    return float(np.clip(approach_step(p) / 20.0, 0.62 if p.short else 0.9, 2.3)) + 0.12


def between(p, a, b, step=None, thick=1.4) -> list | None:
    """Piers between two supports: evenly, moved aside where one would stand on a road or in the ships' way; None when a gap grows too wide."""
    step = step or approach_step(p)
    n = max(1, int(math.ceil((b - a) / step - 0.05)))
    if b - a < 3.0:
        return []
    out, last = [], a
    for i in range(1, n):
        x = a + (b - a) * i / n
        for f, t in p.blocked():
            if f - thick < x < t + thick:
                lo, hi = f - thick, t + thick
                x = lo if x - lo < hi - x and lo > last + 4.0 else hi
        if x < last + 4.0 or x > b - 3.0:
            continue
        out.append(float(x))
        last = x
    at = [a, *out, b]
    return out if max(np.diff(at)) <= 1.9 * step + 2.0 else None


def repeat(p, most=40) -> list:
    """The great opening once more to both sides as long as there is wide water under it: where its piers stand."""
    at = [p.a, p.b]
    wet = [(o.a, o.b) for o in p.over if o.kind == "water"]
    if p.edits.get("repeat") is False:
        return at
    for sg in (-1.0, 1.0):
        for _ in range(most):
            x = (at[0] if sg < 0 else at[-1]) + sg * p.span
            if not (0.45 * p.span < x < p.L - 0.45 * p.span and any(a < x < b for a, b in wet)) or any(f < x < t for f, t in p.blocked()):
                break
            at = [x, *at] if sg < 0 else [*at, x]
    return at


def sides(p, *at) -> str:
    """Puts the approaches' piers from both ends up to the great part (from ``at[0]`` to ``at[1]``)."""
    a, b = at
    l, r = between(p, 0.0, a), between(p, b, p.L)
    if l is None or r is None:
        return "There is no room for a pier beside what lies below it."
    p.piers = l + r
    return ""


def plain(p: Plan) -> dict:
    """The plan as plain data (for the place's own list and for tests)."""
    return dict(name=p.name, kind=p.kind, why=p.why, reason=p.reason, span=round(p.span, 3), numbers={k: round(v, 4) if isinstance(v, float) else v for k, v in p.v.items()},
                says=dict(p.says), guesses=list(p.guesses), offers=dict(p.offers), length=round(p.L, 3), hump=round(p.hump, 4), opening=(round(p.a, 3), round(p.b, 3)),
                supports=[round(float(x), 3) for x in p.supports], piers=[round(float(x), 3) for x in p.piers], ends=p.ends(), note=NO_PROOF)
