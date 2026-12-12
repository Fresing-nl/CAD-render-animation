"""Assembly instructions (task 0534) in Blender as a Python module, on the spindle unit (``test_sequence.step``) taken
apart realistically: the steps read from the take-apart, the pictures (earlier parts placed, the new ones a short way
off, later ones hidden), the PDF, and everything put back afterwards. The pure parts: ``tests/test_instructions_core.py``
and ``tests/test_instructions_steps_0534.py``."""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import instructions as BI, ops_import, ops_instructions, xviews  # noqa: E402
from fresing_render.core import instructions as I  # noqa: E402

HERE = os.path.dirname(__file__)
SEQ = os.path.join(HERE, "data", "test_sequence.step")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


@pytest.fixture(scope="module")
def sc():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    s = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=SEQ, quality="draft") == {"FINISHED"}
    unit = next(o for o in s.objects if o.get("fr_name") == "SPINDLE.UNIT")
    v = s.fresing.exploded_views.add()
    v.name, v.target, v.kind, v.spread = "Take apart", unit["fr_uid"], "REALISTIC", 1.0
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    s.collection.objects.link(cam)
    d = Vector((1.0, -1.3, 0.9)).normalized()
    cam.matrix_world = (-d).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    s.camera = cam
    return s


def state(s):
    return {o.name: (tuple(tuple(r) for r in o.matrix_basis), o.hide_render) for o in s.objects}


def test_steps_follow_the_take_apart(sc):
    steps, rd = BI.steps_of(sc, sc.fresing.exploded_views[0])
    assert len(steps) == 7
    assert steps[0].title.startswith("Start with")
    assert steps[5].title == "Fit COVER and fasten"
    names = {ln.name: ln.count for ln in steps[5].lines}
    assert names.get("ISO 4762 M8x30") == 4
    assert BI.no_order_words(None)


def test_the_form_tells_steps_and_pictures(sc):
    n, pieces, words = ops_instructions.summary(sc, "Take apart")
    assert n == 7 and pieces == 12 and words == "7 steps · 8 pictures"


def test_pictures_and_pdf_and_everything_put_back(sc, tmp_path):
    before = state(sc)
    path = BI.make(sc, {"view": "Take apart", "camera": "Cam", "quality": "draft", "per_page": 1,
                        "balloons": True, "scale": 0.15, "samples": 2}, str(tmp_path))
    assert os.path.isfile(path) and path.endswith(".pdf")
    assert BI.LAST["pictures"] == 8 and BI.LAST["steps"] == 7
    pngs = sorted(f for f in os.listdir(BI.LAST["folder"]) if f.endswith(".png"))
    assert pngs[0] == "assembly.png" and len(pngs) == 8
    assert len(BI.LAST["balloons"].get(6, [])) == 2
    assert state(sc) == before
    assert sc.camera.name == "Cam"
    assert not [o for o in sc.objects if o.get("fr_instructions")]


def test_a_view_that_is_not_realistic_is_refused(sc, tmp_path):
    v = sc.fresing.exploded_views.add()
    v.name, v.target, v.kind = "Spread", sc.fresing.exploded_views[0].target, "LEVELS"
    try:
        with pytest.raises(RuntimeError):
            BI.make(sc, {"view": "Spread"}, str(tmp_path))
    finally:
        sc.fresing.exploded_views.remove(len(sc.fresing.exploded_views) - 1)


def test_a_view_shown_before_stands_the_same_afterwards(sc, tmp_path):
    xviews.show(sc, 0.5, sc.fresing.exploded_views[0])
    before = state(sc)
    shown = xviews.shown_view(sc)
    BI.make(sc, {"view": "Take apart", "quality": "draft", "scale": 0.1, "samples": 1, "balloons": False},
            str(tmp_path))
    assert state(sc) == before
    after = xviews.shown_view(sc)
    assert (after is None) == (shown is None) and (after is None or abs(after[1] - shown[1]) < 1e-9)
    xviews.reset(sc)


def test_each_picture_places_new_and_hides_as_its_step_says(sc):
    view = sc.fresing.exploded_views[0]
    steps, rd = BI.steps_of(sc, view)
    cad = {o.name: o.matrix_basis.copy() for o in sc.objects}
    with BI.Picture(sc, rd, None) as pic:
        for k in (1, 4, 6):
            BI.place_step(pic, steps, k)
            for puid, word in I.state_at(steps, k).items():
                for ob in rd.objects[puid]:
                    assert ob.hide_render == (word == "hidden"), (k, ob.name, word)
                for mu in rd.members.get(puid, ()):
                    ob = rd.mdl.by_uid[mu]
                    moved = any(abs(a - b) > 1e-6 for r1, r2 in zip(ob.matrix_basis, cad[ob.name]) for a, b in zip(r1, r2))
                    if word == "placed":
                        assert not moved, (k, ob.name)
                    elif word == "new" and rd.plan.get(mu) is not None and rd.plan[mu][0].length > 1e-6:
                        assert moved, (k, ob.name)
        assert sc.camera is pic.cam and pic.cam.get("fr_instructions")
    assert not [o for o in sc.objects if o.get("fr_instructions")]


def test_the_queue_job_makes_the_pdf(sc, tmp_path):
    from fresing_render.blender import queue
    view = sc.fresing.exploded_views[0]
    steps, _rd = BI.steps_of(sc, view)
    data = {"view": view.name, "camera": "Cam", "per_page": 2, "balloons": True, "paper": "A3",
            "steps": I.to_data(steps), "samples": 1}
    job = queue.add_job(sc, "INSTRUCTIONS", quality="draft", extra=data)
    try:
        d = queue._job_dict(sc, job)
        assert d["kind"] == "INSTRUCTIONS" and d["instructions"]["view"] == view.name
        assert job.label == "Assembly instructions: Take apart"
        d.update(out_dir=str(tmp_path), scale=0.1)
        seen = []
        path, words = queue.run_job(sc, d, lambda pct, msg: seen.append(msg), lambda: False)
        assert os.path.isfile(path) and "7 steps" in words
        assert BI.LAST["pictures"] == 8 and seen
    finally:
        sc.fresing.queue.remove(len(sc.fresing.queue) - 1)
