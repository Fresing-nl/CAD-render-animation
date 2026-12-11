"""Real-app test of task 0506: Online Essentials off, a library by address, read offline without Blender's dialog.

    python tools/ui_test_libraries.py --gui --blender <blender> --wheels <dir> --out <dir>

Runs the app four times in a settings folder of its own (a copy of the one ``ci_real_app.py`` installed, without
Blender's preferences or any of the app's files – a new user), with every request through a small logging proxy that
answers nothing (no internet: a firewall). A local web server serves a test library (``make_test_library.py`` +
``blender -c asset_listing generate``).

0. the installer's own preference step (its Python, taken from ``installer/Install-FresingRender.ps1``): online access
   on, Online Essentials off for a new user;
1. a start with online access on: Blender asks nothing of ``cdn.extensions.blender.org`` (no red "Online
   Essentials" line), the app records it; + Add a library… refuses an address with no library, adds the test
   library, Blender fetches its listing, the app's own reader lists its 4 assets with licence and size, one asset is
   downloaded (Blender's ``asset.assets_download``);
2. Blender's preference file deleted, a start OFFLINE: the library is back (from the app's own file), the reader lists
   it and what is on this PC, the row says "offline – N on this PC", no request at all, Online Essentials not touched
   again (the rule: once per user); Remove;
3. an offline start: the library stays removed, its download is still in Blender's cache.

Task 0507: in start 1 Keep… copies the downloaded prop into Mine and + Add my own… adds a small .exr (it shows in the
photo list, badge Mine, its picture stamped ``fr_lib``); start 2 finds both again offline and the Props folder as a
Blender local library; start 3 (after Remove) the kept copy is still there.
"""

from __future__ import annotations

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "libraries",
    "checks": 48,
    "run": "driver",
    "about": ("Real app: libraries by address (task 0506) – a new user through the installer's preference step, every "
              "request through a proxy that answers nothing: no request for Blender's Online Essentials (no red line), "
              '+ Add a library… refuses a wrong address and adds a local test library, Blender fetches its listing, the'
              " app's reader lists it with licence and size, one asset downloaded; Blender's preference file deleted, "
              'an offline start: the library is back, "offline – N on this PC", no request at all; Remove; it stays '
              'removed (ui_test_libraries.py)'),
}

import argparse
import http.server
import json
import os
import re
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
SCREEN = "-screen 0 1600x1000x24"
APP = os.path.join(HERE, "ui_test_libraries_app.py")
RESULTS: list = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), str(detail)))
    print(("[UITEST] PASS " if ok else "[UITEST] FAIL ") + name + (f" ({detail})" if detail and not ok else ""),
          flush=True)


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(folder: str) -> tuple[socketserver.TCPServer, int]:
    handler = lambda *a, **k: _Quiet(*a, directory=folder, **k)     # noqa: E731
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


class _Proxy(http.server.BaseHTTPRequestHandler):
    LOG: list = []

    def _any(self):
        self.LOG.append(self.command + " " + self.path)
        self.send_response(502)
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_CONNECT = do_GET = do_HEAD = do_POST = _any

    def log_message(self, *a):
        pass


def proxy() -> tuple[socketserver.TCPServer, int]:
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _Proxy)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def installer_prefs_script() -> str:
    """The Python the installer writes into set_prefs.py (Install-FresingRender.ps1, the here-string after
    ``$PrefsScript``)."""
    text = open(os.path.join(ROOT, "installer", "Install-FresingRender.ps1"), encoding="utf-8").read()
    m = re.search(r'\$PrefsScript = Join-Path \$InstallDir "set_prefs.py"\s*@"\r?\n(.*?)\r?\n"@', text, re.S)
    if not m:
        raise RuntimeError("the installer's preference step was not found")
    return m.group(1).replace("\r\n", "\n")


def make_library(blender: str, folder: str) -> None:
    subprocess.check_call([blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
                           os.path.join(HERE, "make_test_library.py"), "--", folder], timeout=300,
                          stdout=subprocess.DEVNULL)
    subprocess.check_call([blender, "-b", "--factory-startup", "-c", "asset_listing", "generate", folder], timeout=300,
                          stdout=subprocess.DEVNULL)
    meta_path = os.path.join(folder, "_asset-library-meta.json")
    meta = json.load(open(meta_path, encoding="utf-8"))
    meta["name"] = "Fresing test library"               # snag S8: the maker changes Blender's "Your Asset Library" once
    json.dump(meta, open(meta_path, "w", encoding="utf-8"), indent=2)


def run_app(blender, env, step, out, minutes, offline=False) -> dict:
    env = dict(env, LIBTEST_STEP=step)
    log = os.path.join(out, f"blender_{step}.log")
    cmd = ["xvfb-run", "-a", "-s", SCREEN, blender, "--app-template", "fresing_render",
           "--offline-mode" if offline else "--online-mode", "--python-exit-code", "1", "--python", APP]
    with open(log, "w", encoding="utf-8") as fh:
        try:
            code = subprocess.call(cmd, env=env, stdout=fh, stderr=subprocess.STDOUT, timeout=minutes * 60)
        except subprocess.TimeoutExpired:
            code = None
    text = open(log, encoding="utf-8", errors="replace").read()
    print(f"-- app step {step}: exit {code}", flush=True)
    for line in text.splitlines():
        if line.startswith("[UITEST] PASS ") or line.startswith("[UITEST] FAIL "):
            ok = line.startswith("[UITEST] PASS ")
            body = line[len("[UITEST] PASS "):] if ok else line[len("[UITEST] FAIL "):]
            check(f"{step}: {body}", ok)
    if "Traceback (most recent call last)" in text:
        i = text.index("Traceback (most recent call last)")
        check(f"{step}: no Python error", False, text[i:i + 1500])
    path = os.path.join(out, f"facts_{step}.json")
    facts = json.load(open(path, encoding="utf-8")) if os.path.isfile(path) else {}
    check(f"{step}: the app ran its steps to the end", facts.get("done") is True, f"exit {code}, see {log}")
    return facts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender", required=True)
    ap.add_argument("--wheels", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--gui", action="store_true")
    ap.add_argument("--timeout-min", type=float, default=10)
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    work = tempfile.mkdtemp(prefix="fr_libtest_")
    user = os.path.join(work, "user é")
    have = os.environ.get("BLENDER_USER_RESOURCES", "")
    if have and os.path.isdir(os.path.join(have, "extensions")):
        shutil.copytree(have, user, symlinks=True)
    else:
        import ci_real_app
        ci_real_app.install(a.blender, a.wheels, user, work)
    shutil.rmtree(os.path.join(user, "config"), ignore_errors=True)        # a new user: nothing of Blender or the app
    os.makedirs(os.path.join(user, "config"), exist_ok=True)
    cache = os.path.join(work, "cache")
    lib = os.path.join(work, "library")
    make_library(a.blender, lib)
    web, port = serve(lib)
    prx, pport = proxy()
    url = f"http://127.0.0.1:{port}/"
    env = dict(os.environ, BLENDER_USER_RESOURCES=user, LIBTEST_URL=url, LIBTEST_BAD=f"http://127.0.0.1:{port}/nothing/",
               LIBTEST_OUT=out, XDG_CACHE_HOME=cache, PYTHONUNBUFFERED="1",
               FRESING_NO_WELCOME="1", FRESING_NO_USAGE="1",
               HOME=os.path.join(work, "home"))      # task 0507: Mine (Documents\Fresing Render\Library) in the test
    for k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"):
        env[k] = f"http://127.0.0.1:{pport}"
    env["no_proxy"] = env["NO_PROXY"] = "127.0.0.1,localhost"
    env.pop("FRESING_LIBRARIES_FILE", None)
    try:
        prefs = os.path.join(work, "set_prefs.py")
        with open(prefs, "w", encoding="utf-8") as fh:
            fh.write(installer_prefs_script())
        code = subprocess.call([a.blender, "--background", "--python-exit-code", "1", "--python", prefs], env=env,
                               stdout=subprocess.DEVNULL, timeout=300)
        check("the installer's preference step runs", code == 0, f"exit {code}")
        upref = os.path.join(user, "config", "userpref.blend")
        check("the installer saved Blender's preferences", os.path.isfile(upref))

        _Proxy.LOG.clear()
        f1 = run_app(a.blender, env, "1", out, a.timeout_min)
        asked = [x for x in _Proxy.LOG if "cdn.extensions.blender.org" in x]
        check("start 1 (online, no internet): nothing asked of Blender's Online Essentials address "
              "(no red line)", not asked, f"{asked[:3]} (all: {_Proxy.LOG[:8]})")
        check("start 1: Online Essentials was off from the first start", f1.get("essentials_at_start") is False,
              f1.get("essentials_at_start"))

        os.remove(upref)                                   # snag S3: never rely on Blender's preference file
        _Proxy.LOG.clear()
        run_app(a.blender, env, "2", out, a.timeout_min, offline=True)
        check("start 2 (offline): no request at all", not _Proxy.LOG, _Proxy.LOG[:5])

        _Proxy.LOG.clear()
        run_app(a.blender, env, "3", out, a.timeout_min, offline=True)
    finally:
        web.shutdown()
        prx.shutdown()
    failed = [r for r in RESULTS if not r[1]]
    print(f"[UITEST] RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed", flush=True)
    for name, _ok, detail in failed:
        print(f"[UITEST] FAIL {name}: {detail[:500]}", flush=True)
    return 0 if RESULTS and not failed else 1


if __name__ == "__main__":
    sys.exit(main())
