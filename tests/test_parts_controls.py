"""Task 0859g: the controls and handling kinds (``core/parts/controls.py``) – what people type for them, and in the scene:
each is made, turns over its whole range without a clash, keeps its part names at another size, and every colour has a
material of its own. ``test_parts_kinds.py`` runs the library's own checker over them."""

import math

import pytest

from fresing_render.core import parts as core
from fresing_render.core.parts import controls

KINDS = {k.id: k for k in controls.KINDS}


@pytest.mark.parametrize("kind, text, want, note", [
    ("button_box", "3 stop green red", {"holes": 3, "buttons": "stop green red"}, ""),
    ("button_box", "2 groen zwart", {"holes": 2, "buttons": "green black"}, ""),
    ("button_box", "noodstop", {"holes": 1, "buttons": "stop"}, ""),
    ("button_box", "5", {"holes": 4}, "does not exist"),
    ("signal_lamp", "70 400 red amber green", {"d": 70, "pole": 400, "colours": "red amber green"}, ""),
    ("signal_lamp", "rood geel", {"colours": "red yellow"}, ""),
    ("knob", "M8", {"d": 40, "style": "star"}, ""), ("knob", "ball M8", {"d": 32, "style": "ball"}, ""),
    ("knob", "M7", {"style": "star"}, "does not exist"),
    ("lever", "M10", {"length": 92}, ""), ("lever", "108 x 45", {"length": 108, "angle": 45}, ""),
    ("castor", "160 fixed", {"d": 160, "type": "fixed"}, ""), ("castor", "130", {"d": 125}, "does not exist"),
    ("gauge", "100 back", {"size": 100, "mount": "back"}, ""), ("sensor", "M12 out", {"d": 12, "face": "out"}, ""),
    ("cabinet", "1200 x 2200 x 600", {"width": 1200, "height": 2200, "depth": 600}, ""),
    ("handwheel", "250 x 20", {"d": 250, "bore": 20}, "")])
def test_what_people_type(kind, text, want, note):
    k = KINDS[kind]
    t = k.read(text, dict(k.start))
    assert {a: t.s[a] for a in want} == want and (note in t.note if note else not t.note), t


def test_a_hole_takes_the_size_that_fits():
    assert KINDS["knob"].fit(dict(KINDS["knob"].start), 12.0).s["d"] == 63          # M12
    assert KINDS["sensor"].fit(dict(KINDS["sensor"].start), 12.0).s["d"] == 12
    wheel = KINDS["handwheel"]
    s = wheel.fit(dict(wheel.start), 40.0).s
    assert s["bore"] == 40 and s["d"] >= 315                                       # a bigger wheel, its hub takes 40


def test_names_stay_at_every_size():
    for k in controls.KINDS:
        names = lambda s: {(a, n) for a, ps in k.parts(s).items() for n in ps}
        first = names(k.start)
        for f in k.fields:
            if f.lo is not None and f.key not in ("holes",):
                for v in k.table(f.key, k.start):
                    s = k.with_(dict(k.start), **{f.key: v}).s
                    if not (f.key in ("pole", "plinth") and v == 0):      # no pole, no plinth: no such part
                        assert names(s) == first, (k.id, f.key, v)


bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, clash, joints, parts, workspaces  # noqa: E402

MOVING = ("cabinet", "handwheel", "lever", "castor", "gauge")
SWING = {"Door": 120, "Needle": 270}                        # how far these go; the rest go all round


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    workspaces.use_all(bpy.context.scene)
    return bpy.context.scene


def meshes(root):
    return [o for o in root.children_recursive if o.type == "MESH"]


def test_colours_have_materials_of_their_own(scene):
    root = parts.make(scene, "signal_lamp", {"colours": "red amber green blue white"})
    got = {o.get(build.PROP_NAME): o.active_material.name for o in meshes(root)}
    assert len({got[f"Lamp {i}"] for i in range(1, 6)}) == 5, got


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_it_is_made_and_changes_its_size(scene, kind):
    root = parts.make(scene, kind)
    before = {o.get(build.PROP_NAME) for o in meshes(root)}
    k = KINDS[kind]
    a = next(iter(k.arrows(parts.settings(root))), None)
    if a is not None:
        parts.change(scene, root, k.pull(parts.settings(root), a.key, a.value * 2).s)
        assert {o.get(build.PROP_NAME) for o in meshes(root)} == before
    assert parts.can_turn(root) == (kind in MOVING)


@pytest.mark.parametrize("kind", MOVING)
def test_it_turns_without_a_clash(scene, kind):
    """The app's own clash check over a built turn of each joint."""
    root = parts.make(scene, kind, turns=True)
    s = scene.fresing
    for name in parts.turns(scene, root):
        j = joints.find(scene, name)
        assert bpy.ops.fresing.anim_add() == {"FINISHED"}
        assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
        a = s.animations[s.animations_index]
        b = a.blocks[0]
        b.joint = j.name
        b.duration, b.to_angle = 1.0, math.radians(next((v for k, v in SWING.items() if k in name), 360))
        animation.bake(scene, a)
        run = clash.check(scene)
        assert not [r for r in run.rows if r.kind == "CLASH"], (name, [(r.a, r.b, r.depth) for r in run.rows])
        animation.clear_keys(scene)


@pytest.mark.parametrize("style,d", [(style, d) for style, sizes in (("star", controls.STAR), ("ball", controls.BALL)) for d in sizes])
def test_knob_diameter_over_the_finished_head(style, d):
    from fresing_render.core.parts import shapes
    k = KINDS["knob"]
    s = k.settle(dict(style=style, d=d)).s
    head = "Head" if style == "star" else "Knob"
    v = shapes.mesh_of(k.parts(s)[""][head][1]).v
    assert 2 * max(math.hypot(x, y) for x, y, z in v) == pytest.approx(d)
    assert k.arrows(s)[0].value == d


@pytest.mark.parametrize("length", controls.LEVERS)
def test_lever_length_to_the_outside_of_the_tip(length):
    from fresing_render.core.parts import shapes
    lever = KINDS["lever"].parts(dict(length=length, angle=0))["Lever"]
    end = shapes.mesh_of(lever["End"][1]).v
    assert end[:, 0].max() == pytest.approx(length)
