"""1036e – the approved pieces through the actual render switch and wear controls."""

SECS = 78      # until a run has recorded it (task 1022)

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import close_up, condition  # noqa: E402
from fresing_render.core import condition as CO  # noqa: E402


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    yield bpy.context.scene
    close_up.drop()


@pytest.mark.parametrize("kind,args", [
    ("spreader", (np.array([[-1., 0.], [1., 0.]]), 5.0)),
    ("beam_clamp", (0.15, 0.015)),
    ("hoist", (0.4, 2.0)),
    ("crane_hook_block", (10.0,)),
])
def test_gear_reaches_the_picture(scene, kind, args):
    from fresing_render.blender import gear_looks
    from fresing_render.core import lifting_shapes as shapes

    shape = getattr(shapes, kind)(*args)
    off = np.eye(4)
    off[0, 3] = 3
    moved = shape.moved(off)
    if kind == "spreader":
        assert moved.far is not None
    me = gear_looks.mesh(kind, moved, np.eye(4), bpy.data.materials.new("body"))
    ob = bpy.data.objects.new(kind, me)
    scene.collection.objects.link(ob)
    gear_looks.two_levels(ob, scene, moved)
    ob.fresing_detail = "CLOSE"
    bpy.context.view_layer.update()
    assert close_up.marks(me)
    hosts = close_up.hosts(scene)
    assert len(hosts) == 1 and len(hosts[0].things) == 1
    assert np.allclose(hosts[0].things[0].M, off)
    assert close_up.show([(ob, hosts[0].things)]) == 1
    fine = next(iter(close_up.forms().values())).data
    assert "fr_cut" in fine.attributes and "fr_wear" in fine.attributes
    assert any(n.type == "GROUP" and n.node_tree.name == condition.NUMBERS
               for m in fine.materials for n in m.node_tree.nodes)
    ob.name = "FR Spreader"
    assert condition._gear_role(ob) == "GEAR"
    condition.dress(scene, [ob], "GEAR", (CO.of("SLIGHT"), "thing", ob))
    assert ob[CO.EDGE][0] == pytest.approx(CO.amounts("GEAR", "SLIGHT")["edge"])
    condition.dress(scene, [ob], "GEAR", (CO.NEW, "thing", ob))
    assert CO.EDGE not in ob
    close_up.drop()
    assert ob.data == me and not close_up.forms()


def test_selected_fitting_and_its_lamp_leave_together(scene):
    from fresing_render.blender import maker_workshop as MW, maker_looks_small as MS, workspaces
    from fresing_render.core import workshop_gen as G, workshop_wall_fittings as S

    workspaces.use_all(scene)
    MW.forget()
    ws = G.make("small", "M", 3).ws
    S.put(ws, "many")
    MW.new_from(scene, ws)
    bpy.context.view_layer.update()
    host, lamp = next((h.ob, t) for h in close_up.hosts(scene) for t in h.things
                      if t.kind == "fitting" and t.recipe["shape"] == "lamp")
    other = MS.carriers(scene)[host[MW.TAG]]
    before = host.data, other.data
    assert close_up.show([(host, [lamp])]) == 1
    assert all(close_up.MODIFIER in ob.modifiers for ob in (host, other))
    assert "fr_lamp_i" in next(iter(close_up.forms().values())).data.attributes
    condition.set_scene(scene, "SLIGHT")
    assert CO.VARY in host
    condition.set_choice(scene, host, "NEW")
    assert CO.EDGE not in host
    condition.set_choice(scene, host, "SLIGHT")
    assert host[CO.EDGE][0] == pytest.approx(CO.amounts("THING", "SLIGHT")["edge"])
    close_up.drop()
    assert all(close_up.MODIFIER not in ob.modifiers for ob in (host, other))
    assert before == (host.data, other.data)


@pytest.mark.parametrize("kind", ["workbench", "cabinet", "desk", "pallet_truck", "shelf", "steel_rack", "drums", "gas_rack", "weld_table", "ibc", "pallet", "tubes", "crates", "sacks"])
def test_supported_from_the_floor(kind):
    """A gap > 3 mm even between the pieces' bounding boxes means nothing could hold one up."""
    from fresing_render.core import workshop_things_close as C
    from fresing_render.core import workshop_things as T
    look = {"cabinet": 2, "workbench": T.BOARD}.get(kind, 0)
    if kind == "sacks":
        f = C.load_form(18)
    elif kind in ("tubes", "crates"):
        f = C.form("pallet", {"tubes": 3, "crates": 11}[kind])
    else:
        f = C.form(kind, look)
    lo, hi = np.array([v.min(0) for v in f.v]), np.array([v.max(0) for v in f.v])
    reached = lo[:, 2] <= 0.003
    new = reached.copy()
    while new.any() and not reached.all():
        rest = np.flatnonzero(~reached)
        linked = np.ones((len(rest), new.sum()), bool)
        for k in range(3):
            linked &= (hi[rest, k, None] + .003 >= lo[new, k]) & (lo[rest, k, None] - .003 <= hi[new, k])
        new[:] = False
        new[rest] = linked.any(1)
        reached |= new
    assert reached.all(), (lo[~reached].min(0), hi[~reached].max(0))


@pytest.mark.parametrize("near", [False, True])
def test_parked_truck(near):
    from fresing_render.core import surroundings as S
    from fresing_render.core import workshop_things as T
    shapes = T.shapes("pallet_truck", 0, *T.KINDS["pallet_truck"].size, near)
    forks = [q for q in shapes if isinstance(q, S.Box) and q.sx > 1]
    assert len(forks) == 2 and forks[0].y == -forks[1].y
    wheels = [q for q in shapes if isinstance(q, S.Tube) and q.mat == "rubber"]
    for q in forks:
        assert q.z + q.sz == pytest.approx(.085)
        rollers = [a for a in wheels if a.p0[1] < q.y < a.p1[1]]
        assert len(rollers) == 2
        assert all(0.08 < a.p0[0] - (q.x - q.sx / 2) < .25 and a.p0[2] == a.r for a in rollers)
    pair = [q for q in wheels if q.r > .08]
    assert len(pair) == 2 and all(q.p0[2] == q.r for q in pair)
    tiller = next(q for q in shapes if isinstance(q, S.Tube) and q.mat == "guard")
    assert tiller.p0[2] < .25 and 0 < tiller.p0[0] - pair[0].p0[0] < .10


def test_mouse_reaches_grommet_and_no_desk_lead_ends_on_floor(monkeypatch):
    from fresing_render.core import workshop_things_close as C
    from fresing_render.core import workshop_things as T
    from fresing_render.core.close_draw import Form

    ends = []
    wire = Form.wire

    def trace(self, mat, path, *args, **kw):
        if mat == "cable":
            ends.append((self.M @ [*path[-1], 1])[:3])
        return wire(self, mat, path, *args, **kw)

    monkeypatch.setattr(Form, "wire", trace)
    for i in range(T.KINDS["desk"].looks):
        ends.clear()
        C.form("desk", i)
        _, depth, h = T.KINDS["desk"].size
        assert any(np.linalg.norm(p - (0, depth / 2 - .045, h)) < .01 for p in ends), ends
        assert all(p[2] > .1 or p[1] > depth / 2 for p in ends), ends


def test_workshop_wear_belongs_to_the_host(scene):
    from fresing_render.blender import maker_workshop as MW, maker_workshop_things as MT, workspaces
    from fresing_render.core import workshop_gen as G

    workspaces.use_all(scene)
    MW.forget()
    MW.new_from(scene, G.make("small", "M", 3).ws)
    bpy.context.view_layer.update()
    from fresing_render.blender import maker_things as place
    assert place.TAG != MT.TAG and place.COLL_TAG != MT.STAMP
    a, b = MT.objects(scene)[:2]
    assert a[CO.START] == b[CO.START] == "NEARLY"
    group = condition.make_set(scene, [a, b])
    condition.set_group(scene, group, "SLIGHT")
    condition.set_choice(scene, a, "NEW")
    assert CO.EDGE not in a
    assert b[CO.EDGE][0] == pytest.approx(CO.amounts("THING", "SLIGHT")["edge"])
    condition.clear_inside(scene, "scene", None)
    condition.set_scene(scene, "SLIGHT")
    assert CO.VARY in a and CO.VARY in b
    condition.set_scene(scene, "NEW")
    assert CO.EDGE not in a and CO.EDGE not in b
