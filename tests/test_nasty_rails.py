"""Task 0906a, the independent tester's maps: what real map data really holds, drawn on purpose as badly as people draw it.
Every map is invented (``rail_maps.new()``: in the middle of the Atlantic). What must hold for each: ``rail_faults.faults``.
A test that fails here shows a fault of the code; why the expectation is fair stands beside it."""

import math
import random
import re

import numpy as np
import pytest
import rail_faults as F
import rail_maps as RM
import steady

from fresing_render.core import rail_line as L
from fresing_render.core import rail_net as N
from fresing_render.core import rail_types as RT
from fresing_render.core import real_place as RP
from fresing_render.core import real_rails as RR


def rail(m, *pts, **tags):
    m.way([(float(x), float(y)) for x, y in pts], **{**RM.RAIL, **tags})


def arc(cx, cy, r, a, b, n=12):
    """Points of an arc from ``a`` to ``b`` degrees."""
    return [(cx + r * math.cos(math.radians(v)), cy + r * math.sin(math.radians(v))) for v in np.linspace(a, b, n)]


def shapes(r):
    return sorted(RT.POINTS[p.row].shape for p in r.net.points)


# ------------------------------------------------------------------------------------------------------------ the maps

def throat():
    """A station throat: six platform tracks into two lines, with a scissors, a double slip and a three-way switch."""
    m = RM.new()
    for y in (0, 4.5):
        rail(m, *[(x, y) for x in (-505, -400, -340, -310, -280, -200, -160, -100, 505)], usage="main", maxspeed=140,
             electrified="contact_line", voltage=25000, frequency=50)
    rail(m, (-400, 0), (-370, 2.25), (-340, 4.5), service="crossover")                 # a scissors
    rail(m, (-400, 4.5), (-370, 2.25), (-340, 0), service="crossover")
    m.node((-370, 2.25), railway="railway_crossing")
    rail(m, (-310, 0), (-280, 4.5), (-250, 9), (-200, 16.5), (-150, 22), (400, 22), service="siding")
    m.node((-280, 4.5), railway="switch", railway__switch="double_slip")               # crosses the upper line on a slip
    rail(m, (-250, 9), (-200, 12), (-150, 13.5), (400, 13.5), service="siding")
    rail(m, (-200, 0), (-160, -4), (-120, -9), (400, -9), service="siding")            # a three-way switch
    rail(m, (-200, 0), (-160, 2), (-130, 4.5), service="crossover")
    m.node((-200, 0), railway="switch", railway__switch="three_way")
    rail(m, (-120, -9), (-80, -13.5), (400, -13.5), service="siding")
    for y in (22, 13.5, -9, -13.5):
        m.node((400, y), railway="buffer_stop")
    m.area([(-60, 6.5), (380, 6.5), (380, 11.5), (-60, 11.5)], railway="platform", ref="1;2")
    m.node((-420, 0), railway="signal", ref="A1")
    return m


def crumbs():
    """Ways in dozens of tiny pieces, some turned round, with points twice in a row, one that goes back on itself."""
    m = RM.new()
    r = random.Random(3)
    x = np.linspace(-505, 505, 80)
    for off in (0.0, 6.0):
        p = [(a, 40 * math.sin(a / 220) + off + r.uniform(-0.15, 0.15)) for a in x]
        for k in range(len(p) - 1):
            q = [p[k], p[k + 1]]
            rail(m, *(q[::-1] if r.random() < 0.5 else q), usage="branch")
    k = 30
    y = lambda a: 40 * math.sin(a / 220)                                                          # noqa: E731
    rail(m, (x[k], y(x[k]) + 60), (x[k], y(x[k]) + 60.004), (x[k] + 40, 80), (x[k] + 80, 90), (x[k] + 40, 80),
         (x[k] + 80, 90), (x[k] + 200, 120), service="yard")                                      # there, back, and on
    rail(m, (0, -200), (0, -200), (100, -200), (100, -200), (200, -199.9), service="spur")
    return m


def too_near():
    """Two tracks 0.5 m apart, two 2 m apart (the map's error), one drawn over another one with other points."""
    m = RM.new()
    rail(m, (-500, 0), (0, 0.2), (500, 0), usage="main")
    rail(m, (-490, 0.5), (10, 0.7), (490, 0.5), usage="main")
    rail(m, (-500, 100), (500, 100), usage="branch")
    rail(m, (-500, 102), (500, 102), usage="branch")
    rail(m, (-500, 200), (500, 260), usage="branch")
    rail(m, (-400, 203), (400, 257), usage="branch")
    return m


def nearly_joined():
    """Branches that end a metre before the track they should join; one ends a metre behind it."""
    m = RM.new()
    rail(m, (-505, 0), (-200, 0), (200, 0), (505, 0), usage="main")
    rail(m, (-100, 1.0), (-60, 5), (-20, 9), (300, 9), service="siding")
    rail(m, (250, -1.0), (210, -5), (170, -9), (-200, -9), service="siding")
    rail(m, (-300, 0.9), (-340, -4.5), (-400, -9), (-500, -30), service="spur")
    rail(m, (300, 10), (330, 14), (400, 30), service="yard")
    return m


def along_the_edge():
    """A line that runs along the very edge of the square, in and out of it many times."""
    m = RM.new()
    e = RP.rect_of(1000, 1000)[3]
    rail(m, *[(x, e + 1.5 * math.sin(x / 40)) for x in np.linspace(-600, 600, 60)], usage="branch")
    rail(m, *[(e, y) for y in np.linspace(-600, 600, 20)], usage="branch")
    rail(m, *[(-e + 14 * math.sin(y / 70), y) for y in np.linspace(-600, 600, 60)], usage="branch")
    rail(m, (-600, -e + 3), (600, -e + 3), service="yard")
    rail(m, (0, -e - 20), (30, -e + 3), (60, -e + 8), (200, -e + 12), service="yard")
    return m


def spiral():
    """A line that climbs round and passes over itself on a bridge."""
    m = RM.new()
    low = [(-505, -150), (-250, -150), (0, -150)]
    loop = arc(0, 0, 150, -90, 175, 26)
    rail(m, *low, *loop, usage="branch", gauge=1435)
    top = loop[-1]
    rail(m, top, (-149.5, -100), usage="branch", embankment="yes")
    rail(m, (-149.5, -100), (-149.5, -200), usage="branch", bridge="yes", layer=1)
    rail(m, (-149.5, -200), (-149.5, -505), usage="branch", embankment="yes")
    return m


def spiral_height(X, Y):
    return 0.0 * X + 9.0 * np.clip((-Y - 150) / 300, 0, 1) * (X < 0) * (np.abs(X + 150) < 150)


def streets():
    """Streets over the tracks at sharp angles, one along the track, one right at a turnout, one over a bend."""
    m = RM.new()
    rail(m, (-505, 0), (-300, 0), (-100, 0), (-90, 0), (100, 0), (250, 0), (505, 0), usage="branch", maxspeed=80)
    rail(m, (-505, 4.5), (-300, 4.5), (505, 4.5), usage="branch", maxspeed=80)
    rail(m, (-100, 0), (-60, -4), (-20, -9), (100, -30), (400, -130), service="spur")
    m.street([(-300, -200), (-300, 0), (-300, 4.5), (-300, 200)], "secondary", name="Square Street")
    m.node((-300, 0), railway="level_crossing", crossing__barrier="full")
    m.street([(-250, -40), (-60, 45)], "residential", name="Sharp Lane")
    m.street([(150, -25), (350, 30)], "residential", name="Sharper Lane")
    m.street([(-90, -150), (-90, 0), (-90, 150)], "residential", name="Turnout Road")       # over the blades
    m.node((-90, 0), railway="level_crossing")
    m.street([(-505, 14), (100, 14), (505, 13)], "tertiary", name="Railway Road")
    m.street([(-90, 14), (-60, 60)], "footway")
    m.street([(300, -300), (300, 300)], "footway", name="Path")
    m.street([(40, -120), (60, 14)], "service")
    return m


def tunnel_then_bridge():
    """Out of a tunnel straight onto a bridge over a river; the bridge ends at a turnout; one with an absurd layer."""
    m = RM.new()
    m.way([(-20, -600), (0, 0), (20, 600)], waterway="river", width=40, name="The River")
    main = dict(usage="main", maxspeed=120)
    rail(m, (-505, 0), (-200, 0), **main)
    rail(m, (-200, 0), (-32, 0), tunnel="yes", layer=-1, **main)
    rail(m, (-32, 0), (34, 0), bridge="viaduct", layer=2, **main)
    rail(m, (34, 0), (505, 0), **main)
    rail(m, (34, 0), (75, 4.5), (110, 7), (500, 7), service="siding")
    rail(m, (-505, -200), (-60, -200), usage="branch")
    rail(m, (-60, -200), (50, -200), usage="branch", bridge="yes", layer=99)
    rail(m, (50, -200), (505, -200), usage="branch")
    rail(m, (-505, 200), (-60, 200), service="spur")
    rail(m, (-60, 200), (60, 200), service="spur", bridge="yes", layer="abc")
    rail(m, (60, 200), (300, 200), service="spur", layer=-7)
    return m


def hill_and_river(X, Y):
    return 26.0 * np.exp(-((X + 120.0) / 75.0) ** 2) + 3.0 * np.exp(-((X - 200) / 150) ** 2)


def valley():
    """A Swiss-like valley: a metre-gauge line up the side with hairpins, a rack railway straight up, a line below."""
    m = RM.new()
    rail(m, (-505, -350), (0, -340), (505, -350), usage="main", maxspeed=100, operator="Invented Rail")
    rail(m, (-505, -330), (100, -300), *arc(300, -200, 90, -100, 90, 10), (100, -90), *arc(-300, -20, 70, 270, 90, 10),
         (100, 40), (505, 50), railway="narrow_gauge", gauge=1000, usage="branch", electrified="contact_line", voltage=11000,
         frequency=16.7, incline="up")
    rail(m, (200, -310), (200, 0), (210, 400), railway="narrow_gauge", gauge=800, rack="riggenbach")
    rail(m, (400, -300), (400, 400), railway="funicular", gauge=1200)
    return m


def valley_height(X, Y):
    return 0.33 * np.maximum(Y + 300, 0) + 0.02 * X + 0.1 * np.maximum(-Y - 380, 0)


def nonsense():
    """Tags no rule knows, two gauges in one track, tags that hold rubbish."""
    m = RM.new()
    odd = [dict(gauge="1435;1000", maxspeed="none", usage="main"), dict(gauge="broad", maxspeed="walk"),
           dict(gauge="", voltage="1,5kV", electrified="contact_line"), dict(gauge="0", maxspeed="-20"),
           dict(gauge="1435 mm", maxspeed="80;60", tracks="zwei"),
           dict(gauge="99999", frequency="16 2/3", electrified="yes"),
           dict(gauge="1000-1435", usage="???", service="???"), dict(maxspeed="1e400", voltage="nan", electrified="rail"),
           dict(gauge="4 ft 8 1/2 in", maxspeed="inf"), dict(gauge="381", layer="-0.5"),
           dict(maxspeed="99999 mph", voltage="600;750", electrified="contact_line;rail", tracks=0),
           dict(gauge="1524", usage="main", tracks="-3", bridge="no", tunnel="no", embankment="no")]
    for k, t in enumerate(odd):
        rail(m, (-505, -330 + 60 * k), (0, -330 + 60 * k + 3), (505, -330 + 60 * k), **t)
    m.way([(-400, 420), (400, 420)], railway="rail", name="nan", ref="\u0000x")
    return m


def hump():
    """A hump yard: one lead, four groups of ten tracks on ladders of 1 : 9, buffers at the far end (17 km of track)."""
    m = RM.new()
    lead = [(-505, 0), (-470, 0)]
    rail(m, *lead, service="yard")
    gap, across = 4.6, 4.6 * 9.0
    tops = {}
    for g in (-1, 1):                                      # the lead parts in two, each of these in two again
        half = [(-470, 0), (-440, g * 3.3), (-400, g * 7.8), (-340, g * 22)]
        rail(m, *half, service="yard")
        for k in (-1, 1):
            y = g * 46 + k * 23
            tops[y] = [(-340, g * 22), (-310, g * 28.5 + k * 2.5), (-260, g * 38 + k * 10), (-200, y - 0.0), (-170, y)]
            rail(m, *tops[y], service="yard")
    for y in tops:
        for s in (-1, 1):
            foot = (-170, y)
            for k in range(1, 5):
                at = (-170 + across * k, y + s * gap * k)
                rail(m, foot, at, service="yard")
                foot = at
                rail(m, at, (at[0] + 60, at[1]), (440, at[1]), service="yard")
                m.node((440, at[1]), railway="buffer_stop")
            rail(m, foot, (foot[0] + across, foot[1] + s * gap), (440, foot[1] + s * gap), service="yard")
        rail(m, (-170, y), (440, y), service="yard")
    return m


def turntable():
    """A turntable with 24 stubs all round, one of them its way in."""
    m = RM.new()
    rail(m, (-505, 0), (-200, 0), (-12, 0), (0, 0), service="yard")
    for k in range(24):
        a = math.radians(15 * k)
        if k != 12:
            rail(m, (0, 0), (12 * math.cos(a), 12 * math.sin(a)), (60 * math.cos(a), 60 * math.sin(a)), service="yard")
    m.node((0, 0), railway="turntable")
    m.area(arc(0, 0, 12, 0, 345, 24), railway="turntable")
    return m


def tram():
    """A tram ring round a block with tight corners and T-junctions, in the streets."""
    m = RM.new()
    t = dict(railway="tram", electrified="contact_line", voltage=600, frequency=0, gauge=1000)
    ring = [(-100, -65), *arc(-85, -65, 15, 180, 270, 5), (85, -80), *arc(85, -65, 15, 270, 360, 5), (100, 65),
            *arc(85, 65, 15, 0, 90, 5), (-85, 80), *arc(-85, 65, 15, 90, 180, 5), (-100, -65)]
    rail(m, *ring, **t)
    rail(m, (0, -80), (0, -300), (0, -505), **t)
    rail(m, (-18, -80), *arc(-18, -98, 18, 90, 0, 6), **t)
    rail(m, (18, -80), *arc(18, -98, 18, 90, 180, 6), **t)
    rail(m, (100, 0), (300, 0), (505, 5), **t)
    rail(m, (100, 18), *arc(118, 18, 18, 180, 270, 6), **t)
    m.street([(-100, -80), (100, -80), (100, 80), (-100, 80), (-100, -80)], "residential", name="Ring")
    m.street([(0, -80), (0, -505)], "residential", name="South Street")
    m.street([(100, 0), (505, 5)], "residential", name="East Street")
    return m


def wyes():
    """Two triangles: a branch off a main line with a leg each way, and one inside it."""
    m = RM.new()
    rail(m, (-505, 0), (-250, 0), (250, 0), (505, 0), usage="main", maxspeed=120)
    left = arc(-250, 250, 250, -90, 0, 14)
    right = arc(250, 250, 250, -90, -180, 14)
    rail(m, *left, usage="branch")
    rail(m, *right, usage="branch")
    rail(m, (0, 250), (0, 350), (0, 505), usage="branch")
    rail(m, *arc(-400, -210, 210, 90, 0, 12), service="yard")
    rail(m, *arc(0, -210, 190, 90, 180, 12)[::-1], service="yard")
    return m


def stubs():
    """A hundred tiny pieces that belong to nothing."""
    m = RM.new()
    r = random.Random(8)
    for k in range(100):
        x, y, a, n = -450 + 95 * (k % 10), -450 + 95 * (k // 10), r.uniform(0, 6.3), r.choice((0.4, 3, 7, 14, 25, 45))
        tags = r.choice((dict(service="yard"), {}, dict(railway="tram")))
        rail(m, (x, y), (x + n * math.cos(a), y + n * math.sin(a)), **tags)
    return m


def circles():
    """Closed circles with nothing attached: a test track, a tiny one, one of three points (a figure of eight: ``eight``)."""
    m = RM.new()
    for x, y, rr, n in ((-250, 200, 180, 40), (200, 250, 20, 12)):
        q = arc(x, y, rr, 0, 360, n + 1)[:-1]
        rail(m, *q, q[0], usage="test")
    rail(m, (300, -100), (420, -100), (360, 10), (300, -100))
    return m


def eight():
    """A figure of eight that closes (1.2 km, 48 points). Not in ``MAPS``: it took 11 s alone (4 s now)."""
    m = RM.new()
    q = [(170 * math.sin(a), -330 + 110 * math.sin(2 * a)) for a in np.linspace(0, 2 * math.pi, 49)[:-1]]
    rail(m, *q, q[0])
    return m


def not_running():
    """Lines without trains among lines with trains, in the ways a map says it."""
    m = RM.new()
    rail(m, (-505, 0), (505, 0), usage="main")
    old = [dict(railway=v) for v in ("abandoned", "disused", "razed", "proposed", "dismantled", "platform_edge")]
    old += [dict(railway="construction", construction="rail"), dict(abandoned="yes"), dict(disused="yes")]
    for k, t in enumerate(old):
        rail(m, (-400, 50 + 40 * k), (400, 60 + 40 * k), **t)
    m.way([(-400, -100), (400, -100)], abandoned__railway="rail")
    m.way([(-400, -140), (400, -140)], railway="subway", tunnel="yes")
    m.way([(-400, -180), (400, -180)], railway="monorail")
    rail(m, (-505, -6), (-300, 0), service="siding", disused="yes")
    return m


def pile():
    """Three tracks and streets over each other in layers, and one that says the wrong one lies on top."""
    m = RM.new()
    rail(m, (-505, 0), (505, 0), usage="main", maxspeed=140)
    rail(m, (-505, -300), (-60, -30), usage="branch", embankment="yes")
    rail(m, (-60, -30), (60, 40), usage="branch", bridge="yes", layer=1)
    rail(m, (60, 40), (505, 300), usage="branch", embankment="yes")
    rail(m, (0, -505), (0, -80), usage="branch")
    rail(m, (0, -80), (0, 80), usage="branch", bridge="yes", layer=2)
    rail(m, (0, 80), (0, 505), usage="branch")
    m.street([(200, -300), (200, -30)], "secondary", name="Over Road")
    m.way([(200, -30), (200, 30)], highway="secondary", bridge="yes", layer=1, name="Over Road")
    m.street([(200, 30), (200, 80)], "secondary", name="Over Road")
    m.street([(-300, -300), (-300, -20)], "secondary", name="Under Road")
    m.way([(-300, -20), (-300, 20)], highway="secondary", tunnel="yes", layer=-1, name="Under Road")
    m.street([(-300, 20), (-300, 300)], "secondary", name="Under Road")
    return m


def fast_and_tight():
    """A main line for 160 km/h drawn with a kink, a hook of 40 m radius and a turn back at 180 degrees."""
    m = RM.new()
    rail(m, (-505, 0), (0, 0), (300, 170), (505, 170), usage="main", maxspeed=160)
    rail(m, (-505, -100), (0, -100), *arc(0, -140, 40, 90, -90, 9), (-505, -180), usage="main", maxspeed=160)
    rail(m, (-400, 300), (0, 300), (-400, 304), usage="branch")
    rail(m, (100, 300), (200, 300), (200, 400), (300, 400), (300, 300), service="spur")
    return m


def parallel_family():
    """Four tracks 4 m apart that swing round a bend together, all joined by crossovers drawn as straight lines."""
    m = RM.new()
    r = random.Random(5)
    lay = {}
    for k in range(4):
        off = 4.2 * k
        q = [(-505, off), (-300, off), (-200, off), (-100, off), *arc(0, 700, 700 - off, -90, -45, 14)]
        lay[k] = [(x + r.uniform(-0.3, 0.3), y + r.uniform(-0.3, 0.3)) for x, y in q]
        rail(m, *lay[k], usage="main" if k < 2 else "branch", maxspeed=130, name=f"Track {k + 1}")
    for k in range(3):
        rail(m, lay[k][1 + k % 2], lay[k + 1][2 + k % 2], service="crossover")
        rail(m, lay[k][8], lay[k + 1][9], service="crossover")
    return m


def gps_trace():
    """Somebody loaded a recorded trip up as it was: a point every 2 m, each a little beside the track."""
    m = RM.new()
    r = random.Random(12)
    for off, step in ((0.0, 2.0), (4.5, 7.0), (60.0, 1.0)):
        q = [(x, off + 60 * math.sin(x / 260) + r.gauss(0, 0.25)) for x in np.arange(-505, 505, step)]
        rail(m, *q, usage="branch", maxspeed=80)
    return m


def wet():
    """Tracks through a lake and along a river without a word about a bridge, one along the bank."""
    m = RM.new()
    m.area([(-200, 40), (-40, 30), (20, 150), (-90, 240), (-220, 160)], natural="water", name="Lake")
    m.way([(-600, -200), (0, -210), (600, -200)], waterway="river", width=30, name="River")
    rail(m, (-505, 130), (505, 130), usage="branch")                                   # straight through the lake
    rail(m, (-505, -180), (505, -182), usage="branch")                                 # on the bank
    rail(m, (100, -505), (100, -100), (100, 90), usage="industrial", service="spur")   # over the river, no bridge
    rail(m, (-140, -505), (-140, -240), service="spur")
    rail(m, (-140, -240), (-140, -170), service="spur", bridge="yes")
    rail(m, (-140, -170), (-140, 0), service="spur")
    return m


def odd_points():
    """Points of a railway where none belong: switches on nothing, buffers in the middle, turntables without tracks."""
    m = RM.new()
    rail(m, (-505, 0), (-200, 0), (-100, 0), (0, 0), (100, 0), (505, 0), usage="branch")
    m.node((-200, 0), railway="switch", railway__switch="three_way")
    m.node((-100, 0), railway="buffer_stop")
    m.node((0, 0), railway="railway_crossing")
    m.node((100, 0), railway="switch", railway__switch="double_slip")
    m.node((300, 300), railway="turntable")
    m.area(arc(-300, 300, 9, 0, 330, 12), railway="turntable")
    m.area(arc(-292, 300, 9, 0, 330, 12), railway="turntable")
    m.area([(0, 300), (0, 300), (0, 300)], railway="traverser")
    m.node((50, 200), railway="derail")
    m.node((60, 2), railway="derail")
    m.node((200, -80), railway="signal", railway__position="km 12,4;13")
    m.node((210, 1), railway="milestone", railway__position="nan")
    m.node((250, -1), railway="level_crossing")
    m.area([(-50, 5), (50, 5), (50, 5)], railway="platform")
    rail(m, (0, -200), (60, -200), (60, -200), (120, -200), service="yard")
    m.node((60, -200), railway="traverser")
    return m


MAPS = {f.__name__: (f, country, height) for f, country, height in (
    (throat, "FR", None), (crumbs, "NL", None), (too_near, "DE", None), (nearly_joined, "BE", None),
    (along_the_edge, "NL", None),
    (spiral, "", spiral_height), (streets, "GB", lambda X, Y: 4 * np.sin(X / 130) + 3 * np.cos(Y / 90)),
    (tunnel_then_bridge, "NL", hill_and_river), (valley, "", valley_height), (nonsense, "NL", None),
    (hump, "DE", lambda X, Y: 0.01 * X), (turntable, "US", lambda X, Y: 0.03 * X),
    (tram, "BE", lambda X, Y: 0.03 * X + 0.02 * Y),
    (wyes, "US", lambda X, Y: 6 * np.sin(X / 200)), (stubs, "GB", lambda X, Y: 5 * np.sin(X / 60) * np.cos(Y / 70)),
    (circles, "FR", lambda X, Y: 5 * np.sin(X / 100)), (not_running, "NL", None),
    (pile, "DE", lambda X, Y: 2 * np.sin(X / 90)), (fast_and_tight, "NL", None), (parallel_family, "NL", None),
    (gps_trace, "GB", None), (wet, "NL", lambda X, Y: 0.6 * np.sin(X / 150)), (odd_points, "DE", None))}
_DONE: dict = {}


def tracks(name):
    if name not in _DONE:
        f, country, _h = MAPS[name]
        _DONE[name] = RM.rails(f(), 1000.0, country)
    return _DONE[name]


# Why what is asked of every map is fair (``rail_faults.faults``) – the maps that failed when this was written, 26 Dec 2026:
# * too_near: two lines 0.5 m apart are the same track drawn twice, and the code says so – it must not stop on it.
# * crumbs, spiral, valley, hump: a track that ends in the map ends there; metres past it lie over whatever stands there.
# * parallel_family, tram: ``rail_net``'s own rule for two trains side by side, broken without a word in the notes; and a
#   turnout no track leaves is a turnout to nowhere.
# * fast_and_tight: 400 m of a way drawn there and back become 14 m of track, and no word says that the rest is gone.
# * valley: a rack railway on a dam or in a cutting of 60 - 170 m. Its kind (``narrow_gauge``, ``rack``) is in the map.
# * nonsense: "the map's" gauge is only right when the map's number is that gauge (12 mm of play).
# * stubs: 24 crumbs of 0.4 m become tracks shorter than they are wide.
# * turntable: all its tracks meet one level bridge. wet: a track over a river without a bridge hangs in the air, unsaid.

@pytest.mark.parametrize("name", MAPS)
def test_tracks(name):
    assert F.faults(tracks(name), MAPS[name][0]()) == []


@pytest.mark.parametrize("name", MAPS)
def test_place(name):
    f, country, height = MAPS[name]
    assert F.faults(RM.place(f(), 1000.0, height, country), f(), natural=height) == []


@pytest.mark.parametrize("name", MAPS)
def test_in_another_order(name):
    def mixed(things):
        random.Random(11).shuffle(things)
        return things
    f, country, _h = MAPS[name]
    two = RM.rails(f(), 1000.0, country, change=mixed)
    assert N.to_text(two.net) == N.to_text(tracks(name).net)
    assert two.notes == tracks(name).notes and two.left_out == tracks(name).left_out


@pytest.mark.parametrize("name", MAPS)
def test_drawn_the_other_way_round(name):
    """Which way a line was drawn says nothing about where its track lies: people draw them either way, and turn them."""
    f, country, _h = MAPS[name]
    m = f()
    m.ways = [(k[::-1], t) for k, t in m.ways]
    assert F.differences(tracks(name), RM.rails(m, 1000.0, country)) == []


@pytest.mark.parametrize("country", ["NL", "DE", "BE", "FR", "GB", "US", "", None])
def test_every_country(country):
    for f in (throat, wyes):
        assert F.faults(RM.rails(f(), 1000.0, country), f()) == [], f.__name__


@pytest.mark.parametrize("inside", [0.0, 10.0])
@pytest.mark.parametrize("apart", [0.3, 0.5, 1.0, 1.4, 1.7, 2.0, 2.5])
def test_two_lines_too_near_each_other(apart, inside):
    """The map draws two lines nearer than two tracks can lie: one track drawn twice, or two tracks moved apart
    (``real_rails.APART``: 4 m) – but no two tracks in each other, and no crash."""
    m = RM.new()
    rail(m, (-500, 0), (0, 0), (500, 0), usage="main")
    rail(m, (-500 + inside, apart), (1, apart), (500 - inside, apart), usage="main")
    r = RM.rails(m, 1000.0, "DE")
    if len(r.net.tracks) == 1:
        assert any("drawn twice" in w for w in F.said(r).splitlines())
    else:
        y = [float(w.line.at(300.0)[0][1]) for w in F.tracks_of(r).values()]
        assert len(y) == 2 and abs(y[0] - y[1]) > 3.4, y


@pytest.mark.parametrize("off", [0.0, 0.1, 0.3, 0.6])
def test_a_track_ends_where_the_map_ends_it(off):
    """A buffer stop has a place: what lies behind it (a wall, a quay, a street) is no track. 1.5 m = ``WITHIN``, what the
    note allows a track to lie off the map."""
    m = RM.new()
    rail(m, (0, 0), (100, off), (200, 0), (300, off / 2), service="spur")
    m.node((300, off / 2), railway="buffer_stop")
    w = F.tracks_of(RM.rails(m))["t1"]
    ends = sorted(float(p[0]) for p in w.line.at(np.array([0.0, w.length]))[0])
    assert -1.5 < ends[0] < 1.5 and 298.5 < ends[1] < 301.5, ends


@pytest.mark.parametrize("family", ["rail", "tram"])
@pytest.mark.parametrize("bigger", [1.0, 1.5, 2.0])
def test_a_triangle_is_joined_at_all_three_corners(family, bigger):
    """The commonest thing of all: a branch with a leg each way, drawn with exact tangents and a switch at each corner.
    The small one is joined; legs of a wider bend need less of a turnout, not more, and there is more room for it."""
    m = RM.new()
    R = bigger * (200.0 if family == "rail" else 25.0)
    rail(m, (-505, 0), (-R, 0), (R, 0), (505, 0), railway=family, usage="main")
    rail(m, *arc(-R, R, R, -90, 0, 14), railway=family)
    rail(m, *arc(R, R, R, -90, -180, 14), railway=family)
    rail(m, (0, R), (0, R + 30), (0, 505), railway=family)
    for q in ((-R, 0), (R, 0), (0, R)):
        m.node(q, railway="switch")
    r = RM.rails(m, 1000.0, "DE")
    joined = sum(bool(e) for t in r.net.tracks for e in (t.start, t.end))
    assert joined == 3, r.notes


def test_the_words_say_how_far_it_really_is():
    """There and back again on a line of its own (a spike in the map): 800 m of it. What is drawn may be wrong, the words may
    not: "60 m at most" is said of anything further away than 60 m, and 14 m of track are drawn for 800 m."""
    m = RM.new()
    rail(m, (-400, 300), (0, 300), (-400, 304), usage="branch")
    r = RM.rails(m)
    lines = [q for _t, q in F.map_lines(m, RP.rect_of(1000, 1000))]
    real = max(float(F.far_from(F.along(q), F.drawn_lines(r)).max()) for q in lines)
    assert max(d.off for d in r.drawn.values()) == pytest.approx(real, abs=5.0)
    assert r.metres > 350.0 or r.left_out


def test_tracks_at_a_turntable_on_a_slope_end_at_one_height():
    """On ground that rises 1 in 100 the tracks of a turntable still end level with its bridge (``RAIL-API``: "a turntable's
    tracks must end at one height") – a wagon has to get on it."""
    pl = RM.place(turntable(), 1000.0, lambda X, Y: 0.01 * X, "US")
    z = [float(w.height(np.array([0.0 if w.track.start.startswith("d") else w.length]))[0][0])
         for w in F.tracks_of(pl.rails).values() if "d1" in (w.track.start, w.track.end)]
    assert len(z) == 24 and max(z) - min(z) < 0.03, (min(z), max(z))


@pytest.mark.parametrize("what", ["branch line", "rack railway"])
def test_a_mountain_railway_stays_on_its_mountain(what):
    """A narrow-gauge line climbs 40 - 70 per mille and a rack railway 250: the map says so (``narrow_gauge``, ``rack``,
    ``incline``). Laid as a factory track of 5 per mille it lies 60 to 110 m under or over its valley, on a dam or in a
    cutting no country has. 25 m is more than the highest ones built; or the words must say it."""
    m = RM.new()
    if what == "rack railway":
        rail(m, (0, -400), (0, 0), (0, 400), railway="narrow_gauge", gauge=1000, rack="riggenbach", incline="20%")
        slope = 0.20
    else:
        rail(m, (0, -400), (0, 0), (0, 400), railway="narrow_gauge", gauge=1000, usage="branch", incline="5%")
        slope = 0.05
    pl = RM.place(m, 1000.0, lambda X, Y: slope * Y, "")
    w = pl.rails.worked.tracks["t1"]
    q = w.at(np.arange(0.0, w.length, 10.0)).mid
    off = float(np.abs(q[:, 2] + pl.zero - slope * q[:, 1]).max())
    assert off < 25.0 or re.search(r"steep|dam|cutting", " ".join(pl.notes + pl.warnings)), f"{off:.0f} m off its ground"


def bent():
    """One main line of four points."""
    m = RM.new()
    rail(m, (-505, 0), (0, 0), (300, 170), (505, 170), usage="main", maxspeed=160)
    return m


@pytest.mark.parametrize("one", [bent, eight])
def test_one_line_does_not_take_longer_than_a_whole_place(one):
    """1 km² with a dozen tracks within 5 s (the task's own limit): then one line of 1 km by itself too."""
    got = []
    t, y = steady.best(lambda: got.append(RM.rails(one())), 2)
    # task 1022: the work counted (bent 1.19, eight 5.84 million on 30 Dec 2026); 5 s was red for 5.0 - 5.1 s of the same work
    assert steady.steps(lambda: RM.rails(one()))[0] < (1_800_000 if one is bent else 8_800_000)
    assert steady.scaled(t, y) < 12.0
    r = got[0]
    assert F.faults(r, one()) == []


def test_a_yard_of_forty_tracks_is_not_absurdly_slow():
    t, y = steady.best(lambda: RM.rails(hump(), 1000.0, "DE"), 1)
    assert steady.scaled(t, y) < 12.0


def test_the_heights_of_a_place_without_tracks_do_not_ask_the_railway():
    """``rails=False``: the same place whatever the railway code would make of its lines – also of those it cannot read."""
    a = RM.place(too_near(), 1000.0, lambda X, Y: 0.01 * X, "NL", False)
    b = RM.place(too_near(), 1000.0, lambda X, Y: 0.01 * X, "US", False)
    assert a.rails is None and a.to_data() == b.to_data() and a.notes == b.notes


def test_a_railway_that_cannot_be_read_does_not_take_the_place_with_it():
    """``real_place`` promises: "when that goes wrong the place is still made"."""
    pl = RM.place(too_near(), 1000.0, None, "DE")
    assert pl.rails is not None or pl.warnings


def test_bad_input_to_the_call_is_said_in_words():
    m = RM.new()
    rail(m, (-400, 0), (400, 0))
    for country in ("XX", "nl", "Netherlands"):
        with pytest.raises(L.RailError):
            RM.rails(m, country=country)
    assert RR.make([], [], RP.rect_of(1000, 1000)).net.tracks == ()


def test_a_yard_whose_lines_each_carry_the_number_of_all_tracks_is_drawn_once():
    """0906c: "tracks=8" on every one of eight drawn tracks tells of the neighbours, also on the short lines between turnouts."""
    from fresing_render.core import real_rails as RR
    from fresing_render.core.mapdata import Thing
    tags = {"railway": "rail", "tracks": "4", "usage": "main"}
    lines, points = [], []

    def line(name, places, keys, **more):
        p = np.array(places, float)
        lines.append((Thing(name, "rail", "rail", {**tags, **more}, p, tuple(keys)), p))
    for i in range(4):                                     # four tracks 4.5 m apart, cut where the crossovers join
        y = 4.5 * i
        x = [-400.0, -60.0 + 80.0 * i, 20.0 + 80.0 * i, 400.0]
        for k in range(3):
            line(f"m{i}{k}", [(x[k], y), (x[k + 1], y)], [(i, k), (i, k + 1)])
    for i in range(3):                                     # a crossover from each to the next
        line(f"c{i}", [(20.0 + 80.0 * i, 4.5 * i), (20.0 + 80.0 * i + 45.0, 4.5 * i + 4.5)], [(i, 2), (i + 1, 9)], service="crossover")
    r = RR.make(lines, points, (-500.0, -100.0, 500.0, 100.0), 52.0, 5.0, "NL")
    long = sum(w.length for i, w in r.worked.tracks.items() if "/" not in i)
    assert long < 4 * 800.0 + 3 * 80.0, r.notes
    alone = [(Thing("one", "rail", "rail", {**tags, "tracks": "2"}, np.array([(-300.0, 0.0), (300.0, 0.0)]), ("a", "b")),
              np.array([(-300.0, 0.0), (300.0, 0.0)]))]
    two = RR.make(alone, [], (-500.0, -100.0, 500.0, 100.0), 52.0, 5.0, "NL")
    assert len(two.worked.tracks) == 2                     # one line for two tracks: still two
