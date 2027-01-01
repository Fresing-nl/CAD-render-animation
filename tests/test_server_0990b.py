"""0990b. Exercise both programs over HTTP and compare actual bytes, including after process death."""

import json
from pathlib import Path

import pytest

from render_farm import N, frames, job, make_queue, png, until
from test_render_server_0945 import SE, app, film, place, row, shown, whole  # noqa: F401

SPLIT_FROM = "test_render_server"


def started(place, q):
    s = SE.Sender(q, place.state)
    assert s.send(SE.destination(s.server, s.server.ask("GET", "/hello")))
    s.server.close()
    return Path(place.farm.runs()[0])


def finished(place, q):
    run = started(place, q)
    until(lambda: (run / "over.json").exists())
    return run


def test_lost_range_after_both_restart(place, tmp_path):
    q = make_queue(tmp_path)
    run = finished(place, q)
    place.farm.off()
    (run / "claims/frames_job1.json").unlink()
    place.farm.on()
    place.send(q, lack="0.2").wait(30)
    assert whole(tmp_path) or (run.is_dir() and job(q)["status"] == "FAILED" and "picture" in job(q)["message"]), job(q)


@pytest.mark.parametrize("directory", [True, False])
def test_unreadable_needs_a_sum(place, tmp_path, directory):
    q = make_queue(tmp_path)
    run = finished(place, q)
    place.farm.off()
    d = tmp_path / "out/film_job1"
    d.mkdir(parents=True)
    (d / "fingerprint.txt").write_text("same")
    first = d / "frame_0001.png"
    first.mkdir() if directory else first.write_bytes(png(6))
    place.faults(["read", "/out/job1/film_job1/frame_0001.png"])
    place.farm.on()
    place.send(q, lack="0.2").wait(30)
    assert run.is_dir() and job(q)["status"] == "FAILED" and "picture 1" in job(q)["message"], job(q)


def test_same_size_edit_during_delivery(place, tmp_path):
    q = make_queue(tmp_path, tell={"slow": 0.18})
    p = place.send(q, lack="0.2")
    until(lambda: len(frames(tmp_path)) >= 4)
    one = tmp_path / "out/film_job1/frame_0001.png"
    assert one.read_bytes() == png(1) and len(png(1)) == len(png(9))
    one.write_bytes(png(9))
    p.wait(30)
    assert job(q)["status"] == "DONE" and whole(tmp_path)
    assert any(p.read_bytes() == png(9) for p in (tmp_path / "out").rglob("*") if p.is_file() and p != one
               and p.name != "frame_0009.png")  # the edit is kept


def test_disk_full_then_restart_with_another_job(place, tmp_path):
    q = make_queue(tmp_path, jobs=[{}, {"id": "job2"}], tell={"job2": {"slow": 0.15}})
    place.faults(["write", "/out/film_job1/"])
    p = place.send(q)
    until(lambda: job(q)["status"] == "STOPPED")
    p.kill()
    p.wait()
    run = Path(place.farm.runs()[0])
    place.faults()
    until(lambda: (run / "over.json").exists())
    there = {f.name: f.read_bytes() for f in (run / "out/job1/film_job1").glob("*.png")}
    assert there
    place.send(q, lack="0.2").wait(30)
    assert whole(tmp_path, "job2")
    assert (run.is_dir() and "server" in job(q)["message"]) or all(
        (tmp_path / "out/film_job1" / name).read_bytes() == data for name, data in there.items()), job(q)


@pytest.mark.parametrize("linked", [False, True])
def test_receiving_leaves_unrelated_pictures(place, tmp_path, linked):
    d = tmp_path / "out/film_job1"
    d.parent.mkdir()
    if linked:
        (tmp_path / "archive").mkdir()
        d.symlink_to(tmp_path / "archive", target_is_directory=True)
    else:
        d.mkdir()
    other = d / "frame_9876.png"
    other.write_bytes(b"personal")
    q = make_queue(tmp_path)
    place.send(q, lack="0.2").wait(30)
    assert other.read_bytes() == b"personal"
    if linked:
        assert list(d.iterdir()) == [other] and place.farm.runs() and "server" in job(q)["message"]
    else:
        assert job(q)["status"] == "DONE"
        assert all((d / f"frame_{n:04d}.png").read_bytes() == png(n) for n in range(1, N + 1))


def test_only_the_padding_blender_uses(app, tmp_path):
    film(app, 2)
    tex = shown(app, row(app, tmp_path, (1, 2, 3)))
    for n in ("img2.png", "img00002.png"):
        (tmp_path / n).write_bytes(png(7))
    tex.image_user.frame_current = 2
    assert Path(tex.image.filepath_from_user(image_user=tex.image_user)).name == "img0002.png"
    files = app.link.outside(str(tmp_path / "copy/c.blend"))["files"]
    assert sorted(Path(f).name for r in files for f in r["files"]) == ["img0001.png", "img0002.png"]


def test_old_folder_is_not_sent_blindly(place, tmp_path):
    old = tmp_path / "archive/old_job1"
    old.mkdir(parents=True)
    (old / "fingerprint.txt").write_text("superseded")
    for n in (1, 765):
        (old / f"frame_{n:04d}.png").write_bytes(png(7))
    q = make_queue(tmp_path, jobs=[{"piece": [1, 2], "dirs": [str(old.parent)]}])
    run = finished(place, q)
    assert not list((run / "out/job1/old_job1").glob("*.png"))
    assert not [f for f in json.loads((run / "manifest.json").read_text())["files"] if f["to"].startswith("out/")]


def test_bare_or_incomplete_deletion_is_refused_after_restart(place, tmp_path):
    run = finished(place, make_queue(tmp_path))
    place.farm.off()
    place.farm.on()
    for data in (b"", {}, {"out/job1/film_job1/frame_0001.png": "f" * 64}):
        code, _ = place.farm.ask("DELETE", f"/runs/{run.name}?all", data)
        assert code >= 400 and (run / "out/job1/film_job1/frame_0001.png").read_bytes() == png(1)


def test_receipt_must_match_each_current_file(place, tmp_path):
    run = finished(place, make_queue(tmp_path))
    url = f"/runs/{run.name}"
    rows = place.farm.ask("GET", url)[1]["files"]
    sums = {f["name"]: f["sha"] for f in rows}
    name = "out/job1/film_job1/frame_0001.png"
    assert len(sums) == N + 2
    for bad in ({k: v for k, v in sums.items() if k != name}, dict(sums, **{name: "0" * 64})):
        assert place.farm.ask("POST", url + "/received", bad)[1]["deleted"] is False
        assert run.is_dir()
    (run / name).write_bytes(png(9))
    assert place.farm.ask("POST", url + "/received", sums)[1]["deleted"] is False
    assert (run / name).is_file()
    (run / name).write_bytes(png(1))
    place.farm.off()
    place.farm.on()
    assert place.farm.ask("POST", url + "/received", sums)[1]["deleted"] is True
    assert not run.exists()


@pytest.mark.parametrize("changed", [False, True])
def test_retry_sends_only_matching_missing_pictures(place, tmp_path, changed):
    old = tmp_path / "archive/old_job1"
    old.mkdir(parents=True)
    (old / "fingerprint.txt").write_text("same")
    for n in (1, 2, 3, 765):
        (old / f"frame_{n:04d}.png").write_bytes(png(100 + n % 100))
    wrong = tmp_path / "out/new_job1"
    wrong.mkdir(parents=True)
    (wrong / "fingerprint.txt").write_text("superseded")
    (wrong / "frame_0001.png").write_bytes(png(70))
    q = make_queue(tmp_path, jobs=[{"piece": [1, 2], "dirs": [str(old.parent)]}])
    s = SE.Sender(q, place.state)
    sent = []
    original = s.server.send_part

    def send(h, data):
        if data.startswith(b"\x89PNG"):
            sent.append(data)
            if changed and len(sent) == 1:   # A different project has started writing in this folder.
                (old / "fingerprint.txt").write_text("another film")
                (old / "frame_0002.png").write_bytes(png(70))
        original(h, data)

    s.server.send_part = send
    s.run()
    s.server.close()
    assert job(q)["status"] == "DONE", job(q)
    assert sent == ([png(101)] if changed else [png(101), png(102)])
    assert (tmp_path / "out/film_job1/frame_0002.png").read_bytes() == png(2 if changed else 102)
    assert (tmp_path / "out/film_job1/frame_0001.png").read_bytes() == png(101)


def test_edit_after_delivery_is_not_sent_again(place, tmp_path):
    q = make_queue(tmp_path)
    place.send(q).wait(30)
    assert whole(tmp_path)
    one = tmp_path / "out/film_job1/frame_0001.png"
    one.write_bytes(png(9))
    q2 = make_queue(tmp_path, "again")
    place.send(q2).wait(30)
    assert job(q2)["status"] == "DONE" and whole(tmp_path)


def test_newer_run_cannot_discard_an_older_picture(place, tmp_path):
    old = finished(place, make_queue(tmp_path))
    one = old / "out/job1/film_job1/frame_0001.png"
    one.write_bytes(png(9))
    q = make_queue(tmp_path, "again", tell={"print": "another film"})
    place.send(q).wait(30)
    assert whole(tmp_path) and job(q)["status"] == "DONE"
    assert "earlier render" in job(q)["message"] and one.read_bytes() == png(9)
    place.farm.off()
    place.farm.on()
    assert one.read_bytes() == png(9) and one.with_name("fingerprint.txt").read_text() == "same"


def record_pictures(tmp):
    # The server may legitimately delete made.txt with the run. Keep an independent
    # record outside it, so even a picture made AFTER the interruption must arrive.
    worker = tmp / "fake.py"
    source = worker.read_text(encoding="utf-8")
    mark = '        open(os.path.join(run, "made.txt")'
    assert mark in source
    witness = '        open(os.path.join(os.path.dirname(__file__), "made_%d" % f), "a").close()'
    worker.write_text(source.replace(mark, witness + "\n" + mark), encoding="utf-8")


def check_released(place, tmp, outcome, before):
    # A failed job can release its copy only after every picture it made arrived.
    assert outcome["status"] == "FAILED"
    assert not place.farm.runs()
    made = {int(p.name[5:]) for p in tmp.glob("made_*")}
    assert {int(p.stem[6:]) for p in before} <= made
    assert frames(tmp) == sorted(made)
    folder = tmp / "out/film_job1"
    assert (folder / "fingerprint.txt").read_text() == "same"
    for n in made:
        assert (folder / f"frame_{n:04d}.png").read_bytes() == png(n)
    missing = sorted(set(range(1, N + 1)) - made)
    assert missing
    noun = "picture" if len(missing) == 1 else "pictures"
    assert outcome["message"] == (f"The server stopped before this job was done. "
                                  f"Not here: {noun} {SE.number_words(missing)} of 1–{N}")
    assert not (tmp / "out/film_job1.mp4").exists()
    render_again(place, tmp)


def render_again(place, tmp):
    place.faults()
    q = make_queue(tmp, "again")
    place.send(q).wait(30)
    assert job(q)["status"] == "DONE" and whole(tmp)
    assert (tmp / "out/film_job1.mp4").read_bytes() == b"video"
    assert not place.farm.runs()


def check_kept(tmp, run, outcome, disk, before):
    folder = run / "out/job1/film_job1"
    assert run.is_dir() and (run / "manifest.json").is_file()
    if disk:
        assert outcome["status"] == "STOPPED"
        assert "disk is full" in outcome["message"]
        assert f"The render stays on the server – make room, then {SE.qw.AGAIN}: it goes on where it stopped" in outcome["message"]
    else:
        assert outcome["status"] in ("STOPPED", "FAILED") and "picture" in outcome["message"]
        assert "server" in outcome["message"]
    there = set(folder.glob("frame_????.png"))
    assert before <= there
    if not there:
        assert disk and not frames(tmp) and not (run / "made.txt").exists()
        assert (folder / "fingerprint.txt").read_text() == "same"
    for f in there:
        assert f.read_bytes() == png(int(f.stem[6:]))


def test_full_disk_before_first_picture(place, tmp_path):
    # Hold both stand-in cards after publishing the fingerprint until the sender stops the job.
    worker = tmp_path / "fake.py"
    source = worker.read_text(encoding="utf-8")
    gate = """    deadline = time.monotonic() + 25
    while not stop() and time.monotonic() < deadline:
        time.sleep(0.01)
"""
    worker.write_text(source.replace("    stopped = False", gate + "    stopped = False"), encoding="utf-8")
    place.faults(["write", "/out/film_job1/"])
    q = make_queue(tmp_path)
    place.send(q).wait(35)
    run, = map(Path, place.farm.runs())
    until(lambda: (run / "over.json").exists())
    assert not list((run / "out/job1/film_job1").glob("*.png"))
    check_kept(tmp_path, run, job(q), True, set())

    worker.write_text(source, encoding="utf-8")
    render_again(place, tmp_path)


def test_restart_with_a_late_claim_for_picture_one(place, tmp_path):
    record_pictures(tmp_path)
    # Stop after the server accepted the job, before either card makes a picture.
    worker = tmp_path / "fake.py"
    source = worker.read_text(encoding="utf-8")
    loop = "    for f in share.film(1, N, path):"
    worker.write_text(source.replace(loop, "    time.sleep(60)\n" + loop), encoding="utf-8")
    q = make_queue(tmp_path)
    run = started(place, q)
    until(lambda: (run / "claims/frames_job1.json").exists())
    place.farm.off()
    # Model a dying worker claiming 1 just after the new server swept old claims.
    # Restart with one card so no other exit can free the claim mid-loop.
    place.farm.cards = 1
    claim = "    S.Share(share.folder, jid, 0).take(1)"
    worker.write_text(source.replace(loop, claim + "\n" + loop), encoding="utf-8")
    place.farm.on()
    until(lambda: (run / "over.json").exists())
    before = set((run / "out/job1/film_job1").glob("frame_????.png"))
    assert sorted(int(f.stem[6:]) for f in before) == list(range(2, N + 1))
    place.send(q).wait(30)
    assert job(q)["message"] == "The server stopped before this job was done. Not here: picture 1 of 1–12"
    worker.write_text(source, encoding="utf-8")
    check_released(place, tmp_path, job(q), before)


def wait_for_delivery(sender, tmp, run):
    """Allow a fresh wait when a frame is made or delivered, or the server finishes.
    A repeating status message cannot renew the wait."""
    import subprocess
    import time
    from fresing_render.server import client

    # Leave room for an interrupted connection to time out and reconnect.
    idle = client.WAIT + 15
    end = time.monotonic() + idle
    most = (0, 0, False)
    while sender.poll() is None:
        try:
            sender.wait(0.5)
        except subprocess.TimeoutExpired:
            made = len(list(tmp.glob("made_*")))
            progress = (made, len(frames(tmp)), (run / "over.json").exists())
            if any(a > b for a, b in zip(progress, most)):
                most = tuple(map(max, most, progress))
                end = time.monotonic() + idle
            elif time.monotonic() >= end:
                raise AssertionError(f"No progress for {idle:g} s (made, received, server finished: {most})") from None


def interrupted(tmp, seed):
    """Stop one of the two processes at a seeded instant. Inject a lasting or temporary disk/read fault."""
    import random
    import time
    from test_render_server_0945 import Place

    rnd = random.Random(990000 + seed)
    p = Place(tmp)
    sender = None
    try:
        record_pictures(tmp)
        q = make_queue(tmp, tell={"slow": 0.06})
        sender = p.send(q, lack="0.5")
        # The receiver first writes the manifest in a temporary .new directory.
        def published():
            for path in p.farm.runs():
                if not path.endswith(".new") and (Path(path) / "manifest.json").is_file():
                    return Path(path)

        run = until(published)
        time.sleep(rnd.uniform(0, 0.65))
        before = set((run / "out/job1/film_job1").glob("frame_????.png"))
        server = rnd.choice([True, False])
        if server:
            p.farm.off()
        else:
            sender.kill()
            sender.wait()
        number = rnd.randrange(9, N + 1)
        fault = ["read", f"/out/job1/film_job1/frame_{number:04d}.png"] if seed % 2 else ["write", "/out/film_job1/"]
        p.faults(fault)
        if server:
            p.farm.on()
        else:
            sender = p.send(q, lack="0.5")
        if seed % 4 < 2:
            time.sleep(rnd.uniform(0.1, 0.6))
            p.faults()
        wait_for_delivery(sender, tmp, run)
        outcome = job(q)
        if outcome["status"] == "DONE":
            assert whole(tmp) and (tmp / "out/film_job1.mp4").read_bytes() == b"video"
            assert not run.exists()
        elif server and seed % 2 and not run.exists():
            check_released(p, tmp, outcome, before)
        else:
            check_kept(tmp, run, outcome, seed % 2 == 0, before)
    except Exception as exc:
        raise AssertionError((seed, job(q), p.farm.runs())) from exc
    finally:
        if sender and sender.poll() is None:
            sender.kill()
            sender.wait()
        p.end()


@pytest.mark.parametrize("part", range(4))
def test_100_interrupted_films(tmp_path, part):
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda i: interrupted(tmp_path / str(i), i), range(part * 25, part * 25 + 25)))


def test_cleanup_after_restart_rechecks_the_remaining_file(place, tmp_path):
    place.faults(["delete", "frame_0004.png"])
    q = make_queue(tmp_path)
    place.send(q).wait(30)
    assert job(q)["status"] == "DONE" and whole(tmp_path)
    place.farm.off()
    remaining = Path(place.farm.runs()[0]) / "out/job1/film_job1/frame_0004.png"
    assert remaining.read_bytes() == png(4)
    remaining.write_bytes(png(7))
    place.faults()
    place.farm.on()
    assert remaining.read_bytes() == png(7)


def test_late_edit_cancels_the_saved_note(place, tmp_path):
    q = make_queue(tmp_path, jobs=[{}, {"id": "job2"}], tell={"job2": {"slow": 0.18}})
    sender = place.send(q)
    until(lambda: job(q)["status"] == "DONE")
    (tmp_path / "out/film_job1/frame_0001.png").write_bytes(png(9))
    sender.wait(30)
    assert job(q)["status"] == "FAILED" and "server" in job(q)["message"]
    assert not SE.read_json(str(Path(q) / "done_job1.json"), {})
    assert whole(tmp_path, "job2") and place.farm.runs()


def test_range_published_between_status_and_file_list(tmp_path, monkeypatch):
    """The first card can publish frames_<job> between two reads in the same GET."""
    import threading
    import receiver
    from test_render_server_break import film_in, give, the_farm

    farm = the_farm(tmp_path)
    run = farm.runs["anna", give(farm)]
    run.end()
    key = receiver.new_key(farm.root, "anna")
    server = receiver.Server("127.0.0.1", 0, receiver.make_handler(farm))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    client = SE.Server({"address": f"127.0.0.1:{server.server_port}", "key": key})
    read = run.film

    def publish(job):
        note = read(job)
        if not note:
            film_in(run)
        return note

    monkeypatch.setattr(run, "film", publish)
    try:
        for i in range(2):
            reply = client.ask("GET", f"/runs/{run.id}?since=0")
            assert not reply["files"] or reply["films"]["job1"]["folder"] == "film_job1"
        assert len(reply["files"]) == 6
    finally:
        client.close()
        server.shutdown()
        server.server_close()


def test_shorter_picture_after_restart_does_not_retry_the_same_offset_forever(place, tmp_path):
    q = make_queue(tmp_path)
    run = finished(place, q)
    place.farm.off()
    place.farm.on()
    s = SE.Sender(q, place.state)
    once = s.server._once
    requests = []
    picture = run / "out/job1/film_job1/frame_0001.png"

    def shorten(method, path, body, wait):
        if "/frame_0001.png?" in path:
            if not requests:                    # after listing and before the first GET
                picture.write_bytes(picture.read_bytes()[:-1])
            requests.append(path.split("?from=")[1])
        return once(method, path, body, wait)

    s.server._once = shorten
    # End the old endless retry after four requests, without using a time limit.
    s.server.give_up = lambda: len(requests) >= 4
    try:
        s.run()
    finally:
        s.server.close()
    assert requests == ["0"] * 3, requests
    assert job(q)["status"] == "FAILED" and "arrived damaged 3 times" in job(q)["message"], job(q)
    assert run.is_dir() and not frames(tmp_path)
