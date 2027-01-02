"""Fetching a real place (task 0863b, study 0636 R4): the map, the heights and the land cover of one square – **the only
new file that may reach the network**. What may be asked, of whom and why is ``core/place_store.SOURCES``: ``_once`` refuses
every address that is not under its row of that table, and every one before the yes (``Job.may_ask``). The hand-over note for the page (0863c): ``tasks/0863/FETCH-API.md``.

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
import hashlib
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
import zlib

import bpy
from bpy.app.handlers import persistent

from ..core import geotiff, mapdata, place_nl, place_nl_houses, place_prorail, place_store
from ..core.place_store import EVERY, FAR, KEYS, ROW, PlaceStoreError, Square
from ..core.repo import REPO_URL
from . import place_photo

ENV = "FRESING_PLACE_FILE"              # tests: the file with the user's yes
FILE_NAME = "fresing_place.json"
PROP = "fr_real_place"                       # on the scene: {"lat", "lon", "width", "depth", "folder"} – the user's choice
TEMP = "fresing_place"

CONNECT_S = 15.0                        # to reach a server
STEP_S = 0.5                            # a wait looks at Cancel this often (Windows may not wake a wait when it is shut)
READ_S = 45.0                           # without a single byte
MAP_FIRST_S = 215.0                     # the map server works up to 180 s before its first byte
RANGE_TOTAL_S = 180.0                   # one part of a height file, all of it
MAP_TOTAL_S = 900.0
MAP_MOST = mapdata.FILE_MOST
RANGE_MOST = 300_000_000                # bytes of one source's parts together
PAGE_MOST = 40_000_000                  # … of one answer about the Dutch railways
ROOFS_MOST = 300_000_000                # … of the roofs' pages
ROOFS_LEAST = 0.99                      # of the buildings the server counts: fewer is not used, a few less is said
TRIES = 3                               # a busy server is asked three times in all
BUSY = (429, 502, 503, 504)
WAITS = (15.0, 30.0)                    # when it does not say how long
WAIT_MOST = 180.0                       # longer than this is not waited for: the sentence names the time
FILES = "or take a downloaded file with From files…"

_NAMES = {"tiles": "map picture server", "search": "place search server",
          "weather": "weather server", "map": "map server", "heights": "server for the heights", "cover": "server for the land cover",
          "coast_land": "server for the Dutch land heights", "coast_bed": "server for the Dutch sea bed",
          "nl_land": "server for the Dutch ground heights", "nl_roofs": "server for the Dutch roofs",
          "nl_photo": "server for the Dutch photo from above",
          "rail_nl": "server for the Dutch railways",
          "far_heights": "server for the heights", "far_cover": "server for the land cover", "photo": "server for the satellite photo"}
# a place is made without these when they fail (``place_store.MAYBE``): what is said then
_WITHOUT = {**dict.fromkeys(place_store.COAST, "The shore is made without it"),
            "nl_land": "The ground is made from the 30 m heights", "nl_roofs": "The roofs are a guess",
            "nl_photo": "The place is made without the photo", "rail_nl": "The railway is the map's"}
_BIG = threading.Lock()                 # one request at a time, also when a stopped one still hangs
_JOB: list = [None]
_PARTS: dict = {}                       # what came whole of the last square: {(square key, source, server): Got}
_LATER: dict = {}                       # server -> time.time() before which it asked not to be asked
_AT: dict = {}                          # scene session_uid -> the folder of its place, as last seen
_BEFORE: set = set()                    # folders beside the project this session replaced: gone after the next save
_BAD: set = set()                       # folders whose files turned out damaged
_LOOKED: dict = {}                      # scene session_uid -> (what it was looked up for, when, the folder)
LOOK_S = 3.0                            # a page asks at every redraw: the disk only this often
TEMP_DAYS = 30                          # older folders of unsaved projects are cleared away
_MINE: set = set()                      # the temp folders this app made (another one that runs may use the others)


class Refused(RuntimeError):
    """A fetch that may not start, or an answer that cannot be used: one sentence with what to do."""


class _Stopped(Exception):
    pass


# --------------------------------------------------------------------------------------------- may it be fetched at all

def policy() -> place_store.Policy:
    """What the set-up files say. One that is in use but cannot be read counts as "off": it may have said so."""
    from . import locations
    there = locations.setups()
    read = {item[0].id for item in there}
    for e in locations.state()["setups"]:
        if e.get("id") not in read:
            return place_store.Policy("off", {}, f"{e.get('label') or e.get('name') or e.get('id')}: its file cannot be read now")
    return place_store.policy(there)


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
    known, all_, want = agreed(), want, tuple(dict.fromkeys(ROW.get(k, k) for k in want))
    return {"ask": any((pol.use == "ask" or k == "weather") and (k, pol.base(k)) not in known for k in want),
            "rows": place_store.table(pol, want), "never": place_store.NEVER_SENT,
            "expect": place_store.expect(sq, all_), "off": _off(pol)}


def agree(want=KEYS) -> None:
    """The user's yes to the table shown, kept on this PC for this user."""
    pol = policy()
    _keep_yes(agreed() | {(ROW.get(k, k), pol.base(k)) for k in want})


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


def _context(job):
    """What an https server must show: a certificate this PC trusts, for this name. Python 3.13's extra strictness is off –
    it refuses certificates of company networks that Windows itself accepts."""
    ctx = ssl.create_default_context()
    ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT

    class Tls(_Steps, ssl.SSLSocket):
        def do_handshake(self, block=False):
            self.job = job
            job._hold(self)
            while True:
                job._in_time()
                try:
                    return super().do_handshake(block)
                except TimeoutError:
                    continue
    ctx.sslsocket_class = Tls
    return ctx


class _Steps:
    """A socket that waits in short steps, so that Cancel and the time limits end every wait."""
    job = None

    def recv_into(self, *args):
        since = time.monotonic()
        while True:
            self.job._in_time()
            try:
                return super().recv_into(*args)
            except TimeoutError:
                if time.monotonic() - since > self.job._patience:
                    raise


class _Raw(_Steps, socket.socket):
    pass


def _connection(job, p):
    """(the connection, what to put before the path, headers for the proxy, the host to look up) for an address."""
    secure = p.scheme == "https"
    port = p.port or (443 if secure else 80)
    context = {"context": _context(job)} if secure else {}
    kind = http.client.HTTPSConnection if secure else http.client.HTTPConnection
    proxy = _proxy_for(p)
    if not proxy:
        return kind(p.hostname, port, **context), "", {}, (p.hostname, port)
    q = urllib.parse.urlsplit(proxy if "://" in proxy else "http://" + proxy)
    if q.scheme != "http" or not q.hostname:
        raise Refused(f"This PC's proxy is of a kind the app cannot use ({q.scheme}): {FILES[3:]}")
    at = (q.hostname, q.port or 80)
    auth = {}
    if q.username is not None:
        pair = f"{urllib.parse.unquote(q.username)}:{urllib.parse.unquote(q.password or '')}"
        auth = {"Proxy-Authorization": "Basic " + base64.b64encode(pair.encode()).decode()}
    conn = kind(*at, **context)
    if secure:
        conn.set_tunnel(p.hostname, port, headers=auth)
        return conn, "", {}, at
    return conn, f"http://{p.netloc}", auth, at


def _reach(job, found) -> socket.socket:
    """Connect to the first address of a server that answers."""
    last = None
    for family, kind, proto, _, to in found:
        job._in_time()
        sock = _Raw(family, kind, proto)
        sock.job = job
        try:
            sock.settimeout(CONNECT_S)
            job._hold(sock)
            sock.connect(to)
            sock.settimeout(STEP_S)
            return sock
        except OSError as ex:
            sock.close()
            last = ex
    raise last or OSError("no address")


def _shut(sock) -> None:
    """End a connection another thread is waiting on."""
    try:
        socket.socket.shutdown(sock, socket.SHUT_RDWR)        # (the plain socket's: SSLSocket's own drops its state)
    except (OSError, ValueError, TypeError):
        pass


class Job:
    """One fetch. Read from the page at every redraw: ``state`` ("running", "done", "failed", "cancelled"), ``words``,
    ``share`` 0 … 1, ``error`` (one sentence), ``note``; ``kept`` (``place_store.Kept``) and ``folder`` when done."""

    def __init__(self, scene, sq: Square, want, folder: str, pol, have: str, again: bool, may_ask: bool, on_done=None,
                 own=None):
        self.square, self.want, self.folder, self.policy = sq, tuple(k for k in EVERY if k in want), folder, pol
        self.have, self.again, self.on_done = have, again, on_done
        self.may_ask = may_ask                      # the yes, the company's word and the online switch at the start
        self.own = own                              # "From files…": what ``place_store.from_files`` takes; nothing is asked
        self.ask_metres = False                     # own heights that do not say their unit: ask, then ``metres=True``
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
        self._end = float("inf")                    # … at this moment (time.monotonic)
        self._patience = READ_S                     # seconds without a byte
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

    def _drop(self, why: str) -> None:
        """Whatever it is doing: the project it was for is gone."""
        if not self.cancel(why):
            with self._lock:
                if self.state == "running":
                    self._stop.set()
                    self.state, self.words, self.error, self._outcome = "cancelled", "Stopped", why, ""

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

    def _in_time(self) -> None:
        self._check()
        if time.monotonic() > self._end:
            self._late = True
            raise ConnectionAbortedError("too late")

    def _hold(self, sock) -> None:
        with self._lock:
            self._sock = sock
        self._check()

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
            self.ask_metres = bool(self.own) and isinstance(ex, geotiff.HeightUnitUnknown)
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
        if self.own:
            self._say("Reading your files…", 0.1)
            gots, kept = place_store.from_files(sq, **self.own)
            self._say("Keeping it…", 0.95)
            self._keep(sq, gots)
            kept.folder, self.kept = self.folder, kept
            return
        before, last = {}, {}                       # what is taken as it is; and all of it: kept when a new one does not come
        if self.have:
            self._say("Reading what is there already…", 0.02)
            try:
                d = place_store.files(self.have)
            except PlaceStoreError as ex:           # damaged since it was kept: not there
                _BAD.add(os.path.normcase(self.have))
                if not self.may_ask:
                    raise Refused(f"{ex}") from None
                self.have = ""
            else:
                last = {s["key"]: place_store.Got(s["key"], {f["name"]: d["bytes"][f["name"]] for f in s["files"]}, s)
                        for s in d["sources"] if place_store.there(sq, s)}
                before = {k: g for k, g in last.items() if not self._anew(k)}
        gots, known, new = [], None, False
        weight = {"map": 0.6, "heights": 0.25, "cover": 0.1, "coast_land": 0.15, "coast_bed": 0.1, "nl_land": 0.15,
                  "nl_roofs": 0.4, "nl_photo": 0.2, "rail_nl": 0.2, "far_heights": 0.12, "far_cover": 0.05, "photo": 0.4}
        whole, at = sum(weight[k] for k in self.want), 0.0
        shore = None                                # is there a shore in the square? the map says it (task 0863c)
        for key in EVERY:
            self._check()
            if key in before:                       # there already (also one that was not asked for now: it stays)
                gots.append(before[key])
                continue
            if key not in self.want:
                continue
            if key in place_store.COAST:
                if shore is None:
                    known = known or mapdata.read(list(gots[0].files.values()))
                    shore = place_store.shore(known, sq)
                if not shore:                       # nothing is asked: that it was looked at is kept
                    gots.append(place_store.got(key, {}, origin="not asked: no shore in this square"))
                    new = True
                    continue
            if key == "nl_land" and any(g.key == "coast_land" and g.files for g in gots):
                gots.append(place_store.got(key, {}, origin="not asked: the shore's heights are the same ones"))
                new = True
                continue
            if key == place_store.ROOFS:
                known = known or mapdata.read(list(gots[0].files.values()))
                if not known.of("building"):
                    gots.append(place_store.got(key, {}, origin="not asked: no building in this square"))
                    new = True
                    continue
            if key == place_store.RAIL_NL:          # the same for a railway (task 0906c)
                known = known or mapdata.read(list(gots[0].files.values()))
                if not place_store.railway(known, sq):
                    gots.append(place_store.got(key, {}, origin="not asked: no railway in this square"))
                    new = True
                    continue
            part = (sq.key, key, self.policy.base(key))
            if part in _PARTS and not self._anew(key):   # came whole before another server failed
                g = _PARTS[part]
            else:
                share = (at, at + weight[key] / whole * 0.93)
                try:
                    g, m = _map(self, share) if key == "map" else (_WHOLE.get(key, _parts)(self, key, share), None)
                except Refused as ex:
                    if key not in place_store.MAYBE + FAR:
                        raise
                    # the place can be made without it: said, and asked for again the next time
                    why = str(ex).split(": try")[0].split(", or take")[0]
                    old = last.get(key)
                    self.note = (self.note + " " if self.note else "") + f"{why}. " + (
                        f"What was there of it stays{'' if key in FAR else ': Get it again tries once more'}." if old is not None else
                        "The far land's button asks for it again." if key in FAR else
                        f"{_WITHOUT[key]}: Get what is missing tries once more.")
                    if old is not None:             # (never less than there was)
                        gots.append(old)
                    elif key in place_store.NL:
                        host = f" ({urllib.parse.urlsplit(self.policy.base(key)).netloc})"
                        gots.append(place_store.failed(key, why.replace(host, "") if self.policy.own(key) else why))
                        new = True
                    continue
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
        if new or not self.have or os.path.normcase(self.have) != os.path.normcase(self.folder):
            self._say("Keeping it…", 0.98)
            self._keep(sq, gots)
        elif not self._commit():
            raise _Stopped
        kept.folder = self.folder
        self.kept = kept

    def _anew(self, key: str) -> bool:
        """Asked again although it is there: all that is wanted, or the ``again`` keys."""
        return key in (self.want if self.again is True else self.again or ())

    def _keep(self, sq, gots) -> None:
        from .. import __version__
        try:
            place_store.write(self.folder, sq, gots, __version__, self._stop.is_set, self._commit)
            _BAD.discard(os.path.normcase(self.folder))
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
        if not _same_server(url, to) or not place_store.allowed(to, key, job.policy) or (body is not None and st not in (307, 308)):
            raise Refused(f"{_server(job, key)} sends on to another address, which is not in the list you agreed to: "
                          f"not asked. Try again later, {FILES}")
        url = to
    raise Refused(f"{_server(job, key)} sends on without end: try again later, {FILES}")


def _once(job, key, url, body, headers, most, first, total, progress) -> tuple:
    if not place_store.allowed(url, key, job.policy):            # the one gate: nothing else is ever asked
        raise Refused("This address is not in the list of what may be asked: not asked")
    if not job.may_ask:                                          # … and nothing before the yes
        raise Refused("A part of this place is missing: get it again")
    p = urllib.parse.urlsplit(url)
    job._late, job._end, job._patience = False, float("inf"), READ_S
    conn = None
    held = False
    try:
        conn, before, extra, at = _connection(job, p)
        found = socket.getaddrinfo(*at, type=socket.SOCK_STREAM)
        since = time.monotonic()
        while not _BIG.acquire(timeout=0.2):
            job._check()
            if time.monotonic() - since > 1.0:
                job._say("Waiting for the last fetch to stop…")
        held = True
        job._check()
        conn._create_connection = lambda *_a, **_k: _reach(job, found)
        job._end = time.monotonic() + total
        job.asked.append(url)
        conn.connect()
        job._hold(conn.sock)
        job._patience = first
        target = before + (p.path or "/") + (f"?{p.query}" if p.query else "")
        conn.request("POST" if body is not None else "GET", target, body=body,
                     headers={"User-Agent": user_agent(), "Accept": "*/*", "Connection": "close", **headers, **extra})
        resp = conn.getresponse()
        job._patience = READ_S
        hd = {k.lower(): v for k, v in resp.getheaders()}
        said = hd.get("content-length", "")
        said = int(said) if said.isascii() and said.isdigit() and len(said) < 16 and "transfer-encoding" not in hd else None
        success = resp.status == (206 if "Range" in headers else 200) or (key == "weather" and resp.status == 203)
        good = success and "text/html" not in hd.get("content-type", "").lower()
        limit = most if good else 1 << 16                        # (of anything else only the start is read: which page it is)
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
    except (_Stopped, Refused):
        raise
    except (OSError, http.client.HTTPException, ValueError) as ex:
        if job._stop.is_set():
            raise _Stopped from None
        raise Refused(_why(job, key, ex)) from None
    finally:
        with job._lock:
            job._sock = None
        if conn is not None:
            conn.close()
        if held:
            _BIG.release()


def _too_big(job, key) -> str:
    return f"{_server(job, key)} sends far more than this square should need: not used. Take a smaller square, {FILES}"


def _said_wait(hd: dict) -> float | None:
    """Seconds of a Retry-After line (a number or a date)."""
    text = hd.get("retry-after", "").strip()
    if text.isascii() and text.isdigit():
        return float(int(text)) if len(text) < 7 else 1e6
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
        if key == "weather" or st not in BUSY:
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


def forecast(job, product, point, cache):
    """0863h. One MET product. Share the reply across projects on this PC, including its earliest refresh time."""
    import gzip
    import hashlib
    import io

    from ..core import weather_map as met

    base = job.policy.base("weather")
    url = f"{base}{product}/2.0/complete?lat={point[0]}&lon={point[1]}"
    path = cache / (hashlib.sha256(url.encode()).hexdigest() + ".json")
    old = met.read(path) if path.exists() else {}
    if old.get("until", 0) > time.time():
        if old.get("error"):
            raise Refused(old["error"])
        return old
    if _LATER.get(base, 0) > time.time():
        raise Refused("The weather server is busy, so try later or type the weather.")
    headers = {"Accept-Encoding": "gzip"}
    modified = old.get("modified", "")
    if modified and old.get("answer"):
        try:
            if email.utils.parsedate_to_datetime(modified).timestamp() <= time.time() and "\n" not in modified and "\r" not in modified:
                headers["If-Modified-Since"] = modified
        except (ValueError, TypeError, OSError, OverflowError):
            pass
    minimum = 3 * 3600
    try:
        status, hd, raw = _asked(job, "weather", url, headers=headers, first=12, total=30)
    except Refused as exc:
        if job._late or "does not answer" in str(exc) or "takes too long" in str(exc):
            message = "The weather server took too long, so try later or type the weather."
        else:
            message = "The weather server could not be reached, so try later or type the weather."
        if url in job.asked:  # an interrupted answer still counts as a request
            met.write(path, dict(error=message, until=time.time() + minimum))
        raise Refused(message) from None

    now = time.time()
    # Use the longer worldwide minimum everywhere, even at the edge of the Nordic model.
    until = now + minimum
    if hd.get("expires"):
        try:
            until = max(until, email.utils.parsedate_to_datetime(hd["expires"]).timestamp())
        except (TypeError, ValueError, OSError, OverflowError):
            pass
    if age := re.search(r"max-age=(\d{1,10})", hd.get("cache-control", "")):
        until = max(until, now + int(age[1]))
    if status in BUSY:
        _LATER[base] = now + max(60, _said_wait(hd) or 0)
    if status == 203:
        print("Fresing Render: the weather service is changing, check for an update.")
    try:
        if status == 304 and old.get("answer"):
            record = dict(old, until=until)
        elif status in (200, 203):
            if hd.get("content-encoding", "").lower() == "gzip":
                with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
                    raw = stream.read((2 << 20) + 1)
            if len(raw) > 2 << 20:
                raise ValueError
            record = dict(answer=json.loads(raw), modified=hd.get("last-modified", ""), until=until, fetched=now)
            if not isinstance(record["answer"]["properties"]["timeseries"], list):
                raise ValueError
        elif status in (204, 404, 422) and product == "oceanforecast":
            record = dict(error=met.NO_WAVES, until=until)
        elif status in BUSY:
            record = dict(error="The weather server is busy, so try later or type the weather.",
                          until=max(until, _LATER[base]))
        else:
            record = dict(error="The weather server refused the request, so type the weather instead.", until=until)
    except (ValueError, KeyError, TypeError, RecursionError, EOFError, OSError, zlib.error):
        record = dict(error=met.BROKEN, until=until)
    # Even malformed JSON numbers must not cause another request before expiry.
    try:
        met.write(path, record)
    except ValueError:
        record = dict(error=met.BROKEN, until=until)
        met.write(path, record)
    if "error" in record:
        raise Refused(record["error"])
    return record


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


def _good(job, key, st, hd, data) -> None:
    """An answer with something in it, else ``Refused``. A web page is a network that wants a log-in – unless it comes with the
    server's own "not here" or "a fault"."""
    if st != 200 and st not in (302, 401, 403, 511):
        raise Refused(_bad_status(job, key, st))
    if _is_page(data, hd):
        raise Refused(_page_words(job, key))
    if st != 200:
        raise Refused(_bad_status(job, key, st))


def _dutch_land(job, key: str, share) -> place_store.Got:
    """The Dutch land heights: a few whole answers, one per box of the square (``place_nl.Plan``)."""
    sq = job.square
    base, plan = job.policy.base(key), place_store.coast_plan(sq)
    files, sizes, came = {}, {}, 0
    todo = [a[len(place_nl.LAND_SOURCE.address):] for a in plan.land_addresses()]
    for i, query in enumerate(todo):
        of = f" ({i + 1} of {len(todo)})" if len(todo) > 1 else ""
        job._say(f"The Dutch land heights{of}…", share[0] + (share[1] - share[0]) * i / len(todo))
        st, hd, data = _asked(job, key, base + "v1_0" + query, most=max(4_000_000, int(plan.land_mb * 2e6)),
                              total=RANGE_TOTAL_S)
        came += len(data)
        _good(job, key, st, hd, data)
        ask = plan.land(len(data))
        _reading(job, key, ask.needs)
        _reading(job, key, ask.feed, 0, data)
        if not place_nl.covers(_reading(job, key, ask.raster), plan.boxes[i], plan.land_step):
            raise Refused(f"{_server(job, key)} gave another piece of ground than the one asked for: try again later, {FILES}")
        pieces = place_store.Pieces(len(data), [(0, data)])
        name = f"{key}-{i + 1}.zip"
        files[name], sizes[name] = pieces.to_bytes(), len(data)
        job._say(f"The Dutch land heights{of}: {came / 1e6:.1f} MB")
    origin = place_store.OWN_SERVER if job.policy.own(key) else place_store.BY_KEY[key].to
    return place_store.got(key, files, origin=origin, sizes=sizes)


def _rail_nl(job, key: str, share) -> place_store.Got:
    """The Dutch railways: one list per kind of thing (``place_prorail.LAYERS``), each in as many answers as it takes. Without
    the tracks, their heights and turnouts there is nothing; of the rest is said what did not come."""
    sq = job.square
    base, box = job.policy.base(key), place_prorail.box_of(sq.lat, sq.lon, sq.width, sq.depth)
    files, without, came, most = {}, [], 0, len(place_prorail.LAYERS)
    for i, layer in enumerate(place_prorail.LAYERS):
        job._say(f"The Dutch railways: {layer.words}…", share[0] + (share[1] - share[0]) * i / most)
        if len(without) >= 2:                              # it has a bad day: what is there is enough
            without.append(layer.words)
            continue
        rows = []
        try:
            for _ in range(place_prorail.MOST_PAGES):
                st, hd, data = _asked(job, key, base + place_prorail.question(layer.key, box, len(rows)),
                                      most=PAGE_MOST, total=RANGE_TOTAL_S)
                came += len(data)
                if came > RANGE_MOST:
                    raise Refused(_too_big(job, key))
                if _is_page(data, hd):
                    raise Refused(_page_words(job, key))
                if st != 200:
                    raise Refused(_bad_status(job, key, st))
                try:
                    more, again = place_prorail.page(layer.key, data)
                except place_prorail.ProRailError as ex:
                    raise Refused(f"{_server(job, key)} gave something the app cannot use ({ex}): try again later") from None
                rows += more
                if not again:
                    break
            else:
                raise Refused(_too_big(job, key))
        except Refused:
            if layer.need:
                raise
            without.append(layer.words)
            continue
        files[place_prorail.file_name(layer.key)] = place_prorail.pack(rows)
    origin = place_store.OWN_SERVER if job.policy.own(key) else place_store.BY_KEY[key].to
    return place_store.got(key, files, origin=origin, **({"without": without} if without else {}))


def _dutch_roofs(job, key: str, share) -> place_store.Got:
    """The Dutch roofs, page after page: of every answer only the roof faces are kept (``place_nl_houses.pack``)."""
    base = job.policy.base(key)
    x0, y0, x1, y1 = place_store.coast_plan(job.square).rect
    url, roofs, came, seen, ids = base + place_nl_houses.query(x0, y0, x1, y1), {}, 0, set(), set()
    total, half, odd = 0, False, []
    while url:
        of = f"{len(ids):,}" + (f" of {total:,}" if total else "")
        job._say(f"The true roofs: {of} buildings, {came / 1e6:.1f} MB" if ids else "The true roofs: waiting for the server…",
                 share[0] + (share[1] - share[0]) * (min(0.95, len(ids) / total) if total else 0.0))
        seen.add(url)
        st, hd, data = _asked(job, key, url, most=place_nl_houses.PAGE_MOST, headers={"Accept-Encoding": "gzip"}, total=RANGE_TOTAL_S)
        came += len(data)
        if came > ROOFS_MOST:
            raise Refused(_too_big(job, key))
        _good(job, key, st, hd, data)
        try:
            more, nxt, count, new = place_nl_houses.read(data, odd)
            if count is not None and total and count != total:
                odd.append(f"the server first counted {total:,} buildings, then {count:,}")
            elif count is None and not total and not odd:
                odd.append("the answer does not say how many buildings there are")
            total = max(total, count or 0)
        except place_nl_houses.RoofError as ex:
            raise Refused(f"The answer of {_low(_server(job, key))} cannot be used ({ex}): try again later, {FILES}") from None
        fresh = set(new) - ids                             # (a server that sends one page for ever is not asked for ever)
        ids |= fresh
        roofs.update((r.id, r) for r in more)
        url = place_nl_houses.next_page(url, nxt) if nxt and fresh and len(seen) < place_nl_houses.PAGES_MOST else ""
        if url in seen or not place_store.allowed(url, key, job.policy):
            url = ""
        half = bool(nxt) and not url and not (total and len(ids) >= total)      # (it has more, and that cannot be asked)
    if half or len(ids) < ROOFS_LEAST * total:
        raise Refused(f"{_server(job, key)} stopped before it was done ({len(ids):,} of "
                      f"{f'{total:,}' if total else 'more'} buildings): try again later, {FILES}")
    who = "your organisation's own server" if job.policy.own(key) else base.split("://")[-1] + "collections/pand/items"
    report = f"The true roofs were asked of {who}: {len(ids):,} buildings, {len(roofs):,} of them with a roof."
    if len(ids) < total:
        report += f" It counts {total:,}: {total - len(ids):,} did not come."
    if odd:
        report += f" First thing not as expected: {odd[0]}."
    origin = place_store.OWN_SERVER if job.policy.own(key) else place_store.BY_KEY[key].to
    files = {f"{key}-1.json.gz": place_nl_houses.pack(list(roofs.values()))} if roofs else {}
    return place_store.got(key, files, origin=origin, sizes={n: came for n in files}, report=report)


def _dutch_photo(job, key: str, share) -> place_store.Got:
    """The Dutch photo from above: a JPEG per piece (``place_nl.PhotoPlan``), kept as they come."""
    base, plan = job.policy.base(key), place_nl.photo_plan(place_store.coast_plan(job.square))
    files, came, todo = {}, 0, plan.queries()
    for i, query in enumerate(todo):
        job._say(f"The photo from above ({i + 1} of {len(todo)}): {came / 1e6:.1f} MB",
                 share[0] + (share[1] - share[0]) * i / len(todo))
        st, hd, data = _asked(job, key, base + "v1_0" + query, most=max(2_000_000, plan.size * plan.size * 3),
                              total=RANGE_TOTAL_S)
        came += len(data)
        _good(job, key, st, hd, data)
        if place_nl.jpeg_size(data) != (plan.size, plan.size) or not place_photo.whole(data):
            raise Refused(f"The answer of {_low(_server(job, key))} is not the picture that was asked for: try again later, "
                          f"{FILES}")
        files[f"{key}-{i + 1:03d}.jpg"] = data
    origin = place_store.OWN_SERVER if job.policy.own(key) else place_store.BY_KEY[key].to
    return place_store.got(key, files, origin=origin)


def _parts(job, key: str, share) -> place_store.Got:
    """The heights, the land cover or the Dutch sea bed: of each file only the parts the square needs."""
    sq, base = job.square, job.policy.base(key)
    what = {"heights": "heights", "cover": "land cover", "far_heights": "heights of the far land", "photo": "satellite photo",
            "far_cover": "land cover of the far land"}.get(key, "Dutch sea bed")
    bed = place_store.coast_plan(sq) if key == "coast_bed" else None
    todo = place_store.files_of(sq, key) if bed is None else [(f"{key}.zip", place_nl.BED_SOURCE.address.rsplit("/", 1)[1], None)]
    files, sizes, empty, came = {}, {}, [], 0
    for i, (name, path, corner) in enumerate(todo):
        of = f" ({i + 1} of {len(todo)})" if len(todo) > 1 else ""
        job._say(f"The {what}{of}…", share[0] + (share[1] - share[0]) * i / len(todo))
        ask = place_store.request(sq, key, corner=corner) if bed is None else bed.bed()
        pieces, tag, there = place_store.Pieces(), None, True
        while there and (needs := _reading(job, key, ask.needs)):
            for start, n in needs:
                if came + n > RANGE_MOST:
                    raise Refused(_too_big(job, key))
                st, hd, data = _asked(job, key, base + path, headers={"Range": f"bytes={start}-{start + n - 1}"},
                                      most=n)
                if st == 404 and bed is None and not pieces.parts and (job.policy.own(key) or b"NoSuchKey" in data):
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
                _reading(job, key, ask.feed, start, data)
                job._say(f"The {what}{of}: {came / 1e6:.1f} MB")
        if there:
            _reading(job, key, ask.raster)         # it can be read: only then is it kept
            files[name], sizes[name] = pieces.to_bytes(), pieces.size
    if not files and job.policy.own(key) and key not in FAR:
        raise Refused(f"{_server(job, key)} has no file for this square: it lies out at sea, or the address is wrong (ask your IT), {FILES}")
    origin = place_store.OWN_SERVER if job.policy.own(key) else place_store.row(key).to
    return place_store.got(key, files, origin=origin, sizes=sizes, empty=empty)


_WHOLE = {"coast_land": _dutch_land, "nl_land": _dutch_land, "nl_roofs": _dutch_roofs,
          "nl_photo": _dutch_photo, "rail_nl": _rail_nl}


def _reading(job, key, call, *args):
    """A height file read as it comes; one that cannot be read is said with its server and what to do."""
    try:
        return call(*args)
    except geotiff.HeightFileError as ex:
        raise Refused(f"The answer of {_low(_server(job, key))} cannot be used ({str(ex).rstrip('.')}): try again later, "
                      f"{FILES}") from None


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
    _clear_temp()
    f = os.path.join(_temp_root(), f"{sq.key}-{uuid.uuid4().hex[:8]}")
    _MINE.add(f)
    return f


def _clear_temp() -> None:
    """Places of projects that were never saved, a month old: the app's own folders only."""
    try:
        for e in os.scandir(_temp_root()):
            if re.fullmatch(r"[0-9a-f]{12}-[0-9a-f]{8}", e.name) and e.is_dir(follow_symlinks=False) and \
                    e.path not in _MINE and time.time() - e.stat().st_mtime > TEMP_DAYS * 86400:
                shutil.rmtree(e.path, ignore_errors=True)
    except OSError:
        pass


def _whole(where: str, sq: Square, want=()) -> bool:
    return bool(where) and os.path.normcase(where) not in _BAD and place_store.look(where, sq, want)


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
    """The folder with the scene's place, whole, or "". Cheap enough for a page that draws it."""
    d = said(scene)
    if not d:
        return ""
    what, now = (scene.get(PROP), bpy.data.filepath, _AT.get(scene.session_uid)), time.monotonic()
    last = _LOOKED.get(scene.session_uid)
    if last and last[0] == what and now - last[1] < LOOK_S:
        return last[2]
    where = _folder(scene, d["square"])
    _LOOKED[scene.session_uid] = (what, now, where)
    return where


def _folder(scene, sq: Square) -> str:
    for f in (*_beside(scene), _AT.get(scene.session_uid, "")):
        if _whole(f, sq):
            return f
    if bpy.data.filepath:                           # the project or the folder was given another name outside the app
        try:
            for e in sorted(os.scandir(os.path.dirname(bpy.path.abspath(bpy.data.filepath))), key=lambda e: e.name):
                if re.search(place_store.FOLDER_END + r"(_\d{1,3})?$", e.name) and e.is_dir() and _whole(e.path, sq):
                    return e.path
        except OSError:
            pass
    return next((f for f in _temps(sq) if _whole(f, sq)), "")


def _temps(sq: Square) -> list:
    try:
        names = [n for n in os.listdir(_temp_root()) if n.startswith(sq.key + "-")]
        paths = [os.path.join(_temp_root(), n) for n in names]
        return sorted(paths, key=os.path.getmtime, reverse=True)
    except OSError:
        return []


def _target(scene, sq: Square) -> str:
    """Where a place fetched now is kept: beside the saved project, else in the temp folder until the project is saved. The
    folder of this square when there is one, else a free one: a folder with another square is never written over – the
    project on the disk still names it, and Ctrl+Z goes back to it (``_tidy`` takes it away after the next save)."""
    if not bpy.data.filepath:
        return next((f for f in _temps(sq) if f in _MINE), "") or _temp_folder(sq)
    stem = os.path.splitext(bpy.path.abspath(bpy.data.filepath))[0]
    ends = [_end(said(scene).get("folder")), place_store.FOLDER_END] + [f"{place_store.FOLDER_END}_{n}" for n in range(2, 99)]
    free = ""
    for e in ends:
        try:
            if place_store.read(stem + e)["square"] == sq:
                return stem + e
        except PlaceStoreError:
            free = free or (stem + e if not os.path.exists(os.path.join(stem + e, place_store.PLACE_JSON)) else "")
        if free and e not in ends[:2] and not os.path.exists(stem + e):
            break
    return free or stem + ends[0]


def find(scene, sq: Square, want=KEYS) -> str:
    """A folder that holds this square already (all of ``want`` – else the one with the most of it, at least the map):
    the project's, the temp folder, the library folders "Places"."""
    from . import locations
    places = [*_beside(scene), _AT.get(scene.session_uid, "")]
    if bpy.data.filepath:
        stem = os.path.splitext(bpy.path.abspath(bpy.data.filepath))[0]
        places += [stem + _end(said(s).get("folder")) for s in bpy.data.scenes]
    places += _temps(sq)
    for root in locations.paths("places"):
        try:
            places += [root] + [e.path for e in os.scandir(root) if e.is_dir()]
        except OSError:
            continue
    best, most = "", 0
    for f in dict.fromkeys(p for p in places if p):
        if not _whole(f, sq):
            continue
        n = len({s["key"] for s in place_store.read(f)["sources"] if place_store.there(sq, s)} & set(want))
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
    (``question``), switched off, one runs already. ``again`` = ask the servers although it is there (True, or the sources to ask again). ``on_done(job)`` is
    called in the main thread when the place is kept."""
    if busy():
        raise Refused("A place is being fetched already: wait for it or press Cancel")
    from . import compat
    if why := compat.blocked(scene):
        raise Refused(why)
    want = tuple(k for k in EVERY if k in want or k == "map")        # without the map there is no place
    have, pol = find(scene, sq, want), policy()
    off, ask = _off(pol), question(sq, want)["ask"]
    if again or not place_store.look(have, sq, want):                # something must be asked for
        if off:
            raise Refused(off)
        if ask:
            raise Refused("Nothing is sent before you agreed to the list of what goes where")
    return _go(Job(scene, sq, want, _target(scene, sq), pol, have, again, not off and not ask, on_done))


def _go(j: Job) -> Job:
    _JOB[0] = j
    j._thread.start()
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=0.2, persistent=True)
    return j


def cancel() -> bool:
    return _JOB[0] is not None and _JOB[0].cancel()


def tick():
    """The main thread's part: takes over what the thread ended with. Runs by itself while a place is fetched."""
    j = _JOB[0]
    if j is None:
        return None
    if j.running and not j._outcome and (j.asked or j.square is None) and not _online():
        j.cancel("Online access was switched off: the fetch was stopped")
    if j.running and j._outcome:
        end, j._outcome = j._outcome, ""
        used = end == "done" and _done(j)
        j.state, j.words = end, {"done": "Done", "failed": "Not fetched"}.get(end, "Stopped")
        j.share = 1.0 if end == "done" else j.share
        if used and j.on_done:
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


def _done(j: Job) -> bool:
    scene = next((s for s in bpy.data.scenes if s.session_uid == j.scene_uid), None)
    if scene is None:                               # the scene was deleted meanwhile: the folder is there, nothing uses it
        return False
    if j.square is None:                         # forecast only, never replace the map
        return True
    _use(scene, j.square, j.folder)
    j.folder = _follow(scene) or j.folder           # saved (under another name) while it was fetched
    if j.kept is not None:
        j.kept.folder = j.folder
    return True


def _use(scene, sq: Square, where: str) -> None:
    old = _AT.get(scene.session_uid) or ""
    if old and old != where and bpy.data.filepath and not _in_temp(old) and \
            os.path.dirname(old) == os.path.dirname(where) and said(scene) and said(scene)["square"] != sq:
        _BEFORE.add(old)
    _BEFORE.discard(where)
    _LOOKED.clear()
    _AT[scene.session_uid] = where
    scene[PROP] = json.dumps({**sq.to_data(), "folder": "" if _in_temp(where) else os.path.basename(where)})


def from_files(scene, sq: Square, map_path: str, heights=(), cover=(), metres: bool = False, surface: bool = True,
               on_done=None) -> Job:
    """"From files…": a map file and GeoTIFFs from the user's disk instead of the servers, read in the background like a fetch –
    nothing is asked on the network, so it works whatever the set-up file says. ``Refused`` when it may not start. A job that
    failed with ``ask_metres``: ask "are these heights metres?", then ``metres=True``. (The credit of the user's own files is
    his to complete.)"""
    from . import compat
    if busy():
        raise Refused("A place is being fetched already: wait for it or press Cancel")
    if why := compat.blocked(scene):
        raise Refused(why)
    own = {"map_path": map_path, "height_paths": tuple(heights), "cover_paths": tuple(cover), "metres": metres,
           "surface": surface}
    return _go(Job(scene, sq, (), _target(scene, sq), place_store.Policy("off"), "", False, False, on_done, own))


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
        _BAD.add(os.path.normcase(where))           # the next fetch does not take it for whole
        _LOOKED.clear()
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


def credits(scene, photo: bool = False) -> list:
    """The lines a picture, film or page of this scene's place carries ([] = none). The map's line also when the folder is
    gone: what was made from it is still there. ``photo``: the photo from above lies on its ground."""
    if not said(scene):
        return []
    try:
        return place_store.used_lines(place_store.read(folder(scene))["sources"], photo=photo)
    except PlaceStoreError:
        s = place_store.BY_KEY["map"]
        return [f"{s.credit} ({s.link})"]


def missing_words(scene) -> str:
    """One line when the project names a place whose folder is not beside it, else ""."""
    d = said(scene)
    if not d:
        return ""
    where = folder(scene)
    if where and not (bpy.data.filepath and _in_temp(where)):
        return ""
    if where:
        return (f"The folder with the map and the heights could not be put beside this project: it is still in the temp "
                f"folder ({where}). Save the project where you may write, or it is lost one day.")
    name = d.get("folder") if isinstance(d.get("folder"), str) else ""
    name = os.path.basename(name or os.path.splitext(bpy.data.filepath)[0] + place_store.FOLDER_END)
    if any(os.path.normcase(f) in _BAD for f in _beside(scene)):
        return f"The folder {name} beside this project is damaged: get the place again. What was made from it stays as it is."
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
    here = _whole(want, sq)
    if not at or os.path.normcase(at) == os.path.normcase(want):
        at = "" if here else folder(scene)          # opened, never saved elsewhere: only a folder that is not there yet
        if not at:
            if here:
                _use(scene, sq, want)
            return want if here else ""
    if not _whole(at, sq):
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


def _tidy() -> None:
    """After a save: the folders of squares this session replaced, when no scene names them any more."""
    used = {os.path.normcase(folder(s)) for s in bpy.data.scenes if folder(s)}
    for f in list(_BEFORE):
        if os.path.dirname(f) == os.path.dirname(bpy.path.abspath(bpy.data.filepath)) and os.path.normcase(f) not in used and \
                f.startswith(os.path.splitext(bpy.path.abspath(bpy.data.filepath))[0] + place_store.FOLDER_END):
            try:
                place_store.remove(f)
            except OSError:
                continue
        _BEFORE.discard(f)


@persistent
def _on_save_post(*_args):
    """Saved for the first time or under another name: the folder goes along. (A copy saved aside – a backup, a job for the
    render queue – leaves the project's own name as it is: nothing happens then.)"""
    before = bpy.data.filepath
    _LOOKED.clear()
    try:
        for scene in bpy.data.scenes:
            _follow(scene)
        if before and _args and isinstance(_args[0], str) and os.path.normcase(os.path.abspath(_args[0])) == \
                os.path.normcase(os.path.abspath(before)):
            _tidy()                                 # (a copy saved aside does not hold the project's new state)
    except Exception:  # noqa: BLE001 - never stop a save
        traceback.print_exc()


@persistent
def _on_load_post(*_args):
    if busy():
        _JOB[0]._drop("Another project was opened: the fetch was stopped")
    for d in (_AT, _LOOKED, _BEFORE, _BAD):
        d.clear()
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
    if busy():
        _JOB[0]._drop("Fresing Render was switched off")
    if not bpy.app.background and bpy.app.timers.is_registered(tick):
        bpy.app.timers.unregister(tick)
    for lst, fn in ((bpy.app.handlers.save_post, _on_save_post), (bpy.app.handlers.load_post, _on_load_post)):
        if fn in lst:
            lst.remove(fn)


# Interactive map. These two permissions never follow from getting the terrain, even under "on".
def map_access():
    pol = policy()
    keys = tuple(k for k in place_store.VIEW if not pol.servers or pol.own(k))
    off = _off(pol) or ("Map pictures are off in this set-up." if "tiles" not in keys else "")
    yes = agreed()
    return pol, keys, off, any((k, pol.base(k)) not in yes for k in keys)


def map_folder():
    return os.path.join(os.path.dirname(_yes_path()), "place_map")


def map_search(job, text):
    url = job.policy.base("search") + "?" + urllib.parse.urlencode({"q": text, "limit": 8})
    status, _, data = _request(job, "search", url, most=256000, total=10)
    if status != 200:
        raise Refused("Search is unavailable. Move the map or paste a link.")
    found = []
    for item in json.loads(data)["features"][:8]:
        p = item["properties"]
        lon, lat = map(float, item["geometry"]["coordinates"])
        if abs(lat) <= 85 and abs(lon) <= 180:
            kind = p.get("osm_value") or p.get("type") or "place"
            name = p.get("name") or p.get("street") or p.get("postcode") or kind
            country = p.get("country") or p.get("countrycode") or "country unknown"
            label = " · ".join(dict.fromkeys(str(v)[:70] for v in (name, p.get("city"), country, kind) if v))
            found.append((label, lat, lon))
    return found


MAP_LIMIT = 200_000_000


def _keep_tile(path, meta, data):
    """One bounded record per address. Oldest first, even across a server change."""
    record = json.dumps(meta).encode() + b"\n" + data
    path.parent.mkdir(parents=True, exist_ok=True)
    total = len(record)
    files = []
    for other in path.parent.glob("*.tile"):
        if other != path:
            st = other.stat()
            files.append((st.st_mtime, other, st.st_size))
            total += st.st_size
    if total > MAP_LIMIT:
        for _, other, size in sorted(files):
            other.unlink()
            total -= size
            if total <= MAP_LIMIT:
                break
    if total <= MAP_LIMIT:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            f.write(record)
        os.replace(f.name, path)


def _pixels(data):
    import numpy as np
    if data[16:24] != b"\0\0\1\0" * 2:
        raise ValueError("Wrong map picture size")
    rgb = geotiff._png(data, indexed=True)
    out = np.full((256, 256, 4), 255, np.uint8)
    out[:, :, :rgb.shape[2]] = rgb[::-1]
    return out


def map_tile(job, folder, key):
    """XYZ. Fetch in the worker, decode there too. No Blender image or packed data."""
    from pathlib import Path
    z, x, y = key
    url = job.policy.base("tiles") + f"{z}/{x}/{y}.png"
    path = Path(folder, hashlib.sha256(url.encode()).hexdigest() + ".tile")
    meta, old = {}, None
    try:
        with path.open("rb") as f:
            cached = json.loads(f.readline(8192))
            old = f.read(1 << 20)
        pixels = _pixels(old)
        if float(cached["until"]) > time.time():
            return pixels
        meta = cached
    except (OSError, ValueError, KeyError, TypeError):
        pass
    headers = {h: meta[k] for h, k in (("If-None-Match", "etag"), ("If-Modified-Since", "last-modified")) if meta.get(k)}
    code, hd, data = _request(job, "tiles", url, headers=headers, total=10)
    if code == 304 and headers:
        data = old
        hd = {**meta, **hd}
    elif code != 200:
        raise Refused("A map picture is missing.")
    pixels = _pixels(data)
    control = hd.get("cache-control", "").lower()
    age = re.search(r"max-age=(\d+)", control)
    until = time.time() + (int(age[1]) if age else 7 * 86400)
    if not age and hd.get("expires"):
        try:
            until = email.utils.parsedate_to_datetime(hd["expires"]).timestamp()
        except (ValueError, TypeError, OverflowError):
            pass
    try:
        if "no-store" in control:
            path.unlink(missing_ok=True)
        else:
            keep = {k: hd[k] for k in ("etag", "last-modified", "cache-control") if k in hd}
            _keep_tile(path, dict(keep, until=0 if "no-cache" in control else until), data)
    except OSError:
        pass
    return pixels


class MapReader:
    """One outstanding request. The main thread chooses the next visible picture after each result."""

    def __init__(self, scene, pol, keys):
        current, allowed, off, ask = map_access()
        if ask or off or current != pol or keys != allowed:
            raise Refused(off or "Please check the map servers again.")
        self.keys = keys
        self.job = Job(scene, None, (), "", pol, "", False, True)
        self.folder = map_folder()
        self.thread = None

    def start(self, key):
        search = isinstance(key, str)
        if ("search" if search else "tiles") not in self.keys or self.thread or not self.job.running:
            return False

        def read():
            try:
                result = map_search(self.job, key) if search else map_tile(self.job, self.folder, key)
            except Exception:  # malformed reply, refused connection, timeout or cancellation
                result = None
            self.answer = key, result

        self.job.asked.clear()
        self.thread = threading.Thread(target=read, daemon=True, name="Fresing map")
        self.thread.start()
        return True

    def poll(self):
        if self.thread and not self.thread.is_alive():
            self.thread = None
            return self.answer
        return None
