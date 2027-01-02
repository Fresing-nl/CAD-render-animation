"""One map for Real place, using the existing request gate, proxy, consent file and project writer."""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import threading
import time

import bpy
from bpy.props import StringProperty

from ..core.settings_pages import Page, Section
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
        g.about.update(credit=source.credit, licence=source.licence, note=SIMPLE + " " + g.about["note"], report=SIMPLE)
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
        except (OSError, ValueError, TypeError, KeyError, IndexError, F.Refused):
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
    got, m = _answer(R.subset(R.encode(elements), box), "OpenFreeMap", True)
    if not m.things:
        raise F.Refused("No streets, water or buildings on the simpler map.")
    return got, m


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
        raise F.Refused("A part of this place is missing. Please get it again or use From files…")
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


# Region downloads run on the same cancellable job as the forecast (no project to replace).
_OFFER = {}
_CHUNK = 8_000_000


def _file(path):
    return root() / (hashlib.sha256(path.encode()).hexdigest() + ".db")


def _offer(job, sq):
    job._say("Finding the smallest region…")
    st, _, data = _get(job, "region", "index-v1.json", 32_000_000)
    if st != 200:
        raise F.Refused("Geofabrik did not send its list of regions. Try From files…")
    offer = R.choose(json.loads(data), job.policy.base("region"), sq.box())
    if not offer:
        raise F.Refused("No single region covers that square. Try a smaller square or From files…")
    job._say("Checking the size of " + offer["name"])
    st, hd, data = _get(job, "region", offer["path"], 1, {"Range": "bytes=0-0"})
    size = F._range(hd, 0, 1, len(data))
    if st != 206 or not size:
        raise F.Refused("The size of the region could not be checked. Nothing large was downloaded.")
    offer.update(size=size, modified=hd.get("last-modified", ""), etag=hd.get("etag", ""))
    return offer


def _download(job, offer):
    folder, size = root(), offer["size"]
    folder.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(folder).free < size * 9:
        raise F.Refused("Allow room for the region and its index. Free some disk space and try again.")
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        path = Path(temp) / "download.pbf"
        with path.open("wb") as file:
            for start in range(0, size, _CHUNK):
                job._check()
                job._say(f"Getting {offer['name']} · {start/1e6:.0f} of {size/1e6:.1f} MB", .4 * start / size)
                headers = {"Range": f"bytes={start}-{min(size, start+_CHUNK)-1}"}
                if match := offer["etag"] or offer["modified"]:
                    headers["If-Range"] = match
                st, hd, data = _get(job, "region", offer["path"], _CHUNK, headers)
                if (st != 206 or F._range(hd, start, _CHUNK, len(data)) != size
                        or hd.get("etag", "") != offer["etag"] or hd.get("last-modified", "") != offer["modified"]):
                    raise F.Refused("The file changed or stopped halfway. Check the region size again.")
                file.write(data)
        began = time.monotonic()

        def progress(fraction):
            job._check()
            left = (time.monotonic() - began) * (1 - fraction) / max(fraction, .001)
            words = f" · about {math.ceil(left/60)} min left" if left >= 60 and fraction > .01 else ""
            job._say(f"Indexing {offer['name']} · {fraction:.0%}{words}", .4 + .59 * fraction)

        R.build(path, _file(offer["path"]), progress, **{k: v for k, v in offer.items() if k != "path"})


class RegionJob(F.Job):
    def __init__(self, scene, sq, offer=None):
        super().__init__(scene, None, (), "", F.policy(), "", False, True)
        self.area, self.offer = sq, offer

    def _work(self):
        try:
            if self.offer:
                _download(self, self.offer)
                self.note = self.offer["name"] + " is ready on this PC."
            else:
                result = _offer(self, self.area)
                self._check()
                _OFFER[self.area.key] = result
        except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as ex:
            if isinstance(ex, mapdata.MapError):
                raise
            raise F.Refused("The region could not be kept. Check the file and free space or use From files…") from ex


def _main():
    global _CONFIG
    _CONFIG = F._yes_path()


def from_files(scene, sq, path, heights, cover, metres=False, on_done=None):
    if not os.fspath(path).lower().endswith(".pbf"):
        return F.from_files(scene, sq, path, heights, cover, metres=metres, on_done=on_done)
    _can_start(scene)
    job = F.Job(scene, sq, (), F._target(scene, sq), P.Policy("off"), "", False, False, on_done)

    def progress(share):
        job._check()
        job._say(f"Reading the region · {share:.0%}", .9 * share)

    job.own = dict(map_path=path, height_paths=heights, cover_paths=cover, metres=metres, progress=progress)
    return F._go(job)


def _can_start(scene):
    from . import compat
    if F.busy():
        raise F.Refused("Wait for the map or press Cancel.")
    if why := compat.blocked(scene):
        raise F.Refused(why)


def local(scene, sq, on_done):
    _main()
    _can_start(scene)
    pol = F.policy()
    if pol.servers:
        raise F.Refused("Use From files… with your organisation’s own map.")
    return F._go(F.Job(scene, sq, ("map",), F._target(scene, sq), pol, F.find(scene, sq, ("map",)),
                       False, False, on_done))


class FRESING_OT_map_region(bpy.types.Operator):
    """Check a region, keep it with your permission or use a saved map on this PC"""
    bl_idname = "fresing.map_region"
    bl_label = "Offline map"
    bl_options = {"INTERNAL"}
    action: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Which map action to take")
    key: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The region selected")

    @classmethod
    def description(cls, context, props):
        return {"find": "Ask download.geofabrik.de for the list of regions and the size of the smallest one here. The square stays on this PC",
                "get": "Download the region from Geofabrik and index it in the background. Cancel keeps the old copy",
                "use": "Use the map already on this PC without asking a server. New heights and measured roofs need internet",
                "delete": "Remove this region from this PC. Maps beside saved projects stay"}.get(props.action, cls.__doc__)

    def execute(self, context):
        from . import ops_real_place as op
        _main()
        try:
            if self.action == "delete":
                for path in root().glob("*.db"):
                    if path.stem == self.key and len(self.key) == 64:
                        path.unlink()
                        return {"FINISHED"}
                raise F.Refused("This region is no longer here.")
            scene = context.scene
            sq = op.square(scene)
            if self.action == "use":
                local(scene, sq, op._fetched)
                return {"FINISHED"}
            pol = F.policy()
            if F.busy() or F._off(pol) or pol.servers:
                raise F.Refused("Check online access and wait for any other download.")
            if self.action == "find":
                F.agree(("region",))
                _OFFER.clear()
                F._go(RegionJob(scene, sq))
            elif self.action == "get" and self.key == sq.key and self.key in _OFFER:
                F._go(RegionJob(scene, sq, _OFFER.pop(self.key)))
            else:
                raise F.Refused("The square changed. Check its region again.")
            return {"FINISHED"}
        except (OSError, F.Refused, P.PlaceStoreError) as ex:
            self.report({"WARNING"}, str(ex))
            return {"CANCELLED"}


def _button(layout, action, text, key="", icon="WORLD"):
    button = layout.operator("fresing.map_region", text=text, icon=icon)
    button.action, button.key = action, key


def _current(path, offer):
    try:
        info = R.metadata(path)
        key = "etag" if offer["etag"] else "modified"
        return bool(offer[key] and info.get(key) == offer[key])
    except (OSError, sqlite3.Error, TypeError, ValueError):
        return False


def draw(col, context, sq):
    from . import ui
    _main()
    pol = F.policy()
    j = F.job()
    if isinstance(j, RegionJob) and not j.running:
        if j.error or j.note:
            ui.wrap(col, context, j.error or j.note, icon="ERROR" if j.error else "CHECKMARK")
    if pol.servers or not sq or F.busy():
        return
    if any(R.squares(root() / "squares", sq.box())) or any(R.covers(p, sq.box()) for p in root().glob("*.db")):
        _button(col, "use", "Use map on this PC · offline", icon="FILE_FOLDER")
    if F._off(pol):
        return
    if offer := _OFFER.get(sq.key):
        size = offer["size"] / 1e6
        path = _file(offer["path"])
        prefix = "Update" if path.exists() else "Get"
        if path.exists() and _current(path, offer):
            ui.hint(col, context, offer["name"] + " is up to date.")
            return
        _button(col, "get", f"{prefix} {offer['name']} once ({size:.1f} MB)", sq.key, "IMPORT")
        free = shutil.disk_usage(Path(_config()).parent).free / 1e9
        ui.hint(col, context, f"Allow {size * .009:.1f} GB for indexing. {free:.1f} GB free. Then every map in it works offline.")
    else:
        _button(col, "find", "Check region size · download.geofabrik.de", icon="URL")


def draw_files(layout, context, prefs):
    _main()
    folder = root()
    layout.label(text="Offline maps · Real place", icon="WORLD")
    parent = folder if folder.exists() else folder.parent
    if parent.exists():
        layout.label(text=f"{shutil.disk_usage(parent).free/1e9:.1f} GB free on disk")
    for path in folder.glob("*.db"):
        try:
            info = R.metadata(path)
            name = info["name"]
            date = info.get("date") or info.get("modified") or "date unknown"
            row = layout.row()
            row.label(text=f"{name} · {path.stat().st_size/1e6:.1f} MB · {date}")
            _button(row, "delete", "Delete", path.stem, "TRASH")
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error):
            row = layout.row()
            row.label(text="A map index cannot be read.", icon="ERROR")
            _button(row, "delete", "Delete", path.stem, "TRASH")
    layout.label(text="Check the region size in Real place to see if a newer file is available.")
    layout.label(text="Deleting a region leaves saved projects alone.")


CLASSES = (FRESING_OT_map_region,)
SETTINGS_PAGES = (Page("files", "Files", "FILE_FOLDER", 25, needs_prefs=False),)
SETTINGS_SECTIONS = (Section("files", "offline_maps", 10, draw_files),)
