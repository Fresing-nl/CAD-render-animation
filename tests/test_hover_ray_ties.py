"""Task 0561: the hover's box ray (task 0475) against Blender's whole-scene ray where they may part – two parts' faces at
the same distance (a tie: the hover takes the smaller part, the same one every time), rays that graze a part's box
(never skipped), and the PC check's comparison (``stress.hover_same``: same / tie / edge / differ)."""

import math
import random

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import hover  # noqa: E402
from fresing_render.pccheck.stress import hover_same  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def dg():
    return bpy.context.evaluated_depsgraph_get()


def cube(name, size, location, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location, rotation=rotation)
    ob = bpy.context.object
    ob.name = name
    ob.scale = size
    bpy.context.view_layer.update()
    return ob


def boxes_ray(sc, o, d):
    depsgraph = dg()
    hover.stale()
    idx = hover.box_index(sc, depsgraph, build_now=True)
    assert idx is not None
    res = idx.ray(depsgraph, o, d)
    assert res is not None
    return res


def test_a_tie_takes_the_smaller_part_whatever_the_names_and_order(scene):
    # a bolt head flush on a plate: both top faces at z = 0.01
    plate = cube("A plate", (2.0, 2.0, 0.02), (0, 0, 0))
    head = cube("Z bolt head", (0.03, 0.03, 0.02), (0.3, 0.2, 0))
    o, d = Vector((0.3, 0.2, 5.0)), Vector((0, 0, -1))
    for _k in range(3):
        res = boxes_ray(scene, o, d)
        assert res[0] and res[4] is head                       # the small part, though its name sorts last
        assert abs(res[1].z - 0.01) < 1e-6
    plate.name, head.name = "Z plate", "A bolt head"           # other names: still the small one
    assert boxes_ray(scene, o, d)[4] is head
    a = scene.ray_cast(dg(), o, d)
    verdict, text = hover_same(a, boxes_ray(scene, o, d), o, d)
    assert verdict in ("same", "tie")
    if verdict == "tie":
        assert "Z plate" in text and "A bolt head" in text and "mm apart" in text


def test_two_equal_parts_on_the_same_face_take_the_first_name(scene):
    cube("Grating B", (1.0, 1.0, 0.03), (0, 0, 0))
    a = cube("Grating A", (1.0, 1.0, 0.03), (0, 0, 0))         # two copies in the same place
    res = boxes_ray(scene, Vector((0.1, 0.1, 3.0)), Vector((0, 0, -1)))
    assert res[4] is a


def test_a_hit_just_behind_is_not_a_tie(scene):
    near = cube("Big near", (2.0, 2.0, 0.02), (0, 0, 0))
    cube("Small far", (0.03, 0.03, 0.02), (0, 0, -0.001))      # its top 1 mm under the plate's: no tie
    res = boxes_ray(scene, Vector((0, 0, 5.0)), Vector((0, 0, -1)))
    assert res[4] is near


def test_rays_grazing_a_box_never_skip_the_part(scene):
    """Turned, scaled parts far from the origin (float32 matrices), rays aimed at their corners, edges and faces from
    every side, a hair inside: whenever Blender's ray hits the part, the part's box is crossed and the boxes' answer is
    the same part, or Blender's own ray a few micrometres aside agrees with it."""
    rnd = random.Random(561)
    obs = []
    for k in range(6):
        loc = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 10 ** rnd.uniform(0, 3)
        rot = (rnd.uniform(0, math.pi), rnd.uniform(0, math.pi), rnd.uniform(0, math.pi))
        obs.append(cube(f"Part {k}", (rnd.uniform(0.01, 3), rnd.uniform(0.01, 3), rnd.uniform(0.01, 3)), loc, rot))
    depsgraph = dg()
    hover.stale()
    idx = hover.box_index(scene, depsgraph, build_now=True)
    pos = {ob.name: i for i, ob in enumerate(idx.objs)}
    hits = 0
    for _n in range(1500):
        ob = rnd.choice(obs)
        mw = ob.matrix_world
        # a point on a corner, an edge or a face of the cube, pulled a hair inside
        local = Vector([rnd.choice((-0.5, 0.5)) if rnd.random() < 0.7 else rnd.uniform(-0.5, 0.5) for _a in range(3)])
        local *= 1.0 - 1e-6
        p = mw @ local
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        o = p - d * rnd.uniform(1.0, 30.0)
        a = scene.ray_cast(depsgraph, o, d)
        if not a[0]:
            continue
        hits += 1
        an = getattr(a[4], "original", a[4]).name
        ids = set(idx.boxes.crossing(o, d)[0].tolist())
        assert pos[an] in ids, ("missed box", an, tuple(o), tuple(d))
        b = idx.ray(depsgraph, o, d)
        verdict, text = hover_same(a, b, o, d, again=lambda o2, d2: scene.ray_cast(depsgraph, o2, d2))
        if b[0] and b[4].name == an:
            continue        # the same part: a micrometre from its edge the far face may answer (float32 points)
        assert verdict != "differ", (text, tuple(o), tuple(d))
    assert hits > 300


def test_the_check_names_a_part_the_boxes_skipped(scene):
    front = cube("Front plate", (1.0, 1.0, 0.02), (0, 0, 1.0))
    back = cube("Back plate", (1.0, 1.0, 0.02), (0, 0, 0))
    o, d = Vector((0, 0, 5.0)), Vector((0, 0, -1))
    a = scene.ray_cast(dg(), o, d)
    assert a[4].original is front if hasattr(a[4], "original") else a[4] is front
    skipped = (True, Vector((0, 0, 0.01)), Vector((0, 0, 1)), 0, back, Matrix())   # as if the front box were missed
    verdict, text = hover_same(a, skipped, o, d, again=lambda o2, d2: scene.ray_cast(dg(), o2, d2))
    assert verdict == "differ"
    assert text == "Blender Front plate at 3.9900 m, the boxes Back plate at 4.9900 m, 1000.00 mm apart"
    verdict, text = hover_same(a, (False, Vector(), Vector(), -1, None, None), o, d)
    assert verdict == "differ" and text == "Blender Front plate at 3.9900 m, the boxes nothing"
    assert hover_same(a, boxes_ray(scene, o, d), o, d)[0] == "same"


# ---------------------------------------------------------------------------
# task 0707 (0668 area D rows 1–3)
# ---------------------------------------------------------------------------

def _part(ob):
    from fresing_render.blender import build
    ob[build.PROP_KIND] = "part"
    ob[build.PROP_NAME] = ob.name
    return ob


@pytest.mark.parametrize("names", [("A big", "Z small"), ("Z big", "A small")])
def test_the_first_ray_after_a_change_keeps_the_tie_rule(scene, names):
    """0668 D 3: the first ray after a change went to Blender's whole-scene ray, which took the other one of two flush
    parts than the boxes' tie rule (the smaller part). Both name orders, with and without earlier boxes."""
    big = cube(names[0], (2.0, 2.0, 2.0), (0.0, 5.0, 0.0))        # front face at y = 4
    small = cube(names[1], (0.5, 0.5, 0.5), (0.0, 4.25, 0.0))      # front face at y = 4 too: a bolt head on a plate
    o, d = Vector((0.05, 0, 0.07)), Vector((0, 1, 0))
    for earlier_boxes in (False, True):
        if earlier_boxes:
            hover.box_index(scene, dg(), build_now=True)
        hover.stale()
        hover._B["seen"] = None
        first = hover.ray(scene, dg(), o, d)                       # Blender's ray (the boxes are stale)
        second = hover.ray(scene, dg(), o, d)                      # the boxes
        assert first[0] and second[0]
        assert first[4] is small and second[4] is small, (first[4].name, second[4].name, big.name)
        assert abs(first[1].y - 4.0) < 1e-5


def test_the_first_ray_after_a_change_is_blenders_where_there_is_no_tie(scene):
    """The fallback's tie look never changes an ordinary hit: a part moved since the last boxes is hit where it is now."""
    front = cube("Front", (1.0, 1.0, 1.0), (0.0, 3.0, 0.0))
    cube("Back", (1.0, 1.0, 1.0), (0.0, 6.0, 0.0))
    hover.box_index(scene, dg(), build_now=True)
    front.location.y = 8.0                                         # moved behind the other one
    bpy.context.view_layer.update()
    hover.stale()
    hover._B["seen"] = None
    res = hover.ray(scene, dg(), Vector((0, 0, 0)), Vector((0, 1, 0)))
    assert res[0] and res[4].name == "Back" and abs(res[1].y - 5.5) < 1e-5


def test_a_wheel_tick_over_a_far_part_never_cuts_a_near_one(scene):
    """0668 D 1: one wheel tick (zoom in, zoom out or pan) over a part 1 km away raised the near clip 0.01 -> 9.9 m and
    cut away a part 1.75 m from the eye. The near clip is only ever lowered at a hit."""
    from mathutils import Vector as V3
    from fresing_render.blender import view_nav
    from fresing_render.core import view_nav as core
    _part(cube("NEAR", (0.5, 0.5, 0.5), (1.0, 2.0, 0.0)))
    _part(cube("FAR", (20.0, 20.0, 20.0), (0.0, 1000.0, 0.0)))
    view_nav._S.update(size=None, count=None)
    rot = tuple(V3((0, 0, -1)).rotation_difference(V3((0, 1, 0))))
    for zoom_in in (True, False):
        class Space:
            clip_start = 0.01
            clip_end = 1000.0
        space = Space()
        view = view_nav.StandIn((0.0, 5.0, 0.0), rot, 5.0)
        eye = V3(core.eye(view.view_location, rot, view.view_distance))
        to_far = (V3((0, 990, 0)) - eye).normalized()
        view_nav.pivot_step(scene, dg(), view, eye, to_far, zoom_in=zoom_in, space=space)
        assert view.view_distance > 900                            # the pivot did go to the far part
        assert space.clip_start <= 0.01, space.clip_start
    # close up the near clip still goes down (a part 5 cm from the eye is not cut by 1 cm)
    space = Space()
    view = view_nav.StandIn((1.0, 6.70, 0.0), rot, 5.0)          # the eye 5 cm in front of the near part
    eye = V3(core.eye(view.view_location, rot, view.view_distance))
    view_nav.pivot_step(scene, dg(), view, eye, V3((0, 1, 0)), zoom_in=True, space=space)
    assert space.clip_start < 0.01


def test_no_box_making_at_a_wheel_tick_while_the_animation_plays(scene, monkeypatch):
    """0668 D 2: above 5,000 objects every wheel tick while playing made the boxes again (the frame change makes them
    stale): 136–153 ms a tick at 30,000 parts. While playing the pivot stays; the boxes wait for the view to stand."""
    from fresing_render.blender import view_nav
    _part(cube("Plate", (2.0, 2.0, 0.02), (0, 0, 0)))
    monkeypatch.setattr(view_nav, "SMALL", 0)                      # as a big model
    monkeypatch.setattr(view_nav, "_count", lambda sc: 10)
    hover.box_index(scene, dg(), build_now=True)                   # made once: cheap, so the wheel may make them
    o, d = Vector((0.1, 0.1, 5.0)), Vector((0, 0, -1))
    hover._on_frame()                                              # a frame change: stale
    builds = hover._B["builds"]
    monkeypatch.setattr(view_nav, "playing", lambda: True, raising=False)
    for _k in range(5):
        assert view_nav.hit_under(scene, dg(), o, d) is None       # the pivot stays
        hover._on_frame()
    assert hover._B["builds"] == builds
    monkeypatch.setattr(view_nav, "playing", lambda: False, raising=False)
    got = view_nav.hit_under(scene, dg(), o, d)                    # standing still: made at the event, as before
    assert got is not None and abs(got[0][2] - 0.01) < 1e-5
    assert hover._B["builds"] == builds + 1
