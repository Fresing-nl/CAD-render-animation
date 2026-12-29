"""Task 0973: an update that is stopped (power cut, Task Manager) never costs the good version.

The helper runs as a program of its own (a fork) that ends for good – ``os._exit``, nothing cleaned up – at step 1, 2, 3 …
of its work, also half-way through a copy, a deletion and the installer. After each stop comes the next start: another
update (with an installer that works or one that fails), the app itself, or Install.bat. Always one whole version stands."""

import builtins
import json
import os
import pathlib
import shutil
import sys
import time
import zipfile

import pytest

sys.path.insert(0, os.path.dirname(__file__))
from fresing_render import update_helper as H  # noqa: E402
from fresing_render import update_window as W  # noqa: E402
from test_update_end_0944 import NEW_LAYOUT, OLD_LAYOUT, _content, env  # noqa: E402,F401
from test_updates import helper_env  # noqa: E402,F401

pytestmark = pytest.mark.skipif(not hasattr(os, "fork"), reason="os.fork")
STOPPED = 77


def _some(folder):
    files = sorted(p for p in pathlib.Path(folder).rglob("*") if p.is_file())
    return files[:(len(files) + 1) // 2]


class _Stops:
    """Ends the program at the counted step ``at``: before a call, or half-way through a copy or a deletion."""

    def __init__(self, at: int):
        self.n, self.at, self.what = 0, at, ""

    def step(self, what: str):
        self.n += 1
        if self.n == self.at:
            os.write(self.pipe, what.encode())
            os._exit(STOPPED)

    def install(self, pipe: int):
        self.pipe = pipe
        for mod, names in ((H.os, ("replace", "remove", "makedirs", "fsync")), (H.shutil, ("copytree", "rmtree", "copy2")),
                           (H.subprocess, ("Popen",))):
            for name in names:
                setattr(mod, name, self.wrap(getattr(mod, name), name))
        builtins.open = self.wrap(open, "open")

    def wrap(self, real, name):
        def call(*a, **kw):
            f = sys._getframe(1)
            if f.f_code.co_filename != H.__file__ or f.f_code.co_name in ("_log", "one") or name == "open" and (
                    len(a) < 2 or "r" in a[1]):
                return real(*a, **kw)
            where = f"{name} in {f.f_code.co_name}, line {f.f_lineno}"
            self.step(where)
            if name in ("copytree", "rmtree") and os.path.isdir(a[0]):
                self.n += 1
                if self.n == self.at:
                    for p in _some(a[0]):
                        if name == "rmtree":
                            p.unlink()
                        else:
                            to = pathlib.Path(a[1]) / p.relative_to(a[0])
                            to.parent.mkdir(parents=True, exist_ok=True)
                            to.write_bytes(p.read_bytes())
                    os.write(self.pipe, ("half of " + where).encode())
                    os._exit(STOPPED)
            return real(*a, **kw)
        return call


def _programs(plan, scene: str, started: list, stops=None):
    """Stands in for ``subprocess.Popen``: Blender's installer (it deletes the old extension, then puts the new one in its
    place, then switches it on: the new version copies its layout), or the app started again."""
    ext = pathlib.Path(plan["ext_dir"])
    step = stops.step if stops else lambda what: None

    class App:
        pid = 0

        def __init__(self, cmd, **kw):
            if "install-file" not in cmd:
                started.append(cmd)
                return
            if ext.is_dir():
                for p in _some(ext):
                    p.unlink()
                step("the installer: old version half deleted")
                shutil.rmtree(ext)
            step("the installer: old version deleted")
            if scene == "swap fails":
                return
            with zipfile.ZipFile(plan["zip"]) as zf:
                names = zf.namelist()
                zf.extractall(ext, names[:1])
                step("the installer: new version half there")
                zf.extractall(ext)
            step("the installer: new version there")
            for name, data in NEW_LAYOUT.items():
                (pathlib.Path(plan["template_dir"]) / name).write_bytes(data)
            step("the installer: new version switched on")

        def wait(self, timeout=None):
            return 1 if scene == "swap fails" else 0
    return App


class Bench:
    """One PC: the folders of ``env``, set back before each try."""

    def __init__(self, plan, tmp):
        self.plan, self.tmp = plan, tmp
        self.ext, self.tdir, self.cfg = pathlib.Path(plan["ext_dir"]), pathlib.Path(plan["template_dir"]), tmp / "cfg"
        self.old, self.zip = _content(self.ext), pathlib.Path(plan["zip"]).read_bytes()
        with zipfile.ZipFile(plan["zip"]) as zf:
            self.new = {n: zf.read(n) for n in zf.namelist()}
        shutil.copytree(self.ext, tmp / "keep")

    def fresh(self):
        for d in (self.ext.parent, self.tdir, self.cfg):
            shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(self.tmp / "keep", self.ext)
        self.tdir.mkdir()
        for name, data in OLD_LAYOUT.items():
            (self.tdir / name).write_bytes(data)
        self.download()

    def download(self):
        pathlib.Path(self.plan["zip"]).write_bytes(self.zip)
        os.makedirs(self.cfg, exist_ok=True)

    def file(self, scene: str, was: str) -> list:
        plan = dict(self.plan, old_version=was)
        if scene == "wrong version":
            plan["expected_version"] = "0.2.16"
        W.write(plan["progress_file"], stage="closing", to=plan["expected_version"], **{"from": was})
        (self.tmp / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        return [str(self.tmp / "plan.json")]

    def stopped(self, at: int, scene: str, argv) -> str:
        """Run the helper and end it at step ``at``. What it was doing; '' = it came to its end before that."""
        r, w = os.pipe()
        pid = os.fork()
        if not pid:
            try:
                stops = _Stops(at)
                H.subprocess.Popen = _programs(self.plan, scene, [], stops)
                stops.install(w)
                H.main(argv)
            finally:
                os._exit(0)
        os.close(w)
        with os.fdopen(r, "rb") as fh:
            what = fh.read().decode()
        assert os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == (STOPPED if what else 0)
        return what

    def run(self, monkeypatch, scene: str, argv) -> tuple[int, list]:
        started = []
        with monkeypatch.context() as m:
            m.setattr(H.subprocess, "Popen", _programs(self.plan, scene, started))
            return H.main(argv), started

    def whole(self) -> str:
        got = _content(self.ext)
        return "old" if got == self.old else "new" if got == self.new else ""

    def nothing_left(self, step):
        """No note, no copy, nothing beside the extension."""
        left = [p.name for p in (self.cfg / "backup").iterdir()] if (self.cfg / "backup").is_dir() else []
        assert not left and [p.name for p in self.ext.parent.iterdir()] == ["fresing_render"], f"{step}: {left}"
        assert not (self.cfg / H.BUSY_FILE).exists(), step


@pytest.fixture()
def bench(env, tmp_path, monkeypatch):  # noqa: F811
    plan, _marker, _old = env
    monkeypatch.setattr(H, "_start_beat", lambda plan: None)
    monkeypatch.setattr(H.time, "sleep", lambda s: None)
    return Bench(plan, tmp_path)


def _next(b: Bench, monkeypatch, how: str, step: str) -> None:
    """The next start after a stop, and what must hold after it."""
    here, mended = H.installed_version(str(b.ext)), False
    if how in ("update", "update that fails"):
        b.download()
        _code, started = b.run(monkeypatch, "good" if how == "update" else "swap fails", b.file("good", here or "0.2.14"))
        assert len(started) == 1, step
        st = json.loads(pathlib.Path(b.plan["status_file"]).read_text(encoding="utf-8"))
        view = W.view(W.read(b.plan["progress_file"]), time.time(), time.time())
        now = H.installed_version(str(b.ext))
        assert st["installed"] == now and st.get("whole") is not False, f"{step}: {st}"
        assert st["ok"] == (how == "update") and (st["ok"] or f"{now} still works" in view["sub"]), f"{step}: {st} {view}"
        assert b.whole() == "new" if how == "update" else b.whole(), step
    elif how == "Install.bat":
        code, started = b.run(monkeypatch, "good", ["--here", str(b.cfg), str(b.ext), str(b.tdir)])
        assert code == 0 and not started, step
    else:                                                  # the app or, when its extension does not start, its template
        note = H.note_path(str(b.cfg))
        data = H.read_note(note)
        if data and H.standing(data, str(b.ext), data["backup"]) == "mixed":
            running, mended = here, True
            calls = []
            with monkeypatch.context() as m:
                m.setattr(H, "_popen", lambda plan, cmd: calls.append(cmd) or "")
                assert H.start_mend(str(b.cfg), 0, running, "C:/p.blend"), step
                assert not H.start_mend(str(b.cfg), 0, running, "C:/p.blend"), step            # once in ten minutes
            assert calls[0][-2].endswith("update_helper.py") and os.path.isfile(calls[0][-1])
            _code, started = b.run(monkeypatch, "good", [calls[0][-1]])
            assert len(started) == 1 and started[0][-1] == "C:/p.blend", step
            st = json.loads(pathlib.Path(b.plan["status_file"]).read_text(encoding="utf-8"))
            assert not st["ok"] and st.get("whole") is not False and "stopped before it was done" in st["message"], step
            assert b.whole() == "old", step
        elif data:
            H.forget(str(b.cfg), data)
        assert b.whole(), step
    assert b.whole(), step
    if b.whole() == "old" and (how != "app" or mended):    # (a version that starts copies its own layout)
        assert _content(b.tdir) == OLD_LAYOUT, step
    assert H.read_note(H.note_path(str(b.cfg))) is None, step


NEXT = ("update", "update that fails", "app", "Install.bat")


@pytest.mark.parametrize("scene", ["good", "wrong version", "swap fails"])
@pytest.mark.parametrize("how", NEXT)
def test_stopped_at_every_step_then_the_next_start(bench, monkeypatch, scene, how):
    k, steps = 0, []
    while True:
        k += 1
        bench.fresh()
        what = bench.stopped(k, scene, bench.file(scene, "0.2.14"))
        if not what:
            break
        steps.append(what)
        _next(bench, monkeypatch, how, f"{scene}, stopped at step {k} ({what}), then {how}")
    assert len(steps) > 30, steps
    assert any("half deleted" in s for s in steps) and any("half of copytree" in s for s in steps), steps


@pytest.mark.parametrize("state", ["old version half deleted", "old version deleted", "new version half there",
                                   "new version there"])
def test_the_mending_is_stopped_at_every_step_too(bench, monkeypatch, state):
    """Two stops in a row: the second while the first is being mended (by the next update, or for Install.bat)."""
    k, what = 0, "-"
    while state not in what:
        k += 1
        bench.fresh()
        what = bench.stopped(k, "good", bench.file("good", "0.2.14"))
    for how in ("update that fails", "Install.bat"):
        j, steps = 0, []
        while True:
            j += 1
            bench.fresh()
            bench.stopped(k, "good", bench.file("good", "0.2.14"))
            bench.download()
            argv = (["--here", str(bench.cfg), str(bench.ext), str(bench.tdir)] if how == "Install.bat"
                    else bench.file("good", "0.2.14"))
            what = bench.stopped(j, "swap fails", argv)
            if not what:
                break
            steps.append(what)
            _next(bench, monkeypatch, "update that fails", f"{state}, then {how} stopped at step {j} ({what})")
            assert bench.whole() == "old" or state == "new version there", what
        assert len(steps) > 5, steps


# ---------------------------------------------------------------------------------------- the note, whole = the content

def test_the_note_is_there_before_the_installer_starts(bench, monkeypatch):
    bench.fresh()
    seen = []

    def install(plan):
        seen.append(H.read_note(H.note_path(str(bench.cfg))))
        return True, ""
    monkeypatch.setattr(H, "run_install", install)
    H.main(bench.file("good", "0.2.14"))
    note = seen[0]
    assert note["old_version"] == "0.2.14" and note["new_version"] == note["to"] == "0.2.15"
    assert note["old"] == H.listing(str(bench.tmp / "keep")) and set(note["new"]) == set(bench.new)


def _same_size_and_time(path: pathlib.Path):
    st, data = path.stat(), path.read_bytes()
    path.write_bytes(bytes(b ^ 1 for b in data))
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))


def test_whole_is_the_content_not_size_and_time(bench, monkeypatch):
    """The review's case: a damaged file of the same size and time was "the same", and the good copy was deleted."""
    bench.fresh()
    a, b = bench.tmp / "keep", bench.ext
    shutil.rmtree(b)
    shutil.copytree(a, b)
    assert H.same_files(str(a), str(b))
    _same_size_and_time(b / "old_only.py")
    assert not H.same_files(str(a), str(b)) and not H.holds(str(b), H.listing(str(a)))
    # the installer damages one file and says it failed: the copy goes back

    def install(plan):
        _same_size_and_time(b / "wheels" / "old.whl")
        return False, "it stopped"
    bench.fresh()
    monkeypatch.setattr(H, "run_install", install)
    assert H.main(bench.file("good", "0.2.14")) == 1
    assert bench.whole() == "old"
    bench.nothing_left("damaged")


def test_a_new_version_with_a_damaged_file_is_not_the_new_version(bench, monkeypatch):
    bench.fresh()

    def install(plan):
        shutil.rmtree(bench.ext)
        with zipfile.ZipFile(plan["zip"]) as zf:
            zf.extractall(bench.ext)
        _same_size_and_time(max((p for p in bench.ext.rglob("*") if p.is_file() and p.name != "blender_manifest.toml"),
                                key=lambda p: p.name))
        return True, ""
    monkeypatch.setattr(H, "run_install", install)
    assert H.main(bench.file("good", "0.2.14")) == 1
    st = json.loads(pathlib.Path(bench.plan["status_file"]).read_text(encoding="utf-8"))
    assert bench.whole() == "old" and "missing or damaged" in st["message"]


def _half_way(b: Bench, state="old version half deleted"):
    k, what = 0, "-"
    while state not in what:
        k += 1
        b.fresh()
        what = b.stopped(k, "good", b.file("good", "0.2.14"))


def test_a_copy_that_is_damaged_is_never_put_over_anything_nor_deleted(bench, monkeypatch):
    _half_way(bench)
    copy = bench.cfg / "backup" / "fresing_render"
    _same_size_and_time(copy / "old_only.py")
    left = _content(bench.ext)
    bench.download()
    code, started = bench.run(monkeypatch, "good", bench.file("good", "0.2.14"))
    st = json.loads(pathlib.Path(bench.plan["status_file"]).read_text(encoding="utf-8"))
    assert code == 1 and len(started) == 1 and st["whole"] is False and "run Install.bat" in st["message"]
    assert copy.is_dir() and _content(bench.ext) == left and H.read_note(H.note_path(str(bench.cfg)))
    assert "still works" not in W.view(W.read(bench.plan["progress_file"]), time.time(), time.time())["sub"]


def test_a_note_that_cannot_be_read_changes_nothing(bench, monkeypatch):
    _half_way(bench)
    left, note = _content(bench.ext), H.note_path(str(bench.cfg))
    bench.download()
    real = open

    def held(path, *a, **k):
        if str(path) == note:
            raise PermissionError(13, "used by another process", note)
        return real(path, *a, **k)
    argv = bench.file("good", "0.2.14")
    with monkeypatch.context() as m:
        m.setattr(builtins, "open", held)
        code, _started = bench.run(m, "good", argv)
        assert not H.start_mend(str(bench.cfg), 0)
    assert code == 1 and _content(bench.ext) == left and (bench.cfg / "backup" / "fresing_render").is_dir()
    assert "cannot be read" in json.loads(pathlib.Path(bench.plan["status_file"]).read_text(encoding="utf-8"))["message"]


def test_a_version_install_bat_put_there_stays_and_so_does_the_copy(bench, monkeypatch):
    _half_way(bench)
    shutil.rmtree(bench.ext)
    bench.ext.mkdir()
    (bench.ext / "blender_manifest.toml").write_text('version = "0.2.20"\n', encoding="utf-8")
    mine = _content(bench.ext)
    bench.download()
    code, _started = bench.run(monkeypatch, "swap fails", bench.file("good", "0.2.20"))
    assert code == 1 and _content(bench.ext) == mine
    assert _content(bench.cfg / "backup" / H.KEPT_DIR) == bench.old        # until an update is done
    bench.download()
    assert bench.run(monkeypatch, "good", bench.file("good", "0.2.20"))[0] == 0
    bench.nothing_left("after the update")


def test_a_new_version_that_does_not_start_gives_way(bench, monkeypatch):
    """Stopped after the swap, and the new version does not start: the template mends with "" as the running version."""
    _half_way(bench, "new version there")
    assert bench.whole() == "new"
    calls = []
    monkeypatch.setattr(H, "_popen", lambda plan, cmd: calls.append(cmd) or "")
    assert H.start_mend(str(bench.cfg), 0, "", "")
    assert not json.loads(pathlib.Path(calls[0][-1]).read_text(encoding="utf-8"))["restart"][-1].endswith(".blend")
    bench.run(monkeypatch, "good", [calls[0][-1]])
    assert bench.whole() == "old"


def test_install_bat_waits_for_an_update_that_is_being_installed(bench, monkeypatch):
    _half_way(bench)
    monkeypatch.setattr(H, "mark_busy", lambda plan, busy: False)
    assert H.main(["--here", str(bench.cfg), str(bench.ext), str(bench.tdir)]) == 3
    script = pathlib.Path(__file__).parent.parent / "installer" / "Install-FresingRender.ps1"
    text = script.read_bytes().decode("ascii")
    assert text.count("$StopHelper --here $UpdateDir") == 1 and "$mended -eq 3" in text
    assert text.index("--here $UpdateDir") < text.index("\r\nPut-OwnBack\r\n") < text.index('"install-file"')


def test_a_put_back_over_a_file_somebody_holds(bench, monkeypatch):
    """Windows: the installer deleted what it could; the one file a program holds can be neither deleted, moved nor
    written. It is the old version's own file, so the old version is whole again all the same."""
    bench.fresh()
    held = bench.ext / "wheels" / "old.whl"
    real = {n: getattr(H.os, n) for n in ("replace", "remove", "unlink", "rmdir")}
    copy2 = shutil.copy2

    def refuse(name):
        def call(path, *a, **k):
            inside = str(held).startswith(str(path)) if isinstance(path, (str, os.PathLike)) else path == held.name
            if inside and held.exists():
                raise PermissionError(13, "used by another process", str(path))
            return real[name](path, *a, **k)
        return call

    def install(plan):
        for p in bench.ext.rglob("*"):
            if p.is_file() and p != held:
                p.unlink()
        for name in real:
            monkeypatch.setattr(H.os, name, refuse(name))
        monkeypatch.setattr(H.shutil, "copy2", lambda a, b, **k: refuse("remove")(b) if str(b) == str(held) else copy2(a, b, **k))
        return False, "held"
    monkeypatch.setattr(H, "run_install", install)
    assert H.main(bench.file("good", "0.2.14")) == 1
    monkeypatch.undo()
    st = json.loads(pathlib.Path(bench.plan["status_file"]).read_text(encoding="utf-8"))
    assert bench.whole() == "old" and st.get("whole") is not False and "put back" in st["message"], st
