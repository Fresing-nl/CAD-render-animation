"""Task 0803b: loads that swing on the cranes of the lifting plan – the row Load swings, Calm for a new crane, and a plan whose
numbers are always those of the load that hangs still."""
import math
import os
import re

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import test_lifting_rigging as R  # noqa: E402

from fresing_render.blender import animation, joints, lifting, lifting_path as LP, lifting_plan, lifting_rig as RG, logic  # noqa: E402
from fresing_render.blender import swing, ui_lifting  # noqa: E402
from fresing_render.core import lifting_sheet as LS  # noqa: E402

registered = R.registered


def lift(sc, style, **kw):
    from swing_scenes import mobile
    return mobile(sc, style, **kw)


def bake(sc, a):
    out = animation.bake(sc, a)
    return out["frames"]


class Texts:
    """A layout that keeps the words drawn."""

    def __init__(self, out=None):
        self.__dict__["out"] = [] if out is None else out

    def __getattr__(self, name):
        def call(*args, **kw):
            if name == "label":
                self.out.append(kw.get("text", ""))
            if name == "prop":
                self.out.append(f"<{args[1]}>")
            return self if name == "split" or name in ("row", "column", "box", "grid_flow") else Texts([])
        return call

    def __setattr__(self, name, value):
        pass


def row_words(sc, c) -> list:
    t = Texts()
    ui_lifting._draw_swing(t, bpy.context, sc, c)
    return t.out


def test_a_new_crane_is_calm_and_the_row_is_its_hoist(registered, tmp_path):
    sc = R._new(None)
    one = lifting.place(bpy.context, os.path.join(R.DATA, "lifting", "AT-40"), (0, 0, 0), 0.0)
    assert one.load_swing == "CALM" == swing.crane_hoist(sc, one).swing
    one.load_swing = "NONE"                                             # a crane that was in the project before
    path = str(tmp_path / "before.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    two = lifting.place(bpy.context, os.path.join(R.DATA, "lifting", "KB-20"), (0, 15, 0), 0.0)
    one, two = lifting.plan(sc).cranes
    assert (one.load_swing, two.load_swing) == ("NONE", "CALM")
    two.load_swing = "LIVELY"
    assert [swing.crane_hoist(sc, c).swing for c in (one, two)] == ["NONE", "LIVELY"]
    # a joint whose choice was never stored (a project of an older version) is None
    j = swing.crane_hoist(sc, one)
    j.property_unset("swing")
    assert one.load_swing == "NONE"


def test_the_words_under_the_row_keep_its_place(registered):
    sc = R._new(None)
    c = lifting.place(bpy.context, os.path.join(R.DATA, "lifting", "AT-40"), (0, 0, 0), 0.0)
    drawn = {}
    for style in ("NONE", "CALM", "LIVELY"):
        c.load_swing = style
        drawn[style] = row_words(sc, c)
    lifting.plan(sc).multi_lifts.add().cranes.add().crane = c.name
    drawn["TWO"] = row_words(sc, c)
    assert len({len(x) for x in drawn.values()}) == 1                  # the rows below stay where they are
    assert drawn["CALM"] == drawn["LIVELY"] != drawn["NONE"]
    assert " ".join(drawn["CALM"]).split("<load_swing> ")[1].strip() == LS.SWINGS
    assert "more than one crane" in " ".join(drawn["TWO"])
    assert not swing.swings(sc, c)


def test_a_crane_whose_file_is_gone_still_draws(registered):
    sc = R._new(None)
    c = lifting.place(bpy.context, os.path.join(R.DATA, "lifting", "AT-40"), (0, 0, 0), 0.0)
    c.item_path, c.builtin, c.item_name = "/nowhere/GONE", False, "GONE"
    lifting.forget()
    assert c.load_swing == "NONE"
    c.load_swing = "LIVELY"                                             # nothing to set, no error
    row_words(sc, c)


def to_mm(text: str) -> str:
    """The numbers of a ``repr`` to 0.1 mm: places in Blender are float32, a few micrometres go to and fro."""
    text = re.sub(r"\(\d+ moments\)", "", text)          # how many the search looked at: its last digits, not the lift
    return re.sub(r"-?\d+\.\d+(e-?\d+)?", lambda m: repr(round(float(m[0]), 4) + 0.0), text)


def numbers(sc, c, ld) -> dict:
    """Everything the lifting plan says at the frame shown."""
    lifting.forget()
    LP.forget()
    ld_words = Texts()
    ui_lifting.FRESING_PT_lifting_load.draw(type("P", (), {"layout": ld_words})(), bpy.context)
    gap = RG.ground_gap(sc, ld)
    return {"readout": to_mm(repr(lifting.readout(sc, c, ld))),
            "rows": [(r.id, r.status, r.value, r.limit, r.words) for r in LP.live_rows(sc, c, ld, force=True)],
            "gap": (round(gap["gap"], 3), gap["what"]), "bar": to_mm(repr(LP.bar_numbers(sc))),
            "bottom": round(LP.load_bottom(ld), 3), "target": np.round(LP.hook_target(sc, c, ld, (3, 3, 0)), 3).tolist(),
            "load": ld_words.out}


def container(sc, c, ld) -> None:
    """Something to keep clear of: 2 m wide, outside the load as seen from the crane."""
    P = RG.load_points(ld)
    at, crane = P.mean(axis=0), np.array(c.root.matrix_world.translation)
    out = (at - crane) * (1, 1, 0) / np.linalg.norm((at - crane)[:2])
    p = (at + out * (np.ptp(P[:, :2], axis=0).max() / 2 + 3.0)) * (1, 1, 0)
    corners = [(p[0] + x, p[1] + y, z) for z in (0.0, 9.0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    me = bpy.data.meshes.new("Container")
    me.from_pydata(corners, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    sc.collection.objects.link(bpy.data.objects.new("Container", me))
    bpy.context.view_layer.update()


def test_every_number_of_the_plan_is_the_still_loads(registered):
    """Over the whole film: the read-outs, the checks, the live row above the ground, the panel's words, and the path's
    result and plan sheet."""
    sc = R._new(None)
    c, ld, a, hoist = lift(sc, "NONE")
    container(sc, c, ld)
    got, sheets = {}, {}
    for style in ("NONE", "LIVELY"):
        joints.find(sc, hoist).swing = style
        n = bake(sc, a)
        got[style] = []
        lean, widest = 0.0, n // 2
        for f in range(1, n + 1, 6):
            sc.frame_set(f)
            got[style].append(numbers(sc, c, ld))
            off = np.linalg.norm(RG.still_matrix(ld)[:3, 3] - RG.rest_matrix(ld)[:3, 3])
            lean, widest = max((lean, widest), (off, f))
        assert (lean > 0.2) == (style == "LIVELY"), lean
        sc.frame_set(widest)                        # the check and the sheet asked for while the load leans the most
        lifting.forget()
        LP.forget()
        lifting.plan(sc).path_anim = a.name
        LP.check(sc, c, ld, build=False)
        st, words = lifting_plan.steps(sc, c, ld)
        inf = lifting_plan.info(sc, c, ld, words, st)
        sheets[style] = (inf.lines, [vars(r) if hasattr(r, "__dict__") else repr(r) for r in inf.rows], inf.legs,
                         [x for x in inf.notes if x != LS.SWINGS])
        assert (LS.SWINGS in inf.notes) == (style == "LIVELY")
        assert LS.sheet_pdf(inf, st)[:4] == b"%PDF"
        animation.clear_keys(sc, forget=True)
        bpy.context.view_layer.update()
    clear = {r[2] for x in got["NONE"] for r in x["rows"] if r[0] == "CLR"}
    assert len(clear) > 3 and all(v.endswith(" m") for v in clear), clear      # measured, and not one number all along
    for k, (x, y) in enumerate(zip(got["NONE"], got["LIVELY"])):
        for key in x:
            assert x[key] == y[key], (1 + 6 * k, key)
    for x, y in zip(sheets["NONE"], sheets["LIVELY"]):
        assert len(x) == len(y)
        for p, q in zip(x, y):
            if isinstance(p, dict) and p.get("t") is not None:       # the worst moment: the sheet shows whole frames
                assert abs(p["t"] - q["t"]) < 0.05
                p, q = {**p, "t": 0}, {**q, "t": 0}
            assert to_mm(repr(p)) == to_mm(repr(q))


def test_the_still_places_are_those_of_a_load_that_hangs_straight(registered):
    """``swing.Still`` / ``still`` (worked out, nothing touched) against ``swing.straight`` (the scene itself), for the
    parts (held by a Child Of), the slings, the hook block and a part that does not hang."""
    sc = R._new(None)
    c, ld, a, _h = lift(sc, "LIVELY")
    n = bake(sc, a)
    obs = lifting.load_parts(ld) + [ld.hang] + [r.obj for r in ld.rig_objects if r.obj is not None] + \
        list(lifting.crane_objects(sc, c))
    most = 0.0
    for f in range(1, n + 1, 25):
        sc.frame_set(f)
        now = [np.array(o.matrix_world) for o in obs]
        many = swing.Still(sc)
        said = [(many(o), swing.still(o)) for o in obs]
        assert all(np.array_equal(np.array(o.matrix_world), w) for o, w in zip(obs, now))
        with swing.straight(sc):
            true = [np.array(logic.world(o)) for o in obs]     # (a hidden part too)
        for o, (p, q), t in zip(obs, said, true):
            assert np.allclose(p, t, atol=2e-5) and np.allclose(q, t, atol=2e-5), (f, o.name)
        most = max(most, max(np.abs(w[:3, 3] - t[:3, 3]).max() for w, t in zip(now, true)))
    assert most > 0.2


def test_the_ground_row_does_not_blink_while_the_load_swings(registered):
    """A load that hangs 4 cm over a deck: leaning, its corner is in the deck; hanging still it is clear."""
    sc = R._new(None)
    c, ld, a, hoist = lift(sc, "LIVELY")
    n = bake(sc, a)
    angle = swing.LAST[0]["angle"]
    f = int(np.argmax(angle)) + 1
    sc.frame_set(f)
    leaning = RG.load_points(ld)[:, 2].min()
    still = LP.load_bottom(ld)
    assert still - leaning > 0.03, (still, leaning)
    me = bpy.data.meshes.new("Deck")
    top = (still + leaning) / 2.0 + 0.012
    me.from_pydata([(-60, -60, top), (60, -60, top), (60, 60, top), (-60, 60, top)], [], [(0, 1, 2, 3)])
    sc.collection.objects.link(bpy.data.objects.new("Deck", me))
    sc.frame_set(f)
    bpy.context.view_layer.update()
    assert LP.ground_row(sc, ld, force=True) is None
    assert RG.ground_problem(sc, ld) == ""
    # … and nothing was moved by asking
    assert RG.load_points(ld)[:, 2].min() == pytest.approx(leaning, abs=1e-6)
    assert n > f


def riders(ld, motion) -> list:
    return [ld.hang] + [r.obj for r in ld.rig_objects if r.obj is not None] + list(lifting.load_parts(ld))


@pytest.mark.parametrize("what", ["points", "wraps", "wraps_spreader", "wraps_across", "own"])
def test_what_hangs_in_the_hook_swings_rigidly_with_it(registered, what, tmp_path):
    """Lift points with their links in the hook, slings round a part, a spreader (built in and with a model of its own)."""
    import lifting_page_scenes as L
    from swing_scenes import anim, step
    sc, ld, _s = L.MAKERS[what](L.make_step(tmp_path))
    c = next(x for x in lifting.plan(sc).cranes if x.name == ld.hung_on)
    assert c.load_swing == "CALM"
    c.load_swing = "LIVELY"
    slew = joints.find(sc, lifting.prefix(c) + lifting.rig_of(c).role["slew"])
    a = anim(sc, "25")
    step(a, slew, 0.0, 3.0, joints.get_value(slew) + math.radians(30.0))
    n = bake(sc, a)
    r = swing.LAST[0]
    assert math.degrees(r["angle"].max()) > 1.0
    motion = swing.crane_hoist(sc, c).motion
    ref, names = None, None
    for f in sorted({1, int(np.argmax(r["angle"])) + 1, n // 2, n}):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        obs = riders(ld, motion)
        inv = np.linalg.inv(np.array(motion.evaluated_get(dg).matrix_world, dtype=float))
        rel = np.array([inv @ np.array(o.evaluated_get(dg).matrix_world, dtype=float) for o in obs])
        if ref is None:
            ref, names = rel, [o.name for o in obs]
            assert len(names) > 3
        off = np.abs(rel - ref).max(axis=(1, 2))
        assert off.max() < 5e-4, (f, names[int(np.argmax(off))], off.max())


def test_a_load_on_two_cranes_is_said_in_the_lifts_box(registered):
    import test_lifting_multi_app as A
    from fresing_render.blender import ops_multi_window as OM
    sc, c1, c2, _ld, it = A._two_cranes_and_a_beam()
    c1, c2 = (next(x for x in lifting.plan(sc).cranes if x.name == r.crane) for r in it.cranes)
    assert c1.load_swing == c2.load_swing == "CALM" and not swing.swings(sc, c1)
    t = Texts()
    OM.draw_lift(t, bpy.context, it, 1)
    assert "hangs straight" in " ".join(t.out)


def test_on_a_loader_cranes_fixed_hook_the_load_hangs_straight(registered):
    """That hook hangs on the boom's end, not on the hoist: slings that swing with the hoist would swing out of it."""
    sc = R._new(None)
    c = lifting.place(bpy.context, os.path.join(R.DATA, "lifting", "KB-100"), (0, 0, 0), 0.0)
    seen = {}
    for hook in ("ROPE", "FIXED"):
        c.hook_choice = hook
        words = row_words(sc, c)
        picked, notes = swing._pick(sc)
        c.load_swing = "LIVELY"                                     # asked for by hand: Build says why it does not
        assert len(swing._pick(sc)[1]) == (hook == "FIXED")
        c.load_swing = "CALM"
        seen[hook] = (swing.swings(sc, c), [j.name for j in picked], len(notes), len(words))
        assert (" ".join(w for w in words if w).endswith(ui_lifting.PINNED)) == (hook == "FIXED")
    assert seen["ROPE"][:3] == (True, [lifting.prefix(c) + "Hoist"], 0) and seen["FIXED"][:3] == (False, [], 0)
    assert seen["ROPE"][3] == seen["FIXED"][3]                      # the rows below stay where they are


def test_an_own_crane_starts_calm(registered):
    """Set up a crane…: the hoist its Hook step makes."""
    from mathutils import Vector
    from fresing_render.blender import setup_crane as SC
    sc = R._new(None)
    from fresing_render.blender import build
    me = bpy.data.meshes.new("Block")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)])
    ob = bpy.data.objects.new("Block", me)
    ob[build.PROP_KIND] = "part"
    sc.collection.objects.link(ob)
    root = bpy.data.objects.new("Crane", None)
    root[build.PROP_KIND] = "assembly"
    sc.collection.objects.link(root)
    ob.parent = root
    bpy.context.view_layer.update()
    got = SC.make_hook(sc, ob, Vector((0.0, 0.0, 5.0)))
    assert joints.find(sc, got["hoist"]).swing == "CALM"


def test_a_film_is_not_marked_old_by_placing_a_crane(registered):
    sc = R._new(None)
    _c, _ld, a, _h = lift(sc, "CALM")
    bake(sc, a)
    assert not sc.get(animation.STALE)
    c = lifting.place(bpy.context, os.path.join(R.DATA, "lifting", "KB-20"), (30, 0, 0), 0.0)
    if sc.fresing.anim_baked:
        assert not sc.get(animation.STALE)
        c.load_swing = "LIVELY"
        assert sc.get(animation.STALE)
