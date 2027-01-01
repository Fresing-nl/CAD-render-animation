"""Four invented railways as map answers (task 0906a): a country line, a station, a yard, a port with a tram – everything in
them is made up, they lie in the middle of the Atlantic. Never a real place's data in the repository.

    ~/venv/bin/python tools/make_test_rails.py            # writes tests/data/rails/<name>.json (Overpass JSON)

Each is a **net of tracks first** (``core/rail_net.py``: real turnouts, bends, distances) and then drawn as a map draws it:
points 10 – 60 m apart, up to half a metre beside the track, cut in pieces at the turnouts, with the tags a map gives –
or leaves out. So a test can compare what comes out with what really lay there (``truth(name)``).

``big(km, side)`` = a made-up country map with so many kilometres of track, for the speed measurements."""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "tools"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import make_test_places as MP                             # noqa: E402

from fresing_render.core import rail_make as MK           # noqa: E402
from fresing_render.core import rail_net as N             # noqa: E402
from fresing_render.core import rail_points as RP         # noqa: E402
from fresing_render.core import rail_types as RT          # noqa: E402

LAT, LON = MP.LAT, MP.LON
FOLDER = ROOT / "tests" / "data" / "rails"
NAMES = ("country", "station", "yard", "port")
SIZE = {"country": 1000, "station": 1000, "yard": 1000, "port": 800}
WORDS = {"country": "Country line", "station": "Station", "yard": "Yard", "port": "Port and tram"}


# ------------------------------------------------------------------------------------------------- a net drawn as a map

def draw(m: MP.Map, net: N.Net, tags: dict, r: random.Random, rough: float = 0.35, step: float = 30.0, cut: bool = True,
         spans=(), marks: bool = True, shares=None) -> dict:
    """The tracks of ``net`` as ways of the map ``m``: ``tags`` per track (a dict, or a function of the track). ``spans`` =
    [(track, from metre, to metre, tags)] pieces with tags of their own (a bridge); ``shares`` = {track: {metre: (x, y)}} points
    a street has too. -> {turnout id: the map's place of it}."""
    w = N.work(net)
    nodes: dict = {i: {} for i in w.tracks}                # track -> {metre: (x, y)} places it shares with others
    where = {}
    for p in net.points:
        row = RT.POINTS[p.row]
        if row.shape in ("simple", "three_way"):
            t = RP.sizes(row, w.tracks[p.on].gauge)[0]
            at = float(p.m) + p.way * 0.4 * t
            q = tuple(w.tracks[p.on].line.at(at)[0].round(3).tolist())
            nodes[p.on][at] = q
            where[p.id] = q
            if marks:
                m.node(q, railway="switch")
        elif row.shape in ("diamond", "single_slip", "double_slip"):
            n = w.nodes[p.id]
            q = tuple(w.tracks[p.on].line.at(n.mid[0])[0].round(3).tolist())
            nodes[p.on][n.mid[0]], nodes[p.other][n.mid[1]] = q, q
            where[p.id] = q
            if marks:
                more = {} if row.shape == "diamond" else {"railway__switch": row.shape}
                m.node(q, railway="railway_crossing" if row.shape == "diamond" else "switch", **more)
    for i, lt in w.tracks.items():
        if "/" in i:
            continue
        t = lt.track
        own = {**nodes[i], **(shares or {}).get(i, {})}
        a, b = 0.0, lt.length
        for e, at in ((t.start, 0.0), (t.end, lt.length)):
            pid = e.partition(":")[0]
            if pid in where:
                own[at] = where[pid]
        for tid, u, v, _tg in spans:
            if tid == i:
                own.setdefault(u, None)
                own.setdefault(v, None)
        s, m0 = [], a
        while m0 < b:
            s.append(m0)
            k = abs(float(lt.line.k(m0)))
            m0 += min(step * r.uniform(0.7, 1.3), max(math.sqrt(8 * 0.25 / max(k, 1e-9)), 6.0))
        s = [v for v in [*s, b] if all(abs(v - k) > 9.0 for k in own)] + list(own)
        s = sorted(set(s))
        phase, long = r.uniform(0, 6.3), r.uniform(90, 160)
        pts = []
        for v in s:
            q = own.get(v)
            if q is None:
                o = rough * (0.7 * math.sin(phase + v / long * 6.283) + 0.3 * r.uniform(-1, 1))
                q = tuple(lt.line.side(v, o).round(3).tolist())
            pts.append(q)
        tg = tags(t) if callable(tags) else tags.get(i, tags.get("", {}))
        cuts = sorted({0, len(s) - 1} | ({k for k, v in enumerate(s) if v in own and v not in (shares or {}).get(i, {})} if cut else set()))
        for x, y in zip(cuts, cuts[1:]):
            more = {}
            for tid, u, v, extra in spans:
                if tid == i and u - 1e-6 <= s[x] and s[y] <= v + 1e-6:
                    more = extra
            m.way(pts[x:y + 1], **{**tg, **more})
    return where


def ladder(net, on: str, m: float, offsets, length: float, side: str, use: str, both: bool = True, row: str = "1:9", **kw):
    """Tracks at ``offsets`` metres beside a straight track, by a ladder of turnouts at one end or both. -> (net, ids)."""
    w = N.work(net)
    ln = w.tracks[on].line
    R = RT.POINTS[row]
    al = RP.angle(R)
    t, _long, _r = RP.sizes(R)
    hand = 1 if side == "left" else -1
    h = float(ln.heading(m))
    d, n = np.array([math.cos(h), math.sin(h)]), hand * np.array([-math.sin(h), math.cos(h)])
    first = ln.at(m)[0] + t * d
    far = 2 * (offsets[-1] / math.tan(al) + t) + length - 2 * t
    last = first + far * d
    out, back = side, "right" if side == "left" else "left"

    def corner(o, end):
        x = o / math.tan(al)
        return tuple((first + x * d + o * n if not end else last - x * d + o * n).tolist())
    a = net.free_id("w")
    net = net.put(N.Points(a, row, on, m, 1, out))
    outer = net.free_id("t")
    if both:
        b = net.free_id("w")
        net = net.put(N.Points(b, row, on, m + far + 2 * t, -1, back))
        net = net.put(N.Track(outer, (corner(offsets[-1], 0), corner(offsets[-1], 1)), (R.r, R.r), start=a, end=b, use=use, **kw))
    else:
        end = corner(offsets[-1], 0)
        net = net.put(N.Track(outer, (end, tuple((np.array(end) + length * d).tolist())), (R.r,), start=a, use=use, **kw))
    ids = []
    for o in offsets[:-1]:
        ln2 = N.work(net).tracks[outer].line
        x = np.array(corner(o, 0)) - t * (math.cos(al) * d + math.sin(al) * n)
        p = net.free_id("w")
        net = net.put(N.Points(p, row, outer, float(ln2.locate(*x)[0]), 1, back))
        tid = net.free_id("t")
        if both:
            y = np.array(corner(o, 1)) + t * (math.cos(al) * d - math.sin(al) * n)
            q = net.free_id("w")
            net = net.put(N.Points(q, row, outer, float(ln2.locate(*y)[0]), -1, out))
            net = net.put(N.Track(tid, start=p, end=q, use=use, **kw))
        else:
            net = net.put(N.Track(tid, (tuple((np.array(corner(o, 0)) + (length + (offsets[-1] - o) / math.tan(al)) * d).tolist()),),
                                  start=p, use=use, **kw))
        ids.append(tid)
    return net, [*ids, outer]


def stub(net, on: str, m: float, o: float, length: float, row: str, use: str, way: int = 1, **kw):
    """A track that leaves a straight one and runs ``length`` metres beside it, ``o`` to its left (- = right)."""
    ln = N.work(net).tracks[on].line
    R = RT.POINTS[row]
    a = m + way * (RP.sizes(R)[0] + abs(o) * R.n)
    pts = [tuple(ln.side(v, o).tolist()) for v in (a, a + way * length)]
    return MK.branch(net, on, m, pts, row, way, use, **{"radii": (R.r,), **kw})


# ------------------------------------------------------------------------------------------------------------- the four

def country() -> tuple:
    """A line of two tracks in a wide bend, a loop, two crossovers, a branch line through a hill, a river, a street under
    it and one over it, two level crossings, an old line."""
    m, r = MP._new(31), random.Random(31)
    net = N.Net("NL").put(
        N.Track("a", ((-640, -170), (-60, -60), (660, 260)), (1500,), use="main"),
        N.Track("b", beside=("a", -4.0), use="main"))
    net, _p, _q, loop = MK.passing(net, "b", 330.0, 760.0, "right", 4.5, "NL 1:9", "yard")
    net, *_ = MK.crossover(net, "a", "b", 215.0, 1, "NL 1:15")
    net, _w, br = MK.branch(net, "a", 700.0, [(330, 270), (420, 640)], "NL 1:15", 1, "side", radii=(400,))
    w = N.work(net)
    a, b = w.tracks["a"].line, w.tracks["b"].line
    main = dict(railway="rail", gauge=1435, usage="main", electrified="contact_line", voltage=1500, frequency=0, maxspeed=140)
    side = dict(railway="rail", gauge=1435, usage="branch", maxspeed=80)
    tags = {"a": main, "b": main, loop: dict(railway="rail", service="siding", gauge=1435), br: side,
            "": dict(railway="rail", service="crossover", gauge=1435)}
    spans = []
    # a river and a street under the line
    for tid, ln in (("a", a), ("b", b)):
        s1 = float(ln.locate(-470, -135)[0])
        s2 = float(ln.locate(265, 60)[0])
        spans += [(tid, s1 - 14, s1 + 14, dict(bridge="yes", layer=1)), (tid, s2 - 9, s2 + 9, dict(bridge="yes", layer=1))]
    lb = w.tracks[br].line
    t0 = float(lb.locate(370, 430)[0])
    t1 = float(lb.locate(255, 118)[0])                     # Mill Road again, under the branch line
    spans.append((br, t1 - 10, t1 + 10, dict(bridge="yes", layer=1)))
    spans.append((br, t0, t0 + 120, dict(tunnel="yes", layer=-1)))
    xs = []
    shares = {"a": {}, "b": {}}
    for s in (150.0, 1040.0):
        x = tuple(a.at(s)[0].round(3).tolist())
        sb = float(b.locate(*x)[0])
        y = tuple(b.at(sb)[0].round(3).tolist())
        shares["a"][s], shares["b"][sb] = x, y
        xs.append((x, y))
    draw(m, net, tags, r, spans=spans, shares=shares)
    m.way([(-520, 660), (-480, 200), (-465, -100), (-475, -170), (-520, -640)], waterway="river", width=12, name="Brook")
    p = np.array([265.0, 60.0])
    q = a.at(float(a.locate(*p)[0]))[0]
    m.street([(300, -640), (275, -120), tuple((q + (1, 2)).tolist()), (250, 260), (90, 640)], "secondary", name="Mill Road", lanes=2)
    c = a.at(560.0)[0]
    m.street([tuple((c + v).tolist()) for v in ((60, -640), (30, -60))], "tertiary", name="High Bridge Road")
    m.way([tuple((c + v).tolist()) for v in ((30, -60), (-22, 45))], highway="tertiary", name="High Bridge Road", bridge="yes", layer=1)
    m.street([tuple((c + v).tolist()) for v in ((-22, 45), (-60, 300), (-60, 640))], "tertiary", name="High Bridge Road")
    x, y = xs[0]
    for v, kind in ((x, "level_crossing"), (y, "level_crossing")):
        m.node(v, railway=kind, crossing__barrier="half", crossing__light="yes")
    _cross(m, [(-430, 640), (-520, 120)], [x, y], [(-480, -300), (-470, -640)], highway="unclassified", name="Farm Lane")
    x, y = xs[1]
    m.node(x, railway="crossing")
    _cross(m, [(300, 460), (350, 200)], [x, y], [(400, -40), (420, -300)], highway="path")
    for k, s in enumerate((120.0, 700.0, 1010.0)):
        q = a.side(s, 2.6)
        m.node(q, railway="signal", railway__signal__direction="forward", ref=f"S{k + 1}")
    m.node(a.side(400.0, 3.0), railway="milestone", railway__position="12.4")
    m.way([(-640, 420), (-200, 300), (300, 420), (640, 610)], railway="abandoned")
    m.way([(-640, 390), (-300, 330), (-260, 325)], railway="construction", construction="rail")
    m.area([(-640, 120), (-520, 130), (-430, 500), (-640, 520)], landuse="farmland")
    m.area([(400, -640), (640, -640), (640, -60), (420, -160)], landuse="farmland")
    m.area([(300, 440), (520, 420), (560, 600), (330, 610)], natural="wood", leaf_type="broadleaved")
    m.houses([(275, -120), (290, -420)], w=(8, 10))
    return m, net


def _cross(m, before, at, after, **tags):
    """A street that shares its points with the tracks it crosses, drawn from one side to the other."""
    a, b = np.array(before[-1]), np.array(after[0])
    at = sorted(at, key=lambda q: float((np.array(q) - a) @ (b - a)))
    m.way([*before, *(tuple(np.array(q).tolist()) for q in at), *after], **tags)


def station() -> tuple:
    """Twelve tracks: two through lines, four platform tracks on either side of them, two bays with buffers; crossovers and
    a scissors at the ends."""
    m, r = MP._new(32), random.Random(32)
    net = N.Net("NL").put(N.Track("a", ((-640, 0), (640, 0)), use="main"), N.Track("b", ((-640, -4.0), (640, -4.0)), use="main"))
    net, up = ladder(net, "a", 250.0, (11.0, 15.0, 26.0, 30.0), 250.0, "left", "side", row="NL 1:9")
    net, down = ladder(net, "b", 250.0, (11.0, 15.0, 26.0, 30.0), 250.0, "right", "side", row="NL 1:9")
    net, *_ = MK.crossover(net, "a", "b", 15.0, 1, "NL 1:15")
    net, *_ = MK.crossover(net, "a", "b", 225.0, -1, "NL 1:9")
    net, *_ = MK.crossover(net, "a", "b", 1105.0, 1, "NL 1:9")
    # two bays off the outer tracks
    bays = []
    for outer, side in ((up[-1], "left"), (down[-1], "right")):
        w = N.work(net)
        ln = w.tracks[outer].line
        s = float(ln.locate(-120, 30.0 if side == "left" else -34.0)[0])
        way = 1 if ln.at(s)[1][0] > 0 else -1
        net, _p, t = stub(net, outer, s, (11.0 if side == "left" else -11.0) * way, 150.0, "NL 1:9", "yard", way)
        net = net.put(N.Points(net.free_id("b"), "buffer", t))
        bays.append(t)
    main = dict(railway="rail", gauge=1435, usage="main", electrified="contact_line", voltage=1500, maxspeed=130)
    plat = dict(railway="rail", gauge=1435, usage="main", electrified="contact_line", voltage=1500, maxspeed=80)
    tags = {"a": main, "b": main, "": dict(railway="rail", gauge=1435, service="crossover")}
    for k, i in enumerate((*up, *down)):
        tags[i] = {**plat, "railway__track_ref": str(k + 3)}
    for k, i in enumerate(bays):
        tags[i] = dict(railway="rail", gauge=1435, service="siding", railway__track_ref=str(k + 11))
    draw(m, net, tags, r, step=40.0)
    w = N.work(net)
    for t in bays:
        m.node(_last(m, w.tracks[t].line.end[:2]), railway="buffer_stop")
    for y0, y1 in ((2.0, 9.0), (17.0, 24.0), (-13.0, -6.0), (-28.0, -21.0)):
        m.area([(-110, y0), (110, y0), (110, y1), (-110, y1)], railway="platform", public_transport="platform")
    m.area([(-60, 60), (60, 60), (60, 85), (-60, 85)], building="train_station", building__levels="2", name="Invented Central")
    m.street([(-640, 110), (640, 110)], "secondary", name="Station Street")
    m.street([(0, 110), (0, 640)], "residential", name="Hotel Street")
    m.street([(-640, -120), (640, -120)], "residential", name="Rear Street")
    m.way([(180, -120), (185, 110)], highway="footway", bridge="yes", layer="1")
    m.houses([(-640, 110), (640, 110)], sides=(1,))
    m.houses([(-640, -120), (640, -120)], sides=(-1,))
    m.area([(-640, -100), (640, -100), (640, 55), (-640, 55)], landuse="railway")
    return m, net


def _last(m, p):
    """The map's own point nearest to a place."""
    return min(m.nodes, key=lambda q: math.dist(q, p))


def yard() -> tuple:
    """Ten yard tracks between two ladders, an engine track with a turntable and its stalls, a double slip, a derailer, a
    factory track over a street."""
    m, r = MP._new(33), random.Random(33)
    net = N.Net("DE").put(N.Track("a", ((-640, -40), (640, -40)), use="side"))
    net, tr = ladder(net, "a", 40.0, tuple(4.75 * k for k in range(1, 11)), 150.0, "left", "yard")
    # a second line that crosses the first by a slip
    c = np.array([455.0, -40.0])
    u = np.array([math.cos(RP.angle(RT.POINTS["1:9"])), -math.sin(RP.angle(RT.POINTS["1:9"]))])
    net = net.put(N.Track("c", (tuple((c - 25 * u).tolist()), tuple((c + 130 * u).tolist())), use="yard"))
    net = net.put(N.Points("s1", "double slip 1:9", "a", 1095.0, other="c"))
    # the engine track with the turntable
    net, _p, e = MK.branch(net, "a", 120.0, [(-430, -53), (-280, -95), (-190, -95)], "1:9", 1, "yard")
    net = net.put(N.Points("d1", "turntable", at=(-160.0, -95.0, 0.0)), N.replace(net.track(e), end="d1"))
    for k, a in enumerate((-40, -20, 0, 20)):
        v = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        net = net.put(N.Track(f"r{k}", (tuple((np.array([-160, -95]) + 14 * v).tolist()),
                                        tuple((np.array([-160, -95]) + 52 * v).tolist())), use="yard", start="d1"))
    net, _p, f = MK.branch(net, "a", 760.0, [(300, -95), (330, -300), (330, -420)], "1:7", 1, "industry")
    t = dict(railway="rail", gauge=1435, service="yard")
    tags = {"a": dict(railway="rail", gauge=1435, usage="branch", maxspeed=60), "": t,
            f: dict(railway="rail", gauge=1435, service="spur", usage="industrial")}
    for k, i in enumerate(tr):
        tags[i] = {**t, "railway__track_ref": str(k + 1)}
    draw(m, net, tags, r, step=45.0)
    m.area([(-160 + 10.5 * math.cos(a), -95 + 10.5 * math.sin(a)) for a in np.linspace(0, 6.283, 17)[:-1]], railway="turntable")
    w = N.work(net)
    ln = w.tracks[tr[2]].line
    m.node(ln.at(170.0)[0], railway="derail")
    g = w.tracks[f].line
    s = next(v for v in np.arange(20.0, g.length, 0.5) if g.at(v)[0][1] < -200.0)
    x = g.at(s)[0]
    m.node(x, railway="level_crossing")
    m.street([(-640, -200), tuple(x.tolist()), (640, -200)], "tertiary", name="Factory Road")
    m.area([(340, -440), (420, -440), (420, -330), (340, -330)], building="industrial", building__levels="2")
    m.area([(-125, -130), (-105, -135), (-100, -55), (-120, -58)], building="industrial", name="Engine shed")
    m.area([(-640, -190), (640, -190), (640, 30), (-640, 30)], landuse="railway")
    return m, net


def port() -> tuple:
    """Quay tracks in paving, tight bends into the port, a storage track with buffers, a street along the rails, an old
    track; a tram on two tracks in a street with a turning loop, a metro under the ground."""
    m, r = MP._new(34), random.Random(34)
    net = N.Net("NL").put(N.Track("a", ((-540, -60), (-250, -60), (-60, -210), (420, -210)), (230, 230), use="port"))
    net, _p, q2 = stub(net, "a", 620.0, -4.5, 330.0, "NL 1:9", "port")
    net, *_ = MK.crossover(net, "a", q2, 760.0, 1, "NL 1:9")
    net, _p, s1 = stub(net, "a", 60.0, 4.75, 115.0, "NL 1:9", "yard")
    net, _p, s2 = stub(net, s1, 68.0, 4.75, 90.0, "NL 1:9", "yard")
    net = net.put(N.Track("u", ((-540, 200), (0, 200), (160, 330), (540, 330)), (60, 60), use="tram", type="tram_street"),
                  N.Track("v", beside=("u", 3.0), use="tram", type="tram_street"))
    net, _p, lp = MK.branch(net, "u", 330.0, [(-160, 150), (-120, 110), (-60, 110), (-60, 60)], "tram 25", 1, "tram")
    port_ = dict(railway="rail", gauge=1435, usage="industrial")
    tram = dict(railway="tram", gauge=1435, electrified="contact_line", voltage=600, maxspeed=50)
    tags = {"a": port_, "": port_, s1: dict(railway="rail", gauge=1435, service="yard"),
            s2: dict(railway="rail", gauge=1435, service="yard"), "u": tram, "v": tram, lp: {**tram, "service": "siding"}}
    draw(m, net, tags, r, step=25.0)
    m.way([(-540, -300), (-100, -300), (-60, -221), (440, -221), (440, -300), (540, -300)], natural="coastline")
    m.way([(-60, -221), (440, -221)], man_made="quay")
    m.street([(-540, 201.5), (0, 201.5), (160, 331.5), (540, 331.5)], "secondary", name="Tram Street", lanes=2)
    m.street([(-540, 40), (540, 40)], "tertiary", name="Harbour Road", surface="asphalt")
    m.street([(40, 40), (40, -190), (430, -190)], "service", name="Quay Road", surface="concrete")
    m.way([(-540, 100), (540, 100)], railway="subway", tunnel="yes", layer="-2", gauge=1435)
    m.way([(-540, -130), (-300, -130), (-160, -190)], railway="disused")
    m.area([(-540, 20), (-540, -299), (-100, -299), (-60, -220), (440, -220), (440, 20)], landuse="harbour")
    for x in (120, 220, 320):
        m.area([(x, -170), (x + 60, -170), (x + 60, -130), (x, -130)], building="warehouse", building__levels="1")
    m.houses([(-540, 201), (0, 201)], back=16)
    return m, net


MAKERS = {"country": country, "station": station, "yard": yard, "port": port}


def truth(name: str) -> N.Net:
    """The net a place was drawn from."""
    return MAKERS[name]()[1]


def made(name: str) -> dict:
    return MAKERS[name]()[0].data(LAT, LON)


def ground(name: str, X, Y) -> np.ndarray:
    """The invented heights (m above the sea) of each place."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    if name == "country":
        z = 6.0 + 3.0 * np.sin(X / 420.0 + 0.5) * np.cos(Y / 510.0)
        return z + 24.0 * np.exp(-(((X - 380.0) / 120.0) ** 2 + ((Y - 520.0) / 75.0) ** 2))
    if name == "port":
        return np.where(Y > -221.0, 3.0, 3.0) + 0.004 * np.maximum(Y, 0.0)
    return 5.0 + 0.6 * np.sin(X / 300.0) * np.cos(Y / 260.0)


def big(km: float = 30.0, side: float = 5000.0, seed: int = 5) -> dict:
    """Lines of two tracks with stations of ladders all over a square of ``side`` metres: about ``km`` km of track."""
    m, r = MP._new(seed), random.Random(seed)
    net = N.Net("NL")
    h = 0.5 * side + 60
    made_ = 0.0
    k = 0
    tags = {}
    main = dict(railway="rail", gauge=1435, usage="main", maxspeed=120)
    while made_ < km * 1000.0:
        y = -0.42 * side + 0.84 * side * ((k * 0.382) % 1.0)
        b = r.uniform(-60, 60)
        x1 = r.uniform(-0.3, -0.1) * side
        i, j = f"a{k}", f"b{k}"
        sub = N.Net("NL").put(N.Track(i, ((-h, y), (x1, y), (x1 + 0.45 * side, y + b), (h, y + b)), (2000, 2000), use="main"),
                              N.Track(j, beside=(i, -4.0), use="main"))
        tags[i] = tags[j] = main
        sub, ids = ladder(sub, i, 200.0, (8.5, 13.0, 17.5, 22.0), 250.0, "left", "yard", row="NL 1:9") if k % 3 else (sub, [])
        w = N.work(sub)
        ren = {t.id: f"{t.id}k{k}" if t.id not in (i, j) else t.id for t in sub.tracks}
        pre = {p.id: f"{p.id}k{k}" for p in sub.points}
        for t in sub.tracks:
            net = net.put(N.replace(t, id=ren[t.id], start=pre.get(t.start, ""), end=pre.get(t.end, "")))
        for p in sub.points:
            net = net.put(N.replace(p, id=pre[p.id], on=ren[p.on]))
        made_ += sum(t.length for t in w.tracks.values())
        k += 1
    tags[""] = dict(railway="rail", gauge=1435, service="yard")
    draw(m, net, tags, r, step=40.0)
    return m.data(LAT, LON)


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        text = json.dumps(made(name), separators=(",", ":"))
        (FOLDER / f"{name}.json").write_text(text, encoding="utf-8")
        w = N.work(truth(name))
        print(f"{name}: {len(text) // 1024} kB, {len(w.net.tracks)} tracks, {len(w.net.points)} turnouts and crossings, "
              f"{sum(t.length for i, t in w.tracks.items() if '/' not in i):.0f} m; {len(w.problems)} things to say")
        for p in w.problems:
            print("   ", p.words)


if __name__ == "__main__":
    main()
