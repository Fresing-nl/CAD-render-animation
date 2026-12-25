"""The render server between programs of their own, from an INSTALLED app (task 0878a), run by tools/ci_windows_install.ps1:

    blender --background --python-exit-code 1 --python tools/ci_server_windows.py -- <work folder>

1. With a stand-in for the server's Blender (tests/render_farm.py): a film there and back, stop and go on, a Blender killed
   and one that hangs, the server ended in the middle and started again, the PC's sender ended in the middle, a wrong key.
2. With the real thing: this Blender's own queue sends a small film of the test crane with a picture beside the project,
   and a second Blender of the same installation renders it as the server's card does; the same film rendered by this
   PC's queue has the same pixels.

Two machines (and Windows to Linux) are what it cannot show. One line per check; exits 1 when one fails."""

import importlib
import os
import sys
import time
import traceback
import types
from pathlib import Path

import addon_utils
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tests"))
work = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
work.mkdir(parents=True, exist_ok=True)
mod = next((m for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
if mod is None:
    sys.exit("Fresing Render is not installed in this Blender")
PKG = mod.__name__


def app(name):
    return importlib.import_module(PKG + name)


sys.executable = app(".importer.runner").python_executable()
import render_farm as RF  # noqa: E402

RF.SERVER = os.path.join(os.path.dirname(mod.__file__), "server")      # the installed files, not the repository's
FAILED = []
ALL = list(range(1, RF.N + 1))


def check(name, fn):
    t0 = time.time()
    try:
        fn()
        print(f"SERVER OK   {name} ({time.time() - t0:.1f} s)", flush=True)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        print(f"SERVER FAIL {name}", flush=True)
        FAILED.append(name)


def place(name):
    d = work / f"{name} é"
    d.mkdir()
    return d


def film(name, end=None, extra=(), **kw):
    """A film through a server of its own; ``end(farm, sender, folder, state)`` does something in the middle."""
    d = place(name)
    farm = RF.Farm(d, extra=extra)
    try:
        q, state = RF.make_queue(d, **kw), farm.state_file(d)
        p = RF.send(state, q)
        if end:
            RF.until(lambda: len(RF.frames(d)) >= 2)
            p, q = end(farm, p, d, state, q)
        p.wait(90)
        j = RF.job(q)
        assert j["status"] == "DONE" and RF.frames(d) == ALL, (j, RF.frames(d))
        assert farm.runs() == [], "the server keeps the run"
        assert not list((d / "out").rglob("*.coming"))
    finally:
        farm.off()


def stopped(_farm, p, d, state, q):
    open(os.path.join(q, "stop"), "w").close()
    p.wait(60)
    assert RF.job(q)["status"] == "STOPPED", RF.job(q)
    q = RF.make_queue(d, "q2")
    return RF.send(state, q), q


def server_away(farm, p, _d, _state, q):
    farm.off()
    RF.until(lambda: "does not answer" in RF.job(q)["message"])
    farm.on()
    return p, q


def pc_off(_farm, p, _d, state, q):
    p.kill()
    p.wait()
    return RF.send(state, q), q


def wrong_key():
    d = place("wrong key")
    farm = RF.Farm(d)
    try:
        q = RF.make_queue(d)
        RF.send(farm.state_file(d, key="wrong"), q, wait=True)
        assert "does not know this PC's key" in RF.job(q)["message"], RF.job(q)
    finally:
        farm.off()


def pixels(path):
    im = bpy.data.images.load(str(path))
    try:
        return tuple(im.size), list(im.pixels)
    finally:
        bpy.data.images.remove(im)


def real():
    queue, link = app(".blender.queue"), app(".blender.server_link")
    d = place("real")
    os.environ["FRESING_SERVER_FILE"] = str(d / "none.json")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        addon_utils.enable(PKG, default_set=True)
    bpy.context.preferences.system.use_online_access = True
    sc = bpy.context.scene
    s = sc.fresing
    bpy.ops.wm.save_as_mainfile(filepath=str(d / "Crane é.blend"))
    data = os.path.join(os.path.dirname(mod.__file__), "data")
    assert bpy.ops.fresing.import_step(filepath=os.path.join(data, "test_crane_a.step"), quality="draft") == {"FINISHED"}
    s.use_gpu = False
    app(".blender.tour")._boom_joint(sc)
    sc.camera = app(".blender.cameras").add_camera(sc, "ISO", 50.0, "View")
    (d / "pictures é").mkdir()
    pic = d / "pictures é" / "board.png"
    pic.write_bytes(RF.png(200, 16, 16))
    mat = bpy.data.materials.new("Board")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(pic))
    tex.image.filepath = bpy.path.relpath(str(pic))
    mat.node_tree.links.new(tex.outputs[0], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    bpy.ops.mesh.primitive_plane_add(size=2.0)
    bpy.context.object.data.materials.append(mat)
    tour = app(".blender.tour")
    an = tour._animation(types.SimpleNamespace(scene=sc, s=s, root=None, out=str(d), models=[]), "Boom")
    tour._joint_step(an, "Boom", 0.0, 0.12, 0.6)
    an.quality, an.out_resolution, an.video = "draft", "preview", "MP4"
    s.out_resolution = "tiny"
    s.out_folder = str(d / "pc")
    jid = queue.add_job(sc, "ANIMATION", animation="Boom", quality="draft").job_id
    spawn = queue._spawn

    def small(qdir, exe=None):                    # as tests/queue_small.py
        import json
        path = os.path.join(qdir, "queue.json")
        with open(path, encoding="utf-8") as fh:
            q = json.load(fh)
        for j in q["jobs"]:
            j["scale"] = 0.25
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(q, fh)
        return spawn(qdir, exe)
    queue._spawn = small

    def run(out):
        s = bpy.context.scene.fresing
        s.out_folder = str(d / out)
        for j in s.queue:
            j.status = "WAITING"
        t0 = time.time()
        qdir = queue.start(bpy.context)
        while queue.is_running(bpy.context.scene):
            assert time.time() - t0 < 300, queue.log_tail(bpy.context.scene)
            time.sleep(0.3)
            queue.sync(bpy.context.scene)
        queue.sync(bpy.context.scene)
        j = bpy.context.scene.fresing.queue[0]
        assert j.status == "DONE", (j.message, queue.log_tail(bpy.context.scene))
        folder = next(p for p in (d / out).iterdir() if p.is_dir() and p.name.endswith(jid))
        return qdir, sorted(folder.glob("frame_*.png"))
    qdir, mine = run("pc")
    assert not link.goes_there(qdir) and 2 <= len(mine) <= 6, mine
    farm = RF.Farm(d, cards=1, apps={app("").__version__: {
        "package": PKG, "blender": bpy.app.version_string,
        "command": [bpy.app.binary_path, "--background", "--disable-autoexec", "--python",
                    os.path.join(RF.SERVER, "card.py"), "--"]}})
    try:
        os.environ["FRESING_SERVER_FILE"] = farm.state_file(d)
        said = link.hello()
        assert said.get("cards") == 1, said
        qdir, there = run("there")
        assert link.goes_there(qdir) and [p.name for p in mine] == [p.name for p in there]
        for a, b in zip(mine, there):
            assert pixels(a) == pixels(b), a.name
        assert farm.runs() == []
    finally:
        farm.off()


ONLY = sys.argv[sys.argv.index("--") + 2:]        # (by hand: words of the checks to run)
for title, what in (
        ("a film there and back", lambda: film("film")),
        ("stop and go on", lambda: film("stop", stopped, tell={"slow": 0.2})),
        ("a Blender on the server is killed", lambda: film("killed", tell={"die": [5, 1]})),
        ("a Blender on the server hangs", lambda: film("hangs", tell={"hang": 4}, extra=("--quiet", "4"))),
        ("the server is ended and started again", lambda: film("away", server_away, tell={"slow": 0.2})),
        ("the PC's sender is ended and goes on", lambda: film("pc off", pc_off, tell={"slow": 0.2})),
        ("a wrong key", wrong_key),
        ("a real film from the app's queue, the same pixels", real)):
    if not ONLY or any(w in title for w in ONLY):
        check(title, what)
print("SERVER", "FAILED: " + "; ".join(FAILED) if FAILED else "ALL OK", flush=True)
sys.stdout.flush()
if FAILED:
    sys.exit(1)
