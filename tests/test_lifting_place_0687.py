"""Task 0687 (study 0669 G1): placing and removing a library crane touches only the crane – ONE update of the
project's scene per action (the rig's own small updates run in a scene that holds only the crane), every sorting,
locking, measuring, coupling and pose call handed the crane's own objects, joints or root, and the result the same as
the old way. Blender as a Python module."""

from __future__ import annotations

import contextlib
import inspect
import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "fresing_render", "data")
MACHINE = os.path.join(DATA, "test_machine.step")
CRANE = "AT-40"


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import joints, lifting, logic, sheet, states
    return lifting, joints, logic, sheet, states


def _new():
    lifting = _mods()[0]
    bpy.ops.wm.read_homefile(use_empty=True)
    from fresing_render.blender import workspaces
    sc = bpy.context.scene
    workspaces.use_all(sc)
    sc.fresing.out_folder = "/tmp/fr_lifting_0687"
    assert bpy.ops.fresing.import_step(filepath=MACHINE, quality="draft") == {"FINISHED"}
    lifting.forget()
    bpy.context.view_layer.update()
    return bpy.context.scene


def _item(name=CRANE):
    return os.path.join(DATA, "lifting", name)


@contextlib.contextmanager
def _project_updates(sc):
    """Count the updates of the project's own scene (an update with nothing to do does not count)."""
    got = {"project": 0, "other": 0}

    def on(scene, _dg=None):
        got["project" if scene == sc else "other"] += 1
    bpy.app.handlers.depsgraph_update_post.append(on)
    try:
        yield got
    finally:
        bpy.app.handlers.depsgraph_update_post.remove(on)


@contextlib.contextmanager
def _calls(monkeypatch):
    """Record the calls of the whole-model forms and the scope each was handed (the real form runs; a scope it does
    not take yet – before task 0686 – is dropped for the call, the record keeps it)."""
    lifting, joints, logic, sheet, states = _mods()
    rec = []

    def wrap(mod, name, scope_args):
        real = getattr(mod, name)
        have = inspect.signature(real).parameters
        params = list(inspect.signature(real).parameters)

        def w(*a, **k):
            given = {p: k.get(p) for p in scope_args}
            for i, p in enumerate(params[:len(a)]):
                if p in scope_args:
                    given[p] = a[i]
            rec.append((f"{mod.__name__.rsplit('.', 1)[-1]}.{name}", given))
            return real(*a, **{x: v for x, v in k.items() if x in have})
        sig = inspect.signature(real)
        extra = [inspect.Parameter(p, inspect.Parameter.KEYWORD_ONLY, default=None) for p in scope_args
                 if p not in sig.parameters]
        w.__signature__ = sig.replace(parameters=[*sig.parameters.values(), *extra]) if extra else sig
        monkeypatch.setattr(mod, name, w)
    wrap(logic, "apply_rules", ("objs",))
    wrap(logic, "lock_all", ("objs",))
    wrap(logic, "update_bounds", ("roots",))
    wrap(logic, "refresh_group_materials", ("objs",))
    wrap(joints, "refresh_couplings", ("names",))
    wrap(states, "save_pose", ("joints",))
    yield rec


def _whole(rec):
    """The calls handed no scope (the whole project's)."""
    scope = {"logic.apply_rules": "objs", "logic.lock_all": "objs", "logic.update_bounds": "roots",
             "logic.refresh_group_materials": "objs", "joints.refresh_couplings": "names",
             "states.save_pose": "joints"}
    return [n for n, given in rec if given.get(scope[n]) is None]


def _crane_state(sc, c):
    """Everything a placed crane is: its objects' world places by name, its joints' values, poses, rope, plan item."""
    lifting, joints = _mods()[:2]
    objs = lifting.own_objects(c.root)
    places = {o.name: np.array(o.matrix_world) for o in objs}
    js = {j.name: (j.kind, round(joints.get_value(j), 6), j.follows) for j in lifting.own_joints(sc, c)}
    poses = {p.name: sorted((v.joint, round(v.value, 5)) for v in p.joints) for p in sc.fresing.poses}
    from fresing_render.blender import lifting_rope
    rope = lifting_rope.evaluated_points(sc, c) if lifting_rope.is_reeved(c) else None
    return {"places": places, "joints": js, "poses": poses, "rope": rope, "reeved": c.reeved, "falls": c.falls,
            "pose": c.pose, "cables": [x.name for x in sc.fresing.cables],
            "cylinders": [x.name for x in sc.fresing.cylinders], "hidden": sorted(
                o.name for o in objs if o.hide_get()), "part_groups": {
                o.name: o.get("fr_group", "") for o in sc.objects if "fr_group" in o}, "groups": sorted(g.name for g in sc.fresing.groups)}


# ---------------------------------------------------------------------------------------------------------------------

def test_place_is_one_update_of_the_project_and_its_rig_runs_aside():
    """On 0.2.528: 20 updates of the project's scene for one crane beside a model (15 with new or changed objects);
    beside the 100k ship each was a rebuild of every object's relations (197 s for one crane, study 0669)."""
    lifting = _mods()[0]
    sc = _new()
    with _project_updates(sc) as got:
        c = lifting.place(bpy.context, _item(), (12.0, -3.0, 0.0), math.radians(30))
    assert got["project"] == 1, got
    assert got["other"] > 3, got                    # the rig's own steps: in the crane's scene
    assert lifting.ASIDE_STATS[-1]["updates"] == got["other"]
    assert lifting.ASIDE_STATS[-1]["objects"] >= len(lifting.own_objects(c.root))
    assert bpy.data.scenes.get(lifting.ASIDE_SCENE) is None and len(bpy.data.scenes) == 1
    coll = c.root.users_collection[0]
    assert coll.name in sc.collection.children and coll.users == 1
    assert c.reeved and np.allclose(np.array(c.root.matrix_world)[:3, 3], (12.0, -3.0, 0.0), atol=1e-6)


def test_place_hands_down_only_the_cranes_objects(monkeypatch):
    lifting, joints = _mods()[:2]
    sc = _new()
    with _calls(monkeypatch) as rec:
        c = lifting.place(bpy.context, _item(), (12.0, 0.0, 0.0), 0.0)
    assert _whole(rec) == [], rec
    root = c.root
    own = {o.name for o in lifting.own_objects(root)}
    for name, given in rec:
        if name in ("logic.apply_rules", "logic.lock_all"):
            assert {o.name for o in given["objs"]} <= own, name
        if name == "logic.update_bounds":
            assert [r.name for r in given["roots"]] == [root.name]
        if name == "joints.refresh_couplings":
            assert all(n.startswith(lifting.prefix(c)) for n in given["names"])
        if name == "states.save_pose":
            assert all(n.startswith(lifting.prefix(c)) for n in given["joints"])
    names = [n for n, _g in rec]
    assert names.count("logic.update_bounds") == 1 and "logic.apply_rules" in names
    assert not any(n.startswith("Cable ") for n in (j.name for j in sc.fresing.joints))    # no throw-away rope cable


def test_place_gives_what_the_old_way_gave(monkeypatch):
    """The new place (aside, no throw-away rope cable, the crane made where it stands) against the old order of steps:
    built at the origin, rigged in the project's scene with its rope made a cable, moved, reeved."""
    lifting = _mods()[0]
    from fresing_render.blender import lifting_rope
    sc = _new()
    new = lifting.place(bpy.context, _item(), (12.0, -3.0, 0.0), math.radians(30))
    a = _crane_state(sc, new)

    sc = _new()
    monkeypatch.setattr(lifting, "aside", lambda scene, root: contextlib.nullcontext())
    item = lifting.item_at(_item())
    root = lifting.import_model(bpy.context, item.model)
    old = lifting.rig_model(bpy.context, root, item, "")
    lifting.place_at(old, (12.0, -3.0, 0.0), math.radians(30))
    lifting_rope.reeve(sc, old)
    old = lifting.crane_named(sc, CRANE)
    b = _crane_state(sc, old)

    assert a["joints"] == b["joints"] and a["poses"] == b["poses"]
    assert (a["reeved"], a["falls"], a["pose"], a["cylinders"]) == (b["reeved"], b["falls"], b["pose"], b["cylinders"])
    assert a["cables"] == b["cables"] == [] and a["hidden"] == b["hidden"]
    # the crane's own parts: the very same groups. The project's own: the old way sorted them again too and renamed the
    # group of a part without a CAD colour once the crane brought coloured ones of its kind (its lamps, task 0807b);
    # the new way leaves the project's groups alone
    plain = lambda g: g.removeprefix("No CAD colour \u2013 ")  # noqa: E731
    own = set(a["places"])
    assert {n: g for n, g in a["part_groups"].items() if n in own} == {n: g for n, g in b["part_groups"].items() if n in own}
    assert a["part_groups"].keys() == b["part_groups"].keys()
    assert all(a["part_groups"][n] == plain(b["part_groups"][n]) for n in a["part_groups"] if n not in own)
    b["groups"] = [plain(g) for g in b["groups"]]
    # the old way's throw-away rope cable left an empty "Power cables" group behind; the new way makes none
    assert set(b["groups"]) - set(a["groups"]) <= {"Power cables"} and set(a["groups"]) <= set(b["groups"])
    assert "Power cables" not in set(b["part_groups"].values())
    assert set(a["places"]) == set(b["places"])
    worst, wn = max((float(np.abs(a["places"][n] - b["places"][n]).max()), n) for n in a["places"])
    assert worst < 1e-4, worst
    assert a["rope"].shape == b["rope"].shape and float(np.abs(a["rope"] - b["rope"]).max()) < 1e-4


def test_joint_arrows_hidden_aside_are_hidden_in_the_project():
    lifting = _mods()[0]
    sc = _new()
    c = lifting.place(bpy.context, _item(), (12.0, 0.0, 0.0), 0.0)
    motions = [j.motion for j in lifting.own_joints(sc, c) if j.motion is not None]
    assert motions and all(m.hide_get() for m in motions)
    vl = bpy.context.view_layer
    assert all(m.hide_get(view_layer=vl) for m in motions)


def test_a_rope_that_cannot_be_reeved_stays_one_cable(monkeypatch):
    lifting = _mods()[0]
    from fresing_render.blender import lifting_rope

    def fail(scene, crane):
        raise RuntimeError("no falls")
    monkeypatch.setattr(lifting_rope, "reeve", fail)
    sc = _new()
    c = lifting.place(bpy.context, _item(), (12.0, 0.0, 0.0), 0.0)
    assert not c.reeved
    assert [x.name for x in sc.fresing.cables] == [lifting.prefix(c) + "Hoist rope"] or len(sc.fresing.cables) == 1
    assert bpy.data.scenes.get(lifting.ASIDE_SCENE) is None


def test_a_failed_rig_leaves_no_scene_of_its_own(monkeypatch):
    lifting, _j, _l, sheet, _s = _mods()

    def boom(scene, m):
        raise RuntimeError("a broken sheet")
    monkeypatch.setattr(sheet, "make_cylinders", boom)
    sc = _new()
    with pytest.raises(RuntimeError, match="broken sheet"):
        lifting.place(bpy.context, _item(), (12.0, 0.0, 0.0), 0.0)
    assert bpy.data.scenes.get(lifting.ASIDE_SCENE) is None and len(bpy.data.scenes) == 1
    assert bpy.context.scene == sc


class _Spy:
    """Stands in for ``bpy`` in lifting.py: counts the object removals one by one and the batch removals."""

    def __init__(self):
        self.singles, self.batches = [], []
        spy = self

        class Objects:
            def __getattr__(self, k):
                return getattr(bpy.data.objects, k)

            def __iter__(self):
                return iter(bpy.data.objects)

            def __len__(self):
                return len(bpy.data.objects)

            def remove(self, ob, **k):
                spy.singles.append(ob.name)
                return bpy.data.objects.remove(ob, **k)

        class Data:
            objects = Objects()

            def __getattr__(self, k):
                return getattr(bpy.data, k)

            def batch_remove(self, ids):
                spy.batches.append(len(ids))
                return bpy.data.batch_remove(ids)
        self.data = Data()

    def __getattr__(self, k):
        return getattr(bpy, k)


def test_remove_is_one_removal_and_writes_only_the_couplings_it_breaks(monkeypatch):
    """Remove took every object out one at a time (each a look through the whole file: 45 s beside the 100k ship) and
    wrote every coupling driver of the project again. An outside joint that followed the crane's moves by itself
    after, and only its coupling is written again."""
    lifting, joints = _mods()[:2]
    sc = _new()
    c = lifting.place(bpy.context, _item(), (12.0, 0.0, 0.0), 0.0)
    own = {x.name for x in lifting.own_objects(c.root)}
    part = next(o for o in sc.objects if o.get("fr_kind") == "part" and o.name not in own)
    from mathutils import Vector
    joints.create(sc, "ROTATE", [part], part.matrix_world.translation, Vector((0, 0, 1)), name="Outside")
    joints.set_follows(sc, joints.find(sc, "Outside"), lifting.prefix(c) + "Slew", ratio=1.0)
    bpy.context.view_layer.update()
    n_before = len(bpy.data.objects)
    spy = _Spy()
    monkeypatch.setattr(lifting, "bpy", spy)
    with _calls(monkeypatch) as rec, _project_updates(sc) as got:
        gone = lifting.remove(sc, c)
    monkeypatch.undo()
    assert joints.find(sc, "Outside").follows == ""
    assert [g["names"] for n, g in rec if n == "joints.refresh_couplings"] == [["Outside"]]
    assert [g["roots"] for n, g in rec if n == "logic.update_bounds"] == [[]]
    assert spy.singles == [] and spy.batches and spy.batches[0] >= gone["objects"] > len(own) // 2, (spy.singles, spy.batches)
    assert gone["joints"] > 5 and gone["objects"] > 10
    assert len(bpy.data.objects) <= n_before - gone["objects"]
    assert not any(j.name.startswith(lifting.prefix(c)) for j in sc.fresing.joints)
    assert got["project"] <= 2, got


def test_placing_with_the_mouse_reeves_aside_and_matches_place():
    """Place… with the mouse (ops_lifting's modal): the crane read and rigged with its one-piece rope, moved where the
    click puts it, then ``finish_placing`` – the rope reeved in the crane's own scene (the one-piece cable and the
    cables' collection go meanwhile), the crane measured once. The result is the crane ``place`` makes."""
    lifting = _mods()[0]
    sc = _new()
    a = _crane_state(sc, lifting.place(bpy.context, _item(), (12.0, -3.0, 0.0), math.radians(30)))

    sc = _new()
    item = lifting.item_at(_item())
    root = lifting.import_model(bpy.context, item.model, bounds=False)
    c = lifting.rig_model(bpy.context, root, item, "")
    assert len(sc.fresing.cables) == 1                        # the one-piece rope while it follows the mouse
    lifting.place_at(c, (12.0, -3.0, 0.0), math.radians(30))
    with _project_updates(sc) as got:
        lifting.finish_placing(sc, c)
    c = lifting.crane_named(sc, CRANE)
    assert got["project"] == 1 and got["other"] > 0, got
    assert c.reeved and len(sc.fresing.cables) == 0
    assert bpy.data.scenes.get(lifting.ASIDE_SCENE) is None and len(bpy.data.scenes) == 1
    b = _crane_state(sc, c)
    assert a["joints"] == b["joints"] and a["hidden"] == b["hidden"] and set(a["places"]) == set(b["places"])
    assert max(float(np.abs(a["places"][n] - b["places"][n]).max()) for n in a["places"]) < 1e-4
    assert float(np.abs(a["rope"] - b["rope"]).max()) < 1e-4
