"""The water's edge (task 0864a): the wet band on everything that stands in the sea, and the lace of foam round what goes
down through its surface. The numbers are ``core/water_edge.py``'s; this file writes them as nodes.

**The wet band** is one node group, "FR water edge", put after a material's look as "FR weather" is (``weather_look``): so
it works on any material and is taken out again without a trace. It reads the drawn sea's own waves at the shaded point,
and three properties of the object – an object without them is dry, and Cycles leaves the whole band out for it:

    fr_we     (1 = stands in the world / 2 = goes along with a vessel, wall factor k, ship factor q)
    fr_we_r   for 2: the third row of its place in still water, so that the band stays with the hull, not with the world
    fr_we_l   (lift of the last minute, of the last seconds): keys of Build for a part that dips in and out

**The lace** is drawn by the water's own shader (``foam``) from one attribute of the sea's points, ``fr_edge`` = the way
from the nearest skin that goes down through the surface (x, y; the third number says that there is one near). A modifier
at the end of the sea's own, "Water's edge", measures it at every frame from small hidden meshes – the still things' skin
near the water, one mesh per vessel – and from the parts that move by themselves. What floats by itself (``floaters``) has
its own ring and wet band (``float_wet``) and is left out; the sea on the user's terrain has its surf (``shore``).

Everything here is worked out again from the scene (``sync``, at the end of ``surroundings.ensure``); a project stores
only the tick ``water_edge``. Nothing runs in Python while a film plays."""

from __future__ import annotations

import hashlib
import json
import math

import bpy
import numpy as np
from bpy.props import BoolProperty

from ..core import sea_order, water_edge as W

GROUP = NODE = "FR water edge"
TAG = "fr_water_edge_wrap"             # on a wrapped material (materials.build_nodes wraps it again after a rebuild)
VERSION = 5                            # raise it when a node changes
ON, ROW, LIFT, HIGH = "fr_we", "fr_we_r", "fr_we_l", "fr_we_h"
LIFTS = (LIFT, HIGH)                   # how far each spot of a part has come up: in the last seconds, the last minute
ATTR = "fr_edge"
MOD = "Water's edge"
SEA_GROUP = "FR_env water's edge"
SKIN = "fr_sea_edge"                   # on the hidden meshes: which vessel's ("" = what stands still)
KEY = "fr_edge_key"                    # on the sea: what it was all worked out from
ENV = ("structure", "floor", "contents")   # the surroundings' own things that can stand in the water
LIP = 0.5                              # m under an edge that the water runs down in streaks
CELL = 0.6                             # m between the sea's points near the machine, at most
NEAR = 10.0                            # m from a skin the sea's points know of it
SHED_TIME, SHED_WAY = 7.0, 3.2         # s and m: foam that lets go of a skin drifts that far while it breaks up
CAPS_FAR = (80.0, 250.0)               # m from the camera: the white caps' torn pattern goes over into the plain one
MOVING_MOST = 40                       # parts that move by themselves and are measured at every frame
MOVING_FACES = 60000                   # … a part with more faces than this has no foam of its own


def _changed(self, context):
    from . import props
    props._world_changed(self, context)


SCENE_PROPS = {
    "water_edge": BoolProperty(
        name="Water's edge", default=False, update=_changed,
        description="Quay walls, piles, hulls and machine legs in the sea are wet where the waves just were, darker up to "
                    "the highest crest, with a torn lace of foam round them. Untick it for the plain edge of before"),
}


def _su():
    from . import surroundings
    return surroundings


def wanted(s) -> bool:
    """The tick is on and a sea with waves is drawn."""
    return bool(getattr(s, "water_edge", False)) and s.background in _su().S.SEA_KINDS and s.env_detail == "DETAILED"


def pick(s) -> None:
    """A sea picked as the background switches it on – once; a project from before keeps its picture (``props``)."""
    if s.background in _su().S.SEA_KINDS and not s.is_property_set("water_edge"):
        live, s.live_update = s.live_update, False
        try:
            s.water_edge = True
        finally:
            s.live_update = live


def sea_rows(s) -> list:
    """The waves as drawn, the vessel's swell among them (``core.water_edge.rows_for``)."""
    from . import vessel_motion
    return W.rows_for(list(_su().own_waves(s)[0]) + [tuple(r) for r in vessel_motion.swell_rows(s)])


# ---------------------------------------------------------------------------------------- the wet band's nodes

SOCKETS = [("INPUT", "Shader", "NodeSocketShader", None), ("INPUT", "Porous", "NodeSocketFloat", 0.3),
           ("INPUT", "Alpha", "NodeSocketFloat", 1.0), ("INPUT", "Damp", "NodeSocketFloat", 1.0),
           ("OUTPUT", "Shader", "NodeSocketShader", None), ("OUTPUT", "Film", "NodeSocketFloat", None),
           ("OUTPUT", "Wet", "NodeSocketFloat", None)]


def _sockets(ng) -> None:
    have = [(i.in_out, i.name, i.socket_type) for i in ng.interface.items_tree if i.item_type == "SOCKET"]
    if sorted(have) == sorted(s[:3] for s in SOCKETS):
        return
    ng.interface.clear()
    for way, name, kind, default in SOCKETS:
        sock = ng.interface.new_socket(name, in_out=way, socket_type=kind)
        if default is not None:
            sock.default_value, sock.min_value, sock.max_value = default, 0.0, 1.0


def numbers(b, at, own, up, rows, t, near: float, dist, top0: float, noise=True):
    """The formula of ``core.water_edge.band`` as nodes (``b``: ``surroundings._NB`` or the tests' NumPy stand-in).
    ``at``: the point from the sea's middle at still water, ``own``: in the object's coordinates. A dict of sockets."""
    m, v = b.math, b.vec

    def attr(name):
        return b.new("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=name).outputs
    on = b.sep(attr(ON)["Vector"])
    row = attr(ROW)

    def came_up(name):                                                            # m, at this spot of the part
        a = attr(name)
        return m("MAXIMUM", m("ADD", v("DOT_PRODUCT", own, a["Color"]), a["Alpha"]), 0.0)
    lift = {"X": came_up(HIGH), "Y": came_up(LIFT)}
    ship = m("GREATER_THAN", on["X"], 1.5)
    xyz = b.sep(at)
    rest = m("ADD", v("DOT_PRODUCT", own, row["Color"]), row["Alpha"])
    z = m("MULTIPLY_ADD", ship, m("SUBTRACT", rest, xyz["Z"]), xyz["Z"])          # its height in still water
    heave = m("SUBTRACT", xyz["Z"], z)
    # a wall throws the wave up; the top of a low pontoon only gets what runs over it
    k = m("MULTIPLY_ADD", m("SUBTRACT", on["Y"], 1.0), b.ramp(up, 0.5, 0.8, 1.0, 0.0), 1.0)
    q = m("MULTIPLY", on["Z"], k)
    # (S, C): three waves in one vector and the clock in its own nodes, which Cycles works out once a picture – half the
    # steps of a wave at a time, and this sum is what the band costs
    X, Y, T = (b.comb(c, c, c) for c in (xyz["X"], xyz["Y"], t))
    sines = cosines = None
    for i in range(0, len(rows), 3):
        A, KX, KY, OM, PH = zip(*(list(rows[i:i + 3]) + [(0.0,) * 5] * 2)[:3])
        p = v("MULTIPLY_ADD", X, KX, v("MULTIPLY_ADD", Y, KY, v("MULTIPLY_ADD", T, tuple(-o for o in OM), PH)))
        s, c = v("SINE", p), v("COSINE", p)
        sines = v("MULTIPLY", s, A) if sines is None else v("MULTIPLY_ADD", s, A, sines)
        cosines = v("MULTIPLY", c, A) if cosines is None else v("MULTIPLY_ADD", c, A, cosines)
    whole = b.ramp(dist, near, 1.6 * near, 1.0, 0.0, smooth=True)                 # (as the sea's geometry flattens)
    drawn, other = (m("MULTIPLY", v("DOT_PRODUCT", w, (1.0, 1.0, 1.0)), whole) for w in (sines, cosines))
    water = m("SUBTRACT", drawn, heave)
    S, C = m("MULTIPLY", water, k), m("MULTIPLY", other, q)
    E = m("ADD", m("SQRT", m("MULTIPLY_ADD", S, S, m("MULTIPLY", C, C))), 1e-6)
    top = m("MULTIPLY", q, top0)
    soft = m("MULTIPLY_ADD", top, 0.10, 0.03)
    jag = streak = 0.0
    if noise:                                                                     # upright runs in the part's own coordinates
        vt = b.new("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT")
        vt.inputs["Vector"].default_value = (0.0, 0.0, 1.0)
        d = v("NORMALIZE", vt.outputs[0])
        along = v("DOT_PRODUCT", own, d)
        flat = v("ADD", own, v("SCALE", d, scale=m("MULTIPLY", along, -1.0)))

        def runs(across, down, detail, way):
            n = b.new("ShaderNodeTexNoise", noise_dimensions="3D")
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.0, detail
            b.put(n.inputs["Vector"], v("ADD", v("SCALE", flat, scale=across), v("SCALE", d, scale=m("MULTIPLY", way, down))))
            return n.outputs[0]
        jag = b.ramp(runs(0.9, 0.25, 2.0, along), 0.3, 0.7, -1.0, 1.0)
        streak = b.ramp(runs(7.0, 1.3, 2.0, m("MULTIPLY_ADD", t, 0.35, along)), 0.3, 0.7, 0.0, 1.0)   # running down
    zr = m("SUBTRACT", z, m("MULTIPLY", m("MULTIPLY", top, 0.18), jag))
    a = m("ARCSINE", m("MAXIMUM", m("MINIMUM", m("DIVIDE", zr, E), 1.0), -1.0))
    since = m("DIVIDE", m("FLOORED_MODULO", m("SUBTRACT", a, m("ARCTAN2", S, C)), 2.0 * math.pi), W.mean_omega(rows))
    since = m("MULTIPLY", since, m("GREATER_THAN", zr, S))
    film = m("MULTIPLY", m("EXPONENT", m("MULTIPLY", since, -1.0 / W.DRY)),
             b.ramp(zr, m("SUBTRACT", E, soft), m("ADD", E, soft), 1.0, 0.0, smooth=True))
    up6 = m("ADD", S, lift["Y"])
    came = b.ramp(zr, up6, m("MULTIPLY_ADD", soft, 3.0, up6), 1.0, 0.0, smooth=True)      # just over the water, or just out
    film = m("MAXIMUM", m("MAXIMUM", film, came), m("LESS_THAN", m("MINIMUM", z, zr), S))
    high = m("ADD", m("MAXIMUM", top, E), lift["X"])
    damp = b.ramp(zr, m("SUBTRACT", high, m("MULTIPLY", soft, 2.0)), high, 1.0, 0.0, smooth=True)
    damp = m("MAXIMUM", damp, film)
    # only where the band can be: everywhere else Cycles leaves the closures of the wet look out
    here = m("MULTIPLY", m("GREATER_THAN", on["X"], 0.5),
             m("LESS_THAN", z, m("ADD", m("MULTIPLY_ADD", m("MULTIPLY", on["Y"], on["Z"]), 1.6 * top0, 0.3), lift["X"])))
    here = m("MULTIPLY", here, m("GREATER_THAN", z, m("MULTIPLY_ADD", on["Z"], -1.6 * top0, -0.4)))
    over = b.ramp(m("SUBTRACT", xyz["Z"], drawn), -0.35, -0.05, 0.0, 1.0)        # under water it is as it was
    return {"film": film, "damp": damp, "here": here, "over": over, "streak": streak, "z": z}


def _build(ng, scene, rows, near: float, level) -> None:
    su = _su()
    ng.nodes.clear()
    _sockets(ng)
    all_rows, rows = rows, rows[:W.ROWS]
    b = su._NB(ng)
    m = b.math
    gin, gout = b.new("NodeGroupInput").outputs, b.new("NodeGroupOutput").inputs
    if not rows:
        b.put(gout["Shader"], gin["Shader"])
        return
    tv = b.new("ShaderNodeValue")
    tv.name = "fr_time"
    geo = b.new("ShaderNodeNewGeometry").outputs
    N = numbers(b, b.vec("SUBTRACT", geo["Position"], tuple(level)), b.new("ShaderNodeTexCoord").outputs["Object"],
                b.sep(geo["Normal"])["Z"], rows, tv.outputs[0], near, b.new("ShaderNodeCameraData").outputs["View Distance"],
                W.reach(all_rows))
    seen = m("MULTIPLY", m("MULTIPLY", N["over"], N["here"]), gin["Alpha"])
    # as it dries the film breaks up into runs
    # … and what still hangs on an edge runs down under it, long after the wave (one short ray up, only in the band)
    lip = b.new("ShaderNodeAmbientOcclusion", samples=1, only_local=False)
    lip.inputs["Distance"].default_value = LIP
    b.put(lip.inputs["Normal"], b.comb(0.0, 0.0, 1.0))
    drip = m("MULTIPLY", m("MULTIPLY", m("SUBTRACT", 1.0, lip.outputs["AO"]), N["damp"]),
             b.ramp(N["streak"], 0.5, 0.75, 0.0, 0.8))
    part = m("MULTIPLY_ADD", m("MULTIPLY", m("SUBTRACT", N["streak"], 0.5), 0.8), m("SUBTRACT", 1.0, N["film"]), N["film"])
    cover = m("MULTIPLY", b.ramp(part, 0.22, 0.6, 0.0, 1.0, smooth=True), m("GREATER_THAN", N["film"], 0.02))
    cover = m("MAXIMUM", cover, drip)
    dark = m("MULTIPLY", m("MULTIPLY", gin["Porous"], seen),
             m("MULTIPLY_ADD", cover, 0.75, m("MULTIPLY", N["damp"], 0.75)))
    dark = m("MULTIPLY", dark, m("MAXIMUM", gin["Damp"], m("MULTIPLY", cover, 0.4)))
    black = b.new("ShaderNodeEmission")
    black.inputs["Color"].default_value, black.inputs["Strength"].default_value = (0.0, 0.0, 0.0, 1.0), 0.0
    darker = b.new("ShaderNodeMixShader")
    for i, v in enumerate((dark, gin["Shader"], black.outputs[0])):
        b.put(darker.inputs[i], v)
    fres = b.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.33
    gloss = b.new("ShaderNodeBsdfGlossy", distribution="GGX")
    gloss.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    b.put(gloss.inputs["Roughness"], b.ramp(cover, 0.3, 1.0, 0.32, 0.14))
    wet = b.new("ShaderNodeMixShader")
    for i, v in enumerate((m("MULTIPLY", m("MULTIPLY", cover, seen), m("MULTIPLY_ADD", fres.outputs[0], 0.4, 0.02)),
                           darker.outputs[0], gloss.outputs[0])):
        b.put(wet.inputs[i], v)
    out = b.new("ShaderNodeMixShader")
    for i, v in enumerate((N["here"], gin["Shader"], wet.outputs[0])):
        b.put(out.inputs[i], v)
    b.put(gout["Shader"], out.outputs[0])
    b.put(gout["Film"], m("MULTIPLY", N["film"], N["here"]))
    b.put(gout["Wet"], m("MULTIPLY", N["damp"], N["here"]))


def node_group(scene=None, sea=None) -> bpy.types.NodeTree:
    """The shared group, with the waves of the scene's sea; one that nobody uses yet passes the shader on."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is None or ng.bl_idname != "ShaderNodeTree":
        ng = bpy.data.node_groups.new(GROUP, "ShaderNodeTree")
    if scene is None or sea is None:
        if not ng.get("fr_sig"):
            _build(ng, scene, [], 1.0, (0.0, 0.0, 0.0))
            ng["fr_sig"] = "empty"
        return ng
    s, su = scene.fresing, _su()
    rows, near = sea_rows(s), _near(scene)
    level = [round(float(v), 5) for v in sea.matrix_world.translation]
    sig = f"{VERSION} {su._rows_hash(rows)} {near:.1f} {level} {bool(s.sea_moving)} {scene.name}"
    if ng.get("fr_sig") != sig:
        _build(ng, scene, rows, near, level)
        node = ng.nodes.get("fr_time")
        if node is not None and s.sea_moving:
            su._time_driver(node.outputs[0], "default_value", scene, 1.0)
        ng["fr_sig"] = sig
    return ng


def _near(scene) -> float:
    """m from the camera: how far the sea's geometry draws its waves (as ``surroundings._make_sea``)."""
    root = _su().root_object()
    size = np.maximum(np.array(root["fr_max"], float) - np.array(root["fr_min"], float), 0.05)
    return max(40.0, 5.0 * float(max(size[0], size[1])))


# ---------------------------------------------------------------------------------------- in and out of a material

def _is(node, name=GROUP) -> bool:
    return node.bl_idname == "ShaderNodeGroup" and node.node_tree is not None and node.node_tree.name == name


def wrap(mat) -> bool:
    """The group after the look (and after the rain's, "FR weather"), inside a cut's or a fade's. True when it changed."""
    from . import weather_look
    if mat is None or mat.node_tree is None:
        return False
    nt, ng, changed = mat.node_tree, node_group(), False
    outer = [g for g in weather_look._outer_groups() if g != GROUP]
    for out in [n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial"]:
        sock = out.inputs.get("Surface")
        while sock is not None and sock.is_linked and any(_is(sock.links[0].from_node, g) for g in outer):
            sock = sock.links[0].from_node.inputs[0]
        if sock is None or not sock.is_linked or _is(sock.links[0].from_node):
            continue
        node = nt.nodes.new("ShaderNodeGroup")
        node.node_tree = ng
        node.name = node.label = NODE if not nt.nodes.get(NODE) else f"{NODE} {out.name}"
        node.location, node.hide = (out.location.x, out.location.y - 700), True
        node.inputs["Porous"].default_value = weather_look.porous(mat)
        node.inputs["Damp"].default_value = 0.0 if _grown(mat) else 1.0
        src = sock.links[0].from_socket
        if _is(src.node, weather_look.GROUP):
            a = src.node.inputs["Alpha"]
            if a.is_linked:
                nt.links.new(a.links[0].from_socket, node.inputs["Alpha"])
            else:
                node.inputs["Alpha"].default_value = a.default_value
        else:
            weather_look._see_through(nt, src.node, node)
        nt.links.remove(sock.links[0])
        nt.links.new(src, node.inputs["Shader"])
        nt.links.new(node.outputs["Shader"], sock)
        changed = True
    if not mat.get(TAG):
        mat[TAG] = True
    return changed


def _grown(mat) -> bool:
    """Marine growth (task 0116) has its own band at the water: only the shine is added."""
    from ..core import materials_lib
    spec = materials_lib.get(mat.get("fr_material", "")) or {}
    return bool(spec.get("marine"))


def is_wrapped(mat) -> bool:
    return bool(mat is not None and mat.node_tree is not None and any(_is(n) for n in mat.node_tree.nodes))


def unwrap(mat) -> bool:
    """Take the group out again: the tree is as it was."""
    changed = False
    nt = mat.node_tree
    for node in [n for n in nt.nodes if _is(n)] if nt is not None else ():
        src = node.inputs["Shader"].links[0].from_socket if node.inputs["Shader"].is_linked else None
        targets = [lk.to_socket for lk in node.outputs["Shader"].links]
        nt.nodes.remove(node)
        if src is not None:
            for t in targets:
                nt.links.new(src, t)
        changed = True
    if TAG in mat:
        del mat[TAG]
        changed = True
    return changed


# ---------------------------------------------------------------------------------------- what stands in the sea

def _tug(ob) -> bool:
    """The hull of a tug that works at a big ship (task 0890f; the ship herself is wet by numbers of her own, ``ship_water``)."""
    return ob.get("fr_boat_part") == "body" and ob.parent is not None and ob.parent.get("fr_ship_help") == "TUG"


def _candidates(scene) -> list:
    """Everything shown that can stand in the sea: parts, their decals and welds, props, the quay, a deck's hull."""
    from . import build, floaters
    su = _su()
    floats, memo = floaters.names(scene), {}
    out = []
    for ob in scene.objects:
        if ob.type != "MESH" or ob.data is None or ob.get(build.PROP_EXCLUDED) or ob.get(SKIN) is not None:
            continue
        if ob.hide_render and not _shows(ob):
            continue
        if ob.get(build.PROP_KIND) not in ("part", "decal", "weld") and ob.get(su.TAG) not in ENV \
                and not ob.get(su.PROP_TAG) and ob.get("fr_weather_target") is None and not _tug(ob):
            continue
        if floats and su._is_still(ob, floats, memo):
            continue
        out.append(ob)
    return out


def _world(ob) -> np.ndarray:
    from . import logic
    return np.array(logic.world(ob))


def _box(ob, M) -> np.ndarray:
    return np.array([[*c, 1.0] for c in ob.bound_box]) @ M.T[:, :3]


def _points(me) -> tuple:
    me.calc_loop_triangles()
    co, tr = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loop_triangles) * 3, np.int32)
    me.vertices.foreach_get("co", co)
    me.loop_triangles.foreach_get("vertices", tr)
    return co.reshape(-1, 3).astype(float), tr.reshape(-1, 3)


def _curves(ob) -> list:
    from . import animation
    cb = animation._bag(ob) if ob.animation_data is not None and ob.animation_data.action is not None else None
    return list(cb.fcurves) if cb is not None else []


def _moves(ob) -> bool:
    """It moves by itself, with or without Build: keys on it or on something that carries it (a vessel's rig does not count, nor
    do keys that only show, hide or fade it)."""
    from . import build
    p = ob
    while p is not None:
        ad, joint = p.animation_data, p.get(build.PROP_KIND) == "joint"
        if ad is not None and (any(joint or not fc.data_path.startswith(("hide_", '["')) for fc in _curves(p))
                               or any(joint or '["fr_' not in d.data_path for d in ad.drivers
                                      if not d.data_path.startswith("hide_"))):
            return True
        p = build.above(p)
    return False


def _shows(ob) -> bool:
    """A step shows or hides it during the built film."""
    return any(fc.data_path == "hide_render" for fc in _curves(ob))


def look(scene, sea) -> dict:
    """What stands in the sea now: {"still": {name: numbers}, "skins": {(vessel, the part a step shows or hides): points}, "moving": [names]}."""
    from . import vessel_motion
    s = scene.fresing
    level = np.array(sea.matrix_world.translation)
    rows = sea_rows(s)
    top, hs = W.reach(rows), 4.0 * W.sigma(rows)
    zone = 1.9 * top + 0.5
    afloat = s.background == "DECK"                                               # her own hull, also while she lies still
    on, skins, moving, props = {}, {}, [], []
    lengths: dict = {}

    def add_skin(ob, M, vessel, low, high):
        co, tr = _points(ob.data)
        co = co @ M[:3, :3].T + M[:3, 3] - level
        P, T = W.slab(co, tr, -zone, zone)
        at_water = P[np.abs(P[:, 2]) < 0.5] if len(P) else P
        if not len(T) or not W.makes_foam(low, high, W.section_width(at_water if len(at_water) > 1 else P), hs):
            return
        skins.setdefault((vessel, ob.name if _shows(ob) else ""), []).append(P + level if vessel else P)

    for ob in _candidates(scene):
        M = _world(ob)
        near, ride = vessel_motion.ride(ob)
        if ride:
            M = np.array(vessel_motion.moved(ob).inverted()) @ M                  # its place in still water
        # A prop can be moved by hand or given keys *after* Fit, with no further sync before a jump.
        # Bind it to the object at Fit. A vessel carrying it still supplies the rest row for its wet band.
        own = _moves(ob)
        live = bool(ob.get(_su().PROP_TAG)) and len(ob.data.polygons) <= MOVING_FACES
        bb = _box(ob, M) - level
        low, high = float(bb[:, 2].min()), float(bb[:, 2].max())
        if not (live or own) and (low > top + 0.1 or high < -zone):
            continue
        span = float(max(np.ptp(bb[:, 0]), np.ptp(bb[:, 1])))
        vessel = ride[0] if len(ride) == 1 and not ride[0].startswith("drive:") else ""
        kind = 1.0 if not ride or own else 2.0
        width = span if W.through(low, high, hs) else 0.0
        if ride:
            lengths[ride[0]] = max(lengths.get(ride[0], 0.0), span if low < 0.0 < high else 0.0)
        on[ob.name] = {"kind": kind, "k": W.wall_factor(width, rows, ship=bool(ride) or (afloat and ob.get(_su().TAG) is not None)), "ride": ride[0] if ride else "",
                       "row": (*M[2, :3], M[2, 3] - level[2]), "own": own}
        if own or (ride and not vessel):
            if ob.get("fr_kind") not in ("decal", "weld") and span >= 0.3 and len(ob.data.polygons) <= MOVING_FACES:
                moving.append((span, ob.name))
            continue
        if live and span >= 0.3:
            props.append((ob, M, vessel, low, high, span))
            continue
        if W.through(low, high, hs) and ob.get("fr_kind") not in ("decal", "weld"):
            add_skin(ob, M, vessel, low, high)
    # Reserve the limited live slots for known motion first. Surplus stationary props keep their
    # ordinary skin instead of losing their foam when a large set of props is added.
    props.sort(key=lambda p: (W.through(p[3], p[4], hs), p[5]), reverse=True)
    for ob, M, vessel, low, high, span in props:
        if len(moving) < MOVING_MOST:
            moving.append((span, ob.name))
        elif W.through(low, high, hs):
            add_skin(ob, M, vessel, low, high)
    for n in on.values():
        n["q"] = W.ship_factor(lengths.get(n["ride"], 0.0), rows) if n["kind"] > 1.5 else 1.0
    return {"on": on, "skins": {v: np.concatenate(p) for v, p in skins.items()},
            "moving": [n for _s, n in sorted(moving, reverse=True)[:MOVING_MOST]]}


# ---------------------------------------------------------------------------------------- the lace of foam

def about(s) -> str:
    """What the water's shader needs (its material's ``fr_edge``); "" = no lace."""
    if not wanted(s) or not s.sea_foam:
        return ""
    bft, toward = _su().sea_wind(s)
    spec = _su().sea_spec(s)
    from ..core import sea as sea_core
    cur = sea_core.current_vector(spec) if spec is not None else (0.0, 0.0)
    return json.dumps([round(W.strength(bft), 3), round(math.radians(toward), 4), round(float(cur[0]), 3),
                       round(float(cur[1]), 3)])


def foam(b, text: str, x, y, time, height, sig: float):
    """0 … 1: the lace. ``b``: the water shader's own node writer; ``height`` / ``sig``: the waves at the point."""
    st, toward, cx, cy = json.loads(text)
    m, v = b.math, b.vec
    ea = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=ATTR)
    e = b.sep(ea.outputs["Vector"])
    away = b.comb(e["X"], e["Y"], 0.0)
    # (halfway between two things the ways point apart and cancel out: the distance itself says that nothing is near; at a
    # skin the ways cancel too, and there the distance is less than a cell of the water)
    d = m("MAXIMUM", v("LENGTH", away), m("SUBTRACT", ea.outputs["Alpha"], CELL))
    way = v("NORMALIZE", away)
    side = v("DOT_PRODUCT", way, (-math.cos(toward), -math.sin(toward), 0.0))     # 1 = where the waves come from
    wide = m("MULTIPLY_ADD", side, 0.35, 0.78)
    down = m("MAXIMUM", v("DOT_PRODUCT", way, (cx, cy, 0.0)), 0.0)                # … drawn out down the current
    wide = m("MULTIPLY", m("MULTIPLY_ADD", down, 0.9, wide), W.FOAM_WIDTH * (0.55 + 0.6 * st))
    beat = b.ramp(height, -1.5 * sig, 2.0 * sig, 0.8, 1.2) if height is not None else 1.0     # a crest brings more
    near = m("SUBTRACT", 1.0, m("DIVIDE", d, m("MULTIPLY", wide, beat)))
    P = b.comb(m("MULTIPLY_ADD", time, -cx, x), m("MULTIPLY_ADD", time, -cy, y), 0.0)

    def noise(scale, detail, rate):
        return _noise(b, P, m("MULTIPLY", time, rate), scale, detail)
    torn = noise(1.7, 8.0, 0.16)                                                  # the lace
    gaps = b.ramp(noise(0.45, 2.0, 0.07), 0.35, 0.62, 0.35, 1.0)                  # here more of it, there hardly any
    th = m("MULTIPLY_ADD", m("MULTIPLY", near, gaps), -0.44 * (0.45 + 0.55 * st), 0.70 - 0.05 * st)
    lace = b.ramp(torn, th, m("ADD", th, 0.10), 0.0, 1.0, smooth=True)
    lace = m("MULTIPLY", lace, b.ramp(near, 0.0, 0.35, 0.0, min(1.0, 0.35 + st), smooth=True))
    # what lets go: patches that leave the lace, go outwards with the water that runs back and break up on the way. Two
    # turns, half a turn apart: each starts at the skin with a pattern of its own and has dissolved when it starts again
    loose, more = None, min(1.0, 0.2 + 1.1 * st)
    when = m("MULTIPLY", _noise(b, P, 0.0, 0.07, 0.0), 6.0)                       # not everywhere at the same moment
    for half in (0.0, 0.5):
        turn = m("ADD", m("DIVIDE", time, SHED_TIME), m("ADD", when, half + 100.0))
        part = m("FRACT", turn)
        gone = m("MULTIPLY", m("SUBTRACT", 1.0, m("POWER", m("SUBTRACT", 1.0, part), 2.0)), SHED_WAY)     # fast, then slower
        at = v("SUBTRACT", P, v("SCALE", way, scale=gone))
        n = _noise(b, at, m("MULTIPLY_ADD", m("FLOOR", turn), 7.3, m("MULTIPLY", time, 0.10)), 1.1, 7.0)
        # where this turn's foam is by now: a belt that goes out from the skin and widens
        belt = m("SUBTRACT", 1.0, m("DIVIDE", m("ABSOLUTE", m("SUBTRACT", d, m("ADD", gone, 0.3))),
                                    m("MULTIPLY_ADD", part, 1.5, 0.7)))
        life = m("SINE", m("MULTIPLY", part, math.pi))
        th = m("MULTIPLY_ADD", m("MULTIPLY", m("MAXIMUM", belt, 0.0), life), -0.36 * more, 0.74)
        one = b.ramp(n, th, m("ADD", th, 0.08), 0.0, more, smooth=True)
        loose = one if loose is None else m("MAXIMUM", loose, one)
    from . import wading_look
    contact = m("MULTIPLY", m("MAXIMUM", lace, loose), m("GREATER_THAN", e["Z"], 0.9))
    contact.node.label = wading_look.CONTACT
    return contact


def _noise(b, P, w, scale: float, detail: float):
    n = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
    for k, q in (("Scale", scale), ("Detail", detail), ("Roughness", 0.68)):
        n.inputs[k].default_value = q
    b.put(n.inputs["Vector"], P)
    b.put(n.inputs["W"], w)
    return n.outputs["Fac"]


def caps(b, share, plain, co, time, dist):
    """A white cap near the camera as foam: torn at its edge, holes in it, thicker here than there. ``share`` 0 … 1 = how far
    inside the cap (a soft ramp: drawn as it is, a cap is a smooth white oval); ``plain`` = the look of before, for the
    distance, where the pattern is smaller than a pixel."""
    m = b.math
    torn = _noise(b, co, m("MULTIPLY", time, 0.22), 1.5, 9.0)
    broad = _noise(b, co, m("MULTIPLY", time, 0.12), 0.35, 3.0)
    amount = m("MULTIPLY", share, b.ramp(broad, 0.32, 0.62, 0.82, 1.0))                # a cap is a few patches, not one
    th = m("MULTIPLY_ADD", amount, -0.45, 0.80)
    foam_ = m("MULTIPLY", b.ramp(torn, th, m("ADD", th, 0.09), 0.0, 1.0, smooth=True), b.ramp(share, 0.0, 0.12, 0.0, 1.0))
    thick = b.ramp(m("SUBTRACT", torn, th), 0.05, 0.30, 0.70, 1.0)
    far = b.ramp(dist, CAPS_FAR[0], CAPS_FAR[1], 0.0, 1.0, smooth=True)
    return m("MULTIPLY_ADD", plain, far, m("MULTIPLY", m("MULTIPLY", foam_, thick), m("SUBTRACT", 1.0, far)))


def _skins(scene, sea, got: dict) -> dict:
    """The hidden meshes, one per vessel (and per part that a step shows or hides), given the skins found."""
    have = {tuple((ob.get(SKIN) + "\n").split("\n")[:2]): ob for ob in bpy.data.objects if ob.get(SKIN) is not None}
    for v, ob in list(have.items()):
        if v not in got:
            _drop(have.pop(v))
    for v, P in got.items():
        ob = have.get(v)
        if ob is None:
            ob = bpy.data.objects.new("FR Sea: water's edge", bpy.data.meshes.new("FR Sea: water's edge"))
            ob[SKIN] = "\n".join(v)
            _su()._collection(scene).objects.link(ob)
            ob.hide_render = ob.hide_viewport = ob.hide_select = True
            have[v] = ob
        me, n = ob.data, len(P)
        me.clear_geometry()
        me.vertices.add(n)
        me.loops.add(n)
        me.polygons.add(n // 3)
        me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
        me.loops.foreach_set("vertex_index", np.arange(n, dtype=np.int32))
        me.polygons.foreach_set("loop_start", np.arange(0, n, 3, dtype=np.int32))
        me.update()
        if not v[0]:
            ob.matrix_world = sea.matrix_world.copy()
    return have


def _drop(ob) -> None:
    me = ob.data
    bpy.data.objects.remove(ob)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


def _tree(skins: dict, moving: list) -> bpy.types.NodeTree:
    """The sea's modifier: every point's way from the nearest skin."""
    ng = bpy.data.node_groups.get(SEA_GROUP)
    sig = f"{VERSION} {sorted((v, o.name, o.session_uid) for v, o in skins.items())} " + str(
        [(n, o.session_uid, _shows(o)) for n, o in ((n, bpy.data.objects.get(n)) for n in moving) if o is not None])
    if ng is not None and ng.get("fr_sig") == sig and ng.bl_idname == "GeometryNodeTree":
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(SEA_GROUP, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    if ng.animation_data is not None:
        ng.animation_data_clear()
    ng.nodes.clear()
    b = _su()._NB(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    join = b.new("GeometryNodeJoinGeometry")

    def info(ob, space="RELATIVE"):
        n = b.new("GeometryNodeObjectInfo", transform_space=space)
        n.inputs["Object"].default_value = ob
        return n.outputs

    def shown(geo, name):
        """The skin only while the part is shown: read from the part itself."""
        part = bpy.data.objects.get(name) if name else None
        if part is None:
            return geo
        sw = b.new("GeometryNodeSwitch", input_type="GEOMETRY")
        val = b.new("ShaderNodeValue")
        fc = val.outputs[0].driver_add("default_value")
        fc.driver.type = "SCRIPTED"
        q = fc.driver.variables.new()
        q.name, q.targets[0].id, q.targets[0].data_path = "h", part, "hide_render"
        fc.driver.expression = "1 - h"
        b.put(sw.inputs["Switch"], b.math("GREATER_THAN", val.outputs[0], 0.5))
        b.put(sw.inputs["True"], geo)
        return sw.outputs[0]
    for (v, seen), ob in sorted(skins.items()):
        if not v:
            b.nt.links.new(shown(info(ob)["Geometry"], seen), join.inputs[0])
            continue
        rig = bpy.data.objects.get(v)
        if rig is None:
            continue
        tr = b.new("GeometryNodeTransform")                                       # its still place, moved as she is now
        tr.inputs["Mode"].default_value = "Matrix"
        b.put(tr.inputs["Geometry"], info(ob, "ORIGINAL")["Geometry"])
        b.put(tr.inputs["Transform"], info(rig)["Transform"])
        b.nt.links.new(shown(tr.outputs[0], seen), join.inputs[0])
    live = b.new("GeometryNodeJoinGeometry") if moving else None
    for name in moving:
        ob = bpy.data.objects.get(name)
        if ob is None:
            continue
        geo = info(ob)["Geometry"]
        box = b.new("GeometryNodeBoundBox")
        b.put(box.inputs[0], geo)
        sw = b.new("GeometryNodeSwitch", input_type="GEOMETRY")                    # only while it is in the water
        b.put(sw.inputs["Switch"], b.math("MULTIPLY", b.math("LESS_THAN", b.sep(box.outputs["Min"])["Z"], -W.THROUGH[0]),
                                          b.math("GREATER_THAN", b.sep(box.outputs["Max"])["Z"], -0.3)))
        b.put(sw.inputs["True"], geo)
        b.nt.links.new(shown(sw.outputs[0], name if _shows(ob) else ""), live.inputs[0])
    if live is not None:
        # Like W.slab, measure the sides only. A shallow bottom would otherwise draw a white rectangle.
        normal = b.new("GeometryNodeInputNormal").outputs[0]
        sides = b.new("GeometryNodeDeleteGeometry", domain="FACE")
        b.put(sides.inputs["Geometry"], live.outputs[0])
        b.put(sides.inputs["Selection"], b.math("GREATER_THAN", b.math("ABSOLUTE", b.sep(normal)["Z"]), W.SKIN_UP))
        b.nt.links.new(sides.outputs[0], join.inputs[0])
    prox = b.new("GeometryNodeProximity", target_element="FACES")
    b.put(prox.inputs[0], join.outputs[0])
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    way = b.sep(b.vec("SUBTRACT", pos, prox.outputs["Position"]))
    there = b.math("MULTIPLY", b.math("LESS_THAN", prox.outputs["Distance"], NEAR),
                   b.math("GREATER_THAN", b.math("ADD", prox.outputs["Is Valid"], 0.0), 0.5))
    far = b.math("MULTIPLY_ADD", b.math("ABSOLUTE", way["Z"]), 1.5, b.vec("LENGTH", b.comb(way["X"], way["Y"], 0.0)))
    st = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT_COLOR", domain="POINT")     # (what lies deeper is farther)
    col = b.new("FunctionNodeCombineColor")
    for k, q in (("Red", way["X"]), ("Green", way["Y"]), ("Blue", there), ("Alpha", far)):
        b.put(col.inputs[k], q)
    box = b.new("GeometryNodeBoundBox")              # the search costs the most (70,000 points a frame): only round the skins
    b.put(box.inputs[0], join.outputs[0])
    at, lo, hi = b.sep(pos), b.sep(box.outputs["Min"]), b.sep(box.outputs["Max"])
    close = None
    for ax in "XY":
        for q in (b.math("GREATER_THAN", at[ax], b.math("SUBTRACT", lo[ax], 1.5 * NEAR)),
                  b.math("LESS_THAN", at[ax], b.math("ADD", hi[ax], 1.5 * NEAR))):
            close = q if close is None else b.math("MULTIPLY", close, q)
    b.put(st.inputs["Selection"], close)
    b.put(st.inputs["Geometry"], gin.outputs[0])
    b.put(st.inputs["Name"], ATTR)
    b.put(st.inputs["Value"], col.outputs[0])
    b.put(gout.inputs[0], st.outputs[0])
    ng["fr_sig"] = sig
    return ng


# ---------------------------------------------------------------------------------------- the scene

def _key(scene, s, root, sea) -> str:
    """What the band and the lace hang on; the same key: nothing to do."""
    from . import build, floaters
    su = _su()
    props = [[o.name, bool(o.hide_render), [round(float(v), 3) for r in o.matrix_world for v in r]]
             for o in scene.objects if o.get(su.PROP_TAG) or o.get("fr_weather_target") is not None]
    text = json.dumps([VERSION, su._waterline_key(scene, s, root.get("fr_kind", ""), root, float(sea.location.z)),
                       root.get("fr_key", ""), [list(r) for r in sea_rows(s)], str(s.anim_baked), about(s), props, sea.name,
                       len(scene.objects), sorted(floaters.names(scene)), build.PROP_KIND])
    return hashlib.md5(text.encode()).hexdigest()


def sync(scene) -> None:
    """The band and the lace as the scene stands now; everything out again without a sea or without the tick."""
    s, su = scene.fresing, _su()
    root = su.root_object()
    sea = next((o for o in su._objects(scene) if o.get(su.TAG) == "sea"), None) if wanted(s) and root is not None else None
    if sea is None:
        clear(scene)
        return
    sea_order.ensure(sea.modifiers)
    key = _key(scene, s, root, sea)
    if sea.get(KEY) == key and bpy.data.node_groups.get(GROUP) is not None:
        _wrap_all(scene, [o for o in scene.objects if o.get(ON) is not None])     # (a look picked since)
        return
    bpy.context.view_layer.update()
    got = look(scene, sea)
    node_group(scene, sea)
    kept = []
    for ob in [o for o in scene.objects if o.get(ON) is not None and o.name not in got["on"]]:
        _dry(ob, lift=not s.anim_baked)
    for name, n in got["on"].items():
        ob = bpy.data.objects.get(name)
        if ob is None:
            continue
        _put(ob, ON, (n["kind"], n["k"], n["q"]))
        if n["kind"] > 1.5:
            _put(ob, ROW, n["row"])
        elif ROW in ob:
            del ob[ROW]
        kept.append(ob)
    _wrap_all(scene, kept)
    lace = bool(about(s)) and (got["skins"] or got["moving"])
    skins = _skins(scene, sea, got["skins"] if lace else {})
    mod = sea.modifiers.get(MOD)
    if lace:
        ng = _tree(skins, got["moving"])
        if mod is None:
            mod = sea.modifiers.new(MOD, "NODES")
        if mod.node_group != ng:
            mod.node_group = ng
        sea_order.ensure(sea.modifiers)
    elif mod is not None:
        sea.modifiers.remove(mod)
    sea[KEY] = key


def _put(ob, name: str, v) -> None:
    v = [float(q) for q in v]
    was = ob.get(name)
    if was is None or len(was) != len(v) or any(abs(a - b) > 1e-6 for a, b in zip(was, v)):
        ob[name] = v


def _dry(ob, lift: bool = True) -> None:
    """``lift`` False: a film is built and stays; its keys for this part wait for the tick to come back."""
    for k in (ON, ROW, *(LIFTS if lift else ())):
        if k in ob:
            if k in LIFTS:
                _unkey(ob)
            del ob[k]


def _wrap_all(scene, objs) -> None:
    from . import weather_look
    use = {m for ob in objs for m in weather_look._materials(ob) if weather_look.wanted(m)}
    for m in use:
        if not m.get(TAG) or not is_wrapped(m):
            wrap(m)
    names = {m.name for m in use}
    for m in bpy.data.materials:
        if m.get(TAG) and m.name not in names:
            unwrap(m)


def clear(scene) -> None:
    """Everything out: objects, materials and the sea are as they were."""
    if bpy.data.node_groups.get(GROUP) is None and bpy.data.node_groups.get(SEA_GROUP) is None:
        return
    for ob in list(bpy.data.objects):
        if ob.get(SKIN) is not None:
            _drop(ob)
            continue
        if ob.get(ON) is not None or ob.get(LIFT) is not None:
            _dry(ob, lift=not scene.fresing.anim_baked)
        if KEY in ob:
            del ob[KEY]
        if ob.type == "MESH" and ob.modifiers.get(MOD) is not None:
            ob.modifiers.remove(ob.modifiers[MOD])
    for m in bpy.data.materials:
        if m.get(TAG):
            unwrap(m)
    for n in (GROUP, SEA_GROUP):
        ng = bpy.data.node_groups.get(n)
        if ng is not None and ng.users == 0:
            bpy.data.node_groups.remove(ng)


# ---------------------------------------------------------------------------------------- Build: what dips in and out

def _unkey(ob) -> None:
    from . import animation
    cb = animation._bag(ob)
    for fc in [f for f in cb.fcurves if f.data_path in [f'["{k}"]' for k in LIFTS]] if cb is not None else ():
        cb.fcurves.remove(fc)


def after_clear(scene) -> None:
    """Stop: no part has just come out of the water."""
    for ob in scene.objects:
        if LIFT in ob:
            _unkey(ob)
            for k in LIFTS:
                if k in ob:
                    del ob[k]
    for ob in bpy.data.objects:
        if KEY in ob:
            del ob[KEY]


def bake(scene, frames: int) -> list:
    """Build: per part that a step takes down to the sea, how far it has come up out of it – a plane over the part, keyed."""
    from ..core.thin_keys import thin
    from . import animation, flex
    s, su = scene.fresing, _su()
    if not wanted(s):
        return []
    after_clear(scene)
    sync(scene)
    sea = next((o for o in su._objects(scene) if o.get(su.TAG) == "sea"), None)
    if sea is None:
        return []
    level, top = float(sea.matrix_world.translation.z), W.reach(sea_rows(s))
    obs = [o for o in scene.objects if o.get(ON) is not None and _moves(o)]
    if not obs:
        return []
    places = flex.read_places(scene, obs, 1, frames)
    rate = scene.render.fps / max(scene.render.fps_base, 1e-6)
    for ob in obs:
        A = places.get(ob.name)
        if A is None:
            continue
        row = np.asarray(A)[:, 2, :].astype(float)
        row[:, 3] -= level
        box = np.array([list(c) for c in ob.bound_box])
        if (row[:, :3] @ box.T + row[:, 3:]).min() > top + 0.1:
            _dry(ob)                                                              # it never comes down to the water
            continue
        L = W.lifts(row, box, rate, top)
        far = float(np.abs(box).max()) + 1e-6
        if np.abs(L).max() * max(far, 1.0) < 0.02:
            continue
        cb = animation._channelbag(ob, "OBJECT")
        t = np.arange(1, len(L) + 1)
        for k, name in enumerate((HIGH, LIFT)):
            ob[name] = [float(q) for q in L[0, k]]
            for i in range(4):
                tol = 0.02 if i == 3 else 0.01 / far
                animation._write(cb, f'["{name}"]', i, [(float(t[j]), float(L[j, k, i]), "LINEAR", "AUTO")
                                                        for j in thin(t, L[:, k, i], tol)])
    return []
