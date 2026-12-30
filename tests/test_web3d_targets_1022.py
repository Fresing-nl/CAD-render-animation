"""Task 1022: the browser's port is open before it answers there. Its pages are asked for again until its minute is over (one
question of 10 s made runs red on 13 branches in five days)."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from fresing_render.core import web3d_turn as T

SECS = 3


def browser(unanswered: int, wait: float = 1.0):
    """(port, close) of a server that keeps its first ``unanswered`` questions waiting."""
    asked = []

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            if len(asked) <= unanswered:
                time.sleep(wait)
                return
            body = json.dumps([{"type": "page", "webSocketDebuggerUrl": "ws://x"}]).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    from socketserver import ThreadingMixIn

    class S(ThreadingMixIn, HTTPServer):
        daemon_threads = True
    s = S(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, asked


def test_a_browser_that_answers_late_is_asked_again():
    s, asked = browser(2)
    got = T._targets(s.server_port, seconds=30.0, each=0.2)
    s.shutdown()
    assert got[0]["type"] == "page" and asked == ["/json/list"] * 3


def test_a_browser_that_never_answers_is_an_error_after_its_time():
    s, asked = browser(10 ** 6)
    with pytest.raises(OSError):
        T._targets(s.server_port, seconds=0.5, each=0.1)
    s.shutdown()
    assert len(asked) >= 2
