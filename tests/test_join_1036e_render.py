"""1036e – Render image, the film worker and the project copy used outside Blender."""

SECS = 21      # until a run has recorded it (task 1022)

import pytest

from test_join_1036e import bpy, close_up, scene  # noqa: F401


def test_picture_and_shared_film_clean_up_both_switches(scene, monkeypatch, tmp_path):
    import addon_utils
    from fresing_render.blender import materials, queue, render, round_edges, surroundings

    addon_utils.enable("cycles", default_set=True)
    s = scene.fresing
    s.round_edges, s.use_gpu = True, False
    ob = surroundings.add_prop(scene, "TOOL_TROLLEY")
    ob.fresing_detail = "CLOSE"
    mat = materials.ensure_material("Paint", "paint_satin", "RAL 2004")
    bpy.ops.mesh.primitive_cube_add(size=.1, location=(1, 0, 0))
    bpy.context.object.data.materials.append(mat)
    assert bpy.ops.fresing.camera_add() == {"FINISHED"}
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    anim = s.animations[s.animations_index]
    step = anim.blocks.add()
    step.kind, step.start, step.duration = "CAMERA", 0.0, 1.0
    anim.fps, anim.out_resolution, anim.video = "24", "preview", "PNG"

    def stop(sc):
        assert mat.get(round_edges.MARK) and close_up.forms()
        raise RuntimeError("cancel here")

    # An error after both effects are prepared happens before the frame writer runs.
    with monkeypatch.context() as preparing:
        preparing.setattr(render, "output_path", lambda *args, **kwargs: stop(scene))
        with pytest.raises(RuntimeError, match="cancel here"):
            render.prepare_still(scene, s, "final")
    assert not close_up.forms() and round_edges.MARK not in mat

    monkeypatch.setattr(render, "write_frame", stop)
    with pytest.raises(RuntimeError, match="cancel here"):
        render.render_still(scene, s, "final", str(tmp_path / "still.png"))
    assert not close_up.forms() and round_edges.MARK not in mat

    job = dict(id="j", animation=anim.name, kind="ANIMATION", quality="final", camera="", shot="", scale=0.1,
               label="", piece=[1, 3], watermark=False, out_dir=str(tmp_path))
    with pytest.raises(RuntimeError, match="cancel here"):
        queue._film(scene, job, lambda *args: None, lambda: False)
    assert not close_up.forms() and round_edges.MARK not in mat

    # A tiny estimate drops the edge nodes before the full-size time test starts.
    from fresing_render.blender import estimate

    def measured(*args, **kwargs):
        round_edges.off()

    monkeypatch.setattr(estimate, "measure", measured)
    with pytest.raises(RuntimeError, match="cancel here"):
        queue.time_test(scene, job, lambda *args: None, lambda: False)
    assert not close_up.forms() and round_edges.MARK not in mat

    # A clipboard library write has no save_pre. It mustn't take either temporary effect.
    from fresing_render.blender import build, clip_file
    ob[build.PROP_UID] = "test prop"
    close_up.still(scene)
    round_edges.for_quality(scene, "final")
    assert close_up.forms() and mat.get(round_edges.MARK)
    assert not clip_file.write(scene, [ob], where=str(tmp_path), lazy=False)
    assert not close_up.forms() and round_edges.MARK not in mat
