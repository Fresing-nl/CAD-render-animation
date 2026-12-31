"""An invented railway in ProRail's own form (task 0906c): what ``maps.prorail.nl`` answers, and the map of the same square –
everything in it is made up, it lies in the middle of the IJsselmeer. Never a real place's data in the repository.

    ~/venv/bin/python tools/make_test_prorail.py          # writes tests/data/place/prorail_nl.json (+ prorail_nl_map.json)

A double track through a bend with transitions, cant and a slope; a crossover (two turnouts 1 : 9) and a siding with a buffer;
a yard with a double slip and a plain crossing; masts, signals, a platform, a level crossing. In the map the same tracks lie
up to 0.6 m beside, and there are two lines ProRail does not have: a works' siding that goes on from ProRail's, and a tram.

``TRUTH`` of ``made()``: {track: ``rail_line.Line`` in the Dutch grid}, so a test can measure against it."""

from __future__ import annotations

import json
import math
import random
import sys
import uuid
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "tools"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import make_test_places as MP                             # noqa: E402

from fresing_render.core import geo, place_nl             # noqa: E402
from fresing_render.core import place_prorail as PR       # noqa: E402
from fresing_render.core import rail_line as L            # noqa: E402

E0, N0 = 150_000.0, 530_000.0                             # open water
LAT, LON = (round(float(v), 6) for v in place_nl.from_rd(E0, N0))
SIZE = 1000.0
FOLDER = ROOT / "tests" / "data" / "place"
FILE, MAP_FILE = "prorail_nl.json", "prorail_nl_map.json"
A9 = math.atan(1.0 / 9.0)
TIP9 = 10.80                                              # m from the blades of a 1 : 9 to where its two ways meet


def _id(*what) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "fresing-test/" + "/".join(map(str, what))))


class _Rail:
    """The answers being made. Places in metres of the Dutch grid."""

    def __init__(self):
        self.rows = {a.key: [] for a in PR.LAYERS}
        self.truth, self.n = {}, 0
        self.height = lambda x: 5.0

    def row(self, key, shape=None, **a) -> None:
        self.n += 1
        a = {f: a.get(f) for f in PR.BY_KEY[key].fields}
        if "PUIC" in a and a["PUIC"] is None:
            a["PUIC"] = _id(key, self.n)
        self.rows[key].append({"attributes": a, **({"geometry": shape} if shape else {})})

    def track(self, name: str, at, pieces, legs=(("", ""), ("", "")), cant=0.0, branch="Main", way: str = "") -> L.Line:
        """``pieces`` [(length, bend, bend)] from the place ``at`` (x, y, direction); ``legs`` = the turnout and its side at each end;
        ``cant`` = mm in the tightest bend."""
        pieces = [e for e in pieces if e[0] > 1e-6]
        line = L.Line(*at, pieces)
        if not way:                                        # what lies in a turnout is a piece of its own
            own = [min(12.0, 0.3 * line.length) if e[0] else 0.0 for e in legs]
            pieces = [e for part in _split(pieces, [v for v in (own[0], line.length - own[1]) if 0.0 < v < line.length])
                      for e in part]
            self.truth[name] = line
        who, m = _id(name), 0.0
        top = max((max(abs(b), abs(c)) for _a, b, c in pieces), default=0.0)
        for i, (long, k0, k1) in enumerate(pieces):
            (p, q), h = line.at([m, m + long])[0], line.heading([m, m + long])
            kind = "Rechtstand" if k0 == k1 == 0.0 else "Boog" if k0 == k1 else "Overgangsboog"
            turn = "CCW" if k0 + k1 > 0 else "CW"
            leg = legs[0] if i == 0 and legs[0][0] else legs[1] if i == len(pieces) - 1 else ("", "")
            r = [None if k == 0.0 else round(1.0 / abs(k), 3) for k in (k0, k1)]
            self.row("line", {"paths": [[[round(float(v), 4) for v in e] for e in (p, q)]]}, SIGMATRAJECT_GUID=who,
                     M_SIGMATRAJECT_BEGIN=round(m, 4), M_SIGMATRAJECT_EIND=round(m + long, 4), VOLGNUMMER=i + 1, ELEMENT_TYPE=kind,
                     ELEMENT_LENGTE=round(long, 4), STRAAL_BEGIN=r[0], STRAAL_EIND=r[1],
                     ROTATIE_BEGIN=turn if k0 else None, ROTATIE_EIND=turn if k1 else None,
                     ARGUMENT_BEGIN=round(float(h[0]) % math.tau, 7), ARGUMENT_EIND=round(float(h[1]) % math.tau, 7),
                     KANTCODE=way or leg[1] or None, REF_WISSEL_KRUISING_PUIC=leg[0] or None,
                     REF_FUNCTIONELE_SPOORTAK_PUIC=_id("branch", branch))
            c = [0.0 if not top else round(-math.copysign(cant, k) * abs(k) / top, 1) if k else 0.0 for k in (k0, k1)]
            self.row("cant", SIGMATRAJECT_GUID=who, M_SIGMATRAJECT_BEGIN=round(m, 4), M_SIGMATRAJECT_EIND=round(m + long, 4),
                     VERKANTING_BEGIN=c[0], VERKANTING_EIND=c[1])
            m += long
        # heights: straight slopes 20 m long (what the ground does at x)
        s = np.linspace(0.0, line.length, max(2, math.ceil(line.length / 20.0) + 1))
        z = [self.height(float(x) - E0) for x in line.at(s)[0][:, 0]]
        for a, b, u, v in zip(s, s[1:], z, z[1:]):
            g = round(1000.0 * (v - u) / (b - a), 4)
            self.row("height", SIGMATRAJECT_GUID=who, M_SIGMATRAJECT_BEGIN=round(float(a), 4), M_SIGMATRAJECT_EIND=round(float(b), 4),
                     HOOGTE_BEGIN=round(u, 4), HOOGTE_EIND=round(v, 4), HELLING_BEGIN=g, HELLING_EIND=g)
        return line

    def turnout(self, i: str, name: str, kind: str, n: float, at) -> None:
        self.row("turnout", {"x": round(at[0], 4), "y": round(at[1], 4)}, REF_WISSEL_KRUISING_PUIC=i, REF_WISSEL_KRUISING_NAAM=name,
                 HOEKVERHOUDING=n, WISSEL_KRUISING_TYPE_SIGMA=kind)


def _bend(p0, h, first, shift, r, trans, turn, last):
    """(place, pieces) of a track ``shift`` m to the left of the one that starts at p0: straight, transition, bend, transition,
    straight, so that both stay the same distance apart."""
    way = math.copysign(1.0, turn)
    corner = [np.array(p0), np.array(p0) + first * L.unit(h)]
    corner.append(corner[1] + last * L.unit(h + turn))
    half = math.tan(0.5 * turn)
    u, v = L.unit(h), L.unit(h + turn)
    q = [corner[0] + shift * np.array([-u[1], u[0]]), corner[1] + shift * (np.array([-u[1], u[0]]) - half * u),
         corner[2] + shift * np.array([-v[1], v[0]])]
    ln = L.from_corners([tuple(e) for e in q], [r - way * shift], [(trans, trans)])
    return (float(ln.x[0]), float(ln.y[0]), float(ln.h[0])), [(float(a), float(b), float(c)) for a, b, c in zip(ln.L, ln.k0, ln.k1)]


def _split(pieces, at):
    """The pieces cut at the metres ``at``: [pieces, …]."""
    out, now, m, at = [], [], 0.0, list(at)
    for long, a, b in pieces:
        while at and at[0] < m + long - 1e-9:
            d = at.pop(0) - m
            k = a + (b - a) * d / long
            if d > 1e-9:
                now.append((d, a, k))
            out.append(now)
            now, m, long, a = [], m + d, long - d, k
        now.append((long, a, b))
        m += long
    return [*out, now]


def made() -> tuple:
    """(answers {layer: an answer}, the map, TRUTH)."""
    r = _Rail()
    def height(x):                                         # 6 per mille up from x = 100, rounded over 160 m
        u = min(max(x - 20.0, 0.0), 160.0)
        return 5.0 + 0.006 * (u * u / 320.0 + max(x - 180.0, 0.0))
    r.height = height
    # the two main tracks, 4 m apart, bent 25 degrees to the left at x = +150
    turn, long = math.radians(25.0), 700.0
    over = 4.0 / math.tan(A9)                              # m along the track between the two places where the ways meet
    cuts = {"A": [300.0, 460.0], "B": [300.0 + 2 * TIP9 + over]}                 # where the blades of the turnouts begin
    ends = {"A": ["", "t1", "t3", ""], "B": ["", "t2", ""]}
    hand = {"t1": "R", "t2": "R", "t3": "L"}               # the side of the straight way
    for name, shift in (("A", 0.0), ("B", 4.0)):
        at, pieces = _bend((E0 - 700.0, N0 - 100.0), 0.0, long + 150.0, shift, 1400.0, 80.0, turn, 650.0)
        parts, m = _split(pieces, cuts[name]), 0.0
        whole = L.Line(*at, pieces)
        for i, part in enumerate(parts):
            p, h = whole.at(m)[0], float(whole.heading(m))
            legs = []
            for e in (0, 1):                               # before the blades "V", behind them the side
                t = ends[name][i + e]
                legs.append((_id(t), hand[t] if (e == 0) != (t == "t2") else "V") if t else ("", ""))
            r.track(f"{name}{i}", (float(p[0]), float(p[1]), h), part, tuple(legs), 90.0)
            m += sum(e[0] for e in part)
        r.truth[name] = whole
        for i in range(len(parts)):
            del r.truth[f"{name}{i}"]
    arc = 195.0 * A9
    lead = TIP9 - 195.0 * math.tan(0.5 * A9)
    slant = 4.0 / math.sin(A9) - 2 * (195.0 * math.tan(0.5 * A9))
    y0 = N0 - 100.0
    r.track("over", (E0 - 400.0, y0, 0.0), [(lead, 0, 0), (arc, 1 / 195.0, 1 / 195.0), (slant, 0, 0), (arc, -1 / 195.0, -1 / 195.0),
                                           (lead, 0, 0)], ((_id("t1"), "L"), (_id("t2"), "L")))
    r.turnout(_id("t1"), "1A", "Links", 9.0, (E0 - 400.0 + TIP9, y0))
    r.turnout(_id("t2"), "1B", "Links", 9.0, (E0 - 400.0 + TIP9 + over, y0 + 4.0))
    # a siding to the right, 6 m beside, ends at a buffer
    slant = 6.0 / math.sin(A9) - 2 * (195.0 * math.tan(0.5 * A9))
    ln = r.track("siding", (E0 - 240.0, y0, 0.0), [(lead, 0, 0), (arc, -1 / 195.0, -1 / 195.0), (slant, 0, 0), (arc, 1 / 195.0, 1 / 195.0),
                                                  (180.0, 0, 0)], ((_id("t3"), "R"), ("", "")), branch="Siding")
    r.turnout(_id("t3"), "3", "Rechts", 9.0, (E0 - 240.0 + TIP9, y0))
    end = ln.at(ln.length)[0]
    r.row("buffer", {"x": round(float(end[0]), 3), "y": round(float(end[1]), 3)})
    # the yard: a straight track, one across it at 1 : 9 with a double slip, one at 1 : 4.5 without
    y1 = N0 + 160.0
    a4 = math.atan(1.0 / 4.5)
    for i, x, a, words in (("s1", -60.0, A9, "Engels"), ("k1", 130.0, a4, "Kruis")):
        r.turnout(_id(i), {"s1": "5A/7B", "k1": "K9"}[i], words, 9.0 if i == "s1" else 4.5, (E0 + x, y1))
        for k, (h, side, far) in enumerate(((a, "Q", 130.0), (a + math.pi, "P", 130.0))):
            r.track(f"{i}{side}", (E0 + x, y1, h), [(far, 0, 0)], ((_id(i), side), ("", "")), branch="Yard")
    r.track("Y0", (E0 - 60.0, y1, math.pi), [(200.0, 0, 0)], ((_id("s1"), "S"), ("", "")), branch="Yard")
    r.track("Y1", (E0 - 60.0, y1, 0.0), [(190.0, 0, 0)], ((_id("s1"), "T"), (_id("k1"), "S")), branch="Yard")
    r.track("Y2", (E0 + 130.0, y1, 0.0), [(170.0, 0, 0)], ((_id("k1"), "T"), ("", "")), branch="Yard")
    for way, h, k in (("S_T", 0.0, 1), ("P_Q", math.pi, 1)):                     # the bent ways through the slip
        r.track(f"slip{way}", (E0 - 60.0 - 10.0 * math.cos(h), y1, h), [(20.0, k / 190.0, k / 190.0)], ((_id("s1"), way), ("", "")),
                branch="Yard", way=way)
    for name, wire, volts in (("Main", "Ja", "1500 Volt"), ("Siding", "Nee", None), ("Yard", "Ja", "1500 Volt")):
        r.row("branch", PUIC=_id("branch", name), NAAM=f"{name} 1", ELEKTRISCHE_TRACTIE=wire, SPANNINGKLASSE=volts, IN_GEBRUIK="Ja")

    def path(line, step=20.0, side=0.0):
        m = np.linspace(0.0, line.length, max(2, math.ceil(line.length / step) + 1))
        p, h = line.at(m)[0], line.heading(m)
        return p + side * np.column_stack([-np.sin(h), np.cos(h)])
    for name, v in (("A", 130.0), ("B", 130.0), ("siding", 40.0), ("Y1", 40.0)):
        r.row("speed", {"paths": [path(r.truth[name]).round(3).tolist()]}, MAXIMALE_SNELHEID=v)
    # masts every 60 m, a post on each side with a beam between, but not where the siding lies; signals, a platform, a level crossing
    A, B = r.truth["A"], r.truth["B"]
    for n, m in enumerate(v for v in np.arange(210.0, 1150.0, 60.0) if not 460.0 < v < 740.0):
        f = _id("frame", n)
        p, q = path(A.part(m, m + 1.0), side=-3.0)[0], path(B.part(m, m + 1.0), side=3.0)[0]
        for side, e in (("a", p), ("b", q)):
            r.row("post", {"x": round(float(e[0]), 3), "y": round(float(e[1]), 3)}, NAAM=f"{40 + n}/{side}",
                  REF_BVL_DRAAGCONSTRUCTIE_PUIC=f)
        r.row("beam", {"paths": [np.array([p, q]).round(3).tolist()]}, REF_BVL_DRAAGCONSTRUCTIE_PUIC=f)
    p = path(A.part(230.0, 232.0), side=-3.2)[0]
    r.row("signal", {"x": float(p[0]), "y": float(p[1])}, NAAM="102", AZIMUT=90.0, SEINPOSITIE="Hoog", AAN_PORTAAL="Nee",
          SOORT_SEIN="Bediend", Z=5.0)
    x0, x1 = E0 - 320.0, E0 - 80.0
    ring = [[x0, y0 + 5.7], [x1, y0 + 5.7], [x1, y0 + 11.0], [x0, y0 + 11.0], [x0, y0 + 5.7]]
    r.row("platform", {"rings": [ring]}, RELATIEVEHOOGTELIGGING=0)
    r.row("platform_edge", {"paths": [ring[:2]]}, DIENSTREGELPUNTSPOORNAAM="2")
    r.row("level_crossing", {"x": E0 + 30.0, "y": y0 + 2.0}, NAAM="41.7", OVERWEG_TYPE="AHOB", AANTAL_SPOREN=2, AANTAL_AHOB=2,
          AANTAL_ANDREASKRUISEN=2)
    r.row("crossing_floor", {"rings": [[[E0 + 27, y0 - 2], [E0 + 33, y0 - 2], [E0 + 33, y0 + 6], [E0 + 27, y0 + 6], [E0 + 27, y0 - 2]]]},
          FYSIEK_VOORKOMEN="Beton")
    answers = {k: {"features": rows} for k, rows in r.rows.items()}
    return answers, _map(r), r.truth


def _map(r: _Rail) -> dict:
    loc, rnd = geo.Local(LAT, LON), random.Random(906)
    m = MP.Map(906)

    def here(p):
        return np.column_stack(loc.xy(*place_nl.from_rd(*np.asarray(p, float).reshape(-1, 2).T)))

    def drawn(line, tags, step=35.0, keep=(), rough=0.6):
        s = np.unique(np.concatenate([np.linspace(0.0, line.length, max(2, math.ceil(line.length / step) + 1)), list(keep)]))
        p = here(line.at(s)[0]) + np.array([[rnd.uniform(-rough, rough) * 0.7 for _ in "xy"] for _ in s])
        m.way([tuple(e) for e in p.round(3).tolist()], **tags)
        return p
    rail = dict(railway="rail", gauge="1435", electrified="contact_line", voltage="1500", frequency="0")
    A, B = r.truth["A"], r.truth["B"]
    for name, line in (("A", A), ("B", B)):
        cuts = [0.0, 1000.0, 1040.0, line.length]          # a bridge between 1000 and 1040 m
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            drawn(line.part(a, b), dict(rail, usage="main", maxspeed="120", **{"railway:track_ref": "1" if name == "A" else "2"},
                                        **({"bridge": "yes", "layer": "1"} if i == 1 else {})))
    for name, line in r.truth.items():
        if name not in "AB":
            drawn(line, dict(rail, service="siding" if name in ("over", "siding") else "yard"))
    # a works' own siding goes on where ProRail's ends, a tram runs beside
    end = r.truth["siding"].at(r.truth["siding"].length)[0]
    p = here(np.array([end + [0.4, 0.3], end + [40.0, 0.0], end + [80.0, -4.0], end + [130.0, -14.0]]))
    m.way([tuple(e) for e in p.round(3).tolist()], railway="rail", gauge="1435", service="spur", usage="industrial")
    p = here([[E0 - 480.0, N0 + 230.0], [E0 + 480.0, N0 + 230.0]])
    m.way([tuple(e) for e in p.round(3).tolist()], railway="tram", gauge="1435")
    p = here([[E0 + 30.0, N0 - 300.0], [E0 + 30.0, N0 + 20.0]])
    m.way([tuple(e) for e in p.round(3).tolist()], highway="residential", name="Lock Lane")
    return m.data(LAT, LON)


def main() -> None:
    answers, street_map, _truth = made()
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, d in ((FILE, answers), (MAP_FILE, street_map)):
        (FOLDER / name).write_text(json.dumps(d, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
        print(name, (FOLDER / name).stat().st_size)


if __name__ == "__main__":
    main()
