"""1013f. Start with a real queue copy and check what the receiver actually gets."""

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
    a.video = "PNG"
    assert inputs(app, tmp_path, film) == {"Two.hdr"}
    s.wm_kind = "KIT_LOGO"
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


def test_only_the_bakes_and_their_own_files(app, tmp_path, monkeypatch):
    from types import SimpleNamespace
    from fresing_render.blender import liquid, sea_detail
    sc = app.bpy.context.scene
    sc[liquid.CACHE_PROP] = make(tmp_path, "flow.bin")
    make(tmp_path, "flow.bin.beds.npz")
    make(tmp_path, "sky.hdr.beds.npz")
    sc.fresing.lighting = "HDRI"
    sc.fresing["light_hdri_path"] = make(tmp_path, "sky.hdr")
    assert inputs(app, tmp_path, dict(kind="INSTRUCTIONS")) == {"sky.hdr"}
    monkeypatch.setattr(liquid, "asked", lambda sc: True)
    folder = tmp_path / "sea" / "key"
    folder.mkdir(parents=True)
    for name in ("bake.json", "t0_0001.exr", "t1_0001.exr", "extra.txt"):
        make(folder, name)
    monkeypatch.setattr(sea_detail, "in_use", lambda sc: (SimpleNamespace(frames=1), str(folder)))
    sh = sc.fresing.shots.add()
    sh.name, sh.world = "Sea", '{"background": "SEA"}'
    assert inputs(app, tmp_path, dict(kind="STILL", shot="Sea")) == {
        "flow.bin", "flow.bin.beds.npz", "bake.json", "t0_0001.exr", "t1_0001.exr"}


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
