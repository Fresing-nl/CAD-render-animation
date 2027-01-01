"""Task 0937: two long names never become one on the server, and a run whose sender was ended at once is stopped there at the
next contact (``test_render_server_app.py`` presses the button itself)."""

import hashlib
import os
import random
import re

import pytest

import render_farm as RF
from test_render_server import farm, state  # noqa: F401 – the fixtures

from fresing_render.core import file_marks
from fresing_render.server import parts as P
from fresing_render.server import sender as S

SPLIT_FROM = "test_render_server"


def number(name):
    """The number Blender reads in the name of a picture of a row: the last one."""
    return re.findall(r"\d+", os.path.splitext(name)[0])[-1]


def test_two_long_names_of_a_row_stay_two():
    a, b = "é" * 98 + "0001.png", "é" * 98 + "0002.png"               # (0933d 7: both became the same)
    x, y = P.safe_name(a), P.safe_name(b)
    assert x != y and number(x) == "0001" and number(y) == "0002"
    assert x.replace("0001", "") == y.replace("0002", "")               # one row: only the number differs
    assert P.is_safe(x) and P.is_safe(y) and len(x.encode()) <= 200
    assert P.safe_name("é" * 100 + "a.png") != P.safe_name("é" * 100 + "b.png")
    assert P.safe_name("short é.png") == "short é.png"


def test_long_names_at_random():
    rnd = random.Random(937)
    for _ in range(400):
        stem = "".join(rnd.choice("aé漢_ .-12~") for _ in range(rnd.randint(60, 240)))
        names = {f"{stem}{n}{tail}" for n in ("0001", "0002", "0011", "_01", "x", "y") for tail in (".png", "b.png", ".exr", "")}
        got = {n: P.safe_name(n) for n in names if P.safe_name(n)}
        if len(stem.encode()) > 200:
            assert len(set(got.values())) == len(got), stem
        for n in got.values():
            assert P.is_safe(n) and P.is_safe(n, 255) and len(n.encode()) <= 201, n


@pytest.mark.parametrize("name, tiles", [
    ("é" * 98 + ".<UDIM>.png", ["1001", "1002", "1011"]), ("é" * 98 + "<UDIM>_4k.png", ["1001", "1002"]),
    ("w" * 210 + "<UVTILE>.png", ["u1_v1", "u2_v1", "u10_v2"]), ("wood_<UDIM>_4k.png", ["1001", "1002"])])
def test_tiles_with_long_names(name, tiles):
    t = next(t for t in P.TILES if t in name)
    files = ["/some/where/" + name.replace(t, x) for x in tiles]
    said, names = P.safe_row("/some/where/" + name, files)
    assert t in said and [said.replace(t, x) for x in tiles] == names and len(set(names)) == len(tiles)
    assert all(P.is_safe(n) for n in names)


def test_a_file_that_belongs_to_another_keeps_its_name():
    name = "é" * 98 + "0001.frliquid"
    said, names = P.safe_row("/a/" + name, ["/a/" + name, "/a/" + name + ".beds.npz"])
    assert names == [said, said + ".beds.npz"] and all(P.is_safe(n, 255) for n in names)


def test_test_the_connection_tells_the_server_too(farm, state, tmp_path, capsys):  # noqa: F811
    q = RF.make_queue(tmp_path)
    p = RF.send(state, q)
    RF.until(lambda: len(RF.frames(tmp_path)) >= 3)
    p.kill()
    p.wait()
    assert S.leave(q, state)
    note = S.read_json(os.path.join(q, S.RUN), {})
    assert S.read_json(S.left_file(state), []) == [{"id": note["id"], "destination": note["destination"]}]
    run = farm.runs()[0]
    assert not os.path.exists(os.path.join(run, "stop_now"))
    assert S.hello(state) == 0 and "cards" in capsys.readouterr().out
    assert farm.runs() == [] or os.path.exists(os.path.join(run, "stop_now"))
    assert S.read_json(S.left_file(state), None) == []
    assert not S.leave(str(tmp_path / "nothing there"), state)


def test_marks_of_files(tmp_path):
    a, b, store = tmp_path / "a é.png", tmp_path / "b.png", str(tmp_path / "marks.json")
    a.write_bytes(b"one")
    b.write_bytes(b"two" * 9_000_000)
    for f in (a, b):
        os.utime(f, (1e9, 1e9))
    paths = [str(a), str(b), str(tmp_path / "gone.png")]
    first = file_marks.of_files(paths, store)
    assert first[paths[0]] == hashlib.sha256(b"one").hexdigest() and first[paths[2]] == "-" and first[paths[1]] != "-"
    read, real = [], file_marks._read
    file_marks._read = lambda p: read.append(p) or real(p)
    try:
        assert file_marks.of_files(paths, store) == first and read == []             # nothing is read twice
        a.write_bytes(b"ONE")                                                        # as large as before
        assert file_marks.of_files(paths, store)[paths[0]] != first[paths[0]] and read == paths[:1]
        a.write_bytes(b"TWO")                                                        # … again, a moment later
        assert file_marks.of_files(paths, store)[paths[0]] == hashlib.sha256(b"TWO").hexdigest()
        (tmp_path / "marks.json").write_text("{broken")
        assert file_marks.of_files(paths, store)[paths[1]] == first[paths[1]]
    finally:
        file_marks._read = real
    assert file_marks.of_files(paths, str(tmp_path / "no folder" / "x.json"))[paths[1]] == first[paths[1]]


@pytest.mark.parametrize("switch", ["server", "user"])
def test_stop_waits_for_its_server_and_user(farm, state, tmp_path, switch):
    """0966: both connections share the PC's settings file. Only the original one may take the stop."""
    other = RF.Farm(tmp_path / "other") if switch == "server" else farm
    try:
        q = RF.make_queue(tmp_path)
        p = RF.send(state, q)
        try:
            RF.until(lambda: len(RF.frames(tmp_path)) >= 2)
        finally:
            p.kill()
            p.wait()
        run = farm.runs()[0]
        if switch == "server":
            assert S.leave(q, state)
            other.state_file(tmp_path)
        else:
            other.state_file(tmp_path, "bert")  # changed even before the second press of Stop now
            assert S.leave(q, state)
        waiting = S.read_json(S.left_file(state), [])
        assert waiting and S.hello(state) == 0
        assert S.read_json(S.left_file(state), []) == waiting
        assert not os.path.exists(os.path.join(run, "stop_now"))
        farm.state_file(tmp_path)
        assert S.hello(state) == 0
        assert not os.path.isdir(run) or os.path.exists(os.path.join(run, "stop_now"))
        assert S.read_json(S.left_file(state), None) == []
    finally:
        if other is not farm:
            other.off()


def test_same_run_id_and_a_replaced_key(farm, state, tmp_path):
    """Only the account that answered may clear a missing run. A bare id from an older app stays unclaimed."""
    path = S.left_file(state)
    assert S.write_json(path, ["older"])
    rows = []
    for user in ("anna", "bert"):
        server = S.Server(S.read_json(farm.state_file(tmp_path, user), {}))
        target = S.destination(server, server.ask("GET", "/hello"))
        row = {"id": "same", "destination": target}
        rows.append(row)
        assert S.note_left(path, row) and S.note_left(path, row)
    assert S.read_json(path, []) == ["older", *rows]
    farm.state_file(tmp_path, key=farm.new_key("anna"))
    assert S.hello(state) == 0
    assert S.read_json(path, []) == ["older", rows[1]]
    farm.state_file(tmp_path, "bert")
    assert S.hello(state) == 0
    assert S.read_json(path, []) == ["older"]


def test_next_render_only_clears_its_own_stops(farm, state, tmp_path):
    """The sender can also leave a stop itself. The next render must make the same choice as Test the connection."""
    q = RF.make_queue(tmp_path)
    sender = S.Sender(q, state)
    sender.note = {"id": "missing", "destination": S.destination(sender.server, sender.server.ask("GET", "/hello"))}
    sender.leave()
    path = S.left_file(state)
    assert S.read_json(path, []) == [sender.note]
    for user, remaining in (("bert", [sender.note]), ("anna", [])):
        farm.state_file(tmp_path, user)
        other = RF.make_queue(tmp_path, user, jobs=[{"kind": "STILL"}])
        RF.send(state, other, wait=True)
        assert RF.job(other)["status"] == "DONE"
        assert S.read_json(path, None) == remaining


def test_restart_keeps_frame_folders_and_stops_the_original_server(farm, state, tmp_path, capsys):
    """0952 and 0966 share one run note. The settings can change while the sender is down."""
    old = tmp_path / "out" / "old_job1"
    old.mkdir(parents=True)
    (old / "fingerprint.txt").write_text("same")
    (old / "frame_0001.png").write_bytes(RF.png(1))
    q = RF.make_queue(tmp_path, tell={"slow": 0.3})
    other = RF.Farm(tmp_path / "other")
    try:
        first = S.Sender(q, state)
        target = S.destination(first.server, first.server.ask("GET", "/hello"))
        assert first.send(target)
        assert "folders" not in capsys.readouterr().out
        run = farm.runs()[0]
        other.state_file(tmp_path)
        restarted = S.Sender(q, state)
        assert restarted.note["folders"] == {"job1": [str(old)]}
        assert restarted.note["destination"] == target
        restarted.leave()
        assert S.hello(state) == 0
        assert S.read_json(S.left_file(state), []) == [{"id": os.path.basename(run), "destination": target}]
        assert not os.path.exists(os.path.join(run, "stop_now"))
        farm.state_file(tmp_path)
        assert S.hello(state) == 0
        assert not os.path.isdir(run) or os.path.exists(os.path.join(run, "stop_now"))
        assert S.read_json(S.left_file(state), None) == []
    finally:
        other.off()
