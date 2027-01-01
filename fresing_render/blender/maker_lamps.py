"""The workshop's lamps, quick to render (task 0820c; measured: ``tasks/0820c/``).

Three things. Only the second one shows: a hall on a big site is as bright inside as it should be (the render's clamp took up to a
third of its light away, ``tasks/layout/0820c.md``).

1. On a site with more than ``SMALL`` lamps those of the halls far from the camera hang on a second light that takes no part
   in multiple importance sampling (``quick_light``). Cycles tried EVERY lamp for every ray that flew on (200 halls = 3,719
   lamps: 113 s for a picture from outside, 13 s without lamps). Not near the camera (``CLOSE``): the render's clamp takes
   more from that light when it is seen through a window (13 % darker panes). ``sync_for_render`` says which are near.
2. By day a camera inside a hall gets the light of that hall's lamps only: the light choice of Cycles was spent on the
   other 199 halls (``halls`` writes each hall's box on its lamps, the nodes compare it with the camera at every frame).
   Not in the 3D view, not after dark – there the windows of the other halls shine.
3. ``sync_for_render``: with few lamps round the camera Cycles' light tree is switched off: it picks lamps worse than chance
   does in a hall (all lamps alike, half of them hidden by their own shade). Every other picture has it on.
"""

from __future__ import annotations

import bpy
import numpy as np

NEAR = "By day"                 # the node group's switch: a camera in a hall sees by that hall's lamps only
LO, HI = "fr_lo", "fr_hi"       # on each lamp's point: the box of its building
QUICK = "fr_quick"              # on each lamp's point: 1 = it hangs on the second light
SMALL = 150                     # lamps on the site: up to here all of them hang on the first light, as before 0820c
CLOSE = 100.0                   # m from the camera to a building: its lamps hang on the first light
FEW = 60                        # lamps round the camera: up to here chance picks better than the light tree
ROOF = 30.0                     # m over the highest lamp: still in the building
DARK = 4.0                      # degrees of sun height: below it the windows' light counts


def quick_light(lc) -> None:
    """The second light of the lamps, like the first one but for the sampling (made here when it is missing)."""
    lights = [ob for ob in lc.objects if ob.type == "LIGHT"]
    if not lights:
        return
    first = lights[0]
    new = len(lights) < 2
    if new:
        data = first.data.copy()
        data.name = first.data.name + " quick"
        lc.objects.link(bpy.data.objects.new(first.name + " quick", data))      # (picked by name order: after the first)
        lights = [ob for ob in lc.objects if ob.type == "LIGHT"]
    a, b = first.data, lights[1].data
    for key in ("energy", "color", "shadow_soft_size", "specular_factor", "diffuse_factor", "transmission_factor"):
        v = getattr(a, key)
        if getattr(b, key) != v:
            setattr(b, key, v)
    if b.cycles.use_multiple_importance_sampling:
        b.cycles.use_multiple_importance_sampling = False
    if new:
        from . import maker_cleanup
        maker_cleanup.made(lights[1], "lamp")
        maker_cleanup.made(b, "lamp")


def tree(g) -> None:
    """The nodes of "FR ws lamps": the light on every point; by day, in a picture, with the camera in a hall: on that hall's."""
    light = g.nodes.get("light")
    lc = light.inputs[0].default_value if light is not None else None
    g.nodes.clear()
    if not any(it.name == NEAR for it in g.interface.items_tree):
        g.interface.new_socket(NEAR, in_out="INPUT", socket_type="NodeSocketBool")
    N, L = g.nodes, g.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    info = N.new("GeometryNodeCollectionInfo")      # lights come along only inside an instanced collection
    info.name = "light"
    if lc is not None:
        info.inputs[0].default_value = lc
    info.inputs["Separate Children"].default_value = True
    inst = N.new("GeometryNodeInstanceOnPoints")

    def math(op, a, b=None):
        n = N.new("FunctionNodeBooleanMath")
        n.operation = op
        L.new(a, n.inputs[0])
        if b is not None:
            L.new(b, n.inputs[1])
        return n.outputs[0]

    def beyond(op, name, at):
        """Is the camera on the right side of this corner of the lamp's building (all three axes)?"""
        a = N.new("GeometryNodeInputNamedAttribute")
        a.data_type = "FLOAT_VECTOR"
        a.inputs["Name"].default_value = name
        n = N.new("FunctionNodeCompare")
        n.data_type, n.operation, n.mode = "VECTOR", op, "ELEMENT"
        L.new(at, [s for s in n.inputs if s.name == "A" and s.type == "VECTOR"][0])
        L.new(a.outputs["Attribute"], [s for s in n.inputs if s.name == "B" and s.type == "VECTOR"][0])
        return n.outputs[0], a.outputs["Exists"]
    cam = N.new("GeometryNodeInputActiveCamera")
    where = N.new("GeometryNodeObjectInfo")
    where.transform_space = "RELATIVE"
    L.new(cam.outputs[0], where.inputs[0])
    at = where.outputs["Location"]
    over, known = beyond("GREATER_EQUAL", LO, at)
    under, _known = beyond("LESS_EQUAL", HI, at)
    mine = math("AND", math("AND", over, under), known)
    mine.node.name = mine.node.label = "in its hall"
    stat = N.new("GeometryNodeAttributeStatistic")
    stat.data_type = "FLOAT"
    L.new(gi.outputs[0], stat.inputs["Geometry"])
    L.new(mine, [s for s in stat.inputs if s.name == "Attribute" and s.enabled][0])
    some = N.new("FunctionNodeCompare")
    some.data_type, some.operation = "FLOAT", "GREATER_THAN"
    L.new([s for s in stat.outputs if s.name == "Max" and s.enabled][0], some.inputs[0])
    some.inputs[1].default_value = 0.5
    view = N.new("GeometryNodeIsViewport")
    only = math("AND", math("AND", gi.outputs[NEAR], some.outputs[0]), math("NOT", view.outputs[0]))
    L.new(math("OR", mine, math("NOT", only)), inst.inputs["Selection"])
    L.new(gi.outputs[0], inst.inputs["Points"])
    second = N.new("GeometryNodeInputNamedAttribute")
    second.name = second.label = "quick"
    second.data_type = "INT"
    second.inputs["Name"].default_value = QUICK
    inst.inputs["Pick Instance"].default_value = True
    L.new(second.outputs["Attribute"], inst.inputs["Instance Index"])
    L.new(info.outputs[0], inst.inputs["Instance"])
    L.new(inst.outputs[0], go.inputs[0])


def is_new(g) -> bool:
    return g.nodes.get("in its hall") is not None and g.nodes.get("quick") is not None


def halls(ob, site, rooms: dict) -> None:
    """Each lamp's building's box on its point (``rooms`` = {room id: its lamps}, in the points' order)."""
    from . import maker_workshop as MW
    g = ob.modifiers[0].node_group if ob.modifiers else None
    if g is not None and not is_new(g):             # a project from before 0820c
        tree(g)
        if g.nodes["light"].inputs[0].default_value is None:
            g.nodes["light"].inputs[0].default_value = MW._lamp_light()
    me = ob.data
    lo, hi = [], []
    tops: dict = {}
    for rid, pts in rooms.items():
        k = site.of.get(("rooms", rid))
        for p in pts:
            a = tops.setdefault(k, [p[2], p[2]])
            a[0], a[1] = min(a[0], p[2]), max(a[1], p[2])
    for rid, pts in rooms.items():
        k = site.of.get(("rooms", rid))
        b = site.pieces[k].box if k is not None else (0.0, 0.0, 0.0, 0.0)
        low = min([r.level for r in site.pieces[k].rooms] or [0.0]) if k is not None else 0.0
        lo += [(b[0], b[1], low - 0.5)] * len(pts)
        hi += [(b[2], b[3], tops[k][1] + ROOF if pts else 0.0)] * len(pts)
    if len(lo) != len(me.vertices) or not lo:
        return
    for name, rows in ((LO, lo), (HI, hi)):
        a = me.attributes.get(name) or me.attributes.new(name, "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", np.asarray(rows, np.float32).ravel())
    _hang(me, np.full(len(lo), len(lo) > SMALL))


def _hang(me, far) -> None:
    """The points ``far`` on the second light, the others on the first (only written when that changes)."""
    a = me.attributes.get(QUICK) or me.attributes.new(QUICK, "INT", "POINT")
    had, now = np.empty(len(far), np.int32), np.asarray(far, np.int32)
    a.data.foreach_get("value", had)
    if not np.array_equal(had, now):
        a.data.foreach_set("value", now)
        me.update()


def _boxes(me):
    """(lo, hi) of each lamp's building, or None."""
    n = len(me.vertices)
    if not n or LO not in me.attributes or HI not in me.attributes:
        return None
    lo, hi = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.attributes[LO].data.foreach_get("vector", lo)
    me.attributes[HI].data.foreach_get("vector", hi)
    return lo.reshape(-1, 3), hi.reshape(-1, 3)


def _far(me, places):
    """Which lamps hang in a building further than ``CLOSE`` from every one of ``places`` (a film: at every frame, so no
    window changes on the way); none on a small site or where nobody knows the places."""
    n, b = len(me.vertices), _boxes(me)
    places = np.unique(np.round(np.asarray(places, float).reshape(-1, 3), 1), axis=0)
    if n <= SMALL or b is None or not np.isfinite(places).all():
        return np.full(n, n > SMALL)
    far = np.ones(n, bool)
    for p in places:
        off = np.maximum(np.maximum(b[0] - p, p - b[1]), 0.0)[:, :2]
        far &= (off ** 2).sum(axis=1) > CLOSE ** 2
    return far


def by_day(scene) -> bool:
    """Is it so light outside that nobody sees another hall's lamps shine through its windows? (The light ``world.apply``
    gives; a sky by the clock whose sun moves in the film: no.)"""
    from ..core import surroundings as env, weather as core
    from . import weather
    s = scene.fresing
    if weather.sky_on(scene):
        return "sun_el" not in weather.keyed(scene) and core.sun_of(weather.state(scene))[0] > DARK
    if s.background == "HDRI" or not (s.lighting == "SKY" or s.background == "SKY" or s.background in env.SKY_LIT):
        return False
    return s.light_strength >= 0.3 and (s.sky_weather == "OVERCAST" or s.sun_elevation > DARK)


def _around(ob, places) -> int | None:
    """How many lamps hang in the building every one of ``places`` lies in; None: one lies in none."""
    b = _boxes(ob.data)
    if b is None:
        return None
    lo, hi = b
    most = 0
    for p in np.asarray(places, float).reshape(-1, 3):
        k = int(np.count_nonzero(((p >= lo) & (p <= hi)).all(axis=1)))
        if not k:
            return None
        most = max(most, k)
    return most


def sync_for_render(scene, places=None) -> None:
    """Before a picture (or a film: ``places`` = where its camera is, frame by frame): the lamps' light as it is cheapest
    for this camera. Only settings and which light each lamp hangs on, no object."""
    from . import maker_workshop as MW
    from .render import _set
    few = False
    ob = MW.lamp_object(scene)
    if ob is not None and ob.modifiers and scene.camera is not None:
        g = ob.modifiers[0].node_group
        day = by_day(scene)
        if g is not None and is_new(g):
            key = next(it.identifier for it in g.interface.items_tree if it.name == NEAR)
            sock = getattr(ob.modifiers[0].properties.inputs, key)
            _set(sock, "value", day)
        at = [scene.camera.matrix_world.translation] if places is None else places
        if g is not None and is_new(g):
            if len(ob.data.vertices) > SMALL:
                quick_light(g.nodes["light"].inputs[0].default_value)
            _hang(ob.data, _far(ob.data, at))
        n = _around(ob, at)
        few = n is not None and n <= FEW and (day or len(ob.data.vertices) <= FEW) and is_new(g) and not ob.hide_render \
            and _others(scene) <= FEW - n
    _set(scene.cycles, "use_light_tree", not few)


def sync_for_film(scene, last: int) -> None:
    """``sync_for_render`` for a film: its camera's place at every frame (to ``last``); one that something else carries or that is changed
    on the way (a marker): nobody knows here where it goes – the light tree stays on."""
    from . import maker_workshop as MW, sea_cut
    if MW.lamp_object(scene) is None or scene.camera is None:
        return
    cam = scene.camera
    if cam.parent is not None or len(cam.constraints) or any(m.camera is not None for m in scene.timeline_markers):
        sync_for_render(scene, [(np.inf,) * 3])
        return
    first = min(scene.frame_start, int(last))
    sync_for_render(scene, sea_cut.camera_places(scene, cam, range(first, max(scene.frame_end, int(last)) + 1)))


def _others(scene) -> int:
    """How many lights there are besides the lamps (a vehicle's, the user's own)."""
    return sum(1 for d in bpy.data.lights if not d.name.startswith("FR ws lamp") for _ in range(d.users))
