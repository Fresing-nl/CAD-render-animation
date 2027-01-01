"""1013f. Start with a real queue copy and check what the receiver actually gets."""

SECS = 16      # until a run has recorded it (task 1022)

import json
from pathlib import Path

import pytest

import render_farm as RF
from test_render_server_break import app  # noqa: F401
from test_render_server_0945 import place  # noqa: F401
from test_server_0990b import started

SPLIT_FROM = "test_render_server"


def snapshot(app, place, tmp_path, jobs):
    q = RF.make_queue(tmp_path, jobs=jobs)
    blend = json.loads((Path(q) / "queue.json").read_text())["blend"]
    app.queue.save_copy(app.bpy.context.scene, blend)
    Path(blend + ".outside.json").write_text(json.dumps(app.link.outside(blend)))
    return q


def test_print_logo_stays_here_even_on_a_real_send(app, place, tmp_path):
    printing = app.bpy.context.scene.fresing.printing
    logo = tmp_path / "other-print.png"
    logo.write_bytes(RF.png(93))
    printing.base, printing.logo = False, str(logo)
    q = snapshot(app, place, tmp_path, [{"kind": "STILL"}])
    run = started(place, q)
    assert not [p for p in (run / "files").rglob("*") if p.is_file() and p.read_bytes() == logo.read_bytes()]
    assert logo.name not in (run / "manifest.json").read_text()


def inputs(app, tmp, *jobs):
    from fresing_render.server import sender
    rows = sender.for_jobs(app.link.outside(str(tmp / "copy.blend")), jobs)
    return {Path(f).name for r in rows["files"] for f in r["files"]} | {Path(r["full"]).name for r in rows["cache"]}


def make(tmp, name):
    f = tmp / name
    f.write_bytes(RF.png(70))
    return str(f)


def test_same_copy_different_jobs(app, tmp_path):
    s = app.bpy.context.scene.fresing
    s["brand_logo"], s["brand_font"] = make(tmp_path, "own.png"), make(tmp_path, "own.ttf")
    s.printing.base, s.printing.logo = True, make(tmp_path, "print.png")
    s["step_file"] = make(tmp_path, "source.step")
    s["light_hdri_path"] = make(tmp_path, "off.hdr")
    for name in ("One", "Two"):
        sh = s.shots.add()
        sh.name = name
        sh.world = json.dumps({"background": "HDRI", "hdri_path": make(tmp_path, name + ".hdr")})
        a = s.animations.add()
        a.name = a.start_shot = name
        a.music_on, a.music_file = True, make(tmp_path, name + ".wav")
        for enabled in (False, True):
            card = a.cards.add()
            card.enabled, card.path = enabled, make(tmp_path, name + str(enabled) + ".png")
    a.fin_logo = "BL"
    film = dict(kind="ANIMATION", animation="Two")
    still = dict(kind="STILL", shot="One")
    assert inputs(app, tmp_path, still) == {"One.hdr"}
    assert inputs(app, tmp_path, dict(film, kind="TEST")) == {"Two.hdr", "own.ttf", "own.png"}
    assert inputs(app, tmp_path, film, still) == {"Two.hdr", "own.ttf", "own.png", "Two.wav", "TwoTrue.png", "One.hdr"}
    a.music_on = False
    assert "Two.wav" not in inputs(app, tmp_path, film)
    a.fin_logo = "NONE"
    a.video = "PNG"
    assert inputs(app, tmp_path, film) == {"Two.hdr"}
    s.wm_kind = "KIT_LOGO"
    assert inputs(app, tmp_path, dict(film, watermark=True)) == {"Two.hdr"}
    a.video = "MP4"
    assert inputs(app, tmp_path, dict(film, kind="TEST")) == {"Two.hdr"}
    assert inputs(app, tmp_path, dict(still, watermark=True)) == {"One.hdr", "own.ttf", "own.png"}
    s.still_logo = "TR"
    assert inputs(app, tmp_path, still) == {"One.hdr", "own.ttf", "own.png"}


def test_milling_and_hidden_frame(app, tmp_path):
    from fresing_render.blender import gcode
    s = app.bpy.context.scene.fresing
    a = s.animations.add()
    a.name = "Cut"
    b = a.blocks.add()
    b.kind = "GCODE"
    b["gcode_file"] = make(tmp_path, "part.nc")
    b[gcode.PROGRAM_ABS] = make(tmp_path, "old.nc")
    s.cnc["tool_table"] = str(tmp_path / "missing.csv")
    s.cnc[gcode.TABLE_ABS] = make(tmp_path, "tools.csv")
    shot = s.shots.add()
    shot.name, shot[app.queue.SHOT_FILM] = "Frame", "Cut"
    assert inputs(app, tmp_path, dict(kind="STILL")) == set()
    assert inputs(app, tmp_path, dict(kind="STILL", shot="Frame")) == {"part.nc", "tools.csv"}
    test = dict(kind="TEST", animation="Cut")
    assert inputs(app, tmp_path, test) == {"part.nc", "tools.csv"}
    b.enabled = False
    assert inputs(app, tmp_path, test) == set()


def test_only_the_liquid_bake_has_a_second_file(app, tmp_path, monkeypatch):
    from fresing_render.blender import liquid
    sc = app.bpy.context.scene
    sc[liquid.CACHE_PROP] = make(tmp_path, "flow.bin")
    make(tmp_path, "flow.bin.beds.npz")
    make(tmp_path, "sky.hdr.beds.npz")
    sc.fresing.lighting = "HDRI"
    sc.fresing["light_hdri_path"] = make(tmp_path, "sky.hdr")
    assert inputs(app, tmp_path, dict(kind="INSTRUCTIONS")) == {"sky.hdr"}
    monkeypatch.setattr(liquid, "asked", lambda sc: True)
    assert inputs(app, tmp_path, dict(kind="STILL")) == {"flow.bin", "flow.bin.beds.npz", "sky.hdr"}


def test_sender_drops_skipped_jobs_and_unrelated_missing_files(app, place, tmp_path):
    s = app.bpy.context.scene.fresing
    a = s.animations.add()
    a.name = "A"
    a.music_file, a.music_on = make(tmp_path, "music.wav"), True
    q = snapshot(app, place, tmp_path, [{"kind": "STILL"}, {"id": "job2"}])
    (Path(q) / "skip_job2").touch()
    Path(a.music_file).unlink()
    run = started(place, q)
    m = json.loads((run / "manifest.json").read_text())
    assert len(m["files"]) == 1 and [j["id"] for j in m["jobs"]] == ["job1"]


@pytest.mark.parametrize("send", [True, False])
def test_review_blocks_file_transfer_until_send(tmp_path, place, send):
    import os
    import subprocess
    import sys
    from fresing_render.server import sender

    image = Path(make(tmp_path, "texture é.png"))
    q = Path(RF.make_queue(tmp_path, files=[image, image]))
    film = tmp_path / "out" / "test_job1"
    film.mkdir(parents=True)
    (film / "fingerprint.txt").write_text("a" * 64)
    old = make(film, "frame_0001.png")
    make(film, "other.png")
    ticket = "review1013"
    path = q / (ticket + ".review")
    p = subprocess.Popen([sys.executable, sender.__file__, str(q), place.state, str(os.getpid()), ticket])
    try:
        RF.until(lambda: path.is_file() or p.poll() is not None, 10)
        before = json.loads(path.read_text())
        assert before["files"] == {str(f): f.stat().st_size for f in (q / "p é.blend", image)}
        assert before["earlier"] == {old: Path(old).stat().st_size}
        assert before["bytes"] == sum(before["files"].values()) + Path(old).stat().st_size
        assert place.farm.keys["anna"] not in path.read_text()
        assert not place.farm.runs() and not (q / sender.RUN).exists()
        assert not list(Path(place.farm.root).rglob("parts/*"))
        assert sender.write_json(str(path) + ".answer", send)
        assert p.wait(30) == 0
        assert not path.exists() and not Path(str(path) + ".answer").exists()
        assert (q / sender.RUN).exists() == send
        assert RF.job(str(q))["status"] == ("DONE" if send else "WAITING")
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()


def test_changed_file_is_not_sent_under_the_old_name(tmp_path, place, monkeypatch):
    from fresing_render.server import sender
    image = Path(make(tmp_path, "texture.png"))
    q = RF.make_queue(tmp_path, files=[image])
    proc = sender.Sender(q, place.state)
    changed = b"x" * image.stat().st_size

    def replace_before_send():
        assert proc.sizes[str(image)] == len(changed)
        image.write_bytes(changed)
        return True

    monkeypatch.setattr(proc, "confirm", replace_before_send)
    proc.run()
    assert RF.job(q)["status"] == "FAILED" and "file changed" in RF.job(q)["message"]
    assert not place.farm.runs()
    assert all(p.read_bytes() != changed for p in Path(place.farm.root).rglob("parts/*"))


def test_no_start_from_an_old_unfiltered_list(tmp_path, place):
    from fresing_render.server import sender
    q = RF.make_queue(tmp_path, files=[make(tmp_path, "old-logo.png")])
    file = next(Path(q).glob("*.outside.json"))
    rows = json.loads(file.read_text())
    del rows["inputs"]
    file.write_text(json.dumps(rows))
    proc = sender.Sender(q, place.state)
    m, where = proc.gather()
    assert not m["jobs"] and not where and "add the job again" in RF.job(q)["message"]


def test_review_pages_keep_the_end_of_each_name_and_size(app):
    names = {f"C:\\folder é\\{'n' * 122} {i}.png": i for i in range(50)}
    pages = app.link._pages(names, {"early.png": 12345})
    assert len(pages) > 1 and all(len(p) <= 12 for p in pages)
    shown = []
    for page in pages:
        for group, text, size in page:
            if group:
                shown.append([group, "", size])
            shown[-1][1] += text
    assert shown == [["Send", n, f"{s:,} bytes"] for n, s in names.items()] + [["If needed", "early.png", "12,345 bytes"]]
    props = app.bpy.ops.fresing.server_files.get_rna_type().properties
    assert props["ticket"].is_skip_save and props["page"].default == 1


def test_blender_inputs_are_for_this_scene_and_frame(app, tmp_path):
    from test_render_server_0945 import row, shown
    bpy = app.bpy
    sc = bpy.context.scene
    sc.frame_end = 3
    sc.frame_set(2)
    bpy.ops.mesh.primitive_cube_add()
    obj = bpy.context.object
    image = row(app, tmp_path, (1, 2, 3, 4))
    node = shown(app, image)
    mat = next(m for m in bpy.data.materials if m.node_tree == node.id_data)
    obj.data.materials.append(mat)
    for name in ("unused", "packed", "texture", "other-scene", "tiles.1001", "sky"):
        im = bpy.data.images.load(make(tmp_path, name + ".png"))
        if name == "unused":
            im.use_fake_user = True
            continue
        if name == "packed":
            im.pack()
        if name == "tiles.1001":
            make(tmp_path, "tiles.1002.png")
            im.source = "TILED"
            im.filepath_raw = str(tmp_path / "tiles.<UDIM>.png")
        tree = mat.node_tree
        if name == "other-scene":
            other = bpy.data.scenes.new("Other")
            other.world = bpy.data.worlds.new("Other sky")
            tree = other.world.node_tree
        if name == "sky":
            sc.world = bpy.data.worlds.new("Sky")
            tree = sc.world.node_tree
            sc.fresing.background = "HDRI"
            sc.fresing["hdri_path"] = im.filepath
            tree = sc.world.node_tree
        tree.nodes.new("ShaderNodeTexImage").image = im
    shot = sc.fresing.shots.add()
    shot.name, shot.world = "White", '{"background":"COLOR","lighting":"PRODUCT"}'
    shot[app.queue.SHOT_FRAME] = 3
    common = {"img0001.png", "tiles.1001.png", "tiles.1002.png", "texture.png"}
    assert inputs(app, tmp_path, dict(kind="STILL")) == common | {"img0002.png", "sky.png"}
    assert inputs(app, tmp_path, dict(kind="STILL", shot="White")) == common | {"img0003.png"}
    assert inputs(app, tmp_path, dict(kind="STILL"), dict(kind="STILL", shot="White")) == common | {
        "img0002.png", "img0003.png", "sky.png"}


def test_screen_beside_project_is_remapped(app, tmp_path, monkeypatch):
    from fresing_render.blender import screens
    bpy = app.bpy
    bpy.ops.mesh.primitive_cube_add()
    item = bpy.context.object.data.fresing_screens.add()
    item.video_beside = make(tmp_path, "screen.mp4")
    (tmp_path / "run").mkdir()
    dest = make(tmp_path / "run", "movie.mp4")
    assert inputs(app, tmp_path, dict(kind="STILL")) == {"screen.mp4"}
    monkeypatch.setenv("FRESING_BRAND_KITS_DIR", str(tmp_path / "kit"))
    app.link.put_paths({"home": str(tmp_path), "said": {item.video_beside: "movie.mp4"}, "full": {}},
                       str(tmp_path / "run"))
    assert screens.video_path(item) == dest


def test_stand_kit_files_only_for_the_saved_stand(app, tmp_path, monkeypatch):
    from fresing_render.core import brand
    folder = str(tmp_path / "kits")
    monkeypatch.setenv("FRESING_BRAND_KITS_DIR", folder)
    kit = brand.BrandKit(name="Acme", font=make(tmp_path, "letters.ttf"))
    brand.save_kit(folder, kit, make(tmp_path, "sign.png"))
    sc = app.bpy.context.scene
    sh = sc.fresing.shots.add()
    sh.name, sh.world = "Stand", '{"background":"SHOWROOM","env_stand_kit":"Acme"}'
    assert not inputs(app, tmp_path, dict(kind="STILL"))
    got = inputs(app, tmp_path, dict(kind="STILL", shot="Stand"))
    assert len(got) == 3 and {Path(n).suffix for n in got} == {".ttf", ".json", ".png"}


def test_piece_without_cards_but_email_keeps_them(app, tmp_path):
    a = app.bpy.context.scene.fresing.animations.add()
    a.name = "A"
    a.music_on, a.music_file = True, make(tmp_path, "music.wav")
    a.cards.add().path = make(tmp_path, "card.png")
    job = dict(kind="ANIMATION", animation="A", piece=[5, 6])
    assert not inputs(app, tmp_path, job)
    a["fr_email"] = True
    assert inputs(app, tmp_path, job) == {"music.wav", "card.png"}


def test_saved_sea_after_switching_back_to_low(app, tmp_path):
    from fresing_render.blender import sea_detail, sea_settings, states
    sc = app.bpy.context.scene
    s = sc.fresing
    with sea_detail.cache_in(str(tmp_path / "sea")), sea_settings.quiet():
        sea_settings.apply_type(sc, "NORTH_SEA")
        s.sea.quality = "MEDIUM"
        plan = sea_detail.plan_of(sc)
        folder = Path(sea_detail.folder(sc, plan, make=True))
        folder.mkdir(parents=True)
        (folder / "bake.json").write_text(json.dumps(dict(done=True, key=plan.key, frames=plan.frames)))
        for tile in range(2):
            make(folder, sea_detail.D.FILE.format(tile=tile, frame=plan.frames))
        needed = {p.name for p in folder.iterdir()}
        make(folder, "extra.txt")
        shot = s.shots.add()
        shot.name = "Detailed"
        shot.world = json.dumps(dict(states.sea_data(s), background="SEA"))
        s.sea.quality = "LOW"
        assert not inputs(app, tmp_path, dict(kind="STILL"))
        assert inputs(app, tmp_path, dict(kind="STILL", shot="Detailed")) == needed


def test_only_the_window_showing_this_run_can_answer(tmp_path, monkeypatch):
    """Drive the timer and both dialog callbacks with a window stand-in. The real clicks are in ui_test_server."""
    import os
    from contextlib import nullcontext
    from types import SimpleNamespace as NS
    pytest.importorskip("bpy")
    from fresing_render.blender import server_link as link
    from fresing_render.server import sender

    callbacks = []
    timers = NS(register=lambda fn, **kw: callbacks.append(fn))
    window = object()
    wm = NS(windows=[window], invoke_props_dialog=lambda op, **kw: {"RUNNING_MODAL"})
    context = NS(window=window, window_manager=wm, temp_override=lambda window: nullcontext())
    op = link.FRESING_OT_server_files
    shown = []

    def show(mode, ticket):
        assert mode == "INVOKE_DEFAULT"
        dialog = NS(ticket=ticket)
        dialog._answer = lambda ok: op._answer(dialog, ok)
        shown.append(dialog)
        return op.invoke(dialog, context, None)

    monkeypatch.setattr(link, "_program", lambda: ["sender"])
    monkeypatch.setattr(link, "state_path", lambda: "settings")
    monkeypatch.setattr(link, "bpy", NS(context=context, app=NS(background=False, timers=timers),
                                       ops=NS(fresing=NS(server_files=show))))
    monkeypatch.setattr(link, "is_on", lambda: True)
    assert link.queue_keys(ending=True) == {}
    paths = []
    for _ in range(2):
        *_, pid, ticket = link.command(str(tmp_path))
        assert int(pid) == os.getpid()
        poll = callbacks.pop()
        assert poll() > 0
        path = tmp_path / (ticket + ".review")
        paths.append(str(path) + ".answer")
        assert sender.write_json(str(path), {"files": {ticket: 20}, "earlier": {}})
        assert poll() is None
        assert shown[-1]._pages == [[("Send", ticket, "20 bytes")]]
    assert op.execute(NS(ticket=shown[1].ticket), context) == {"CANCELLED"}
    op.cancel(shown[0], context)
    assert sender.read_json(paths[0], None) is False and not Path(paths[1]).exists()
    assert op.execute(shown[1], context) == {"FINISHED"}
    assert sender.read_json(paths[1], None) is True
    assert op.execute(shown[0], context) == {"CANCELLED"}
