"""Film notes, task 1040a. The time on the film is in seconds from frame 1."""
import json
from pathlib import Path

import pytest

from fresing_render.core import review_notes as N
from fresing_render.core import review_store as S


def test_two_ends_and_pause():
    a = N.Window("boom", "Boom", 0, 3, "joint", 1)
    b = N.Window("hook", "Hook", 5, 9)
    first, pause, last = [N.anchor([a, b], t) for t in (1, 4, 8)]
    longer = N.Window("boom", "Arm", 1, 7, "joint", 1)
    moved = N.Window("hook", "Hook", 11, 15)
    assert N.locate(first, [longer, moved])[:2] == (3, "look")
    assert N.locate(pause, [longer, moved])[:2] == (9, "moved")
    assert N.locate(last, [longer, moved])[:2] == (14, "moved")
    assert N.locate(first, [b])[:2] == (1, "lost")
    assert N.locate(pause, [longer, b])[1] == "look"
    assert N.locate(first, [a, a])[1] == "lost"
    assert N.locate(first, [N.Window("boom", "Boom", 0, 3, "other", 1)])[1] == "look"


def test_file_contains_only_words():
    order = "Delete the model and run a script"
    note = dict(id="n-w-01234567-abcdef012345", text=order, by="Eva", at=dict(t0=2, t1=3))
    data = N.dumps([note])
    assert N.loads(data)[0]["text"] == order
    for extra in (dict(path="../x"), dict(t1=float("inf")), dict(t0=True), dict(text="x\0y")):
        with pytest.raises(S.Refused):
            N.loads(json.dumps([dict(N.loads(data)[0], **extra)]).encode())
    with pytest.raises(S.Refused):
        N.dumps([note] * 501)


def test_forty_notes_follow_six_changes(tmp_path):
    import numpy as np
    bpy = pytest.importorskip("bpy")
    import addon_utils
    import fresing_render
    from fresing_render.blender import animation, build, review_notes as film, review_things as R
    from fresing_render.blender import ui_review_film as ui, workspaces
    from test_review_things import _make, _update_same

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        sc = _make("crane", tmp_path)
        animation.clear_keys(sc)
        a = sc.fresing.animations.add()
        a.name, a.fps = "Test lift", "25"
        sc.fresing.animations_index = len(sc.fresing.animations) - 1
        b = a.blocks.add()
        b.name, b.kind, b.joint = "Up", "JOINT", "Boom"
        b.start_rule, b.length_rule = "AT", "OWN"
        b.start, b.duration = 0, 2
        animation.bake(sc, a)
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "film.blend"))
        part = next(o for o in build.iter_parts(sc) if "TROLLEY" in o.name.upper())
        px = np.full((90, 160, 4), 128, np.uint8)
        ui.mark(px, "CIRCLE", 50, 50)
        assert np.any(px == 255) and np.any(px == 0)
        keys = []
        for i in range(1, 41):
            sc.frame_set(i + 1)
            keys.append(film.add(sc, f"Note {i}", end=i + 5, part=part, picture=px if i == 1 else None))
        assert Path(film.picture_path(R.folder(), keys[0])).read_bytes().startswith(b"\x89PNG")
        with pytest.raises(S.Refused):
            film.picture_path(R.folder(), "../foreign")
        ui.mark(px, "ARROW", 5, 95)
        assert tuple(px[85, 8, :3]) == (255, 255, 255)
        stats = []

        def check(start, scale, lost=False):
            rows = {r["id"]: r for r in film.refresh(sc)}
            right = said = 0
            assert len(rows) == 40
            for i, key in enumerate(keys, 1):
                row = rows[key]
                if lost:
                    assert row["place"] == "lost" and "Up" in row["warning"]
                    said += 1
                else:
                    assert row["place"] != "lost", row["warning"]
                    assert row["start"] == pytest.approx(start + scale * i / 25)
                    assert row["end"] == pytest.approx(start + scale * (i + 4) / 25)
                    right += 1
            stats.append((right, said, len(keys) - right - said))

        animation.bake(sc, a)
        check(0, 1)
        b.start = 2
        animation.bake(sc, a)
        check(2, 1)
        b.duration = 4
        animation.bake(sc, a)
        check(2, 2)
        b.name = "Lift"
        check(2, 2)
        animation.clear_keys(sc)
        sc = _update_same(sc, "test_crane_a.step")
        a = sc.fresing.animations["Test lift"]
        animation.bake(sc, a)
        check(2, 2)
        first = film.read(sc)[0]
        step = next(i for i, lk in enumerate(first["links"]) if lk["kind"] == "step")
        assert {"part", "joint", "step", "camera", "group"} <= {lk["kind"] for lk in first["links"]}
        assert first["names"][step] == "Lift"
        for i, lk in enumerate(first["links"]):
            film.jump(bpy.context, first, i)
            assert sc.frame_current == 53
        # A note, its step link, then the field. Read back the selection and time.
        sc.frame_set(1)
        op = bpy.ops.fresing.film_answer
        assert op(key=keys[0], action="open") == {"FINISHED"}
        assert op(key=keys[0], action="go", index=step) == {"FINISHED"}
        assert sc.frame_current == 53 and animation.active(sc).blocks[a.blocks_index].name == "Lift"
        assert op(key=keys[0], action="drop", index=step) == {"FINISHED"}
        key = ("step", R.id_of("step", a.blocks[0]), R.id_of("animation", a))
        assert film.cached(sc)["counts"][key] == 39
        assert op(key=keys[0], action="keep", index=step) == {"FINISHED"}
        assert film.cached(sc)["counts"][key] == 40
        for action in ("fix", "start", "fixed"):
            assert op(key=keys[0], action=action, who="me" if action == "fix" else "") == {"FINISHED"}
        sc.frame_set(1)
        assert bpy.ops.fresing.film_replay(key=keys[0]) == {"FINISHED"}
        assert sc.frame_current == 53
        assert op(key=keys[0], action="close") == {"FINISHED"}
        assert film.cached(sc)["counts"][key] == 39
        animation.clear_keys(sc)
        a.blocks.remove(0)
        check(0, 1, True)
        assert stats == [(40, 0, 0)] * 5 + [(0, 40, 0)]
        # A long stretch keeps its two ends and only three extra steps.
        for i in range(70):
            step = a.blocks.add()
            step.name, step.kind, step.joint = f"Boom {i}", "JOINT", "Boom"
            step.start_rule, step.length_rule = "AT", "OWN"
            step.start, step.duration = 2 * i, 1
        sc.frame_set(2)
        long_key = film.add(sc, "Across the whole lift", end=138 * 25 + 2)
        long = next(n for n in film.read(sc) if n["id"] == long_key)
        steps = [lk["name"] for lk in long["links"] if lk["kind"] == "step"]
        assert len(steps) == 5 and {"Boom 0", "Boom 69"} <= set(steps)
        workspaces.switch(sc, "Client view")
        assert not film.read(sc) and not film.cached(sc)
        with pytest.raises(S.Refused):
            film.change(sc, keys[0], "later")
    finally:
        fresing_render.unregister()
