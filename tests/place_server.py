"""A small server for the tests of the fetched place (task 0863b): it plays the map server and the two file stores, well and
badly. Nothing here reaches the internet; every place, height and land cover is made up.

``Server()`` – ``.policy()`` = the company's own servers pointing at it; ``.play[key]`` = a list of what the next answers do
("busy", ("busy", 1), "slow", "cut", "html", …), then it answers well; ``.seen`` = [(method, path, headers, body)].
"""

import functools
import gzip
import http.server
import json
import re
import sys
import threading
import time
import urllib.parse
from pathlib import Path

import numpy as np
import test_geotiff as TG

from fresing_render.core import place_prorail as PR
from fresing_render.core import place_store as P

HERE = Path(__file__).parent
ROOT = HERE.parent
LAT, LON = 44.0, -30.0                       # where the invented places of tools/make_test_places.py lie
MAP = (HERE / "data" / "place" / "village.json").read_bytes()
SPACING = (0.0005, 0.0003)


def height(lat, lon):
    return 20.0 + (np.asarray(lat) - LAT) * 900 + (np.asarray(lon) - LON) * 500


def kinds(lat, lon):
    return np.where((np.asarray(lon) - LON) * np.ones_like(lat) > 0, 10, 30)


def tile(lat: int, lon: int, size: int, fn, dtype, pad=0, at=(LAT, LON)) -> bytes:
    """The part of a ``size`` degree file that lies near the test places (its lower or upper, left or right corner)."""
    w, h = 60, 100                                                       # 0.03 x 0.03 degrees: 2.4 x 3.3 km
    left = max(lon, min(lon + size - w * SPACING[0], at[1] - w * SPACING[0] / 2))
    top = min(lat + size, max(lat + h * SPACING[1], at[0] + h * SPACING[1] / 2))
    la = top - (np.arange(h) + 0.5) * SPACING[1]
    lo = left + (np.arange(w) + 0.5) * SPACING[0]
    a = np.asarray(fn(la[:, None], lo[None, :])).astype(dtype)
    return TG.tiff(a, change={33922: (12, [0, 0, 0, left, top, 0])}, pad=pad)


class Server:
    def __init__(self, map_data: bytes = MAP):
        self.map = map_data
        self.files = {}
        sq = P.Square.of(LAT, LON, 400)
        for _, path, (a, b) in P.files_of(sq, "heights"):
            self.files["/heights/" + path] = tile(a, b, 1, height, "f4", pad=70000 if a == 44 else 0)
        for _, path, (a, b) in P.files_of(sq, "cover"):
            self.files["/cover/" + path] = tile(a, b, 3, kinds, "u1")
        self.coast = False                            # the Dutch shore's two servers too (``shore``)
        self.rail, self.rows_most = None, 40          # ProRail's answers (``railway``), so many rows in one
        self.dutch = ""                               # the Netherlands' own servers for this invented place (``polder``)
        self.play = {"rail_nl": [], "nl_land": [], "nl_photo": [], "nl_roofs": [], "coast_land": [], "coast_bed": [], "map": [], "heights": [], "cover": [], "status": []}
        self.seen = []
        self.status = b"Connected as: 1\nRate limit: 2\nSlot available after: 2026-12-23T10:00:00Z, in 1 seconds.\n"
        self.open = threading.Event()                 # "hang" waits for it
        self.now = self.most = 0                      # requests at the same time
        self.lock = threading.Lock()
        srv = self

        class H(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def do_GET(self):
                srv._answer(self)

            do_POST = do_GET

        class T(http.server.ThreadingHTTPServer):
            daemon_threads = True

            def handle_error(self, *a):
                pass
        self.http = T(("127.0.0.1", 0), H)
        self.port = self.http.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}"
        threading.Thread(target=self.http.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()

    def close(self):
        self.open.set()
        self.http.shutdown()
        self.http.server_close()

    def servers(self) -> dict:
        return {"map": self.url + "/api/", "heights": self.url + "/heights/", "cover": self.url + "/cover/",
                **({k: f"{self.url}/{k}/" for k in P.COAST} if self.coast else {}),
                **({P.RAIL_NL: f"{self.url}/{P.RAIL_NL}/"} if self.rail else {}),
                **({k: f"{self.url}/{k}/" for k in P.NL} if self.dutch else {})}

    def railway(self) -> P.Square:
        """The invented Dutch railway on this server (``tools/make_test_prorail.py``), its map with it. Returns its square."""
        sys.path.insert(0, str(ROOT / "tools"))
        import make_test_prorail as R
        self.rail = json.loads((R.FOLDER / R.FILE).read_text(encoding="utf-8"))
        self.map = (R.FOLDER / R.MAP_FILE).read_bytes()
        sq = P.Square.of(R.LAT, R.LON, 1000.0)
        flat = lambda la, lo: 4.6 + 0.0 * (la + lo)                                # noqa: E731
        for key, size, fn, kind in (("heights", 1, flat, "f4"), ("cover", 3, kinds, "u1")):
            for _, path, (a, b) in P.files_of(sq, key):
                self.files[f"/{key}/{path}"] = tile(a, b, size, fn, kind, at=(sq.lat, sq.lon))
        return sq

    def rows(self, path: str, ask: dict) -> bytes:
        """What ProRail's server gives: the rows whose shape touches the box, so many at a time, only the columns asked for."""
        layer = next((a for a in PR.LAYERS if path == f"/{P.RAIL_NL}/{a.path}/query"), None)
        if layer is None or ask.get("f") != "json" or ask.get("inSR") != "28992" or ask.get("outSR") != "28992":
            return json.dumps({"error": {"code": 400, "message": "Failed to execute query.", "details": []}}).encode()
        every = self.rail[layer.key]["features"]
        fields = ask["outFields"].split(",")
        x0, y0, x1, y1 = map(float, ask["geometry"].split(","))

        def touches(r):
            g = r.get("geometry")
            q = [[g["x"], g["y"]]] if g and "x" in g else [e for p in (g.get("paths") or g["rings"]) for e in p] if g else None
            return q is None or (min(e[0] for e in q) <= x1 and max(e[0] for e in q) >= x0 and
                                 min(e[1] for e in q) <= y1 and max(e[1] for e in q) >= y0)
        got = [{"attributes": {k: r["attributes"][k] for k in fields},
                **({"geometry": r["geometry"]} if ask["returnGeometry"] == "true" else {})} for r in every if touches(r)]
        n = int(ask.get("resultOffset", 0))
        more = len(got) > n + self.rows_most
        return json.dumps({"features": got[n:n + self.rows_most], **({"exceededTransferLimit": True} if more else {})}).encode()

    def shore(self) -> P.Square:
        """The invented Dutch shore on this server: its map and its two sheets. Returns a square on it."""
        sys.path.insert(0, str(ROOT / "tools"))
        import make_test_coast as C
        from fresing_render.core import place_nl as N
        folder = ROOT / "tests" / "data" / "place"
        self.coast, self.map = True, json.dumps(C.street_map()).encode()
        self.files["/coast_bed/" + N.BED_SOURCE.address.rsplit("/", 1)[1]] = (folder / "coast_nl_bed.tif").read_bytes()
        lat, lon = N.from_rd(C.X0 + 95, C.Y0 - 70)
        sq = P.Square.of(float(lat), float(lon), 240.0)
        # the land's picture as the service gives it: the whole box that is asked for, "nothing" where it has none
        sys.path.insert(0, str(ROOT / "tools"))
        import make_test_polder as MP
        plan, data = P.coast_plan(sq), (folder / "coast_nl_land.tif").read_bytes()
        ask = plan.land(len(data))
        while need := ask.needs():
            for a, n in need:
                ask.feed(a, data[a:a + n])
        r, (x0, y0, x1, y1) = ask.raster(), plan.boxes[0]
        z = np.full((int(y1 - y0), int(x1 - x0)), MP.NOTHING, "<f4")
        at = int(round(y1 - r.lattice.y - 0.5)), int(round(r.lattice.x - x0 - 0.5))
        for row, line in enumerate(r.a):
            pts = [(at[1] + c, v) for c, v in enumerate(line) if 0 <= at[1] + c < z.shape[1] and np.isfinite(v)]
            if 0 <= at[0] + row < z.shape[0] and pts:
                k, v = zip(*pts)
                z[at[0] + row, list(k)] = v
        self.files["/coast_land/v1_0"] = MP.tiff(z, plan.boxes[0])
        flat = lambda la, lo: 3.0 + 0.0 * (la + lo)                                # noqa: E731
        for key, size, fn, kind in (("heights", 1, flat, "f4"), ("cover", 3, kinds, "u1")):
            for _, path, (a, b) in P.files_of(sq, key):
                self.files[f"/{key}/{path}"] = tile(a, b, size, fn, kind, at=(sq.lat, sq.lon))
        return sq

    def polder(self, name: str = "dyke village", side: float = 160.0) -> P.Square:
        """An invented place in the Netherlands' grid (``tools/make_test_polder.py``) on this server. Returns its square."""
        sys.path.insert(0, str(ROOT / "tools"))
        import make_test_polder as MP
        self.dutch, self.map = name, json.dumps(MP.street_map(name)).encode()
        sq = MP.square(name, side)
        for key, size, fn, kind in (("heights", 1, lambda la, lo: 40.0 + 0.0 * (la + lo), "f4"), ("cover", 3, kinds, "u1")):
            for _, path, (a, b) in P.files_of(sq, key):
                self.files[f"/{key}/{path}"] = tile(a, b, size, fn, kind, at=(sq.lat, sq.lon))
        return sq

    def policy(self, use="ask") -> P.Policy:
        return P.Policy(use, self.servers(), "Test company")

    def paths(self, key="") -> list:
        return [p for _, p, _, _ in self.seen if p.startswith({"map": "/api/interpreter", "status": "/api/status"}.get(
            key, f"/{key}"))]

    # ---- the answers
    def _answer(self, h):
        body = h.rfile.read(int(h.headers.get("Content-Length") or 0))
        with self.lock:
            self.seen.append((h.command, h.path, dict(h.headers), body))
            self.now += 1
            self.most = max(self.most, self.now)
        try:
            self._do(h, body)
        except OSError:                               # the app hung up
            pass
        finally:
            with self.lock:
                self.now -= 1

    def send(self, h, code, data=b"", headers=None, length=None):
        h.send_response(code)
        for k, v in (headers or {}).items():
            h.send_header(k, v)
        h.send_header("Content-Length", str(len(data) if length is None else length))
        h.end_headers()
        h.wfile.write(data)

    def _do(self, h, body):
        path = h.path.split("?")[0]
        key = "status" if path == "/api/status" else "map" if path.startswith("/api/") else path.split("/")[1]
        todo = self.play.get(key) or []
        act = todo.pop(0) if todo else "good"
        act, arg = act if isinstance(act, tuple) else (act, None)
        if act == "code":
            return self.send(h, arg, b"<html>an error</html>", {"Content-Type": "text/html"})
        if act == "busy":
            return self.send(h, 429, b"busy", {} if arg is None else {"Retry-After": str(arg)})
        if act == "send_on":
            return self.send(h, 302 if h.command == "GET" else 307, b"", {"Location": arg})
        if act == "html":
            return self.send(h, 200, b"<!DOCTYPE html><html>Log in to the guest network</html>", {"Content-Type": "text/html"})
        if act == "hang":
            self.open.wait(20)
            return None
        if act == "drip":                             # a byte now and then, for ever
            h.wfile.write(b"HTTP/1.1 200 OK\r\nContent-Length: 1000000\r\n\r\n")
            while not self.open.wait(0.05):
                h.wfile.write(b"{")
            return None
        if act == "drop":
            h.close_connection = True
            h.connection.close()
            return None
        if act == "raw":                              # exactly these bytes as a good answer
            return self.send(h, 200, arg, {"Content-Type": "application/json"})
        if act == "big":                              # says how much it is and starts
            return self.send(h, 206 if key in ("heights", "cover") else 200, b"{" * 1000, {}, length=arg)
        if act == "endless":                          # does not say, and never stops
            h.wfile.write(b"HTTP/1.1 200 OK\r\nConnection: close\r\n\r\n")
            while True:
                h.wfile.write(b" " * 65536)
        if key == "status":
            return self.send(h, 200, self.status)
        if key == "map":
            data = gzip.compress(self.map, mtime=0) if "gzip" in h.headers.get("Accept-Encoding", "") else self.map
            head = {"Content-Encoding": "gzip", "Content-Type": "application/json"}
            if act == "cut":
                h.close_connection = True
                return self.send(h, 200, data[:len(data) // 2], head, length=len(data))
            return self.send(h, 200, data, head)
        if key == P.RAIL_NL and self.rail:
            ask = dict(urllib.parse.parse_qsl(h.path.partition("?")[2]))
            data = self.rows(path, ask)
            if act == "cut":
                h.close_connection = True
                return self.send(h, 200, data[:len(data) // 2], {"Content-Type": "application/json"}, length=len(data))
            return self.send(h, 200, data, {"Content-Type": "application/json;charset=utf-8"})
        data = self.files.get(path) if key not in P.NL or not self.dutch else polder_answer(key, self.dutch, h.path)
        if key in P.NL and act == "half" and data:
            return self.send(h, 200, data[:len(data) // 2])
        if data is None:
            return self.send(h, 404, b"<Error><Code>NoSuchKey</Code></Error>", {"Content-Type": "application/xml"})
        m = re.fullmatch(r"bytes=(\d+)-(\d+)", h.headers.get("Range", ""))
        if act == "whole" or not m:
            return self.send(h, 200, data)
        a, b = int(m[1]), min(int(m[2]), len(data) - 1)
        tag = {"ETag": '"other"' if act == "changed" else '"one"',
               "Content-Range": f"bytes {a + (act == 'shifted')}-{b}/{len(data)}"}
        if act == "cut":
            h.close_connection = True
            return self.send(h, 206, data[a:b + 1][:50], tag, length=b + 1 - a)
        return self.send(h, 206, data[a:b + 1], tag)


@functools.lru_cache(64)
def polder_answer(key: str, name: str, path: str) -> bytes:
    import make_test_polder as MP
    if key == "nl_roofs":
        q = {k: v[0] for k, v in urllib.parse.parse_qs(path.partition("?")[2]).items()}
        return MP.roofs(name, [float(v) for v in q["bbox"].split(",")], int(q.get("offset", 0)), int(q["limit"]), "http://next.example/x?" + f"bbox={q['bbox']}&limit={q['limit']}")
    make = {"nl_land": MP.dtm, "nl_photo": MP.photo}[key]
    return make(name, *MP.boxes_of(path.partition("?")[2]))


def query_of(seen) -> str:
    return urllib.parse.parse_qs(seen[3].decode())["data"][0]


def until(ready, seconds=20.0):
    end = time.monotonic() + seconds
    while not ready():
        assert time.monotonic() < end, "it did not come in time"
        time.sleep(0.01)


def elements(*els, **more) -> bytes:
    return json.dumps({"version": 0.6, "elements": list(els), **more}).encode()
