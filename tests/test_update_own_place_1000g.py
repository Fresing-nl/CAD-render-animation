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


# ---- before the update: what would be lost, and the choices --------------------------------------------------------

def lost_model(new=False, more=()):
    """A frame, and a block that has another name, place and size of row in the new file: nothing says it is the same."""
    return um.asm("M", um.box("FRAME", (1, 1, 0.1), tag="f"),
                  um.box("New" if new else "Old", (0.1, 0.2, 0.3), at=(2.0 if new else 0.0, 0, 0.1), tag="b"), *more)


def with_work(tmp_path, scene):
    a, ia = make(tmp_path, "a", lost_model())
    root = build.build(a)
    old = part(ia["b"])
    logic.set_hidden(old, True)
    old["fr_group_manual"] = "Mine"
    bpy.context.view_layer.update()
    j = joints.create(scene, "ROTATE", [old], old.matrix_world.translation.copy(), Vector((0, 0, 1)), name="Turn")
    anim = scene.fresing.animations.add()
    anim.name = "Film"
    b = anim.blocks.add()
    b.kind, b.joint = "JOINT", j.name
    b = anim.blocks.add()
    b.kind, b.target_uid = "SHOW", old[build.PROP_UID]
    c = scene.fresing.callouts.add()
    c.text, c.part = "Nameplate", old
    cam = bpy.data.objects.new("Close up", bpy.data.cameras.new("Close up"))
    scene.collection.objects.link(cam)
    cam.parent = old
    return ia, root


def everything(scene):
    return (sorted((o.name, o.data.name if o.data else "", tuple(round(v, 6) for row in o.matrix_basis for v in row),
                    str(sorted((k, str(o[k])) for k in o.keys()))) for o in bpy.data.objects),
            sorted(m.name for m in bpy.data.meshes), sorted(m.name for m in bpy.data.materials),
            sorted(c.name for c in bpy.data.collections), [j.name for j in scene.fresing.joints])


def test_what_would_be_lost_is_said_before_and_nothing_changes(scene, tmp_path):
    from fresing_render.blender import update_losses
    ia, root = with_work(tmp_path, scene)
    b, ib = make(tmp_path, "b", lost_model(True))
    was = everything(scene)
    p = update_losses.preview(scene, root, b)
    assert everything(scene) == was
    text = "\n".join(p.lines)
    for word in ('Joint "Turn" goes: it moves Old', "Hidden: Old (shows again", 'Material group "Mine": Old',
                 'it moves the joint "Turn"', "it is about Old", 'Label "Nameplate": on Old', 'Camera "Close up"'):
        assert word in text, (word, text)
    assert [(r.uid, r.equal, [n[0] for n in r.new]) for r in p.rows] == [(ia["b"], False, [ib["b"]])]
    q = update_losses.preview(scene, root, b, answers={ia["b"]: ib["b"]})
    assert q.quiet and not q.gone, q
    # the same file, and one where only a part without work goes: nothing to say, no window
    assert update_losses.preview(scene, root, str(tmp_path / "a")).quiet
    c, _ic = make(tmp_path, "c", um.asm("M", *lost_model().kids[1:]))
    assert update_losses.preview(scene, root, c).quiet


def test_the_answer_carries_the_work_over(scene, tmp_path):
    ia, root = with_work(tmp_path, scene)
    b, ib = make(tmp_path, "b", lost_model(True))
    out = reimport.update_model(bpy.context, root, b, answers={ia["b"]: ib["b"]})
    new = part(ib["b"])
    assert (out["kept"], out["missing"], out["new"]) == (2, 0, 0)
    assert logic.is_hidden(new) and new["fr_group_manual"] == "Mine"
    assert [o.name for o in joints.members(scene.fresing.joints["Turn"])] == [new.name]
    assert scene.fresing.callouts[0].part == new
    assert scene.fresing.animations["Film"].blocks[1].target_uid == new[build.PROP_UID]
    assert any("as you picked" in n.text for n in scene.fresing.report_notes)


def test_a_script_that_never_asks_reports_what_went(scene, tmp_path):
    _ia, root = with_work(tmp_path, scene)
    b, _ib = make(tmp_path, "b", lost_model(True))
    reimport.update_model(bpy.context, root, b)
    said = "\n".join(n.text for n in scene.fresing.report_notes)
    for word in ("Joint 'Turn' removed", "Hidden: Old (shows again", 'Material group "Mine": Old',
                 'it moves the joint "Turn"', "it is about Old"):
        assert word in said, (word, said)


class Op:
    """What ``first`` reads of an import operator."""
    bl_idname = "FRESING_OT_import_step"

    def __init__(self, root):
        self.quality, self.up_axis, self.update_root, self.filepath, self.look = "draft", "Z", root.name, "b.step", True

    class properties:
        class bl_rna:
            properties = {"quality": 1, "up_axis": 1, "update_root": 1}


class Job:
    def __init__(self, folder):
        self.cache_dir, self.step_path, self.error = folder, "b.step", None


def test_the_window_asks_and_its_answers_reach_the_update(scene, tmp_path, monkeypatch):
    from fresing_render.blender import update_ask
    monkeypatch.setattr(update_ask, "_open_soon", lambda: None)
    ia, root = with_work(tmp_path, scene)
    b, ib = make(tmp_path, "b", lost_model(True))
    assert update_ask.taken(root, b) is None
    assert update_ask.first(Op(root), bpy.context, root, Job(b))
    (uid, row), = update_ask.shown()
    assert uid == ia["b"] and [n for _u, n, _h in row.new] == ["New"]
    items = update_ask._items(0)(None, None)
    assert [i[0] for i in items] == [update_ask.NONE, ib["b"]] and update_ask._get(0)(None) == 0
    update_ask._set(0)(None, 1)
    assert update_ask._get(0)(None) == 1 and update_ask.STATE["preview"].quiet
    assert [u for u, _r in update_ask.shown()] == [uid]              # the answered row stays, and can be changed back
    update_ask._set(0)(None, 0)
    assert update_ask.STATE["preview"].lines
    update_ask._set(0)(None, 1)
    calls = []
    monkeypatch.setattr(update_ask, "_start", lambda n, kw: calls.append((n, kw)))
    monkeypatch.setattr(update_ask, "_background", lambda: False)
    assert bpy.ops.fresing.update_look("EXEC_DEFAULT", folder=b) == {"FINISHED"}
    assert calls and calls[0][0] == "import_step" and calls[0][1]["look"] and calls[0][1]["update_root"] == root.name
    assert update_ask.taken(root, b) == {ia["b"]: ib["b"]}
    assert update_ask.taken(root, b) is None                         # once


def test_nothing_lost_no_window(scene, tmp_path):
    from fresing_render.blender import update_ask
    a, _ia = make(tmp_path, "a", rows())
    b, _ib = make(tmp_path, "b", rows(True, True))
    root = build.build(a)
    assert not update_ask.first(Op(root), bpy.context, root, Job(b))
    assert not update_ask.STATE


@pytest.mark.parametrize("new_name, longer", [("LINK", 0.006), ("LINK", 0.0), ("ROD", 0.0)])
def test_links_drawn_round_one_origin_are_told_apart_by_where_they_are(scene, tmp_path, new_name, longer):
    """Three links of a rotor drawn in the machine's own coordinates: their assemblies have one and the same origin."""
    at = {0: (1.0, 0.0), 1: (-0.5, 0.87), 2: (-0.5, -0.87)}

    def model(name, order, d):
        return um.asm("M", um.box("FRAME", (3, 3, 0.1), tag="f"), *[um.asm(
            name, um.box("END A", (0.05, 0.05, 0.05 + d), at=(*at[t], 0), tag=(t, 0)),
            um.box("END B", (0.04, 0.05, 0.05 + d), at=(*at[t], 0.4 + d), tag=(t, 1)), tag=t) for t in order])
    a, ia = make(tmp_path, "a", model("LINK", (0, 1, 2), 0.0))
    b, ib = make(tmp_path, "b", model(new_name, (2, 0, 1), longer))
    ask = []
    got = pairs_of(a, b, ask=ask)
    assert not ask and right(ia, ib, got) == set()
