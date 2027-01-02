"""Railway tracks in the scene (task 0904b): the net of 0904a drawn with real sleepers and stones, for a film at eye height
beside the rail as for kilometres seen from the air. The numbers: ``core/rail_track.py``; the looks: ``rail_looks.py``.

- **Saved are only choices:** the net's text – in the terrain's stamp "rails" (``core/rail_bed.py``); without a terrain as ``NET``
  on this module's collection – and the looks that differ from the usual ones (``LOOKS`` on the collection: JSON, track -> what
  is chosen). Everything else is made again: ``save_pre`` empties every mesh here, ``save_post`` / ``load_post`` / undo fill them.
- **Two objects per square of 512 m and look** (tag ``TAG``), standing at the square's middle: rails, bed and paving as a mesh; the
  places of sleepers, joints and weeds as points. One node group each: "FR rail places" puts the shapes on the points – by their
  size in the picture: broken stones and clips near by, plain ones, a box –, only where the camera looks and round it;
  "FR rail bed" leaves out a square the camera does not see and sinks the bed under the real stones. **Nothing runs in Python
  while a film plays or renders.**
- **Shapes** (tag ``SHAPES``): per kind of track and age the six sleepers and six bays of ``core/rail_shapes.py`` / ``rail_ballast.py``,
  per level a collection. The 3D view shows light sleepers and no stones; the stones' meshes are filled just before a render
  (``ready``: 2 – 3 s per kind of track the first time), whoever starts one calls ``sync_for_render``.
- **Turnouts and crossings** (task 0904d): long sleepers, plates and squares of stones are points like the others; what moves – blades,
  levers, lanterns, bridges – are objects of their own (``rail_points.py``).
- The page's calls (0904c): ``put``, ``set_look``, ``remove``; ``net``, ``worked``, ``look``. Each writes what changed, square by
  square. A hook, an undo, a load never make or remove a datablock (CLAUDE.md 8, task 0682): ``new=False``.
"""

from __future__ import annotations

import hashlib
import json
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import rail_ballast as B
from ..core import rail_bed as RB
from ..core import rail_inlay as RI
from ..core import rail_net as N
from ..core import rail_points_shapes as X
from ..core import rail_region_shapes as XR
from ..core import rail_regions as RG
from ..core import rail_shapes as S
from ..core import rail_track as RT
from . import maker_scatter as MS
from . import maker_terrain as MT
from . import rail_looks as RL
from . import rail_points as RP
from . import rail_works

COLL, COLL_TAG = "FR rails", "fr_rails"
NET = "fr_rail_net"               # on the collection, only without a terrain: the net's text
LOOKS = "fr_rail_looks"           # on the collection: {track: {what is chosen}} as JSON
POINTS = "fr_rail_points"         # on the collection: {turnout: {what stands there}} as JSON (``rail_inlay.Chosen``)
KEY = "fr_rail_key"               # what a mesh was written from
TAG = "fr_rail"                   # on an object: "mesh|…" / "places|…"
SHAPES = "fr_rail_shape"          # on a shape and its collection: "kind of track|age|what|level" (and "|region" for a turnout's, not the Netherlands')
SINK_AT = "fr_ra_sink"
PLACES, BED = "FR rail places", "FR rail bed"
GROUP_VERSION = 2
SUNK = 0.15                       # m the terrain is lower under the tracks: the bed's own mesh lies there
AGES = {"NEW": 0.05, "SLIGHT": 0.5, "WORN": 1.0}
TIES = {"close": 6.0, "near": 26.0, "mid": 130.0}        # m (35 mm lens, 1,280 points wide) up to which a level is shown
STONES = {"close": 4.5, "near": 22.0, "mid": 115.0}
RING = 30.0                       # m round the camera where things are there though it does not see them: their shadows
REACH = 4.0                       # m a sleeper with its bay reaches
VIEW_MANY = 4000                  # sleepers in all: from there on the 3D view shows them as boxes
TIMES: dict = {}
_WORKED: dict = {}                # the last net's text -> Worked
FOLLOW: list = []                 # called with (scene, new) after the tracks were drawn: what stands beside them (task 0904f)
READY: list = []                  # called with (scene) just before a picture


# ---------------------------------------------------------------------------------------------------- finding things

def collection(scene):
    """The scene's collection of tracks, or None."""
    tc = MT.collection(scene)
    for parent in ([tc] if tc is not None else []) + [scene.collection]:
        for c in parent.children:
            if c.get(COLL_TAG):
                return c
    return None


def _make_coll(scene):
    c, home = collection(scene), MT.collection(scene) or scene.collection
    if c is None:
        # Undo must keep the link to the parent. Reuse an empty collection from remove().
        c = next((child for child in home.children if child.get(COLL_TAG) == 0 and not child.objects and child.users == 1), None)
        if c is None:
            c = bpy.data.collections.new(COLL)
            home.children.link(c)
        c[COLL_TAG] = 1
    elif c.name not in home.children:                  # task 0904c: a terrain was made after the tracks: they go with it
        scene.collection.children.unlink(c)
        home.children.link(c)
    return c


def _objects(coll) -> dict:
    return {str(ob[TAG]): ob for ob in coll.objects if ob.get(TAG) is not None} if coll is not None else {}


def is_track(ob) -> bool:
    return ob is not None and ob.get(TAG) is not None


def text(scene) -> str:
    """The net's text, "" when there are no tracks."""
    t = MT.current(scene)
    st = t.stamp("rails") if t is not None else None
    if st is not None:
        return st.net
    c = collection(scene)
    return str(c.get(NET, "")) if c is not None else ""


def worked(scene) -> N.Worked | None:
    """The tracks worked out (``rail_net.Worked``), None without any."""
    tx = text(scene)
    if not tx:
        return None
    if tx not in _WORKED:
        t = MT.current(scene)
        st = t.stamp("rails") if t is not None else None
        _WORKED.clear()
        _WORKED[tx] = st.worked() if st is not None else N.work(N.from_text(tx))
    return _WORKED[tx]


def net(scene) -> N.Net | None:
    w = worked(scene)
    return None if w is None else w.net


def _chosen(scene) -> dict:
    c = collection(scene)
    try:
        d = json.loads(c.get(LOOKS, "{}")) if c is not None else {}
    except ValueError:
        d = {}
    return d if isinstance(d, dict) else {}


def _look_of(scene):
    chosen = _chosen(scene)
    known = set(RT.Look.__dataclass_fields__)

    def look(laid) -> RT.Look:
        base = RT.usual_look(laid)
        d = chosen.get(laid.id.split("/")[0], {})
        try:
            return RT.Look(**{**RT.look_dict(base), **{k: v for k, v in d.items() if k in known}})
        except (ValueError, TypeError):
            return base
    return look


def _points(scene) -> dict:
    c = collection(scene)
    try:
        d = json.loads(c.get(POINTS, "{}")) if c is not None else {}
    except ValueError:
        d = {}
    return d if isinstance(d, dict) else {}


def _chosen_of(scene, w):
    d = _points(scene)
    known = set(RI.Chosen.__dataclass_fields__)

    def chosen(i: str) -> RI.Chosen:
        base = RI.usual(w, i)
        own = d.get(i, {})
        try:
            return RI.Chosen(**{**RI.chosen_dict(base), **{k: v for k, v in own.items() if k in known}})
        except (ValueError, TypeError):
            return base
    return chosen


def points(scene, node: str) -> RI.Chosen:
    """What stands at a turnout, a derailer or a track's end now."""
    w = worked(scene)
    w.nodes[node]
    return _chosen_of(scene, w)(node)


def look(scene, track: str) -> RT.Look:
    """How a track looks now."""
    return _look_of(scene)(worked(scene).tracks[track])


# ---------------------------------------------------------------------------------------------------- meshes

def _attr(me, name, kind, domain="POINT"):
    a = me.attributes.get(name)
    if a is not None and (a.data_type != kind or a.domain != domain):
        me.attributes.remove(a)
        a = None
    return a or me.attributes.new(name, kind, domain)


def _fill_mesh(me, a: dict) -> None:
    """A mesh written in place from arrays (``Shape.arrays`` or ``Cell.mesh``)."""
    me.clear_geometry()
    if not len(a["co"]):
        return
    me.vertices.add(len(a["co"]))
    me.vertices.foreach_set("co", np.asarray(a["co"], np.float32).ravel())
    me.loops.add(len(a["loops"]))
    me.loops.foreach_set("vertex_index", np.asarray(a["loops"], np.int32))
    me.polygons.add(len(a["counts"]))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(a["counts"])[:-1]]).astype(np.int32))
    me.polygons.foreach_set("material_index", np.asarray(a["mat"], np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.asarray(a["smooth"], bool))
    if "u" in a:
        _attr(me, RL.OWN, "FLOAT").data.foreach_set("value", np.asarray(a["u"], np.float32))
    if "place" in a:
        _attr(me, RL.PLACE, "FLOAT_VECTOR").data.foreach_set("vector", a["place"].ravel())
        _attr(me, SINK_AT, "FLOAT").data.foreach_set("value", a["sink"])


def _fill_points(me, p: dict) -> None:
    me.clear_geometry()
    if not len(p["at"]):
        return
    me.vertices.add(len(p["at"]))
    me.vertices.foreach_set("co", p["at"].ravel())
    _attr(me, "fr_ra_turn", "QUATERNION").data.foreach_set("value", p["quat"].ravel())
    _attr(me, "fr_ra_size", "FLOAT_VECTOR").data.foreach_set("vector", p["scale"].ravel())
    _attr(me, RL.ACROSS, "FLOAT").data.foreach_set("value", p["across"])
    _attr(me, "fr_ra_kind", "INT").data.foreach_set("value", p["kind"])
    _attr(me, "fr_ra_var", "INT").data.foreach_set("value", p["variant"])
    _attr(me, RL.TONE, "FLOAT").data.foreach_set("value", p["tone"])
    me.update()


def _materials(me) -> None:
    want = [RL.material(m) for m in S.MATS]
    have = list(me.materials)
    if have and have == want[:len(have)]:                  # an older project's: new ones come at the end, its faces keep theirs
        for m in want[len(have):]:
            me.materials.append(m)
    elif have != want:
        me.materials.clear()
        for m in want:
            me.materials.append(m)


def _more_materials(me) -> None:
    """The looks a newer version has beside an older project's."""
    if len(me.materials) < len(S.MATS):
        _materials(me)


def _digest(d: dict) -> str:
    h = hashlib.blake2b(digest_size=12)
    for k in sorted(d):
        h.update(k.encode())
        h.update(np.ascontiguousarray(d[k]).tobytes())
    return h.hexdigest()


# ---------------------------------------------------------------------------------------------------- shapes

WHAT = {"tie": ("close", "near", "mid", "far"), "bay": ("close", "near", "mid"), "bearer": ("close", "near", "mid"),
        "patch": ("close", "near", "mid"), "seat": ("close", "near", "mid"), "thing": ("close", "mid"),
        "plate": ("close", "mid"), "weed": ("close", "mid")}


def _shape(type_id: str, age: str, what: str, level: str, v: int, region: str = "NL") -> dict:
    t = S.RT.TYPES[type_id] if type_id else None
    if what == "tie":
        s = S.tie(type_id, v, level, age)
    elif what == "bay":
        s = B.bay(type_id, v, age, level)
    elif what == "bearer":
        s = XR.beam(RG.REGIONS[region], type_id, v, level, age)
    elif what == "patch":
        s = B.patch(type_id, v, age, level)
    elif what == "seat":
        s = XR.seat(RG.REGIONS[region], type_id, v, level)
    elif what == "thing":
        s = XR.thing(X.THINGS[v], t.rail, level, region)
    elif what == "plate":
        s = S.fishplates(t.rail, level)
    else:
        s = S.weed(v, level)
    return s.arrays()


def _count(what: str) -> int:
    return {"tie": S.VARIANTS, "bay": S.VARIANTS, "weed": RT.WEEDS, "bearer": X.BEAMS + 1, "patch": S.VARIANTS, "seat": len(X.SEATS),
            "thing": len(X.THINGS)}.get(what, 1)


STONY = ("bay", "patch")          # only there while a picture is made
TURNOUTS = ("bearer", "patch", "seat", "thing")          # only where there are turnouts
LOCAL = ("bearer", "seat", "thing")                      # … and other ones in another part of the world (task 0904h)


def _shape_coll(type_id: str, age: str, what: str, level: str, region: str = "NL", new: bool = True):
    """The collection of one thing's variants at one level (its objects sorted by name: variant 0, 1 …)."""
    if what == "weed":
        type_id = age = ""
    tag = f"{type_id}|{age}|{what}|{level}" + (f"|{region}" if what in LOCAL and region != "NL" else "")
    c = next((c for c in bpy.data.collections if c.get(SHAPES) == tag and c.library is None), None)
    if c is None and new:
        c = bpy.data.collections.new(f"FR rail {what} {level}")
        c[SHAPES] = tag
        for v in range(_count(what)):
            if v:                          # (a copy of the empty first one: every material added looks through all of the project's parts)
                me = first.copy()
                me.name = f"FR rail {what} {v}"
            else:
                me = first = bpy.data.meshes.new(f"FR rail {what} {v}")
                _materials(me)
            ob = bpy.data.objects.new(f"FR rail {what} {type_id} {age} {level} {region} {v:02d}" if "|" + region in tag else f"FR rail {what} {type_id} {age} {level} {v:02d}", me)
            ob[SHAPES] = tag
            c.objects.link(ob)
    elif c is not None and new:
        for ob in c.objects:
            _more_materials(ob.data)
    return c


def _fill_shapes(colls, stones: bool) -> int:
    """The empty shapes of these collections filled; stones only with ``stones``."""
    n = 0
    for c in colls:
        type_id, age, what, level, *more = str(c[SHAPES]).split("|")
        if what in STONY and not stones:
            continue
        for v, ob in enumerate(sorted(c.objects, key=lambda o: o.name)):
            if not len(ob.data.vertices):
                a = _shape(type_id, age, what, level, v, *more)
                if len(a["co"]):
                    _fill_mesh(ob.data, a)
                    n += 1
    return n


def _used_shapes(scenes=None) -> list:
    out = {}
    for sc in scenes or bpy.data.scenes:
        for ob in _objects(collection(sc)).values():
            m = ob.modifiers.get(PLACES)
            if m is not None and m.node_group is not None:
                for name in _INPUTS:
                    c = MS.get_input(m, name)
                    if c is not None:
                        out[c.name] = c
    return list(out.values())


# ---------------------------------------------------------------------------------------------------- node groups

_INPUTS = {f"{w.capitalize()} {lv}": (w, lv) for w, lvs in WHAT.items() for lv in lvs}


def _meant(T, cam, picture):
    """How far a thing would be with a 35 mm lens and a picture 1,280 points wide, to look as large."""
    return T.math("DIVIDE", T.math("MULTIPLY", cam[5], MS.LENS_35 * MS.PICTURE),
                  T.math("MULTIPLY", T.math("MAXIMUM", T.math("ABSOLUTE", cam[3]), 0.1), T.math("MAXIMUM", picture, 16.0)))


def _group(name: str, sockets):
    ng = MS._rebuild(name)
    for n, kind, default in sockets:
        MS._sock(ng, n, "INPUT", kind, default)
    MS._sock(ng, "Geometry", "OUTPUT", "NodeSocketGeometry")
    T = MS._Tree(ng)
    return ng, T, T.n("NodeGroupInput").outputs, T.n("NodeGroupOutput")


def places_group():
    ng = bpy.data.node_groups.get(PLACES)
    if ng is not None and ng.get("fr_version") == GROUP_VERSION:
        return ng
    ng, T, G, out = _group(PLACES, [("Geometry", "NodeSocketGeometry", None), ("At", "NodeSocketVector", (0, 0, 0)),
                                    ("Picture", "NodeSocketFloat", MS.PICTURE), ("Stones", "NodeSocketBool", False),
                                    ("Light view", "NodeSocketBool", False), ("Radius", "NodeSocketFloat", 400.0),
                                    *((n, "NodeSocketCollection", None) for n in _INPUTS)])
    view = T.out(T.n("GeometryNodeIsViewport"))
    kind, var = T.attr("fr_ra_kind", "INT"), T.attr("fr_ra_var", "INT")
    rot, size = T.attr("fr_ra_turn", "QUATERNION"), T.attr("fr_ra_size", "FLOAT_VECTOR")

    def is_kind(k):
        return T.out(T.n("FunctionNodeCompare", {"A": kind, "B": k}, data_type="INT", operation="EQUAL"))

    def put(points, sel, name, join):
        ci = T.n("GeometryNodeCollectionInfo", {"Collection": G[name], "Separate Children": True, "Reset Children": True},
                 transform_space="ORIGINAL")
        i = T.n("GeometryNodeInstanceOnPoints", {"Points": points, "Selection": sel, "Instance": ci.outputs[0], "Pick Instance": True,
                                                 "Instance Index": var, "Rotation": rot, "Scale": size})
        T.L.new(i.outputs[0], join.inputs[0])
    both = T.boolean
    # the picture: by size, where the camera looks
    pos = T.out(T.n("ShaderNodeVectorMath", {0: T.out(T.n("GeometryNodeInputPosition")), 1: G["At"]}, operation="ADD"), "Vector")
    cam = T.camera(pos)
    keep = both("OR", both("OR", T.seen(cam, REACH), T.math("LESS_THAN", cam[5], RING)), both("NOT", cam[6]))
    pts = T.out(T.n("GeometryNodeDeleteGeometry", {"Geometry": G["Geometry"], "Selection": both("NOT", keep)}, domain="POINT"))
    # each changes at a distance of its own: no line across the track
    own = T.math("ADD", 0.88, T.math("MULTIPLY", T.attr(RL.TONE, "FLOAT"), 0.24))
    far = T.math("MULTIPLY", _meant(T, cam, G["Picture"]), own)
    join = T.n("GeometryNodeJoinGeometry")

    def levels(sel, steps):
        """``steps``: (up to how far, input's name), the last one None = for ever."""
        lo = None
        for most, name in steps:
            here = sel
            if lo is not None:
                here = both("AND", here, T.math("GREATER_THAN", far, lo))
            if most is not None:
                here = both("AND", here, both("NOT", T.math("GREATER_THAN", far, most)))
            if name:
                put(pts, here, name, join)
            lo = most
    plain = is_kind(RT.TIE)
    tie = both("OR", plain, is_kind(RT.BARE))
    levels(tie, [(TIES[k], f"Tie {k}") for k in ("close", "near", "mid")] + [(None, "Tie far")])
    levels(both("AND", plain, G["Stones"]), [(STONES[k], f"Bay {k}") for k in ("close", "near", "mid")])
    levels(both("AND", is_kind(RT.PATCH), G["Stones"]), [(STONES[k], f"Patch {k}") for k in ("close", "near", "mid")])
    levels(is_kind(RT.BEARER), [(TIES["close"], "Bearer close"), (TIES["near"], "Bearer near"), (None, "Bearer mid")])
    levels(is_kind(RT.SEAT), [(TIES["close"], "Seat close"), (TIES["near"], "Seat near"), (TIES["mid"], "Seat mid")])
    levels(is_kind(RT.THING), [(40.0, "Thing close"), (None, "Thing mid")])
    levels(is_kind(RT.JOINT), [(TIES["near"], "Plate close"), (160.0, "Plate mid")])
    levels(is_kind(RT.WEED), [(20.0, "Weed close"), (180.0, "Weed mid")])
    # the 3D view: light shapes, no stones, nothing by the camera
    simple = T.n("GeometryNodeJoinGeometry")
    put(G["Geometry"], both("AND", tie, both("NOT", G["Light view"])), "Tie mid", simple)
    put(G["Geometry"], both("AND", tie, G["Light view"]), "Tie far", simple)
    put(G["Geometry"], is_kind(RT.BEARER), "Bearer mid", simple)
    put(G["Geometry"], is_kind(RT.THING), "Thing mid", simple)
    put(G["Geometry"], both("AND", is_kind(RT.JOINT), both("NOT", G["Light view"])), "Plate mid", simple)
    put(G["Geometry"], both("AND", is_kind(RT.WEED), both("NOT", G["Light view"])), "Weed mid", simple)
    shown = T.n("GeometryNodeSwitch", {"Switch": both("AND", _cell_seen(T, G), both("NOT", view)), "True": join.outputs[0]},
                input_type="GEOMETRY")
    pick = T.n("GeometryNodeSwitch", {"Switch": view, "False": shown.outputs[0], "True": simple.outputs[0]}, input_type="GEOMETRY")
    T.L.new(pick.outputs[0], out.inputs[0])
    ng["fr_version"] = GROUP_VERSION
    return ng


def _cell_seen(T, G):
    """A single yes or no: does the camera look at this square, or stand by it?"""
    c = T.camera(G["At"])
    return T.boolean("OR", T.boolean("OR", T.seen(c, G["Radius"]), T.math("LESS_THAN", c[5], T.math("ADD", G["Radius"], RING))),
                     T.boolean("NOT", c[6]))


def bed_group():
    ng = bpy.data.node_groups.get(BED)
    if ng is not None and ng.get("fr_version") == GROUP_VERSION:
        return ng
    ng, T, G, out = _group(BED, [("Geometry", "NodeSocketGeometry", None), ("At", "NodeSocketVector", (0, 0, 0)),
                                 ("Picture", "NodeSocketFloat", MS.PICTURE), ("Stones", "NodeSocketBool", False),
                                 ("Radius", "NodeSocketFloat", 400.0)])
    view = T.out(T.n("GeometryNodeIsViewport"))
    pos = T.out(T.n("ShaderNodeVectorMath", {0: T.out(T.n("GeometryNodeInputPosition")), 1: G["At"]}, operation="ADD"), "Vector")
    cam = T.camera(pos)
    # under the real stones it lies deep; where they end it comes up to their tops
    k = T.out(T.n("ShaderNodeMapRange", {"Value": _meant(T, cam, G["Picture"]), "From Min": 0.60 * STONES["mid"],
                                         "From Max": 0.95 * STONES["mid"], "To Min": -1.0, "To Max": 0.0}))
    sink = T.attr(SINK_AT, "FLOAT")
    low = T.n("GeometryNodeSetPosition", {"Geometry": G["Geometry"], "Selection": T.math("GREATER_THAN", sink, 0.0), "Offset": T.out(
        T.n("ShaderNodeCombineXYZ", {"Z": T.math("MULTIPLY", k, sink)}))}).outputs[0]
    real = T.n("GeometryNodeSwitch", {"Switch": G["Stones"], "False": G["Geometry"], "True": low}, input_type="GEOMETRY")
    seen = T.n("GeometryNodeSwitch", {"Switch": _cell_seen(T, G), "True": real.outputs[0]}, input_type="GEOMETRY")
    pick = T.n("GeometryNodeSwitch", {"Switch": view, "False": seen.outputs[0], "True": G["Geometry"]}, input_type="GEOMETRY")
    T.L.new(pick.outputs[0], out.inputs[0])
    ng["fr_version"] = GROUP_VERSION
    return ng


# ---------------------------------------------------------------------------------------------------- writing

def _tags(cell, key) -> str:
    return f"{key[0]}|{key[1]}|{cell.type}|{json.dumps(RT.look_dict(cell.look), sort_keys=True)}"


def _dress(ob, k: RT.Look) -> None:
    """The look's numbers on an object: its materials and those of its instances read them."""
    a, b = RL.STONES[k.stones]
    for name, v in ((RL.AGE, AGES[k.age]), (RL.USE, k.use), (RL.DIRT, k.dirt), (RL.STONE_A, a), (RL.STONE_B, b), (RL.ACROSS, RI.ACROSS)):
        was = ob.get(name)
        if was is None or (list(was) != list(v) if isinstance(v, tuple) else was != v):
            ob[name] = v


def _new_object(coll, tag: str, group) -> object:
    me = bpy.data.meshes.new(COLL)
    what = tag.split("|")
    ob = bpy.data.objects.new(f"FR {'rails' if what[0] == 'mesh' else 'sleepers'} {what[1]} {what[2]} {what[3]}", me)
    ob[TAG] = tag
    ob.hide_select = True
    if what[0] == "mesh":
        _materials(me)
    coll.objects.link(ob)
    m = ob.modifiers.new(group.name, "NODES")
    m.node_group = group
    m.show_in_editmode = False
    return ob


def _radius(at) -> float:
    return float(np.sqrt((at * at).sum(1).max())) + REACH if len(at) else 1.0


def _whole_key(scene) -> str:
    raw = json.dumps([text(scene), _chosen(scene), _points(scene), RT.VERSION, B.VERSION, S.VERSION, X.VERSION, RI.VERSION, RG.VERSION, XR.VERSION])
    return hashlib.blake2b(raw.encode(), digest_size=12).hexdigest()


def update(scene, new: bool = True, force: bool = False) -> int:
    """The tracks drawn again where they changed; how many objects were written. ``new``: objects are made and taken away –
    only a user's change does that."""
    coll = _make_coll(scene) if new and text(scene) else collection(scene)
    if coll is None:
        return 0
    have = {k: o for k, o in _objects(coll).items() if not k.startswith(RP.MOVE)}
    key = _whole_key(scene)
    works = rail_works.update(scene, coll, new, force)     # task 0904g: bridges, tunnels, walls … (they look at the ground under them themselves)
    if not force and coll.get(KEY) == key and all(len(o.data.vertices) for o in _objects(coll).values()):
        return works
    t0 = time.perf_counter()
    w = worked(scene)
    moving: dict = {}
    looks = _look_of(scene)
    region = RG.of(w.net.country).id if w is not None else "NL"
    cells = RT.build(w, looks, _chosen_of(scene, w), moving) if w is not None else {}
    TIMES["build"] = time.perf_counter() - t0
    wide = MS.picture_width(scene)
    many = sum(int((c.points["kind"] == RT.TIE).sum()) for c in cells.values()) > VIEW_MANY
    keep, n, shapes, all_there = set(), 0, {}, True
    todo = []
    for k, cell in cells.items():
        for what, a in (("mesh", cell.mesh), ("places", cell.points)):
            if len(a["co"] if what == "mesh" else a["at"]):
                tag = f"{what}|{_tags(cell, k)}"
                keep.add(tag)
                todo.append((tag, what, cell, a, _digest(a)))
    # a track that only looks other keeps its objects
    spare = {(ob[TAG].split("|", 1)[0], ob.get(KEY)): ob for tag, ob in have.items() if tag not in keep and len(ob.data.vertices)} if new else {}
    for tag, what, cell, a, d in todo:
        at = a["co"] if what == "mesh" else a["at"]
        ob = have.get(tag) or spare.pop((what, d), None)
        if ob is None:
            if not new:
                all_there = False
                continue
            ob = _new_object(coll, tag, bed_group() if what == "mesh" else places_group())
            ob.location = cell.at
        elif ob[TAG] != tag:
            have.pop(ob[TAG], None)
            ob[TAG] = tag
        if new and what == "mesh":
            _more_materials(ob.data)
        if ob.get(KEY) != d or not len(ob.data.vertices):
            _fill_mesh(ob.data, a) if what == "mesh" else _fill_points(ob.data, a)
            ob[KEY] = d
            n += 1
        _dress(ob, cell.look)
        m = ob.modifiers[0]
        for name, v in (("At", tuple(float(x) for x in cell.at)), ("Picture", wide), ("Radius", _radius(at))):
            _set(m, name, v)
        if what == "places":
            _set(m, "Light view", many)
            if new:
                rare = bool((a["kind"] >= RT.PATCH).any() or (a["kind"] == RT.BEARER).any())
                for name, (thing, level) in _INPUTS.items():
                    if thing in TURNOUTS and not rare:
                        MS.set_input(m, name, None)
                        continue
                    q = (cell.type, cell.look.age, thing, level, region if thing in LOCAL else "NL") if thing != "weed" else ("", "", thing, level)
                    if q not in shapes:
                        shapes[q] = _shape_coll(*q)
                    MS.set_input(m, name, shapes[q])
    n_moves, there = RP.update(scene, coll, w, moving, looks, new)
    n, all_there = n + n_moves, all_there and there
    if new:
        gone = [ob for tag, ob in have.items() if tag not in keep]
        if gone:
            MT._remove_objects(gone)
        _drop_shapes()
    _fill_shapes(_used_shapes([scene]), False)
    if all_there and (new or len(have) == len(keep)):
        coll[KEY] = key
    TIMES["update"] = time.perf_counter() - t0
    return n + works


def _set(m, name, v) -> None:
    """A modifier's setting written only when it is another (32-bit numbers compared as such)."""
    was = MS.get_input(m, name)
    if isinstance(v, bool):
        same = bool(was) == v
    elif isinstance(v, tuple):
        same = was is not None and np.allclose(tuple(was), v, atol=1e-3)
    else:
        same = was is not None and abs(float(was) - v) <= 1e-4 * max(1.0, abs(v))
    if not same:
        MS.set_input(m, name, v)


def _drop_shapes() -> None:
    """Shapes no track uses any more."""
    used = {c.name for c in _used_shapes()}
    for c in [c for c in bpy.data.collections if c.get(SHAPES) and c.library is None and c.name not in used]:
        obs = list(c.objects)
        bpy.data.collections.remove(c)
        MT._remove_objects(obs)


# ---------------------------------------------------------------------------------------------------- the page's calls

def put(scene, net_: N.Net | None) -> N.Worked | None:
    """The scene's tracks are ``net_`` from now on (None or an empty one: no tracks): their bed laid into the terrain when
    there is one, then drawn. Returns it worked out."""
    t = MT.current(scene)
    if net_ is None or not net_.tracks:
        remove(scene)
        return None
    w = N.work(net_)
    tx = N.to_text(net_)
    coll = _make_coll(scene)
    if t is not None:
        RB.put(t, w, sink=SUNK)
        MT._put_meta(MT.collection(scene), t)
        if NET in coll:
            del coll[NET]
    else:
        coll[NET] = tx
    _WORKED.clear()
    _WORKED[tx] = w
    if t is not None:
        _PUTTING.append(1)
        try:
            MT.update(scene)
        finally:
            _PUTTING.pop()
    update(scene)
    _follow(scene, True)
    return w


def _follow(scene, new: bool) -> None:
    for fn in FOLLOW:
        fn(scene, new)


def set_look(scene, track: str, **settings) -> RT.Look:
    """Choose how a track looks (``rail_track.Look``'s fields; a value of None: the usual one again)."""
    laid = worked(scene).tracks[track]
    d = _chosen(scene)
    own = {**d.get(track, {}), **settings}
    own = {k: v for k, v in own.items() if v is not None}
    out = RT.Look(**{**RT.look_dict(RT.usual_look(laid)), **own})             # (a value it cannot have is said here)
    if own:
        d[track] = own
    else:
        d.pop(track, None)
    collection(scene)[LOOKS] = json.dumps(d, sort_keys=True)
    update(scene)
    return out


def set_points(scene, node: str, **settings) -> RI.Chosen:
    """Choose what stands at a turnout or at a track's end (``rail_inlay.Chosen``'s fields; None: the usual one again)."""
    w = worked(scene)
    w.nodes[node]
    d = _points(scene)
    own = {k: v for k, v in {**d.get(node, {}), **settings}.items() if v is not None}
    out = RI.Chosen(**{**RI.chosen_dict(RI.usual(w, node)), **own})
    if own:
        d[node] = own
    else:
        d.pop(node, None)
    collection(scene)[POINTS] = json.dumps(d, sort_keys=True)
    update(scene)
    return out


def remove(scene) -> None:
    """All tracks away, the ground under them as it was."""
    t = MT.current(scene)
    if t is not None and t.stamp("rails") is not None:
        RB.take_out(t)
        MT._put_meta(MT.collection(scene), t)
        MT.update(scene)
    coll = collection(scene)
    if coll is not None:
        RP.let_go(scene)
        if coll.users > 1:
            for parent in (MT.collection(scene), scene.collection):
                if parent is not None and coll.name in parent.children:
                    parent.children.unlink(coll)
                    break
        else:
            MT._remove_objects(list(coll.objects))
            for key in list(coll.keys()):
                del coll[key]
            coll[COLL_TAG] = 0
        _drop_shapes()
        _follow(scene, True)


# ---------------------------------------------------------------------------------------------------- renders, saving, undo

def ready(scene) -> bool:
    """Before a picture or a video, on the main thread: the stones there, the picture's width known."""
    coll = collection(scene) if scene is not None else None
    if coll is None or not coll.objects:
        return False
    t0 = time.perf_counter()
    update(scene, new=False)
    _fill_shapes(_used_shapes([scene]), True)
    wide = MS.picture_width(scene)
    for tag, ob in _objects(coll).items():
        m = ob.modifiers[0] if ob.modifiers else None
        if m is not None and m.node_group is not None and not tag.startswith(RP.MOVE):
            _set(m, "Picture", wide)
            _set(m, "Stones", True)
    for fn in READY:
        fn(scene)
    _weather(scene)
    TIMES["ready"] = time.perf_counter() - t0
    return True


def _weather(scene, key: str = RL.KEY) -> None:
    """Rain and snow on the tracks as on the ground (``weather_look``); ``key``: on the materials that are meant."""
    from . import weather_look as WL
    on = WL._active(scene)
    for m in bpy.data.materials:
        if m.get(key) is None or m.library is not None or m.get("fr_rail_mat") == "weed":
            continue
        if on and not WL.is_wrapped(m):
            WL.node_group(*WL.needed(scene))
            WL.wrap(m)
        elif not on and WL.is_wrapped(m):
            WL.unwrap(m)


def sync_for_render(scene) -> None:
    """``ready`` that never stops a render. Whoever starts a render of a scene calls it first (as ``ground_pieces``')."""
    try:
        ready(scene)
    except Exception as exc:  # noqa: BLE001
        print(f"Fresing Render: the railway track's stones are left out ({exc})")


def web_left_out(scene) -> list:
    """The web 3D page has no railway tracks yet (said under Export…)."""
    coll = collection(scene)
    return ["the railway tracks"] if coll is not None and any(ob.visible_get() for ob in _objects(coll).values()) else []


WEB_LEFT = web_left_out


_PUTTING: list = []              # inside ``put``: its own end draws


def on_tiles(scene, ids) -> None:
    """``maker_terrain.AFTER_UPDATE``: the terrain was taken away with its tracks, or its settings came back other."""
    if MT.current(scene) is None:
        gone = [c for c in bpy.data.collections if c.get(COLL_TAG) and c.users == 0]
        for c in gone:
            MT._remove_objects(list(c.objects))
            bpy.data.collections.remove(c)
        if gone:
            _drop_shapes()
            _follow(scene, True)
        return
    if ids and not _PUTTING and collection(scene) is not None:
        update(scene, new=False)
        _follow(scene, False)


def _all_shapes():
    return [ob for c in bpy.data.collections if c.get(SHAPES) and c.library is None for ob in c.objects]


@persistent
def save_pre(*_args) -> None:
    """Everything made is emptied: a project keeps the net and the looks."""
    found = [c for c in bpy.data.collections if c.get(COLL_TAG) and c.library is None]
    if not found or MT._blocked():
        return
    for c in found:
        rail_works.emptied(c)
        for tag, ob in _objects(c).items():
            if len(ob.data.vertices):
                ob.data.clear_geometry()
            if not tag.startswith(RP.MOVE) and ob.modifiers and ob.modifiers[0].node_group is not None:
                _set(ob.modifiers[0], "Stones", False)
    for ob in _all_shapes():
        if len(ob.data.vertices):
            ob.data.clear_geometry()


def _refill() -> None:
    for sc in bpy.data.scenes:
        c = collection(sc)
        if c is not None and c.objects:
            try:
                update(sc, new=False)
                _fill_shapes(_used_shapes([sc]), False)
            except Exception as exc:  # noqa: BLE001 – a project always opens
                print(f"Fresing Render: the railway tracks could not be drawn ({exc})")


@persistent
def save_post(*_args) -> None:
    _refill()


@persistent
def load_post(*_args) -> None:
    _WORKED.clear()
    _refill()


@persistent
def undo_post(*_args) -> None:
    _WORKED.clear()
    _refill()


redo_post = undo_post
_HANDLERS = (("save_pre", save_pre), ("save_post", save_post), ("load_post", load_post), ("undo_post", undo_post), ("redo_post", redo_post))


def register() -> None:
    if on_tiles not in MT.AFTER_UPDATE:
        MT.AFTER_UPDATE.append(on_tiles)
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    while on_tiles in MT.AFTER_UPDATE:
        MT.AFTER_UPDATE.remove(on_tiles)
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    _WORKED.clear()
