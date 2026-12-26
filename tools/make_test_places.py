"""Six invented places as map answers (task 0863a): a village, a port, an industrial area, a river bend, a coast, farmland
– everything in them is made up, they lie in the middle of the Atlantic. Never a real place's data in the repository.

    ~/venv/bin/python tools/make_test_places.py            # writes tests/data/place/<name>.json (Overpass JSON)
    ~/venv/bin/python tools/make_test_places.py --sheet dist/places.png     # … and draws the sheet of all six

``ground(name, X, Y)`` = the invented heights (metres above the sea) that go with each. ``big(name, side)`` = made-up maps of
any size for the speed measurements (``town``, ``country``).
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fresing_render.core import geo                      # noqa: E402
from fresing_render.core.words import plural             # noqa: E402

LAT, LON = 44.0, -30.0
FOLDER = ROOT / "tests" / "data" / "place"
NAMES = ("village", "port", "industrial", "river", "coast", "farmland")
SIZE = {"village": 700, "port": 900, "industrial": 900, "river": 900, "coast": 900, "farmland": 1000}
WORDS = {"village": "Village", "port": "Port", "industrial": "Industrial area", "river": "River bend", "coast": "Coast",
         "farmland": "Farmland"}


class Map:
    """A map drawn in metres round (0, 0); points at one place share one number, as streets do at a crossing."""

    def __init__(self, seed: int):
        self.nodes, self.ways, self.rels, self.tagged = {}, [], [], {}
        self.r = random.Random(seed)
        self.streets = []                                  # (points, half width) for keeping houses off

    def node(self, p, **tags):
        k = (round(float(p[0]), 2), round(float(p[1]), 2))
        n = self.nodes.setdefault(k, len(self.nodes) + 1)
        if tags:
            self.tagged[n] = {a.replace("__", ":"): str(b) for a, b in tags.items()}
        return n

    def way(self, points, **tags) -> int:
        self.ways.append(([self.node(p) for p in points], {a.replace("__", ":"): str(b) for a, b in tags.items()}))
        return len(self.ways)

    def area(self, points, **tags) -> int:
        points = list(points)
        return self.way(points + points[:1], **tags)

    def rel(self, members, **tags) -> None:
        self.rels.append((members, {"type": "multipolygon", **{a.replace("__", ":"): str(b) for a, b in tags.items()}}))

    def street(self, points, highway, **tags) -> None:
        self.way(points, highway=highway, **tags)
        self.streets.append((np.array(points, float), 5.0))

    def free(self, ring, off: float = 1.0) -> bool:
        c = np.array(ring, float)
        q = np.vstack([c, (c + np.roll(c, -1, 0)) / 2, c.mean(0)[None]])
        for p, half in self.streets:
            a, d = p[:-1], np.diff(p, axis=0)
            L = np.maximum((d * d).sum(1), 1e-9)
            t = np.clip(((q[:, None] - a) * d).sum(2) / L, 0, 1)
            if (((q[:, None] - a - t[..., None] * d) ** 2).sum(2)).min() < (half + off) ** 2:
                return False
        return all((c.max(0) < lo).any() or (c.min(0) > hi).any() for lo, hi in self.taken)

    taken: list

    def box(self, x, y, w, d, turn=0.0, jitter=0.0):
        c, s = math.cos(turn), math.sin(turn)
        out = []
        for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)):
            u, v = u + self.r.uniform(-jitter, jitter), v + self.r.uniform(-jitter, jitter)
            out.append((x + u * c - v * s, y + u * s + v * c))
        return out

    def houses(self, line, every=17.0, back=13.0, kinds=("house", "house", "yes", "detached"), sides=(1, -1), w=(8, 11),
               d=(7, 10), rows=1, **tags) -> None:
        """Houses along both sides of a street, turned to it."""
        p = np.array(line, float)
        for side in sides:
            for row in range(rows):
                for a, b in zip(p[:-1], p[1:]):
                    L = math.dist(a, b)
                    t = (b - a) / max(L, 1e-9)
                    s = every * 0.6
                    while s < L - every * 0.4:
                        ww, dd = self.r.uniform(*w), self.r.uniform(*d)
                        o = side * (back + row * 22 + self.r.uniform(-1, 1.5))
                        c = a + t * s + np.array([-t[1], t[0]]) * o
                        ring = self.box(c[0], c[1], ww, dd, math.atan2(t[1], t[0]), 0.12)
                        s += every + self.r.uniform(0, 4)
                        if not self.free(ring):
                            continue
                        more = dict(tags)
                        if self.r.random() < 0.3:
                            more["building__levels"] = self.r.choice((1, 2, 2, 3))
                        if self.r.random() < 0.2:
                            more["roof__shape"] = self.r.choice(("gabled", "hipped", "flat"))
                        self.put(ring, building=self.r.choice(kinds), **more)

    def put(self, ring, **tags) -> None:
        c = np.array(ring, float)
        self.taken.append((c.min(0) - 0.6, c.max(0) + 0.6))
        self.area(ring, **tags)

    def data(self, lat0: float = LAT, lon0: float = LON) -> dict:
        loc = geo.Local(lat0, lon0)
        xy = np.array(list(self.nodes)) if self.nodes else np.zeros((0, 2))
        lat, lon = loc.ll(xy[:, 0], xy[:, 1]) if len(xy) else ([], [])
        els = []
        for n, a, b in zip(self.nodes.values(), lat, lon):
            e = {"type": "node", "id": n, "lat": round(float(a), 8), "lon": round(float(b), 8)}
            if n in self.tagged:
                e["tags"] = self.tagged[n]
            els.append(e)
        for k, (ids, tags) in enumerate(self.ways):
            els.append({"type": "way", "id": k + 1, "nodes": ids, **({"tags": tags} if tags else {})})
        for k, (members, tags) in enumerate(self.rels):
            els.append({"type": "relation", "id": k + 1, "tags": tags,
                        "members": [{"type": "way", "ref": w, "role": role} for w, role in members]})
        return {"version": 0.6, "generator": "made up by tools/make_test_places.py",
                "osm3s": {"copyright": "An invented place; no data of OpenStreetMap is in it."}, "elements": els}


def _new(seed) -> Map:
    m = Map(seed)
    m.taken = []
    return m


def curve(points, n=6):
    """A smooth line through points (Catmull-Rom)."""
    p = [np.array(q, float) for q in points]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(n):
            t = k / n
            out.append(tuple((0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                     + (3 * b - a - 3 * c + d) * t ** 3)).tolist()))
    return out + [tuple(p[-2].tolist())]


def ring(cx, cy, r, n=16, squash=1.0, wobble=0.0, rnd=None):
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        q = r * (1 + (rnd.uniform(-wobble, wobble) if rnd else 0))
        out.append((cx + q * math.cos(a), cy + q * squash * math.sin(a)))
    return out


# ------------------------------------------------------------------------------------------------------------ the six

def village() -> Map:
    m = _new(1)
    main = curve([(-420, -60), (-250, -40), (-110, -8), (0, 0), (120, 28), (260, 20), (420, 60)])
    i0 = main.index((0.0, 0.0))
    m.street(main[:i0 + 1], "secondary", name="Long Street", lanes=2)
    m.street(main[i0:], "secondary", name="Long Street", maxspeed=50)
    # five arms at (0, 0)
    church = [(0, 0), (30, 60), (45, 130), (60, 210), (50, 420)]
    m.street(church, "tertiary", name="Church Lane")
    m.street([(0, 0), (-40, 45), (-95, 95), (-150, 160)], "residential", name="Mill Street")
    m.street([(0, 0), (-10, -70), (-30, -150), (-20, -230), (-60, -420)], "tertiary", name="Station Road")
    # a loop of houses, three- and four-arm crossings
    q = main[main.index((260.0, 20.0))]
    m.street([q, (250, 90), (180, 140), (110, 135), (45, 130)], "residential", name="Orchard Way")
    m.street([(180, 140), (200, 200), (150, 250), (60, 210)], "residential", name="Orchard Way")
    m.street([(-30, -150), (60, -140), (150, -110), q], "residential", name="South Street")
    m.street([(60, -140), (70, -200), (130, -230), (160, -170), (150, -110)], "residential", name="The Green", oneway="yes")
    m.street([(-150, 160), (-190, 230), (-150, 300), (-60, 280), (60, 210)], "unclassified", name="Hill Road")
    # a roundabout on Station Road
    rb = [(round(-24 + 13 * math.cos(a), 2), round(-243 + 13 * math.sin(a), 2)) for a in
          [math.pi / 2 + k * math.pi / 6 for k in range(12)]]
    m.ways = [w for w in m.ways if w[1].get("name") != "Station Road"]
    m.street([(0, 0), (-10, -70), (-30, -150), rb[0]], "tertiary", name="Station Road")
    m.street(rb + rb[:1], "tertiary", junction="roundabout")
    m.street([rb[6], (-40, -330), (-60, -420)], "tertiary", name="Station Road")
    m.street([rb[3], (-120, -250), (-260, -215), (-420, -230)], "unclassified", name="Farm Road")
    m.street([(150, 250), (190, 300)], "service")
    m.way([(-95, 95), (-60, 120), (-10, 118), (45, 130)], highway="footway")
    m.way([(120, 28), (125, -40), (60, -140)], highway="path", surface="gravel")
    for w in [w for w in m.ways if "highway" in w[1] and w[1].get("name")]:
        inv = {n: k for k, n in m.nodes.items()}
        m.houses([inv[n] for n in w[0]], every=16)
    m.put([(70, 60), (98, 66), (95.6, 77), (90, 75.8), (89, 80.7), (79, 78.5), (80, 73.6), (67.6, 71)], building="church",
          name="Old Church")
    m.put(m.box(-60, -40, 24, 11), building="school", name="Village School", building__levels=2)
    m.area([(-230, 20), (-150, 30), (-120, 100), (-190, 140), (-260, 90)], leisure="park")
    m.area(ring(-195, 75, 26, 14, 0.7, 0.12, m.r), natural="water", water="pond")
    m.area([(-360, 330), (-360, 170), (-230, 190), (-190, 330)], landuse="forest", leaf_type="broadleaved")
    m.area([(-395, -360), (395, -360), (395, 395), (-395, 395)], landuse="residential")
    m.area([(230, -340), (395, -340), (395, -60), (260, -120)], landuse="meadow")
    m.area([(200, 260), (345, 240), (345, 345), (210, 345)], landuse="orchard")
    m.way(curve([(400, -200), (300, -190), (220, -260), (150, -300), (60, -320), (20, -420)]), waterway="stream", name="Little Beck")
    for k in range(9):
        m.node((-250 + 18 * k, -70 + 3.2 * k), natural="tree")
    m.way([(230, -120), (330, -70)], natural="tree_row")
    m.way([(-395, 150), (-230, 170)], barrier="hedge")
    return m


def port() -> Map:
    m = _new(2)
    # coast: land on the left; the harbour basin cuts into it
    coast = [(600, -120), (330, -120), (330, 60), (210, 60), (210, -120), (40, -120), (40, 130), (-90, 130), (-90, -120),
             (-330, -130), (-600, -160)]
    m.way(coast[::-1], natural="coastline")                # (the map's rule: land on the left of its direction)
    m.area(coast[1:-1] + [(-530, -140), (-530, 250), (530, 250), (530, -120)], landuse="port")
    m.area([(-530, 250), (530, 250), (530, 530), (-530, 530)], landuse="industrial")
    m.way([(330, -120), (330, 60), (210, 60), (210, -120)], man_made="quay")
    m.area([(-250, -128), (-250, -230), (-238, -230), (-238, -128)], man_made="pier")
    m.way([(420, -120), (430, -260), (330, -330), (180, -340)], man_made="breakwater")
    m.way([(-160, -124), (-160, -200)], man_made="jetty", width=5)
    m.street([(-530, 230), (-200, 226), (70, 230), (300, 228), (530, 236)], "primary", name="Harbour Road", lanes=2)
    m.street([(-200, 226), (-196, 90), (-190, -80), (-420, -90)], "service", name="West Quay")
    m.street([(70, 230), (120, 190), (124, 20), (126, -90)], "service", name="Middle Pier", width=9, surface="concrete")
    m.street([(300, 228), (380, 180), (390, -90)], "service", name="East Quay", width="8 m")
    m.street([(-200, 226), (-190, 330), (-60, 380), (110, 340), (70, 230)], "unclassified", name="Yard Loop")
    m.street([(-190, 330), (-210, 530)], "tertiary", name="City Road")
    m.way([(-530, 200), (-220, 196), (60, 202), (300, 200), (530, 206)], railway="rail")
    m.way([(60, 202), (100, 170), (104, -100)], railway="rail", service="siding")
    for x in (-380, -310, -240):
        m.put(m.box(x, 40, 52, 90), building="warehouse", building__levels=2)
    m.put(m.box(-140, 40, 34, 70), building="warehouse", height="14.5")
    m.put(m.box(165, -30, 40, 110), building="industrial", name="Cable Shed", height=16)
    for k in range(6):
        m.put(ring(410 + 32 * (k % 2), 0 + 38 * (k // 2) - 60, 13, 20)[::1], man_made="storage_tank")
    for k in range(5):
        m.put(m.box(-440 + 78 * k + 180 * (k > 2), 300 + (k % 2) * 60 + 85 * (k > 2), 46, 30, 0.05), building=("industrial", "yes", "office")[k % 3])
    m.put(m.box(250, 300, 80, 45), building="industrial", roof__shape="sawtooth")
    m.put(m.box(370, 330, 60, 70), building="yes")
    return m


def industrial() -> Map:
    m = _new(3)
    m.street([(-530, -260), (-200, -238), (100, -225), (530, -240)], "motorway", ref="A 99", lanes=2, oneway="yes")
    m.street([(530, -222), (100, -207), (-200, -220), (-530, -242)], "motorway", ref="A 99", lanes=2, oneway="yes")
    # the road over the motorway and the railway
    m.street([(-60, -530), (-62, -330), (-64, -280)], "secondary", name="Bridge Road")
    m.street([(-64, -280), (-66, -185)], "secondary", name="Bridge Road", bridge="yes", layer=1)
    m.street([(-66, -185), (-68, -100), (-70, 0), (-64, 180), (-60, 300), (-90, 530)], "secondary", name="Bridge Road")
    m.way([(-530, 240), (-100, 236), (200, 244), (530, 230)], railway="rail", name="Goods line")
    m.way([(-530, 246), (-100, 242), (200, 250), (530, 236)], railway="rail")
    # the works
    m.street([(-530, 20), (-280, 10), (-70, 0), (120, 6), (300, 0), (530, 30)], "tertiary", name="Works Road")
    m.street([(120, 6), (130, 120), (125, 190)], "unclassified", name="North Yard")
    m.street([(120, 6), (118, -90), (260, -120), (300, 0)], "unclassified", name="Test Track")
    m.street([(-280, 10), (-285, 130), (-180, 170), (-64, 180)], "unclassified", name="Foundry Lane")
    m.street([(-280, 10), (-300, -110), (-68, -100)], "unclassified", name="Mill Lane")
    m.street([(118, -90), (110, -160)], "service")
    m.way([(130, 120), (210, 125), (215, 180)], highway="service", service="parking_aisle")
    m.way([(130, 120), (125, 236), (124, 246), (120, 330)], highway="footway", tunnel="yes", layer=-1)
    m.area([(150, 90), (260, 90), (260, 195), (150, 195)], amenity="parking")
    m.area([(-530, -190), (530, -190), (530, 225), (-530, 225)], landuse="industrial")
    m.area([(-530, 256), (530, 256), (530, 530), (-530, 530)], landuse="grass")
    m.area([(-530, -530), (530, -530), (530, -270), (-530, -270)], landuse="farmland")
    m.area([(330, 290), (450, 280), (450, 440), (340, 450)], landuse="forest", leaf_type="needleleaved")
    m.put(m.box(-175, 70, 120, 70, 0.03), building="industrial", name="Hall 1", height=18, roof__shape="flat")
    m.put(m.box(20, 90, 90, 110), building="industrial", name="Assembly Hall", roof__shape="gabled")
    m.put([(170, 30), (285, 26), (286, 60), (230, 62), (230.4, 75), (171, 77)], building="industrial", name="Hall 3")
    m.put(m.box(-180, -50, 130, 60, -0.05), building="factory", roof__shape="sawtooth")
    m.put(m.box(190, -50, 70, 50), building="warehouse")
    m.put(m.box(30, -50, 60, 34), building="office", building__levels=5)
    m.put(m.box(380, -80, 70, 80, 0.1), building="yes")
    for k in range(4):
        m.put(ring(355 + 24 * k, 90, 9, 16), man_made="silo")
    m.put(m.box(-380, 100, 80, 60), building="yes")
    m.put(m.box(-400, -60, 60, 40, 0.2), building="yes")
    m.area(ring(-400, -140, 24, 12, 0.6), landuse="basin", natural="water", water="basin")
    m.way([(-455, -185), (455, -186)], barrier="fence")
    for k in range(12):
        m.node((-440 + 35 * k, 34 - 1.5 * k), natural="tree")
    return m


def river_line():
    return curve([(-620, 260), (-420, 220), (-240, 90), (-190, -110), (-40, -240), (140, -200), (230, -20), (360, 130),
                  (620, 160)], 8)


def river() -> Map:
    m = _new(4)
    mid = river_line()
    p = np.array(mid)
    d = np.gradient(p, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]]) / np.sqrt((d * d).sum(1))[:, None]
    w = 34 + 6 * np.sin(np.arange(len(p)) * 0.5)
    left, right = (p + n * w[:, None]), (p - n * w[:, None])
    a = m.way([tuple(q) for q in left.tolist()])
    b = m.way([tuple(q) for q in right[::-1].tolist()])
    k = len(mid) // 2 - 6
    isl = m.area([(p[k, 0] + 26 * math.cos(t), p[k, 1] + 11 * math.sin(t)) for t in np.arange(0, 6.28, 0.45)], natural="scrub")
    m.rel([(a, "outer"), (b, "outer"), (isl, "inner")], natural="water", water="river", name="Wend")
    m.way(mid, waterway="river", name="Wend")
    # the bridge
    m.street([(-20, 530), (0, 200), (20, 20), (28, -60), (34, -130)], "secondary", name="Bridge Street")
    bridge = [(34, -130), (44, -190), (56, -262)]
    m.street(bridge, "secondary", name="Bridge Street", bridge="yes", layer=1)
    m.street([(56, -262), (70, -330), (90, -530)], "secondary", name="Bridge Street")
    m.street([(-530, -10), (-330, 0), (-270, -40), (-250, -170), (-120, -310), (70, -330), (250, -290), (530, -300)],
             "tertiary", name="River Road")
    m.street([(20, 20), (110, 40), (170, 120), (120, 210)], "residential", name="Ring Street", oneway="yes")
    m.street([(20, 20), (-70, 10), (-120, 80), (-90, 180), (0, 200)], "residential", name="Ring Street")
    m.street([(-90, 180), (-150, 260), (-140, 530)], "residential", name="North Street")
    m.street([(120, 210), (240, 270), (530, 300)], "unclassified", name="East Road")
    m.street([(0, 200), (120, 210)], "living_street", name="Market")
    m.way([(28, -60), (110, -70), (170, 0), (250, 100)], highway="cycleway")
    m.area([(-130, -20), (200, -10), (200, 230), (-130, 230)], landuse="residential")
    m.area([(-530, -20), (-340, -10), (-290, -60), (-280, -180), (-150, -330), (-150, -530), (-530, -530)], landuse="forest")
    m.area([(120, -300), (530, -310), (530, -530), (120, -530)], landuse="farmland")
    m.area([(250, 290), (530, 320), (530, 530), (200, 530)], landuse="meadow")
    # a block round a courtyard
    o = m.area(m.box(60, 105, 62, 52, 0.08))
    i = m.area(m.box(60, 105, 32, 24, 0.08))
    m.rel([(o, "outer"), (i, "inner")], building="apartments", name="Market Court", building__levels=4)
    m.taken.append((np.array([26, 74]), np.array([94, 136])))
    for line in ([(-20, 530), (0, 200)], [(0, 200), (20, 20)], [(-150, 260), (-140, 530)], [(-120, 80), (-90, 180)],
                 [(120, 210), (240, 270), (530, 300)], [(110, 40), (170, 120), (120, 210)], [(-330, 0), (-530, -10)],
                 [(70, -330), (90, -530)]):
        m.houses(line, every=15, kinds=("house", "terrace", "yes"))
    # a stream into the river
    m.way(curve([(-530, -300), (-380, -260), (-300, -90), (-205, -60)]), waterway="stream", name="Alder Brook")
    return m


def coast() -> Map:
    m = _new(5)
    shore = curve([(-600, -60), (-430, -90), (-300, -40), (-180, -70), (-60, -10), (60, 30), (150, -30), (260, -20), (400, 60),
                   (600, 70)], 6)
    m.way(shore, natural="coastline")
    m.way([p for p in ring(-300, -260, 60, 18, 0.7, 0.15, m.r)] , natural="coastline")
    ids, tags = m.ways[-1]
    m.ways[-1] = (ids + ids[:1], tags)
    inner = [(x, y + 46) for x, y in shore]
    m.area(list(shore) + inner[::-1], natural="beach")
    m.area(inner + [(x, y + 110) for x, y in shore][::-1], natural="dune")
    m.street([(-530, 130), (-260, 140), (-40, 170), (120, 190), (300, 170), (530, 215)], "secondary", name="Coast Road")
    m.street([(-40, 170), (-60, 260), (-20, 340), (110, 330), (120, 190)], "residential", name="Dune Street")
    m.street([(-20, 340), (-30, 530)], "tertiary", name="Inland Road")
    m.street([(120, 190), (130, 120), (150, 70)], "service", name="Slipway")
    m.way([(-260, 140), (-250, 70), (-210, -40)], highway="path", surface="sand")
    m.way([(150, -30), (160, -150), (250, -210)], man_made="breakwater")
    m.way([(260, -20), (262, -130)], man_made="pier", width=4)
    m.houses([(-60, 260), (-20, 340), (110, 330), (120, 190)], every=17)
    m.houses([(-40, 170), (120, 190)], every=18, sides=(1,), kinds=("hotel", "house"))
    m.put(m.box(150, 95, 9, 9), building="service", name="Pump House")
    m.put(ring(330, 110, 5, 12), building="yes", height=24, name="Light")
    m.area([(-530, 260), (-160, 250), (-130, 530), (-530, 530)], landuse="forest", leaf_type="needleleaved")
    m.area([(200, 260), (530, 290), (530, 530), (180, 530)], landuse="farmland")
    m.area(ring(-300, 210, 30, 14, 0.6, 0.1, m.r), natural="water", water="pond")
    m.area([(150, 200), (260, 190), (250, 240), (160, 245)], amenity="parking", surface="gravel")
    return m


def farmland() -> Map:
    m = _new(6)
    m.street([(-520, -30), (-200, -20), (60, 0), (300, -30), (520, -10)], "unclassified", name="Long Lane")
    m.street([(60, 0), (70, 140), (46, 290)], "unclassified", name="North Lane")
    m.street([(-200, -20), (-220, -200), (-180, -360), (-200, -520)], "track", tracktype="grade2")
    m.street([(300, -30), (320, -180), (250, -330), (-180, -360)], "track", tracktype="grade3")
    m.street([(70, 140), (240, 150), (380, 220), (520, 210)], "track", tracktype="grade4")
    m.street([(60, 0), (90, -60), (150, -70)], "service", name="Home Farm")
    m.street([(-200, -20), (-260, 40)], "service")
    m.way([(-520, 330), (-200, 320), (40, 330), (300, 322), (520, 326)], waterway="canal", name="Straight Cut", width=14)
    m.street([(46, 290), (42, 330), (46, 370)], "unclassified", name="North Lane", bridge="yes", layer=1)
    m.street([(46, 370), (60, 520)], "unclassified", name="North Lane")
    for x in range(-480, 520, 160):
        m.way([(x, 310), (x + 8, 160), (x, 20)], waterway="ditch")
    m.way([(-520, -250), (-300, -240), (-100, -180), (100, -200), (300, -260), (520, -240)], waterway="stream")
    xs = [-520, -300, -205, 60, 330, 520]
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        m.area([(a + 4, 15), (b - 4, 15), (b - 4, 300), (a + 4, 300)], landuse="farmland" if k % 3 else "meadow")
        m.area([(a + 4, -45), (b - 4, -45), (b - 4, -175), (a + 4, -175)], landuse="farmland" if k % 2 else "meadow")
        m.area([(a + 4, -270), (b - 4, -270), (b - 4, -345), (a + 4, -345)], landuse="farmland")
        m.area([(a + 4, 350), (b - 4, 350), (b - 4, 510), (a + 4, 510)], landuse="farmland" if k % 2 else "meadow")
        m.way([(b, 20), (b, 300)], barrier="hedge")
    m.area([(-510, -380), (-240, -380), (-240, -510), (-510, -510)], landuse="forest")
    m.area([(-150, -390), (500, -360), (500, -510), (-150, -510)], landuse="farmland")
    m.area([(80, -120), (190, -120), (190, -48), (80, -48)], landuse="farmyard")
    m.put(m.box(120, -95, 40, 18), building="barn")
    m.put(m.box(165, -95, 22, 30), building="cowshed")
    m.put(m.box(110, -30, 12, 9), building="farm")
    m.put(ring(182, -66, 4, 12), man_made="silo")
    m.put(m.box(-275, 60, 30, 14, 0.4), building="farm_auxiliary")
    m.put(m.box(-245, 75, 10, 8, 0.4), building="house")
    m.way([(70, 20), (78, 130)], natural="tree_row")
    m.area(ring(-420, -100, 22, 12, 0.7, 0.1, m.r), natural="water", water="pond")
    return m


def ground(name: str, X, Y):
    """The invented heights above the sea at (X, Y), metres."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    wave = 0.4 * np.sin(X / 61.0 + 0.7) * np.sin(Y / 47.0)
    if name == "village":
        return 62 + 0.035 * Y + 9 * np.exp(-((X + 150) ** 2 + (Y - 330) ** 2) / 200.0 ** 2) + wave * 2
    if name == "port":
        return np.where(Y > -110, 4.2, 0.0) + 0.1 * wave
    if name == "industrial":
        return 31 + 0.004 * X + 0.5 * wave
    if name == "river":
        p = np.array(river_line())
        d = np.full(X.shape, np.inf)                       # a valley: flat water, banks, gentle slopes behind them
        for (ax, ay), (bx, by) in zip(p[:-1], p[1:]):
            q = np.clip(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
            d = np.minimum(d, np.sqrt((ax + q * (bx - ax) - X) ** 2 + (ay + q * (by - ay) - Y) ** 2))
        e = np.clip((d - 34) / 22, 0, 1)
        return 11 - 0.0006 * X + 1.9 * e + np.clip(d - 56, 0, None) * 0.018 + wave * e
    if name == "coast":
        s = np.interp(X, [-600, -430, -300, -180, -60, 60, 150, 260, 400, 600], [-60, -90, -40, -70, -10, 30, -30, -20, 60, 70])
        d = Y - s
        isl = np.exp(-((X + 300) ** 2 + ((Y + 260) / 0.7) ** 2) / 45.0 ** 2) * 9
        return np.maximum(np.where(d > 0, np.minimum(d * 0.045, 4) + 6 * np.exp(-((d - 85) / 30) ** 2)
                                   + np.clip((d - 150) * 0.02, 0, 9), 0.0), isl) + 0.2 * wave * (d > 40)
    return 3.0 + 0.0015 * Y + 0.25 * wave                # farmland


def build(name: str) -> Map:
    return globals()[name]()


def big(kind: str, side: float, seed: int = 9) -> Map:
    """A made-up map of ``side`` m a side: "town" = blocks of streets full of houses, "country" = lanes, fields, woods, some
    villages."""
    m = _new(seed)
    r, h = m.r, side / 2
    grid = 95.0 if kind == "town" else 620.0
    n = int(side / grid)
    X = [[(-h + (i + 0.5) * side / n + r.uniform(-0.13, 0.13) * grid, -h + (j + 0.5) * side / n + r.uniform(-0.13, 0.13) * grid)
          for i in range(n)] for j in range(n)]
    lines = []
    for j in range(n):
        for i in range(n):
            for a, b in ((i + 1, j), (i, j + 1)):
                if a < n and b < n and r.random() < 0.88:
                    lines.append((X[j][i], X[b][a], "residential" if kind == "town" and (i % 4 or b != j) else "unclassified"))
    for a, b, what in lines:
        mid = ((a[0] + b[0]) / 2 + r.uniform(-6, 6), (a[1] + b[1]) / 2 + r.uniform(-6, 6))
        m.way([a, mid, b], highway=what, name=f"Street {len(m.ways)}")
    for a, b, _what in lines:                              # houses beside the streets, off the crossings
        L = math.dist(a, b)
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        some = kind == "town" or r.random() < 0.22
        s = 26.0
        while some and s < L - 24:
            for side_ in (1, -1):
                w, d = r.uniform(7, 11), r.uniform(7, 10)
                o = side_ * 16.5
                c = (a[0] + t[0] * s - t[1] * o, a[1] + t[1] * s + t[0] * o)
                m.area(m.box(c[0], c[1], w, d, math.atan2(t[1], t[0]), 0.1), building=r.choice(("house", "yes", "apartments")))
            s += 15.0 if kind == "town" else 38.0
    for j in range(n - 1):
        for i in range(n - 1):
            block = [X[j][i], X[j][i + 1], X[j + 1][i + 1], X[j + 1][i]]
            what = "residential" if kind == "town" else r.choice(("farmland", "farmland", "meadow", "forest", "farmland"))
            m.area(block, landuse=what)
            if kind == "country":
                c = np.mean(block, 0)
                m.way([X[j][i], (c[0] - 60, c[1] - 20), (c[0] + 90, c[1] + 40)], highway="track")
                if r.random() < 0.25:
                    m.area(ring(c[0] + 120, c[1] - 120, r.uniform(15, 60), 20, 0.7, 0.1, r), natural="water", water="pond")
    for k in range(3 if kind == "town" else 14):
        y = -h + (k + 0.5) * side / (3 if kind == "town" else 14)
        m.way(curve([(-h - 50, y), (-h / 2, y + 40), (0, y - 30), (h / 2, y + 60), (h + 50, y)], 12), waterway="stream")
    return m


# ---------------------------------------------------------------------------------------------------------- the sheet

def make_place(name: str, data: dict | None = None):
    """The invented place made with ``core/real_place.py`` from its sample file."""
    from fresing_render.core import mapdata, real_place, terrain
    m = mapdata.read(json.dumps(data).encode() if data else FOLDER / f"{name}.json")
    t = terrain.Terrain.new(SIZE[name], SIZE[name], 1.0)
    X, Y = t.grid(t.whole())
    return real_place.make(m, LAT, LON, SIZE[name], step=1.0, ground=ground(name, X, Y))


def sheet(path: Path, only=NAMES) -> None:
    from PIL import Image, ImageDraw, ImageFont
    font = lambda s: ImageFont.load_default(size=s)                                                    # noqa: E731
    cell, head, foot = 900, 60, 150
    cols = min(3, len(only))
    rows = -(-len(only) // cols)
    out = Image.new("RGB", (cols * (cell + 24) + 24, rows * (cell + head + foot + 24) + 24 + 50), "white")
    d = ImageDraw.Draw(out)
    for k, name in enumerate(only):
        pl = make_place(name)
        x, y = 24 + (k % cols) * (cell + 24), 24 + (k // cols) * (cell + head + foot + 24)
        out.paste(draw(pl).resize((cell, cell), Image.LANCZOS), (x, y + head))
        d.text((x, y + 8), WORDS[name], fill="black", font=font(34))
        c = pl.counts
        side = SIZE[name]
        lines = [f"{side} m x {side} m, invented · made in {sum(pl.seconds.values()):.1f} s",
                 f"{plural(c['roads'], 'street')} ({c['road_m'] / 1000:.1f} km), {plural(c['crossings'], 'crossing')}, "
                 f"{plural(c['bridges'], 'bridge')}, {plural(c['tunnels'], 'tunnel')}",
                 f"{plural(c['buildings'], 'building')}, {plural(c['waters'], 'lake or sea', 'lakes or seas')}, "
                 f"{plural(c['rivers'], 'river')}, {c['trees']:,} trees, {c['bushes']:,} bushes"]
        for i, s in enumerate(lines):
            d.text((x, y + head + cell + 10 + 34 * i), s, fill=(60, 60, 60), font=font(24))
        print(name, pl.counts, pl.warnings, pl.notes, pl.left_out, sep="\n  ")
    d.text((24, out.height - 48), "Open dots = where streets join. Red dashes = a bridge that is left open. Dotted = a tunnel, left "
           "out. Green dots = trees. Yellow = the pick (z = 0).", fill=(60, 60, 60), font=font(24))
    path.parent.mkdir(parents=True, exist_ok=True)
    out.save(path)


def draw(pl, scale: int = 3):
    """The place as a map: the terrain's own picture, with the roads, roofs and waters as they will stand."""
    from PIL import Image, ImageDraw
    from fresing_render.core import terrain as T, water as W
    t = pl.terrain
    img = np.asarray(T.map_picture(t))
    if img.dtype != np.uint8:
        img = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    img = img[..., :3].copy()
    sea = np.zeros(t.shape, bool)
    if pl.sea is not None:
        sea = t.h < pl.sea if pl.coast is None else pl.coast.sea      # (a polder behind the dunes is no sea)
    for b in W.sync(t).bodies:
        rs, cs = b.win
        sea[rs, cs] |= b.wet
    img[sea] = (0.35 * img[sea] + 0.65 * np.array([70, 130, 180])).astype(np.uint8)
    im = Image.fromarray(img[::-1]).resize((t.shape[1] * scale, t.shape[0] * scale), Image.BILINEAR)
    d = ImageDraw.Draw(im)
    x0, y0 = t.origin

    def px(p):
        return [((float(a) - x0) / t.step * scale, (t.shape[0] - 1 - (float(b) - y0) / t.step) * scale) for a, b in p]

    for r in sorted((s for s in t.stamps if s.KIND == "road"), key=lambda s: s.order):
        q = px(r.line().xy)
        d.line(q, fill=(120, 120, 118), width=max(int(2 * r.outer * scale / t.step), 2), joint="curve")
    for r in sorted((s for s in t.stamps if s.KIND == "road"), key=lambda s: -s.order):
        col = {1: (190, 178, 150), 6: (150, 128, 100), 4: (196, 196, 192), 2: (222, 205, 160)}.get(r.slot, (88, 90, 96))
        d.line(px(r.line().xy), fill=col, width=max(int(r.width * scale / t.step), 2), joint="curve")
    ws = pl.workshop
    for room in ws.rooms:
        q = px([ws.nodes[n] for n in room.nodes])
        if room.roof == "open":
            d.polygon(q, fill=(170, 185, 140), outline=(60, 40, 40))
            continue
        col = {"pitched": (176, 92, 72), "mono": (186, 120, 84), "sawtooth": (120, 130, 150)}.get(room.roof, (206, 200, 192))
        d.polygon(q, fill=col, outline=(70, 50, 45))
    for ly in pl.scatter.layers:
        if ly.kind == "grass":
            continue
        p = pl.scatter.layer_points(ly.id)
        rad = {"bush": 0.9}.get(ly.kind, 3.0) * scale / t.step
        col = {"bush": (96, 130, 70), "conifer": (38, 80, 58)}.get(ly.kind, (58, 104, 52))
        for a, b in px(zip(p["x"], p["y"])):
            d.ellipse((a - rad, b - rad, a + rad, b + rad), fill=col, outline=(40, 70, 40) if rad > 4 else None)
    for b in pl.bridges:
        q = px(b.points)
        d.line(q, fill=(235, 225, 215), width=max(int(b.width * scale / t.step), 3))
        d.line(q, fill=(200, 30, 30), width=5)
    for b in pl.tunnels:
        a = np.array(px(b.points))
        for u, v in zip(a[:-1], a[1:]):
            n = max(int(math.dist(u, v) / 14), 1)
            for i in range(n):
                c = u + (v - u) * i / n
                d.ellipse((c[0] - 3, c[1] - 3, c[0] + 3, c[1] + 3), fill=(120, 40, 130))
    for c in pl.crossings:
        (a, b), = px([c.at])
        d.ellipse((a - 9, b - 9, a + 9, b + 9), outline=(255, 255, 255), width=4)
    (a, b), = px([(0, 0)])
    d.ellipse((a - 8, b - 8, a + 8, b + 8), fill=(250, 210, 40), outline="black")
    return im


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", type=Path)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        (FOLDER / f"{name}.json").write_text(json.dumps(build(name).data(), separators=(",", ":")) + "\n", encoding="utf-8")
    if a.sheet:
        sheet(a.sheet, tuple(a.only.split(",")) if a.only else NAMES)


if __name__ == "__main__":
    main()
