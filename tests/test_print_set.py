"""A 3D print never spoils the last good one (task 0935; core/print_set.py, print_model.write): whenever the work stops, the
folder holds the whole old set or the whole new one."""

from __future__ import annotations

import errno
import glob
import json
import os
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
