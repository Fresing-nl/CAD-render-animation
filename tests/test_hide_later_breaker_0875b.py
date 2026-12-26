"""Task 0875b, the independent tester's own driver: long random runs of everything a user can do – hide, show, show only,
Blender's own eye and H, collections, moves, joints, clicks, undo, redo, save and open, a built film, objects added, removed,
renamed, re-parented and doubled, modifiers, instances, a second scene and a second view layer, a model update – with the
idle work (``hover.warm_step``) and the resting mouse at any place between them. After a step the app's answer is held
against one made from nothing: the picture and every place after Blender was made to put its order of work together, a ray
through boxes made anew and Blender's own ray, the part tree, the side panel's kept answers.

The seeds and their number can be raised by hand: FRESING_BREAKER_SEEDS=0-200 FRESING_BREAKER_STEPS=200.
FRESING_BREAKER_LENIENT=1 steps past the faults found on 25 Dec 2026 (each has a test of its own below), to look for others."""

import math
import os
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (  # noqa: E402
    animation, build, hide_later, hover, joints, logic, panel_cache, pick, reimport, tour, tree)

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
STEPS = int(os.environ.get("FRESING_BREAKER_STEPS", "60"))
CHECK = float(os.environ.get("FRESING_BREAKER_CHECK", "0.3"))         # how often a step is followed by a check
KIND = (build.PROP_KIND, "part")


def seeds(default):
    raw = os.environ.get("FRESING_BREAKER_SEEDS", "")
    if not raw:
        return range(default)
    a, _, b = raw.partition("-")
    return range(int(a), int(b or a) + 1)


# ---------------------------------------------------------------------------------------------------------- the projects

@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    hide_later.ALWAYS[0] = False
    fresing_render.unregister()


@pytest.fixture(scope="module")
def plain(tmp_path_factory, addon):
    """The test crane as imported: no object with a modifier, nothing that brings instances."""
    folder = str(tmp_path_factory.mktemp("plain"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = folder
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    path = os.path.join(folder, "plain.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


@pytest.fixture(scope="module")
def film(tmp_path_factory, addon):
    """The Learning hub's crane: joints, lead motions, exploded view, animations; one of them with a Hide and a Show."""
    folder = str(tmp_path_factory.mktemp("film"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    ts = tour.SETS["crane"]
    sc = tour._fresh(ts.models, folder, ts.quality)
    b = tour.Build(sc, folder, "0875b")
    ts.build(b)
    a = tour._animation(b, "Breaker")
    tour._joint_step(a, "Boom", 0.0, 0.8, math.radians(20))
    for kind, at in (("HIDE", 0.2), ("SHOW", 0.5)):
        s = a.blocks.add()
        ob = tour._ob(sc, "TROLLEY.ASM")
        s.kind, s.start, s.target_uid, s.target_name = kind, at, ob[build.PROP_UID], "TROLLEY.ASM"
    path = os.path.join(folder, "film.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


@pytest.fixture(autouse=True)
def waits():
    hide_later.ALWAYS[0] = True
    yield
    hide_later.ALWAYS[0] = False
    hide_later._on_load()


def opened(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    bpy.context.view_layer.update()
    bpy.ops.ed.undo_push(message="opened")
    return bpy.context.scene


# ------------------------------------------------------------------------------------------------- the answers compared

def parts(sc):
    return sorted((o for o in sc.objects if o.get(KIND[0]) == KIND[1]), key=lambda o: o.name)


def models(sc):
    return sorted((o for o in sc.objects if o.get(KIND[0]) in build.MODEL_KINDS), key=lambda o: o.name)


def mat(m):
    return tuple(round(v, 4) + 0.0 for row in m for v in row)


def in_open_collections(vl) -> set:
    """Objects of ``vl`` that no hidden collection keeps out of the updates."""
    out, todo = set(), [vl.layer_collection]
    while todo:
        lc = todo.pop()
        if not (lc.exclude or lc.hide_viewport or lc.collection.hide_viewport):
            out.update(o.name for o in lc.collection.objects)
            todo += lc.children
    return out


def place(ob, opened_):
    """``logic.world``, or None below a thing in a hidden collection: Blender itself does not keep those (after an undo it
    stands at the origin until the next new order of work, on main too)."""
    x = ob
    while x is not None:
        if x.name not in opened_:
            return None
        x = x.parent
    return mat(logic.world(ob))


def picture(vl) -> dict:
    """What Blender draws of a view layer and what it says of each object."""
    vl.update()
    dg = vl.depsgraph
    out = {"drawn": sorted((i.object.name, i.is_instance, mat(i.matrix_world)) for i in dg.object_instances
                           if i.object.visible_get() or i.is_instance)}
    opened_ = in_open_collections(vl)
    for o in vl.objects:
        e = o.evaluated_get(dg)
        out[o.name] = {"seen": o.visible_get(view_layer=vl), "eye": o.hide_get(view_layer=vl), "view": o.hide_viewport,
                       "render": o.hide_render, "selected": o.select_get(view_layer=vl), "eval render": e.hide_render,
                       "eval view": e.hide_viewport}
        if o.type == "MESH" and o.visible_get(view_layer=vl):
            co = np.empty(3 * len(e.data.vertices), np.float32)
            e.data.vertices.foreach_get("co", co)
            out[o.name]["shape"] = (len(co) // 3, [round(float(v), 3) for v in co[:3]], round(float(np.abs(co).sum()), 2),
                                    [m.name if m else "" for m in e.data.materials])
        if vl == bpy.context.view_layer:                          # (an object's kept place is the shown scene's)
            out[o.name]["at"] = place(o, opened_)
    return out


def differ(a: dict, b: dict) -> dict:
    out = {}
    for k in {**a, **b}:
        x, y = a.get(k), b.get(k)
        if x == y:
            continue
        if k == "drawn":
            if len(x) != len(y) or any(p[:2] != q[:2] or max(abs(u - v) for u, v in zip(p[2], q[2])) > 3e-4
                                       for p, q in zip(x, y)):
                xs, ys = {p[:2] for p in x}, {p[:2] for p in y}
                out[k] = ("drawn before only", sorted(xs - ys), "after only", sorted(ys - xs), len(x), len(y))
            continue
        d = {n: (x.get(n), y.get(n)) for n in {**(x or {}), **(y or {})} if (x or {}).get(n) != (y or {}).get(n)} \
            if x and y else (x, y)
        if isinstance(d, dict) and None not in d.get("at", (None,)) and max(abs(u - v) for u, v in zip(*d["at"])) < 3e-4:
            del d["at"]
        if d:
            out[k] = d
    return out


def new_order():
    """Blender puts its order of work together again, for every view layer (an ordinary write of a switch)."""
    ob = bpy.data.objects[0]
    ob.hide_viewport = ob.hide_viewport


def some_rays(sc, rnd, n):
    ps = parts(sc)
    out = []
    for _k in range(n):
        t = logic.world(rnd.choice(ps)).translation if ps else Vector()
        eye = t + Vector([rnd.uniform(-1, 1) for _ in "xyz"]).normalized() * rnd.uniform(1, 20)
        aim = t + Vector([rnd.uniform(-0.3, 0.3) for _ in "xyz"])
        out.append((eye, (aim - eye).normalized()))
    return out


def answer(r, o):
    return (None, 0.0) if not r[0] else (getattr(r[4], "original", r[4]).name, (Vector(r[1]) - o).length)


def same_hit(a, b, why):
    """The same part, or – two faces at one distance – a tie."""
    (na, ta), (nb, tb) = a, b
    assert (na is None) == (nb is None) and abs(ta - tb) < 2e-4 * max(1.0, ta), (why, a, b)
    return na == nb


def check_rays(sc, rnd, n=6):
    dg = bpy.context.evaluated_depsgraph_get()
    rays = some_rays(sc, rnd, n)
    kept = [answer(hover.ray(sc, dg, o, d), o) for o, d in rays]
    idx = hover.box_index(sc, dg)
    now = [answer(hover.ray(sc, dg, o, d), o) for o, d in rays]
    b, m = dict(hover._B), dict(hover._MBOX)
    hover._MBOX.clear()
    want = hover._Index(sc, dg, ("fresh",))
    hover._MBOX.clear()
    hover._MBOX.update(m)
    if idx is not None:
        assert [o.name for o in idx.objs] == [o.name for o in want.objs], "the parts a ray can meet"
        for x, y in ((idx.boxes, want.boxes), (idx.loose, want.loose)):
            assert x.lo.shape == y.lo.shape and np.allclose(x.lo, y.lo, atol=1e-7) and np.allclose(x.hi, y.hi, atol=1e-7)
    for k, (o, d) in enumerate(rays):
        blender = answer(sc.ray_cast(dg, o, d), o)
        got = want.ray(dg, o, d)
        for a in (kept[k], now[k]):
            same_hit(a, blender, "against Blender's own ray")
            if got is not None:
                same_hit(a, answer(got, o), "against fresh boxes")
    assert hover._B["gen"] == b["gen"]


def check_tree(sc):
    bpy.context.view_layer.update()
    kept, fresh = logic.cached_tree(sc), logic.Tree(sc)
    assert {k: sorted(o.name for o in v) for k, v in kept.kids.items()} \
        == {k: sorted(o.name for o in v) for k, v in fresh.kids.items()}         # (the order: also other on main)
    assert {o.name for o in panel_cache.model_roots(sc)} == {o.name for o in build.model_roots(sc)}
    assert panel_cache.part_count(sc) == sum(1 for _ in build.iter_parts(sc))
    can = {o for o in bpy.context.view_layer.objects if o.visible_get() and not o.hide_select}
    if pick._SEL["ok"] is not None:
        assert pick._SEL["ok"] == can, "the kept set of what a click may select"
    if pick._SEL["objs"] is not None:
        assert pick._SEL["objs"] == set(bpy.context.selected_objects), "the kept selection"


def check(sc, rnd, layers=None):
    vl = bpy.context.view_layer
    layers = [vl] if layers is None else layers
    if os.environ.get("FRESING_BREAKER_LENIENT") and hide_later.waiting():       # by hand: past the fault of
        layers = [vl]                                 # test_another_scene_and_view_layer_…, looking for others
    first = [picture(v) for v in layers]
    check_tree(sc)
    check_rays(sc, rnd)
    new_order()
    vl.update()
    second = [picture(v) for v in layers]
    bad = {(v.id_data.name, v.name): d for v, d in ((v, differ(a, b)) for v, a, b in zip(layers, first, second)) if d}
    assert not bad, bad
    check_tree(sc)
    check_rays(sc, rnd, 3)


# ----------------------------------------------------------------------------------------------------------- the actions

class Run:
    def __init__(self, path, seed, folder, monkeypatch, other_layers=False):
        self.rnd = random.Random(seed)
        self.folder, self.n, self.done = str(folder), 0, []
        self.warm = None
        self.other_layers = other_layers
        self.dirty = False
        if self.rnd.random() < 0.5:                                # the crane is small: Blender's Hide on a selection
            monkeypatch.setattr(logic, "EYES_FEW", self.rnd.choice((0, 5)))
            monkeypatch.setattr(logic, "FLAGS_FEW", self.rnd.choice((0, 3)))
        opened(path)

    @property
    def sc(self):
        return bpy.context.scene

    @property
    def layers(self):
        out = [bpy.context.view_layer]
        if self.other_layers:
            out += [v for s in bpy.data.scenes for v in s.view_layers if v != out[0]]
        return out

    def one(self, of=None):
        pool = list(of if of is not None else models(self.sc))
        return self.rnd.choice(pool) if pool else None

    def some(self):
        pool = models(self.sc)
        return self.rnd.sample(pool, min(len(pool), self.rnd.choice((1, 1, 2, 5, 12))))

    def pick_some(self):
        have = set(bpy.context.view_layer.objects)
        return [o for o in self.some() if o in have]

    # hide and show
    def a_hide(self):
        logic.set_hidden_many(self.some(), True)

    def a_show(self):
        hid = [o for o in models(self.sc) if o.hide_viewport]
        logic.set_hidden_many(self.rnd.sample(hid, self.rnd.randint(1, len(hid))) if hid else self.some(), False)

    def a_flags(self):
        obs = self.some()
        logic.set_visible_flags_many(obs, [self.rnd.random() < 0.5 for _ in obs], select=self.rnd.choice((None, None, True, False)))

    def a_hide_selected(self):
        for o in list(bpy.context.selected_objects):
            o.select_set(False)
        for o in self.pick_some():
            if o.visible_get():
                o.select_set(True)
        bpy.ops.fresing.hide_selected()

    def a_show_all(self):
        bpy.ops.fresing.show_all()

    def a_show_only(self):
        if self.sc.fresing.isolated:
            tree.end_show_only(self.sc)
        else:
            obs = self.some()
            tree.show_only(self.sc, obs, "some")

    def a_exclude(self):
        if self.rnd.random() < 0.5:
            logic.exclude(self.some())
        else:
            logic.restore_excluded(self.sc)

    def a_eye(self):
        o = self.one(bpy.context.view_layer.objects)
        o.hide_set(not o.hide_get())

    def a_switch(self):
        o = self.one(self.sc.objects)
        k = self.rnd.choice(("hide_viewport", "hide_render", "hide_select"))
        setattr(o, k, not getattr(o, k))

    def a_collection(self):
        col = bpy.data.collections.get("breaker")
        if col is None:
            col = bpy.data.collections.new("breaker")
            self.sc.collection.children.link(col)
            for o in self.some():
                col.objects.link(o)
                for c in list(o.users_collection):
                    if c != col and self.rnd.random() < 0.7:
                        c.objects.unlink(o)
        lc = next((c for c in bpy.context.view_layer.layer_collection.children if c.collection == col), None)
        what = self.rnd.randrange(3)
        if what == 0 or lc is None:
            col.hide_viewport = not col.hide_viewport
        elif what == 1:
            lc.hide_viewport = not lc.hide_viewport
        else:
            lc.exclude = not lc.exclude

    def a_rest(self):
        hide_later.finish()

    # places
    def a_move(self):
        o = self.one()
        o.matrix_basis = Matrix.Translation([self.rnd.uniform(-1, 1) for _ in "xyz"]) @ o.matrix_basis

    def a_turn(self):
        o = self.one()
        o.matrix_basis = o.matrix_basis @ Matrix.Rotation(self.rnd.uniform(-2, 2), 4, self.rnd.choice("XYZ"))

    def a_joint(self):
        j = self.one(self.sc.fresing.joints)
        if j is not None:
            joints.set_value(j, self.rnd.uniform(-0.6, 0.9))

    def a_lead(self):
        lm = self.one(self.sc.fresing.lead_motions)
        if lm is not None:
            lm.position = self.rnd.uniform(0, 100)

    def a_frame(self):
        self.sc.frame_set(self.rnd.randint(1, 30))

    def a_bake(self):
        a = self.sc.fresing.animations.get("Breaker")
        if a is None:
            return
        if self.sc.fresing.anim_baked and self.rnd.random() < 0.6:
            animation.clear_keys(self.sc)
        else:
            animation.bake(self.sc, a)

    # clicks
    def a_click(self):
        o, d = some_rays(self.sc, self.rnd, 1)[0]
        dg = bpy.context.evaluated_depsgraph_get()
        ob, i, _l, _n = hover.cast(self.sc, dg, o, d)
        if i >= 0:
            assert ob.visible_get(), "a click on a hidden part"
            pick.click(bpy.context, ob, 5, 5, extend=self.rnd.random() < 0.3)

    def a_hover(self):
        o, d = some_rays(self.sc, self.rnd, 1)[0]
        hover.look(self.sc, bpy.context.evaluated_depsgraph_get(), o, d)

    def a_select(self):
        obs = self.pick_some()
        for o in obs:
            o.select_set(self.rnd.random() < 0.7)
        bpy.context.view_layer.objects.active = self.one(obs)

    # undo, files
    # (Blender's undo wants the project in memory to be its last step – CLAUDE.md section 8, task 0565 –, as every button
    # of the app leaves it: a step is pushed before an undo when something was done since the last one)
    def a_step(self):
        bpy.ops.ed.undo_push(message=f"step {self.n}")
        self.dirty = False

    def a_undo(self):
        if self.dirty:
            self.a_step()
        if bpy.ops.ed.undo.poll():
            try:
                bpy.ops.ed.undo()
            except RuntimeError:
                pass

    def a_redo(self):
        if not self.dirty and bpy.ops.ed.redo.poll():
            try:
                bpy.ops.ed.redo()
            except RuntimeError:
                pass

    def a_reopen(self):
        path = os.path.join(self.folder, "between.blend")
        before = {o.name: (o.hide_viewport, o.hide_render, o.hide_get()) for o in bpy.context.view_layer.objects
                  if o.animation_data is None}
        bpy.ops.wm.save_as_mainfile(filepath=path)
        opened(path)
        after = {o.name: (o.hide_viewport, o.hide_render, o.hide_get()) for o in bpy.context.view_layer.objects}
        lost = {k: (v, after.get(k)) for k, v in before.items() if after.get(k) != v}
        lost = {k: v for k, v in lost.items() if v != ((False, True, True), (True, True, True))}     # (0381a's sync_disabled:
        #                           not rendered and its eye shut = disabled at every open, as on main)
        assert not lost, ("saved and opened again", lost)
        assert not hide_later.waiting()

    # objects
    def a_new(self):
        p = self.one(parts(self.sc))
        o = bpy.data.objects.new(f"new {self.n}", p.data if p else None)
        o.location = [self.rnd.uniform(-2, 2) for _ in "xyz"]
        self.sc.collection.objects.link(o)

    def a_double(self):
        p = self.one(parts(self.sc))
        if p is None:
            return
        o = p.copy()
        o[build.PROP_UID] = f"copy {self.n}"            # (two of one id: which is the parent hangs on the order; on main too)
        o.location.x += self.rnd.uniform(-1, 1)
        for c in p.users_collection or (self.sc.collection,):
            c.objects.link(o)

    def a_remove(self):
        pool = [o for o in self.sc.objects if o.name.startswith("new ")] or parts(self.sc)[-1:]
        if pool and len(parts(self.sc)) > 6:
            bpy.data.objects.remove(self.rnd.choice(pool))

    def a_rename(self):
        o = self.one()
        o.name = f"{o.name[:12]} r{self.n}"

    @staticmethod
    def of_cylinder(o):
        """A thing the luffing cylinder is worked out from: another parent or a constraint there is a ring in Blender's
        order of work, and then every new order gives other places (on main too)."""
        return "CYL" in o.name.upper() or "LUFF" in o.name or any(
            "CYL" in c.name.upper() or "LUFF" in c.name for c in o.children_recursive)

    def a_parent(self):
        a, b = self.one(), self.one()
        if self.of_cylinder(a) or self.of_cylinder(b):
            return
        if a != b and a not in b.children_recursive and b not in a.children_recursive and b.parent is not None:
            b.parent = a
            if build.PROP_CAD_PARENT in b:
                del b[build.PROP_CAD_PARENT]

    def a_modifier(self):
        p = self.one(parts(self.sc))
        if p is None:
            return
        if len(p.modifiers):
            self.rnd.choice((lambda: p.modifiers.clear(), lambda: setattr(p.modifiers[0], "show_viewport",
                                                                         not p.modifiers[0].show_viewport)))()
        else:
            p.modifiers.new("lift", "DISPLACE").strength = self.rnd.uniform(-0.4, 0.4)

    def a_mesh(self):
        p = self.one(parts(self.sc))
        if p is None or not len(p.data.vertices):
            return
        if self.rnd.random() < 0.5:
            p.data = self.one(parts(self.sc)).data
        else:
            p.data.vertices[0].co = [self.rnd.uniform(-1, 1) for _ in "xyz"]
            p.data.update()

    def a_look(self):
        p = self.one(parts(self.sc))
        if p is not None and len(p.material_slots):
            m = bpy.data.materials.new(f"look {self.n}")
            p.material_slots[0].material = m

    def a_drawn(self):
        """A part whose picture is made by Geometry Nodes: copies of another part's collection."""
        e = bpy.data.objects.get("instancer")
        if e is None:
            e = bpy.data.objects.new("instancer", None)
            self.sc.collection.objects.link(e)
        if e.instance_type == "NONE":
            col = bpy.data.collections.get("breaker")
            if col is None:
                return
            e.instance_type, e.instance_collection = "COLLECTION", col
        elif self.rnd.random() < 0.3:
            e.instance_type = "NONE"
        e.location = (0, 6, self.rnd.uniform(0, 1))

    def a_driver(self):
        """A thing hidden by a driver that reads another one's switch, as a decal's."""
        p = self.one(parts(self.sc))
        o = bpy.data.objects.new(f"new d{self.n}", p.data)
        self.sc.collection.objects.link(o)
        o.location = (0, -5, self.rnd.uniform(0, 2))
        o.parent = p
        for prop in ("hide_viewport", "hide_render"):
            d = o.driver_add(prop).driver
            d.type = "MAX"
            v = d.variables.new()
            v.targets[0].id, v.targets[0].data_path = p, "hide_render"
        logic.drop_driven()

    def a_constraint(self):
        a, b = self.one(parts(self.sc)), self.one(parts(self.sc))
        if a is None or a == b or self.of_cylinder(a) or self.of_cylinder(b):
            return
        if len(a.constraints):
            a.constraints.clear()
        elif not len(b.constraints):
            a.constraints.new("COPY_ROTATION").target = b

    def a_update(self):
        root = next(iter(build.model_roots(self.sc)), None)
        if root is not None and root.get("fr_cache") and os.path.isdir(root["fr_cache"]) and not self.sc.fresing.anim_baked:
            reimport.update_model(bpy.context, root, root["fr_cache"])

    def a_layers(self):
        if not self.other_layers:
            return
        sc = self.sc
        if len(sc.view_layers) < 2:
            sc.view_layers.new("two")
        elif bpy.data.scenes.get("other") is None:
            s2 = bpy.data.scenes.new("other")
            for c in sc.collection.children:
                s2.collection.children.link(c)
        else:
            self.rnd.choice(self.layers).update()

    # the idle work
    def a_warm(self):
        if self.warm is None:
            self.warm = hover.warm_step()
        for _k in range(self.rnd.choice((1, 1, 3, 40))):
            if self.warm() is None:
                self.warm = None
                break

    OFTEN = ("a_hide", "a_show", "a_flags", "a_hide_selected", "a_move", "a_joint", "a_click", "a_undo", "a_redo", "a_step",
             "a_warm", "a_frame", "a_eye")
    CLEAN = ("a_step", "a_undo", "a_redo", "a_rest", "a_hover", "a_warm", "a_reopen")
    RARE = ("a_reopen", "a_update", "a_bake")

    # after these the app is back in Blender's event loop before anything else happens: the scene is updated
    ALONE = ("a_click", "a_select", "a_parent", "a_collection", "a_rename", "a_remove", "a_new", "a_double", "a_driver",
             "a_constraint", "a_modifier", "a_mesh", "a_look", "a_drawn", "a_exclude", "a_eye", "a_switch")

    def plan(self, steps):
        names = sorted(n for n in dir(self) if n.startswith("a_"))
        weights = [6 if n in self.OFTEN else 1 if n in self.RARE else 3 for n in names]
        r = self.rnd
        return [(r.choices(names, weights)[0], r.randrange(10 ** 9), r.random() < 0.6, r.random() < 0.5,
                 "all" if r.random() < CHECK else "some" if r.random() < 0.3 else "") for _ in range(steps)]

    def do(self, name, seed, step, update, look):
        """One action; each has numbers of its own, so a run can be made shorter and still do the same."""
        self.rnd = random.Random(seed)
        self.n += 1
        if name in self.ALONE or name == "a_frame":
            bpy.context.view_layer.update()
        getattr(self, name)()
        if os.environ.get("FRESING_BREAKER_LENIENT") and name in ("a_move", "a_turn", "a_joint", "a_lead", "a_frame",
                                                                      "a_constraint"):
            hide_later._S["still_in"] = set()                     # by hand: past the fault of test_a_part_moved_…
        if name in self.ALONE or update:
            bpy.context.view_layer.update()
        if name not in self.CLEAN:
            self.dirty = True
            if step:
                self.a_step()
        if look == "all":
            check(self.sc, self.rnd, self.layers)
        elif look:
            check_tree(self.sc)
            check_rays(self.sc, self.rnd, 2)

    def go(self, plan):
        for k, row in enumerate(plan):
            try:
                self.do(*row)
            except AssertionError as exc:
                self.failed = plan[:k + 1]
                raise AssertionError(f"after {' '.join(r[0][2:] + ('|' if r[4] else '') for r in plan[:k + 1])}: {exc}") \
                    from exc


@pytest.mark.parametrize("seed", seeds(6))
def test_whatever_is_done_to_the_plain_crane(plain, tmp_path, monkeypatch, seed):
    r = Run(plain, seed, tmp_path, monkeypatch)
    r.go(r.plan(STEPS))


@pytest.mark.parametrize("seed", seeds(6))
def test_whatever_is_done_to_the_moving_crane(film, tmp_path, monkeypatch, seed):
    r = Run(film, 1000 + seed, tmp_path, monkeypatch)
    r.go(r.plan(STEPS))


@pytest.mark.parametrize("seed", seeds(4))
def test_whatever_is_done_with_a_second_scene_and_view_layer(plain, tmp_path, monkeypatch, seed):
    r = Run(plain, 2000 + seed, tmp_path, monkeypatch, other_layers=True)
    r.go(r.plan(STEPS))


INSIDE = ("a_hide", "a_hide_selected", "a_show_only", "a_exclude", "a_flags", "a_move", "a_turn", "a_joint", "a_lead", "a_click",
          "a_look", "a_hover", "a_select", "a_warm", "a_step", "a_eye", "a_mesh", "a_modifier", "a_frame", "a_rename", "a_new", "a_driver",
          "a_constraint", "a_undo", "a_switch", "a_parent")


def inside(run, seed, rounds):
    """Hide, one to three other things, show – all before the mouse rested –, then look; and so on."""
    rnd = random.Random(seed)
    ran = []
    for _k in range(rounds):
        row = [("a_hide", rnd.randrange(10 ** 9), True, True, "")]
        row += [(rnd.choice(INSIDE), rnd.randrange(10 ** 9), True, True, "") for _ in range(rnd.randint(1, 3))]
        row += [(rnd.choice(("a_show", "a_show", "a_show_all")), rnd.randrange(10 ** 9), True, True, "all")]
        ran += row
        try:
            for r in row:
                run.do(*r)
        except AssertionError as exc:
            run.failed = ran
            raise AssertionError(f"in {' '.join(r[0][2:] for r in row)} (round {_k + 1}): {exc}") from exc


@pytest.mark.parametrize("seed", seeds(4))
def test_hide_and_show_before_the_mouse_rests(plain, tmp_path, monkeypatch, seed):
    before = hide_later.STATS["waited"]
    inside(Run(plain, 3000 + seed, tmp_path, monkeypatch), 3000 + seed, STEPS // 4)
    assert hide_later.STATS["waited"] > before


@pytest.mark.parametrize("seed", seeds(4))
def test_hide_and_show_of_the_moving_crane_before_the_mouse_rests(film, tmp_path, monkeypatch, seed):
    before = hide_later.STATS["waited"]
    inside(Run(film, 4000 + seed, tmp_path, monkeypatch), 4000 + seed, STEPS // 4)
    assert hide_later.STATS["waited"] > before


# ------------------------------------------------------------------------------------- the faults, each in its few steps

def one_part(sc, name="WHEEL"):
    p = sc.objects[name]
    assert p.get(KIND[0]) == KIND[1] and p.visible_get()
    return p


def drawn_at(vl, name):
    vl.update()
    return [tuple(round(v, 3) for v in i.matrix_world.translation) for i in vl.depsgraph.object_instances
            if i.object.name == name]


@pytest.mark.parametrize("moved", ["the part", "what carries it", "a joint"])
def test_a_part_moved_while_it_was_hidden_for_a_moment_stands_at_its_new_place(film, moved):
    """Hide, move it (or its carrier, or a joint's slider) before the mouse rested, show: Blender does not work out the
    place of a thing that is out of the picture, and nothing told it that the thing's place is asked again."""
    sc = opened(film)
    vl = bpy.context.view_layer
    p = one_part(sc)
    old = drawn_at(vl, "WHEEL")
    logic.set_hidden_many([p], True)
    vl.update()
    if moved == "a joint":
        j = sc.fresing.joints["Boom"]
        joints.set_value(j, 0.5)
    else:
        o = p if moved == "the part" else p.parent
        o.matrix_basis = Matrix.Translation((0, 2, 0)) @ o.matrix_basis
    vl.update()
    logic.set_hidden_many([p], False)
    got = drawn_at(vl, "WHEEL")
    world = tuple(round(v, 3) for v in logic.world(p).translation)
    new_order()
    want = drawn_at(vl, "WHEEL")
    assert want != old
    assert got == want, "drawn at its old place"
    assert np.allclose(world, want[0], atol=2e-3), "what the app reads as its place"


def second_scene(sc):
    s2 = bpy.data.scenes.new("other")
    for c in sc.collection.children:
        s2.collection.children.link(c)
    v2 = s2.view_layers[0]
    bpy.context.view_layer.update()
    v2.update()
    return v2


def test_a_part_hidden_is_out_of_another_scene_too(plain):
    """A second scene (or a second window on it) that shows the same parts: hidden there at once, as before 0875b."""
    sc = opened(plain)
    v2 = second_scene(sc)
    logic.set_hidden_many([one_part(sc)], True)
    assert not drawn_at(bpy.context.view_layer, "WHEEL")
    assert not drawn_at(v2, "WHEEL") and not sc.objects["WHEEL"].visible_get(view_layer=v2)


def test_a_part_shown_again_is_back_in_another_scene_too(plain):
    """Hidden, then the other scene is put together anew for a reason of its own (a thing added to it), then shown."""
    sc = opened(plain)
    v2 = second_scene(sc)
    p = one_part(sc)
    logic.set_hidden_many([p], True)
    bpy.context.view_layer.update()
    v2.id_data.collection.objects.link(bpy.data.objects.new("added", None))
    v2.update()
    logic.set_hidden_many([p], False)
    assert drawn_at(bpy.context.view_layer, "WHEEL")
    hide_later.finish()                                                       # the mouse rested
    assert drawn_at(v2, "WHEEL") and p.visible_get(view_layer=v2)


def test_a_hide_is_carried_out_though_another_view_layer_was_made_ready(plain):
    """A second view layer that was never shown is put together at a frame change: that is not the shown one's new order,
    and the hidden parts must still leave the updates, and be hidden in the second one."""
    sc = opened(plain)
    vl = bpy.context.view_layer
    v2 = sc.view_layers.new("two")
    vl.update()
    ps = parts(sc)[3:9]
    logic.set_hidden_many(ps, True)
    vl.update()
    sc.frame_set(sc.frame_current + 1)
    hide_later.finish()

    def state():
        vl.update()
        v2.update()
        return ([o.evaluated_get(vl.depsgraph).is_evaluated for o in ps], [o.visible_get(view_layer=v2) for o in ps])
    got = state()
    new_order()
    want = state()
    assert want[1] == [False] * 6
    assert got == want, "(still in the updates, shown in the second view layer)"


def test_a_part_hidden_by_a_driver_is_not_clicked(plain):
    """A driver that hides a part when another thing moves: the update names no scene, and the kept boxes keep the part."""
    sc = opened(plain)
    vl = bpy.context.view_layer
    p = one_part(sc, "COVER")
    ctl = bpy.data.objects.new("switch", None)
    sc.collection.objects.link(ctl)
    d = p.driver_add("hide_viewport").driver
    d.type = "SUM"
    v = d.variables.new()
    v.targets[0].id, v.targets[0].data_path = ctl, "location.x"
    vl.update()
    mid = p.matrix_world @ (sum((Vector(c) for c in p.bound_box), Vector()) / 8)
    eye = Vector((mid.x, mid.y, 60))

    def both():
        vl.update()
        dg = bpy.context.evaluated_depsgraph_get()
        aim = (mid - eye).normalized()
        kept = answer(hover.ray(sc, dg, eye, aim), eye)
        hover.box_index(sc, dg)
        return kept, answer(hover.ray(sc, dg, eye, aim), eye), answer(sc.ray_cast(dg, eye, aim), eye)
    for x in (0.0, 1.0, 0.0, 1.0):
        ctl.location.x = x
        kept, now, blender = both()
        assert (blender[0] == "COVER") == (not x), "the test's own set-up"
        assert same_hit(kept, blender, x) or kept[0] == blender[0]
        same_hit(now, blender, x)


@pytest.mark.parametrize("off_before", [False, True])
def test_a_sticker_goes_with_its_part(plain, off_before):
    """Hide what holds a part with a sticker. ``off_before``: the user had switched the part off in the view (Blender's
    screen icon; it still renders)."""
    from fresing_render.blender import decals
    sc = opened(plain)
    vl = bpy.context.view_layer
    p = one_part(sc, "BOOM")
    decals.add(p, 0, tuple(p.data.polygons[0].center), tuple(p.data.polygons[0].normal), "STICKER", sticker="WARN_HOT")
    vl.update()
    mark = next(o for o in p.children if o.animation_data is not None and o.animation_data.drivers)
    assert mark.visible_get()
    if off_before:
        p.hide_viewport = True
        vl.update()
    logic.set_hidden_many([p.parent, *p.parent.children], True)
    vl.update()
    got = mark.visible_get(), mark.evaluated_get(vl.depsgraph).hide_render, bool(drawn_at(vl, mark.name))
    new_order()
    vl.update()
    want = mark.visible_get(), mark.evaluated_get(vl.depsgraph).hide_render, bool(drawn_at(vl, mark.name))
    assert got == want, "(seen, not rendered, drawn)"
    if not off_before:                                  # (else it stays in the view, on main too)
        assert not want[0] and not want[2]


# ------------------------------------------------------------------------------------- in the moment between, one by one

def between(path, n=3):
    """A project with ``n`` parts just hidden: eyes and switches off, Blender's new order still to come."""
    sc = opened(path)
    names = [o.name for o in parts(sc)][2:2 + n]
    logic.set_hidden_many([sc.objects[x] for x in names], True)
    bpy.context.view_layer.update()
    assert hide_later.waiting()
    return sc, names


def test_between_a_click_never_picks_a_hidden_part(plain):
    sc, names = between(plain, 6)
    rnd = random.Random(5)
    dg = bpy.context.evaluated_depsgraph_get()
    for eye, aim in some_rays(sc, rnd, 300):
        ob, i, _l, _n = hover.cast(sc, dg, eye, aim)
        assert ob is None or ob.name not in names
    check_rays(sc, rnd, 100)


def test_between_a_save_holds_the_whole_hide(plain, tmp_path):
    _sc, names = between(plain)
    path = str(tmp_path / "s.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    hide_later.ALWAYS[0] = False                      # what was left waiting must not reach the other project
    sc = opened(path)
    assert not hide_later.waiting()
    hid = [o.name for o in parts(sc) if o.hide_viewport and o.hide_render and o.hide_get()]
    assert sorted(hid) == sorted(names) == sorted(o.name for o in parts(sc) if not o.visible_get())
    check(sc, random.Random(1))


def test_between_another_project_is_opened(plain, film):
    for a, b in ((plain, film), (film, plain), (plain, plain)):
        between(a)
        sc = opened(b)
        assert not hide_later.waiting() and not hide_later._S["still_in"]
        assert all(o.visible_get() for o in parts(sc)) or a != b
        check(sc, random.Random(2))
        hide_later._tick()
        check(sc, random.Random(3))


def test_between_undo_and_redo(plain):
    sc = opened(plain)
    rnd = random.Random(4)
    for k in range(25):
        names = [o.name for o in rnd.sample(parts(bpy.context.scene), 3)]
        logic.set_hidden_many([bpy.context.scene.objects[x] for x in names], True)
        bpy.ops.ed.undo_push(message=f"hide {k}")
        bpy.ops.ed.undo()
        assert all(bpy.context.scene.objects[x].visible_get() for x in names)
        check(bpy.context.scene, rnd)
        bpy.ops.ed.redo()
        assert not any(bpy.context.scene.objects[x].visible_get() for x in names)
        check(bpy.context.scene, rnd)
        logic.show_every(bpy.context.scene)
        bpy.ops.ed.undo_push(message=f"show {k}")
        check(bpy.context.scene, rnd)
    assert sc is not None


def rendered(sc, path):
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.seed = 1, False, 1
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 64, 48, 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px


def test_between_a_render_leaves_the_part_out(plain, tmp_path):
    sc = opened(plain)
    cam = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
    sc.collection.objects.link(cam)
    cam.location = (3, -14, 3)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    sc.camera = cam
    everything = rendered(sc, str(tmp_path / "a.png"))
    logic.set_hidden_many([sc.objects["BOOM"], sc.objects["PEDESTAL"]], True)
    now = rendered(sc, str(tmp_path / "b.png"))
    hide_later.finish()
    new_order()
    after = rendered(sc, str(tmp_path / "c.png"))
    assert np.abs(everything - after).max() > 0.05
    assert np.allclose(now, after, atol=0.01)
    logic.set_hidden_many([sc.objects["BOOM"], sc.objects["PEDESTAL"]], False)
    assert np.allclose(rendered(sc, str(tmp_path / "d.png")), everything, atol=0.01)


# ---------------------------------------------------------------------------------------- review ids over undo and redo

@pytest.mark.parametrize("seed", seeds(5))
def test_a_things_review_id_lives_over_undo_and_redo(film, seed):
    """Ids are written without an undo step of their own (a mark); then random undo / redo: what still is there and was
    not renamed keeps its id, and no two things hold one."""
    from fresing_render.blender import review_things as R
    sc = opened(film)
    rnd = random.Random(seed)
    given: dict = {}                                                        # (kind, what undo keeps) -> its id
    bpy.ops.ed.undo_push(message="Ready")
    for _k in range(40):
        sc = bpy.context.scene
        what = rnd.randrange(6)
        if what < 2:
            (bpy.ops.ed.undo if what else bpy.ops.ed.redo).poll() and (bpy.ops.ed.undo if what else bpy.ops.ed.redo)()
        elif what < 4:
            kind = rnd.choice(("part", "assembly", "joint", "lead", "animation"))
            rows = list(R._rows(sc, kind))
            ref, ins, _o = rnd.choice(rows)
            tid = R.give_id(sc, kind, ref, ins)
            key = ref.session_uid if kind in ("part", "assembly") else ref.motion.session_uid if kind == "joint" else ref.name
            given[kind, key] = tid
        else:
            o = rnd.choice(parts(sc))
            o.location.x += 0.1
            bpy.ops.ed.undo_push(message="moved")
        sc = bpy.context.scene
        seen = []
        for kind in ("part", "assembly", "joint", "lead", "animation"):
            for ref, _ins, _o in R._rows(sc, kind):
                key = ref.session_uid if kind in ("part", "assembly") else ref.motion.session_uid if kind == "joint" \
                    else ref.name
                tid = R.id_of(kind, ref)
                assert tid == given.get((kind, key), tid), (kind, key)
                if (kind, key) in given:
                    seen.append(tid)
        assert len(seen) == len(set(seen)) == len(given)


def test_a_cylinder_follows_a_joint_moved_right_after_its_rod_was_shown_again(film, tmp_path, monkeypatch):
    """Found by a random run of 100 steps, made shorter: the cylinder's rod and a pin hidden, shown one after the other,
    then a joint, no update between the last two. What carries the rod (the cylinder's hidden empties) must move too."""
    r = Run(film, 1147, tmp_path, monkeypatch)
    r.go([("a_hide_selected", 410277123, False, False, ""), ("a_show", 777102520, True, False, ""),
          ("a_show", 806902152, False, False, ""), ("a_joint", 597121428, False, True, "all")])
