"""The numbers an interchange is worked out from, each with where it was read (task 0629f). No Blender, nothing saved.

Read at their source on 29 / 30 Dec 2026 unless a line says otherwise:

- **Exit and entry lanes** (``LANES``): NOA (Rijkswaterstaat 2007) 3-5 and 3-9 (task 0629e).
- **Speed on a slip road** (``LINK``, ``SLIP_SPEED``): DMRB CD 122 v1.1.1 table 5.4 – mainline 120 rural: link 85, slip road 70;
  100 and 85 urban: 70 and 60 km/h.
- **Radius for a speed** (``radius``): R = V² / 127 (e + f), AASHTO's formula, e = 7 %; f from the two values of Iowa DOT's
  table 2B (0.14 at 80 km/h, 0.08 at 129 km/h), a straight line through them. CD 109's own table could not be opened.
- **Loops** at least 75 m on a motorway: CD 122 5.10. **Steepest** 6 %: CD 122 5.7; NOA asks for 3-4 %, 5-7 % on structures.
- **A slip road that splits**: taper 75 m, nose 40 m (1 : 12): CD 122 table 3.38.
- **Free height over a motorway** (``CLEAR``): GB 5.30 m (TD 27/96 table 8, new bridges; its successor CD 127 could not be
  opened) · DE 4.70 m (planning papers of Bavaria's road office; RAA not opened) · FR 4.85 m with lamps or signs (CETU note 18)
  · US 16 ft = 4.90 m (FHWA, Interstate) · NL: ROA could not be opened, so the app's own 5.50 m stays, as without a country.
- **… over a railway with an overhead line**: 7.40 m over the rails for 25 kV (US, 23 CFR 646 B appendix); the Dutch and the
  German rule could not be opened, so every country takes it. **… over a waterway**: 9.10 m, class Va / four layers of
  containers (Richtlijnen Vaarwegen 2020).
- **A deck's depth** (``depth``): 0.040 x the span, steel and concrete together, 0.032 x where it runs on over piers (AASHTO table 2.5.2.6.3-1 in Iowa DOT's manual),
  and 0.16 m of asphalt; 1.2 m at least.
- **A slip road across** (``ACROSS``: m of asphalt beside its lane, from the traffic's edge of the line, the line included). Read at
  the source: **GB** CD 127 v1.0.1 figure 2.1.1N1b (MG1A, IL1B): hard strip 0.70 left of the traffic, hard shoulder 3.30; table 2.24: a barrier
  0.60 behind them, 1.20 from the line on the side without a shoulder. **NL** ROA-Dwarsprofielen (Rijkswaterstaat, March 1993; the 2019
  edition could not be opened) 4.3.2-4.3.4: line 0.20 + strip 0.60 (0.30 at 90 km/h, but the European agreement it quotes asks for 0.70
  with the line), shoulder 3.25 + line 0.20, which ends 50 m before a junction; 1.00 from the lane to a wall or a railing. From extracts of
  a search, the page itself could not be opened: **DE** RAA Q 1: 6.00 = a lane of 4.50 + 0.75 on both sides (so 1.65 right of this app's lane),
  a barrier 0.50 from the asphalt (RPS 2009) · **FR** ICTAAL 2015, one lane at 90 / 70 km/h: 0.75 / 0.50 left, 2.50 / 2.00 right · **US**
  Wyoming DOT 7-05: 4 ft left, 8 ft right over 400 vehicles a day; a barrier 2 ft off the shoulder (Iowa DOT 8C-2).
  Without a country: the Dutch ones.
- **A railway below** is measured from its rails' tops, and these lie ``RAIL_UP`` over the ground a track is laid on."""

from __future__ import annotations

LANES = {120: (100.0, 150.0, 250.0, 100.0), 100: (90.0, 110.0, 200.0, 90.0), 80: (70.0, 80.0, 155.0, 80.0)}
#        km/h: exit taper, exit lane, entry lane, entry taper (m)
LINK = {120: 85, 100: 70, 80: 70}          # km/h on a road from motorway to motorway
SLIP_SPEED = {120: 70, 100: 60, 80: 60}    # … on a slip road to an ordinary road
R_LOOP = 75.0
GRADE, GRADE_MAX = 0.04, 0.06
FORK = 75.0                                # m: the taper where a slip road splits or two come together
HEAD = 5.5                                 # m free without a country, and where the rule was not found
CLEAR = {"road": {"GB": 5.30, "DE": 4.70, "FR": 4.85, "US": 4.90}, "rail": {}, "water": {}}
LEAST = {"road": HEAD, "rail": 7.4, "water": 9.1}
BELOW = {"road": "Traffic", "rail": "A railway with overhead line", "water": "A waterway"}
ACROSS = {"GB": (0.70, 3.30), "NL": (0.80, 3.45), "DE": (0.75, 2.00), "FR": (0.75, 2.00), "US": (1.22, 2.44)}
LINE = 0.3                                 # m: the line at the slip road's inner edge, inside its 3.6 m
RAIL_UP = {"rail": 0.75}                   # m from the ground to the rails' tops: the thickest bed there is (``rail_make.lift``: 0.73)
TRAIN = 1.7                                # m beside a track's middle where nothing may hang lower
TRACK_ROOM = 2.5                           # m from a track's middle to a pier at least (its level strip where that is wider)
JOINT = 0.2                                # m from the free height to the deck: the road's crossfall and its layers
UP_MAX = 14.0


def friction(speed: float) -> float:
    return 0.14 - (speed - 80.0) * 0.06 / 49.0


def radius(speed: float) -> float:
    """The tightest bend (m) for ``speed`` km/h, in whole 5 m."""
    return 5.0 * round(speed * speed / (127.0 * (0.07 + friction(speed))) / 5.0)


def clear(country: str, below: str = "road") -> float:
    """m free under a bridge."""
    return CLEAR[below].get(country, LEAST[below])


def across(country: str) -> tuple:
    """m from a slip road's inner lane edge out to the asphalt's edge there, and from its other lane edge to the other one."""
    a, b = ACROSS.get(country, ACROSS["NL"])
    return round(a - LINE, 3), b


def span_of(depth_: float) -> float:
    """The longest span a deck of this depth carries where it runs on over piers."""
    return (depth_ - 0.16) / 0.032


def depth(span: float, long: bool = False) -> float:
    """m from a bridge's road to its underside, for its longest span; ``long``: it runs on over several piers."""
    return max(1.2, (0.032 if long else 0.04) * span + 0.16)


def span(half: float, free: float, sin: float = 1.0) -> float:
    """The span over half a motorway, from the pier in its middle to the foot of the bank at the bridge's end."""
    return (half + 1.5 + 2.0 * free) / max(sin, 0.2)


def between(half: float, free: float, sin: float = 1.0) -> tuple:
    """(m from road to road at a bridge, the deck's depth)."""
    d = round(depth(span(half, free, sin)), 2)
    return round(free + d + JOINT, 2), d
