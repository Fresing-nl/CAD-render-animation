"""0974 – a refusal keeps the vehicle, a saved mark keeps its kit, every sign fits."""
import json

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import vehicle_sets, vehicles as B  # noqa: E402
from fresing_render.core.vehicles import consist as C, modular, own, spec as SP, train_frame as F, words  # noqa: E402


@pytest.fixture(scope="module")
def shapes(tmp_path_factory):
    registered = hasattr(bpy.types.Scene, "fresing")
    if not registered:
        fresing_render.register()
    old, B.FOLDER[0] = B.FOLDER[0], str(tmp_path_factory.mktemp("vehicles"))
    yield
    B.FOLDER[0] = old
    if not registered:
        fresing_render.unregister()


@pytest.fixture
def scene(shapes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


@pytest.mark.parametrize("width", [1.8, 3.4])
@pytest.mark.parametrize("level", ["close", "near", "light"])
def test_cab_width(width, level):
    sp = SP.change(C.vehicle("electric"), body_across=width)
    p = next(p for p in F.FRAME.layout(sp).pieces() if p.module.id == "loco_cab")
    parts = modular.model_of(p, level, False, F.BUDGET).parts
    assert any(q.name == "DOOR GLASS" for q in parts)
    assert any(q.name == "FRONT NUMBER" for q in parts) == (level != "light")
    for q in parts:
        assert len(q.V) == len(q.N) and np.isfinite(q.V).all(), q.name
        assert q.T.min() >= 0 and q.T.max() < len(q.V), q.name
        if q.uv is not None:
            assert len(q.uv) == len(q.V), q.name


def test_wide_change(scene):
    r = B.add(scene, C.vehicle("electric"), parts=True)
    before = len(r.children_recursive)
    n, said = vehicle_sets.change_all(scene, [(r, SP.change(B.spec(r), body_across=3.4))])
    assert (n, said, len(r.children_recursive)) == (1, [], before)


def test_save_as_mine(scene, tmp_path, monkeypatch):
    from fresing_render.blender import locations, ops_truck_page as page
    from fresing_render.core import brand

    kits = tmp_path / "kits"
    kits.mkdir()
    original = locations.paths
    monkeypatch.setattr(locations, "paths", lambda what: [str(kits)] if what == "brand_kits" else original(what))
    monkeypatch.setattr(page, "changed", lambda: None)
    monkeypatch.setattr(locations, "made", lambda folder: None)

    def kit(name, w):
        png = tmp_path / (name + ".png")
        brand.write_png(str(png), np.ones((20, w, 4), dtype=np.float32))
        brand.save_kit(str(kits), brand.BrandKit(name=name), str(png))

    kit("Zulu", 60)
    sp = SP.change(C.vehicle("electric"), mark="logo")
    path = page.keep(sp, "Mine", str(tmp_path))
    direct = own.save(sp, str(tmp_path), "Direct")
    kit("Alpha", 30)
    assert own.load(direct)["paint"]["kit"] == "Zulu"
    f = own.look(path)
    assert f.sp["paint"]["kit"] == "Zulu"
    r = B.add(scene, f.sp)
    pics = [n.image for o in r.children_recursive if B.LOGO in o for m in o.data.materials for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
    assert [tuple(p.size) for p in pics] == [(60, 20)] * 2
    brand.delete_kit(str(kits), "Zulu")
    assert any("Zulu" in line and "missing" in line for line in f.said(page.has_logo))
    # No packed copy and only Alpha on the PC. An old file without a name must not adopt Alpha either.
    r = B.add(scene, own.load(direct))
    assert not any(B.LOGO in o for o in r.children_recursive)
    old = json.loads(own.text(f.sp, "Old"))
    del old["vehicle"]["paint"]["kit"]
    unnamed = own.read_file(json.dumps(old))
    assert unnamed.said() and unnamed.sp["mark"] == "none"


def test_compact_check_digit():
    sp = SP.change(C.vehicle("container_60"), number="905045560018")
    t = C.new((sp, 2))
    assert t["cars"][1]["v"]["number"] == "905045560026"
    assert C.read(C.write(t)) == t
    assert words.counted("90504556001-8", 1) == "90504556002-6"
    assert words.counted("CSQU3054383", 1) == words.counted("CSQU 305438 3", 1).replace(" ", "")
    assert words.counted("0000", 1) == "0001"


@pytest.mark.parametrize("number", ["A" * 20, "A" * 19 + "9"])
def test_counted_number_too_long(number):
    sp = SP.change(C.vehicle("container_60"), number=number)
    with pytest.raises(ValueError, match="Number"):
        C.new((sp, 3))


def test_capitals_must_fit():
    assert SP.change(C.vehicle("electric"), name="GROßE LOKOMOTIVE 01")["name"].endswith("01")
    with pytest.raises(ValueError, match="Name"):
        SP.change(C.vehicle("electric"), name="GROßE LOKOMOTIVE 001")


@pytest.mark.parametrize("parts", [False, True])
def test_failure_on_second_logo_keeps_everything(scene, monkeypatch, parts):
    r = B.add(scene, C.vehicle("electric"), parts=parts)
    body = next(o for o in B._own_objects(r) if o.get(B.PART, "body") == "body")
    body.keyframe_insert("location", frame=1)
    load = bpy.data.objects.new("Load", None)
    scene.collection.objects.link(load)
    load.parent = body
    other = bpy.data.objects.new("Coupled", None)
    scene.collection.objects.link(other)
    link = other.constraints.new("CHILD_OF")
    link.target = body

    def snapshot():
        return r[B.TEXT], {(o.as_pointer(), o.data.as_pointer() if o.data else 0) for o in [r, *r.children_recursive]}

    before = snapshot()
    mesh = B._logo_mesh
    calls = []

    def refuse(*args):
        calls.append(1)
        if len(calls) == 2:
            raise ValueError("Cannot fit the second logo")
        return mesh(*args)

    monkeypatch.setattr(B, "_logo_mesh", refuse)
    n, said = vehicle_sets.change_all(scene, [(r, SP.change(B.spec(r), body_across=3.4))])
    assert n == 0 and "second logo" in said[0]
    assert snapshot() == before
    assert body.animation_data.action and load.parent == link.target == body


def test_strip_refuses_missing_points():
    def missed(p):
        return p[:-1], np.ones_like(p[:-1])

    with pytest.raises(ValueError, match="NUMBER"):
        words.strip("number", .1, 1, (0, 0, 0), on=missed)


def test_unknown_lamp_state_keeps_old_parts(scene):
    r = B.add(scene, C.vehicle("container_60"), parts=True)
    before = {o.as_pointer() for o in r.children_recursive}
    with pytest.raises(ValueError, match="lamp state"):
        B.become(scene, r, {**C.vehicle("open"), "state": "unknown"})
    assert {o.as_pointer() for o in r.children_recursive} == before


def test_bad_transporter_shape_keeps_moving_bed(scene, monkeypatch):
    from fresing_render.blender import transporter

    r = transporter.add(scene, lines=4).top
    before = r[B.TEXT], {o.as_pointer() for o in r.children_recursive}

    def unavailable(*a, **kw):
        raise ValueError("Cannot make the bed")

    monkeypatch.setattr(transporter.assembly, "put_together", unavailable)
    with pytest.raises(ValueError, match="Cannot make the bed"):
        B.change(scene, r, lines=6)
    assert (r[B.TEXT], {o.as_pointer() for o in r.children_recursive}) == before


def test_refused_part_keeps_previous_mesh_and_levels(scene, monkeypatch):
    r = B.add(scene, C.vehicle("container_60"), parts=True)
    B.set_level(r, "NEAR")

    def snapshot():
        return {o.name: (o.data, *(B._slot(o.modifiers[B.GROUP], k).value for k in ("Near", "Light", "Far", "Level"))) for o in B._own_objects(r)}

    before, objects = snapshot(), set(scene.objects)
    show = B._show
    calls = []

    def refuse(*args):
        show(*args)
        calls.append(1)
        if len(calls) == 2:
            raise ValueError("This part cannot be shown")

    monkeypatch.setattr(B, "_show", refuse)
    with pytest.raises(ValueError, match="cannot be shown"):
        B.become(scene, r, C.vehicle("open"))
    assert set(scene.objects) == objects and snapshot() == before
