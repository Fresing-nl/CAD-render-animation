"""Task 1000g, part 3 (measurement 0997d): what makes a big model update quick gives the same result part for part – the
same pairs in the same order, the same names – and is put back whole when the update fails. The work is counted, not timed."""
import math
import random

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
import update_models as um  # noqa: E402
from fresing_render.blender import build, logic, reimport  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def as_before(olds, news):
    """The order of the pairs as it was worked out before task 1000g (every pair in Python)."""
    got = [((o["pos"] - n["pos"]).length, i, j) for i, o in enumerate(olds) for j, n in enumerate(news)]
    return sorted(got, key=lambda c: (round(c[0], 5), reimport._beside(olds[c[1]], news[c[2]]), *c))


def greedy(pairs):
    o, n, out = set(), set(), {}
    for _d, i, j in pairs:
        if i not in o and j not in n:
            o.add(i)
            n.add(j)
            out[i] = j
    return out


@pytest.mark.parametrize("seed", range(12))
def test_the_pairs_are_the_ones_of_before(seed):
    rng = random.Random(seed)

    def rec():
        p = Vector([round(rng.uniform(0, 2), rng.choice((1, 2, 6))) for _ in range(3)])
        c = p + Vector((0.1, 0, 0)) if rng.random() < 0.7 else p.copy()
        return {"pos": p, "centre": c, "turn": Matrix.Rotation(math.radians(rng.choice((0, 90, 180))), 3, "Z")}
    olds = [rec() for _ in range(rng.randrange(1, 60))]
    news = [dict(o) if rng.random() < 0.6 else rec() for o in olds] + [rec() for _ in range(rng.randrange(0, 20))]
    rng.shuffle(news)
    # equal places are equal choices: the places of the pairs count, not which of two equals it was
    was, now = greedy(as_before(olds, news)), greedy(reimport._candidates(olds, news))
    assert set(was) == set(now)

    def spot(j):
        r = news[j]
        return tuple(r["pos"]), tuple(r["centre"]), tuple(v for row in r["turn"] for v in row)
    assert [spot(was[i]) for i in was] == [spot(now[i]) for i in was]


def names_model():
    kids = [um.box(n, (0.01 + 0.001 * k, 0.02, 0.03), at=(0.1 * k, 0, 0)) for k, n in enumerate(
        ["B", "a", "A", "B.001", "b", "B", "A.002", "A", "Z", "a.001", "B", "ISO 4762 M24 x 60 - 12.9",
         "ISO 4762 M24 x 60 - 12.9", "ISO 4762 M24 x 60 - 12.10", "É", "é", "A.0010"])]
    return um.asm("M", um.asm("A", *kids), um.asm("A", *kids[:9]), um.asm("a", *kids[3:]))


def test_every_part_gets_the_name_it_had(scene, tmp_path, monkeypatch):
    folder = str(tmp_path / "m")
    um.write(names_model(), folder)
    build.build(folder)
    now = {o[build.PROP_UID]: (o.name, o.data.name if o.data else "") for o in bpy.data.objects}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    monkeypatch.setattr(build, "_new_objects", lambda *a: {})                 # one by one in the tree's order, as before
    build.build(folder)
    assert now == {o[build.PROP_UID]: (o.name, o.data.name if o.data else "") for o in bpy.data.objects}


def state():
    out = {}
    for o in bpy.data.objects:
        me = o.data if o.type == "MESH" else None
        out[o.name] = (o.as_pointer(), me and me.name, me and [tuple(v.co) for v in me.vertices],
                       [tuple(r) for r in o.matrix_world], o.parent and o.parent.name, o.hide_viewport,
                       [(s.link, s.material and s.material.name) for s in o.material_slots],
                       sorted((k, str(o[k])) for k in o.keys()))
    return out, sorted(m.name for m in bpy.data.meshes), sorted(c.name for c in bpy.data.collections)


def test_a_failed_update_gives_the_changed_parts_their_old_shape_back(scene, tmp_path, monkeypatch):
    a, b = str(tmp_path / "a"), str(tmp_path / "b")
    um.write(um.tiles(200), a)
    um.write(um.tiles(200, grow=30, shift=5), b)
    root = build.build(a)
    logic.apply_rules(scene)
    bpy.context.view_layer.update()
    was = state()

    def stop(*_a, **_k):
        raise MemoryError("made to fail")
    for name in ("_merge_report", "_lost_notes"):           # once the shapes are changed over, and as late as it can be
        with monkeypatch.context() as m:
            m.setattr(reimport, name, stop)
            with pytest.raises(reimport.UpdateFailed):
                reimport.update_model(bpy.context, bpy.data.objects[root.name], b)
        bpy.context.view_layer.update()
        assert state() == was, name


def test_parts_with_a_new_shape_are_not_made_again(scene, tmp_path, monkeypatch):
    """The time went into making a new object and deleting the old one for every changed shape: none is made now for a
    part nothing else hangs on; one that something points at goes the old way."""
    a, b = str(tmp_path / "a"), str(tmp_path / "b")
    um.write(um.tiles(400), a)
    um.write(um.tiles(400, grow=30), b)
    root = build.build(a)
    obs = {o[build.PROP_UID]: o.as_pointer() for o in bpy.data.objects if build.PROP_UID in o}
    looked_at = next(o for o in bpy.data.objects if o.get(build.PROP_NAME) == "FRAME 05")
    c = scene.fresing.callouts.add()
    c.text, c.part = "Frame", looked_at
    uid = looked_at[build.PROP_UID]
    made = []
    real = build._new_object
    monkeypatch.setattr(build, "_new_object", lambda *x: made.append(x[0]) or real(*x))
    out = reimport.update_model(bpy.context, root, b)
    assert (out["kept"], out["missing"], out["new"]) == (400, 0, 0)
    assert len(made) <= 1, made[:5]
    now = {o[build.PROP_UID]: o for o in bpy.data.objects if build.PROP_UID in o}
    assert {u for u, o in now.items() if o.as_pointer() != obs[u]} <= {uid}
    tall = [o for o in now.values() if o.type == "MESH" and o.dimensions.z > 0.0695]
    assert len(tall) == 4 * 30 and scene.fresing.callouts[0].part == now[uid]
