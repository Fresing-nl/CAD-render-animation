"""Film review through the file operators, including Save, read-only and reopening."""

SECS = 135      # until a run has recorded it (task 1022)
import base64
import json
from pathlib import Path
import shutil

import pytest


def test_colleague_round_trip(tmp_path, monkeypatch):
    bpy = pytest.importorskip("bpy")
    import addon_utils
    import fresing_render
    from fresing_render.blender import project_lock, review_notes as notes, review_page as page, review_things as R
    from fresing_render.core import video_file

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        sc = bpy.context.scene
        a = sc.fresing.animations.add()
        a.name, a.fps, a.tail = "Private name", "25", 0
        sc.fresing.animations_index = 0
        step = a.blocks.add()
        step.start_rule, step.length_rule = "AT", "OWN"
        step.start, step.duration = 0, 12
        project = str(tmp_path / "Kråån.blend")
        bpy.ops.wm.save_as_mainfile(filepath=project)
        stamp = page.film_stamp(sc)
        step.from_angle = .1
        assert stamp != page.film_stamp(sc)
        step.from_angle = 0
        source = tmp_path / "example.mp4"
        shutil.copy(Path(fresing_render.__file__).parent / "data/hmi_720p25.mp4", source)
        path = tmp_path / "film-review.html"
        assert bpy.ops.fresing.film_page(filepath=str(source), width=640) == {"FINISHED"}
        html = path.read_text(encoding="utf-8")
        assert stamp in html and "Private name" not in html and source.name not in html
        copy = tmp_path / "stripped.mp4"
        copy.write_bytes(base64.b64decode(html.split("data:video/mp4;base64,")[1].split('"')[0], validate=True))
        video_file.check(str(copy), 300, 25, (640, 360), sound=False)

        row = dict(text="Check the boom", by="Zoë", when="2027-01-02T10:00:00Z",
                   t0=.4, t1=.4, stamp="a"*64, arrow=[.5, .4, .1, .2])
        file = tmp_path / "Zoë.frnotes"
        file.write_text(json.dumps(dict(version=1, film=stamp, notes=[row])), encoding="utf-8")
        for _ in range(2):
            assert bpy.ops.fresing.film_take(filepath=str(file)) == {"FINISHED"}
        note, = notes.read(sc)
        assert note["by"] == row["by"] and note["arrow"] == row["arrow"]
        assert note["start"] == pytest.approx(.4)
        key = note["id"]
        notes.change(sc, key, "ignore", reason="By design")
        notes.add(sc, "Private note")
        reply = tmp_path / "reply.franswers"
        assert bpy.ops.fresing.film_reply(filepath=str(reply), key=key) == {"FINISHED"}
        result = json.loads(reply.read_bytes())
        assert len(result["answers"]) == 1 and "By design" in result["answers"][0]["answer"]
        assert "Private" not in reply.read_text(encoding="utf-8")
        bpy.ops.wm.open_mainfile(filepath=project)
        sc = bpy.context.scene
        n = next(n for n in notes.read(sc) if n["id"] == key)
        assert n["film"] and n["place"] == "ok" and page.film_stamp(sc) == stamp
        notes.jump(bpy.context, n)
        assert sc.frame_current == 11

        owner_file = Path(R.store(sc).my_file)
        before = owner_file.read_bytes()
        monkeypatch.setattr(project_lock, "read_only_note", lambda: "Read-only")
        monkeypatch.setattr(R, "who", lambda: dict(id="w-0123456789ab", name="Peer"))
        other = notes.add(sc, "One more")
        assert owner_file.read_bytes() == before
        assert next(n for n in notes.read(sc) if n["id"] == other)["by"] == "Peer"
    finally:
        fresing_render.unregister()
