"""The railway of a real place, made ready for the Outdoor tab (task 0906b). No Blender, no network – it runs in a thread.

``core/real_rails.py`` turns a map's railway into tracks; here they become ordinary tracks of the page's step Railway tracks
(0904c) and get their words:

- ``ready(place)``: names a user can read, heights that stay (``laid``), the ground lowered under the drawn beds, and the
  tracks' own meshes worked out (``place.rail_cells``), so Blender's part is writing numbers.
- ``found(kept)``: what the map has, in one line, before anything is made. ``words(rails)``: the same of a made place.
- ``missing(place)``: what is left open.
"""

from __future__ import annotations

import re
import zlib
from dataclasses import replace

import numpy as np

from . import geo
from . import rail_bed as RB
from . import rail_draw as D
from . import rail_track as RT
from . import rail_types as T
from . import real_place as RP
from . import real_rails as RR
from . import real_shapes as P
from . import real_tables as TB
from .words import plural

KINDS = ("rail", "rail_point", "rail_old", "road", "land")      # what of a map the tracks are worked out from
SLEEPERS = {"timber": "wood", "us_timber": "wood", "metre_timber": "wood", "narrow": "wood", "steel": "steel"}      # the others: concrete


def laid(r: RR.Rails) -> None:
    """The tracks as the page keeps them: each with a name, and with ``follow`` off – their heights were worked out over water,
    streets and each other; laid over the ground again at the first brush stroke they would sink into the river."""
    w = r.worked
    net = D.named(r.net)
    for t in net.tracks:
        if t.follow:
            net = net.put(replace(t, follow=False))
    r.net = w.net = net
    for t in net.tracks:
        w.tracks[t.id].track = t
    w._said[:] = [replace(p, words=re.sub(r"'([^' ]+)'", lambda m: f"'{w.name(m[1])}'", p.words)) for p in w._said]


def ready(pl, sink: float):
    """``pl`` with its tracks ready to be drawn; ``sink`` = how much lower the ground lies under them (``blender/rails.SUNK``)."""
    r = pl.rails
    pl.rail_cells = None
    if r is not None and r.net.tracks:
        laid(r)
        RB.put(pl.terrain, r.worked, sink=sink)
        pl.rail_cells = RT.build(r.worked)
    return pl


def sleepers(r: RR.Rails) -> str:
    """What the sleepers are, most of them first: "concrete and wood"; "" where there are none (paving, a slab)."""
    much: dict = {}
    for i, t in r.worked.tracks.items():
        if "/" not in i and t.sleeper.id != "none":
            k = SLEEPERS.get(t.sleeper.id, "concrete")
            much[k] = much.get(k, 0.0) + t.length
    return " and ".join(sorted(much, key=lambda k: -much[k]))


def words(r: RR.Rails | None) -> str:
    """"5 tracks (3.3 km), 1,500 V overhead line, 5 turnouts. Sleepers: a guess, concrete."; "" without a track."""
    if r is None or not r.net.tracks:
        return ""
    s = sleepers(r)
    land = T.COUNTRIES[r.country].words if r.country else ""
    land = "the " + land if r.country in ("NL", "GB", "US") else land
    of = f", as usual in {land}" if land else ""
    return r.summary.split("; ")[0] + (f". Sleepers: a guess, {s}{of}" if s else f". The kind of rail is a guess{of}")


def found(k, country: str | None = None) -> str:
    """What the map of a fetched place (``place_store.Kept``) has, before it is made (about a second in a big station)."""
    q = k.square
    rect = RP.rect_of(q.width, q.depth)
    loc = geo.Local(q.lat, q.lon)
    of: dict = {kind: [] for kind in KINDS}
    m = replace(k.map, things=[t for t in k.map.things if t.kind in KINDS])
    if not any(t.kind == "rail" for t in m.things):
        return ""
    xy = RP._xy_all(m, loc)
    for t in m.things:
        a = xy[id(t)]
        if t.kind == "land":
            if a and t.what in TB.LAND:
                of["land"].append((t, a))
        elif a and RP._meets(a, rect, 5.0):
            of[t.kind].append((t, a[0] if t.points is not None else a))
    if not of["rail"]:
        return ""
    return words(RR.make(of["rail"], of["rail_point"], rect, q.lat, q.lon, country, _harbour(of["land"]), of["road"], of["rail_old"]))


def _harbour(land: list):
    """(x, y) -> whether that is harbour or factory land, as ``real_place`` sees it: the smaller area counts over the larger."""
    if not any(t.what in RP.PORTS for t, _r in land):
        return None
    land = sorted(land, key=lambda e: (e[0].what not in TB.UNDER, -sum(abs(P.area(r)) for r in e[1])))

    def at(x, y):
        out = np.zeros(np.shape(x), bool)
        for t, rings in land:
            hit = np.zeros(np.shape(x), bool)
            for r in rings:                                  # (a ring inside another is a hole)
                hit ^= P.inside(r, x, y)
            out = np.where(hit, t.what in RP.PORTS, out)
        return out
    return at


def missing(pl) -> list:
    """What of the railway is left open, in words."""
    n, tunnels = sum(b.rail for b in pl.bridges), sum(t.rail for t in pl.tunnels)
    out = []
    if n:
        out.append(f"{plural(n, 'railway bridge')} left open: the track goes on, nothing carries it yet")
    if tunnels:
        out.append(f"{plural(tunnels, 'railway tunnel')} left out")
    r = getattr(pl, "rails", None)
    n = len(r.level_crossings) if r is not None else 0
    if n:
        out.append(f"{plural(n, 'level crossing')} left open: the street stops at the tracks (boards and barriers come later)")
    if r is not None and "overhead line" in r.summary:
        out.append("The overhead line is not drawn yet")
    return out


def stamp(text: str, looks: str) -> int | None:
    """The tracks in one number, to see later whether the user changed them; None = there are none."""
    return zlib.crc32(f"{text}\n{looks}".encode()) if text else None
