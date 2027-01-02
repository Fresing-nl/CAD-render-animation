"""One map for Real place, using the existing request gate, proxy, consent file and project writer."""
from __future__ import annotations

import copy
import json
import math
import os
from pathlib import Path
import sqlite3
import threading
import time

from ..core import map_pbf, map_region as R, mapdata, place_store as P
from . import place_fetch as F

SECONDS = 20
SIMPLE = "Simpler map from OpenFreeMap. Small features, exact roofs, lanes and crossings may be missing."
_CONFIG = None


def _extra(want):
    return tuple(want) + (("map_tiles",) if "map" in want and not F.policy().servers else ())


def question(sq, want):
    global _CONFIG
    _CONFIG = F._yes_path()  # resolve Blender paths on the main thread only
    keys = _extra(want)
    q = F.question(sq, keys)
    if "map_tiles" in keys and ("map_tiles", F.policy().base("map_tiles")) not in F.agreed():
        q["ask"] = True
    return q


def agree(want):
    global _CONFIG
    _CONFIG = F._yes_path()
    F.agree(_extra(want))


def _config():
    return os.environ.get(F.ENV) or _CONFIG


def root():
    return Path(_config()).parent / "place_maps"


def _consent(job, key):
    if job.policy.servers or not job.may_ask or not _config():
        return False
    try:
        yes = json.loads(Path(_config()).read_text(encoding="utf-8"))["yes"]
        return any(r["key"] == key and r["base"] == job.policy.base(key) for r in yes)
    except (OSError, KeyError, ValueError, TypeError, RecursionError):
        return False


def _answer(data, origin, simple=False):
    m = mapdata.read(data)
    if m.incomplete:
        raise F.Refused("The map is incomplete. Try again or use From files…")
    g = P.map_got(data, m, origin)
    if simple:
        source = P.BY_KEY["map_tiles"]
        g.about.update(credit=source.credit, licence=source.licence, note=SIMPLE + " " + g.about["note"])
    return g, m


def _remember(folder, box, data, simple=False):
    try:
        R.save_square(folder, box, data, simple)
    except OSError:
        pass  # A full cache must never cost the project its map.


def _cached(folder, box, kind="full"):
    for quality, bounds, path in R.squares(folder, box):
        if kind != quality:
            continue
        try:
            data = path.read_bytes()
            if box != bounds:
                data = R.subset(data, box)
            return _answer(data, "OpenFreeMap" if kind == "simple" else "Saved map on this PC", kind == "simple")
        except (OSError, ValueError, TypeError, KeyError, F.Refused):
            continue


def _primary(job, share, deadline, box, fallback):
    """Bound retries, the busy wait, DNS and connect together. A late reply cannot touch the parent job."""
    class Piece(P.Square):
        def box(self):
            return box

    request = copy.copy(job)
    request.square = Piece(**job.square.to_data())
    request._stop, request._lock = threading.Event(), threading.Lock()
    reply = []

    def ask():
        try:
            reply.append(F._map(request, share))
        except Exception as ex:
            reply.append(ex)

    worker = threading.Thread(target=ask, daemon=True)
    worker.start()
    try:
        while worker.is_alive():
            job._check()
            left = deadline - time.monotonic()
            if left <= 0:
                raise F.Refused("The map server took too long. Try a smaller square or use From files…")
            next_step = "then the simpler map" if fallback else "then stop"
            job._say(f"{request.words} · up to {math.ceil(left)} s, {next_step}", request.share)
            worker.join(min(0.1, left))
    finally:
        if worker.is_alive():
            request.cancel()
        job.bytes = request.bytes
    job._check()
    if isinstance(reply[0], Exception):
        raise reply[0]
    return reply[0]


def _get(job, key, path, limit, headers=None):
    """All network reads still pass through place_fetch._once and its same-server redirect check."""
    if not _consent(job, key):
        raise F.Refused("Check which map servers may be asked first.")
    url = job.policy.base(key) + path
    if not P.allowed(url, key, job.policy):
        raise F.Refused("This map address is outside the agreed server.")
    # Use the existing map transport and its error vocabulary, scoped to this source alone.
    channel = copy.copy(job)
    channel.policy = P.Policy("ask", {"map": job.policy.base(key)})
    channel._hold = job._hold
    try:
        return F._request(channel, "map", url, headers=headers, most=limit, first=12, total=30)
    finally:
        job.bytes = channel.bytes
        with job._lock:
            job._sock = None


def _tiles(job, box):
    z = 14
    scale = 1 << z
    s, w, n, e = box

    def row(lat):
        return math.floor((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) * scale / 2)

    x0 = math.floor((180 + w) * scale / 360)
    x1 = math.floor((180 + e) * scale / 360) + (scale if w > e else 0)
    count = (x1 - x0 + 1) * (row(s) - row(n) + 1)
    if count > 3000 or row(n) < 0 or row(s) >= scale:
        raise F.Refused("The simpler map cannot cover this area. Use a regional file.")
    st, _, data = _get(job, "map_tiles", "planet", 1_000_000)
    if st != 200:
        raise F.Refused("The list of map tiles did not arrive.")
    template = json.loads(data)["tiles"][0]
    base = job.policy.base("map_tiles")
    if not template.startswith(base) or "{z}/{x}/{y}" not in template:
        raise F.Refused("The map tiles have moved to another address.")
    remaining = 50_000_000 - len(data)
    elements = []
    for x in range(x0, x1 + 1):
        for y in range(row(n), row(s) + 1):
            job._check()
            i = (x - x0) * (row(s) - row(n) + 1) + y - row(n) + 1
            job._say(f"Simpler map from OpenFreeMap · {i} of {count}")
            path = template[len(base):].replace("{z}", str(z)).replace("{x}", str(x % scale)).replace("{y}", str(y))
            st, _, tile = _get(job, "map_tiles", path, min(remaining, 8_000_000))
            if st != 200:
                raise F.Refused("A piece of the simpler map did not arrive.")
            remaining -= len(tile)
            map_pbf.tile(tile, z, x % scale, y, elements)
    if not elements:
        raise F.Refused("No streets, water or buildings on the simpler map.")
    return _answer(R.subset(R.encode(elements), box), "OpenFreeMap", True)


def _whole(job, share, folder, public, backup):
    boxes = R.parts(job.square)
    deadline = time.monotonic() + SECONDS
    pieces = []
    for i, box in enumerate(boxes):
        job._check()
        have = _cached(folder, box) if public and not job._anew("map") else None
        if not have:
            step = (share[1] - share[0]) / len(boxes)
            have = _primary(job, (share[0]+step*i, share[0]+step*(i+1)), deadline, box, backup)
            if public:
                _remember(folder, box, next(iter(have[0].files.values())))
        if len(boxes) == 1:
            return have
        pieces.append(next(iter(have[0].files.values())))
    merged = {}
    for data in pieces:
        doc = json.loads(mapdata._unpacked(data))
        for a in doc["elements"]:
            if a["type"] == "count":
                continue
            key = a["type"], a["id"]
            if key not in merged or a.get("tags"):
                merged[key] = a
    data = R.encode(list(merged.values()), have[1].date)
    result = _answer(data, have[0].about["from"])
    if public:
        _remember(folder, job.square.box(), data)
    return result


def fetch(job, share):
    box = job.square.box()
    public = not job.policy.servers and bool(_config())
    folder = root() / "squares" if public else None
    if public and not job._anew("map"):
        if got := _cached(folder, box):
            return got
        if got := _region(box):
            return got
        if got := _cached(folder, box, "simple"):
            job.note = SIMPLE
            return got
    if not job.may_ask:
        raise F.Refused("There is no complete map here for this square. Choose From files…")
    backup = public and _consent(job, "map_tiles")
    try:
        return _whole(job, share, folder, public, backup)
    except F.Refused:
        if not backup:
            raise
    job._check()
    try:
        result = _tiles(job, box)
    except (F.Refused, ValueError, TypeError, KeyError, IndexError, AttributeError) as ex:
        raise F.Refused("Neither map server gave a complete square. Try a smaller area or use From files…") from ex
    _remember(folder, box, next(iter(result[0].files.values())), True)
    job.note = SIMPLE
    return result


def _region(box):
    for path in root().glob("*.db"):
        try:
            if R.covers(path, box):
                return _answer(R.cut(path, box), "Geofabrik")
        except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
            continue
