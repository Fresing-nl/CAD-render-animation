"""Task 0878a: a film goes from the app's own queue to a render server (receiver.py + two real Blenders sharing it) and
comes back the same as this PC renders it, pixel by pixel – with a texture, a picture sequence, a logo, music and a sky
photo, all outside the project."""

import glob
import json
import os
import shutil
import sys
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import render_farm as RF  # noqa: E402
from queue_small import small_frames  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import queue, server_link  # noqa: E402
from fresing_render.server import parts as P  # noqa: E402

FRAMES = 6


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(autouse=True)
def own_kits():
    """``put_paths`` makes the sent brand kits this Blender's own for good: not for the tests after it."""
    old = os.environ.get("FRESING_BRAND_KITS_DIR")
    yield
    os.environ.pop("FRESING_BRAND_KITS_DIR", None)
    if old is not None:
        os.environ["FRESING_BRAND_KITS_DIR"] = old


def write_hdr(path, w=256, h=128):
    v, u = np.mgrid[0:h, 0:w]
    px = np.clip(1.2 - v / h, 0.15, 1.2)[..., None] * np.array([0.55, 0.75, 1.0])
    px = px + np.exp(-((u - w * 0.3) ** 2 + (v - h * 0.25) ** 2) / 20.0)[..., None] * 40.0
    m = px.max(axis=2)
    man, ex = np.frexp(m)
    rgbe = np.zeros((h, w, 4), np.uint8)
    rgbe[..., :3] = np.clip(px * (man / m)[..., None] * 256, 0, 255)
    rgbe[..., 3] = ex + 128
    with open(path, "wb") as fh:
        fh.write(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n" + f"-Y {h} +X {w}\n".encode() + rgbe.tobytes())
    return str(path)


def pixels(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(im.size[0] * im.size[1] * im.channels, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a


def textured(ob, image, name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    if image.source == "SEQUENCE":
        tex.image_user.frame_duration, tex.image_user.use_auto_refresh = FRAMES, True
        tex.image_user.frame_start = 1
    out = nt.nodes["Material Output"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    ob.data.materials.append(mat)


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    """The test crane, its boom going up, with files elsewhere; saved, with a film in its queue."""
    from fresing_render.blender import animation, cameras, tour
    from fresing_render.blender.tour_sets import crane
    import types
    tmp = tmp_path_factory.mktemp("work pc é")
    lib = tmp / "library elsewhere é"
    (lib / "row").mkdir(parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    s = sc.fresing
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp / "Test crane.blend"))
    assert bpy.ops.fresing.import_step(filepath=os.path.join(RF.ROOT, "tests", "data", "test_crane_a.step"),
                                       quality="draft") == {"FINISHED"}
    s.use_gpu = False
    b = types.SimpleNamespace(scene=sc, s=s, root=None, out=str(tmp), models=[])
    tour._boom_joint(sc)
    sc.camera = cameras.add_camera(sc, "ISO", 50.0, "View")
    s.hdri_path = write_hdr(lib / "sky photo.hdr")
    s.background = "HDRI"
    s.brand_logo = crane._logo(str(lib / "logo.png"))
    # a picture on one board, a row of pictures (one a frame) on another
    def image(path, colour):
        im = bpy.data.images.new("made", 32, 32)
        yy, xx = np.mgrid[0:32, 0:32]
        a = np.ones((32, 32, 4), np.float32)
        a[..., :3] = np.where(((xx // 4 + yy // 4) % 2)[..., None] == 1, colour, 0.05)
        im.pixels.foreach_set(a.ravel())
        im.filepath_raw, im.file_format = path, "PNG"
        im.save()
        bpy.data.images.remove(im)
    image(str(lib / "board.png"), (0.9, 0.2, 0.1))
    for f in range(1, FRAMES + 1):
        image(str(lib / "row" / f"no_{f:03d}.png"), (0.1, f / FRAMES, 1 - f / FRAMES))
    lo, hi = np.array([o.matrix_world.translation for o in sc.objects]).min(0), \
        np.array([o.matrix_world.translation for o in sc.objects]).max(0)
    size = max(0.5, float((hi - lo).max()) * 0.35)
    for i, name in enumerate(("board", "row")):
        bpy.ops.mesh.primitive_plane_add(size=size, location=tuple((lo + hi) / 2 + np.array([0, (i - 0.5) * size * 1.1,
                                                                                               size])),
                                         rotation=(0.9, 0, 0.8))
        ob = bpy.context.object
        path = str(lib / "board.png") if i == 0 else str(lib / "row" / "no_001.png")
        im = bpy.data.images.load(path)
        if i:
            im.source = "SEQUENCE"
        im.filepath = bpy.path.relpath(path)                # "//library elsewhere é/…": from the project's folder
        textured(ob, im, name)
    a = tour._animation(b, "Boom up")
    tour._joint_step(a, "Boom", 0.0, FRAMES / 25.0 - 0.041, 0.6)
    a.quality, a.out_resolution, a.video, a.fin_logo = "draft", "preview", "MP4", "BR"
    a.music_on, a.music_file = True, crane._music(str(lib / "music.wav"))
    assert animation.length_seconds(a) * 25 < FRAMES + 1
    s.out_folder = str(tmp / "renders")
    s.out_resolution = "tiny"
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp / "Test crane.blend"))
    return tmp


def open_project(project, tmp, out):
    """The project opened from a folder of its own (so its copy lies elsewhere), renders into ``out``."""
    bpy.ops.wm.open_mainfile(filepath=str(project / "Test crane.blend"))
    sc = bpy.context.scene
    sc.fresing.out_folder = str(out)
    queue._RUNS.clear()
    return sc


def wait(sc, most=600):
    end = time.time() + most
    while queue.is_running(sc):
        assert time.time() < end, queue.log_tail(sc)
        time.sleep(0.3)
        queue.sync(sc)
    queue.sync(sc)


def server(tmp, **kw):
    apps = {fresing_render.__version__: {
        "package": "fresing_render", "blender": bpy.app.version_string,
        "command": [sys.executable, os.path.join(RF.SERVER, "card.py")], "env": {"PYTHONPATH": RF.ROOT}}}
    return RF.Farm(tmp, apps=apps, extra=("--threads", "2"), **kw)


@pytest.fixture(scope="module")
def both(project, tmp_path_factory):
    """The same film rendered by this PC and by the server."""
    tmp = tmp_path_factory.mktemp("both")
    mp = pytest.MonkeyPatch()
    small_frames(mp, 0.25)
    mp.setattr(bpy.context.preferences.system, "use_online_access", True)
    mp.setenv("FRESING_SERVER_FILE", str(tmp / "none.json"))
    sc = open_project(project, tmp, tmp / "pc")
    job = queue.add_job(sc, "ANIMATION", animation="Boom up", quality="draft").job_id
    queue.add_job(sc, "STILL", quality="draft")
    bpy.ops.wm.save_as_mainfile(filepath=str(project / "Test crane.blend"))
    t0 = time.time()
    qdir = queue.start(bpy.context)
    assert not glob.glob(os.path.join(qdir, "*" + P.OUTSIDE)) and not server_link.goes_there(qdir)
    wait(sc)
    assert [j.status for j in sc.fresing.queue] == ["DONE", "DONE"], [j.message for j in sc.fresing.queue]
    pc_s = time.time() - t0
    farm = server(tmp)
    mp.setenv("FRESING_SERVER_FILE", farm.state_file(tmp))
    mp.setenv("FRESING_SENDER_LOOK", "0.2")
    sc = open_project(project, tmp, tmp / "there")
    assert server_link.is_on()
    t0 = time.time()
    qdir = queue.start(bpy.context)
    assert server_link.goes_there(qdir)
    try:
        wait(sc)
        rows = [(j.status, j.message, j.output) for j in sc.fresing.queue]
        print("PC", round(pc_s, 1), "s; server", round(time.time() - t0, 1), "s;", rows)
        left = farm.runs()
        yield tmp, job, rows, left, qdir
    finally:
        farm.off()
        mp.undo()


def test_the_film_is_the_same_as_on_the_pc(both):
    tmp, job, rows, left, _qdir = both
    assert [r[0] for r in rows] == ["DONE", "DONE"], rows
    a = next((tmp / "pc").glob(f"*_{job}"))
    b = next((tmp / "there").glob(f"*_{job}"))
    assert a.name == b.name
    names = sorted(p.name for p in a.glob("frame_*.png"))
    assert len(names) == FRAMES and names == sorted(p.name for p in b.glob("frame_*.png"))
    seen = []
    for n in names:
        x, y = pixels(str(a / n)), pixels(str(b / n))
        assert np.array_equal(x, y), (n, float(np.abs(x - y).max()))
        seen.append(x)
    assert all(np.abs(x - y).max() > 0.05 for x, y in zip(seen, seen[1:]))        # (the boards' pictures do change)
    assert (a / "fingerprint.txt").read_text() == (b / "fingerprint.txt").read_text()
    assert left == []                                # everything is back: the server keeps no run


def test_the_video_and_the_picture_too(both):
    from fresing_render.core import video_file
    tmp, job, rows, _left, _qdir = both
    films = [next((tmp / d).glob(f"*_{job}.mp4")) for d in ("pc", "there")]
    assert rows[0][2] == str(films[1]) and rows[0][1] == f"Saved {films[1].name}"
    infos = [video_file.check(str(f), frames=FRAMES, sound=True) for f in films]
    assert infos[0] == infos[1]
    stills = [sorted((tmp / d).glob("*.png")) for d in ("pc", "there")]
    assert len(stills[0]) == len(stills[1]) == 1 and stills[0][0].name == stills[1][0].name
    assert np.array_equal(pixels(str(stills[0][0])), pixels(str(stills[1][0])))


def test_only_what_is_needed_went_there(both):
    tmp, _job, _rows, _left, qdir = both
    with open(os.path.join(qdir, "server_run.json"), encoding="utf-8") as fh:
        note = json.load(fh)
    # the project, sky, logo, music, the board, the row of pictures: each file once, nothing else
    assert note["files"] >= 5 + FRAMES and note["new_bytes"] == note["bytes"]
    with open(glob.glob(os.path.join(qdir, "*" + P.OUTSIDE))[0], encoding="utf-8") as fh:
        rows = json.load(fh)
    names = sorted(os.path.basename(f) for r in rows["files"] for f in r["files"])
    assert not [n for n in names if n.endswith((".step", ".blend"))], names
    assert {"sky photo.hdr", "logo.png", "music.wav", "board.png", "no_001.png", f"no_{FRAMES:03d}.png"} <= set(names)


def test_unreadable_first_picture_is_not_the_last(both, tmp_path):
    """0990b, 0975b #10. Use a fresh receiver and a copy of the real six-frame queue."""
    from pathlib import Path
    from fresing_render.server import sender
    tmp, jid, _, _, qdir = both
    data = json.loads(Path(qdir, "queue.json").read_text(encoding="utf-8"))
    data.pop("store", None)
    data["jobs"] = [dict(j, out_dir=str(tmp_path / "out"), dirs=[]) for j in data["jobs"] if j["id"] == jid]
    here = tmp_path / "out" / next((tmp / "there").glob(f"*_{jid}")).name
    shutil.copytree(tmp / "there" / here.name, here)
    farm = server(tmp_path)
    state = farm.state_file(tmp_path)
    q = tmp_path / "send"
    q.mkdir()
    (q / "queue.json").write_text(json.dumps(data), encoding="utf-8")
    try:
        s = sender.Sender(str(q), state)
        assert s.send(sender.destination(s.server, s.server.ask("GET", "/hello")))
        s.server.close()
        run = Path(farm.runs()[0])
        RF.until(lambda: (run / "over.json").exists(), most=120)
        farm.off()
        one = run / "out" / jid / here.name / "frame_0001.png"
        assert one.read_bytes() != (here / "frame_0006.png").read_bytes()
        if os.name == "nt" or os.geteuid() == 0:
            one.rename(one.with_suffix(".held"))
            one.mkdir()
        else:
            one.chmod(0)
        shutil.copyfile(here / "frame_0006.png", here / one.name)
        farm.on()
        RF.send(state, str(q), wait=True, FRESING_SENDER_LACK="0.2")
        result = RF.job(str(q), jid)
        assert result["status"] == "FAILED" and "picture 1" in result["message"] and run.is_dir(), result
    finally:
        farm.off()


def test_the_pc_finishes_what_the_server_began(both, project, monkeypatch):
    """The server's frames lie where this PC's would, with the same stamp: only the missing one is rendered here."""
    tmp, job, _rows, _left, _qdir = both
    folder = next((tmp / "there").glob(f"*_{job}"))
    before = {p.name: p.stat().st_mtime_ns for p in folder.glob("frame_*.png")}
    os.remove(folder / "frame_0002.png")
    small_frames(monkeypatch, 0.25)
    sc = open_project(project, tmp, tmp / "there")
    server_link.set_on(False)
    try:
        assert not server_link.goes_there(queue.start(bpy.context, only=[job]))
        wait(sc)
    finally:
        server_link.set_on(True)
    assert sc.fresing.queue[0].status == "DONE", sc.fresing.queue[0].message
    after = {p.name: p.stat().st_mtime_ns for p in folder.glob("frame_*.png")}
    assert sorted(after) == sorted(before) and [n for n in before if after[n] != before[n]] == ["frame_0002.png"]
    pc = next((tmp / "pc").glob(f"*_{job}"))
    assert np.array_equal(pixels(str(folder / "frame_0002.png")), pixels(str(pc / "frame_0002.png")))


@pytest.mark.parametrize("where", ["there", "pc"])
def test_a_picture_with_other_content_begins_anew(both, project, monkeypatch, where):
    """Task 0937 (0933d 3): stopped after 3 of 6 pictures, then a picture file holds another picture – same name, as large,
    as old. The film came out half with the old picture, half with the new one."""
    tmp, job, _rows, _left, _qdir = both
    folder, board = next((tmp / where).glob(f"*_{job}")), project / "library elsewhere é" / "row" / "no_002.png"
    old = {f: (folder / f"frame_{f:04d}.png").stat().st_mtime_ns for f in (1, 2, 3)}
    was = pixels(str(folder / "frame_0002.png"))
    for f in range(4, FRAMES + 1):
        os.remove(folder / f"frame_{f:04d}.png")
    data, st = board.read_bytes(), board.stat()
    im = bpy.data.images.load(str(board), check_existing=False)
    a = pixels(str(board)).reshape(-1, 4)
    im.pixels.foreach_set(a[:, [2, 0, 1, 3]].ravel())            # its colours changed places
    im.file_format = "PNG"
    im.save()
    assert board.read_bytes() != data
    os.utime(board, ns=(st.st_atime_ns, st.st_mtime_ns))
    small_frames(monkeypatch, 0.25)
    sc = open_project(project, tmp, tmp / where)
    server_link.set_on(where == "there")
    try:
        assert server_link.goes_there(queue.start(bpy.context, only=[job])) == (where == "there")
        wait(sc)
    finally:
        server_link.set_on(True)
        board.write_bytes(data)
    assert sc.fresing.queue[0].status == "DONE", sc.fresing.queue[0].message
    assert len(list(folder.glob("frame_*.png"))) == FRAMES
    assert [f for f, t in old.items() if (folder / f"frame_{f:04d}.png").stat().st_mtime_ns == t] == []
    assert not np.array_equal(pixels(str(folder / "frame_0002.png")), was)       # (rendered twice alike otherwise)


def test_a_project_with_a_new_name_takes_its_pictures_along(both, project, monkeypatch):
    """Task 0952: stopped, saved under another name, started again: the server made every picture once more, into a folder of
    the new name. Now it makes the missing one, and the older folder is left as it is."""
    tmp, job, _rows, _left, _qdir = both
    first = next((tmp / "pc").glob(f"*_{job}"))
    old = tmp / "renamed" / first.name
    shutil.copytree(first, old)
    small_frames(monkeypatch, 0.25)
    sc = open_project(project, tmp, tmp / "renamed")
    server_link.set_on(False)                                     # (as another test may have left them: this film's)
    queue.start(bpy.context, only=[job])
    wait(sc)
    server_link.set_on(True)
    os.remove(old / "frame_0003.png")
    before = {p.name: p.stat().st_mtime_ns for p in old.iterdir()}
    bpy.ops.wm.save_as_mainfile(filepath=str(project / "Test crane, second.blend"))
    sc = bpy.context.scene
    sc.fresing.queue[0].status = "WAITING"
    qdir = queue.start(bpy.context, only=[job])
    assert server_link.goes_there(qdir)
    wait(sc)
    assert sc.fresing.queue[0].status == "DONE", sc.fresing.queue[0].message
    new = [p for p in (tmp / "renamed").glob(f"*_{job}") if p != old]
    assert len(new) == 1 and new[0].name.startswith("Test_crane_second") or new[0].name.startswith("Test crane, second"), new
    names = sorted(p.name for p in new[0].glob("frame_*.png"))
    assert len(names) == FRAMES
    assert [n for n in names if not (old / n).exists() or not os.path.samefile(old / n, new[0] / n)] == ["frame_0003.png"]
    assert {p.name: p.stat().st_mtime_ns for p in old.iterdir()} == before


# ---------------------------------------------------------------------------------------------------------------------
# the app's queue with a stand-in for the server's Blender
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture()
def fake(project, tmp_path, monkeypatch):
    """(scene, farm): the project open, the PC's one queue in use, a server with two stand-ins."""
    farm = RF.Farm(tmp_path, apps={fresing_render.__version__: {
        "package": "x", "blender": bpy.app.version_string, "command": [sys.executable, str(tmp_path / "fake.py")]}})
    (tmp_path / "fake.py").write_text(f"SERVER_DIR, N = {RF.SERVER!r}, {RF.N}\n" + RF.FAKE.replace(
        'tell.get("slow", 0.05)', "0.3"), encoding="utf-8")
    monkeypatch.setenv("FRESING_SERVER_FILE", farm.state_file(tmp_path))
    monkeypatch.setenv("FRESING_SENDER_LOOK", "0.05")
    monkeypatch.setattr(bpy.context.preferences.system, "use_online_access", True)
    queue.use_store(str(tmp_path / "config" / "fresing_queue" / "queue.json"))
    sc = open_project(project, tmp_path, tmp_path / "out")
    sc.fresing.queue.clear()
    yield sc, farm
    if queue.is_running(sc):
        queue._kill_pid(queue.current(sc)[0])
    queue.use_store("", pc=None)
    farm.off()


def test_stop_now_stops_the_job_there_the_others_wait(fake, tmp_path):
    sc, farm = fake
    a = queue.add_job(sc, "ANIMATION", animation="Boom up").job_id
    b = queue.add_job(sc, "ANIMATION", animation="Boom up").job_id
    queue.start(bpy.context)
    RF.until(lambda: len(RF.frames(tmp_path, a)) >= 2)
    queue.kill(sc)
    wait(sc, 30)
    rows = {j.job_id: (j.status, j.message) for j in sc.fresing.queue}
    assert rows[a][0] == "STOPPED" and "Render again" in rows[a][1] and rows[b] == ("WAITING", "Waiting"), rows
    assert farm.runs() == [] or os.path.exists(os.path.join(farm.runs()[0], "stop_now"))
    assert queue.again(sc, a)
    queue.start(bpy.context)
    wait(sc, 60)
    assert [j.status for j in sc.fresing.queue] == ["DONE", "DONE"], [j.message for j in sc.fresing.queue]
    assert len(RF.frames(tmp_path, a)) == len(RF.frames(tmp_path, b)) == RF.N


def test_stop_now_twice_while_the_server_is_away(fake, tmp_path):
    """Task 0937: the second press ended the program that would have told the server; it rendered the job to its end."""
    sc, farm = fake
    a = queue.add_job(sc, "ANIMATION", animation="Boom up").job_id
    queue.start(bpy.context)
    RF.until(lambda: len(RF.frames(tmp_path, a)) >= 2)
    run = farm.runs()[0]
    farm.off()
    queue.kill(sc)
    queue.kill(sc)
    wait(sc, 30)
    assert sc.fresing.queue[0].status == "STOPPED"
    left = os.path.join(os.path.dirname(server_link.state_path()), "fresing_server_left.json")
    assert [row["id"] for row in json.load(open(left))] == [os.path.basename(run)]
    farm.on()
    b = queue.add_job(sc, "ANIMATION", animation="Boom up").job_id           # another job: the next contact
    queue.start(bpy.context)
    wait(sc, 60)
    assert sc.fresing.queue[-1].status == "DONE" and len(RF.frames(tmp_path, b)) == RF.N
    assert json.load(open(left)) == []
    assert not os.path.isdir(run) or os.path.exists(os.path.join(run, "stop_now"))
    assert len(RF.frames(tmp_path, a)) < RF.N


def test_the_pc_was_off_the_app_goes_on_with_the_run(fake, tmp_path):
    sc, _farm = fake
    a = queue.add_job(sc, "ANIMATION", animation="Boom up").job_id
    queue.start(bpy.context)
    RF.until(lambda: len(RF.frames(tmp_path, a)) >= 2)
    pid = queue.current(sc)[0]
    proc = queue._PROCS.pop(pid)
    proc.kill()                                   # the power goes: the program, and what the app knew of it
    proc.wait()
    queue._RUNS.clear()
    queue._ALIVE_CACHE.clear()
    queue.refresh(sc)
    now = queue.current(sc)[0]
    assert now and now != pid and queue.is_running(sc)
    assert sc.fresing.queue[0].status in ("RUNNING", "WAITING")
    wait(sc, 60)
    assert sc.fresing.queue[0].status == "DONE" and len(RF.frames(tmp_path, a)) == RF.N


def test_nothing_of_it_without_a_server(project, tmp_path, monkeypatch):
    monkeypatch.setenv("FRESING_SERVER_FILE", str(tmp_path / "fresing_server.json"))
    open_project(project, tmp_path, tmp_path / "out")
    assert server_link.queue_keys() == {} and not server_link.is_set_up()
    queue.save_copy(bpy.context.scene, str(tmp_path / "copy.blend"))
    assert os.listdir(tmp_path) == ["copy.blend"]
    with pytest.raises(ValueError, match="looks like"):
        server_link.save("not an address!", "k")
    server_link.save("192.168.1.20", "secret")
    if os.name != "nt":
        assert os.stat(tmp_path / "fresing_server.json").st_mode & 0o077 == 0
    assert server_link.queue_keys() == {}         # set up, not switched on
    server_link.set_on(True)
    monkeypatch.setattr(bpy.context.preferences.system, "use_online_access", False)
    with pytest.raises(RuntimeError, match="may not go online"):
        server_link.queue_keys()
    assert server_link.queue_keys(ending=True) == {} and "online" in server_link.hello()["error"]
    monkeypatch.setattr(bpy.context.preferences.system, "use_online_access", True)
    assert server_link.queue_keys() == {"server": True, "app": fresing_render.__version__,
                                        "blender": bpy.app.version_string}
    server_link.forget()
    assert not server_link.is_on()


def test_paths_on_the_server(project, tmp_path):
    """What was sent is found, by the path as said or by the whole path; what was not sent names nothing – also when
    this machine has such a file; tiles and rows of pictures come as a whole."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n in ("t.1001.png", "t.1002.png", "s_01.png", "s_02.png", "s_x.png"):
        (tmp_path / n).write_bytes(RF.png(1))
    im = {}
    for name, path, source in (("tiles", "t.<UDIM>.png", "TILED"), ("row", "s_01.png", "SEQUENCE")):
        im[name] = bpy.data.images.load(str(tmp_path / path.replace("<UDIM>", "1001")))
        im[name].source = source
        im[name].filepath_raw = str(tmp_path / path)
    s = bpy.context.scene.fresing
    s.background = "HDRI"
    s["hdri_path"] = str(tmp_path / "s_x.png")
    rows = {r["said"]: [os.path.basename(f) for f in r["files"]]
            for r in server_link.outside(str(tmp_path / "copy" / "c.blend"))["files"]}
    assert rows == {str(tmp_path / "t.<UDIM>.png"): ["t.1001.png", "t.1002.png"],
                    str(tmp_path / "s_01.png"): ["s_01.png", "s_02.png"], str(tmp_path / "s_x.png"): ["s_x.png"]}
    im["row"].filepath_raw = "C:\\Work\\..\\Work\\Pics\\S_01.png"
    im["else"] = bpy.data.images.load(str(tmp_path / "s_02.png"))
    run = str(tmp_path / "run")
    try:
        server_link.put_paths({"home": "C:\\work\\copy", "said": {str(tmp_path / "s_x.png"): "files/3/s_x.png"},
                               "full": {P.pc_path("C:\\work\\pics\\s_01.png", "C:\\"): "files/2/s_01.png"}}, run)
        assert im["row"].filepath_raw == os.path.join(run, "files", "2", "s_01.png")
        assert s.hdri_path == os.path.join(run, "files", "3", "s_x.png")
        assert "not sent" in im["else"].filepath_raw and not os.path.exists(im["else"].filepath_raw)
        assert queue._as_said({"a": [(s.hdri_path,)], "b": 1}) == {"a": [(str(tmp_path / "s_x.png"),)], "b": 1}
    finally:
        queue.PATHS_BACK.clear()


def test_a_project_with_linked_parts_is_refused(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=False)
    lib = str(tmp_path / "lib.blend")
    bpy.ops.wm.save_as_mainfile(filepath=lib)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(lib, link=True) as (src, dst):
        dst.objects = src.objects[:1]
    bpy.context.scene.collection.objects.link(dst.objects[0])
    assert "Render it on this PC" in server_link.outside(str(tmp_path / "c.blend"))["refuse"]
