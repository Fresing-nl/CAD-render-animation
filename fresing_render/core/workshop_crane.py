"""The overhead crane the whole app shares (task 0617, Surroundings C1; study 0571 section 2.7) – its shape and its
rig from a few choices, plain Python + NumPy, no Blender.

``Crane`` = the choices (span, runway length, rail height, capacity, one or two girders, the hook's lowest point, …).
``sizes`` works out every size from them – section depths that fit the span and the capacity, wheels, rails, rope,
sheaves, drum and hook that fit the capacity –, ``parts`` gives the meshes grouped by what moves them (runway, bridge,
trolley, hook block, rope, pendant), ``rig`` the three stacked SLIDE joints with their limits (bridge along the runway,
trolley across, hoist down) and ``LOOKS`` the app's own materials each part takes. ``blender/workshop_crane.py`` makes
the objects, the joints and the rope's driver from these; the Workshop maker (0623), the ready-made workshop (0570) and
later Lifting L8 (WLL, charts, checks) call the same two modules.

**Frame** (metres): the origin lies on the floor under the start of the runway, halfway between the two rails; x runs
along the runway, y across (the rails at y = ±span / 2), z up. **The rig's zero** – every joint at 0 – is a parked
crane: the bridge at the start of the runway with its buffers a hand from the end stops, the trolley in the middle of
the span, the hook at its highest. The bridge's value is the way it travelled from there, the trolley's its place left
or right of the middle, the hoist's the way the hook came down.

**Sizes are rules of thumb for pictures and motion, not a design**: a box girder about span / 20 deep (deeper with the
capacity), end carriages about span / 6 long, wheels picked by an estimated wheel load from the usual series
(125 … 800 mm), a rope of about 0.085 x sqrt(line pull in N) mm on 2, 4 or 8 falls, sheaves of about 21 and a drum of
20 rope diameters (more on big cranes), a single hook whose seat grows with the square root of the capacity (63 mm
at 5 t, 200 mm at 50 t). The capacity only sets sizes and the plate's text – working load limits, charts and checks are the Lifting
lane's (L8). Nothing is copied from a real make; the plate shows the entered tonnes and no name.

**Triangle budget**: the crane itself (bridge, trolley, hook block, rope, pendant) is 15,000–40,000 triangles
(``BUDGET``) – round parts with 24–32 sides, chamfered main members, bolts as six-sided heads – and its runway at most
400 a metre (``BUDGET_RUNWAY``: rail clips every 0.75 m, its own columns). The study's prototype had 1,288, too few to
stand a close-up; this stays far below one imported machine, so a hall can hold several. A crane on a runway another
crane already drew passes ``runway=False``.

**Jib and gantry cranes** (task 0626a, ``core/workshop_crane_kinds.py``): ``Crane.kind`` is "BRIDGE" for the overhead
crane of this file, else "JIB_PILLAR", "JIB_WALL", "GANTRY" or "SEMI_GANTRY". The functions here – ``fitted``,
``problems``, ``sizes``, ``envelope``, ``rig``, ``hook_point``, ``parts``, ``remote_place`` – answer for every kind; those
kinds take their hoist, trolley, hook block, rope, carriages and girders from here.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field, fields

import numpy as np

# ----------------------------------------------------------------------------------------------------------------------
# the choices
# ----------------------------------------------------------------------------------------------------------------------

#: the overhead crane (this file) and the jib and gantry cranes (``core/workshop_crane_kinds.py``, task 0626a)
KINDS = ("BRIDGE", "JIB_PILLAR", "JIB_WALL", "GANTRY", "SEMI_GANTRY", "LIGHT", "MONORAIL", "GANTRY_CASTORS")
SPAN = (5.0, 35.0)                      # m, rail centre to rail centre
CAPACITY = (1.0, 50.0)                  # t
RAIL_Z = (2.5, 30.0)                    # m, top of the runway rail above the floor
LENGTH = 500.0                          # m, the longest runway that is made
SUPPORTS = ("HALL", "COLUMNS", "BRACKETS")   # the hall carries it / columns of its own / brackets (task 0623a)
CONTROLS = ("PENDANT", "RADIO")
WALKWAYS = ("AUTO", "YES", "NO")
DATA_VERSION = 1
BUDGET = 40_000                         # triangles of the crane itself, without its runway (a test holds it to this)
BUDGET_RUNWAY = 400                     # triangles of the runway, per metre of its length


@dataclass
class Crane:
    """The choices of one overhead crane – all a project stores of it (``to_data``)."""
    span: float = 15.0                  # m, rail centre to rail centre (5 … 35)
    length: float = 24.0                # m, the runway's length
    rail_z: float = 6.5                 # m, top of the runway rail above the floor
    capacity_t: float = 10.0            # t (1 … 50): sets the sizes and the plate's text
    girders: int = 2                    # 1 = single girder with a hoist under it, 2 = double girder with a crab on top
    hook_low: float = 0.8               # m, the hook's lowest height above the floor
    kind: str = "BRIDGE"
    supports: str = "HALL"              # "COLUMNS": the runway stands on columns of its own (a free-standing crane)
    bay: float = 6.0                    # m, the columns' spacing with supports "COLUMNS"
    control: str = "PENDANT"            # a pendant hanging from the bridge, or radio: a receiver on it + a remote
    pendant_at: float = 0.85            # the pendant's place along the bridge: 0 = middle, 1 = at the +y end carriage
    walkway: str = "AUTO"               # a walkway + handrail along one girder: by itself on the bigger double girders
    colour: str = "RAL 1003"            # the bridge's paint (signal yellow): girders, end carriages, handrail
    runway: bool = True                 # False: a second crane on a runway another crane's model already has
    name: str = "Overhead crane"
    colour_trolley: str = ""            # the trolley's paint; "" = as the bridge
    colour_hook: str = ""               # the hook block's paint; "" = as the bridge
    colour_runway: str = ""             # the runway beams' and columns' paint; "" = grey (RAL 7001)
    remote: bool = True                 # control "RADIO": the hand-held remote stands in the scene, on its stand
    # task 0623a: a crane on a workshop's runway (core/workshop_runway.py works these out)
    brackets: tuple = ()                # x along the runway where a bracket carries each beam (supports "BRACKETS")
    bracket_out: float = 0.0            # m from a rail's centre out to the face the bracket is fixed to
    bracket_on: str = "columns"         # "columns" / "walls": what the brackets are fixed to (only their look)
    keep_free: float = 0.0              # m at the runway's far end the bridge leaves free (another crane parks there)
    # task 0626a: the jib and gantry cranes (core/workshop_crane_kinds.py; saved for those kinds only – ``to_data``)
    height: float = 3.5                 # m, the underside of a jib's arm / of a gantry's girder above the floor
    reach: float = 4.0                  # m, a jib's hook at its furthest from the axis its arm turns about
    slew_from: float = -180.0           # degrees, how far a jib's arm turns either way from where it is parked
    slew_to: float = 180.0              # (from ≤ 0 ≤ to; a wall jib at most -90 … 90)
    cant_low: float = 0.0               # m, how far a gantry's hook goes past its −y / its +y legs (0 = it stays
    cant_high: float = 0.0              # between them)
    travel: str = "RAILS"               # a gantry on floor rails, or on rubber tyres ("TYRES")
    # task 0831a: the small cranes (core/workshop_crane_light.py) and the jibs' chain hoist
    hoist: str = "ROPE"                 # "CHAIN" / "HAND": a chain hoist, electric or by hand (small cranes; jibs to 1 t)
    hang: float = 0.25                  # m, the rods a light crane's / a single track's track hangs on (supports "HALL")
    aside: float = 1.0                  # m, how far a gantry on castors rolls to either side

    def to_data(self) -> dict:
        """The choices as plain data (JSON): what a project or a preset keeps."""
        d = asdict(self)
        d["brackets"] = list(d["brackets"])                      # (JSON has lists)
        if self.kind == "BRIDGE":                                # an overhead crane's data stays as it always was
            for k in KIND_FIELDS:
                del d[k]
        if self.kind not in KINDS[5:]:                           # (the same for the jibs and gantries of 0626a)
            for k in LIGHT_FIELDS:
                if k != "hoist" or self.hoist == "ROPE":
                    del d[k]
        d["version"] = DATA_VERSION
        return d

    @classmethod
    def from_data(cls, data: dict) -> "Crane":
        """A crane from ``to_data``'s dict; keys it does not know (a newer app's) are left out, missing ones take
        their start value, every value is brought into its range (``fitted``)."""
        known = {f.name: f for f in fields(cls)}
        kw = {}
        for k, v in (data if isinstance(data, dict) else {}).items():
            f = known.get(k)
            if f is None:
                continue
            if isinstance(f.default, tuple):                     # (a list of numbers: the brackets)
                if isinstance(v, (list, tuple)):
                    kw[k] = tuple(n for n in (_num(x, None) for x in v) if n is not None)
            elif isinstance(f.default, bool):                    # ("false" typed as a text is no yes)
                kw[k] = v.strip().lower() not in ("", "0", "false", "no", "off") if isinstance(v, str) else bool(v)
            elif isinstance(f.default, str):
                if isinstance(v, str):
                    kw[k] = v
            else:                                                # a number: a finite one, else the start value
                n = _num(v, None)
                if n is not None:
                    kw[k] = int(round(n)) if isinstance(f.default, int) else n
        return fitted(cls(**kw))


#: the choices only a jib or a gantry crane has
KIND_FIELDS = ("height", "reach", "slew_from", "slew_to", "cant_low", "cant_high", "travel")
#: the choices of the small cranes (task 0831a); ``hoist`` a jib's too
LIGHT_FIELDS = ("hoist", "hang", "aside")


def _kinds(c):
    """The module of this crane's kind: the jib and gantry cranes, or the small ones (they import this one: asked for
    when they are needed)."""
    from . import workshop_crane_kinds, workshop_crane_light
    return workshop_crane_light if c.kind in workshop_crane_light.KINDS else workshop_crane_kinds


def _num(v, default):
    """``v`` as a finite number, else ``default`` (NaN, infinity, a text, a list … from a file typed by hand)."""
    if isinstance(v, bool) or not isinstance(v, (int, float, str, np.integer, np.floating)):
        return default
    try:
        v = float(v)                                             # (a number typed as text counts)
    except ValueError:
        return default
    return v if math.isfinite(v) else default


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


def problems(c: Crane) -> list[str]:
    """Plain sentences for choices outside what the module makes; [] = fine. ``fitted`` brings them in range."""
    if c.kind in KINDS[1:]:
        return _kinds(c).problems(c)
    out = []
    if c.kind not in KINDS:
        out.append(f"There is no crane of the kind '{c.kind}'.")
    if not SPAN[0] <= c.span <= SPAN[1]:
        out.append(f"The span is {SPAN[0]:g} to {SPAN[1]:g} m (not {c.span:g} m).")
    if not CAPACITY[0] <= c.capacity_t <= CAPACITY[1]:
        out.append(f"The capacity is {CAPACITY[0]:g} to {CAPACITY[1]:g} t (not {c.capacity_t:g} t).")
    if c.girders not in (1, 2):
        out.append("A crane has one or two girders.")
    elif c.girders == 1 and c.walkway == "YES":
        out.append("A walkway is made on a double-girder crane only.")
    if not RAIL_Z[0] <= c.rail_z <= RAIL_Z[1]:
        out.append(f"The rail is {RAIL_Z[0]:g} to {RAIL_Z[1]:g} m above the floor (not {c.rail_z:g} m).")
    if c.kind in KINDS and c.girders in (1, 2) and not out:
        s = sizes(c)
        if not c.length >= s.min_length:
            out.append(f"The runway is too short for this crane: at least {s.min_length:.1f} m (not {c.length:g} m).")
        elif c.length > LENGTH:
            out.append(f"The runway is too long: at most {LENGTH:g} m (not {c.length:g} m).")
        if s.hook_high - 0.3 < s.hook_under:
            out.append(f"The rail is too low for this crane: at least {c.rail_z + s.hook_under + 0.3 - s.hook_high:.2f}"
                       f" m above the floor (not {c.rail_z:g} m).")
        elif c.hook_low > s.hook_high - 0.3:
            out.append(f"The hook cannot stop that high: its highest point is {s.hook_high:.2f} m above the floor.")
        elif c.hook_low < s.hook_under:
            out.append(f"The hook cannot go that low: its seat stays {s.hook_under:.2f} m above the floor (the hook's "
                       "own body is under it).")
    return out


def fitted(c: Crane) -> Crane:
    """The same crane with every choice inside its range (a preset typed by hand, a slider dragged too far)."""
    if c.kind in KINDS[1:]:
        return _kinds(c).fitted(c)
    out = _cleaned(c)
    s = sizes(out)
    short = s.hook_under + 0.3 - s.hook_high                     # a big crane on a low rail: the hook needs room
    if short > 0.0:
        out.rail_z = math.ceil((out.rail_z + short) * 100.0 - 1e-6) / 100.0
        s = sizes(out)
    out.length = _clamp(out.length, s.min_length, LENGTH)
    out.hook_low = _clamp(out.hook_low, s.hook_under, s.hook_high - 0.3)
    return out


def _cleaned(c: Crane) -> Crane:
    """Every choice as a value of its own kind inside its own range (what depends on the crane's sizes: ``fitted``)."""
    d = asdict(c)
    z = Crane()                                                  # (a value that is no finite number: its start value)
    d["kind"] = c.kind if c.kind in KINDS else "BRIDGE"
    d["span"] = _clamp(_num(c.span, z.span), *SPAN)
    d["capacity_t"] = _clamp(_num(c.capacity_t, z.capacity_t), *CAPACITY)
    d["girders"] = 1 if _num(c.girders, z.girders) < 1.5 else 2
    d["rail_z"] = _clamp(_num(c.rail_z, z.rail_z), *RAIL_Z)
    d["supports"] = c.supports if c.supports in SUPPORTS else "HALL"
    d["control"] = c.control if c.control in CONTROLS else "PENDANT"
    d["walkway"] = c.walkway if c.walkway in WALKWAYS and not (c.walkway == "YES" and d["girders"] == 1) else "AUTO"
    d["bay"] = _clamp(_num(c.bay, z.bay), 3.0, 12.0)
    d["pendant_at"] = _clamp(_num(c.pendant_at, z.pendant_at), -1.0, 1.0)
    d["colour"] = c.colour if isinstance(c.colour, str) and c.colour else z.colour
    for k in ("colour_trolley", "colour_hook", "colour_runway"):  # ("" = the section follows its start colour)
        v = getattr(c, k)
        d[k] = v.strip() if isinstance(v, str) else ""
    d["remote"] = bool(c.remote)
    d["name"] = c.name if isinstance(c.name, str) and c.name else z.name
    d["runway"] = bool(c.runway)
    d["brackets"] = tuple(float(x) for x in (c.brackets or ()) if _num(x, None) is not None)
    d["bracket_out"] = _clamp(_num(c.bracket_out, 0.0), 0.0, 3.0)
    d["bracket_on"] = c.bracket_on if c.bracket_on in ("columns", "walls") else "columns"
    d["keep_free"] = max(0.0, _num(c.keep_free, 0.0))
    d["length"] = _num(c.length, z.length)
    d["hook_low"] = _num(c.hook_low, z.hook_low)
    if d["kind"] == "BRIDGE":                                    # (the other kinds' choices: their own ``fitted``)
        d.update({k: getattr(z, k) for k in KIND_FIELDS + LIGHT_FIELDS})
    return Crane(**d)


def from_runway(rails_y, x0: float, x1: float, rail_z: float, **kw) -> Crane:
    """A crane on a runway the user drew (0623): the span follows the rails, the length the runway. The model's
    origin then goes to (x0, the middle of the rails, the floor)."""
    return fitted(Crane(span=abs(rails_y[1] - rails_y[0]), length=abs(x1 - x0), rail_z=rail_z, **kw))


def capacity_text(t: float) -> str:
    """The plate's text: "10 t", "3.2 t", "12.5 t" – never more than the crane's capacity (task 0834b: 4.996 t is
    "4.99 t", not "5 t"). The 10 g let a 3.2 that Blender stored in 32 bits stay 3.2."""
    t = math.floor(float(t) * 100.0 + 1e-3) / 100.0
    return f"{t:.2f}".rstrip("0").rstrip(".") + " t"


# ----------------------------------------------------------------------------------------------------------------------
# sizes from the choices
# ----------------------------------------------------------------------------------------------------------------------

_WHEELS = ((1.6, 0.125), (2.5, 0.16), (4.0, 0.2), (6.3, 0.25), (10.0, 0.315), (16.0, 0.4), (25.0, 0.5), (36.0, 0.63),
           (50.0, 0.71), (1e9, 0.8))                   # (wheel load up to, t; wheel diameter, m)
_ROPES = (5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 20, 22, 24, 26, 28, 32)       # mm
_RAILS = ((0.2, (0.05, 0.03, 0.0)), (0.25, (0.045, 0.055, 0.125)), (0.315, (0.055, 0.065, 0.15)),
          (0.4, (0.065, 0.075, 0.175)), (0.5, (0.075, 0.085, 0.2)), (9.9, (0.1, 0.095, 0.2)))
#: (wheel up to, (head width, height, foot width)): a flat bar for the small wheels, then the usual crane-rail shapes
_BEAMS = ((4.0, (0.29, 0.3, 0.0085, 0.014)), (8.0, (0.39, 0.3, 0.011, 0.019)), (14.0, (0.49, 0.3, 0.012, 0.023)),
          (22.0, (0.59, 0.3, 0.013, 0.025)), (32.0, (0.69, 0.3, 0.0145, 0.027)), (1e9, (0.89, 0.3, 0.016, 0.03)))
#: (wheel load up to, (depth, flange width, web, flange)): the runway beam, a wide-flange rolled section


def _pick(table, v):
    for lim, val in table:
        if v <= lim:
            return val
    return table[-1][1]


@dataclass
class Sizes:
    """Every size of a crane, worked out once from its choices (``sizes``). Metres, tonnes; z above the floor.
    The hoist's gear is laid out in its own frame: **u** along the drum's and the block's shafts, **v** across them,
    the hook under u = v = 0 (double girder: u = x, v = y; single girder: u = y, v = −x)."""
    # rope, sheaves, drum, hook
    falls: int = 4
    rope_d: float = 0.012
    sheave_d: float = 0.25              # pitch diameter of the block's and the upper sheaves
    drum_d: float = 0.23                # pitch diameter of the rope drum
    drum_len: float = 0.9
    sheave_w: float = 0.03              # a sheave's width
    u_in: float = 0.0                   # the block's sheaves along its shaft: ±u_in, and ±u_out with 8 falls
    u_out: float = 0.0
    u_mid: float = 0.0                  # the upper sheaves (8 falls): between the block's two sheaves of a side,
    up_d: float = 0.0                   # their pitch diameter and their turn about the plumb line (degrees) – turned
    up_turn: float = 0.0                # so that the two falls they join both hang plumb
    drum_up: float = 0.0                # the drum's axis above the plane the falls hang from (8 falls: clears the
    eq_up: float = 0.0                  # upper sheaves), and the equaliser sheave's
    r_flange: float = 0.15              # the drum's flanges
    wound: int = 20                     # sides of the rope wound on the drum
    gear_top: float = 0.3               # how far the hoist's gear reaches above the plane the falls hang from
    motor_r: float = 0.15               # the hoist motor
    motor_l: float = 0.5
    gearbox_t: float = 0.25
    hook_a: float = 0.09                # the hook's seat diameter
    cheek_t: float = 0.012              # the block's cheek plates
    block_w: float = 0.3                # the block's width along its shaft
    block_r: float = 0.2                # the cheek plates' radius round the sheaves
    cross_drop: float = 0.3             # sheave axis -> crosshead axis
    cross_r: float = 0.04               # the crosshead's radius
    seat_drop: float = 0.5              # sheave axis -> the seat circle's centre
    block_gap: float = 0.5              # the falls' plane -> the block's sheave axis with the hook at its highest
    block_drop: float = 0.5             # the block's sheave axis -> the hook's seat (where a sling lies)
    hook_under: float = 0.1             # the hook's own body under its seat: the seat's lowest height above the floor
    # travel: wheels, rail, runway beam, end carriages
    wheel_load_t: float = 8.0           # estimated, only to pick the wheels, the rail and the runway beam
    wheel_d: float = 0.315
    rail: tuple = (0.055, 0.065, 0.15)
    beam: tuple = (0.39, 0.3, 0.011, 0.019)
    ec_h: float = 0.45                  # end carriage: section height, width, length; wheelbase
    ec_w: float = 0.25
    ec_len: float = 4.0
    wheelbase: float = 3.3
    buffer_d: float = 0.14
    z_wheel: float = 0.0                # the travel wheels' axis
    z_cb: float = 0.0                   # end carriage bottom / top
    z_ct: float = 0.0
    # girders
    girder: str = "BOX"                 # "BOX" (welded box girder) or "ROLLED" (a rolled I-beam: small single girders)
    girder_h: float = 1.0
    girder_b: float = 0.45              # web to web, outside (box) or the flange width (rolled)
    girder_bf: float = 0.5              # the top flange's width
    girder_bl: float = 0.5              # the bottom flange's (wider under a single box girder: the hoist runs on it)
    girder_tf: float = 0.02
    girder_tw: float = 0.008
    girder_len: float = 15.5
    end_h: float = 0.5                  # the girder's depth over the end carriage
    taper: float = 0.6                  # the length over which it grows to its full depth
    y_seat: float = 0.0                 # |y| where the full depth ends (the inner end of the taper)
    z_gt: float = 0.0                   # girder top / bottom (at mid span)
    z_gb: float = 0.0
    gauge: float = 1.4                  # girder centre to girder centre (double) – the crab's rail gauge
    # trolley
    t_wheel_d: float = 0.2              # its wheels, rail, wheelbase and its length along the bridge
    t_rail: tuple = (0.05, 0.03)
    t_wheelbase: float = 1.3
    t_len: float = 1.6
    t_beam_w: float = 0.2               # the crab's side beams
    z_trail: float = 0.0                # top of the trolley's rail (double) / top of the bottom flange (single)
    z_frame: float = 0.0                # top of the crab's frame (double) / of the hoist's frame (single)
    z_rope: float = 0.0                 # the plane the falls hang from
    hook_high: float = 5.0              # the hook's seat at its highest, above the floor
    # the rig
    park: float = 2.4                   # x of the bridge's middle at the rig's zero
    min_length: float = 6.0             # the shortest runway this bridge fits on
    stop_x: float = 0.25                # the end stops' face, from the runway's ends
    walkway: bool = False
    walk_z: float = 0.0                 # the walkway's deck (its top), and its outer edge from the bridge's middle
    walk_out: float = 0.0
    crab_out: float = 0.0               # how far the crab reaches out on the +x side (its hoist gearbox), from the middle
    limits: dict = field(default_factory=dict)       # {"bridge": (lo, hi), "trolley": (lo, hi), "hoist": (lo, hi)}


def sizes(c: Crane) -> Sizes:
    """Every size of the crane ``c`` (see the module's text for the rules of thumb)."""
    if c.kind in KINDS[1:]:
        return _kinds(c).sizes(c)
    s = Sizes()
    q, span, single = float(c.capacity_t), float(c.span), c.girders == 1
    lg = math.log10(max(q, 1.0))
    # ---- rope, sheaves, drum
    s.falls = 2 if q <= 3.2 else 4 if q <= 20.0 else 8
    pull = q * 1000.0 * 9.81 / (s.falls * 0.97)
    want = 0.085 * math.sqrt(pull)
    d = s.rope_d = next((m for m in _ROPES if m >= want - 0.25), _ROPES[-1]) / 1000.0
    s.sheave_d = round(21.0 * d, 3)
    s.drum_d = round(max((20.0 + 0.25 * q) * d, 0.16), 3)
    rs, rd = s.sheave_d / 2.0, s.drum_d / 2.0
    ws = s.sheave_w = max(0.03, 2.6 * d)
    s.r_flange = rd + 2.5 * d
    if s.falls == 2:
        s.gear_top = max(s.r_flange, 0.24)
    elif s.falls == 4:
        s.u_in = 7.0 * d
        s.gear_top = max(s.r_flange, s.u_in + 2.0 * d)
    else:
        s.u_in = 7.0 * d
        s.u_out = s.u_in + ws + 0.012
        s.u_mid = (s.u_in + s.u_out) / 2.0
        s.up_d = math.hypot(s.sheave_d, s.u_out - s.u_in)
        s.up_turn = math.degrees(math.atan2(s.u_out - s.u_in, s.sheave_d))
        s.drum_up = math.sqrt(2.0 * (rs + rd) * (3.5 * d + 0.03) + (3.5 * d + 0.03) ** 2)
        s.eq_up = s.u_in + 3.0 * d
        s.gear_top = max(s.drum_up + s.r_flange, s.eq_up + s.u_in + 2.0 * d, s.up_d / 2.0 + 0.12)
    s.motor_r = round(0.06 + 0.02 * math.sqrt(q), 3)
    s.motor_l = round(3.2 * s.motor_r, 3)
    s.gearbox_t = round(0.14 + 0.02 * math.sqrt(q), 3)
    # ---- the hook block
    a1 = s.hook_a = max(0.036, 0.063 * math.sqrt(q / 5.0))
    s.cheek_t = max(0.008, 0.6 * d + 0.004)
    outer = max(s.u_out, s.u_in)
    s.block_w = 2.0 * (outer + ws / 2.0 + 0.008 + s.cheek_t)
    s.block_r = rs + 3.0 * d + 0.012
    s.cross_r = max(0.02, 0.36 * a1)
    s.cross_drop = s.block_r + 0.012 + s.cross_r
    s.seat_drop = s.cross_drop + s.cross_r + 0.3 * a1 + 1.3 * a1
    s.block_drop = s.seat_drop + a1 / 2.0
    s.hook_under = math.ceil(0.9 * a1 * 100.0 - 1e-9) / 100.0     # (the hook's bowl is 0.9 a1 deep at its bottom)
    s.block_gap = max(2.0 * rs + 0.15, s.block_r + rs + 2.0 * d + 0.06)
    # ---- estimated masses -> wheel load -> wheels, rail, runway beam
    crab = 0.09 * q ** 0.9 + 0.1 if single else 0.3 * q ** 0.95
    bridge = (0.032 if single else 0.0615) * span ** 1.5 * q ** 0.3
    s.wheel_load_t = (q + crab) * (1.0 - 1.0 / span) / 2.0 + bridge / 4.0
    dw = s.wheel_d = _pick(_WHEELS, s.wheel_load_t)
    s.rail = _pick(_RAILS, dw)
    s.beam = _pick(_BEAMS, s.wheel_load_t)
    # ---- end carriages
    s.ec_h = round(1.2 * dw + 0.06, 3)
    s.ec_w = round(max(0.16, 0.55 * dw + 0.08), 3)
    s.buffer_d = _clamp(0.45 * dw, 0.08, 0.25)
    s.z_wheel = c.rail_z + dw / 2.0
    s.z_cb = c.rail_z + max(0.04, 0.2 * dw)
    s.z_ct = s.z_cb + s.ec_h
    # ---- girders
    if single:
        h = span / 22.0 * (0.75 + 0.3 * lg)
        if h <= 0.9:
            s.girder = "ROLLED"
            h = max(0.24, round(h, 2))
            if q > 17.0:                                         # the trolley's side plates end under the conductor
                h = max(h, 0.25)                                 # line's arms (only a gantry is that short)
            s.girder_h, s.girder_b = h, round(_clamp(0.75 * h, 0.2, 0.3), 3)
            s.girder_bf = s.girder_bl = s.girder_b
            s.girder_tf, s.girder_tw = round(0.012 + 0.014 * h, 4), round(0.007 + 0.007 * h, 4)
        else:
            s.girder = "BOX"
            h = max(0.6, round(span / 18.0 * (0.8 + 0.25 * lg), 2))
            s.girder_h, s.girder_b = h, round(max(0.3, 0.4 * h, span / 45.0), 2)
            s.girder_bf, s.girder_bl = s.girder_b + 0.05, s.girder_b + 0.16
            s.girder_tf, s.girder_tw = round(0.016 + 0.01 * h, 4), 0.008
    else:
        s.girder = "BOX"
        h = max(0.35, round(span / 20.0 * (0.8 + 0.25 * lg), 2))
        s.girder_h, s.girder_b = h, round(max(0.22, 0.42 * h, span / 50.0), 2)
        s.girder_bf = s.girder_bl = s.girder_b + 0.05
        s.girder_tf, s.girder_tw = round(0.012 + 0.008 * h, 4), 0.008
    h = s.girder_h
    s.end_h = h if (s.girder == "ROLLED" or h <= 0.45) else round(_clamp(0.5 * h, 0.3, 0.7), 2)
    s.taper = round(1.3 * (h - s.end_h), 2)
    s.z_gt = s.z_ct + 0.02 + s.end_h                             # 0.02: the seat plate between carriage and girder
    s.z_gb = s.z_gt - h
    s.y_seat = span / 2.0 - s.ec_w / 2.0 - 0.12 - s.taper
    s.girder_len = span + s.ec_w + 0.1
    # ---- the trolley and the levels of the hoist
    if single:
        s.gauge = 0.0
        s.t_wheel_d = _clamp(round(0.08 + 0.02 * q ** 0.6, 3), 0.1, 0.2)
        s.t_rail = (0.0, 0.0)
        lift = max(3.0, c.rail_z - 1.0)
        turns = lift * s.falls / (1 if s.falls == 2 else 2) / (math.pi * s.drum_d) + 3.0
        s.drum_len = round(_clamp(2.0 * (outer + ws / 2.0) + (1 if s.falls == 2 else 2) * turns * 1.15 * d + 0.08,
                                  0.3, 1.5), 2)
        half = s.drum_len / 2.0 + 0.06 + max(s.motor_l + 0.08, s.gearbox_t + 0.04)
        s.t_len = round(2.0 * half, 2)
        s.t_wheelbase = round(_clamp(0.5 * s.drum_len + 0.1, 0.3, 0.9), 2)
        s.z_trail = s.z_gb + s.girder_tf
        s.z_frame = s.z_gb - 0.07
        s.z_rope = s.z_frame - 0.12 - s.gear_top
    else:
        gauge = _pick(((3.2, 1.0), (6.3, 1.25), (10.0, 1.4), (20.0, 1.8), (32.0, 2.24), (1e9, 2.8)), q)
        dwt = s.t_wheel_d = _pick(_WHEELS, (q + crab) / 4.0 * 1.1)
        s.t_beam_w = round(0.55 * dwt + 0.09, 3)
        s.gauge = round(max(gauge, s.girder_bf + s.block_w + 0.3), 2)
        k = _pick(((0.16, 0.03), (0.2, 0.04), (0.315, 0.05), (9.9, 0.06)), dwt)
        s.t_rail = (k, 0.03 if k <= 0.04 else 0.04)
        s.drum_len = round(s.gauge - s.t_beam_w - 0.14, 2)
        back = rs + 2.0 * rd + 0.12 + 2.0 * s.motor_r + 0.1       # the hook's line -> the back of the hoist motor
        s.t_wheelbase = round(max(0.8 * s.gauge, 0.9, 2.0 * back - dwt - 0.1), 2)
        s.t_len = round(s.t_wheelbase + dwt + 0.2, 2)
        s.z_trail = s.z_gt + s.t_rail[1]
        s.z_frame = s.z_trail + max(0.03, 0.14 * dwt) + 1.15 * dwt + 0.04
        s.z_rope = s.z_frame + s.r_flange + 0.06 - s.drum_up    # (8 falls: the upper sheaves hang in the frame)
    s.hook_high = s.z_rope - s.block_gap - s.block_drop
    # ---- the bridge on its runway
    wb = max(span / 6.0, 1.6, (s.gauge + s.girder_bf + 0.5) if not single else 0.0)
    s.wheelbase = round(wb, 1)
    s.ec_len = round(s.wheelbase + dw + 0.24, 3)
    s.park = s.stop_x + 0.05 + 0.6 * s.buffer_d + 0.03 + s.ec_len / 2.0
    s.min_length = round(2.0 * s.park + 0.5, 2)
    s.walkway = (not single) and (c.walkway == "YES" or (c.walkway == "AUTO" and (q >= 16.0 or span >= 22.0)))
    if s.walkway:                                                # the crab's gearbox passes over the walkway's inner
        s.crab_out = s.gauge / 2.0 + s.t_beam_w / 2.0 + 0.02 + s.gearbox_t + 0.05    # edge: the cabinet stands beyond it
        s.walk_z = s.z_gt - min(0.3, 0.45 * s.girder_h)
        s.walk_out = max(s.gauge / 2.0 + s.girder_bf / 2.0 + 0.9, s.crab_out + 0.35)
    travel = max(0.0, float(c.length) - 2.0 * s.park - float(c.keep_free))
    if single:
        reach = (s.y_seat if s.taper > 0 else span / 2.0 - s.ec_w / 2.0 - 0.1) - s.t_len / 2.0 - 0.08
    else:
        reach = span / 2.0 - s.ec_w / 2.0 - 0.3 - s.t_len / 2.0
    reach = max(0.1, reach)
    s.limits = {"bridge": (0.0, travel), "trolley": (-reach, reach),
                "hoist": (0.0, max(0.3, s.hook_high - float(c.hook_low)))}
    return s


@dataclass
class Envelope:
    """How far a crane's moving parts (bridge and trolley, the hook at its highest) reach round its rails – worked out
    from the sizes alone, without making a shape (task 0623a: a workshop room fits its crane at every change, and the
    span and these depend on each other). Metres. ``below`` and ``above``: past the −y and the +y rail's centre (the
    conductor collector makes +y the longer); ``top``: the highest point above the rail's top."""
    below: float
    above: float
    top: float

    @property
    def side(self) -> float:
        """The longer of the two reaches (a runway is centred on its column rows: the shorter side has room over)."""
        return max(self.below, self.above)


def envelope(c: Crane) -> Envelope:
    """``Envelope`` of ``c`` (fitted first) from its sizes; ``tests/test_workshop_runway.py`` holds it to the
    shapes of ``parts`` within 1 cm over a sweep of cranes. Keep it in step when a part of the bridge or the trolley
    changes its size. A jib or gantry crane: a ``workshop_crane_kinds.KindEnvelope``."""
    if c.kind in KINDS[1:]:
        return _kinds(c).envelope(c)
    c = fitted(c)
    s = sizes(c)
    w2 = s.ec_w / 2.0
    t_cov = max(0.014, 0.06 * s.wheel_d)                         # the travel wheels' bearing covers outside a carriage
    ends = max(w2 + 0.062, w2 + 1.6 * t_cov, w2 + 0.015)         # girder end plates, covers, the girders' seats
    above = max(ends, s.beam[1] / 2.0 + 0.09)                    # +y: the collector round the runway's line
    return Envelope(ends, above, _top(c, s) - c.rail_z)


def zones(c: Crane) -> list:
    """The spaces a jib, a gantry or a small crane needs (``workshop_crane_kinds.Zone``: every part, at every joint value, is
    inside one of them); [] for the overhead crane, whose room is its ``envelope``."""
    return _kinds(c).zones(c) if c.kind in KINDS[1:] else []


def _top(c: Crane, s: Sizes) -> float:
    """The highest point of the bridge and the trolley above the floor."""
    radio = 0.22 if c.control == "RADIO" else 0.11              # the beacon on the bridge's cabinet, the receiver
    if c.girders == 1:
        tops = [s.z_gt + 0.6 + radio, s.z_gt + 0.008]
    else:
        tops = [s.z_gt + s.t_rail[1] + 0.75 * s.t_wheel_d,       # the crab rails' stops
                (s.walk_z + 1.0 if s.walkway else s.z_gt - 0.16) + radio]
        if s.walkway:
            tops.append(s.walk_z + 1.1 + 0.0212)                 # the handrail
        d = s.rope_d
        zf, zr = s.z_frame, s.z_rope
        zd = zr + s.drum_up
        rm = s.motor_r
        zm = zf + rm + 0.08
        tops += [zf + 0.42,                                      # the trolley's cabinet
                 max(zd + 0.8 * s.r_flange, zm + 0.8 * rm) + 0.035,   # the hoist gearbox + its breather
                 zd + s.r_flange, zd + 0.3 * s.drum_d + 0.03,    # the drum's flanges, its bearings
                 zm + 1.3 * rm]                                  # the hoist motor's terminal box
        if s.falls == 2:
            tops += [zr + 0.2, zr + 0.14 + 1.3 * d]              # the rope's dead end on its pin
        else:
            ze = zr + s.eq_up
            tops += [ze + 0.06, ze + s.u_in + 1.5 * d]           # the equaliser sheave and its post
        if s.falls == 8:
            ru = s.up_d / 2.0
            tops.append(zr + ru + 2.0 * d + 0.084)               # the upper sheaves' beam on its pedestals
    return max(tops)


def reeving(s: Sizes) -> list:
    """The falls of the hoist rope in the hoist's own frame (u along the shafts, v across, see ``Sizes``): one
    ((u, v) at the top, (u, v) at the block's sheave axis) each. A rope comes off the drum at v = −r, goes under a
    sheave of the block and up again at v = +r – to its dead end (2 falls), to the equaliser sheave that joins the two
    ropes (4), or first over an upper sheave and under a second sheave of the block (8; the upper sheave is turned
    about the plumb line – ``Sizes.up_turn`` – so it takes the rope from the outer sheave's +r to the inner one's −r).
    Every fall is plumb: its top is straight above its lower end."""
    r = s.sheave_d / 2.0
    if s.falls == 2:
        return [((0.0, -r), (0.0, -r)), ((0.0, r), (0.0, r))]
    out = []
    for sg in (-1.0, 1.0):
        if s.falls == 4:
            out += [((sg * s.u_in, -r), (sg * s.u_in, -r)), ((sg * s.u_in, r), (sg * s.u_in, r))]
        else:
            out += [((sg * u, v), (sg * u, v)) for u in (s.u_out, s.u_in) for v in (-r, r)]
    return out


def rig(c: Crane) -> list[dict]:
    """The three joints in the crane's frame, in the order they are made: ``name`` (the crane's name + bridge /
    trolley / hoist), ``key``, ``kind`` "SLIDE", ``moves`` and ``on`` (moving groups of ``parts``), ``origin`` and
    ``direction`` of the axis at the rig's zero, ``limits`` (m) and ``start`` (0: the parked crane). The hoist's value
    is the way the hook came down from its highest point. A jib's first joint turns its arm ("ROTATE", radians, the
    joint "<name> slew"), a gantry's is its travel; their key is "bridge" all the same."""
    if c.kind in KINDS[1:]:
        return _kinds(c).rig(c)
    s = sizes(c)
    return [
        {"key": "bridge", "name": f"{c.name} bridge", "kind": "SLIDE", "moves": "bridge", "on": "runway",
         "origin": (s.park, 0.0, s.z_ct), "direction": (1.0, 0.0, 0.0), "limits": s.limits["bridge"], "start": 0.0},
        {"key": "trolley", "name": f"{c.name} trolley", "kind": "SLIDE", "moves": "trolley", "on": "bridge",
         "origin": (s.park, 0.0, s.z_frame), "direction": (0.0, 1.0, 0.0), "limits": s.limits["trolley"],
         "start": 0.0},
        {"key": "hoist", "name": f"{c.name} hoist", "kind": "SLIDE", "moves": "hook", "on": "trolley",
         "origin": (s.park, 0.0, s.z_rope - s.block_gap), "direction": (0.0, 0.0, -1.0),
         "limits": s.limits["hoist"], "start": 0.0},
    ]


def hook_point(c: Crane, bridge: float = 0.0, trolley: float = 0.0, hoist: float = 0.0, side: float = 0.0) -> tuple:
    """The hook's seat (where a sling lies) in the crane's frame at these joint values (a jib's ``bridge``: the turn of
    its arm in radians; ``side``: a gantry on castors' way across)."""
    if c.kind == "GANTRY_CASTORS":
        return _kinds(c).hook_point(c, bridge, trolley, hoist, side)
    if c.kind in KINDS[1:]:
        return _kinds(c).hook_point(c, bridge, trolley, hoist)
    s = sizes(c)
    return (s.park + bridge, trolley, s.hook_high - hoist)


def joint_values(c: Crane, point, side: float = 0.0) -> tuple:
    """The other way round: the values (bridge, trolley, hoist), inside their limits, that bring the hook's seat to
    ``point`` (in the crane's frame) or as near as the crane gets (a gantry on castors: from where it was rolled to
    the ``side``; a single track has no bridge: 0)."""
    if c.kind == "GANTRY_CASTORS":
        return _kinds(c).joint_values(c, point, side)
    if c.kind in KINDS[1:]:
        return _kinds(c).joint_values(c, point)
    s = sizes(c)
    x, y, z = (float(v) for v in point)
    lim = s.limits
    return (min(max(x - s.park, lim["bridge"][0]), lim["bridge"][1]),
            min(max(y, lim["trolley"][0]), lim["trolley"][1]),
            min(max(s.hook_high - z, lim["hoist"][0]), lim["hoist"][1]))


def hook_clear(c: Crane) -> float:
    """How high the hook's seat must be to go wherever the trolley takes it: 0 but for a gantry with a cantilever, whose
    hook passes between the legs over the sill (``workshop_crane_kinds.hook_clear``)."""
    return _kinds(c).hook_clear(c) if c.kind == "GANTRY" else 0.0


def group_names(c: Crane) -> dict:
    """The names of the crane's sub-assemblies: {"runway": …, "bridge": …, "trolley": …, "hook": …}."""
    return {"runway": "Runway", "bridge": "Bridge", "trolley": "Trolley", "hook": "Hook block",
            **(_kinds(c).GROUP_NAMES[c.kind] if c.kind in KINDS[1:] else {})}


def rope_length(c: Crane, hoist: float = 0.0) -> float:
    """The length of one fall – from the plane the falls hang from down to the block's sheave axis – with the hook
    ``hoist`` m below its highest point."""
    return sizes(c).block_gap + hoist


# ----------------------------------------------------------------------------------------------------------------------
# the shape kit: triangle meshes from a few primitives (NumPy)
# ----------------------------------------------------------------------------------------------------------------------

class Mesh:
    """Triangles: ``v`` (n, 3) points, ``t`` (m, 3) corner numbers, ``s`` (m,) smooth-shaded or flat, ``uv`` (m, 3, 2)
    or None. Faces that are shaded smooth share their points only where the surface is round; a sharp edge has its
    points twice."""
    __slots__ = ("v", "t", "s", "uv")

    def __init__(self, v, t, s=False, uv=None):
        self.v = np.asarray(v, dtype=np.float64).reshape(-1, 3)
        self.t = np.asarray(t, dtype=np.int64).reshape(-1, 3)
        self.s = np.full(len(self.t), bool(s)) if np.isscalar(s) or isinstance(s, bool) else np.asarray(s, dtype=bool)
        self.uv = uv

    def at(self, m) -> "Mesh":
        """This mesh moved by the 4 x 4 matrix ``m`` (a mirror turns the faces round, so they keep facing out)."""
        m = np.asarray(m, dtype=np.float64)
        v = self.v @ m[:3, :3].T + m[:3, 3]
        t = self.t[:, ::-1] if np.linalg.det(m[:3, :3]) < 0 else self.t
        uv = self.uv[:, ::-1] if (self.uv is not None and t is not self.t) else self.uv
        return Mesh(v, t, self.s, uv)

    def to(self, x=0.0, y=0.0, z=0.0) -> "Mesh":
        return Mesh(self.v + (x, y, z), self.t, self.s, self.uv)


def join(*meshes) -> Mesh:
    """One mesh of several (None and empty ones left out)."""
    ms = [m for m in meshes if m is not None and len(m.t)]
    if not ms:
        return Mesh(np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64))
    off, vs, ts, ss, uvs = 0, [], [], [], []
    has_uv = any(m.uv is not None for m in ms)
    for m in ms:
        vs.append(m.v)
        ts.append(m.t + off)
        ss.append(m.s)
        if has_uv:
            uvs.append(m.uv if m.uv is not None else np.zeros((len(m.t), 3, 2)))
        off += len(m.v)
    return Mesh(np.concatenate(vs), np.concatenate(ts), np.concatenate(ss), np.concatenate(uvs) if has_uv else None)


def copies(m: Mesh, mats) -> Mesh:
    """``m`` once at each of the matrices ``mats`` (bolts, clips, posts)."""
    return join(*[m.at(a) for a in mats])


def T(x=0.0, y=0.0, z=0.0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def R(axis: str, deg: float):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
    return m


def SC(x=1.0, y=1.0, z=1.0):
    return np.diag((x, y, z, 1.0))


#: a shape made along +z, laid along +x / +y instead
ALONG_X = R("y", 90.0)
ALONG_Y = R("x", -90.0)


def box(x0, x1, y0, y1, z0, z1, chamfer: float = 0.0) -> Mesh:
    """A box by its bounds; ``chamfer`` cuts every edge (a cast or machined block, a housing)."""
    lo = np.array((min(x0, x1), min(y0, y1), min(z0, z1)), dtype=np.float64)
    hi = np.array((max(x0, x1), max(y0, y1), max(z0, z1)), dtype=np.float64)
    c, h = (lo + hi) / 2.0, (hi - lo) / 2.0
    ch = min(float(chamfer), 0.45 * float(h.min()))
    if ch <= 1e-6:
        v = np.array([(sx, sy, sz) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)], dtype=np.float64) * h + c
        q = ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))
        t = [(a, b, cc) for a, b, cc, d in q] + [(a, cc, d) for a, b, cc, d in q]
        return Mesh(v, t)
    idx, v = {}, []
    for a in range(3):
        b, cc = (a + 1) % 3, (a + 2) % 3
        for sa in (-1, 1):
            for sb in (-1, 1):
                for sc in (-1, 1):
                    p = np.zeros(3)
                    p[a], p[b], p[cc] = sa * h[a], sb * (h[b] - ch), sc * (h[cc] - ch)
                    idx[(a, sa, b, sb, cc, sc)] = len(v)
                    v.append(p)

    def vid(a, sa, b, sb, cc, sc):
        k = (a, sa, b, sb, cc, sc)
        return idx[k] if k in idx else idx[(a, sa, cc, sc, b, sb)]

    v = np.array(v)
    polys = []
    for a in range(3):
        b, cc = (a + 1) % 3, (a + 2) % 3
        for sa in (-1, 1):
            polys.append([vid(a, sa, b, s1, cc, s2) for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for a in range(3):
        b, cc = (a + 1) % 3, (a + 2) % 3
        for sa in (-1, 1):
            for sb in (-1, 1):
                polys.append([vid(a, sa, b, sb, cc, -1), vid(a, sa, b, sb, cc, 1),
                              vid(b, sb, a, sa, cc, 1), vid(b, sb, a, sa, cc, -1)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                polys.append([vid(0, sx, 1, sy, 2, sz), vid(1, sy, 0, sx, 2, sz), vid(2, sz, 0, sx, 1, sy)])
    t = []
    for p in polys:
        n = np.cross(v[p[1]] - v[p[0]], v[p[2]] - v[p[0]])
        if float(n @ v[p].mean(axis=0)) < 0:
            p = p[::-1]
        t.extend((p[0], p[i], p[i + 1]) for i in range(1, len(p) - 1))
    return Mesh(v + c, t)


def _ears(pts) -> list:
    """Triangles of a simple polygon (points in order, counter-clockwise) by ear clipping."""
    p = np.asarray(pts, dtype=np.float64)
    n = len(p)
    if n < 3:
        return []
    idx = list(range(n))
    out = []

    def cross(o, a, b):
        return (p[a, 0] - p[o, 0]) * (p[b, 1] - p[o, 1]) - (p[a, 1] - p[o, 1]) * (p[b, 0] - p[o, 0])

    guard = 0
    while len(idx) > 3 and guard < 10 * n:
        guard += 1
        m = len(idx)
        done = False
        for i in range(m):
            a, b, c = idx[i - 1], idx[i], idx[(i + 1) % m]
            if cross(a, b, c) <= 1e-14:
                continue
            ok = True
            for k in idx:
                if k in (a, b, c):
                    continue
                if cross(a, b, k) >= -1e-14 and cross(b, c, k) >= -1e-14 and cross(c, a, k) >= -1e-14:
                    ok = False
                    break
            if ok:
                out.append((a, b, c))
                idx.pop(i)
                done = True
                break
        if not done:                                             # a sliver left: fan it
            break
    out.extend((idx[0], idx[i], idx[i + 1]) for i in range(1, len(idx) - 1))
    return out


def prism(outline, z0: float, z1: float, smooth_deg: float = 40.0, caps: bool = True) -> Mesh:
    """The 2D ``outline`` (x, y points in order, counter-clockwise) drawn out from z0 to z1. Corners sharper than
    ``smooth_deg`` stay sharp; flatter ones shade as a round face (a rounded plate, a slot's end)."""
    o = np.asarray(outline, dtype=np.float64)
    n = len(o)
    if z1 < z0:
        z0, z1 = z1, z0
    d_in = o - np.roll(o, 1, axis=0)
    d_out = np.roll(o, -1, axis=0) - o
    ang = np.degrees(np.abs(np.arctan2(d_in[:, 0] * d_out[:, 1] - d_in[:, 1] * d_out[:, 0],
                                       (d_in * d_out).sum(axis=1))))
    sharp = ang > smooth_deg
    v, t, s = [], [], []
    first, last = np.zeros(n, dtype=np.int64), np.zeros(n, dtype=np.int64)      # point i as a side's end / start
    for i in range(n):
        first[i] = len(v) // 2
        v.extend(((o[i, 0], o[i, 1], z0), (o[i, 0], o[i, 1], z1)))
        if sharp[i]:
            last[i] = len(v) // 2
            v.extend(((o[i, 0], o[i, 1], z0), (o[i, 0], o[i, 1], z1)))
        else:
            last[i] = first[i]
    for i in range(n):
        j = (i + 1) % n
        a, b = 2 * last[i], 2 * first[j]
        t.extend(((a, b, b + 1), (a, b + 1, a + 1)))
        s.extend((not (sharp[i] and sharp[j]),) * 2)
    if caps:
        ears = _ears(o)
        base = len(v)
        v.extend((x, y, z0) for x, y in o)
        v.extend((x, y, z1) for x, y in o)
        t.extend((base + a, base + c, base + b) for a, b, c in ears)
        t.extend((base + n + a, base + n + b, base + n + c) for a, b, c in ears)
        s.extend((False,) * (2 * len(ears)))
    return Mesh(v, t, s)


def lathe(profile, n: int = 24, smooth_deg: float = 40.0) -> Mesh:
    """The profile – (radius, z) points – turned round the z axis with ``n`` sides. Run it counter-clockwise seen with
    the radius to the right (up the outside, down the inside), so the faces look out. Corners sharper than
    ``smooth_deg`` stay sharp."""
    p = np.asarray(profile, dtype=np.float64)
    k = len(p)
    ang = np.zeros(k)
    for i in range(1, k - 1):
        a, b = p[i] - p[i - 1], p[i + 1] - p[i]
        ang[i] = abs(math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], float(a @ b))))
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    cs, sn = np.cos(th), np.sin(th)
    rings, v = [], []

    def ring(i):
        base = len(v) * n
        v.append(np.stack((p[i, 0] * cs, p[i, 0] * sn, np.full(n, p[i, 1])), axis=1))
        return base

    start = ring(0)
    t = []
    j = np.arange(n)
    j1 = (j + 1) % n
    for i in range(k - 1):
        a = start
        b = ring(i + 1)
        ra, rb = p[i, 0] > 1e-9, p[i + 1, 0] > 1e-9
        if ra and rb:
            t.append(np.stack((a + j, a + j1, b + j1), axis=1))
            t.append(np.stack((a + j, b + j1, b + j), axis=1))
        elif ra:
            t.append(np.stack((a + j, a + j1, b + j), axis=1))
        elif rb:
            t.append(np.stack((a + j, b + j1, b + j), axis=1))
        start = ring(i + 1) if (i + 1 < k - 1 and ang[i + 1] > smooth_deg) else b
    if not t:
        return Mesh(np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int64))
    return Mesh(np.concatenate(v), np.concatenate(t), True)


def cyl(r: float, z0: float, z1: float, n: int = 24, chamfer: float = 0.0) -> Mesh:
    """A solid cylinder about z."""
    c = min(chamfer, 0.4 * r, 0.4 * abs(z1 - z0))
    if c > 1e-6:
        return lathe(((0, z0), (r - c, z0), (r, z0 + c), (r, z1 - c), (r - c, z1), (0, z1)), n, smooth_deg=30.0)
    return lathe(((0, z0), (r, z0), (r, z1), (0, z1)), n)


def ring(r_out: float, r_in: float, z0: float, z1: float, n: int = 24) -> Mesh:
    """A flat ring / sleeve about z."""
    return lathe(((r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1), (r_in, z0)), n)


def ngon(r: float, n: int, z0: float, z1: float, turn: float = 0.0) -> Mesh:
    """A prism with ``n`` flat sides about z (a hexagon head: n = 6, ``r`` to the corners)."""
    a = np.arange(n) * 2.0 * math.pi / n + turn
    return prism(np.stack((r * np.cos(a), r * np.sin(a)), axis=1), z0, z1, smooth_deg=10.0)


def bolt(d: float, z: float = 0.0) -> Mesh:
    """A hexagon bolt head (or nut) for a thread ``d``, standing on z, with its washer."""
    return join(cyl(1.05 * d, z, z + 0.15 * d, 10), ngon(0.92 * d, 6, z + 0.15 * d, z + 0.8 * d))


def tube(path, r, n: int = 10, side=None, rb=None, caps: bool = True) -> Mesh:
    """A round bar along the points ``path``; ``r`` one radius or one per point. With ``side`` (a direction square to a
    flat path) the section may be an oval: ``r`` in the path's plane, ``rb`` along ``side``."""
    p = np.asarray(path, dtype=np.float64)
    k = len(p)
    ra = np.full(k, float(r)) if np.isscalar(r) else np.asarray(r, dtype=np.float64)
    rbb = ra if rb is None else (np.full(k, float(rb)) if np.isscalar(rb) else np.asarray(rb, dtype=np.float64))
    tan = np.zeros_like(p)
    tan[1:-1] = p[2:] - p[:-2]
    tan[0], tan[-1] = p[1] - p[0], p[-1] - p[-2]
    tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-12)
    if side is not None:
        sd = np.tile(np.asarray(side, dtype=np.float64) / np.linalg.norm(side), (k, 1))
    else:
        s0 = np.cross(tan[0], (0.0, 0.0, 1.0))
        if np.linalg.norm(s0) < 1e-6:
            s0 = np.cross(tan[0], (1.0, 0.0, 0.0))
        s0 /= np.linalg.norm(s0)
        sd = np.zeros_like(p)
        sd[0] = s0
        for i in range(1, k):                                    # carry the frame along without twisting it
            s = sd[i - 1] - tan[i] * float(sd[i - 1] @ tan[i])
            ln = np.linalg.norm(s)
            sd[i] = s / ln if ln > 1e-9 else sd[i - 1]
    up = np.cross(sd, tan)
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    v = (p[:, None, :] + ra[:, None, None] * np.cos(th)[None, :, None] * up[:, None, :]
         + rbb[:, None, None] * np.sin(th)[None, :, None] * sd[:, None, :]).reshape(-1, 3)
    j = np.arange(n)
    j1 = (j + 1) % n
    t = []
    for i in range(k - 1):
        a, b = i * n, (i + 1) * n
        t.append(np.stack((a + j, b + j1, b + j), axis=1))
        t.append(np.stack((a + j, a + j1, b + j1), axis=1))
    t = np.concatenate(t)
    s = np.ones(len(t), dtype=bool)
    if caps:
        base = len(v)
        v = np.concatenate((v, v[:n], v[-n:]))
        c0 = [(base, base + i + 1, base + i) for i in range(1, n - 1)]
        c1 = [(base + n, base + n + i, base + n + i + 1) for i in range(1, n - 1)]
        t = np.concatenate((t, np.array(c0 + c1, dtype=np.int64)))
        s = np.concatenate((s, np.zeros(2 * (n - 2), dtype=bool)))
    return Mesh(v, t, s)                                     # (up, side, tangent) is right-handed: faces look out


def arc(cx: float, cy: float, r: float, a0: float, a1: float, n: int):
    """``n`` + 1 points (x, y) on a circle from angle a0 to a1 (degrees)."""
    a = np.radians(np.linspace(a0, a1, n + 1))
    return np.stack((cx + r * np.cos(a), cy + r * np.sin(a)), axis=1)


def rounded(w: float, h: float, r: float, n: int = 4):
    """The outline of a w x h rectangle with rounded corners, centred, counter-clockwise."""
    r = min(r, 0.49 * w, 0.49 * h)
    x, y = w / 2.0 - r, h / 2.0 - r
    return np.concatenate((arc(x, y, r, 0, 90, n), arc(-x, y, r, 90, 180, n), arc(-x, -y, r, 180, 270, n),
                           arc(x, -y, r, 270, 360, n)))


def i_outline(h: float, b: float, tw: float, tf: float, b_low: float | None = None):
    """An I-section's outline (y across, z up from 0 … h), counter-clockwise; ``b_low`` = another bottom flange."""
    bl = b if b_low is None else b_low
    return np.array(((-bl / 2, 0), (bl / 2, 0), (bl / 2, tf), (tw / 2, tf), (tw / 2, h - tf), (b / 2, h - tf),
                     (b / 2, h), (-b / 2, h), (-b / 2, h - tf), (-tw / 2, h - tf), (-tw / 2, tf), (-bl / 2, tf)))


def plate_uv(x0, x1, z0, z1, y, facing: float = 1.0) -> Mesh:
    """An upright plate in the x–z plane at ``y`` that carries a picture (UV 0 … 1), looking along ``facing`` y."""
    if facing > 0:
        v = ((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1))
    else:
        v = ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))
    uv = np.array((((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1))), dtype=np.float64)
    return Mesh(v, ((0, 1, 2), (0, 2, 3)), False, uv)


class Piece:
    """One object of the crane: a name, its main look (material slot 0), and its triangles with a look each – in
    the crane's frame at the rig's zero. ``moves`` (the hoist rope only): the points that go down with the hook."""

    def __init__(self, name: str, look: str, at=None, loose: bool = False):
        self.name, self.look = name, look
        self.looks = [look]
        self.moves = None
        self.at = None if at is None else np.asarray(at, dtype=np.float64)   # where its own origin sits (4 x 4);
        self.loose = bool(loose)                                 # None: the crane's. loose: the user may move it
        self._m, self._k = [], []

    def add(self, mesh: Mesh | None, look: str | None = None) -> "Piece":
        if mesh is None or not len(mesh.t):
            return self
        look = look or self.look
        if look not in self.looks:
            self.looks.append(look)
        self._m.append(mesh)
        self._k.append(np.full(len(mesh.t), self.looks.index(look), dtype=np.int32))
        return self

    @property
    def mesh(self) -> Mesh:
        """All its triangles as one mesh."""
        return join(*self._m)

    @property
    def slots(self):
        """The look number (into ``looks``) of every triangle."""
        return np.concatenate(self._k) if self._k else np.zeros(0, dtype=np.int32)

    @property
    def triangles(self) -> int:
        return int(sum(len(m.t) for m in self._m))

    def bounds(self):
        """(lowest corner, highest corner) in the crane's frame."""
        v = np.concatenate([m.v for m in self._m])
        if self.at is not None:
            v = v @ self.at[:3, :3].T + self.at[:3, 3]
        return v.min(axis=0), v.max(axis=0)


# ----------------------------------------------------------------------------------------------------------------------
# the looks and the machine elements
# ----------------------------------------------------------------------------------------------------------------------

#: look -> (the scene's material group, the app's material, colour, wear, rust). The painted sections take the
#: crane's own colours (``colour_of``). The Blender side makes one group per look, so the user repaints a crane in
#: 3 Looks like any other part.
LOOKS = {
    "paint": ("Crane paint", "paint_satin", "", 0.3, 0.04),
    "trolley": ("Crane trolley", "paint_satin", "", 0.3, 0.04),
    "block": ("Crane hook block", "paint_satin", "", 0.3, 0.04),
    "structure": ("Crane runway", "paint_satin", "RAL 7001", 0.2, 0.05),
    "rail": ("Crane rails", "steel_raw", "", 0.5, 0.15),
    "steel": ("Crane bare steel", "steel_machined", "", 0.35, 0.08),
    "hook": ("Crane hook", "cast_iron", "", 0.4, 0.05),
    "drive": ("Crane drives", "paint_satin", "RAL 7031", 0.2, 0.0),
    "cabinet": ("Crane cabinets", "powder_coat", "RAL 7035", 0.1, 0.0),
    "rope": ("Crane rope", "steel_raw", "", 0.0, 0.0),
    "rubber": ("Crane rubber and cables", "rubber_black", "", 0.0, 0.0),
    "deck": ("Crane walkway", "galvanized", "", 0.1, 0.0),
}
#: the sections whose colour is a choice of the crane: the choice's field -> (its look, what it paints – for the
#: maker's colour rows, 0623 –, the colour it has when the choice is empty)
SECTIONS = {
    "colour": ("paint", "Bridge", "RAL 1003"),
    "colour_trolley": ("trolley", "Trolley", ""),
    "colour_hook": ("block", "Hook block", ""),
    "colour_runway": ("structure", "Runway", "RAL 7001"),
}
_SECTION_OF = {look: field for field, (look, _what, _start) in SECTIONS.items()}


def colour_of(c: Crane, look: str) -> str:
    """The colour of a look: a section's own choice, else the colour it starts with (the trolley and the hook block:
    the bridge's; the runway: grey), else the look's fixed colour ("" = the material's own)."""
    field = _SECTION_OF.get(look)
    if field is None:
        return LOOKS[look][2] if look in LOOKS else ""
    own = getattr(c, field, "")
    if isinstance(own, str) and own:
        return own
    return SECTIONS[field][2] or (c.colour if isinstance(c.colour, str) and c.colour else Crane.colour)


def start_colour(look: str) -> str:
    """The colour a look has on a crane with the start choices (the scene's shared material group has it)."""
    return colour_of(Crane(), look)


#: small fixed looks the Blender side makes itself: the capacity plate (a picture with the entered tonnes), the red of
#: end stops and the emergency stop, the pendant's yellow box, the beacon's amber glass
FIXED = ("plate", "red", "pendant", "beacon")

TOUCH = 0.0004                          # a wheel stands this far above its rail: touching, never inside it

#: a prism's outline (y, z) drawn out along x / an outline (x, z) drawn out along y
_EX = np.array(((0.0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def ext_x(outline_yz, x0: float, x1: float, smooth_deg: float = 40.0) -> Mesh:
    return prism(outline_yz, x0, x1, smooth_deg).at(_EX)


def ext_y(outline_xz, y0: float, y1: float, smooth_deg: float = 40.0) -> Mesh:
    return prism(outline_xz, -max(y0, y1), -min(y0, y1), smooth_deg).at(R("x", 90.0))


def _wheel(d: float, tread: float, flanges: int = 2, n: int = 32) -> Mesh:
    """A travel wheel about z, its tread centred on z = 0; ``flanges`` 2, or 1 (on the +z side)."""
    r = d / 2.0
    rf = r + max(0.012, 0.07 * d)
    tf = max(0.01, 0.2 * tread)
    c = 0.25 * tf
    lo = -tread / 2.0 - (tf if flanges == 2 else 0.0)
    hi = tread / 2.0 + tf
    p = [(0.0, lo)]
    if flanges == 2:
        p += [(rf - c, lo), (rf, lo + c), (rf, -tread / 2.0 - 0.3 * tf), (r, -tread / 2.0)]
    else:
        p += [(r, lo)]
    p += [(r, tread / 2.0), (rf, tread / 2.0 + 0.3 * tf), (rf, hi - c), (rf - c, hi), (0.0, hi)]
    hub = cyl(0.3 * r, lo - 0.012, hi + 0.012, max(12, n // 2), chamfer=0.004)
    return join(lathe(p, n, smooth_deg=25.0), hub)


def _sheave(pitch_d: float, rope_d: float, width: float, n: int = 28, plain: bool = False) -> Mesh:
    """A rope sheave about z, centred on z = 0: grooved rim, a thinner web, a hub (``plain``: a disc, for sheaves
    behind cheek plates)."""
    r = pitch_d / 2.0
    ro, rg = r + 1.5 * rope_d, r - 0.5 * rope_d
    w, g = width / 2.0, min(0.62 * rope_d, 0.42 * width)
    groove = [(ro, -w), (ro, -g), (rg + 0.3 * rope_d, -0.5 * g), (rg, 0.0), (rg + 0.3 * rope_d, 0.5 * g), (ro, g),
              (ro, w)]
    if plain:
        return lathe([(0.0, -w)] + groove + [(0.0, w)], n, smooth_deg=50.0)
    rh, rr, tw, hub = max(0.26 * r, 2.4 * rope_d), r - 2.4 * rope_d, 0.22 * width, 0.62 * width
    p = [(0.0, -hub), (rh, -hub), (rh, -tw), (rr, -tw), (rr, -w)] + groove + \
        [(rr, w), (rr, tw), (rh, tw), (rh, hub), (0.0, hub)]
    return lathe(p, n, smooth_deg=50.0)


def _motor(r: float, length: float, fins: int = 18, n: int = 20) -> Mesh:
    """An electric motor along +z from its flange at z = 0: end shields, a housing with cooling fins along it, the
    fan cowl, the terminal box on its +y side."""
    z1, z2, z3 = 0.1 * length, 0.7 * length, 0.76 * length
    out = []
    for i in range(fins):
        a = 2.0 * math.pi * i / fins
        da = math.pi / fins
        for rr, f in ((0.84 * r, -0.62), (0.97 * r, -0.3), (0.97 * r, 0.3), (0.84 * r, 0.62)):
            out.append((rr * math.cos(a + f * da), rr * math.sin(a + f * da)))
    cowl = lathe(((0.0, z3), (0.99 * r, z3), (0.99 * r, length - 0.12 * r), (0.9 * r, length - 0.02 * r),
                  (0.55 * r, length), (0.0, length)), n, smooth_deg=50.0)
    box_ = box(-0.34 * r, 0.34 * r, 0.7 * r, 1.3 * r, 0.24 * length, 0.56 * length, chamfer=0.06 * r)
    return join(cyl(0.93 * r, 0.0, z1, n, chamfer=0.05 * r), prism(out, z1, z2, smooth_deg=10.0),
                cyl(0.93 * r, z2, z3, n), cowl, box_, cyl(0.2 * r, -0.04 * length, 0.0, 10))


def _gearbox(x0, x1, y0, y1, z0, z1) -> Mesh:
    """A gearbox housing by its bounds: a cast box split at half height, the flange bolted, a cover and a breather
    on top."""
    zm = (z0 + z1) / 2.0
    e = 0.016
    m = [box(x0, x1, y0, y1, z0, z1, chamfer=0.018), box(x0 - e, x1 + e, y0 - e, y1 + e, zm - 0.012, zm + 0.012),
         box(x0 + 0.2 * (x1 - x0), x1 - 0.2 * (x1 - x0), y0 + 0.2 * (y1 - y0), y1 - 0.2 * (y1 - y0), z1, z1 + 0.008),
         cyl(0.012, z1 + 0.008, z1 + 0.035, 8).to((x0 + x1) / 2.0, (y0 + y1) / 2.0, 0.0)]
    nut = ngon(0.011, 6, zm + 0.012, zm + 0.022)
    long_y = (y1 - y0) >= (x1 - x0)
    for t in np.linspace(0.12, 0.88, 4):
        for sd in (0, 1):
            if long_y:
                m.append(nut.to((x0 - e / 2.0, x1 + e / 2.0)[sd], y0 + t * (y1 - y0), 0.0))
            else:
                m.append(nut.to(x0 + t * (x1 - x0), (y0 - e / 2.0, y1 + e / 2.0)[sd], 0.0))
    return join(*m)


def _buffer(d: float) -> tuple:
    """A rubber buffer along +z from its foot at z = 0: (the steel foot, the rubber)."""
    foot = cyl(0.62 * d, 0.0, 0.1 * d, 16)
    rub = lathe(((0.0, 0.1 * d), (0.5 * d, 0.1 * d), (0.5 * d, 0.42 * d), (0.44 * d, 0.56 * d), (0.3 * d, 0.6 * d),
                 (0.0, 0.6 * d)), 16, smooth_deg=50.0)
    return foot, rub


def _cover(r: float, t: float, bolts: int = 6) -> Mesh:
    """A bearing cover on z = 0 looking along +z: a disc with a ring of bolts."""
    m = [cyl(r, 0.0, t, 20, chamfer=0.15 * t), cyl(0.45 * r, t, 1.6 * t, 14, chamfer=0.1 * t)]
    d = max(0.006, 0.09 * r)
    b = ngon(0.92 * d, 6, t, t + 0.7 * d)
    for i in range(bolts):
        a = 2.0 * math.pi * (i + 0.5) / bolts
        m.append(b.to(0.78 * r * math.cos(a), 0.78 * r * math.sin(a), 0.0))
    return join(*m)


def _rail(head: float, height: float, foot: float):
    """A crane rail's outline (y, z), its foot on z = 0: a flat bar (``foot`` 0) or head, web and foot."""
    if foot <= 0.0:
        c = 0.004
        return np.array(((-head / 2, 0), (head / 2, 0), (head / 2, height - c), (head / 2 - c, height),
                         (-head / 2 + c, height), (-head / 2, height - c)))
    hh, tfo, tw = 0.42 * height, 0.14 * height, 0.45 * head
    c = 0.1 * head
    return np.array(((-foot / 2, 0), (foot / 2, 0), (foot / 2, 0.6 * tfo), (tw / 2 + 0.01, tfo), (tw / 2, 1.4 * tfo),
                     (tw / 2, height - hh - 0.004), (head / 2, height - hh), (head / 2, height - c),
                     (head / 2 - c, height), (-head / 2 + c, height), (-head / 2, height - c),
                     (-head / 2, height - hh), (-tw / 2, height - hh - 0.004), (-tw / 2, 1.4 * tfo),
                     (-tw / 2 - 0.01, tfo), (-foot / 2, 0.6 * tfo)))


def _hook(a1: float, n: int = 20) -> tuple:
    """A forged single hook in the v–z plane (x = 0), its shank's top at z = 0 on the line through the seat's
    centre: (the hook, the latch). The seat circle (diameter ``a1``) has its centre 1.3 a1 below the shank's top."""
    zc = -1.3 * a1
    hd, hb, bw = 1.0 * a1, 0.9 * a1, 0.8 * a1                     # depth at the back, at the bottom; width
    rsh = 0.3 * a1
    rc = a1 / 2.0 + hd / 2.0
    # the neck: from the shank down and out to the back of the bowl (a cubic curve)
    p0, p1 = np.array((0.0, 0.0)), np.array((0.0, -0.55 * a1))
    p2, p3 = np.array((-rc, zc + 0.75 * a1)), np.array((-rc, zc))
    tt = np.linspace(0.0, 1.0, 11)[:-1]
    neck = [(1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3 for t in tt]
    ra = [rsh + (hd / 2.0 - rsh) * (3 * t * t - 2 * t ** 3) for t in tt]
    rb = [rsh + (bw / 2.0 - rsh) * (3 * t * t - 2 * t ** 3) for t in tt]
    pts, da, db = list(neck), list(ra), list(rb)
    for ang in np.linspace(180.0, 398.0, 31):
        if ang <= 270.0:
            dep = hd + (hb - hd) * (ang - 180.0) / 90.0
            wid = bw
        else:
            u = (ang - 270.0) / 128.0
            dep = hb + (0.34 * a1 - hb) * u ** 1.35
            wid = bw + (0.3 * a1 - bw) * u ** 1.5
        r = a1 / 2.0 + dep / 2.0
        a = math.radians(ang)
        pts.append((r * math.cos(a), zc + r * math.sin(a)))
        da.append(dep / 2.0)
        db.append(wid / 2.0)
    # round the tip off
    a = math.radians(398.0)
    tip = np.array(pts[-1])
    tdir = np.array((-math.sin(a), math.cos(a)))
    ea, eb = da[-1], db[-1]
    for f, sc in ((0.07, 0.93), (0.12, 0.78), (0.155, 0.56), (0.175, 0.28)):
        pts.append(tuple(tip + tdir * f * a1))
        da.append(ea * sc)
        db.append(eb * sc)
    path = np.array([(0.0, v, z) for v, z in pts])
    body = tube(path, da, n, side=(1.0, 0.0, 0.0), rb=db)
    # a forged section: narrower on the outside than where the sling lies
    m = len(path)
    ring_v = body.v[:m * n].reshape(m, n, 3)
    out_ = np.linalg.norm(ring_v[:, :, 1:] - (0.0, zc), axis=2) - np.linalg.norm(path[:, 1:] - (0.0, zc), axis=1)[:, None]
    lean = np.clip(out_ / np.maximum(np.asarray(da)[:, None], 1e-9), -1.0, 1.0)
    share = np.clip((np.arange(m) - 4.0) / 8.0, 0.0, 1.0)[:, None]                  # none at the round neck
    ring_v[:, :, 0] *= 1.0 - 0.17 * share * lean
    ends = np.concatenate((ring_v[0], ring_v[-1]))
    body = Mesh(np.concatenate((ring_v.reshape(-1, 3), ends)), body.t, body.s)
    shank = cyl(rsh, 0.0, 0.5 * a1, n)                            # up into the crosshead
    # the latch: a pressed tongue from two ears on the neck across the mouth to the inside of the tip
    tip_in = np.array((0.5 * a1 * math.cos(a) + 0.02 * a1, zc + 0.5 * a1 * math.sin(a)))
    piv = np.array((0.36 * a1, -0.36 * a1))
    ln = float(np.linalg.norm(tip_in - piv))
    ang = math.degrees(math.atan2(tip_in[1] - piv[1], tip_in[0] - piv[0]))
    w, e = 0.37 * a1, 0.035 * a1
    tongue = prism(_ccw([(-w, -0.06 * a1), (w, -0.06 * a1), (w, 0.10 * a1), (0.13 * a1, 0.6 * ln), (0.13 * a1, ln),
                         (-0.13 * a1, ln), (-0.13 * a1, 0.6 * ln), (-w, 0.10 * a1)]), -0.02 * a1, 0.02 * a1)
    latch = tongue.at(T(0.0, piv[0], piv[1]) @ R("x", ang))
    ear = np.concatenate((arc(0.0, -0.26 * a1, 0.085 * a1, 90.0, 270.0, 9), arc(piv[0], piv[1], 0.06 * a1, -90.0, 90.0, 7)))
    lug = join(*[ext_x(_ccw(ear), x0, x0 + e, smooth_deg=30.0) for x0 in (-w, w - e)],
               cyl(0.05 * a1, -w - 0.02 * a1, w + 0.02 * a1, 16).at(T(0.0, 0.0, -0.26 * a1) @ ALONG_X))
    return join(body, shank), join(latch, lug)


# ----------------------------------------------------------------------------------------------------------------------
# the crane's groups
# ----------------------------------------------------------------------------------------------------------------------

def _spaced(a: float, b: float, step: float) -> np.ndarray:
    """Evenly spaced places from a to b, at most ``step`` apart (both ends included)."""
    n = max(1, int(math.ceil(abs(b - a) / step - 1e-9)))
    return np.linspace(a, b, n + 1)


def _rail_run(s: Sizes, y: float, z_rail: float, z_top: float, L: float, rails: Piece, stops: Piece) -> None:
    """One crane rail of the length ``L`` on a face at ``z_top`` (its own top at ``z_rail``) with its clips, and the two
    end stops the buffers meet."""
    head, rh, foot = s.rail
    yg = max(foot, head) / 2.0 + 0.022
    z_buf = (s.z_cb + s.z_ct) / 2.0
    rails.add(ext_x(_rail(head, rh, foot) + (y, z_top), 0.03, L - 0.03))
    if foot > 0.0:                                               # clips hold a profile rail; a flat bar is welded
        clip = join(box(-0.03, 0.03, 0.0, 0.055, 0.0, 0.018), ngon(0.015, 6, 0.018, 0.03).to(0.0, 0.032, 0.0))
        mats = []
        for x in _spaced(0.3, L - 0.3, 0.75):
            mats.append(T(x, y + foot / 2.0 - 0.012, z_top))
            mats.append(T(x, y - foot / 2.0 + 0.012, z_top) @ R("z", 180.0))
        rails.add(copies(clip, mats), "steel")
    for x, sx in ((s.stop_x, 1.0), (L - s.stop_x, -1.0)):        # end stops: a striking plate on two gussets
        zt = z_buf + 0.75 * s.buffer_d
        stops.add(box(x - sx * 0.02, x, y - yg - 0.012, y + yg + 0.012, z_rail + 0.012, zt), "red")
        gus = np.array(((0.0, z_top), (0.0, zt - 0.01), (-sx * 0.05, zt - 0.01),
                        (-sx * min(0.1 + 0.3 * (zt - z_top), s.stop_x - 0.04), z_top)))
        if sx < 0:
            gus = gus[::-1]
        for sd in (-1.0, 1.0):
            g = prism(gus, -0.006, 0.006).at(R("x", 90.0)).to(x - sx * 0.02, y + sd * yg, 0.0)
            stops.add(g, "red")


def _runway(c: Crane, s: Sizes, sides=(-1.0, 1.0)) -> list:
    """The runway: two beams with their rails, clips and end stops, the conductor line that feeds the bridge, and –
    with supports "COLUMNS" – columns of its own. ``sides``: a semi-gantry has only the +y beam."""
    L, half = float(c.length), c.span / 2.0
    bh, bb, btw, btf = s.beam
    rh = s.rail[1]
    z_top = c.rail_z - rh                                        # top of the beams
    beams, rails = Piece("Runway beams", "structure"), Piece("Runway rails", "rail")
    out = [beams, rails]
    sec = i_outline(bh, bb, btw, btf)
    for sy in sides:
        y = sy * half
        beams.add(ext_x(sec + (y, z_top - bh), 0.0, L))
        for x in (0.0, L):                                       # end plates
            beams.add(box(x - 0.006, x + 0.006, y - bb / 2, y + bb / 2, z_top - bh, z_top))
        for x in _spaced(0.0, L, 6.0)[1:-1]:                     # web stiffeners where a support would be
            for sd in ((-1.0,) if sy > 0 else (-1.0, 1.0)):      # (the conductor line's channel stays free)
                beams.add(box(x - 0.006, x + 0.006, y + sd * btw / 2, y + sd * (bb / 2 - 0.01), z_top - bh + btf,
                              z_top - btf))
        _rail_run(s, y, c.rail_z, z_top, L, rails, beams)
    # the conductor line in the +y beam's outer web channel, on brackets
    yc = half + btw / 2.0 + (bb - btw) / 4.0 + 0.01
    zc = z_top - btf - 0.03
    line = Piece("Runway conductor line", "rubber")
    line.add(box(0.15, L - 0.15, yc - 0.03, yc + 0.03, zc - 0.085, zc, chamfer=0.006), "pendant")
    for x in _spaced(0.4, L - 0.4, 1.5):
        line.add(box(x - 0.02, x + 0.02, half + btw / 2.0, yc + 0.036, zc, zc + 0.008), "steel")
        line.add(box(x - 0.025, x + 0.025, yc - 0.036, yc + 0.036, zc - 0.03, zc + 0.002), "steel")
    out.append(line)
    if c.supports == "BRACKETS" and c.brackets:                  # task 0623a: a welded console under each beam
        out.append(_brackets(c, s, z_top - bh, sides))
    if c.supports == "COLUMNS":
        cols = Piece("Runway columns", "structure")
        ch = _clamp(0.2 + 0.012 * c.rail_z + 0.004 * c.capacity_t, 0.24, 0.45)
        csec = i_outline(ch, ch, 0.012, 0.02) - (0.0, ch / 2.0)
        zb = z_top - bh
        for sy in sides:
            y = sy * half
            for x in _spaced(0.35, L - 0.35, max(3.0, float(c.bay))):
                cols.add(prism(csec, 0.03, zb - 0.02).to(x, y, 0.0))
                cols.add(box(x - ch / 2 - 0.1, x + ch / 2 + 0.1, y - ch / 2 - 0.1, y + ch / 2 + 0.1, 0.0, 0.03))
                cols.add(box(x - ch / 2 - 0.02, x + ch / 2 + 0.02, y - bb / 2, y + bb / 2, zb - 0.02, zb))
                cols.add(copies(bolt(0.024, 0.03), [T(x + ax * (ch / 2 + 0.05), y + ay * (ch / 2 + 0.05), 0.0)
                                                    for ax in (-1, 1) for ay in (-1, 1)]), "steel")
        out.append(cols)
    return out


def _ccw(pts) -> np.ndarray:
    """The 2D points counter-clockwise (``prism`` wants them so)."""
    p = np.asarray(pts, dtype=np.float64)
    area = float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))
    return p if area > 0 else p[::-1]


def _brackets(c: Crane, s: Sizes, zb: float, sides=(-1.0, 1.0)) -> Piece:
    """The runway's brackets (supports "BRACKETS", task 0623a): under each beam at every place of ``c.brackets``, a
    welded console from the column's or wall's face (``bracket_out`` past the rail's centre) to under the beam – an
    end plate bolted to the face, a tapered web with its bottom flange, a seat plate the beam is bolted down on, two
    stiffeners under the seat. ``zb`` = the beams' underside."""
    half = c.span / 2.0
    bh, bb, btw, btf = s.beam
    brk = Piece("Runway brackets", "structure")
    d = _clamp(0.5 + 0.35 * bh + 0.0015 * c.capacity_t * c.span, 0.35, 0.9)     # the console's depth at the face
    tip = max(0.12, 0.35 * d)                                    # … and at its inner end
    tp, tw, tf = 0.025, 0.012, 0.015                             # end plate, web, flanges
    head = ngon(0.024, 6, 0.0, 0.016)
    for sy in sides:
        y = sy * half
        y_face = y + sy * max(float(c.bracket_out), bb / 2.0 + 0.05)
        y_pl = y_face - sy * tp                                  # the end plate's inner face
        y_in = y - sy * (bb / 2.0 + 0.04)                        # the seat's inner end, past the beam's flange
        web = _ccw(((y_in, zb - tf), (y_pl, zb - tf), (y_pl, zb - d + tf), (y_in, zb - tip)))
        flange_pts = _ccw(((y_in, zb - tip), (y_pl, zb - d + tf), (y_pl, zb - d), (y_in, zb - tip - tf)))
        for x in c.brackets:
            x = min(max(float(x), 0.16), float(c.length) - 0.16)
            ya, yb = sorted((y_in, y_pl))
            brk.add(box(x - 0.11, x + 0.11, ya, yb, zb - tf, zb))                          # the seat
            brk.add(ext_x(web, x - tw / 2.0, x + tw / 2.0))                              # the web
            brk.add(ext_x(flange_pts, x - 0.075, x + 0.075))                             # its bottom flange
            fa, fb = sorted((y_pl, y_face))
            brk.add(box(x - 0.14, x + 0.14, fa, fb, zb - d - 0.06, zb + 0.02, chamfer=0.004))   # the end plate
            for sx in (-1.0, 1.0):                               # stiffeners under the seat, either side of the web
                g = _ccw(((y_in + sy * 0.02, zb - tf), (y - sy * bb / 4.0, zb - tf),
                          (y_in + sy * 0.02, zb - tf - 0.6 * tip)))
                brk.add(ext_x(g, x + sx * 0.055 - 0.005, x + sx * 0.055 + 0.005))
            heads = [T(x + ax * 0.09, y_pl, zb + az) @ R("x", sy * 90.0)                  # bolts in the end plate
                     for ax in (-1.0, 1.0) for az in (-0.05, -d + 0.02)]
            brk.add(copies(head, heads), "steel")
            bolts = [T(x + ax * 0.07, y + ay * (bb / 2.0 - 0.035), zb + btf)              # the beam's flange bolted
                     for ax in (-1.0, 1.0) for ay in (-1.0, 1.0)]
            brk.add(copies(head, bolts), "steel")
    return brk


def _girder(s: Sizes, xg: float) -> Mesh:
    """One girder along y at x = ``xg``: a welded box with overhanging flanges, its ends shallower where it sits on
    the end carriages – or a rolled I-beam."""
    lh = s.girder_len / 2.0
    b, bf, bl, tf = s.girder_b, s.girder_bf, s.girder_bl, s.girder_tf
    if s.girder == "ROLLED":
        sec = i_outline(s.girder_h, b, s.girder_tw, tf) + (xg, s.z_gb)
        ends = [box(xg - b / 2, xg + b / 2, sy * lh, sy * (lh + 0.012), s.z_gb, s.z_gt) for sy in (-1.0, 1.0)]
        return join(ext_y(sec, -lh, lh), *ends)
    zt, zb, ze = s.z_gt - tf, s.z_gb + tf, s.z_gt - s.end_h + tf
    ys, yt = s.y_seat, s.y_seat + s.taper
    if s.taper > 1e-6:
        web = ((-lh, ze), (-yt, ze), (-ys, zb), (ys, zb), (yt, ze), (lh, ze), (lh, zt), (-lh, zt))
        low = ((-lh, ze - tf), (-yt, ze - tf), (-ys, s.z_gb), (ys, s.z_gb), (yt, ze - tf), (lh, ze - tf), (lh, ze),
               (yt, ze), (ys, zb), (-ys, zb), (-yt, ze), (-lh, ze))
    else:
        web = ((-lh, zb), (lh, zb), (lh, zt), (-lh, zt))
        low = ((-lh, s.z_gb), (lh, s.z_gb), (lh, zb), (-lh, zb))
    m = [ext_x(np.array(web), xg - b / 2, xg + b / 2), ext_x(np.array(low), xg - bl / 2, xg + bl / 2),
         box(xg - bf / 2, xg + bf / 2, -lh, lh, zt, s.z_gt)]
    for sy in (-1.0, 1.0):                                       # end plates
        m.append(box(xg - bf / 2, xg + bf / 2, sy * lh, sy * (lh + 0.012), s.z_gt - s.end_h, s.z_gt))
    return join(*m)


def _bridge(c: Crane, s: Sizes) -> list:
    """The bridge: end carriages with their wheels, drives and buffers, the girder(s), the crab's rails, the
    conductor line that feeds the trolley, the capacity plates, the cabinet, and a walkway on the bigger ones."""
    carr, drives = Piece("End carriages", "paint"), Piece("Travel drives", "drive")
    for sy in (-1.0, 1.0):
        _carriage(s, sy * c.span / 2.0, sy, c.rail_z, girder_lines(c, s), carr, drives)
    girders, elec, *rest = _girder_set(c, s, c.span / 2.0 - s.ec_w / 2.0 - 0.14)
    return [girders, carr, drives, elec, *rest]


def girder_lines(c: Crane, s: Sizes) -> tuple:
    """The x of each girder's middle at the rig's zero."""
    return (s.park,) if c.girders == 1 else (s.park - s.gauge / 2.0, s.park + s.gauge / 2.0)


def _carriage(s: Sizes, y: float, sy: float, z_rail: float, xs, carr: Piece, drives: Piece) -> None:
    """One end carriage on the rail at ``y`` whose top is at ``z_rail``: the beam, wheels, buffers, rail sweeps and the
    travel drive on the side towards the span (``sy``: which end of the bridge this is); ``xs``: the girders that sit
    on it."""
    X = s.park
    dw, head = s.wheel_d, s.rail[0]
    tread = head + 0.02
    foot, rub = _buffer(s.buffer_d)
    wheel = _wheel(dw, tread)
    cover = _cover(0.3 * dw, max(0.014, 0.06 * dw))
    z_buf = (s.z_cb + s.z_ct) / 2.0
    w2, l2 = s.ec_w / 2.0, s.ec_len / 2.0
    carr.add(box(X - l2, X + l2, y - w2, y + w2, s.z_cb, s.z_ct, chamfer=0.014))
    for sx in (-1.0, 1.0):
        xe = X + sx * l2
        carr.add(box(xe, xe + sx * 0.014, y - w2 - 0.012, y + w2 + 0.012, s.z_cb - 0.008, s.z_ct + 0.008))
        m = T(xe + sx * 0.014, y, z_buf) @ (ALONG_X if sx > 0 else R("y", -90.0))
        carr.add(foot.at(m), "steel")
        carr.add(rub.at(m), "rubber")
        carr.add(box(xe + sx * 0.014, xe + sx * 0.02, y - head / 2 - 0.012, y + head / 2 + 0.012,
                     z_rail + 0.01, s.z_cb), "steel")      # rail sweep
        xw = X + sx * s.wheelbase / 2.0
        carr.add(wheel.at(T(xw, y, s.z_wheel + TOUCH) @ ALONG_Y), "steel")
        carr.add(cover.at(T(xw, y + w2, s.z_wheel) @ ALONG_Y), "steel")
        carr.add(cover.at(T(xw, y - w2, s.z_wheel) @ R("x", 90.0)), "steel")
    for xg in xs:                                            # the girders' seats, bolted
        sw = s.girder_bl / 2.0 + 0.07
        carr.add(box(xg - sw, xg + sw, y - w2 - 0.015, y + w2 + 0.015, s.z_ct, s.z_ct + 0.02))
        carr.add(copies(bolt(0.02, s.z_ct + 0.02), [T(xg + ax * (sw - 0.03), y + ay * (w2 - 0.025), 0.0)
                                                    for ax in (-1, 1) for ay in (-1, 1)]), "steel")
    # the travel drive: a gearbox on one wheel's shaft, its motor along the carriage
    xw = X - s.wheelbase / 2.0
    gx, gy, gz = 0.85 * dw, 0.36 * dw + 0.05, 0.85 * dw
    yi = y - sy * w2
    drives.add(box(xw - 0.35 * gx, xw + 0.65 * gx, yi, yi - sy * gy, s.z_wheel - gz / 2, s.z_wheel + gz / 2,
                   chamfer=0.012))
    rm = 0.045 + 0.1 * dw
    drives.add(_motor(rm, 3.1 * rm, fins=14, n=16)
               .at(T(xw + 0.65 * gx, yi - sy * gy / 2.0, s.z_wheel) @ ALONG_X @ R("z", 90.0)))


def _girder_set(c: Crane, s: Sizes, yr: float, collector: bool = True, cab_y: float | None = None,
                open_end: float = 0.0) -> list:
    """The girders and what is on them: [girders, electrics, the crab's rails (double), walkway, handrail (bigger
    ones)]. ``yr``: half the length of the trolley's rails and conductor line; ``collector``: the bridge takes its
    power from a runway's conductor line at +y; ``cab_y``: the cabinet's place along the girder (None: by itself);
    ``open_end``: −1 / 1 = the handrail is open at that end (a gantry's ladder comes up there)."""
    X, half = s.park, c.span / 2.0
    girders, elec = Piece("Girders", "paint"), Piece("Bridge electrics", "cabinet")
    out = [girders, elec]
    xs = girder_lines(c, s)
    for xg in xs:
        girders.add(_girder(s, xg))
    # the capacity plates: on the outside of the webs, at mid span
    web_h = s.girder_h - 2.0 * s.girder_tf
    ph = _clamp(0.55 * web_h, 0.12, 0.5)
    pw = 2.6 * ph
    zp = (s.z_gt + s.z_gb) / 2.0
    faces = [(xs[0] - s.girder_b / 2.0, -1.0), (xs[-1] + s.girder_b / 2.0, 1.0)] if s.girder == "BOX" else \
        [(X - s.girder_tw / 2.0, -1.0), (X + s.girder_tw / 2.0, 1.0)]
    for xf, sx in faces:
        girders.add(box(xf, xf + sx * 0.004, -pw / 2 - 0.012, pw / 2 + 0.012, zp - ph / 2 - 0.012,
                        zp + ph / 2 + 0.012), "cabinet")
        girders.add(plate_uv(-pw / 2, pw / 2, zp - ph / 2, zp + ph / 2, 0.0, 1.0)
                    .at(T(xf + sx * 0.0048, 0.0, 0.0) @ R("z", -90.0 * sx)), "plate")
    if c.girders == 2:                                           # the crab's rails with their stops
        rails = Piece("Crab rails", "rail")
        k, hk = s.t_rail
        for xg in xs:
            rails.add(ext_y(_rail(k, hk, 0.0) + (xg, s.z_gt), -yr, yr))
            for sy in (-1.0, 1.0):
                rails.add(box(xg - k / 2 - 0.02, xg + k / 2 + 0.02, sy * yr, sy * (yr + 0.05), s.z_gt,
                              s.z_gt + hk + 0.75 * s.t_wheel_d, chamfer=0.004), "red")
        out.append(rails)
    # the conductor line that feeds the trolley: an enclosed rail on arms, outside the -x girder
    xl = xs[0] - s.girder_bf / 2.0
    xc = xl - 0.22
    elec.add(box(xc - 0.028, xc + 0.028, -yr, yr, s.z_gt - 0.16, s.z_gt - 0.07, chamfer=0.006), "pendant")
    for y in _spaced(-yr + 0.3, yr - 0.3, 2.0):                  # arms on top of the flange: clear of a hoist's side plates
        elec.add(box(xc - 0.034, xl + 0.02, y - 0.02, y + 0.02, s.z_gt, s.z_gt + 0.008), "steel")
        elec.add(box(xc - 0.034, xc + 0.034, y - 0.025, y + 0.025, s.z_gt - 0.1, s.z_gt + 0.0075), "steel")
    # the collector that takes the bridge's power from the runway's line
    if collector:
        bh, bb, btw, btf = s.beam
        yo = half + bb / 2.0 + 0.07
        zl = c.rail_z - s.rail[1] - btf - 0.03 - 0.045
        xk = X + 0.3 * s.ec_len
        elec.add(box(xk - 0.02, xk + 0.02, half + s.ec_w / 2.0, yo + 0.02, s.z_cb + 0.03, s.z_cb + 0.07), "steel")
        elec.add(box(xk - 0.02, xk + 0.02, yo - 0.02, yo + 0.02, zl - 0.03, s.z_cb + 0.07), "steel")
        yline = half + btw / 2.0 + (bb - btw) / 4.0 + 0.01
        elec.add(box(xk - 0.07, xk + 0.07, yline + 0.045, yo + 0.02, zl - 0.03, zl + 0.03, chamfer=0.006), "rubber")
    # walkway, handrail and toe board outside the +x girder
    xr = xs[-1] + s.girder_bf / 2.0
    if s.walkway:
        walk, rail = Piece("Walkway", "deck"), Piece("Handrail", "paint")
        zd = s.walk_z
        x0, x1 = xr + 0.015, X + s.walk_out
        ya = yr - 0.25
        walk.add(box(x0, x1, -ya, ya, zd - 0.03, zd))
        walk.add(box(x1 - 0.004, x1 + 0.002, -ya, ya, zd, zd + 0.1))
        tri = np.array(((xs[-1] + s.girder_b / 2.0, zd - 0.03), (x1 - 0.03, zd - 0.03),
                        (xs[-1] + s.girder_b / 2.0, max(zd - 0.5, s.z_gb + 0.02))))[::-1]
        for y in _spaced(-ya + 0.1, ya - 0.1, 2.5):
            rail.add(ext_y(tri, y - 0.005, y + 0.005))
        r = 0.0212
        posts = _spaced(-ya + 0.03, ya - 0.03, 1.5)
        for y in posts:
            rail.add(tube(((x1 - 0.03, y, zd), (x1 - 0.03, y, zd + 1.1)), r, 8))
        for z in (zd + 1.1, zd + 0.55):
            rail.add(tube(((x1 - 0.03, posts[0], z), (x1 - 0.03, posts[-1], z)), r, 8))
        xe = max(x0 + 0.05, X + s.crab_out + 0.04)               # the ends closed back, clear of where the crab passes
        for y in (posts[0], posts[-1]):
            if y * open_end > 0.0:
                continue
            rail.add(tube(((x1 - 0.03, y, zd + 1.1), (xe, y, zd + 1.1), (xe, y, zd)), r, 8))
        out += [walk, rail]                                      # the cabinet stands at the handrail: the crab's
        yb = -half / 2.0 if cab_y is None else cab_y             # gearbox passes inside it
        cab = (x1 - 0.32, x1 - 0.06, yb - 0.4, yb + 0.4, zd, zd + 1.0)
    elif c.girders == 2:                                         # on the +x girder's web, on the side away from the
        chh = _clamp(0.85 * s.girder_h, 0.3, 0.8)                # pendant; its beacon stays under the crab's gearbox
        xw = xs[-1] + s.girder_b / 2.0
        yb = (-1.0 if c.pendant_at >= 0.0 else 1.0) * half / 2.0 if cab_y is None else cab_y
        cab = (xw + 0.03, xw + 0.25, yb - 0.3, yb + 0.3, s.z_gt - 0.16 - chh, s.z_gt - 0.16)
        for y in (cab[2] + 0.1, cab[3] - 0.1):
            elec.add(box(xw, xw + 0.03, y - 0.02, y + 0.02, cab[4] + 0.05, cab[5] - 0.05), "steel")
    else:                                                        # a single girder carries its cabinet on top
        cw = min(0.25, s.girder_bf - 0.08)
        ycab = -(yr - 0.6) if cab_y is None else cab_y
        cab = (X - cw / 2, X + cw / 2, ycab - 0.25, ycab + 0.25, s.z_gt + 0.04, s.z_gt + 0.6)
        for y in (cab[2] + 0.05, cab[3] - 0.05):
            elec.add(box(X - cw / 2, X + cw / 2, y - 0.02, y + 0.02, s.z_gt, s.z_gt + 0.04), "steel")
    elec.add(box(*cab, chamfer=0.012))
    outward = c.girders == 2 and not s.walkway                   # the door: away from the girder, or to the walkway
    door = (cab[1], cab[1] + 0.004) if outward else (cab[0] - 0.004, cab[0])
    elec.add(box(door[0], door[1], cab[2] + 0.03, cab[3] - 0.03, cab[4] + 0.03, cab[5] - 0.03))
    xh = door[1] if outward else door[0] - 0.012
    elec.add(box(xh, xh + 0.012, cab[3] - 0.09, cab[3] - 0.07, (cab[4] + cab[5]) / 2 - 0.05,
                 (cab[4] + cab[5]) / 2 + 0.05), "rubber")
    # the beacon on the cabinet, and the radio's receiver beside it
    bx, by = (cab[0] + cab[1]) / 2.0, cab[3] - 0.1
    elec.add(cyl(0.045, cab[5], cab[5] + 0.03, 14).to(bx, by, 0.0), "rubber")
    elec.add(lathe(((0.0, cab[5] + 0.03), (0.04, cab[5] + 0.03), (0.04, cab[5] + 0.085), (0.03, cab[5] + 0.105),
                    (0.0, cab[5] + 0.11)), 14, smooth_deg=60.0).to(bx, by, 0.0), "beacon")
    if c.control == "RADIO":
        elec.add(box(bx - 0.06, bx + 0.06, cab[2] + 0.04, cab[2] + 0.2, cab[5], cab[5] + 0.06, chamfer=0.006), "rubber")
        elec.add(cyl(0.006, cab[5] + 0.06, cab[5] + 0.22, 6).to(bx, cab[2] + 0.07, 0.0), "rubber")
    return out


def _hoist_frame(s: Sizes, single: bool):
    """The matrix that takes the hoist's own frame (u along the shafts, v across, z up from the floor, the hook's
    line through u = v = 0) to the crane's at the rig's zero."""
    return T(s.park, 0.0, 0.0) @ (R("z", 90.0) if single else np.eye(4))


def _hoist_gear(c: Crane, s: Sizes) -> dict:
    """What every hoist has, in the hoist's own frame: the drum with its wound rope, the upper sheaves, the
    equaliser sheave or the rope's dead end, and the bits of rope that do not change length. {look: mesh}."""
    d, rs, rd = s.rope_d, s.sheave_d / 2.0, s.drum_d / 2.0
    zr = s.z_rope
    vd, zd = -(rs + rd), zr + s.drum_up
    half = s.drum_len / 2.0
    steel, rope = [], []
    # the drum: barrel, flanges, shaft ends
    rb = rd - 0.5 * d
    steel.append(lathe(((0.0, -half), (s.r_flange, -half), (s.r_flange, -half + 0.012), (rb, -half + 0.012),
                        (rb, half - 0.012), (s.r_flange, half - 0.012), (s.r_flange, half), (0.0, half)), 28)
                 .at(T(0.0, vd, zd) @ ALONG_X))
    # the rope wound on it, from where each rope leaves towards the drum's ends
    ropes = 1 if s.falls == 2 else 2
    lift = max(1.0, s.hook_high - float(c.hook_low))
    turns = int(lift * s.falls / ropes / (math.pi * s.drum_d)) + 3
    pitch = 1.14 * d
    u0 = s.u_out if s.falls == 8 else s.u_in
    for sg in ((1.0,) if ropes == 1 else (-1.0, 1.0)):
        n = max(2, min(turns, int((half - 0.02 - u0) / pitch)))
        prof = [(rb, u0 - 0.6 * pitch)]
        for i in range(n):
            prof += [(rd + 0.5 * d, u0 + i * pitch), (rd + 0.08 * d, u0 + (i + 0.5) * pitch)]
        prof += [(rb, u0 + (n - 0.5) * pitch + 0.001)]
        m = lathe(prof, s.wound, smooth_deg=180.0).at(T(0.0, vd, zd) @ ALONG_X)
        rope.append(m if sg > 0 else m.at(SC(-1.0, 1.0, 1.0)))
    tops = reeving(s)
    if s.drum_up > 0.0:                                          # from the raised drum down to the falls' plane
        for (u, v), _b in tops:
            if v < 0 and abs(abs(u) - u0) < 1e-9:
                rope.append(tube(((u, v, zd), (u, v, zr)), d / 2.0, 8, caps=False))
    n_arc = 14
    beam = None
    if s.falls == 8:                                             # the upper sheaves, each turned in its own fork
        ru, ws = s.up_d / 2.0, s.sheave_w                        # under a beam across the hoist
        sh = _sheave(s.up_d, d, ws)
        zb0, zb1 = zr + ru + 2.0 * d + 0.02, zr + ru + 2.0 * d + 0.08
        ub = s.u_out + ws + 0.07
        beam = (ub, zb0, zb1)
        steel.append(box(-ub, ub, -0.045, 0.045, zb0, zb1, chamfer=0.006))
        a = np.radians(np.linspace(0.0, 180.0, n_arc + 1))
        for sg in (-1.0, 1.0):
            F = T(sg * s.u_mid, 0.0, zr) @ R("z", -sg * s.up_turn)     # x: the sheave's axis, y: along the sheave
            steel.append(sh.at(F @ ALONG_X))
            steel.append(cyl(1.6 * d, -ws / 2.0 - 0.024, ws / 2.0 + 0.024, 12).at(F @ ALONG_X))
            for sd in (-1.0, 1.0):
                x0 = sd * (ws / 2.0 + 0.006)
                steel.append(box(min(x0, x0 + sd * 0.01), max(x0, x0 + sd * 0.01), -0.04, 0.04, -0.04,
                                 zb0 - zr + 0.002).at(F))
            arc_ = np.array([(0.0, ru * math.cos(t), ru * math.sin(t), 1.0) for t in a]) @ F.T
            rope.append(tube([tuple(q[:3]) for q in arc_], d / 2.0, 8, caps=False))
    ze = zr + s.eq_up
    if s.falls == 2:                                             # the dead end: a wedge socket on a pin
        steel.append(lathe(((0.0, 0.0), (0.9 * d, 0.0), (2.2 * d, 0.09), (2.2 * d, 0.17), (0.0, 0.17)), 12)
                     .to(0.0, rs, zr))
        ze = zr + 0.14
        steel.append(cyl(1.3 * d, rs - 2.6 * d, rs + 0.07, 12).at(T(0.0, 0.0, ze) @ ALONG_Y).to(0.0, 0.0, 0.0))
    else:                                                        # the equaliser sheave joins the two ropes
        steel.append(_sheave(2.0 * s.u_in, d, s.sheave_w, n=24).at(T(0.0, rs, ze) @ ALONG_Y))
        steel.append(cyl(1.8 * d, rs - s.sheave_w, rs + 0.07, 12).at(T(0.0, 0.0, ze) @ ALONG_Y))
        a = np.radians(np.linspace(0.0, 180.0, n_arc + 1))
        pts = [(s.u_in * math.cos(t), rs, ze + s.u_in * math.sin(t)) for t in a]
        if s.eq_up > 0.0:
            pts = [(s.u_in, rs, zr)] + pts + [(-s.u_in, rs, zr)]
        rope.append(tube(pts, d / 2.0, 8, caps=False))
    return {"steel": join(*steel), "rope": join(*rope), "eq_z": ze, "drum": (vd, zd), "beam": beam}


def _crab(c: Crane, s: Sizes) -> list:
    """The double girder's trolley (the crab): side beams with wheels on the girders' rails, cross beams, the drum
    across the gauge with its gearbox, brake and motor, the sheaves, a travel drive, the collector and a small
    cabinet."""
    frame, drum, drive = Piece("Trolley frame", "trolley"), Piece("Hoist drum", "steel"), \
        Piece("Hoist drive", "drive")
    M = _hoist_frame(s, False)
    g2, bw2, dwt = s.gauge / 2.0, s.t_beam_w / 2.0, s.t_wheel_d
    d, rs = s.rope_d, s.sheave_d / 2.0
    zb = s.z_trail + max(0.03, 0.14 * dwt)
    zf, zr = s.z_frame, s.z_rope
    l2 = s.t_len / 2.0
    wheel = _wheel(dwt, s.t_rail[0] + 0.02, n=28)
    cover = _cover(0.3 * dwt, max(0.012, 0.06 * dwt))
    bd = _clamp(0.4 * dwt, 0.06, 0.16)
    foot, rub = _buffer(bd)
    for sx in (-1.0, 1.0):
        x = sx * g2
        frame.add(box(x - bw2, x + bw2, -l2, l2, zb, zf, chamfer=0.01).at(M))
        for sy in (-1.0, 1.0):
            yw = sy * s.t_wheelbase / 2.0
            frame.add(wheel.at(M @ T(x, yw, s.z_trail + dwt / 2.0 + TOUCH) @ ALONG_X), "steel")
            frame.add(cover.at(M @ T(x + bw2, yw, s.z_trail + dwt / 2.0) @ ALONG_X), "steel")
            frame.add(cover.at(M @ T(x - bw2, yw, s.z_trail + dwt / 2.0) @ R("y", -90.0)), "steel")
            m = M @ T(x, sy * l2, (zb + zf) / 2.0) @ (ALONG_Y if sy > 0 else R("x", 90.0))
            frame.add(foot.at(m), "steel")
            frame.add(rub.at(m), "rubber")
    cw = 0.14 + 0.12 * dwt
    zc = zf - 0.85 * (zf - zb)
    yc = l2 - cw / 2.0 - 0.06
    for sy in (-1.0, 1.0):
        frame.add(box(-g2 + bw2 - 0.005, g2 - bw2 + 0.005, sy * yc - cw / 2, sy * yc + cw / 2, zc, zf - 0.002).at(M))
    xt = max(s.u_out, s.u_in) + s.sheave_w / 2.0 + 0.1
    for sx in (-1.0, 1.0):                                       # trimmers round the opening the ropes hang through
        frame.add(box(sx * xt - 0.035, sx * xt + 0.035, -yc + cw / 2 - 0.005, yc - cw / 2 + 0.005, zf - 0.14,
                      zf - 0.003).at(M))
    frame.add(box(-xt + 0.03, xt - 0.03, rs + 0.07, rs + 0.2, zf - 0.12, zf - 0.006).at(M))
    gear = _hoist_gear(c, s)
    vd, zd = gear["drum"]
    drum.add(gear["steel"].at(M))
    drum.add(gear["rope"].at(M), "rope")
    frame.add(box(-0.05, 0.05, rs + 0.07, rs + 0.19, zf, gear["eq_z"] + 0.06, chamfer=0.006).at(M))
    if gear["beam"] is not None:                                 # the upper sheaves' beam on two pedestals
        ub, zb0, zb1 = gear["beam"]
        for sx in (-1.0, 1.0):
            a, b = sorted((sx * (ub - 0.004), sx * (ub + 0.024)))
            frame.add(box(a, b, -0.09, 0.09, zf - 0.003, zb1 + 0.004, chamfer=0.006).at(M))
    for sx in (-1.0, 1.0):                                       # the drum's pedestals and bearings on the side beams
        frame.add(box(sx * g2 - 0.06, sx * g2 + 0.06, vd - 0.1, vd + 0.1, zf, zd - 0.02, chamfer=0.008).at(M))
        frame.add(cyl(0.3 * s.drum_d + 0.03, -0.075, 0.075, 18, chamfer=0.008)
                  .at(M @ T(sx * g2, vd, zd) @ ALONG_X), "steel")
        frame.add(cyl(0.11 * s.drum_d + 0.01, 0.0, g2 - s.drum_len / 2.0, 12)
                  .at(M @ T(sx * s.drum_len / 2.0, vd, zd) @ (ALONG_X if sx > 0 else R("y", -90.0))), "steel")
    # the hoist drive: gearbox outside the +x side beam, brake and motor back over the frame beside the drum
    rm, lm = s.motor_r, s.motor_l
    ym, zm = vd - s.drum_d / 2.0 - 2.5 * d - 0.07 - rm, zf + rm + 0.08
    x0 = g2 + bw2 + 0.02
    drive.add(_gearbox(x0, x0 + s.gearbox_t, ym - 0.75 * rm, vd + 0.75 * s.r_flange, zf - 0.16,
                       max(zd + 0.8 * s.r_flange, zm + 0.8 * rm)).at(M))
    drive.add(cyl(0.32 * s.drum_d, 0.0, 0.03, 18, chamfer=0.006).at(M @ T(x0 + s.gearbox_t, vd, zd) @ ALONG_X))
    drive.add(cyl(0.85 * rm, 0.0, 0.16 * lm + 0.04, 18, chamfer=0.01).at(M @ T(x0, ym, zm) @ R("y", -90.0)))
    drive.add(_motor(rm, lm).at(M @ T(x0 - 0.16 * lm - 0.04, ym, zm) @ R("y", -90.0) @ R("z", -90.0)))
    xm0, xm1 = x0 - 0.16 * lm - 0.04 - 0.72 * lm, x0 - 0.16 * lm - 0.04 - 0.08 * lm
    frame.add(box(max(xm0 - 0.05, -g2 + bw2 - 0.005), g2 - bw2 + 0.005, ym - 0.07, ym + 0.07, zf - 0.1,
                  zf - 0.008).at(M))
    if g2 - bw2 - xt > 0.12:                                     # deck plates beside the opening
        for sx in (-1.0, 1.0):
            a, b = sorted((sx * (xt + 0.035), sx * (g2 - bw2 + 0.004)))
            frame.add(box(a, b, -yc, yc, zf - 0.012, zf - 0.005).at(M), "deck")
    frame.add(box(xm0, xm1, ym - 0.8 * rm, ym + 0.8 * rm, zf, zm - 0.8 * rm).at(M))
    # the travel drive on the -x side beam
    yw = s.t_wheelbase / 2.0
    zw = s.z_trail + dwt / 2.0
    gx, gy = 0.3 * dwt + 0.05, 0.8 * dwt
    xo = -g2 - bw2
    drive.add(box(xo - gx, xo, yw - 0.65 * gy, yw + 0.35 * gy, zw - gy / 2, zw + gy / 2, chamfer=0.01).at(M))
    rt = 0.04 + 0.1 * dwt
    drive.add(_motor(rt, 3.1 * rt, fins=14, n=16)
              .at(M @ T(xo - gx / 2.0, yw - 0.65 * gy, zw) @ R("x", 90.0) @ R("z", 180.0)))
    # the collector arm round the bridge's conductor line, and the trolley's own cabinet
    xc = -g2 - s.girder_bf / 2.0 - 0.22
    elec = Piece("Trolley electrics", "cabinet")
    elec.add(box(-g2 - 0.11, -g2 + 0.11, 0.12, 0.62, zf, zf + 0.42, chamfer=0.01).at(M))
    elec.add(box(-g2 - 0.114, -g2 - 0.11, 0.15, 0.59, zf + 0.03, zf + 0.39).at(M))
    arm = [(xo, -0.25, zb + 0.05), (xc - 0.13, -0.25, zb + 0.05), (xc - 0.13, -0.25, s.z_gt - 0.26),
           (xc, -0.25, s.z_gt - 0.26)]
    elec.add(tube(arm, 0.014, 8).at(M), "steel")
    elec.add(box(xc - 0.03, xc + 0.03, -0.31, -0.19, s.z_gt - 0.26, s.z_gt - 0.175, chamfer=0.006).at(M), "rubber")
    return [frame, drum, drive, elec]


def _monorail(c: Crane, s: Sizes) -> list:
    """The single girder's trolley: a rope hoist hanging under the girder from a trolley on its bottom flange –
    motor, drum and gearbox in one line along the girder."""
    frame, drum, drive = Piece("Trolley frame", "trolley"), Piece("Hoist drum", "steel"), \
        Piece("Hoist drive", "drive")
    M = _hoist_frame(s, True)                                    # u -> y, v -> -x
    d, rs = s.rope_d, s.sheave_d / 2.0
    zf, zr = s.z_frame, s.z_rope
    gear = _hoist_gear(c, s)
    vd, zd = gear["drum"]
    half = s.drum_len / 2.0
    drum.add(gear["steel"].at(M))
    drum.add(gear["rope"].at(M), "rope")
    # the hoist's frame: two end plates, a top beam, tie bars
    v0, v1 = vd - s.r_flange - 0.03, rs + 0.15
    z0 = zd - s.r_flange - 0.03
    plate = rounded(v1 - v0, zf - z0, 0.04) + ((v0 + v1) / 2.0, (z0 + zf) / 2.0)
    for sg in (-1.0, 1.0):
        u = sg * (half + 0.02)
        frame.add(ext_x(plate, u - 0.008, u + 0.008).at(M))
        frame.add(cyl(0.3 * s.drum_d + 0.02, 0.0, 0.03, 16, chamfer=0.005)
                  .at(M @ T(u + sg * 0.008, vd, zd) @ (ALONG_X if sg > 0 else R("y", -90.0))), "steel")
    frame.add(box(-half - 0.015, half + 0.015, -0.07, 0.07, zf - 0.1, zf - 0.002, chamfer=0.006).at(M))
    for v, z in ((v0 + 0.03, z0 + 0.03), (v1 - 0.03, z0 + 0.03), (v1 - 0.03, zf - 0.16)):
        frame.add(tube(((-half - 0.02, v, z), (half + 0.02, v, z)), 0.012, 8).at(M), "steel")
    # what carries the sheaves
    if gear["beam"] is not None:                                 # the upper sheaves' beam hangs from the top beam
        ub, zb0, zb1 = gear["beam"]
        for sg in (-1.0, 1.0):
            a, b = sorted((sg * (ub - 0.03), sg * (ub - 0.016)))
            frame.add(box(a, b, -0.06, 0.06, zb1 - 0.004, zf - 0.098).at(M))
    ve = rs + s.sheave_w / 2.0 + 0.02
    frame.add(box(-0.05, 0.05, ve, ve + 0.012, gear["eq_z"] - 0.06, zf - 0.02).at(M))
    frame.add(box(-0.05, 0.05, 0.0, ve + 0.012, zf - 0.04, zf - 0.02).at(M))
    # gearbox at +u, brake and motor at -u, in line with the drum
    rm, lm = s.motor_r, s.motor_l
    u1 = half + 0.028
    drive.add(_gearbox(u1, u1 + s.gearbox_t, vd - 0.85 * s.r_flange, min(vd + 0.85 * s.r_flange, -0.02),
                       zd - 0.85 * s.r_flange, zd + 0.85 * s.r_flange).at(M))
    drive.add(cyl(0.8 * rm, 0.0, 0.06, 16, chamfer=0.008).at(M @ T(-u1, vd, zd) @ R("y", -90.0)))
    drive.add(_motor(rm, lm - 0.06).at(M @ T(-u1 - 0.06, vd, zd) @ R("y", -90.0) @ R("z", 180.0)))
    # the trolley: side plates down both edges of the bottom flange, four wheels on it, a yoke under the girder
    dwt, bl2 = s.t_wheel_d, s.girder_bl / 2.0
    xp = bl2 + 0.026
    ypl = s.t_wheelbase / 2.0 + dwt / 2.0 + 0.05
    zw = s.z_trail + dwt / 2.0 + TOUCH
    tread = min(0.045, 0.3 * (s.girder_bl - s.girder_tw))
    wheel = _wheel(dwt, tread, flanges=1, n=24)
    side = rounded(2.0 * ypl, s.z_trail + dwt + 0.03 - (zf - 0.03), 0.03) + (0.0, (s.z_trail + dwt + zf) / 2.0)
    X = T(s.park, 0.0, 0.0)
    for sx in (-1.0, 1.0):
        frame.add(prism(side, -0.007, 0.007).at(X @ T(sx * xp, 0.0, 0.0) @ R("z", 90.0) @ R("x", 90.0)))
        for sy in (-1.0, 1.0):
            yw = sy * s.t_wheelbase / 2.0
            xw = sx * (bl2 - tread / 2.0 + 0.004)                # (the flange runs 4 mm outside the girder's edge)
            frame.add(wheel.at(X @ T(xw, yw, zw) @ (ALONG_X if sx > 0 else R("y", -90.0))), "steel")
            frame.add(bolt(0.02).at(X @ T(sx * (xp + 0.007), yw, zw) @ (ALONG_X if sx > 0 else R("y", -90.0))),
                      "steel")
            foot, rub = _buffer(0.05)
            m = X @ T(sx * xp, sy * ypl, s.z_trail + dwt / 2.0) @ (ALONG_Y if sy > 0 else R("x", 90.0))
            frame.add(rub.at(m), "rubber")
            del foot
    for sy in (-1.0, 1.0):
        y = sy * 0.5 * s.t_wheelbase
        frame.add(box(-xp - 0.004, xp + 0.004, y - 0.008, y + 0.008, zf - 0.08, s.z_gb - 0.012).at(X))
    rt = 0.035 + 0.12 * dwt
    gx = 0.25 * dwt + 0.04
    drive.add(box(xp + 0.007, xp + 0.007 + gx, s.t_wheelbase / 2.0 - 0.5 * dwt, s.t_wheelbase / 2.0 + 0.4 * dwt,
                  zw - 0.42 * dwt, zw + 0.42 * dwt, chamfer=0.008).at(X))
    drive.add(_motor(rt, 3.0 * rt, fins=12, n=14)
              .at(X @ T(xp + 0.007 + gx / 2.0, s.t_wheelbase / 2.0 - 0.5 * dwt, zw) @ R("x", 90.0)))
    # the hoist's cabinet on the side away from the drum, and the collector arm to the bridge's conductor line
    elec = Piece("Trolley electrics", "cabinet")
    ch = min(0.45, zf - 0.1 - z0)
    elec.add(box(-0.3 * half - 0.12, 0.3 * half + 0.12, v1, v1 + 0.16, zf - 0.1 - ch, zf - 0.1, chamfer=0.01).at(M))
    xc = -s.girder_bf / 2.0 - 0.22
    za = min(s.z_trail + dwt, s.z_gt - 0.3)                      # out from the side plate UNDER the conductor line
    arm = [(-xp - 0.007, -ypl + 0.06, za), (xc - 0.13, -ypl + 0.06, za),
           (xc - 0.13, -ypl + 0.06, s.z_gt - 0.26), (xc, -ypl + 0.06, s.z_gt - 0.26)]
    elec.add(tube(arm, 0.012, 8).at(X), "steel")
    elec.add(box(xc - 0.03, xc + 0.03, -ypl, -ypl + 0.12, s.z_gt - 0.26, s.z_gt - 0.175, chamfer=0.006).at(X),
             "rubber")
    return [frame, drum, drive, elec]


def _clip(pts, n, d: float) -> np.ndarray:
    """A convex outline's part where ``n`` · p >= ``d``."""
    p = np.asarray(pts, dtype=np.float64)
    if len(p) < 3:
        return p[:0]
    h = p @ np.asarray(n, dtype=np.float64) - d
    out = []
    for i in range(len(p)):
        j = (i + 1) % len(p)
        if h[i] >= 0.0:
            out.append(p[i])
        if (h[i] >= 0.0) != (h[j] >= 0.0):
            out.append(p[i] + (p[j] - p[i]) * (h[i] / (h[i] - h[j])))
    q = np.array(out)
    if len(q) < 3:
        return p[:0]
    keep = np.linalg.norm(q - np.roll(q, 1, axis=0), axis=1) > 1e-6
    return q[keep]


def _block(c: Crane, s: Sizes) -> list:
    """The hook block: sheaves between cheek plates, the crosshead, the hook on its nut with a latch – and the rope
    round the sheaves."""
    single = c.girders == 1
    zb = s.z_rope - s.block_gap                                  # the sheave axis at the hook's highest
    M = _hoist_frame(s, single) @ T(0.0, 0.0, zb)
    blk = Piece("Hook block", "block")
    d, rs, ws, a1 = s.rope_d, s.sheave_d / 2.0, s.sheave_w, s.hook_a
    us = [0.0] if s.falls == 2 else [-s.u_in, s.u_in] if s.falls == 4 else [-s.u_out, -s.u_in, s.u_in, s.u_out]
    few = s.falls >= 8                                           # four sheaves: fewer sides each, for the ``BUDGET``
    ns, nh, nc = (28, 16, 16) if few else (44, 20, 28)
    sh = _sheave(s.sheave_d, d, ws, n=ns, plain=True)            # (between cheek plates: only the rims are seen)
    a = np.radians(np.linspace(180.0, 360.0, 15 if few else 23))
    for u in us:
        blk.add(sh.at(M @ T(u, 0.0, 0.0) @ ALONG_X), "steel")
        blk.add(tube([(u, rs * math.cos(t), rs * math.sin(t)) for t in a], d / 2.0, 8, caps=False).at(M), "rope")
    # cheek plates: round over the sheaves, drawn in to the crosshead
    rg, zc, rc = s.block_r, -s.cross_drop, s.cross_r
    wc_ = max(1.9 * rc, 0.45 * rg)
    outl = np.concatenate((arc(0.0, 0.0, rg, -32.0, 212.0, 33 if few else 45), arc(-wc_ + 0.3 * rc, zc - 0.3 * rc, rc, 180.0, 270.0, 6 if few else 9),
                           arc(wc_ - 0.3 * rc, zc - 0.3 * rc, rc, 270.0, 360.0, 6 if few else 9)))
    w2 = s.block_w / 2.0
    inner = [0.0] if s.falls >= 4 else []
    for u in [-w2 + s.cheek_t / 2.0, w2 - s.cheek_t / 2.0] + inner:
        blk.add(ext_x(outl, u - s.cheek_t / 2.0, u + s.cheek_t / 2.0, smooth_deg=30.0).at(M))
    lo, hi = outl.min(axis=0), outl.max(axis=0)
    step = 0.5 * rg
    for k in range(int((hi[0] - lo[0] + hi[1] - lo[1]) / step) + 1):      # warning stripes: every other band, 1 mm
        q0 = lo[0] - (hi[1] - lo[1]) + k * step                           # on the cheeks' outer faces
        band = _clip(_clip(outl, (1.0, -1.0), q0 - lo[1]), (-1.0, 1.0), lo[1] - q0 - 0.5 * step)
        if len(band) >= 3:
            for u0 in (-w2 - 0.001, w2):
                blk.add(ext_x(band, u0, u0 + 0.001, smooth_deg=30.0).at(M), "rubber")
    for sg in (-1.0, 1.0):                                       # shaft ends with keeper plates, crosshead ends
        m = M @ T(sg * w2, 0.0, 0.0) @ (ALONG_X if sg > 0 else R("y", -90.0))
        blk.add(_cover(max(0.03, 2.6 * d), max(0.006, 0.4 * d), bolts=4).at(m), "steel")
        m = M @ T(sg * w2, 0.0, zc) @ (ALONG_X if sg > 0 else R("y", -90.0))
        blk.add(cyl(0.8 * rc, 0.0, 0.012, nc, chamfer=0.003).at(m), "steel")
    blk.add(cyl(1.5 * d, -w2, w2, nc).at(M @ ALONG_X), "steel")
    blk.add(cyl(rc, -w2, w2, nc).at(M @ T(0.0, 0.0, zc) @ ALONG_X), "steel")
    for ang in (-20.0, 55.0, 125.0, 200.0):                      # spacer bolts round the rim, clear of the ropes
        t = math.radians(ang)
        v, z = (rg - 0.012) * math.cos(t), (rg - 0.012) * math.sin(t)
        blk.add(tube(((-w2 - 0.004, v, z), (w2 + 0.004, v, z)), 0.006, 8 if few else 12).at(M), "steel")
        for sg in (-1.0, 1.0):
            blk.add(ngon(0.011, 6, 0.0, 0.008).at(M @ T(sg * w2, v, z) @ (ALONG_X if sg > 0 else R("y", -90.0))),
                    "steel")
    # the hook under the crosshead, on its nut
    hook, latch = _hook(a1, nh)
    zt = zc - rc - 0.3 * a1
    blk.add(hook.at(M @ T(0.0, 0.0, zt)), "hook")
    blk.add(latch.at(M @ T(0.0, 0.0, zt)), "steel")
    blk.add(cyl(0.42 * a1, zc + 0.7 * rc, zc + rc + 0.22 * a1, nc, chamfer=0.03 * a1).at(M), "steel")
    blk.add(lathe(((0.3 * a1, zt + 0.3 * a1), (0.5 * a1, zt + 0.3 * a1), (0.5 * a1, zc - 0.9 * rc),
                   (0.3 * a1, zc - 0.9 * rc)), nc).at(M), "hook")
    return [blk]


ROPE_SHORT = 0.2                        # the rope's own mesh is this much shorter than at the rig's zero, and its
ROPE_KEY = 10.0                         # shape key "Lower" takes the lower ends this far down (see ``rope_value``)


def rope_value(hoist: float) -> float:
    """The value of the rope's shape key "Lower" with the hook ``hoist`` m below its highest point – never a number
    near 0 (Blender 5.2.3 writes a driver's small result as 0)."""
    return (hoist + ROPE_SHORT) / ROPE_KEY


def _rope(c: Crane, s: Sizes) -> list:
    """The falls between the trolley and the block: straight ropes from the plane they hang from down to the
    block's sheave axis at the rig's zero. ``moves`` marks their lower ends: the Blender side takes those down with
    the hoist joint (a shape key), so every fall stays straight between its two ends."""
    M = _hoist_frame(s, c.girders == 1)
    rope = Piece("Hoist rope", "rope")
    r, n = s.rope_d / 2.0, 8
    th = np.linspace(0.0, 2.0 * math.pi, n, endpoint=False)
    ring_ = np.stack((r * np.cos(th), r * np.sin(th), np.zeros(n)), axis=1)
    j = np.arange(n)
    j1 = (j + 1) % n
    tri = np.concatenate((np.stack((j, n + j, n + j1), axis=1), np.stack((j, n + j1, j1), axis=1)))
    falls = reeving(s)
    for (ut, vt), (ub, vb) in falls:
        v = np.concatenate((ring_ + (ut, vt, s.z_rope), ring_ + (ub, vb, s.z_rope - s.block_gap)))
        rope.add(Mesh(v, tri, True).at(M))
    rope.moves = np.tile(np.concatenate((np.zeros(n, dtype=bool), np.ones(n, dtype=bool))), len(falls))
    return [rope]


def _pendant(c: Crane, s: Sizes) -> list:
    """The pendant: a control station on its cable, hanging from an arm on the bridge – outside everything the
    trolley takes along: beyond the walkway, beside a double girder, or (single girder: the hoist hangs under it)
    from an arm on the girder's top flange that reaches past the hoist."""
    half = c.span / 2.0
    y = _clamp(float(c.pendant_at), -1.0, 1.0) * (half - s.ec_w / 2.0 - 0.8)
    if s.walkway:
        xa = s.park + s.walk_out - 0.02
        x = s.park + s.walk_out + 0.12
        z0 = s.walk_z - 0.072                                    # (2 mm under the deck)
    elif c.girders == 2:
        xa = s.park + s.gauge / 2.0 + s.girder_bf / 2.0 - 0.03
        x = xa + 0.38
        z0 = s.z_gb + 0.05
    else:
        dwt, xp = s.t_wheel_d, s.girder_bl / 2.0 + 0.026
        gx, rt = 0.25 * dwt + 0.04, 0.035 + 0.12 * dwt
        reach = max(s.sheave_d / 2.0 + s.drum_d / 2.0 + s.r_flange + 0.04, xp + 0.03 + gx,
                    xp + 0.007 + gx / 2.0 + 1.3 * rt)            # the hoist's drum side and its travel drive
        xa = s.park + s.girder_bf / 2.0 - 0.03
        x = s.park + reach + 0.15
        z0 = s.z_gt
    z1 = min(1.25, s.z_gb - 1.0)
    pen = Piece("Pendant", "rubber")
    pen.add(box(xa, x + 0.03, y - 0.02, y + 0.02, z0, z0 + 0.04), "steel")
    pen.add(tube(((x, y, z0), (x, y, z1 + 0.34)), 0.011, 8))
    pen.add(tube(((x + 0.018, y, z0), (x + 0.018, y, z1 + 0.34)), 0.003, 5), "steel")
    pen.add(lathe(((0.0, z1 + 0.3), (0.03, z1 + 0.3), (0.012, z1 + 0.36), (0.0, z1 + 0.36)), 10).to(x, y, 0.0))
    pen.add(box(x - 0.04, x + 0.04, y - 0.035, y + 0.035, z1, z1 + 0.3, chamfer=0.008), "pendant")
    for i in range(6):
        zb = z1 + 0.04 + 0.036 * i
        pen.add(cyl(0.011, 0.0, 0.008, 10).at(T(x + 0.04, y, zb) @ ALONG_X), "rubber")
    pen.add(cyl(0.016, 0.0, 0.016, 12).at(T(x + 0.04, y, z1 + 0.265) @ ALONG_X), "red")
    return [pen]


def remote_place(c: Crane) -> tuple:
    """Where the radio remote's stand is, in the crane's frame: (x, y, the height of its shelf) – beside the start
    of the runway, 0.6 m inside the −y rail: behind the bridge's parking place, where the hook never comes (a jib's:
    on its pillar or on the wall under it)."""
    if c.kind in KINDS[1:]:
        return _kinds(c).remote_place(c)
    return 0.45, -(c.span / 2.0 - 0.6), 1.0


def _remote(c: Crane, s: Sizes) -> list:
    """Control "RADIO" with ``remote``: the hand-held remote (a belly box with two joysticks, an emergency stop and
    an aerial; an object of its own that the user may move – into a person's hands) on a stand with a shelf."""
    x, y, zs = remote_place(c)
    stand = Piece("Remote stand", "cabinet")
    stand.add(box(x - 0.12, x + 0.12, y - 0.12, y + 0.12, 0.0, 0.01, chamfer=0.003), "steel")
    stand.add(copies(bolt(0.012, 0.01), [T(x + ax * 0.09, y + ay * 0.09, 0.0) for ax in (-1, 1) for ay in (-1, 1)]),
              "steel")
    stand.add(box(x - 0.025, x + 0.025, y - 0.025, y + 0.025, 0.01, zs - 0.012, chamfer=0.004))
    stand.add(box(x - 0.15, x + 0.15, y - 0.1, y + 0.1, zs - 0.012, zs, chamfer=0.003))
    for sy in (-1.0, 1.0):                                       # the shelf's rim
        stand.add(box(x - 0.15, x + 0.15, y + sy * 0.1 - 0.004, y + sy * 0.1 + 0.004, zs, zs + 0.02))
    stand.add(box(x - 0.15, x - 0.142, y - 0.1, y + 0.1, zs, zs + 0.02))
    stand.add(box(x - 0.1, x - 0.02, y - 0.03, y + 0.03, zs - 0.07, zs - 0.012, chamfer=0.004), "rubber")   # charger
    return [stand, _hand_remote(x + 0.01, y, zs)]


def _hand_remote(x: float, y: float, zs: float) -> Piece:
    """The hand-held remote on a shelf at (x, y, zs), in its own frame: the middle of its underside, the joysticks up,
    the aerial at +x."""
    rem = Piece("Radio remote", "pendant", at=T(x, y, zs + 0.0005), loose=True)
    rem.add(box(-0.1, 0.1, -0.065, 0.065, 0.0, 0.06, chamfer=0.008))
    rem.add(box(-0.092, 0.092, -0.057, 0.057, 0.06, 0.064, chamfer=0.002), "rubber")
    for sy in (-1.0, 1.0):                                       # two joysticks in their bellows
        rem.add(lathe(((0.0, 0.064), (0.022, 0.064), (0.016, 0.074), (0.012, 0.084), (0.0, 0.084)), 12)
                .to(-0.02, sy * 0.032, 0.0), "rubber")
        rem.add(cyl(0.004, 0.084, 0.1, 8).to(-0.02, sy * 0.032, 0.0), "steel")
        rem.add(lathe(((0.0, 0.098), (0.009, 0.1), (0.011, 0.108), (0.007, 0.116), (0.0, 0.118)), 10,
                      smooth_deg=60.0).to(-0.02, sy * 0.032, 0.0), "rubber")
        rem.add(tube(((-0.08, sy * 0.065, 0.03), (-0.08, sy * 0.085, 0.03), (0.08, sy * 0.085, 0.03),
                      (0.08, sy * 0.065, 0.03)), 0.006, 8), "rubber")                    # a grip on either side
    rem.add(cyl(0.008, 0.064, 0.072, 12).to(0.045, 0.0, 0.0), "rubber")                  # the emergency stop
    rem.add(lathe(((0.0, 0.072), (0.016, 0.072), (0.016, 0.079), (0.01, 0.085), (0.0, 0.086)), 14,
                  smooth_deg=60.0).to(0.045, 0.0, 0.0), "red")
    for sy in (-0.036, 0.036):                                   # two push buttons
        rem.add(cyl(0.007, 0.064, 0.07, 10).to(0.06, sy, 0.0), "rubber")
    rem.add(cyl(0.005, 0.0, 0.03, 8).at(T(0.1, -0.04, 0.04) @ ALONG_X), "rubber")        # the aerial's stub
    return rem


GROUPS = ("runway", "bridge", "trolley", "hook", "rope", "pendant", "remote")
#: what each group hangs on (the Blender side makes the objects' tree from it)
ON = {"runway": "", "bridge": "runway", "trolley": "bridge", "hook": "trolley", "rope": "trolley",
      "pendant": "bridge", "remote": "runway"}


def parts(c: Crane) -> dict:
    """The crane's shapes at the rig's zero, in its own frame: {group: [Piece, …]} for the groups that move together –
    "runway" (stands still; left out with ``runway=False``), "bridge", "trolley", "hook" (the block and the hook),
    "rope" (the falls; see ``_rope``), "pendant" (control "PENDANT") and "remote" (control "RADIO" with ``remote``:
    the hand-held remote on its stand; its piece has ``at`` – it is an object of its own that the user may move)."""
    c = fitted(c)
    if c.kind in KINDS[1:]:
        return _kinds(c).parts(c)
    s = sizes(c)
    out = {}
    if c.runway:
        out["runway"] = _runway(c, s)
    out["bridge"] = _bridge(c, s)
    out["trolley"] = _monorail(c, s) if c.girders == 1 else _crab(c, s)
    out["hook"] = _block(c, s)
    out["rope"] = _rope(c, s)
    if c.control == "PENDANT":
        out["pendant"] = _pendant(c, s)
    elif c.remote:
        out["remote"] = _remote(c, s)
    return out


def triangles(c: Crane) -> int:
    """How many triangles the crane's shapes have."""
    return sum(p.triangles for ps in parts(c).values() for p in ps)
