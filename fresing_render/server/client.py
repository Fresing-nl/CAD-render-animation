"""The PC's one connection to the render server (task 0878a) – the only file of the app that reaches it. No Blender.

It connects to a private address only (this PC, the own network, Tailscale): a name is looked up first and only a private
answer is used, so the key and the project never go to a public one. A server that is off or a line that is gone is waited
for; "no" from the server is not asked again (``Refused``)."""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import socket
import time
import urllib.parse

if __package__:
    from . import parts as P
else:
    import parts as P

PORT = 8789
WAIT = 60.0                              # s without a byte: the line is gone
DAMAGED = 3                              # so often a file may arrive damaged
CANNOT = 20                          # times a server may answer "a fault of my own" to one question (~3 min)
BAD_KEY = "The key of the render server is not a whole one: copy it once more, as one line"


class Refused(RuntimeError):
    """The server answered and said no, or it may not be asked: trying again does not help."""


class Damaged(Refused):
    """One file does not arrive whole: the others can."""


class Gone(Refused):
    """The server does not have this run (any more)."""


class Away(Refused):
    """Stopped while the server did not answer."""


def split_address(text: str) -> tuple[str, int]:
    """("192.168.1.20", 8789) from what the user typed: with or without http:// and a port. ``Refused`` in words."""
    text = str(text or "").strip().rstrip("/")
    if text.lower().startswith("http://"):
        text = text[7:]
    m = re.fullmatch(r"\[([0-9a-fA-F:.%\w]+)\](?::(\d{1,5}))?|([^\s/:@?#\[\]]+)(?::(\d{1,5}))?", text)
    if m is None and text.count(":") > 1 and P.private(text):
        return text, PORT
    if m is None:
        raise Refused("The server's address is not one: it looks like 192.168.1.20 or a name, with :8789 behind it if "
                      "needed")
    port = int(m[2] or m[4] or PORT)
    if not 0 < port < 65536:
        raise Refused("The server's address has a port that does not exist")
    return m[1] or m[3], port


class _Line(http.client.HTTPConnection):
    def connect(self):
        rows = socket.getaddrinfo(self.host, self.port, type=socket.SOCK_STREAM)
        ours = [r for r in rows if P.private(r[4][0])]
        if not ours:
            raise Refused("The server's address is a public one: projects only go to an address in your own network (or "
                          "Tailscale)")
        last = None
        for family, kind, proto, _name, where in ours:
            sock = socket.socket(family, kind, proto)
            sock.settimeout(self.timeout)
            try:
                sock.connect(where)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                self.sock = sock
                return
            except OSError as exc:
                sock.close()
                last = exc
        raise last


class Server:
    def __init__(self, conf: dict, away=lambda words: None, give_up=lambda: False):
        self.host, self.port = split_address(conf.get("address"))
        if not P.is_key(conf.get("key")):
            raise Refused(BAD_KEY)
        self.key, self.away, self.give_up = str(conf.get("key") or ""), away, give_up
        self.con = None
        self.sent = 0

    def close(self) -> None:
        if self.con is not None:
            self.con.close()
        self.con = None

    def _once(self, method: str, path: str, body: bytes, wait: float):
        if self.con is None:
            self.con = _Line(self.host, self.port, timeout=wait)
        elif self.con.sock is not None:
            self.con.sock.settimeout(wait)
        self.con.timeout = wait
        self.con.request(method, path, body, {"Authorization": "Bearer " + self.key})
        return self.con.getresponse()

    @staticmethod
    def _no(r) -> Exception:
        data = r.read(100_000)
        try:
            d = json.loads(data)
            words, missing = str(d.get("error", ""))[:300], bool(d.get("missing"))
        except (ValueError, AttributeError):
            words, missing = "", False
        words = "".join(c if c.isprintable() else " " for c in words) or f"answer {r.status}"
        if r.status == 500:
            exc = OSError(words)
            exc.code = 500
            return exc
        exc = (Gone if r.status in (404, 410) else Refused)(f"The server refused: {words}")
        exc.code, exc.missing = r.status, missing
        return exc

    def _try(self, do):
        """``do()`` until the server answers it. A server that says again and again that it cannot is one that does not."""
        since, wait, cannot = 0.0, 0.5, 0
        while True:
            try:
                out = do()
                if since:
                    self.away("")
                return out
            except Refused:
                self.close()
                raise
            except (OSError, http.client.HTTPException) as exc:
                self.close()
                if getattr(exc, "here", False):           # this PC's disk, not the line
                    raise
                cannot += getattr(exc, "code", 0) == 500
                if cannot >= CANNOT:
                    raise Refused(f"The server has a fault of its own: {exc}") from None
                since = since or time.time()
                self.away(f"The server does not answer since {time.strftime('%H:%M', time.localtime(since))} – trying "
                          "again; what is here stays")
                until = time.time() + wait
                while time.time() < until:
                    if self.give_up():
                        raise Away("Stopped while the server did not answer") from None
                    time.sleep(0.1)
                wait = min(10.0, wait * 1.5)

    def ask(self, method: str, path: str, data=None, raw: bytes | None = None, wait: float = WAIT):
        """The answer (read from JSON) to a question; ``raw``: a body that is not JSON."""
        body = raw if raw is not None else b"" if data is None else json.dumps(data).encode()

        def do():
            r = self._once(method, path, body, wait)
            if r.status != 200:
                raise self._no(r)
            text = r.read()
            self.sent += len(body)
            try:
                return json.loads(text)
            except ValueError:
                raise Refused("What answers at the server's address is not a Fresing Render server") from None
        return self._try(do)

    def send_part(self, sha: str, data: bytes) -> None:
        body = P.pack(data)
        for i in range(DAMAGED):
            try:
                self.ask("PUT", "/part/" + sha, raw=body)
                return
            except Refused as exc:
                if getattr(exc, "code", 0) != 422 or i == DAMAGED - 1:
                    raise

    def fetch(self, path: str, to: str, size: int, sha: str) -> None:
        """A file of the server into ``to`` (a working name): goes on where a broken line stopped, compared with its
        sha256 at the end. An OSError of this PC's own disk has ``here``."""
        for i in range(DAMAGED):
            have = [0]

            def do(have=have):
                r = self._once("GET", f"{urllib.parse.quote(path)}?from={have[0]}", b"", WAIT)
                if r.status != 200:
                    raise self._no(r)
                # A complete answer shorter than the listing means the file changed. Retrying
                # at its new end would receive zero bytes forever. Count it as a damaged copy.
                if r.length is not None and r.length < size - have[0]:
                    r.close()
                    self.close()
                    return False
                while data := r.read(1 << 20):
                    if have[0] + len(data) > size:
                        raise Damaged("The server sent more than it said")
                    try:
                        with open(to, "ab" if have[0] else "wb") as fh:
                            fh.write(data)
                    except OSError as exc:
                        exc.here = True
                        raise
                    have[0] += len(data)
                if have[0] < size:
                    raise OSError("the line broke off")
                if not size:
                    open(to, "wb").close()
                return True
            if not self._try(do):
                continue
            h = hashlib.sha256()
            with open(to, "rb") as fh:
                while data := fh.read(1 << 20):
                    h.update(data)
            if h.hexdigest() == sha:
                return
            os.remove(to)
        raise Damaged(f"{os.path.basename(path)} arrived damaged {DAMAGED} times")
