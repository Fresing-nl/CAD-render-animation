"""Tables of railway track (task 0904a): rails, sleepers, kinds of track, uses, countries, turnouts. No Blender.

The numbers come from 0904p's findings (``tasks/0904/REF-track.md``, 25 Dec 2026; the links stand there). Each row says in
``source`` how sure its main sizes are: ``OPENED`` (the page or drawing was read), ``SEARCH`` (a search's extract) or
``ESTIMATE`` (our own; change it when a picture looks wrong). Another rail, sleeper, use or turnout is another row –
nothing else changes.

Metres, radians nowhere (angles of turnouts as 1 : n), speeds in km/h as they are written beside a track, cant in mm.
"""

from __future__ import annotations

from dataclasses import dataclass

OPENED = "opened (0904p)"
SEARCH = "from a search (0904p)"
ESTIMATE = "estimate (0904p)"


@dataclass(frozen=True)
class Rail:
    """A rail's outline in its main sizes (m); ``mass`` kg a metre. ``groove`` > 0: a grooved rail for streets."""
    id: str
    words: str
    height: float
    head: float
    foot: float
    web: float
    mass: float
    groove: float = 0.0
    source: str = ESTIMATE


RAILS = {r.id: r for r in (
    Rail("54E1", "54E1 (UIC 54), most tracks in the Netherlands", 0.159, 0.070, 0.140, 0.016, 54.77, source=OPENED),
    Rail("60E1", "60E1 (UIC 60), heavy and fast lines", 0.172, 0.072, 0.150, 0.0165, 60.21, source=OPENED),
    Rail("46E3", "46E3 (NP 46), older Dutch tracks and yards", 0.142, 0.0737, 0.120, 0.014, 46.66, source=OPENED),
    Rail("49E1", "49E1 (S 49), side lines and yards in Germany", 0.149, 0.067, 0.125, 0.014, 49.39, source=OPENED),
    Rail("54E4", "54E4 (S 54), side lines in Germany", 0.154, 0.067, 0.125, 0.016, 54.31, source=OPENED),
    Rail("50E2", "50E2, Belgium", 0.151, 0.072, 0.140, 0.015, 49.97, source=OPENED),
    Rail("50E6", "50E6 (U 50), France", 0.153, 0.065, 0.140, 0.0155, 50.90, source=OPENED),
    Rail("56E1", "56E1 (BS 113A), United Kingdom", 0.15875, 0.06985, 0.140, 0.020, 56.30, source=OPENED),
    Rail("45E1", "45E1 (BS 90A), sidings in the United Kingdom", 0.1428, 0.0666, 0.127, 0.0138, 45.10, source=OPENED),
    Rail("115RE", "115RE, branch lines and yards in the United States", 0.1683, 0.069, 0.1397, 0.0159, 56.9, source=OPENED),
    Rail("136RE", "136RE, main lines in the United States", 0.1857, 0.0738, 0.1524, 0.0175, 67.49, source=OPENED),
    Rail("60R2", "60R2 (Ri 60N), grooved rail for trams", 0.180, 0.0558, 0.180, 0.012, 59.75, 0.0363, source=OPENED),
    Rail("59R2", "59R2 (Ri 59N), grooved rail for bends and paving", 0.180, 0.0558, 0.180, 0.012, 58.20, 0.0424,
         source=OPENED),
    Rail("17", "Light rail, 17 kg a metre, narrow gauge", 0.076, 0.043, 0.076, 0.009, 17.4),
    Rail("A100", "A100, crane rail", 0.095, 0.100, 0.200, 0.060, 74.3, source=OPENED),
    Rail("A120", "A120, crane rail", 0.105, 0.120, 0.220, 0.072, 100.0, source=OPENED),
    # task 0904h
    Rail("50E3", "50E3 (BV 50), Sweden", 0.155, 0.070, 0.133, 0.014, 50.02),
    Rail("JP60", "JIS 60 kg, main lines in Japan", 0.174, 0.065, 0.145, 0.0165, 60.8, source=SEARCH),
    Rail("JP50N", "JIS 50 kg N, side lines in Japan", 0.153, 0.065, 0.127, 0.015, 50.4, source=SEARCH),
)}


@dataclass(frozen=True)
class Sleeper:
    """``long`` x ``wide`` x ``high`` at the rail (m). ``blocks`` 2 = two blocks with a bar. ``long`` 0: no sleepers."""
    id: str
    words: str
    long: float
    wide: float
    high: float
    blocks: int = 1
    source: str = ESTIMATE


SLEEPERS = {s.id: s for s in (
    Sleeper("nl_concrete", "Concrete, the Netherlands (NS 90)", 2.52, 0.30, 0.175, source=OPENED),
    Sleeper("nl_plate", "Concrete with a steel plate, the Netherlands", 2.50, 0.30, 0.200, source=OPENED),
    Sleeper("de_concrete", "Concrete, Germany (B 70)", 2.60, 0.30, 0.214, source=SEARCH),
    Sleeper("uk_concrete", "Concrete, United Kingdom", 2.50, 0.285, 0.200),
    Sleeper("us_concrete", "Concrete, United States", 2.59, 0.280, 0.230, source=SEARCH),
    Sleeper("plain", "Concrete, plain box", 2.60, 0.30, 0.200),
    Sleeper("two_block", "Concrete, two blocks with a steel bar", 2.25, 0.29, 0.220, 2),
    Sleeper("timber", "Hardwood", 2.60, 0.25, 0.150),
    Sleeper("us_timber", "Timber, United States", 2.59, 0.230, 0.180, source=SEARCH),
    Sleeper("steel", "Steel trough", 2.50, 0.24, 0.090),
    Sleeper("metre_timber", "Timber, metre gauge", 1.90, 0.24, 0.150),
    Sleeper("narrow", "Timber, narrow gauge", 1.22, 0.15, 0.100, source=OPENED),
    Sleeper("none", "None (slab, street or bridge)", 0.0, 0.0, 0.0),
    Sleeper("se_concrete", "Concrete, Sweden", 2.50, 0.30, 0.220),
    Sleeper("jp_concrete", "Concrete, Japan, 1,067 mm", 2.00, 0.24, 0.170),
    Sleeper("jp_timber", "Timber, Japan, 1,067 mm", 2.10, 0.20, 0.140),
    Sleeper("heavy_concrete", "Concrete, heavy trains", 2.60, 0.29, 0.240),
)}
SAWN = ("timber", "us_timber", "metre_timber", "narrow", "jp_timber")         # sleepers of wood


@dataclass(frozen=True)
class TrackType:
    """A kind of track: what lies there. ``bed`` "ballast" | "slab" | "street" (the paving is level with the rails).
    ``gauge`` is measured ``GAUGE_DEPTH`` under the rail's top; ``gauge2`` > 0: a third rail for a second gauge."""
    id: str
    words: str
    rail: str
    sleeper: str
    spacing: float              # m from sleeper to sleeper
    fastening: str              # "w_clip" | "e_clip" | "blade_clip" | "plate" | "spike" | "tie bar" | "clamp"
    bed: str = "ballast"
    gauge: float = 1.435
    gauge2: float = 0.0
    lean: int = 40              # the rails lean inwards 1 : lean (0 = upright)
    ballast: float = 0.30       # m of ballast under the sleeper
    shoulder: float = 0.40      # m of ballast beyond the sleeper's end
    age: str = "used"           # "new" | "used" | "old" (0904b's looks)
    source: str = ESTIMATE


TYPES = {t.id: t for t in (
    TrackType("nl_main", "Main line, Netherlands", "54E1", "nl_concrete", 0.60, "w_clip", shoulder=0.45, source=OPENED),
    TrackType("nl_two_block", "Main line 1970 – 1990, Netherlands, two-block sleepers", "54E1", "two_block", 0.60,
              "blade_clip", source=OPENED),
    TrackType("nl_yard", "Yard or port track, Netherlands, concrete", "54E1", "nl_concrete", 0.60, "w_clip",
              ballast=0.20, shoulder=0.25, source=OPENED),
    TrackType("nl_yard_timber", "Older yard track, Netherlands, hardwood", "46E3", "timber", 0.75, "plate", lean=20,
              ballast=0.20, shoulder=0.25, age="old", source=OPENED),
    TrackType("factory", "Factory track on hardwood", "46E3", "timber", 0.75, "plate", lean=20, ballast=0.15,
              shoulder=0.25, age="old"),
    TrackType("de_main", "Main line, Germany", "60E1", "de_concrete", 0.60, "w_clip", shoulder=0.45, source=SEARCH),
    TrackType("de_side", "Side line or yard, Germany, timber", "49E1", "timber", 0.65, "plate", ballast=0.25),
    TrackType("de_steel", "Side line or yard, Germany, steel sleepers", "49E1", "steel", 0.65, "plate", ballast=0.20,
              shoulder=0.30, age="old"),
    TrackType("be_main", "Main line, Belgium", "60E1", "plain", 0.60, "e_clip", lean=20, source=OPENED),
    TrackType("be_side", "Side line or yard, Belgium", "50E2", "timber", 0.60, "plate", lean=20),
    TrackType("france_main", "Main line, France", "60E1", "two_block", 0.60, "blade_clip", lean=20, shoulder=0.45),
    TrackType("france_side", "Side line or yard, France", "50E6", "timber", 0.60, "plate", lean=20),
    TrackType("uk_main", "Main line, United Kingdom", "56E1", "uk_concrete", 0.65, "e_clip", lean=20, shoulder=0.38,
              source=OPENED),
    TrackType("uk_siding", "Siding, United Kingdom, timber", "56E1", "timber", 0.70, "spike", lean=20, ballast=0.20,
              shoulder=0.30, age="old"),
    TrackType("us_main", "Main line, United States", "136RE", "us_timber", 0.495, "spike", shoulder=0.30, source=SEARCH),
    TrackType("us_concrete", "Main line, United States, concrete", "136RE", "us_concrete", 0.61, "e_clip", shoulder=0.30,
              source=SEARCH),
    TrackType("us_yard", "Yard track, United States", "115RE", "us_timber", 0.53, "spike", ballast=0.20, shoulder=0.15,
              age="old"),
    TrackType("plain", "Plain track", "54E1", "plain", 0.60, "w_clip"),
    TrackType("slab", "Slab track", "60E1", "none", 0.65, "w_clip", "slab", ballast=0.0, shoulder=0.0, age="new"),
    TrackType("cast_in", "Rail cast into a slab (quays, crossings, bridges)", "54E1", "none", 0.60, "cast in", "street", lean=0,
              ballast=0.0, shoulder=0.0),
    TrackType("port_paved", "Port track in paving, grooved rail", "59R2", "none", 1.50, "tie bar", "street", lean=0,
              ballast=0.0, shoulder=0.0),
    TrackType("tram_street", "Tram track in the street", "60R2", "none", 1.50, "tie bar", "street", lean=0, ballast=0.0,
              shoulder=0.0),
    TrackType("tram_ballast", "Tram track on its own bed", "49E1", "de_concrete", 0.65, "w_clip", ballast=0.20,
              shoulder=0.25),
    TrackType("metro", "Metro, on a slab", "54E1", "none", 0.70, "e_clip", "slab", ballast=0.0, shoulder=0.0),
    TrackType("metre", "Metre gauge on timber", "46E3", "metre_timber", 0.65, "plate", gauge=1.0, ballast=0.20,
              shoulder=0.25, age="old"),
    TrackType("gauge_1520", "Broad gauge, 1,520 mm (Finland, the Baltic states and further east)", "60E1", "plain", 0.60, "w_clip",
              gauge=1.52),
    TrackType("gauge_1600", "Broad gauge, 1,600 mm (Ireland, parts of Australia and Brazil)", "54E1", "plain", 0.60, "e_clip",
              gauge=1.6),
    TrackType("gauge_1668", "Broad gauge, 1,668 mm (Spain and Portugal)", "54E1", "plain", 0.60, "w_clip", gauge=1.668),
    TrackType("gauge_1676", "Broad gauge, 1,676 mm (India, Argentina)", "60E1", "plain", 0.60, "e_clip", gauge=1.676),
    TrackType("gauge_1067", "Narrow gauge, 1,067 mm (Japan, southern Africa, parts of Australia)", "46E3", "metre_timber", 0.65,
              "plate", gauge=1.067, ballast=0.25, shoulder=0.30),
    TrackType("gauge_760", "Narrow gauge, 760 mm", "46E3", "metre_timber", 0.65, "plate", gauge=0.76, ballast=0.20,
              shoulder=0.25, age="old"),
    TrackType("narrow", "Narrow gauge, 600 mm, works track", "17", "narrow", 0.75, "spike", gauge=0.6, ballast=0.10,
              shoulder=0.15, age="old", source=OPENED),
    TrackType("two_gauges", "Two gauges in one track, 1,435 and 1,000 mm", "49E1", "timber", 0.65, "plate", gauge2=1.0,
              ballast=0.25, shoulder=0.30),
    TrackType("crane", "Crane rail in paving", "A100", "none", 0.60, "clamp", "street", lean=0, ballast=0.0,
              shoulder=0.0),
    # task 0904h: other parts of the world
    TrackType("se_main", "Main line, Sweden, Norway, Denmark", "60E1", "se_concrete", 0.60, "e_clip", lean=30),
    TrackType("se_side", "Side line or yard, Sweden, Norway, Denmark, timber", "50E3", "timber", 0.65, "plate", lean=30, ballast=0.25,
              shoulder=0.30),
    TrackType("us_street", "Track in the street, United States, plain rail", "115RE", "none", 1.50, "tie bar", "street", lean=0, ballast=0.0,
              shoulder=0.0),
    TrackType("jp_main", "Main line, Japan, 1,067 mm", "JP60", "jp_concrete", 0.60, "blade_clip", gauge=1.067, ballast=0.25),
    TrackType("jp_side", "Side line or yard, Japan, 1,067 mm, timber", "JP50N", "jp_timber", 0.66, "spike", gauge=1.067, ballast=0.20,
              shoulder=0.30, age="old"),
    TrackType("jp_street", "Tram track in the street, Japan, 1,067 mm, plain rail", "JP50N", "none", 1.50, "tie bar", "street", gauge=1.067,
              lean=0, ballast=0.0, shoulder=0.0),
    TrackType("desert_main", "Desert line", "60E1", "heavy_concrete", 0.60, "e_clip", lean=20, shoulder=0.45),
    TrackType("haul_main", "Heavy-haul line (ore and coal trains)", "136RE", "heavy_concrete", 0.60, "e_clip", lean=20, ballast=0.35,
              shoulder=0.45, source=SEARCH),
)}
GAUGE_DEPTH = 0.014         # m under the rail's top


@dataclass(frozen=True)
class Use:
    """What a track is for: how it runs. ``turnout`` = the row a new turnout gets."""
    id: str
    words: str
    speed: float                # km/h
    r_min: float                # m: tighter is said in words
    r_usual: float              # what a clicked corner gets when there is room
    slope: float                # the steepest, as a share (0.0125 = 12.5 per mille)
    r_height: float             # m: a change of slope is rounded with this radius
    cant: bool                  # leans in bends
    straight: float             # m of straight between two bends the other way round, wanted when tight
    apart: float                # m from track to track
    turnout: str                # … where the country's row does not say another one (``usual_points``)
    source: str = ESTIMATE


# (radii, slopes and cant: REF-track.md part 4, what lies there; the turnouts, rounding and straights are estimates.
# A works-railway rule asks a wagon's length – 20 m – of straight between two bends in sidings; the usual ladder of 1:9
# turnouts has less, so in yards only what is under 6 m is said.)
USES = {u.id: u for u in (
    Use("high_speed", "High-speed line", 300.0, 4000.0, 5500.0, 0.035, 20000.0, True, 60.0, 4.50, "1:18.5", OPENED),
    Use("main", "Main line", 140.0, 1000.0, 1500.0, 0.010, 8000.0, True, 30.0, 4.00, "1:14", OPENED),
    Use("side", "Side line", 80.0, 300.0, 500.0, 0.012, 3000.0, True, 20.0, 4.00, "1:9", OPENED),
    Use("yard", "Yard", 40.0, 180.0, 300.0, 0.0025, 2000.0, False, 6.0, 4.50, "1:9", OPENED),
    Use("port", "Port track", 25.0, 150.0, 200.0, 0.005, 2000.0, False, 6.0, 4.50, "1:9", OPENED),
    Use("industry", "Factory track", 15.0, 100.0, 150.0, 0.005, 1000.0, False, 6.0, 4.50, "1:7"),
    Use("mountain", "Mountain railway", 40.0, 45.0, 80.0, 0.070, 1000.0, True, 10.0, 4.00, "1:7"),
    Use("rack", "Rack railway", 20.0, 80.0, 120.0, 0.480, 300.0, False, 6.0, 4.00, "1:7"),
    Use("metro", "Metro", 80.0, 150.0, 300.0, 0.040, 2000.0, True, 10.0, 3.70, "1:9"),
    Use("tram", "Tram", 50.0, 18.0, 50.0, 0.080, 500.0, False, 0.0, 3.00, "tram 50"),
)}
CANT_MAX = 150              # mm
CANT_SHORT = 100            # mm of cant that may be missing at the line's speed before it is said
CANT_BASE = 11.8            # mm = 11.8 V^2 / R: nobody is pushed aside (V km/h, R m, rails 1.5 m apart)
CANT_USUAL = 7.1            # what is really built, for trains of different speeds
CANT_STEP = 5               # mm: built in steps
RAMP = 10.0                 # a cant ramp is at least RAMP x V x cant (m, km/h, m) …
RAMP_LEAST = 400.0          # … and never steeper than 1 : RAMP_LEAST


@dataclass(frozen=True)
class Country:
    """One row of values; ``types`` = use -> kind of track: **the usual one, a guess where no source says it**."""
    id: str
    words: str
    types: tuple                # ((use, type), …)
    drive: str = "right"        # which track of two a train takes
    turnouts: tuple = ()        # ((use, row), …) where another one is usual than in ``USES``
    source: str = ESTIMATE

    def type_of(self, use: str) -> str:
        return dict(self.types).get(use, "plain")


def _types(**kw):
    base = {"high_speed": "slab", "main": "plain", "side": "plain", "yard": "plain", "port": "port_paved",
            "industry": "factory", "metro": "metro", "tram": "tram_street"}
    return tuple(sorted({**base, **kw}.items()))


_NORTH = dict(high_speed="se_main", main="se_main", side="se_main", yard="se_side", port="se_side", industry="se_side")
COUNTRIES = {c.id: c for c in (
    Country("NL", "Netherlands", _types(main="nl_main", side="nl_main", yard="nl_yard", port="nl_yard"), "right",
            (("industry", "NL 1:7"), ("main", "NL 1:15"), ("port", "NL 1:9"), ("side", "NL 1:9"), ("yard", "NL 1:9")),
            OPENED),
    Country("DE", "Germany", _types(main="de_main", side="de_side", yard="de_side", port="de_side"), "right", (), SEARCH),
    Country("BE", "Belgium", _types(high_speed="be_main", main="be_main", side="be_side", yard="be_side",
                                    port="be_side"), "left"),
    Country("FR", "France", _types(high_speed="france_main", main="france_main", side="france_side", yard="france_side",
                                   port="france_side"), "left"),
    Country("GB", "United Kingdom", _types(high_speed="uk_main", main="uk_main", side="uk_main", yard="uk_siding",
                                           port="uk_siding", industry="uk_siding"), "left",
            (("industry", "UK 1:7"), ("main", "UK 1:10.75"), ("port", "UK 1:8"), ("side", "UK 1:9.25"),
             ("yard", "UK 1:8")), OPENED),
    Country("US", "United States", _types(high_speed="us_concrete", main="us_main", side="us_main", yard="us_yard",
                                          port="us_yard", industry="us_yard", tram="us_street"), "right",
            (("industry", "US 8"), ("main", "US 20"), ("port", "US 8"), ("side", "US 10"), ("yard", "US 8")), SEARCH),
    Country("", "Plain", _types()),
    # task 0904h. Norway and Denmark lay what Sweden lays (a guess), but run on the right
    Country("SE", "Sweden", _types(**_NORTH), "left"),
    Country("NO", "Norway", _types(**_NORTH), "right"),
    Country("DK", "Denmark", _types(**_NORTH), "right"),
    Country("JP", "Japan", _types(main="jp_main", side="jp_main", yard="jp_side", port="jp_side", industry="jp_side", tram="jp_street"), "left",
            (("main", "1:12"),)),
    Country("XD", "Desert line", _types(**{u: "desert_main" for u in ("high_speed", "main", "side", "yard", "port", "industry")})),
    Country("XH", "Heavy-haul line", _types(**{u: "haul_main" for u in ("main", "side", "yard", "port", "industry")}), "right",
            (("main", "haul 1:20"), ("side", "1:12"))),
)}


# --------------------------------------------------------------------------------------------------------------------
# turnouts and crossings
# --------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Points:
    """A turnout or crossing as a row. ``shape``:

    - "simple": one track leaves another; laid along a bent track it is the curved one (either way);
    - "wye": both leave, each half as sharp; "three_way": one to either side, the second ``shift`` m further;
    - "diamond": two tracks cross; "single_slip" / "double_slip": and a train can change over in it;
    - "gauntlet": two tracks slid into each other, no blades; "expansion": a joint where a long rail can grow and shrink;
    - "table" (turntable) and "traverser"; "derailer"; "buffer".

    ``n``: the angle 1 : n where the tracks part (at the frog, and after it). ``r``: the branch's radius. ``long``: from
    where it begins to its last joint on the straight track; 0 = until the bend has reached the angle.
    ``front``: m from where it begins to the blades' tips. ``blade``: their length. ``throw``: m the tips move; ``time``:
    s they take. ``check``: a check rail's length, ``groove`` its distance from the rail."""
    id: str
    words: str
    shape: str = "simple"
    n: float = 9.0
    r: float = 190.0
    long: float = 0.0
    front: float = 1.0
    blade: float = 9.0
    throw: float = 0.12
    time: float = 4.0
    check: float = 3.6
    groove: float = 0.041
    shift: float = 0.0
    sleepers: str = "timber"
    street: bool = False        # lies in paving: no long sleepers, no lantern
    nose: bool = False          # its frog's point moves with the blades and closes the gap (fast lines): no check rails
    source: str = ESTIMATE


POINTS = {p.id: p for p in (
    # the Netherlands: radii measured in the open map layers; ``long`` = to the last joint (the drawn lengths there count
    # the lead and the long sleepers too)
    Points("NL 1:9", "Turnout 1 : 9, radius 195 m (Netherlands)", n=9.0, r=195.0, long=27.4, blade=9.5, time=3.0, source=OPENED),
    Points("NL 1:15", "Turnout 1 : 15, radius 725 m (Netherlands)", n=15.0, r=725.0, long=51.0, blade=16.0, check=5.0,
           sleepers="concrete", source=OPENED),
    Points("NL 1:7", "Turnout 1 : 7, radius 195 m (Netherlands)", n=7.0, r=195.0, long=28.0, blade=9.0, check=3.0, time=3.0,
           source=OPENED),
    Points("NL 1:12", "Turnout 1 : 12, radius 465 m (Netherlands)", n=12.0, r=465.0, long=40.2, blade=13.0, check=4.5,
           source=OPENED),
    Points("NL 1:18.5", "Turnout 1 : 18.5, radius 760 m (Netherlands)", n=18.5, r=760.0, long=53.0, blade=17.0, check=6.0,
           sleepers="concrete", source=OPENED),
    Points("NL 1:34.7", "Turnout 1 : 34.7, radius 2,300 m (Netherlands, fast)", n=34.7, r=2300.0, long=90.0, blade=30.0,
           check=0.0, groove=0.07, time=6.0, sleepers="concrete", nose=True, source=OPENED),
    # Germany; Belgium and France alike (a guess)
    Points("1:4.5", "Turnout 1 : 4.5, radius 50 m (narrow yards)", n=4.5, r=50.0, blade=4.0, check=2.4),
    Points("1:7", "Turnout 1 : 7, radius 140 m", n=7.0, r=140.0, blade=7.0, check=3.0),
    Points("1:9", "Turnout 1 : 9, radius 190 m", n=9.0, r=190.0, long=27.138, blade=9.5, source=SEARCH),
    Points("1:9 300", "Turnout 1 : 9, radius 300 m", n=9.0, r=300.0, long=33.23, blade=11.0, source=SEARCH),
    Points("1:12", "Turnout 1 : 12, radius 500 m", n=12.0, r=500.0, long=41.594, blade=14.0, check=4.5, source=SEARCH),
    Points("1:14", "Turnout 1 : 14, radius 760 m", n=14.0, r=760.0, long=54.2, blade=17.0, check=5.0, time=5.5,
           sleepers="concrete", source=SEARCH),
    Points("1:18.5", "Turnout 1 : 18.5, radius 1,200 m", n=18.5, r=1200.0, long=64.818, blade=22.0, check=6.0, time=6.0,
           sleepers="concrete", source=SEARCH),
    Points("1:26.5", "Turnout 1 : 26.5, radius 2,500 m", n=26.5, r=2500.0, long=94.306, blade=32.0, check=0.0,
           groove=0.07, time=6.0, sleepers="concrete", nose=True),
    # United Kingdom (works and sidings)
    Points("UK 1:7", "Turnout A, 1 : 7, radius 141 m (United Kingdom)", n=7.0, r=141.0, long=23.0, blade=7.32, throw=0.11,
           check=3.0, source=OPENED),
    Points("UK 1:8", "Turnout B, 1 : 8, radius 184 m (United Kingdom)", n=8.0, r=184.0, long=26.5, blade=8.74, throw=0.11,
           source=OPENED),
    Points("UK 1:9.25", "Turnout C, 1 : 9.25, radius 246 m (United Kingdom)", n=9.25, r=246.0, long=30.5, blade=11.92,
           throw=0.11, source=OPENED),
    Points("UK 1:10.75", "Turnout D, 1 : 10.75, radius 332 m (United Kingdom)", n=10.75, r=332.0, long=36.0, blade=12.44,
           throw=0.11, check=4.5, source=OPENED),
    # United States
    Points("US 8", "Turnout No. 8 (United States, yards)", n=8.0, r=150.0, blade=5.0, throw=0.121, time=1.0),
    Points("US 10", "Turnout No. 10 (United States)", n=10.0, r=240.0, blade=5.8, throw=0.121),
    Points("US 20", "Turnout No. 20 (United States, main lines)", n=20.0, r=945.0, blade=11.9, throw=0.121, check=6.0,
           source=SEARCH),
    # heavy trains (task 0904h: 1 : 20 with a moving point from a search, its radius a guess)
    Points("haul 1:20", "Turnout 1 : 20, radius 1,200 m (ore and coal trains)", n=20.0, r=1200.0, blade=24.0, check=0.0, groove=0.07, time=6.0,
           sleepers="concrete", nose=True, source=SEARCH),
    # trams
    Points("tram 25", "Tram turnout, radius 25 m", n=3.2, r=25.0, front=0.3, blade=3.0, throw=0.05, time=1.0, check=0.0,
           groove=0.036, street=True, source=SEARCH),
    Points("tram 50", "Tram turnout, radius 50 m", n=4.5, r=50.0, front=0.3, blade=4.0, throw=0.05, time=1.0, check=0.0,
           groove=0.036, street=True, source=SEARCH),
    Points("tram 100", "Tram turnout, radius 100 m", n=6.0, r=100.0, front=0.3, blade=5.0, throw=0.05, time=1.0, check=0.0,
           groove=0.036, street=True, source=SEARCH),
    # more ways in one
    Points("wye 1:9", "Turnout with two bent ways (wye), 1 : 9", "wye", n=9.0, r=195.0, long=27.4, blade=9.5, source=OPENED),
    Points("wye 1:15", "Turnout with two bent ways (wye), 1 : 15", "wye", n=15.0, r=725.0, long=51.0, blade=16.0, check=5.0,
           sleepers="concrete", source=OPENED),
    Points("three-way", "Three-way turnout, 1 : 9", "three_way", n=9.0, r=190.0, long=27.138, shift=6.0, blade=9.0),
    Points("diamond 1:9", "Crossing 1 : 9", "diamond", n=9.0, r=0.0, long=33.23, blade=0.0, source=OPENED),
    Points("diamond 1:4.5", "Crossing 1 : 4.5", "diamond", n=4.5, r=0.0, long=18.0, blade=0.0, source=OPENED),
    Points("diamond", "Crossing at any angle", "diamond", n=0.0, r=0.0, blade=0.0),
    Points("single slip 1:9", "Single slip 1 : 9", "single_slip", n=9.0, r=204.0, long=33.23, blade=7.0, source=OPENED),
    Points("double slip 1:9", "Double slip 1 : 9", "double_slip", n=9.0, r=204.0, long=33.23, blade=7.0, source=OPENED),
    Points("turntable", "Turntable, 20 m", "table", n=0.0, r=0.0, long=20.0, blade=0.0, time=60.0, source=OPENED),
    Points("traverser", "Traverser, 20 m", "traverser", n=0.0, r=0.0, long=20.0, blade=0.0, time=60.0),
    Points("gauntlet", "Two tracks slid into each other (gauntlet track)", "gauntlet", n=0.0, r=0.0, blade=0.0),
    Points("expansion", "Expansion joint", "expansion", n=0.0, r=0.0, long=7.2, blade=0.0, check=0.0),
    Points("derailer", "Derailer", "derailer", n=0.0, r=0.0, long=0.0, blade=0.0, time=1.0),
    Points("buffer", "Buffer stop", "buffer", n=0.0, r=0.0, long=0.0, blade=0.0, source=OPENED),
)}
LATER = {"two gauges turnout": "a turnout where two gauges part"}


def usual_points(use: str, country: str = "") -> str:
    """The turnout usually laid there: the country's row, else the use's."""
    return dict(COUNTRIES[country].turnouts).get(use, USES[use].turnout) if country in COUNTRIES else USES[use].turnout


def nearest_points(n: float, shape: str = "simple", street: bool = False) -> str:
    """The row whose angle is the nearest to 1 : ``n``."""
    rows = [p for p in POINTS.values() if p.shape == shape and p.n and p.street == street]
    return min(rows, key=lambda p: (abs(1.0 / p.n - 1.0 / max(n, 0.1)), p.r)).id


def need(table: dict, name: str, what: str):
    row = table.get(name) if isinstance(name, str) else None
    if row is None:
        from .rail_line import RailError
        raise RailError(f"There is no {what} '{name}' (one of {', '.join(k or 'plain' for k in table)})")
    return row


def cant_for(r: float, speed: float) -> int:
    """The cant usually built (mm) in a bend of ``r`` at ``speed`` km/h: steps of 5 mm, under ``CANT_MAX``; none in a
    bend that hardly needs any; in a tight one never more than stands safely ((R - 50) / 1.5)."""
    d = CANT_USUAL * speed * speed / max(r, 1.0)
    d = min(d, CANT_MAX, max((r - 50.0) / 1.5, 0.0))
    d = CANT_STEP * int(d / CANT_STEP + 0.5)
    return d if d >= 20 else 0


def ramp_for(speed: float, cant: float, r: float = 0.0) -> float:
    """The transition a cant (mm) or, without any, a bend needs at ``speed`` km/h, in whole metres."""
    a = max(RAMP * speed * cant / 1000.0, RAMP_LEAST * cant / 1000.0)
    if r > 0:
        short = max(CANT_BASE * speed * speed / r - cant, 0.0)            # the push that comes on along it
        a = max(a, 4.0 * speed * short / 1000.0 if short > 40.0 else 0.0)
    return float(int(a + 0.999999))
