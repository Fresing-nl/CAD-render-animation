"""tools/web_setup.sh (Claude Code on the web set-up, task 0031) must not drift from the versions the repository pins."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SH = (ROOT / "tools" / "web_setup.sh").read_text(encoding="utf-8")


def sh_var(name):
    return re.search(rf'^{name}="([^"]+)"', SH, re.M).group(1)


def test_blender_version_matches_installer():
    ps1 = (ROOT / "installer" / "Install-FresingRender.ps1").read_text(encoding="utf-8")
    assert sh_var("BLENDER_VERSION") == re.search(r'\$BlenderVersion\s*=\s*"([^"]+)"', ps1).group(1)


def test_wheel_versions_match_workflow_and_requirements():
    wf = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    req = (ROOT / "tools" / "requirements-dev.txt").read_text(encoding="utf-8")
    assert sh_var("OCP_VERSION") == re.search(r'OCP_VERSION: "([^"]+)"', wf).group(1)
    assert sh_var("MANIFOLD_VERSION") == re.search(r'MANIFOLD_VERSION: "([^"]+)"', wf).group(1)
    assert f"cadquery-ocp=={sh_var('OCP_VERSION')}" in req
    assert f"manifold3d=={sh_var('MANIFOLD_VERSION')}" in req
    assert sh_var("PDFIUM_VERSION") == re.search(r'PDFIUM_VERSION: "([^"]+)"', wf).group(1)
    assert f"pypdfium2=={sh_var('PDFIUM_VERSION')}" in req
    build = (ROOT / "tools" / "build_release.py").read_text(encoding="utf-8")
    manifest = (ROOT / "fresing_render" / "blender_manifest.toml").read_text(encoding="utf-8")
    assert f'("pypdfium2", "{sh_var("PDFIUM_VERSION")}"' in build
    assert f"pypdfium2-{sh_var('PDFIUM_VERSION')}-py3-none-win_amd64.whl" in manifest


def test_script_uses_the_workflows_download_and_paths():
    assert "download.blender.org/release/Blender" in SH and "sha256sum -c" in SH
    assert 'VENV="$HOME/venv"' in SH and "linux-wheels" in SH
    claude = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "tools/web_setup.sh" in claude and "~/blender-5.2.3" in claude.replace(sh_var("BLENDER_VERSION"), "5.2.3")


# ---- task 0471: nothing in the script may wait for ever -------------------------------------------------------------
import http.server
import os
import subprocess
import sys
import threading
import time

import pytest

linux_bash = pytest.mark.skipif(sys.platform != "linux" or not Path("/bin/bash").exists(), reason="needs Linux with bash")



def test_every_download_pip_apt_and_part_has_limits():
    text = SH.replace("\\\n", " ")
    curls = [ln for ln in text.splitlines() if re.search(r"^\s*curl\s", ln)]
    assert curls, "the download function must call curl"
    for ln in curls:
        assert "--connect-timeout" in ln and "--speed-limit" in ln and "--speed-time" in ln, ln
        assert "--retry " in ln and "--retry-all-errors" in ln, ln
    assert not re.search(r"(?m)^(?!\s*curl\s).*\bcurl\s+-", text.replace("fetch()", "")), "curl only inside fetch"
    pips = [ln for ln in text.splitlines() if re.search(r"(pip\"?|\$pip)\s+(install|download)\b", ln)]
    assert len(pips) == 2
    for ln in pips:
        assert "--timeout" in ln and "--retries" in ln and "--progress-bar off" in ln, ln
    for ln in [l for l in text.splitlines() if "apt-get $o" in l]:
        assert "$o" in ln
    assert "Acquire::http::Timeout=" in text and "Acquire::Retries=" in text
    # every part runs under a time limit
    assert re.search(r"timeout -k \d+ \"\$FR_SETUP_PART_S\" bash -c", text)
    parts = re.findall(r"^\s*(?:\(\s*)?part \"", text, re.M)
    assert len(parts) >= 4


def test_blender_is_unpacked_aside_and_moved_into_place():
    assert re.search(r'tar -xJf "\$f" -C "\$stage"', SH) and re.search(r'mv "\$stage" "\$BLENDER_DIR"', SH)
    assert ".partial." in SH


def _server(handler_cls):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def _fetch(url, dest, stall="2"):
    env = dict(os.environ, FR_SETUP_STALL_S=stall, FR_SETUP_CONNECT_S="3", FR_SETUP_SPEED="50000")
    t = time.time()
    r = subprocess.run(["bash", "-c", f'source "{ROOT / "tools" / "web_setup.sh"}"; fetch "{url}" "{dest}"'],
                       env=env, capture_output=True, text=True, timeout=60)
    return r, time.time() - t


@linux_bash
def test_a_stalled_download_fails_within_its_limits(tmp_path):
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.send_header("Content-Length", "1000000"); self.end_headers()
            self.wfile.write(b"x" * 4000); self.wfile.flush()
            time.sleep(60)  # sends a few kB and then nothing
        def log_message(self, *a): pass
    srv = _server(H)
    try:
        r, secs = _fetch(f"http://127.0.0.1:{srv.server_port}/f", tmp_path / "f")
    finally:
        srv.shutdown()
    assert r.returncode != 0, "a stalled download must fail"
    assert secs < 30, f"took {secs:.0f} s"


@linux_bash
def test_a_download_that_stalls_once_is_retried_and_resumed(tmp_path):
    body = bytes(range(256)) * 800  # 204,800 bytes
    count = {"n": 0}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            count["n"] += 1
            start = 0
            m = re.match(r"bytes=(\d+)-", self.headers.get("Range", ""))
            if m:
                start = int(m.group(1))
            if count["n"] == 1:
                self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers()
                self.wfile.write(body[:5000]); self.wfile.flush()
                time.sleep(60)
                return
            self.send_response(206 if m else 200)
            self.send_header("Content-Length", str(len(body) - start))
            if m:
                self.send_header("Content-Range", f"bytes {start}-{len(body) - 1}/{len(body)}")
            self.end_headers()
            self.wfile.write(body[start:])
        def log_message(self, *a): pass
    srv = _server(H)
    try:
        r, secs = _fetch(f"http://127.0.0.1:{srv.server_port}/f", tmp_path / "f")
    finally:
        srv.shutdown()
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "f").read_bytes() == body
    assert count["n"] >= 2 and secs < 30


@linux_bash
@pytest.mark.parametrize("source", ["official", "clips", "broken", "missing", "old"])
def test_blender_sources(tmp_path, source):
    """Use a tiny real tarball. No network or desktop Blender."""
    import hashlib

    folder = f"blender-{sh_var('BLENDER_VERSION')}-linux-x64"
    exe = tmp_path / folder / "blender"
    exe.parent.mkdir()
    version = "4.3.2" if source == "old" else sh_var("BLENDER_VERSION")
    exe.write_text(f"#!/bin/sh\necho Blender {version} LTS\n")
    exe.chmod(0o755)
    name = folder + ".tar.xz"
    subprocess.run(["tar", "-cJf", name, folder], cwd=tmp_path, check=True)
    data = (tmp_path / name).read_bytes()
    (tmp_path / "list").write_text(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
    (tmp_path / "part-aa").write_bytes(data[:40])
    (tmp_path / "part-ab").write_bytes(data[40:] if source != "broken" else b"")
    script = r'''
        source tools/web_setup.sh
        fetch() {
            echo fetch >> "$HOME/order"
            [ "$SOURCE" = official ] || return 1
            case "$1" in
                *.sha256) cp "$HOME/list" "$2" ;;
                *) cp "$HOME/$2" "$2" ;;
            esac
        }
        git() {
            echo git >> "$HOME/order"
            [[ "$*" == *"tools/blender-$BLENDER_VERSION"* && "$SOURCE" != missing ]] || return 1
            mkdir "${!#}" && cp "$HOME"/part-* "${!#}/" && cp "$HOME/list" "${!#}/blender.sha256"
        }
        do_blender
    '''
    run = subprocess.run(["bash", "-c", script], cwd=ROOT, capture_output=True, text=True,
                         env=dict(os.environ, HOME=str(tmp_path), SOURCE=source))
    success = source in ("official", "clips")
    assert (run.returncode == 0) == success, run.stderr
    assert (tmp_path / f"blender-{sh_var('BLENDER_VERSION')}" / folder / "blender").exists() == success
    assert (tmp_path / "order").read_text().splitlines() == ["fetch", "fetch" if source == "official" else "git"]


@linux_bash
@pytest.mark.parametrize("result", ["missing", "silent", "error", "passed"])
def test_ready_requires_a_window_and_completed_app_test(tmp_path, result):
    def executable(path, commands):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("#!/bin/sh\n" + commands + "\n")
        path.chmod(0o755)

    version = sh_var("BLENDER_VERSION")
    blender = tmp_path / f"blender-{version}/blender-{version}-linux-x64/blender"
    for name in ("Xvfb", "xauth", "import", "convert", "venv/bin/python"):
        executable(tmp_path / name, "exit 0")
    executable(tmp_path / "xvfb-run", 'test "$1" = -a || exit 1; shift; exec "$@"')
    wheels = tmp_path / "linux-wheels"
    wheels.mkdir()
    for name, key in (("cadquery_ocp_novtk", "OCP"), ("cadquery_ocp_proxy", "OCP"),
                      ("manifold3d", "MANIFOLD"), ("pypdfium2", "PDFIUM")):
        (wheels / f"{name}-{sh_var(key + '_VERSION')}-test.whl").touch()
    if result != "missing":
        executable(blender, 'echo window >> "$HOME/calls"\n' +
                   ('echo "Fresing Render registration and import setting passed"\n' if result != "silent" else "") +
                   ("exit 1" if result == "error" else "exit 0"))
    run = subprocess.run([sys.executable, ROOT / "tools/ready_check.py"], capture_output=True, text=True,
                         env=dict(os.environ, HOME=str(tmp_path), PATH=str(tmp_path)), timeout=10)
    assert (run.returncode == 0) == (result == "passed"), run.stderr
    assert (run.stdout.splitlines()[-1] == "READY") == (result == "passed")
    if result == "missing":
        assert str(blender) in run.stdout.splitlines()[-1]
    else:
        assert (tmp_path / "calls").read_text() == "window\n"


@linux_bash
def test_cached_desktop_version_is_not_a_valid_install(tmp_path):
    exe = tmp_path / "blender"
    exe.write_text("#!/bin/sh\necho Blender 4.3.2\n")
    exe.chmod(0o755)
    cmd = 'source tools/web_setup.sh; blender_version_ok "$1"'
    assert subprocess.run(["bash", "-c", cmd, "bash", exe], cwd=ROOT).returncode != 0
    exe.write_text(f"#!/bin/sh\necho Blender {sh_var('BLENDER_VERSION')} LTS\n")
    assert subprocess.run(["bash", "-c", cmd, "bash", exe], cwd=ROOT).returncode == 0
