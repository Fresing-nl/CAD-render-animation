"""Task 0809: Duplicate step (crash hunt 0724 F1). The copy of every step kind has every setting of its step, also in
a long list – where ``add()`` moves the list and the old pointer to the step was freed memory."""
from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, steps  # noqa: E402

# what a copy must not share with its step, or gets anew on purpose
OWN = {"SEQUENCE": {"seq_id", "seq_preview"}, "CAMERA": {"path_obj"}, "CABLE_LIFT": {"cable_lift"}}     # (a set of its own, 0870d)
ALWAYS = {"rna_type", "start", "start_typed", "start_rule"}     # the copy starts at a time: where its step ends


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _anim():
    scene = bpy.context.scene
    s = scene.fresing
    s.animations.clear()
    a = s.animations.add()
    a.name = "A"
    s.animations_index = 0
    return scene, a


def _change(b) -> None:
    """Every setting that can be set, away from where it is."""
    cam = bpy.data.objects.get("dup cam")
    if cam is None:
        cam = bpy.data.objects.new("dup cam", bpy.data.cameras.new("dup cam"))
        bpy.context.scene.collection.objects.link(cam)
    for key, p in b.bl_rna.properties.items():
        if key in ("rna_type", "kind", "path_obj") or p.is_readonly:
            continue
        try:
            now = getattr(b, key)
            if p.type == "BOOLEAN":
                new = not now
            elif p.type == "STRING":
                new = f"x {key}"
            elif p.type == "ENUM":
                others = [i.identifier for i in p.enum_items if i.identifier != now]
                new = others[0] if others else now
            elif p.type == "POINTER":
                new = cam
            elif getattr(p, "is_array", False):
                new = [0.25] * p.array_length
            elif p.type == "INT":
                new = int(min(p.hard_max, now + 3))
            else:
                new = min(p.hard_max, max(p.hard_min, now + 1.5 if now + 1.5 <= p.soft_max else now - 0.25))
            setattr(b, key, new)
        except (AttributeError, TypeError, ValueError):
            pass


def _read(b) -> dict:
    out = {}
    for key, p in b.bl_rna.properties.items():
        if key in ALWAYS:
            continue
        v = getattr(b, key)
        if p.type == "COLLECTION":
            v = [tuple(x.co) for x in v]                    # the only list a step has: the camera's points
        elif getattr(p, "is_array", False):
            v = tuple(v)
        out[key] = v
    return out


@pytest.mark.parametrize("kind", [k for k in steps.ids()])
def test_the_copy_of_every_kind_has_every_setting(kind):
    scene, a = _anim()
    for _ in range(12):                                     # a long list: add() moves it
        a.blocks.add()
    b = a.blocks.add()
    b.kind = kind
    i = len(a.blocks) - 1
    a.blocks_index = i
    _change(a.blocks[i])
    if kind == "CAMERA":
        a.blocks[i].camera_mode = "PATH"
        for k in range(3):
            a.blocks[i].path_points.add().co = (k, 1.0, 2.0)
    a.blocks[i].start_rule = "AFTER"
    a.blocks[i].length_rule = "SAME"                        # (a copy used to lose it)
    animation.resolve_times(a)
    want = _read(a.blocks[i])
    k = steps.get(kind)
    typed = k.length == "LASTS" and not animation.is_instant(a.blocks[i])   # else the length is worked out
    assert bpy.ops.fresing.block_duplicate() == {"FINISHED"}
    a = animation.active(scene)
    assert len(a.blocks) == i + 2 and a.blocks_index == i + 1
    got = _read(a.blocks[i + 1])
    assert a.blocks[i + 1].start_rule == "AT"
    assert a.blocks[i + 1].start == pytest.approx(animation.block_end(a.blocks[i]))
    differ = {k: (want[k], got[k]) for k in want if k not in OWN.get(kind, ()) and want[k] != got[k]
              and (typed or k not in ("duration", "duration_typed"))}
    assert not differ, differ
