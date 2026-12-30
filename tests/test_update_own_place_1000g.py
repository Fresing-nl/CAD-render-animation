"""Task 1000g (review 0996i): an assembly that moved and whose parts have new names keeps its work in a model update –
compared inside the assembly –, and what fits two new parts equally well is asked, never guessed."""
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
import update_models as um  # noqa: E402
from fresing_render.blender import build, joints, logic, reimport  # noqa: E402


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
    addon_utils.enable("cycles", default_set=True)
    return bpy.context.scene


def make(tmp_path, name, root):
    folder = str(tmp_path / name)
    return folder, um.write(root, folder)


def part(uid):
    return next((o for o in bpy.data.objects if build.unscoped(o.get(build.PROP_UID, "") or "") == uid), None)


def block(k, name, **kw):
    """The k-th block: every k has a size of its own."""
    return um.box(name, (0.04 + 0.001 * k, 0.05 + 0.0007 * k, 0.03 + 0.0003 * k), at=(0.1 * (k % 21), 0, 0),
                  tag=k, **kw)


def rows(new=False, asm_new=False, turn=0.0):
    """0996i's two rows of 21 blocks: one block of each keeps its name, the other 20 are Old -> New, the rows move."""
    out = []
    for r, dx in ((0, -0.25), (1, 0.35)):
        ks = range(21 * r, 21 * r + 21)
        out.append(um.asm(f"{'LINE' if asm_new else 'ROW'}{r}",
                          *[block(k, f"Anchor{k}" if k % 21 == 0 else f"{'New' if new else 'Old'}{k}") for k in ks],
                          at=(dx if new else 0.0, 1.0 * r, 0.0), turn=turn if new else 0.0, tag=f"row{r}"))
    return um.asm("SHARED", *out)


def pairs_of(a, b, ask=None, answers=None):
    """match() on two stored imports: {old id: new id}."""
    recs = []
    for folder in (a, b):
        obs, _root = reimport._node_obs(build.prepare(folder, scope="", taken=set()))
        recs.append(reimport.records(obs))
    return {o["uid"]: n["uid"] for o, n in reimport.match(*recs, ask=ask, answers=answers)}


def right(a_ids, b_ids, got):
    return {t for t, u in a_ids.items() if t in b_ids and got.get(u) != b_ids[t]}


@pytest.mark.parametrize("asm_new", [False, True])
@pytest.mark.parametrize("turn", [0.0, 30.0])
def test_a_row_that_moved_with_new_names_keeps_its_work(scene, tmp_path, asm_new, turn):
    a, ia = make(tmp_path, "a", rows())
    b, ib = make(tmp_path, "b", rows(True, asm_new, turn))
    root = build.build(a)
    for k in (3, 24, 37):
        logic.set_hidden(part(ia[k]), True)
    part(ia[5])["fr_group_manual"] = "Mine"
    bpy.context.view_layer.update()
    joints.create(scene, "ROTATE", [part(ia[1])], part(ia[1]).matrix_world.translation.copy(), Vector((0, 0, 1)), name="Turn")
    out = reimport.update_model(bpy.context, root, b)
    assert (out["kept"], out["new"], out["missing"]) == (42, 0, 0)
    assert [k for k in range(42) if logic.is_hidden(part(ib[k]))] == [3, 24, 37]
    assert part(ib[5]).get("fr_group_manual") == "Mine"
    assert [j.name for j in scene.fresing.joints] == ["Turn"]
    said = [n.text for n in scene.fresing.report_notes]
    assert sum("20 parts moved about" in t and "kept their work" in t for t in said) == 2, said
    assert len(said) <= 6, said                      # a line per row, not one per part


def test_blocks_of_one_shape_go_with_their_row_not_with_the_place_in_the_model(scene, tmp_path):
    """The row moved by exactly one pitch: every block stands where its neighbour stood."""
    def row(name, at):
        return um.asm("M", um.asm("ROW", *[um.box(f"{name}{k}", (0.05, 0.05, 0.05), at=(0.1 * k, 0, 0), tag=k)
                                           for k in range(5)], at=(at, 0, 0)), um.box("FRAME", (1, 1, 0.1), tag="f"))
    a, ia = make(tmp_path, "a", row("Old", 0.0))
    b, ib = make(tmp_path, "b", row("New", 0.1))
    assert right(ia, ib, pairs_of(a, b)) == set()
    c, ic = make(tmp_path, "c", row("Old", 0.1))
    assert right(ia, ic, pairs_of(a, c)) == set()
    # … and one name for all of them ("BOLT" five times)
    def bolts(at):
        return um.asm("M", um.asm("ROW", *[um.box("BOLT", (0.05, 0.05, 0.05), at=(0.1 * k, 0, 0), tag=k)
                                           for k in range(5)], at=(at, 0, 0)))
    d, idd = make(tmp_path, "d", bolts(0.0))
    e, ie = make(tmp_path, "e", bolts(0.1))
    assert right(idd, ie, pairs_of(d, e)) == set()


def test_two_equal_rows_with_new_names_are_asked(scene, tmp_path):
    def model(names, ats):
        return um.asm("M", um.box("FRAME", (3, 3, 0.1), tag="f"), *[
            um.asm(n, *[um.box(f"{n}-{k}", (0.05 + 0.01 * k, 0.05, 0.05), at=(0.2 * k, 0, 0), tag=(i, k))
                        for k in range(3)], at=(0, at, 0), tag=i) for i, (n, at) in enumerate(zip(names, ats))])
    a, ia = make(tmp_path, "a", model(("LEFT", "RIGHT"), (0.0, 1.0)))
    b, ib = make(tmp_path, "b", model(("P1", "P2"), (0.3, 1.4)))
    ask = []
    got = pairs_of(a, b, ask=ask)
    assert {q["old"]["name"]: sorted(n["name"] for n in q["new"]) for q in ask} == {"LEFT": ["P1", "P2"],
                                                                                    "RIGHT": ["P1", "P2"]}
    assert not any(ia[t] in got for t in ia if t != "f")               # nothing guessed
    ask = []
    got = pairs_of(a, b, ask=ask, answers={ia[0]: ib[0]})              # one answer decides the other and all inside
    assert not ask and right(ia, ib, got) == set()
    got = pairs_of(a, b, answers={ia[0]: ib[1]})
    assert got[ia[(0, 2)]] == ib[(1, 2)] and got[ia[(1, 0)]] == ib[(0, 0)]


def test_two_parts_that_fit_equally_well_are_asked(scene, tmp_path):
    """The block's assembly moved; one new block is at its place inside, one where it stood in the model."""
    s = (0.05, 0.06, 0.07)
    a, ia = make(tmp_path, "a", um.asm("M", um.asm("CART", um.box("Old", s, tag=1), tag="c")))
    b, ib = make(tmp_path, "b", um.asm("M", um.asm("CART", um.box("Left", s, tag=1), um.box("Right", s, at=(-0.3, 0, 0),
                                                                                         tag=2), at=(0.3, 0, 0))))
    ask = []
    got = pairs_of(a, b, ask=ask)
    assert ia[1] not in got
    assert [sorted(n["name"] for n in q["new"]) for q in ask] == [["Left", "Right"]]
    assert pairs_of(a, b, answers={ia[1]: ib[2]})[ia[1]] == ib[2]
    assert ia[1] not in pairs_of(a, b, answers={ia[1]: ""})


def test_the_origin_moved_and_the_parts_stood_still(scene, tmp_path):
    def model(name, d):
        return um.asm("M", um.asm("CART", *[um.box(f"{name}{k}", (0.05 + 0.01 * k, 0.05, 0.05), at=(0.2 * k - d, 0, 0),
                                                   tag=k) for k in range(4)], at=(d, 0, 0), tag="c"))
    a, ia = make(tmp_path, "a", model("Old", 0.0))
    b, ib = make(tmp_path, "b", model("New", 0.5))
    assert right(ia, ib, pairs_of(a, b)) == set()


def test_the_places_moved_but_not_the_assembly(scene, tmp_path):
    """An exporter that writes the move into every part: the shift most shapes share."""
    def model(name, d):
        return um.asm("M", um.asm("CART", *[um.box(f"{name}{k}", (0.05 + 0.01 * k, 0.05, 0.05), at=(0.2 * k + d, 0, 0),
                                                   tag=k) for k in range(4)], tag="c"))
    a, ia = make(tmp_path, "a", model("Old", 0.0))
    b, ib = make(tmp_path, "b", model("New", 0.5))
    assert right(ia, ib, pairs_of(a, b)) == set()


def test_an_assembly_in_an_assembly_with_new_names(scene, tmp_path):
    def model(o, i, p, at):
        return um.asm("M", um.asm(o, um.asm(i, *[um.box(f"{p}{k}", (0.05 + 0.01 * k, 0.05, 0.05), at=(0.2 * k, 0, 0),
                                                        tag=k) for k in range(3)], at=(0, 0.1, 0), tag="in"),
                                  at=(at, 0, 0), tag="out"))
    a, ia = make(tmp_path, "a", model("OUT", "IN", "Old", 0.0))
    b, ib = make(tmp_path, "b", model("CASE", "CORE", "New", 0.7))
    assert right(ia, ib, pairs_of(a, b)) == set()


def test_equal_names_that_went_far_are_told_apart_by_what_they_hold(scene, tmp_path):
    def model(ats):
        return um.asm("M", *[um.asm("ROW", *[um.box(f"B{k}", (0.05 + 0.01 * k + 0.1 * r, 0.05, 0.05), at=(0.2 * k, 0, 0),
                                                    tag=(r, k)) for k in range(3)], at=(0, at, 0), tag=r)
                             for r, at in enumerate(ats)])
    a, ia = make(tmp_path, "a", model((0.0, 1.0)))
    b, ib = make(tmp_path, "b", model((0.9, 1.9)))
    assert right(ia, ib, pairs_of(a, b)) == set()


def test_a_lone_part_somewhere_else_is_not_taken_for_another(scene, tmp_path):
    a, ia = make(tmp_path, "a", um.asm("M", um.box("Old", (0.1, 0.2, 0.3), tag=1), um.box("F", (1, 1, 1), tag="f")))
    b, ib = make(tmp_path, "b", um.asm("M", um.box("New", (0.1, 0.2, 0.3), at=(2, 0, 0), tag=1),
                                       um.box("F", (1, 1, 1), tag="f")))
    assert pairs_of(a, b) == {ia["f"]: ib["f"]}
