"""A whole wind turbine transport as one choice (task 0884n; no Blender): the truck, what carries the part, the part, the boards and flags on
it, the escort cars before and behind – and a convoy with a day's parts for one turbine.

    for q in transport("blade"): ...            # [Placed]: spec, x, y, name, role; x = its own 0 (the front axle), the first one's nose at x = 0
    for q in day(Turbine(blade=74.0)): ...

Every vehicle stays an ordinary one with its own text: any choice can be changed afterwards (``put_in_line`` closes the gaps again).
A truck that cannot carry the king pin's tonnes becomes a heavier one by itself.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import spec as SP

DEEP_BED = 12.8                         # metres of tower that go on the deep bed; longer ones between two adapters
ESCORT_GAP, TRUCK_GAP = 25.0, 40.0      # metres between two vehicles of a convoy as it waits or drives slowly (own choice: on the road it is more)


@dataclass(frozen=True)
class Job:
    label: str
    start: str                          # the trailer's start
    load: tuple = ()                    # its choices
    ahead: int = 1                      # escort cars before it
    behind: int = 1
    lines: tuple = ()                   # how many lines of axles are tried when the usual number does not go


JOBS = {
    "blade": Job("Blade on a flat bed that pulls out", "semi_wind_flat"),
    "blade_dollies": Job("Blade between two dollies", "semi_wind_dollies", ahead=2),
    "blade_lifter": Job("Blade on the lifter", "semi_wind_lifter", ahead=2, behind=2, lines=(9, 8, 7, 11, 12, 13, 14, 16, 18)),
    "tower": Job("Piece of a tower between adapters", "semi_wind_tower", lines=(8, 10, 12, 14)),
    "tower_foot": Job("Foot of a tower in a deep bed", "semi_wind_base", ahead=2),
    "nacelle": Job("Machine house", "semi_wind_nacelle", ahead=2),
    "hub": Job("Hub", "semi_wind_hub"),
    "generator": Job("Generator", "semi_wind_hub", (("load", "generator"),), ahead=0),
    "transformer": Job("Transformer", "semi_wind_hub", (("load", "transformer"),), ahead=0),
    "foundation_ring": Job("Foundation ring", "semi_wind_hub", (("load", "foundation_ring"),)),
    "counterweights": Job("Counterweights of the crane", "semi_wind_hub", (("load", "counterweights"),), ahead=0, behind=0),
    "boom_part": Job("Piece of the crane's boom", "semi_wind_nacelle", (("load", "boom_part"), ("axles", 8)), ahead=0, behind=0),
}


@dataclass(frozen=True)
class Placed:
    spec: dict
    x: float
    name: str
    role: str                           # "escort" | "truck" | "trailer"
    y: float = 0.0


@dataclass(frozen=True)
class Turbine:
    """One turbine, in numbers: its blade, and its tower from the ground up as (length, diameter below, diameter above)."""
    blade: float = 62.0
    tower: tuple = ((12.6, 4.3, 4.3), (24.0, 4.3, 3.9), (28.0, 3.9, 3.4), (30.0, 3.4, 3.0))
    crane: int = 2                      # trucks with the crane's counterweights; one more with a piece of its boom

    def jobs(self) -> list:
        """What comes on one day, in the order it is needed: [(job, choices)]."""
        out = [("counterweights", {})] * max(0, int(self.crane)) + ([("boom_part", {})] if self.crane >= 1 else [])
        for i, (long, low, high) in enumerate(self.tower):
            deep = long <= DEEP_BED and i == 0
            out.append(("tower_foot" if deep else "tower", {"load_length": long, "load_low": low, "load_high": high}))
        out += [("nacelle", {}), ("hub", {})]
        kind = "blade" if self.blade <= 70 else "blade_dollies"
        return [*out, *[(kind, {"load_length": self.blade})] * 3]


def _job(job) -> Job:
    if job not in JOBS:
        raise ValueError(f"There is no transport '{job}': it can be {', '.join(JOBS)}")
    return JOBS[job]


def escort(seed: int = 0) -> dict:
    return SP.change(SP.new("van", design="van_draft", seed=seed), extra="beacons", paint={"scheme": "one", "c1": "RAL 9010"})


def truck_for(trailer: dict, colour: str = "", seed: int = 0) -> tuple:
    """(the truck with this trailer behind it, what had to change in words)."""
    t = SP.new("truck", design="truck_long_round", seed=seed)
    t = SP.change(t, axles="6x4", permit="yes", roof=["beacons"], front=["boards_front"], behind=[])
    if colour:
        t = SP.change(t, paint={"scheme": "one", "c1": colour})
    # Prefer the truck library's lifting pusher ahead of the driven tandem
    # when the load on the fifth wheel rules out the three-axle tractor.
    from .trailer_space import pin_limit
    reason = pin_limit(SP.design_of(t).frame.layout(t), SP.design_of(trailer).frame.layout(trailer))
    if reason:
        try:
            heavy = SP.change(t, axles="8x4_pusher")
            got, said = SP.change_said(heavy, trailer=trailer)
            if got.get("axles") == "8x4_pusher" and got.get("trailer") == trailer:
                return got, [reason, *said]
        except ValueError:
            pass
    return SP.change_said(t, trailer=trailer)


def combination(job: str, seed: int = 0, colour: str = "", **choices) -> tuple:
    """(truck and trailer as one text, what had to change). ``choices`` are the trailer's: ``load_length=74``, ``front="wind_on_truck"``. A ``ValueError`` says why
    it does not go."""
    j = _job(job)
    d = SP.design(j.start)
    colour, why = colour or d.colour, None
    for n in (0, *(j.lines if "axles" not in choices else ())):
        try:
            return _built(d, {**dict(j.load), **choices, **({"axles": n} if n else {})}, seed, colour)
        except ValueError as e:
            why = e                                                   # (with the most lines there are)
    raise why


def _built(d, want, seed, colour) -> tuple:
    t = SP.new(d.kind, design=d.id, seed=seed)
    said, wanted = [], want.get("load", t.get("load"))
    if want:
        t, said = SP.change_said(t, **want)
    if t.get("load") != wanted:                # (what it is for must not be left at home to make it go)
        raise ValueError(next((q for q in said if q.startswith("Load:")), "Its load does not go on it"))
    t = SP.change(t, legs="up", paint={"scheme": "one", "c1": colour})
    sp, more = truck_for(t, colour, seed)
    return sp, [*said, *more]


def _long(sp) -> tuple:
    """(foremost, rearmost point) of a vehicle with all behind it, from its own 0."""
    row = [(SP.design_of(q).size(q), x) for q, x in SP.train(sp)]
    return max(x + s.front for s, x in row), min(x + s.rear for s, x in row)


def put_in_line(row, x: float = 0.0, y: float = 0.0) -> list:
    """[(spec, name, role, gap before it)] one behind the other, the first one's nose at ``x``: [``Placed``]; what hangs behind a truck is a vehicle of its own."""
    out, nose = [], x
    for i, (sp, name, role, gap) in enumerate(row):
        f, r = _long(sp)
        nose -= gap if i else 0.0
        for k, (q, at) in enumerate(SP.train(sp)):
            alone = {a: b for a, b in q.items() if a != "trailer"}
            out.append(Placed(alone, round(nose - f + at, 4), name if not k else f"{name}: trailer", role if not k else "trailer", y))
        nose += r - f
    return out


def _row(job, seed, colour, escorts, choices) -> list:
    j = _job(job)
    ahead, behind = escorts if escorts is not None else (j.ahead, j.behind)
    sp, _said = combination(job, seed, colour, **choices)
    return [*((escort(seed + 100 + k), "Escort car ahead", "escort", ESCORT_GAP) for k in range(ahead)), (sp, j.label, "truck", ESCORT_GAP if ahead else TRUCK_GAP),
            *((escort(seed + 200 + k), "Escort car behind", "escort", ESCORT_GAP) for k in range(behind))]


def transport(job: str, seed: int = 0, colour: str = "", escorts=None, **choices) -> list:
    """One transport: the escort cars ahead, truck and trailer, the escort cars behind. ``escorts`` = (ahead, behind), None = as is usual for it."""
    return put_in_line(_row(job, seed, colour, escorts, choices))


def day(turbine: Turbine = Turbine(), seed: int = 0, colour: str = "") -> list:
    """All that comes for one turbine on one day, one behind the other."""
    out = []
    for i, (job, choices) in enumerate(turbine.jobs()):
        row = _row(job, seed + i, colour, None, choices)
        out += [(*row[0][:3], TRUCK_GAP), *row[1:]]
    return put_in_line(out)


def words(row) -> str:
    """"14 trucks and 21 escort cars, 1,480 m long"."""
    if not row:
        return "Nothing"
    n, e = sum(q.role == "truck" for q in row), sum(q.role == "escort" for q in row)
    front = max(q.x + SP.design_of(q.spec).size(q.spec).front for q in row)
    rear = min(q.x + SP.design_of(q.spec).size(q.spec).rear for q in row)
    from ..words import plural
    return f"{plural(n, 'truck')} and {plural(e, 'escort car')}, {front - rear:,.0f} m long" if e else f"{plural(n, 'truck')}, {front - rear:,.0f} m long"
