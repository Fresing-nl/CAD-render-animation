"""Study 0673 prototype (task branch only): the report text, the scrubbing, the log, the crash file, the zip and the
short e-mail – all with the network blocked, and nothing of the made-up user left in what leaves the PC."""

from __future__ import annotations

import ast
import os
import socket
import sys
import zipfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fresing_render.core import report as R   # noqa: E402

# a made-up tester and his made-up work: none of it may leave the PC
SECRETS = ["jdevries", "WS-ENG-0412", "Pump skid rev4", "IMPELLER HOUSING 250-3", "Acme Offshore", "Klant Acme"]

LOG = r"""09:12:01 ==== Fresing Render 0.2.523 started 2026-12-14 ====
09:12:04 Fresing Render: import of C:\Users\jdevries\Documents\Klant Acme\Pump skid rev4.step started
09:14:40 Error in bpy.app.handlers.depsgraph_update_post[3]:
09:14:40 Traceback (most recent call last):
09:14:40   File "C:\Users\jdevries\AppData\Roaming\Blender Foundation\Blender\5.2\extensions\user_default\fresing_render\blender\handlers.py", line 88, in _keep_or_drop
09:14:40     tree = logic.cached_tree(scene)
09:14:40   File "\\FILESRV01\eng\scripts\my_helper.py", line 7, in fix
09:14:40     print("Pump skid rev4 by jdevries@acme-offshore.com")
09:14:40 KeyError: 'IMPELLER HOUSING 250-3'
09:15:02 Fresing Render: saved backup "Pump skid rev4 backup 2026-12-14 09-15.blend"
"""

CRASH = r"""# Blender 5.2.3, Commit date: 2026-10-22 01:35, Hash e13b728c6880
bpy.ops.ed.undo()  # Operator
# backtrace
Exception Record:

ExceptionCode         : EXCEPTION_ACCESS_VIOLATION
Exception Address     : 0x00007FF6A1B2C3D4
Exception Module      : blender.exe
Stack trace:
blender.exe         :0x00007FF6A1B2C3D4  object_foreach_id
blender.exe         :0x00007FF6A1B00000  BKE_library_foreach_ID_link

Loaded Modules :
0x00007FF6A0000000 5.2.3.0              blender.exe C:\Users\jdevries\AppData\Local\Fresing Render\blender\blender.pdb

# Python backtrace
  File "C:\Users\jdevries\AppData\Roaming\Blender Foundation\Blender\5.2\extensions\user_default\fresing_render\blender\ops_panels.py", line 412, in modal
  File "D:\Klant Acme\Pump skid rev4.blend\Text", line 3, in <module>
"""


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("the report reached for the network")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


def info(**more):
    base = {"version": "0.2.523", "blender": "5.2.3", "made": "14 Dec 2026 09:20",
            "pc": {"os": "Windows-10-10.0.26100-SP0", "cpu": "AMD Ryzen 9 5900X 12-Core Processor", "cores": 24,
                   "ram_gb": 63.9, "gpu": "NVIDIA GeForce RTX 3090", "driver": "566.36"},
            "note": "Ctrl+Z after Paint faces on Pump skid rev4 closed the app",
            "log": LOG, "crash": {"text": CRASH, "when": "09:16"},
            "backups": r"On, every 5 min; last 09:15 in C:\Users\jdevries\Documents\Klant Acme\Backups",
            "pccheck": "Fresing Render PC check 0.2.523 – Quick\nPC: AMD Ryzen 9 5900X, WS-ENG-0412\n29 OK, 1 failed\n"
                       r"render.gpu FAILED: could not read D:\Klant Acme\x.png",
            "hub": "Fresing Render Learning hub 0.2.523\nPC: AMD Ryzen 9\n 3. [PROBLEM] Boom up (crane.boom) - "
                   "the boom went through the base"}
    base.update(more)
    return base


def test_no_network_import():
    src = open(os.path.join(ROOT, "fresing_render", "core", "report.py"), encoding="utf-8").read()
    names = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    assert not names & {"socket", "urllib", "http", "requests", "ssl", "smtplib", "ftplib", "webbrowser"}


def test_the_samples_hold_the_names_before():
    assert R.leaks(LOG, SECRETS) and R.leaks(CRASH, SECRETS)


def test_report_has_every_part_and_leaks_nothing():
    text = R.report_text(info(), {}, SECRETS)
    for head in ("== What happened", "== The app and the PC", "== The last errors of the app (1)", "== The last crash",
                 "== The end of the app's log", "== Backups", "== The last PC check", "== The Learning hub",
                 "== Never in this report"):
        assert head in text, head
    assert R.leaks(text, SECRETS) == []
    assert "Windows 11 24H2" in text and "AMD Ryzen 9" in text and "17–32 cores" in text and "64 GB" in text
    assert "NVIDIA RTX 30-series, driver 566" in text
    assert 'File "fresing_render/blender/handlers.py", line 88, in _keep_or_drop' in text
    assert "tree = logic.cached_tree(scene)" in text                    # the app's own (public) source line stays
    assert "<other file>" in text and "my_helper" not in text           # a script of the user's does not
    assert "object_foreach_id" in text                                  # the crash's own frames stay
    assert 'File "fresing_render/blender/ops_panels.py", line 412, in modal' in text


def test_the_tester_note_is_kept_but_names_go():
    text = R.report_text(info(), {}, SECRETS)
    assert "Ctrl+Z after Paint faces on <name> closed the app" in text


def test_unticked_parts_are_left_out():
    ticks = {k: False for k, _w, _on in R.PARTS}
    text = R.report_text(info(), ticks, SECRETS)
    assert "== The app and the PC" not in text and "== The last crash" not in text and "Traceback" not in text
    assert "== What happened" in text and "== Never in this report" in text


def test_errors_in_the_log():
    errs = R.errors_in(LOG)
    assert len(errs) == 1 and errs[0][0] == "09:14:40"
    assert errs[0][1].splitlines()[-1].startswith("KeyError")


def test_log_tee_writes_lines_and_still_passes_on(tmp_path):
    path = str(tmp_path / R.LOG_NAME)

    class Sink:
        got = ""

        def write(self, s):
            Sink.got += s
            return len(s)

        def flush(self):
            pass
    tee = R.Log(Sink(), path, "E ")
    tee.write("Traceback (most recent call last):\n  File \"x.py\", line 1, in f\nValu")
    tee.write("eError: boom\nhalf")
    assert Sink.got.endswith("boom\nhalf")
    lines = R.read_log(path).splitlines()
    assert len(lines) == 3 and lines[2].endswith("E ValueError: boom")
    assert len(R.errors_in(R.read_log(path))) == 1


def test_log_is_cut_to_its_newer_half(tmp_path, monkeypatch):
    path = str(tmp_path / R.LOG_NAME)
    monkeypatch.setattr(R, "LOG_KEEP", 5000)
    tee = R.Log(None, path)
    for i in range(400):
        tee.write(f"line {i:04d}\n")
    data = R.read_log(path)
    assert os.path.getsize(path) <= 5000 and "line 0399" in data and "line 0000" not in data


def test_a_log_that_cannot_be_written_never_stops_the_app(tmp_path):
    tee = R.Log(None, str(tmp_path / "no" / "such" / "folder" / "log.txt"))
    assert tee.write("still fine\n") == len("still fine\n")


def test_crash_files_newer_than_the_last_clean_start(tmp_path):
    old = tmp_path / "blender.crash.txt"
    old.write_text("old")
    os.utime(old, (1000, 1000))
    new = tmp_path / "Pump skid rev4.crash.txt"
    new.write_text("new")
    (tmp_path / "notes.txt").write_text("x")
    assert R.crash_files([str(tmp_path)], since=2000) == [str(new)]
    assert len(R.crash_files([str(tmp_path), str(tmp_path / "missing")])) == 2


def test_zip_and_short_mail(tmp_path):
    text = R.report_text(info(), {}, SECRETS)
    shot = tmp_path / "shot.png"
    shot.write_bytes(b"\x89PNG fake")
    path = str(tmp_path / R.zip_name())
    size = R.bundle(path, text, {"window.png": str(shot)})
    assert size > 0 and not os.path.exists(path + ".part")
    with zipfile.ZipFile(path) as z:
        assert sorted(z.namelist()) == ["report.txt", "window.png"]
        assert R.leaks(z.read("report.txt").decode("utf-8"), SECRETS) == []
    body = R.mail_body("0.2.523", os.path.basename(path), info()["note"], SECRETS)
    assert len(body) <= R.MAIL_BODY_MAX and R.leaks(body, SECRETS) == [] and os.path.basename(path) in body
    link = R.mailto("report@example.invalid", "Fresing Render 0.2.523 report", body)
    assert link.startswith("mailto:report@example.invalid?subject=Fresing%20Render") and "+" not in link
    assert len(link) < 2000


def test_secrets_here_has_the_user_and_the_project(monkeypatch):
    monkeypatch.setenv("USERNAME", "jdevries")
    monkeypatch.setenv("COMPUTERNAME", "WS-ENG-0412")
    s = R.secrets_here(r"D:\Klant Acme\Pump skid rev4.blend".replace("\\", os.sep), ["IMPELLER HOUSING 250-3", "Cube"])
    for name in ("jdevries", "WS-ENG-0412", "Pump skid rev4", "IMPELLER HOUSING 250-3"):
        assert name in s
    assert "Cube" not in s


@pytest.mark.parametrize("seed", range(20))
def test_random_traces_leave_nothing(seed):
    import random
    rnd = random.Random(seed)
    user = rnd.choice(["jdevries", "m.bakker", "SvanDam", "anna.k"])
    part = rnd.choice(["FLANGE DN100 rev2", "Hydraulic pack HP-7", "Klemblok 44", "BASEFRAME_A"])
    proj = rnd.choice(["Customer X winch", "Line 4 retrofit", "Ponton 12"])
    drive = rnd.choice(["C:\\Users\\" + user + "\\Documents", "\\\\NAS01\\cad", "D:\\Work"])
    tb = (f"Traceback (most recent call last):\n"
          f"  File \"{drive}\\{proj}\\helper.py\", line {rnd.randint(1, 99)}, in go\n"
          f"    do('{part}')\n"
          f"  File \"C:\\Users\\{user}\\AppData\\Roaming\\Blender Foundation\\Blender\\5.2\\extensions\\user_default"
          f"\\fresing_render\\blender\\joints.py\", line 233, in create\n"
          f"    raise KeyError(name)\n"
          f"KeyError: '{part}' in \"{proj}\" for {user}@example.com\n")
    log = "09:00:00 " + "\n09:00:00 ".join(tb.splitlines()) + "\n"
    secrets = [user, part, proj]
    text = R.report_text(info(log=log, note=f"{part} broke", crash={}), {}, secrets)
    assert R.leaks(text, secrets) == [], text


LINUX_CRASH = """# Blender 5.2.3, Commit date: 2026-10-21 09:21, Hash e13b728c6880

# backtrace
/home/jdevries/blender-5.2.3/blender() [0x10e5f2d]
/lib/x86_64-linux-gnu/libc.so.6(+0xa1f93) [0x7f173a2a1f93]
/home/jdevries/blender-5.2.3/5.2/python/lib/python3.13/lib-dynload/_ctypes.cpython-313-x86_64-linux-gnu.so(ffi_call+0x178) [0x7f17148edfd5]

# Python backtrace
  File "/home/jdevries/blender-5.2.3/5.2/python/lib/python3.13/ctypes/__init__.py", line 548 in string_at
  File "/home/jdevries/Klant Acme/run.py", line 1 in <module>
"""


def test_a_real_linux_crash_file_keeps_its_frames_and_drops_the_folders():
    """The layout measured in Blender 5.2.3 on Linux (study 0673): frames without a comma before 'in'."""
    out = R.strip_crash(LINUX_CRASH, SECRETS)
    assert R.leaks(out, SECRETS) == [] and "Klant" not in out
    assert "blender() [0x10e5f2d]" in out and "_ctypes.cpython-313-x86_64-linux-gnu.so(ffi_call+0x178)" in out
    assert 'File "blender:/python/lib/python3.13/ctypes/__init__.py", line 548, in string_at' in out
    assert 'File "<other file>", line 1, in <module>' in out


def test_windows_crash_file_leaves_the_loaded_modules_out():
    out = R.strip_crash(CRASH, SECRETS)
    assert "blender.pdb" not in out and "Loaded modules: (left out" in out
    assert "EXCEPTION_ACCESS_VIOLATION" in out and "object_foreach_id" in out


def test_an_apostrophe_is_no_quote():
    assert R.scrub("the timer's error is in the app's log") == "the timer's error is in the app's log"
    assert R.scrub("KeyError: 'Pump skid rev4' missing") == "KeyError: '<text>' missing"
