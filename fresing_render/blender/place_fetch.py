"""Fetching a real place (task 0863b, study 0636 R4): the map, the heights and the land cover of one square – **the only
new file that may reach the network**. What may be asked, of whom and why is ``core/place_store.SOURCES``: ``_once`` refuses
every address that is not under a row of that table. The hand-over note for the page (0863c): ``tasks/0863/FETCH-API.md``.

- **Nothing is sent before a yes.** ``question(…)`` = the table to show; ``agree(…)`` keeps the yes for this user, with the
  servers it was given for (another server = asked again); ``start`` refuses without it. A company's set-up file may say
  off / ask / on and name its own servers; Blender's online switch counts, also while a fetch runs.
- **What goes out:** the square's corners to the map server, the name of a file and which bytes of it to the two others,
  and the app's name and version. Nothing of the project, no names, no account.
- **One thing after the other, in the background** (``Job``): never two requests at once. ``cancel()`` ends it at any moment
  and closes the connection. A busy server is asked again when it says so, three times in all.
- **Kept whole or not at all** in ``<project>_place/`` (``place_store.write``); the same square is never asked twice.
  Saved under another name, the folder goes along (``_on_save_post``); ``missing_words`` / ``travel_item`` name it.

Windows' own proxy setting is used (``urllib.request.getproxies``). A proxy with a Windows log-in was never tried: its
refusal (407) says so and points to "From files…".
"""

from __future__ import annotations

import base64
import datetime as _dt
import email.utils
import http.client
import json
import os
import re
import shutil
import socket
import ssl
import tempfile
import threading
import time
import traceback
import urllib.parse
import urllib.request
import uuid

import bpy
from bpy.app.handlers import persistent

from ..core import geotiff, mapdata, place_store
from ..core.place_store import KEYS, PlaceStoreError, Square
from ..core.repo import REPO_URL

ENV = "FRESING_PLACE_FILE"              # tests: the file with the user's yes
FILE_NAME = "fresing_place.json"
PROP = "fr_real_place"                       # on the scene: {"lat", "lon", "width", "depth", "folder"} – the user's choice
TEMP = "fresing_place"

CONNECT_S = 15.0                        # to reach a server
READ_S = 45.0                           # without a single byte
MAP_FIRST_S = 215.0                     # the map server works up to 180 s before its first byte
RANGE_TOTAL_S = 180.0                   # one part of a height file, all of it
MAP_TOTAL_S = 900.0
MAP_MOST = mapdata.FILE_MOST
RANGE_MOST = 300_000_000                # bytes of one source's parts together
TRIES = 3                               # a busy server is asked three times in all
BUSY = (429, 502, 503, 504)
WAITS = (15.0, 30.0)                    # when it does not say how long
WAIT_MOST = 180.0                       # longer than this is not waited for: the sentence names the time
FILES = "or take a downloaded file with From files…"

_NAMES = {"map": "map server", "heights": "server for the heights", "cover": "server for the land cover"}
_BIG = threading.Lock()                 # one request at a time, also when a stopped one still hangs
_JOB: list = [None]
_PARTS: dict = {}                       # what came whole of the last square: {(square key, source, server): Got}
_LATER: dict = {}                       # server -> time.time() before which it asked not to be asked
_AT: dict = {}                          # scene session_uid -> the folder of its place, as last seen
_MINE: set = set()                      # the temp folders this app made (another one that runs may use the others)


class Refused(RuntimeError):
    """A fetch that may not start, or an answer that cannot be used: one sentence with what to do."""


class _Stopped(Exception):
    pass


# --------------------------------------------------------------------------------------------- may it be fetched at all

def policy() -> place_store.Policy:
    from . import locations
    return place_store.policy(locations.setups())


def _yes_path() -> str:
    return os.environ.get(ENV) or os.path.join(bpy.utils.user_resource("CONFIG"), FILE_NAME)


def agreed() -> set:
    """{(source, server's address)} the user said yes to. A file that cannot be read is no yes."""
    try:
        with open(_yes_path(), encoding="utf-8") as fh:
            rows = json.load(fh)["yes"]
        return {(r["key"], r["base"]) for r in rows if isinstance(r["key"], str) and isinstance(r["base"], str)}
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return set()


def _keep_yes(rows: set) -> None:
    if not (os.environ.get(ENV) or not bpy.app.background):
        return                                     # a background run never writes the user's settings
    path = _yes_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as fh:
            json.dump({"yes": [{"key": k, "base": b} for k, b in sorted(rows)],
                       "date": _dt.date.today().isoformat()}, fh, indent=1)
        os.replace(path + ".tmp", path)
    except OSError as ex:
        raise Refused(f"Your answer could not be kept ({ex.strerror or ex}): nothing is fetched. Check that "
                      f"{os.path.dirname(path)} can be written to.") from None


def question(sq: Square, want=KEYS) -> dict:
    """What the page shows before anything is sent: ``ask`` = the yes is still needed, ``rows`` = what goes where
    (``place_store.table``), ``never``, ``expect`` = the size line, ``off`` = the sentence when it may not be fetched."""
    pol = policy()
    known = agreed()
    return {"ask": pol.use == "ask" and any((k, pol.base(k)) not in known for k in want),
            "rows": place_store.table(pol, want), "never": place_store.NEVER_SENT,
            "expect": place_store.expect(sq, want), "off": _off(pol)}


def agree(want=KEYS) -> None:
    """The user's yes to the table shown, kept on this PC for this user."""
    pol = policy()
    _keep_yes(agreed() | {(k, pol.base(k)) for k in want})


def take_back() -> None:
    """No more yes: the next fetch asks again (Fresing Settings)."""
    _keep_yes(set())


def _online() -> bool:
    return bool(bpy.app.online_access)


def _off(pol) -> str:
    if pol.use == "off":
        return (f"Your organisation's set-up ({pol.by}) does not allow real places to be fetched: ask whoever gave you that "
                "set-up, or use From files…")
    if not _online():
        from ..core import online
        return f"Online access is off: press {online.BUTTON} in Fresing Settings > Updates, {FILES}"
    return ""


# ------------------------------------------------------------------------------------------------------------- the server

def user_agent() -> str:
    """The app's name and version with a way to reach its makers, as the map servers' rules ask – nothing of the user."""
    from .. import __version__
    return f"FresingRender/{__version__} (real place; +{REPO_URL})"


def _proxy_for(p) -> str:
    """The proxy Windows (or the environment) names for this address, "" = none."""
    if urllib.request.proxy_bypass(p.hostname):
        return ""
    got = urllib.request.getproxies()
    return got.get(p.scheme) or got.get("all") or ""


def _connection(p):
    """(the connection, what to put before the path, headers for the proxy) for an address."""
    secure = p.scheme == "https"
    port = p.port or (443 if secure else 80)
    context = {"context": ssl.create_default_context()} if secure else {}
    kind = http.client.HTTPSConnection if secure else http.client.HTTPConnection
    proxy = _proxy_for(p)
    if not proxy:
        return kind(p.hostname, port, timeout=CONNECT_S, **context), "", {}
    q = urllib.parse.urlsplit(proxy if "://" in proxy else "http://" + proxy)
    if q.scheme != "http" or not q.hostname:
        raise Refused(f"This PC's proxy is of a kind the app cannot use ({q.scheme}): {FILES[3:]}")
    auth = {}
    if q.username is not None:
        pair = f"{urllib.parse.unquote(q.username)}:{urllib.parse.unquote(q.password or '')}"
        auth = {"Proxy-Authorization": "Basic " + base64.b64encode(pair.encode()).decode()}
    conn = kind(q.hostname, q.port or 80, timeout=CONNECT_S, **context)
    if secure:
        conn.set_tunnel(p.hostname, port, headers=auth)
        return conn, "", {}
    return conn, f"http://{p.netloc}", auth


def _shut(sock) -> None:
    """End a connection another thread is waiting on."""
    try:
        socket.socket.shutdown(sock, socket.SHUT_RDWR)        # (the plain socket's: SSLSocket's own drops its state)
    except (OSError, ValueError, TypeError):
        pass


class Job:
    """One fetch. Read from the page at every redraw: ``state`` ("running", "done", "failed", "cancelled"), ``words``,
    ``share`` 0 … 1, ``error`` (one sentence), ``note``; ``kept`` (``place_store.Kept``) and ``folder`` when done."""

    def __init__(self, scene, sq: Square, want, folder: str, pol, have: str, again: bool, on_done=None):
        self.square, self.want, self.folder, self.policy = sq, tuple(k for k in KEYS if k in want), folder, pol
        self.have, self.again, self.on_done = have, again, on_done
        self.scene_uid = scene.session_uid
        self.state, self.words, self.share, self.error, self.note = "running", "Starting…", 0.0, "", ""
        self.kept = None
        self.asked: list = []                       # every address asked (tests, the report)
        self.bytes = 0
        self.began = time.monotonic()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._sock = None
        self._late = False                          # a request ran out of time
        self._keeping = False
        self._outcome = ""                          # what the thread ended with; ``tick`` makes it the state
        self._thread = threading.Thread(target=self._run, name="Fresing place", daemon=True)

    # ---- from the main thread
    @property
    def running(self) -> bool:
        return self.state == "running"

    def cancel(self, why: str = "") -> bool:
        """Stop at once; the connection is closed, nothing of this fetch is kept. False: it was over already, or its files
        are being put in place this moment (it is done in a blink)."""
        with self._lock:
            if self.state != "running" or self._keeping or self._outcome:
                return False
            self._stop.set()
            self.state, self.words, self.error = "cancelled", "Stopped", why
            sock = self._sock
        if sock is not None:
            _shut(sock)
        return True

    def wait(self, seconds: float = 600.0) -> str:
        """Until it is over (background runs and tests: no timer runs there). The state."""
        self._thread.join(seconds)
        tick()
        return self.state

    # ---- in the thread
    def _say(self, words: str, share: float | None = None) -> None:
        with self._lock:
            if self.state == "running":
                self.words = words
                if share is not None:
                    self.share = max(self.share, min(1.0, share))

    def _check(self) -> None:
        if self._stop.is_set():
            raise _Stopped

    def _sleep(self, seconds: float, words: str) -> None:
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0:
            self._say(words.format(n=max(1, round(left))))
            if self._stop.wait(min(1.0, left)):
                raise _Stopped

    def _commit(self) -> bool:
        with self._lock:
            if self._stop.is_set():
                return False
            self._keeping = True
            return True

    def _run(self) -> None:
        outcome, error = "failed", ""
        try:
            self._work()
            outcome = "done"
        except _Stopped:
            outcome = "cancelled"
        except (Refused, PlaceStoreError, mapdata.MapError, geotiff.HeightFileError) as ex:
            error = str(ex)
        except MemoryError:
            error = "This square needs more memory than there is: take a smaller one"
        except Exception as ex:  # noqa: BLE001 - never a silent end
            traceback.print_exc()
            error = f"The place could not be fetched ({type(ex).__name__}): try again, {FILES}"
        with self._lock:
            if self.state == "running":
                self.error, self._outcome = error, outcome

    def _work(self) -> None:
        sq = self.square
        before = {}
        if self.have:
            self._say("Reading what is there already…", 0.02)
            d = place_store.files(self.have)
            before = {s["key"]: place_store.Got(s["key"], {f["name"]: d["bytes"][f["name"]] for f in s["files"]}, s)
                      for s in d["sources"]}
        gots, known, new = [], None, False
        weight = {"map": 0.6, "heights": 0.25, "cover": 0.1}
        whole, at = sum(weight[k] for k in self.want), 0.0
        for key in KEYS:
            self._check()
            if key in before:                       # there already (also one that was not asked for now: it stays)
                gots.append(before[key])
                continue
            if key not in self.want:
                continue
            part = (sq.key, key, self.policy.base(key))
            if part in _PARTS and not self.again:   # came whole before another server failed
                g = _PARTS[part]
            else:
                share = (at, at + weight[key] / whole * 0.93)
                g, m = _map(self, share) if key == "map" else (_parts(self, key, share), None)
                known = m or known
                if any(p[0] != sq.key for p in _PARTS):
                    _PARTS.clear()                  # another square: what was kept of the last one goes
                _PARTS[part] = g
            new = True
            gots.append(g)
            at += weight[key] / whole * 0.93
            self._say(self.words, at)
        self._check()
        self._say("Reading the answers…", 0.94)
        kept = place_store.assemble(sq, gots, known_map=known)
        if new or os.path.normcase(self.have) != os.path.normcase(self.folder):
            self._say("Keeping it…", 0.98)
            self._keep(sq, gots)
        elif not self._commit():
            raise _Stopped
        kept.folder = self.folder
        self.kept = kept

    def _keep(self, sq, gots) -> None:
        from .. import __version__
        try:
            place_store.write(self.folder, sq, gots, __version__, self._stop.is_set, self._commit)
        except PlaceStoreError as ex:
            if self._stop.is_set():
                raise _Stopped from None
            other = _temp_folder(sq)
            if os.path.normcase(os.path.dirname(self.folder)) == os.path.normcase(os.path.dirname(other)):
                raise
            place_store.write(other, sq, gots, __version__, None if self._keeping else self._stop.is_set,
                              None if self._keeping else self._commit)
            self.folder, self.note = other, f"{ex}. It is kept in the temp folder for now: save the project elsewhere."


def _server(job, key) -> str:
    host = urllib.parse.urlsplit(job.policy.base(key)).netloc
    return (f"Your organisation's own {_NAMES[key]}" if job.policy.own(key) else f"The {_NAMES[key]}") + f" ({host})"


def _low(who: str) -> str:
    return who[0].lower() + who[1:]


def _why(job, key, ex) -> str:
    """A connection that failed, in one sentence with what to do."""
    who, text = _server(job, key), str(ex)
    if job._late:
        return f"{who} takes too long: try again later or with a smaller square, {FILES}"
    if m := re.search(r"Tunnel connection failed: (\d+)", text):
        return _proxy_words(int(m[1]))
    if isinstance(ex, socket.gaierror):
        return f"{who} cannot be found: check the internet connection – or this network does not allow it, then {FILES[3:]}"
    if isinstance(ex, ssl.SSLCertVerificationError):
        return (f"{who} could not be trusted: its certificate is not accepted on this PC (a company network that reads along "
                f"does this – ask your IT), {FILES}")
    if isinstance(ex, TimeoutError):
        return f"{who} does not answer: try again later, {FILES}"
    if isinstance(ex, ConnectionRefusedError):
        return f"{who} does not take the connection: try again later, {FILES}"
    return f"The connection to {_low(who)} broke off: try again, {FILES}"


def _proxy_words(code: int) -> str:
    if code == 407:
        return ("This network's proxy wants a log-in. A proxy with a Windows log-in is not tried in this app: ask your IT for "
                f"a way round it, {FILES}")
    return f"This network's proxy does not allow this server ({code}): ask your IT, {FILES}"


def _same_server(a: str, b: str) -> bool:
    p, q = urllib.parse.urlsplit(a), urllib.parse.urlsplit(b)
    return (p.scheme, p.netloc.lower()) == (q.scheme, q.netloc.lower())


def _request(job, key, url: str, body: bytes | None = None, headers=None, most: int = 1 << 20, first: float = READ_S,
             total: float = RANGE_TOTAL_S, progress=None) -> tuple:
    """(status, headers in small letters, bytes) of one address of the table; sent on at most three times, on the same
    server only."""
    for _ in range(4):
        st, hd, data = _once(job, key, url, body, headers or {}, most, first, total, progress)
        if st not in (301, 302, 303, 307, 308):
            return st, hd, data
        to = urllib.parse.urljoin(url, hd.get("location", ""))
        if not _same_server(url, to) or place_store.in_table(to, job.policy) != key or (body is not None and st not in (307, 308)):
            raise Refused(f"{_server(job, key)} sends on to another address, which is not in the list you agreed to: "
                          f"not asked. Try again later, {FILES}")
        url = to
    raise Refused(f"{_server(job, key)} sends on without end: try again later, {FILES}")


def _once(job, key, url, body, headers, most, first, total, progress) -> tuple:
    if place_store.in_table(url, job.policy) != key:             # the one gate: nothing else is ever asked
        raise Refused("This address is not in the list of what may be asked: not asked")
    p = urllib.parse.urlsplit(url)
    while not _BIG.acquire(timeout=0.2):
        job._check()
    clock = None
    try:
        job._check()
        conn, before, extra = _connection(p)
        try:
            job._late = False
            job.asked.append(url)
            conn.connect()
            sock = conn.sock
            with job._lock:
                job._sock = sock
            job._check()

            def late():
                job._late = True
                _shut(sock)
            clock = threading.Timer(total, late)
            clock.daemon = True
            clock.start()
            sock.settimeout(first)
            target = before + (p.path or "/") + (f"?{p.query}" if p.query else "")
            conn.request("POST" if body is not None else "GET", target, body=body,
                         headers={"User-Agent": user_agent(), "Accept": "*/*", "Connection": "close", **headers, **extra})
            resp = conn.getresponse()
            try:
                sock.settimeout(READ_S)
            except OSError:
                pass
            hd = {k.lower(): v for k, v in resp.getheaders()}
            said = hd.get("content-length", "")
            said = int(said) if said.isdigit() and "transfer-encoding" not in hd else None
            good = resp.status in (200, 206)
            limit = most if good else 1 << 16
            if good and said is not None and said > limit:
                raise Refused(_too_big(job, key))
            out, n = [], 0
            while chunk := resp.read(1 << 16):
                n += len(chunk)
                if n > limit:
                    if good:
                        raise Refused(_too_big(job, key))
                    break
                out.append(chunk)
                job.bytes += len(chunk)
                if progress and good:
                    progress(n, said)
                job._check()
            if good and said is not None and n < said:
                raise ConnectionResetError("cut off")
            return resp.status, hd, b"".join(out)
        finally:
            with job._lock:
                job._sock = None
            conn.close()
    except (_Stopped, Refused):
        raise
    except (OSError, http.client.HTTPException, ValueError) as ex:
        if job._stop.is_set():
            raise _Stopped from None
        raise Refused(_why(job, key, ex)) from None
    finally:
        if clock is not None:
            clock.cancel()
        _BIG.release()


def _too_big(job, key) -> str:
    return f"{_server(job, key)} sends far more than this square should need: not used. Take a smaller square, {FILES}"


def _said_wait(hd: dict) -> float | None:
    """Seconds of a Retry-After line (a number or a date)."""
    text = hd.get("retry-after", "").strip()
    if text.isdigit():
        return float(min(int(text), 10 ** 6))
    try:
        return max(0.0, email.utils.parsedate_to_datetime(text).timestamp() - time.time()) if text else None
    except (ValueError, TypeError, OverflowError):
        return None


def _status_wait(job) -> float | None:
    """The map server's own page about this PC's places in its queue: seconds until the next one is free."""
    try:
        st, _, data = _request(job, "map", job.policy.base("map") + "status", first=READ_S, total=60.0)
    except Refused:
        return None
    text = data.decode("utf-8", "replace") if st == 200 else ""
    if re.search(r"\b[1-9]\d* slots? available now", text):
        return 0.0
    waits = [int(n) for n in re.findall(r"in (\d{1,6}) seconds", text)]
    return float(min(waits)) + 1.0 if waits else None


def _asked(job, key, url, **more) -> tuple:
    """``_request``, asked again when the server is busy: when it says so, three times in all."""
    base = job.policy.base(key)
    for n in range(TRIES):
        until = _LATER.get(base, 0.0) - time.time()
        if until > WAIT_MOST:
            raise Refused(_later_words(job, key, until))
        if until > 0:
            job._sleep(until, f"The {_NAMES[key]} asked to wait: {{n}} s")
        st, hd, data = _request(job, key, url, **more)
        if st not in BUSY:
            return st, hd, data
        wait = _said_wait(hd)
        if wait is None and key == "map" and st == 429:
            wait = _status_wait(job)
        if wait is not None:
            _LATER[base] = time.time() + wait
            if wait > WAIT_MOST:
                raise Refused(_later_words(job, key, wait))
        if n < TRIES - 1:
            wait = max(1.0, wait) if wait is not None else WAITS[min(n, len(WAITS) - 1)]
            job._sleep(wait, f"The {_NAMES[key]} is busy: asked again in {{n}} s ({n + 2} of {TRIES})")
    raise Refused(f"{_server(job, key)} is too busy right now: try again in a few minutes, {FILES}")


def _later_words(job, key, seconds: float) -> str:
    at = _dt.datetime.now() + _dt.timedelta(seconds=seconds)
    when = f"{at:%H:%M}" if at.date() == _dt.date.today() else f"{at:%d %b %H:%M}"
    return f"{_server(job, key)} asks to wait until {when}: try again then, {FILES}"


def _bad_status(job, key, st: int) -> str:
    who = _server(job, key)
    if st == 407:
        return _proxy_words(st)
    if st in (401, 403, 406):
        ask = "ask your IT" if job.policy.own(key) else "look for an update of the app"
        return f"{who} refuses this app ({st}): try again later or {ask}, {FILES}"
    if st == 400:
        return f"{who} did not understand the question (400): look for an update of the app, {FILES}"
    if st == 404:
        return f"{who} does not have this (404): try again later, {FILES}"
    if st == 413:
        return f"{who} finds this square too big ({st}): take a smaller one, {FILES}"
    return f"{who} has a fault ({st}): try again later, {FILES}"


def _is_page(data: bytes, hd: dict) -> bool:
    head = data[:300].lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    return head.startswith((b"<!doctype html", b"<html")) or "text/html" in hd.get("content-type", "").lower()


def _page_words(job, key) -> str:
    return (f"Instead of {_low(_server(job, key))} a web page answered: this network may want a "
            f"log-in first (open any page in your browser), then try again, {FILES}")


def _map(job, share) -> tuple:
    """The map of the square: one question, one answer."""
    sq = job.square
    job._say("Asking for the map: the server works it out…", share[0])
    body = urllib.parse.urlencode({"data": place_store.query(sq)}).encode("ascii")
    guess = max(1.0, place_store.expect(sq, ("map",)).mb) * 1e6

    def progress(n, whole):
        job._say(f"The map: {n / 1e6:.1f} MB", share[0] + (share[1] - share[0]) * min(0.95, n / (whole or guess)))
    st, hd, data = _asked(job, "map", job.policy.base("map") + "interpreter", body=body, most=MAP_MOST,
                          headers={"Content-Type": "application/x-www-form-urlencoded", "Accept-Encoding": "gzip"},
                          first=MAP_FIRST_S, total=MAP_TOTAL_S, progress=progress)
    if st != 200:
        raise Refused(_bad_status(job, "map", st))
    if _is_page(data, hd):
        raise Refused(_page_words(job, "map"))
    job._say("Reading the map…", share[1])
    half = f"{_server(job, 'map')} stopped before it was done: take a smaller square or try again later, {FILES}"
    try:
        m = mapdata.read(data)
    except mapdata.MapError as ex:
        if "gave up" in str(ex):
            raise Refused(half) from None
        raise Refused(f"The answer of {_low(_server(job, 'map'))} cannot be used ({str(ex).rstrip('.')}): try again, "
                      f"{FILES}") from None
    if m.incomplete:                               # it ran out of time or memory: half an answer is none
        raise Refused(half)
    origin = place_store.OWN_SERVER if job.policy.own("map") else place_store.BY_KEY["map"].to
    return place_store.map_got(data, m, origin), m


def _parts(job, key: str, share) -> place_store.Got:
    """The heights or the land cover: of each file only the parts the square needs."""
    sq, base = job.square, job.policy.base(key)
    what = "heights" if key == "heights" else "land cover"
    todo = place_store.files_of(sq, key)
    files, sizes, empty, came = {}, {}, [], 0
    for i, (name, path, corner) in enumerate(todo):
        of = f" ({i + 1} of {len(todo)})" if len(todo) > 1 else ""
        job._say(f"The {what}{of}…", share[0] + (share[1] - share[0]) * i / len(todo))
        ask, pieces, tag, there = place_store.request(sq, key), place_store.Pieces(), None, True
        while there and (needs := ask.needs()):
            for start, n in needs:
                if came + n > RANGE_MOST:
                    raise Refused(_too_big(job, key))
                st, hd, data = _asked(job, key, base + path, headers={"Range": f"bytes={start}-{start + n - 1}"},
                                      most=n)
                if st == 404 and not pieces.parts and (job.policy.own(key) or b"NoSuchKey" in data):
                    empty.append(corner)           # open sea: these servers hold no file there
                    there = False
                    break
                if st == 200 and not _is_page(data, hd):
                    raise Refused(f"{_server(job, key)} does not give parts of a file, only whole ones: "
                                  + ("ask your IT" if job.policy.own(key) else "try again later") + f", {FILES}")
                if _is_page(data, hd) and st in (200, 206, 404):
                    raise Refused(_page_words(job, key))
                if st != 206:
                    raise Refused(_bad_status(job, key, st))
                size = _range(hd, start, n, len(data))
                same = (size, hd.get("etag", ""))
                if not size or (tag is not None and tag != same):
                    raise Refused(f"{_server(job, key)} gave another part than the one asked for: try again, {FILES}")
                tag = same
                pieces.size = size
                pieces.add(start, data)
                came += len(data)
                ask.feed(start, data)
                job._say(f"The {what}{of}: {came / 1e6:.1f} MB")
        if there:
            ask.raster()                           # it can be read: only then is it kept
            files[name], sizes[name] = pieces.to_bytes(), pieces.size
    if not files and job.policy.own(key):
        raise Refused(f"{_server(job, key)} has no file for this square: ask your IT whether the address is right, {FILES}")
    origin = place_store.OWN_SERVER if job.policy.own(key) else place_store.BY_KEY[key].to
    return place_store.got(key, files, origin=origin, sizes=sizes, empty=empty)


def _range(hd: dict, start: int, n: int, came: int) -> int:
    """The whole file's length when the answer is the part that was asked for (shorter only at the file's end), else 0."""
    m = re.fullmatch(r"bytes (\d{1,15})-(\d{1,15})/(\d{1,15})", hd.get("content-range", "").strip())
    if not m:
        return 0
    a, b, size = (int(x) for x in m.groups())
    return size if a == start and b - a + 1 == came and b == min(start + n, size) - 1 else 0


# ------------------------------------------------------------------------------------------------ where a scene's place is

def _temp_root() -> str:
    return os.path.join(tempfile.gettempdir(), TEMP)


def _temp_folder(sq: Square) -> str:
    f = os.path.join(_temp_root(), f"{sq.key}-{uuid.uuid4().hex[:8]}")
    _MINE.add(f)
    return f


def _in_temp(folder: str) -> bool:
    return os.path.normcase(os.path.dirname(os.path.abspath(folder))) == os.path.normcase(os.path.abspath(_temp_root()))


def said(scene) -> dict:
    """The scene's place as the project keeps it ({} = none): the square and its folder's name."""
    try:
        d = json.loads(scene.get(PROP, "") or "{}")
        return dict(d, square=Square.from_data(d)) if isinstance(d, dict) and d else {}
    except (ValueError, TypeError, PlaceStoreError):
        return {}


def _end(name) -> str:
    m = re.search(place_store.FOLDER_END + r"(_\d{1,3})?$", str(name or ""))
    return m[0] if m else place_store.FOLDER_END


def _beside(scene) -> list:
    """Where the scene's folder may lie beside the saved project: named after it, else as it was called when it was made
    (the project was renamed outside the app)."""
    if not bpy.data.filepath:
        return []
    name = str(said(scene).get("folder") or "")
    out = [os.path.splitext(bpy.path.abspath(bpy.data.filepath))[0] + _end(name)]
    if name and name == os.path.basename(name) and "\\" not in name and name not in (".", ".."):
        other = os.path.join(os.path.dirname(out[0]), name)
        if os.path.normcase(other) != os.path.normcase(out[0]):
            out.append(other)
    return out


def folder(scene) -> str:
    """The folder with the scene's place, whole, or ""."""
    d = said(scene)
    if not d:
        return ""
    sq = d["square"]
    for f in (*_beside(scene), _AT.get(scene.session_uid, ""), *_temps(sq)):
        if f and place_store.look(f, sq):
            return f
    return ""


def _temps(sq: Square) -> list:
    try:
        names = [n for n in os.listdir(_temp_root()) if n.startswith(sq.key + "-")]
        paths = [os.path.join(_temp_root(), n) for n in names]
        return sorted(paths, key=os.path.getmtime, reverse=True)
    except OSError:
        return []


def _target(scene, sq: Square) -> str:
    """Where a place fetched now is kept: beside the saved project – in the scene's own folder, or in the next free one when
    another scene of the project uses that for another square –, else in the temp folder until the project is saved."""
    if not bpy.data.filepath:
        return next((f for f in _temps(sq) if f in _MINE), "") or _temp_folder(sq)
    stem = os.path.splitext(bpy.path.abspath(bpy.data.filepath))[0]
    taken = {_end(d.get("folder")) for s in bpy.data.scenes if s != scene and (d := said(s)) and d["square"] != sq}
    ends = [_end(said(scene).get("folder")), place_store.FOLDER_END] + [f"{place_store.FOLDER_END}_{n}" for n in range(2, 99)]
    return stem + next(e for e in ends if e not in taken)


def find(scene, sq: Square, want=KEYS) -> str:
    """A folder that holds this square already (all of ``want`` – else the one with the most of it, at least the map):
    the project's, the temp folder, the library folders "Places"."""
    from . import locations
    places = [*_beside(scene), _AT.get(scene.session_uid, "")]
    if bpy.data.filepath:
        stem = os.path.splitext(bpy.path.abspath(bpy.data.filepath))[0]
        places += [stem + _end(said(s).get("folder")) for s in bpy.data.scenes]
    places += _temps(sq)
    try:
        for root in locations.paths("places"):
            places += [root] + [e.path for e in os.scandir(root) if e.is_dir()]
    except OSError:
        pass
    best, most = "", 0
    for f in dict.fromkeys(p for p in places if p):
        if not place_store.look(f, sq):
            continue
        n = len({s["key"] for s in place_store.read(f)["sources"]} & set(want))
        if n > most:
            best, most = f, n
        if most == len(set(want)):
            break
    return best


# --------------------------------------------------------------------------------------------------------- start, tick, done

def job() -> Job | None:
    return _JOB[0]


def busy() -> bool:
    return _JOB[0] is not None and _JOB[0].running


def start(scene, sq: Square, want=KEYS, again: bool = False, on_done=None) -> Job:
    """Fetch what is not there yet of a square, in the background. ``Refused`` (one sentence) when it may not: no yes yet
    (``question``), switched off, one runs already. ``again`` = ask the servers although it is there. ``on_done(job)`` is
    called in the main thread when the place is kept."""
    if busy():
        raise Refused("A place is being fetched already: wait for it or press Cancel")
    from . import compat
    if why := compat.blocked(scene):
        raise Refused(why)
    want = tuple(k for k in KEYS if k in want or k == "map")        # without the map there is no place
    have = "" if again else find(scene, sq, want)
    pol = policy()
    if not (have and place_store.look(have, sq, want)):              # something must be asked for
        if off := _off(pol):
            raise Refused(off)
        if question(sq, want)["ask"]:
            raise Refused("Nothing is sent before you agreed to the list of what goes where")
    j = Job(scene, sq, want, _target(scene, sq), pol, have, again, on_done)
    _JOB[0] = j
    j._thread.start()
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=0.2)
    return j


def cancel() -> bool:
    return _JOB[0] is not None and _JOB[0].cancel()


def tick():
    """The main thread's part: takes over what the thread ended with. Runs by itself while a place is fetched."""
    j = _JOB[0]
    if j is None:
        return None
    if j.running and not j._outcome and j.asked and not _online():
        j.cancel("Online access was switched off: the fetch was stopped")
    if j.running and j._outcome:
        end, j._outcome = j._outcome, ""
        if end == "done":
            _done(j)
        j.state, j.words = end, {"done": "Done", "failed": "Not fetched"}.get(end, "Stopped")
        j.share = 1.0 if end == "done" else j.share
        if end == "done" and j.on_done:
            try:
                j.on_done(j)
            except Exception:  # noqa: BLE001 - the place is kept whatever the page does with it
                traceback.print_exc()
    if not bpy.app.background:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()
    return 0.2 if j.running else None


def _done(j: Job) -> None:
    scene = next((s for s in bpy.data.scenes if s.session_uid == j.scene_uid), None)
    if scene is None:                               # the scene was deleted meanwhile: the folder is there, nothing uses it
        return
    _use(scene, j.square, j.folder)
    j.folder = _follow(scene) or j.folder           # saved (under another name) while it was fetched
    if j.kept is not None:
        j.kept.folder = j.folder


def _use(scene, sq: Square, where: str) -> None:
    _AT[scene.session_uid] = where
    scene[PROP] = json.dumps({**sq.to_data(), "folder": "" if _in_temp(where) else os.path.basename(where)})


def from_files(scene, sq: Square, map_path: str, heights=(), cover=(), metres: bool = False, surface: bool = True):
    """"From files…": a map file and GeoTIFFs from the user's disk instead of the servers – nothing is asked on the network.
    The ``Kept`` place. ``Refused`` in words; ``geotiff.HeightUnitUnknown`` = ask "are these metres?", then ``metres=True``.
    (``place_store.from_files``; the credit of the user's own files is his to complete.)"""
    from . import compat
    if busy():
        raise Refused("A place is being fetched already: wait for it or press Cancel")
    if why := compat.blocked(scene):
        raise Refused(why)
    try:
        from .. import __version__
        gots, kept = place_store.from_files(sq, map_path, heights, cover, metres, surface)
        where = _target(scene, sq)
        kept.folder = place_store.write(where, sq, gots, __version__)
    except geotiff.HeightUnitUnknown:
        raise
    except (PlaceStoreError, mapdata.MapError, geotiff.HeightFileError) as ex:
        raise Refused(str(ex)) from None
    _use(scene, sq, where)
    return kept


def kept(scene):
    """The scene's place read from its folder (``place_store.Kept``), None when the scene has none. ``Refused`` in words."""
    if not said(scene):
        return None
    where = folder(scene)
    if not where:
        raise Refused(missing_words(scene))
    try:
        return place_store.load(where)
    except PlaceStoreError as ex:
        raise Refused(str(ex)) from None


def save_to_library(scene) -> str:
    """The scene's place copied into the user's first folder "Places" (Fresing Settings > Locations). The new folder."""
    from . import locations
    where, root = folder(scene), locations.save_folder("places")
    if not where:
        raise Refused(missing_words(scene) or "This project has no real place")
    if not root:
        raise Refused("There is no folder for places: add one in Fresing Settings > Locations")
    try:
        return place_store.copy(where, os.path.join(root, said(scene)["square"].file_name()))
    except PlaceStoreError as ex:
        raise Refused(str(ex)) from None


def credits(scene) -> list:
    """The lines a picture, film or page of this scene's place carries ([] = none). The map's line also when the folder is
    gone: what was made from it is still there."""
    if not said(scene):
        return []
    try:
        return place_store.credit_lines(place_store.read(folder(scene))["sources"])
    except PlaceStoreError:
        s = place_store.BY_KEY["map"]
        return [f"{s.credit} ({s.link})"]


def missing_words(scene) -> str:
    """One line when the project names a place whose folder is not there, else ""."""
    d = said(scene)
    if not d or folder(scene):
        return ""
    name = d.get("folder") or place_store.FOLDER_END[1:]
    return (f"The folder {name} with the map and the heights of {d['square'].words()} is not beside this project: put it "
            "there, or get the place again. What was made from it stays as it is.")


def travel_item(scene):
    """The travel check's line: the folder is not in a project copy, and whose data the place is made from."""
    if not said(scene):
        return None
    from ..core import travel_check as core
    where = folder(scene)
    name = os.path.basename(where) if where else said(scene).get("folder") or "place"
    return core.Item(name=name, kind="place", source="own", note=core.place_note(name, bool(where)),
                     author="; ".join(credits(scene)))


# ----------------------------------------------------------------------------------------------------- saved, moved, opened

def _follow(scene) -> str:
    """Bring the scene's folder beside the project as it is called now. The folder it lies in then ("" = nothing done)."""
    if not said(scene) or not bpy.data.filepath:
        return ""
    sq, at = said(scene)["square"], _AT.get(scene.session_uid, "")
    want = os.path.splitext(bpy.path.abspath(bpy.data.filepath))[0] + _end(said(scene).get("folder"))
    here = place_store.look(want, sq)
    if not at or os.path.normcase(at) == os.path.normcase(want):
        at = "" if here else folder(scene)          # opened, never saved elsewhere: only a folder that is not there yet
        if not at:
            if here:
                _use(scene, sq, want)
            return want if here else ""
    if not place_store.look(at, sq):
        return ""
    want = _target(scene, sq)
    try:
        place_store.copy(at, want)
    except PlaceStoreError as ex:
        print("Fresing Render: the place could not be put beside the project:", ex)
        return ""
    if at in _MINE and not any(v == at for k, v in _AT.items() if k != scene.session_uid):
        shutil.rmtree(at, ignore_errors=True)       # ours: it was only waiting for the project's name
    _use(scene, sq, want)
    return want


@persistent
def _on_save_post(*_args):
    """Saved for the first time or under another name: the folder goes along. (A copy saved aside – a backup, a job for the
    render queue – leaves the project's own name as it is: nothing happens then.)"""
    for scene in bpy.data.scenes:
        try:
            _follow(scene)
        except Exception:  # noqa: BLE001 - never stop a save
            traceback.print_exc()


@persistent
def _on_load_post(*_args):
    if busy():
        _JOB[0].cancel("Another project was opened: the fetch was stopped")
    _AT.clear()
    for scene in bpy.data.scenes:
        try:
            if where := folder(scene):
                _AT[scene.session_uid] = where
        except Exception:  # noqa: BLE001 - never stop a load
            traceback.print_exc()


def register():
    bpy.app.handlers.save_post.append(_on_save_post)
    bpy.app.handlers.load_post.append(_on_load_post)


def unregister():
    cancel()
    if not bpy.app.background and bpy.app.timers.is_registered(tick):
        bpy.app.timers.unregister(tick)
    for lst, fn in ((bpy.app.handlers.save_post, _on_save_post), (bpy.app.handlers.load_post, _on_load_post)):
        if fn in lst:
            lst.remove(fn)
