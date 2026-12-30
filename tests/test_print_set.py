"""A 3D print never spoils the last good one (task 0935; core/print_set.py, print_model.write): whenever the work stops, the
folder holds the whole old set or the whole new one."""

from __future__ import annotations

import builtins
import errno
import glob
import json
import os
import random
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

from print_jobs import ROOT
from test_print_pieces import RED, box, job

from fresing_render.core import print_files as pf
from fresing_render.core import print_model as pm
from fresing_render.core import print_set as S


@pytest.fixture(scope="module")
def made():
    """The same block at two scales, 1 : 100 with a second piece the other has not."""
    bodies = [("BLOCK", box((0, 0, 0), (10, 5, 2)), RED, 0)]
    a, m = job(bodies + [("POST", box((20, 0, 0), (22, 2, 8)), (0.1, 0.1, 0.8), 0)], ratio=100.0)
    b, n = job(bodies, ratio=200.0)
    return {100: pm.work(a, m), 200: pm.work(b, n)}


def whole(folder) -> float:
    """The scale of the set in ``folder``: every file it lists is there with the sizes the list says, and none beside them."""
    got = json.load(open(os.path.join(folder, S.LIST), encoding="utf-8"))
    k = 100.0 / got["ratio"]
    sizes = {"BLOCK": (100 * k, 50 * k, 20 * k), "POST": (20 * k, 20 * k, 80 * k)}

    def right(name, V):
        want = next(v for n, v in sizes.items() if n in name.upper() or n == "BLOCK")
        return np.allclose(sorted(np.ptp(V, axis=0)), sorted(want), atol=0.05)
    names = {p["name"]: p for p in got["pieces"]}
    assert len(names) == (2 if got["ratio"] == 100 else 1)
    vols = []
    for p in got["pieces"]:
        V, T = pf.read_stl(os.path.join(folder, p["file"]))
        assert np.allclose(np.ptp(V, axis=0), p["size"], atol=0.06), p
        vols.append(pf.volume(V, T))
    want = [100 * 50 * 20 * k ** 3] + ([20 * 20 * 80 * k ** 3] if got["ratio"] == 100 else [])
    assert sorted(vols) == pytest.approx(sorted(want), rel=0.01)
    plates = [f for f in got["files"] if f.endswith(".3mf")]
    vols3 = [pf.volume(V, T) for f in plates for _n, V, T, _c in pf.read_3mf(os.path.join(folder, f))]
    assert sorted(vols3) == pytest.approx(sorted(want), rel=0.01)
    there = {os.path.relpath(f, folder).replace(os.sep, "/") for f in glob.glob(os.path.join(folder, "**"), recursive=True)
             if os.path.isfile(f)}
    assert set(got["files"]) | {S.LIST} == there
    return got["ratio"]


def test_stopped_while_the_sheet_is_drawn_the_old_set_is_whole(made, tmp_path):
    """The review's own steps: 1 : 100, then 1 : 200 into the same folder, stopped at 97 %."""
    out = str(tmp_path / "Model é for 3D printing")
    pm.write(made[100], out)

    def stop(share, text=""):
        if share >= 0.97:
            raise InterruptedError
    with pytest.raises(InterruptedError):
        pm.write(made[200], out, stop)
    assert whole(out) == 100 and os.listdir(tmp_path) == [os.path.basename(out)]
    got = pm.write(made[200], out)
    assert whole(out) == 200 and os.listdir(tmp_path) == [os.path.basename(out)]
    assert got["folder"] == out and "in place of the last one" in got["where"]


def test_a_full_disk_leaves_the_old_set(made, tmp_path, monkeypatch):
    out = str(tmp_path / "Model")
    pm.write(made[100], out)
    from fresing_render.core import print_sheet

    def full(path, *_a):
        open(path, "wb").write(b"%PDF half")
        raise OSError(errno.ENOSPC, "No space left on device")
    monkeypatch.setattr(print_sheet, "write", full)
    with pytest.raises(OSError):
        pm.write(made[200], out)
    assert whole(out) == 100 and os.listdir(tmp_path) == ["Model"]


class PowerCut(BaseException):
    pass


OPS = ("rename", "remove", "rmdir")


@pytest.mark.parametrize("after", (False, True))
def test_a_power_cut_at_every_single_step_of_the_change(made, tmp_path, monkeypatch, after):
    """Cut before, or right after, every rename and delete of ``put``. What a next Make finds is one whole set, and the
    user's own files."""
    real = {n: getattr(os, n) for n in OPS}
    seen = set()
    for at in range(100):
        out = str(tmp_path / str(at) / "Model")
        pm.write(made[100], out)
        os.makedirs(os.path.join(out, "mine"))
        open(os.path.join(out, "mine", "slicer.3mf"), "w").write("my own")
        new = S.fresh(out)
        pm.write_set(made[200], new)
        n = [0]

        def cut(name):
            def f(*a, **k):
                n[0] += 1
                if n[0] == at + 1:
                    if after:
                        real[name](*a, **k)
                    raise PowerCut
                return real[name](*a, **k)
            return f
        with monkeypatch.context() as m:
            for name in OPS:
                m.setattr(os, name, cut(name))
            try:
                S.put(new, out)
                done = True
            except PowerCut:
                done = False
        if os.path.isdir(out):                                  # what lies there now, before anything is mended
            seen.add(json.load(open(os.path.join(out, S.LIST)))["ratio"])
        S.recover(out)
        extra = os.path.join(out, "mine", "slicer.3mf")
        assert open(extra).read() == "my own", at
        os.remove(extra)
        os.rmdir(os.path.dirname(extra))
        seen.add(whole(out))
        assert not S._asides(out)
        if done:
            break
    assert done and at > 5 and seen == {100, 200}


def test_a_folder_that_is_open_stays_and_the_new_set_goes_beside_it(made, tmp_path, monkeypatch):
    """Windows refuses to move a folder with a file open in the slicer."""
    out = str(tmp_path / "Model")
    pm.write(made[100], out)
    real = os.rename

    def held(a, b):
        if a == out:
            raise PermissionError(errno.EACCES, "open")
        real(a, b)
    monkeypatch.setattr("fresing_render.core.picture_file.PAUSE", 0.0)
    monkeypatch.setattr(os, "rename", held)
    got = pm.write(made[200], out)
    assert whole(out) == 100 and whole(got["folder"]) == 200 and got["folder"] == out + " (2)"
    assert "stays as it was" in got["where"] and "“Model (2)”" in got["where"]
    assert sorted(os.listdir(tmp_path)) == ["Model", "Model (2)"]


@pytest.mark.parametrize("back", (True, False))
def test_a_new_set_that_cannot_be_moved_takes_nothing_away(made, tmp_path, monkeypatch, back):
    """The old one is aside and a virus scan holds the new one; ``back`` False: the old one is refused its place too."""
    out = str(tmp_path / "Model")
    pm.write(made[100], out)
    real = os.rename

    def held(a, b):
        if os.path.basename(a).startswith("~print-") or not back and b == out:
            raise PermissionError(errno.EACCES, "held")
        real(a, b)
    monkeypatch.setattr("fresing_render.core.picture_file.PAUSE", 0.0)
    monkeypatch.setattr(os, "rename", held)
    got = pm.write(made[200], out)
    monkeypatch.setattr(os, "rename", real)
    assert whole(got["folder"]) == 200 and "stays as it was" in got["where"]
    S.recover(out)
    assert whole(out) == 100
    S.fresh(out)
    assert whole(got["folder"]) == 200                           # a whole set is never cleared away


def test_a_set_that_failed_its_check_replaces_nothing(made, tmp_path):
    out = str(tmp_path / "Model")
    pm.write(made[100], out)
    new = S.fresh(out)
    pm.write_set(made[200], new)
    to, words = S.put(new, out, sound=False)
    assert whole(out) == 100 and whole(to) == 200 and "did not pass the check" in words


def test_what_the_user_put_there_moves_over(made, tmp_path):
    out = str(tmp_path / "Model")
    pm.write(made[200], out)
    post = next(p["file"] for p in pm.write(made[100], str(tmp_path / "x"))["pieces"]
                if not os.path.exists(os.path.join(out, p["file"])))
    open(os.path.join(out, "notes.txt"), "w").write("a")
    open(os.path.join(out, post), "w").write("his own file with a name the new set needs")
    pm.write(made[100], out)
    assert open(os.path.join(out, "notes.txt")).read() == "a"
    kept = os.path.join(out, post[:-4] + " (yours).stl")
    assert open(kept).read().startswith("his own")
    os.remove(kept)
    os.remove(os.path.join(out, "notes.txt"))
    assert whole(out) == 100


def test_two_projects_with_one_name_each_keep_their_set(made, tmp_path):
    out = str(tmp_path / "Model")

    def make(ratio, mark):
        assert S.plan_words(out, ratio, [mark])
        new = S.fresh(out)
        pm.write_set({**made[ratio], "project": mark}, new)
        return S.put(new, out, [mark])[0]
    assert make(100, "one") == out
    assert S.plan_words(out, 200.0, ["two"]) == ("Model (2)", "“Model” holds something else and stays")
    assert make(200, "two") == out + " (2)" and whole(out) == 100
    assert make(100, "two") == out + " (2)" and make(200, "one") == out          # each finds its own again
    assert whole(out) == 200 and whole(out + " (2)") == 100


def test_another_scale_is_said_before_it_starts(made, tmp_path):
    out = str(tmp_path / "Model")
    assert S.plan_words(out, 100.0) == ("Model", "A new folder: nothing is replaced")
    pm.write(made[100], out)
    assert S.plan_words(out, 200.0)[1].startswith("Another scale: replaces the 1 : 100 of ")
    assert S.plan_words(out, 100.0)[1].startswith("Replaces the one of ")


def test_a_folder_of_somebody_else_is_left_alone(made, tmp_path):
    out = str(tmp_path / "Model")
    os.makedirs(out)
    open(os.path.join(out, "holiday.jpg"), "w").write("x")
    got = pm.write(made[100], out)
    assert got["folder"] == out + " (2)" and whole(got["folder"]) == 100 and os.listdir(out) == ["holiday.jpg"]


@pytest.mark.skipif(os.name == "nt", reason="kills with a signal")
def test_the_program_killed_at_any_moment(made, tmp_path):
    """The real thing: a program that writes one set over the other again and again, killed twelve times (four at once)."""
    code = ("import sys; sys.path[:0] = [%r, %r]\n"
            "from test_print_pieces import RED, box, job\n"
            "from fresing_render.core import print_model as pm\n"
            "B = [('BLOCK', box((0, 0, 0), (10, 5, 2)), RED, 0)]\n"
            "P = [('POST', box((20, 0, 0), (22, 2, 8)), (0.1, 0.1, 0.8), 0)]\n"
            "a, b = pm.work(*job(B + P, ratio=100.0)), pm.work(*job(B, ratio=200.0))\n"
            "print('go', flush=True)\n"
            "while True:\n    pm.write(a, sys.argv[1]); pm.write(b, sys.argv[1])\n") % (ROOT, os.path.join(ROOT, "tests"))

    def rounds(k):
        rng, out = np.random.default_rng(935 + k), str(tmp_path / str(k) / "Model")
        pm.write(made[100], out)
        for _i in range(3):
            p = subprocess.Popen([sys.executable, "-c", code, out], stdout=subprocess.PIPE, text=True)
            try:
                assert p.stdout.readline().strip() == "go"
                time.sleep(float(rng.uniform(0.02, 0.5)))
            finally:
                p.send_signal(signal.SIGKILL)
                p.wait()
                p.stdout.close()
            S.recover(out)
            assert whole(out) in (100, 200)
        return True
    with ThreadPoolExecutor(4) as pool:
        assert all(pool.map(rounds, range(4)))


# ---- task 0965: only what the app wrote goes ------------------------------------------------------------------------

def test_a_list_of_somebody_else_is_no_set_of_ours(made, tmp_path):
    """0959a finding 1: a folder with a print.json that names the user's own files."""
    out = str(tmp_path / "Model")
    os.makedirs(out)
    open(os.path.join(out, "slicer.3mf"), "w").write("mine")
    json.dump({"files": ["slicer.3mf"], "ratio": 100}, open(os.path.join(out, S.LIST), "w"))
    got = pm.write(made[100], out)
    assert got["folder"] == out + " (2)" and whole(got["folder"]) == 100
    assert open(os.path.join(out, "slicer.3mf")).read() == "mine" and len(os.listdir(out)) == 2


def test_the_users_files_stay_whatever_they_are_called(made, tmp_path):
    """A half-made file of his, one saved over a plate of ours, an empty folder, a folder with the name of a new file."""
    out = str(tmp_path / "Model")
    pm.write(made[200], out)
    got = S.read(out)
    plate = next(f for f in got["files"] if "plate" in f)
    for n in ("mine.3mf", "mine.3mf.part", plate + ".part", plate, os.path.join("STL", "own.stl")):
        open(os.path.join(out, n), "w").write("mine " + n)
    os.makedirs(os.path.join(out, "empty"))
    pm.write(made[100], out)
    for n in ("mine.3mf", "mine.3mf.part", plate + ".part", os.path.join("STL", "own.stl")):
        assert open(os.path.join(out, n)).read() == "mine " + n
    assert open(os.path.join(out, plate[:-4] + " (yours).3mf")).read() == "mine " + plate
    assert os.path.isdir(os.path.join(out, "empty")) and os.listdir(tmp_path) == ["Model"]
    assert S.read(out)["ratio"] == 100 and S._whole(out)


@pytest.mark.parametrize("kind", (".stl", ".3mf", ".pdf", S.LIST))
def test_a_disk_that_is_full_at_the_last_flush_leaves_the_old_set(made, tmp_path, monkeypatch, kind):
    """0959a finding 2: the disk says it only at the flush of one file."""
    out = str(tmp_path / "Model")
    pm.write(made[100], out)
    real, was = os.fsync, builtins.open
    names = {}

    def opened(path, *a, **k):
        fh = was(path, *a, **k)
        names[fh.fileno()] = str(path)
        return fh

    def flush(err):
        def f(fd):
            if names.get(fd, "").endswith(kind):
                raise OSError(err, "x")
            real(fd)
        return f
    with monkeypatch.context() as m:
        m.setattr(S, "open", opened, raising=False)
        m.setattr(os, "fsync", flush(errno.ENOSPC))
        with pytest.raises(OSError):
            pm.write(made[200], out)
        assert whole(out) == 100 and os.listdir(tmp_path) == ["Model"]
        m.setattr(os, "fsync", flush(errno.EINVAL))              # a share that knows no flush is no fault
        pm.write(made[200], out)
    assert whole(out) == 200 and os.listdir(tmp_path) == ["Model"]


def test_the_rest_of_an_older_set_never_takes_the_place_of_the_last_one(made, tmp_path):
    """Two old folders aside: a rest that was held, and the last whole set, cut off between the renames."""
    out = str(tmp_path / "Model")
    pm.write(made[200], out)
    rest = S._aside(out)
    os.rename(out, rest)
    os.remove(os.path.join(rest, S.read(rest)["files"][0]))
    new = S.fresh(str(tmp_path / "other"))
    pm.write_set(made[100], new)
    os.rename(new, rest + " (2)")
    S.fresh(out)
    assert whole(out) == 100 and not S._asides(out)


def test_an_old_set_of_another_project_is_not_cleared_away(made, tmp_path):
    out = str(tmp_path / "Model")
    for ratio, who, to in ((100, "one", S._aside(out)), (200, "two", out)):
        new = S.fresh(str(tmp_path / "x"))
        pm.write_set({**made[ratio], "project": who}, new)
        os.rename(new, to)
    S.recover(out, ["two"])
    assert whole(out) == 200 and whole(out + " (2)") == 100


def test_a_set_left_half_done_takes_nothing_of_the_user_with_it(made, tmp_path):
    out = str(tmp_path / "Model")
    new = S.fresh(out)
    for n in ("a.3mf", "STL/b.stl"):
        S.add(new, n, lambda p: open(p, "w").write("app's"))
    open(os.path.join(new, S._own_name(new) + "0.3mf"), "w").write("half")
    open(os.path.join(new, "his.3mf"), "w").write("mine")
    older = time.time() - 2 * S.STALE
    for p in (new, os.path.join(new, "STL")):
        os.utime(p, (older, older))
    S.fresh(out)
    assert os.listdir(new) == ["his.3mf"]


def _random_folder(seed: int, root: str) -> set:
    """One project's folder through some Makes, each with a stop, a full disk or a held file at a random step, and the user at
    work between them. After every step: each file of the user's is somewhere, and so is one whole set."""
    rng = random.Random(seed)
    out = os.path.join(root, "Model")
    os.makedirs(root)
    mine: set = set()
    sets: list = []                                             # what each finished set holds: {name: bytes}
    seen = set()

    def files():
        for d, _dirs, names in os.walk(root):
            for n in names:
                with real["open"](os.path.join(d, n), "rb") as fh:
                    yield os.path.join(d, n), fh.read()

    def write(path, data):
        with real["open"](path, "wb") as fh:
            fh.write(data)

    def save(path, data=None):
        data = data or b"user %d %d" % (seed, len(mine))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        write(path, data)
        mine.add(data)
        for lib, had in libs.items():                           # (saved through his link)
            if os.path.samefile(os.path.dirname(path), lib):
                had[os.path.basename(path)] = data

    def look():
        there = dict(files())
        for lib, had in libs.items():
            assert {n: real["open"](os.path.join(lib, n), "rb").read() for n in os.listdir(lib)} == had, (seed, "behind a link")
        assert mine <= set(there.values()) | {b for had in libs.values() for b in had.values()}, (seed, "a file of the user's is gone")
        if sets:
            tops = {os.path.join(root, n) for n in os.listdir(root)}
            assert any(all(there.get(os.path.join(t, n)) == b for n, b in s.items()) for t in tops for s in sets), (seed, "no whole set")

    def user():
        for _i in range(rng.randint(0, 3)):
            tops = [os.path.join(root, n) for n in os.listdir(root) if os.path.isdir(os.path.join(root, n))] or [out]
            top = rng.choice(tops)
            n = rng.choice(["slicer.3mf", "slicer.3mf.part", "plate 1.3mf", "STL/a.stl", "STL/his.stl", "sub/x/notes.txt", "b.pdf",
                            "plate 1 (yours).3mf"])
            path = os.path.join(top, *n.split("/"))
            if os.path.exists(path):
                with real["open"](path, "rb") as fh:
                    old = fh.read()
                if old in mine:
                    continue                                    # (he would lose it himself)
                for s in sets:
                    if s.get(n) == old:                         # saved over one of ours: that set goes without it
                        del s[n]
            save(path, old[:-1] + b"%c" % (65 + len(mine)) if os.path.exists(path) and rng.random() < 0.5 else None)     # (as many bytes)
        tops = [os.path.join(root, n) for n in os.listdir(root)]
        stl = os.path.join(rng.choice(tops), "STL") if tops else ""
        if os.path.isdir(stl) and not os.path.islink(stl) and rng.random() < 0.15 and os.name != "nt":
            lib = os.path.join(root, "..", f"lib {seed} {len(libs)}")     # he moves the pieces elsewhere and leaves a link to them
            real["rename"](stl, lib)
            os.symlink(os.path.abspath(lib), stl, target_is_directory=True)
            libs[lib] = {n: real["open"](os.path.join(lib, n), "rb").read() for n in os.listdir(lib)}
            for s in sets:
                s.clear()                                       # (no set is whole now but for the link)
            sets[:] = []

    libs: dict = {}
    real = {"open": builtins.open, **{n: getattr(os, n) for n in (*OPS, "fsync")}}
    if rng.random() < 0.3:                                      # a folder of his was there first, with a list of his own
        save(os.path.join(out, "slicer.3mf"))
        data = json.dumps({"files": ["slicer.3mf"], "seed": seed}).encode()
        with real["open"](os.path.join(out, S.LIST), "wb") as fh:
            fh.write(data)
        mine.add(data)
    for turn in range(rng.randint(3, 5)):
        user()
        fault = None if turn == 0 else rng.choice(["stop", "stop after", "full", "held", None])
        at, n = rng.randint(1, 30), [0]

        def step(name):
            def f(*a, **k):
                n[0] += 1
                if n[0] == at and fault:
                    seen.add(fault)
                    if fault == "stop":
                        raise PowerCut
                    if fault == "stop after":
                        real[name](*a, **k)
                        raise PowerCut
                    if fault == "held" and name != "fsync":
                        raise OSError(errno.EIO, "refused")
                    if fault == "full" and name == "fsync":
                        raise OSError(errno.ENOSPC, "full")
                return real[name](*a, **k)
            return f
        want = {f: b"app %d %d %s" % (seed, turn, f.encode()) for f in rng.sample(
            ["STL/a.stl", "STL/b.stl", "STL/c.stl", "plate 1.3mf", "plate 2.3mf", "b.pdf"], rng.randint(2, 6))}
        with pytest.MonkeyPatch.context() as m:
            for name in (*OPS, "fsync"):
                m.setattr(os, name, step(name))
            new = None
            try:
                new = S.fresh(out)
                for f, b in want.items():
                    S.add(new, f, lambda p, b=b: write(p, b))
                    if fault == "stop" and rng.random() < 0.05:
                        raise PowerCut
                S.seal(new, {"files": list(want), "ratio": 1.0 + turn})
                sets.append(dict(want))
                S.put(new, out)
            except PowerCut:
                pass
            except OSError:
                if new:
                    S.drop(new)
                sets[:] = [s for s in sets if s != want]
        look()
    user()
    last = {f: b"last %d" % seed for f in ("STL/a.stl", "plate 1.3mf")}      # and one Make that nothing stops
    new = S.fresh(out)
    for f, b in last.items():
        S.add(new, f, lambda p, b=b: write(p, b))
    S.seal(new, {"files": list(last), "ratio": 9.0})
    sets.append(last)
    to = S.put(new, out)[0]
    look()
    assert S._whole(to)["ratio"] == 9.0 and not to.startswith("~"), seed
    app = {b for p, b in files() if p.startswith(to + os.sep) and b not in mine and os.path.basename(p) != S.LIST}
    assert app == {b"last %d" % seed}, (seed, "a file of an older set is among the new ones")
    assert not [n for n in os.listdir(root) if n.startswith("~old-")], seed
    return seen


def test_two_hundred_random_folders_lose_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr("fresing_render.core.picture_file.PAUSE", 0.0)
    seen = set()
    for seed in range(200):
        seen |= _random_folder(seed, str(tmp_path / str(seed)))
    assert seen == {"stop", "stop after", "full", "held"}


# ---- task 0990a: never through a link, never a file saved over, never a damaged set over a good one ------------------

def _put_file(folder, rel, data):
    path = os.path.join(folder, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data)


@pytest.mark.skipif(os.name == "nt", reason="links need a right of their own on Windows")
def test_a_linked_folder_of_the_set_keeps_its_files(made, tmp_path):
    """Finding 4: "STL" of the set is a link to a folder elsewhere that holds the same pieces."""
    out, lib = str(tmp_path / "Model"), str(tmp_path / "library")
    pm.write(made[100], out)
    os.rename(os.path.join(out, "STL"), lib)
    os.symlink(lib, os.path.join(out, "STL"), target_is_directory=True)
    was = {n: open(os.path.join(lib, n), "rb").read() for n in os.listdir(lib)}
    pm.write(made[200], out)
    pm.write(made[100], out)
    assert {n: open(os.path.join(lib, n), "rb").read() for n in os.listdir(lib)} == was and was


@pytest.mark.skipif(os.name == "nt", reason="links need a right of their own on Windows")
@pytest.mark.parametrize("full", (True, False))
def test_a_set_folder_that_is_a_link_is_somebody_elses(made, tmp_path, full):
    out, lib = str(tmp_path / "out" / "Model"), str(tmp_path / "library")
    os.makedirs(os.path.dirname(out))
    if full:
        pm.write(made[100], lib)
    else:
        os.makedirs(lib)
    os.symlink(lib, out, target_is_directory=True)
    was = sorted(os.listdir(lib))
    got = pm.write(made[200], out)
    assert got["folder"] == out + " (2)" and os.path.islink(out) and sorted(os.listdir(lib)) == was


def _older(new):
    t = time.time() - 2 * S.STALE
    for p in (new, os.path.join(new, "STL")):
        os.utime(p, (t, t))


def test_a_stopped_set_keeps_what_was_saved_over_its_files(made, tmp_path):
    """Finding 5: the program stopped after the files were written; the user worked on in one of them."""
    out = str(tmp_path / "Model")
    new = S.fresh(out)
    pm.write_set(made[100], new)
    names = [f for f in S.read(new)["files"]]
    os.remove(os.path.join(new, S.LIST))
    new2 = S.fresh(out)
    for f in names:
        S.add(new2, f, lambda p, f=f: open(p, "wb").write(b"app " + f.encode()))
    his = next(f for f in names if "plate" in f)
    _put_file(new2, his, b"APP " + his.encode())                      # as many bytes
    _older(new2)
    S.fresh(out)
    assert os.listdir(new2) == [his] and open(os.path.join(new2, his), "rb").read().startswith(b"APP")


def test_a_stopped_set_with_a_journal_of_names_only_stays(tmp_path):
    """The journal of a version before 0990a cannot say what the app wrote."""
    out = str(tmp_path / "Model")
    new = S.fresh(out)
    _put_file(new, S.MAKING, b"STL/a.stl\nplate 1.3mf\n")
    _put_file(new, "STL/a.stl", b"a")
    _put_file(new, "plate 1.3mf", b"his")
    _older(new)
    S.fresh(out)
    assert open(os.path.join(new, "plate 1.3mf"), "rb").read() == b"his"


def _seal(out, files, ratio=1.0, project=""):
    new = S.fresh(out)
    for f, b in files.items():
        S.add(new, f, lambda p, b=b: open(p, "wb").write(b))
    S.seal(new, {"files": list(files), "ratio": ratio, "project": project})
    return new


def test_a_file_damaged_before_the_change_replaces_nothing(tmp_path):
    """Finding 8: as many bytes, another content."""
    out = str(tmp_path / "Model")
    S.put(_seal(out, {"STL/a.stl": b"good"}), out)
    new = _seal(out, {"STL/a.stl": b"next"}, 2.0)
    _put_file(new, "STL/a.stl", b"n#xt")
    with pytest.raises(ValueError):
        S.put(new, out)
    assert open(os.path.join(out, "STL", "a.stl"), "rb").read() == b"good" and S.read(out)["ratio"] == 1.0


def test_a_power_cut_and_a_damaged_new_set_brings_the_last_one_back(tmp_path):
    out = str(tmp_path / "Model")
    S.put(_seal(out, {"STL/a.stl": b"good"}), out)
    os.rename(out, S._aside(out))
    os.rename(_seal(str(tmp_path / "x"), {"STL/a.stl": b"next"}, 2.0), out)
    _put_file(out, "STL/a.stl", b"n#xt")
    S.mend(out)
    have = [open(p, "rb").read() for p in glob.glob(os.path.join(str(tmp_path), "**", "a.stl"), recursive=True)]
    assert b"good" in have and not S._asides(out)


def test_a_damaged_set_that_stays_is_named(tmp_path):
    out = str(tmp_path / "Model")
    new = _seal(out, {"STL/a.stl": b"next"}, 2.0)
    _put_file(new, "STL/a.stl", b"n#xt")
    assert os.path.basename(new) in S.drop(new)
    assert open(os.path.join(new, "STL", "a.stl"), "rb").read() == b"n#xt"


def test_what_stays_beside_the_set_is_named(tmp_path, monkeypatch):
    """(the independent helper, 29 Dec) A file that cannot be moved now, a set a stopped app left, a file that got another name."""
    out = str(tmp_path / "Model")
    to, _w = S.put(_seal(out, {"STL/a.stl": b"one", "STL/b.stl": b"two"}, 1.0), out)
    _put_file(to, "STL/a.stl", b"my edit")
    _put_file(to, "notes.txt", b"mine")
    left = _seal(out, {"STL/c.stl": b"never put"}, 3.0)
    old = time.time() - 3 * S.STALE
    for p in (left, os.path.join(left, "STL")):
        os.utime(p, (old, old))
    real = os.rename

    def rename(a, b):
        if os.path.basename(a) == "notes.txt":
            raise PermissionError(13, "held")
        return real(a, b)
    monkeypatch.setattr(os, "rename", rename)
    to, words = S.put(_seal(out, {"STL/a.stl": b"new"}, 2.0), out)
    assert "“a (yours).stl”" in words and os.path.basename(left) in words
    away = S._asides(out)
    assert len(away) == 1 and os.path.basename(away[0]) in words
    monkeypatch.undo()
    to, words = S.put(_seal(out, {"STL/a.stl": b"newer"}, 2.0), out)
    assert open(os.path.join(to, "notes.txt"), "rb").read() == b"mine" and "~old-" not in words


def test_direct_writer_uses_its_project(made, tmp_path):
    out = str(tmp_path / "Model")
    pm.write({**made[100], "project": "one"}, out)
    other = pm.write({**made[200], "project": "two"}, out)["folder"]
    assert other == out + " (2)"
    assert S.target(out)[0] == out + " (3)"     # no mark is no permission to replace a marked set
    assert whole(out) == 100 and whole(other) == 200
    assert pm.write({**made[100], "project": "two"}, out)["folder"] == other


@pytest.mark.parametrize("scale", [100, 200])
def test_pack_recovery_keeps_each_print_whole(made, tmp_path, scale):
    from fresing_render.core import assets_install as ai
    old, cur = tmp_path / ai.OLD, tmp_path / ai.ap.FOLDER
    for root, who, ratio in [(old, "one", 100), (cur, "two", scale)]:
        pm.write({**made[ratio], "project": who}, str(root / "Jobs" / "Model"))
    (old / "Jobs/Model/STL/own.txt").write_text("keep")
    (cur / "Jobs/Model (own)").mkdir()
    assert ai.swap(str(tmp_path), "0.2.725")["state"] == "none"
    assert not old.exists()
    saved = cur / "Jobs/Model (own 2)"
    assert S.read(saved) and S.read(saved)["project"] == "one"
    assert (saved / "STL/own.txt").read_text() == "keep"
    assert S._whole(saved) and S._whole(cur / "Jobs/Model")
    pm.write({**made[300 - scale], "project": "two"}, str(cur / "Jobs/Model"))
    assert S._whole(saved) and S.read(saved)["ratio"] == 100


def test_wall_and_bolt_limits_are_reported_separately():
    j, meshes = job([("Block", box((0, 0, 0), (1, 1, 1)), RED, 0),
                     ("Pad", box((0, 0, 0), (.05, .05, .05)), RED, 0),
                     ("Bolt", box((0, 0, 0), (.005, .005, .5)), RED, 0)], small=.1, wall=.8)
    j["parts"][-1]["bolt"] = True
    notes = {n: t for k, n, t in pm.work(j, meshes)["notes"] if k == "small"}
    assert "0.8 mm" in notes["Pad"] and "wall" in notes["Pad"]
    assert "0.1 mm" in notes["Bolt"]


def test_pack_retries_a_print_without_publishing_a_partial_list(tmp_path, monkeypatch):
    from fresing_render.core import assets_install as ai
    old, cur = tmp_path / ai.OLD, tmp_path / ai.ap.FOLDER
    src = str(old / "Model")
    S.put(_seal(src, {"STL/a.stl": b"one", "z.pdf": b"sheet"}, project="one"), src, ["one"])
    cur.mkdir()
    copy = ai._copy_whole

    def held(path, dest):
        if path.endswith("z.pdf"):
            raise PermissionError
        return copy(path, dest)

    with monkeypatch.context() as m:
        m.setattr(ai, "_copy_whole", held)
        ai.swap(str(tmp_path), "0.2.725")
    assert S._whole(src) and not (cur / "Model" / S.LIST).exists()
    ai.swap(str(tmp_path), "0.2.725")
    assert not old.exists() and S._whole(cur / "Model (own)")
