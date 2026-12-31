"""What goes with a big ship that sinks and rises (task 0890f): the water that stands on her deck and runs over its edges, her steel wet up to where the
sea has been, timber under the load, the tugs' lines.

**Which water:** the sea of the project covers the deck, as a front that comes over her edges (``ship_flood.py``). Added are two thin things of her own –
``FILM`` (a sheet on the deck, over it by what ``core.ship_moves.water`` says) and ``FALLS`` (what runs down her sides) – and four numbers a picture on
her parts that her paint reads (``ship_looks.sea_wet``). Nothing is worked out while the film plays; what it costs: ``tasks/0890/MOVES-API.md``.
"""
from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import boats as core, ship_flood as F, ship_moves as M, thin_keys
from . import boats as BB, transporter as T
from .lamps import _N, _seconds

WET, SHINE, SEA, RUNS = "fr_ship_wet", "fr_ship_shine", "fr_ship_sea", "fr_ship_runs"
FLAT, HIGH = "fr_ship_flat", "fr_ship_film"      # how wet what looks up is (her deck: not before the sea has run over all of it); the water that stands in its middle (``fr_ship_deck`` is her deck's paint)
ROPE = "FR towline"
SAG, LOOSE = .02, .22                    # how far a towline hangs through, of its length: pulling, let go
VERSION = 2


def drop(ob) -> None:
    """One of these out of the project, with its shape when nobody else has it."""
    me = ob.data
    bpy.data.objects.remove(ob)
    if me is not None and me.users == 0:
        bpy.data.batch_remove([me])


def _object(scene, root, what: str, name: str, me, nr: int = 0, parent=True):
    from . import ship_moves as S
    ob = bpy.data.objects.new(name, me)
    BB._collection(scene).objects.link(ob)
    if parent:
        ob.parent = root
    return S.mark(ob, root, what, nr)


# ------------------------------------------------------------------------------------------------- timber

def crib(scene, item, root, lim, load, on: bool, spot, turn: float, size) -> int:
    """Timber blocks under the load where it will stand, each cut to its underside. -> how many"""
    from . import ship_moves as S, transporter_load as TL
    for o in S.help_of(scene, root, "CRIB"):
        drop(o)
    gap = load.bed - lim.deck
    if gap < .1 or gap > 3.1:                                           # it stands on her deck, or on something of its own
        return 0
    thing = TL.Thing(scene, S.load_of(scene, item))
    x = np.arange(-size[0] / 2 + .8, size[0] / 2 - .5, max(3.0, size[0] / 45))
    y = np.arange(-size[1] / 2 + .9, size[1] / 2 - .6, max(2.8, size[1] / 14))
    x, y = x - x.mean() if len(x) else np.zeros(1), y - y.mean() if len(y) else np.zeros(1)
    C = np.stack(np.meshgrid(x, y, indexing="ij"), -1).reshape(-1, 2) + spot
    x0, x1, y0, y1 = lim.free
    C = C[(C[:, 0] > x0 + .4) & (C[:, 0] < x1 - .4) & (C[:, 1] > y0 + .9) & (C[:, 1] < y1 - .9)]
    if not len(C):
        return 0
    B0 = np.linalg.inv(M.turned((load.at, spot), turn, load.bed - load.bottom))
    W = np.array(root.matrix_world, float) @ B0
    under = np.full((len(C), 5), np.nan)
    for i, (dx, dy) in enumerate(((0, 0), (.28, .75), (.28, -.75), (-.28, .75), (-.28, -.75))):
        P = np.c_[C + (dx, dy), np.full(len(C), load.bed - 2.0), np.ones(len(C))] @ W.T
        h = thing.met(P[:, :3], 1.0)
        under[:, i] = h - thing.lo[2]                                   # over its lowest point
    ok = np.isfinite(under).all(1) & (np.nanmax(np.nan_to_num(under, nan=9.0), 1) < 1.2)
    C, top = C[ok], load.bed + under[ok].min(1)
    if not len(C):
        return 0
    lo = np.c_[C - (.3, .8), np.full(len(C), lim.deck)]
    hi = np.c_[C + (.3, .8), top - .004]
    me = _boxes("Cribbing", lo, hi)
    me.materials.append(BB.material("timber"))
    _object(scene, root, "CRIB", "Cribbing", me)
    return len(C)


def _boxes(name: str, lo, hi):
    n = len(lo)
    k = np.array([[a, b, c] for a in (0, 1) for b in (0, 1) for c in (0, 1)])
    V = (lo[:, None] + (hi - lo)[:, None] * k[None]).reshape(-1, 3)
    faces = np.array(((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)))
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], (faces[None] + 8 * np.arange(n)[:, None, None]).reshape(-1, 4).tolist())
    me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", V.astype("f4").ravel())
    return me


# ------------------------------------------------------------------------------------------------- towlines

def _rope_group():
    ng = bpy.data.node_groups.get(ROPE)
    if ng is not None and ng.library is None and ng.get("fr_version") == VERSION:
        return ng
    if ng is None or ng.library is not None:
        ng = bpy.data.node_groups.new(ROPE, "GeometryNodeTree")
        for name, sort in (("Geometry", "Geometry"), ("Tug", "Object"), ("On the tug", "Vector"), ("Load", "Object"), ("On the load", "Vector"), ("Sag", "Float"), ("Thick", "Float"), ("Material", "Material")):
            ng.interface.new_socket(name, in_out="INPUT", socket_type="NodeSocket" + sort)
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng.nodes.clear()
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput")
    ends = []
    for who, at in (("Tug", "On the tug"), ("Load", "On the load")):
        oi, tp = N.new("GeometryNodeObjectInfo"), N.new("FunctionNodeTransformPoint")
        oi.transform_space = "RELATIVE"
        L.new(gi.outputs[who], oi.inputs["Object"])
        L.new(gi.outputs[at], tp.inputs[0])
        L.new(oi.outputs["Transform"], tp.inputs["Transform"])
        ends.append(tp.outputs[0])
    mid, low, dist, sag, down = N.new("ShaderNodeVectorMath"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeMath"), N.new("ShaderNodeCombineXYZ")
    mid.operation, dist.operation, sag.operation, low.operation = "ADD", "DISTANCE", "MULTIPLY", "MULTIPLY_ADD"
    for nd in (mid, dist):
        L.new(ends[0], nd.inputs[0])
        L.new(ends[1], nd.inputs[1])
    L.new(dist.outputs["Value"], sag.inputs[0])
    L.new(gi.outputs["Sag"], sag.inputs[1])
    neg = N.new("ShaderNodeMath")
    neg.operation = "MULTIPLY"
    neg.inputs[1].default_value = -2.0
    L.new(sag.outputs[0], neg.inputs[0])
    L.new(neg.outputs[0], down.inputs[2])
    L.new(mid.outputs[0], low.inputs[0])
    low.inputs[1].default_value = (.5, .5, .5)
    L.new(down.outputs[0], low.inputs[2])
    bz, circle, skin, mat = N.new("GeometryNodeCurveQuadraticBezier"), N.new("GeometryNodeCurvePrimitiveCircle"), N.new("GeometryNodeCurveToMesh"), N.new("GeometryNodeSetMaterial")
    bz.inputs["Resolution"].default_value, circle.inputs["Resolution"].default_value = 24, 8
    for s, v in (("Start", ends[0]), ("Middle", low.outputs[0]), ("End", ends[1])):
        L.new(v, bz.inputs[s])
    L.new(gi.outputs["Thick"], circle.inputs["Radius"])
    L.new(bz.outputs[0], skin.inputs["Curve"])
    L.new(circle.outputs[0], skin.inputs["Profile Curve"])
    L.new(skin.outputs[0], mat.inputs["Geometry"])
    L.new(gi.outputs["Material"], mat.inputs["Material"])
    L.new(mat.outputs[0], N.new("NodeGroupOutput").inputs[0])
    for i, nd in enumerate(N):
        nd.location = (190 * (i % 7), -220 * (i // 7))
    ng["fr_version"] = VERSION
    return ng


def lines(scene, item, root, load, tugs, spots, turn: float, berth) -> list:
    """A line from every tug's after deck to the load's nearest strong point over the water."""
    from . import ground_drag as GD, ship_moves as S
    ob = S.load_of(scene, item)
    P = []
    for o, W, a, b, ev in GD._shapes(scene, GD.members(scene, [ob]).values()):
        if o.type == "MESH" and not ev:
            Q = np.empty(3 * len(o.data.vertices), "f4")
            o.data.vertices.foreach_get("co", Q)
            Q = Q.reshape(-1, 3)[::max(1, len(o.data.vertices) // 4000)].astype(float)
        else:
            Q = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])], float)
        P.append(np.c_[Q, np.ones(len(Q))] @ np.array(W, float).T)
    P = np.concatenate(P)
    H = P @ S.to_ship(root).T                                           # on her, where the load is at home
    A = H @ M.turned((load.at, berth[:2]), turn, 0.0).T                   # … and where it comes to stand, seen from above
    over = H[:, 2] - load.bottom - load.draught
    good = (over > .4) & (over < 9.0)
    good = good if good.any() else over > -1.0
    out = []
    back = np.linalg.inv(np.array(ob.matrix_world, float))
    for i, (tug, (x, y, h, _t)) in enumerate(zip(tugs, spots)):
        d = np.array([math.cos(h), math.sin(h)])
        w = np.array([-d[1], d[0]])
        q = A[:, :2] - berth[:2]
        score = np.where(good, q @ d - .5 * np.abs(q @ w - np.array([x, y]) @ w) - .03 * over, -1e9)
        spot = back @ P[int(score.argmax())]
        f = core.floats(BB.spec(tug))
        lay = core.design_of(BB.spec(tug)).frame
        z = float(lay.layout(BB.spec(tug)).areas["main"].z) + .7 if lay is not None else 1.5
        me = bpy.data.meshes.new("Towline")
        line = _object(scene, root, "LINE", f"Towline {i + 1}", me, i, parent=False)
        mod = line.modifiers.new(ROPE, "NODES")
        mod.node_group = _rope_group()
        for name, v in (("Tug", tug), ("On the tug", (-.22 * float(f.length), 0.0, z)), ("Load", ob), ("On the load", tuple(float(c) for c in spot[:3])), ("Sag", SAG), ("Thick", .045), ("Material", BB.material("rope"))):
            T.V._slot(mod, name).value = v
        out.append(line)
    return out


def sag(line, v) -> None:
    """How far a line hangs through, picture by picture."""
    from . import animation
    mod = line.modifiers.get(ROPE)
    if mod is None or mod.node_group is None:
        return
    sock = T.V._slot(mod, "Sag")
    f = np.arange(1, len(v) + 1)
    rows = [(int(f[i]), float(v[i]), "LINEAR", "AUTO") for i in thin_keys.thin(f, v, .002)]
    animation._write(animation._channelbag(line, "OBJECT"), sock.path_from_id("value"), 0, rows)


# ------------------------------------------------------------------------------------------------- the water of the deck

def _sheet(form, x0: float, x1: float, z: float, share):
    """The deck between x0 and x1 as a fine sheet, and the way round its open edge: port side aft to forward … -> (mesh, edge points (n, 2))"""
    c = 33                                                              # points across
    xs = np.linspace(x0 + .02, x1 - .02, max(int((x1 - x0) / 1.5), 8) + 1)
    half = np.array([max(float(form.edge(x)) - .03, .3) for x in xs])
    t = np.linspace(-1, 1, c)
    V = np.stack([np.repeat(xs, c), (half[:, None] * t).ravel(), np.zeros(c * len(xs))], -1)
    V[:, 2] = share(V[:, 0], V[:, 1])                                   # its height is a share of what stands in the middle: the sheet is stretched upright (``keys``)
    i = (np.arange(len(xs) - 1)[:, None] * c + np.arange(c - 1)).ravel()
    faces = np.stack([i, i + c, i + c + 1, i + 1], -1)
    me = bpy.data.meshes.new("Water on the deck")
    me.from_pydata(V.tolist(), [], faces.tolist())
    me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", V.astype("f4").ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    return me, np.r_[np.c_[xs[::-1], half[::-1]], np.c_[xs, -half]]


def _share(lay, lim):
    """How high what runs off stands at places of her deck, 1 = as in its middle (``core/ship_flood.share``)."""
    from ..core import ship_flood as F
    a, f = lay.areas["main"], lay.form
    g = F.grid(f.edge, lambda x: f.side(x, 0.0), float(a.x0), float(a.x1), float(f.bow), float(lay.beam), float(lim.deck), ())
    s = F.share(g)

    def at(x, y):
        u, v = np.clip((np.asarray(x) - g.x0) / g.dx, 0, g.nx - 1e-6), np.clip((np.asarray(y) - g.y0) / g.dx, 0, g.ny - 1e-6)
        i, j = u.astype(int), v.astype(int)
        u, v = u - i, v - j
        return (s[j, i] * (1 - u) + s[j, i + 1] * u) * (1 - v) + (s[j + 1, i] * (1 - u) + s[j + 1, i + 1] * u) * v
    return at


def _falls(form, edge, z: float):
    """What runs down her sides and her stern: a skirt just outside the plates, wider the deeper it falls."""
    low = -1.0
    k = 9
    q = np.r_[0.0, np.cumsum(np.hypot(*np.diff(edge, axis=0).T))]
    n = max(int(q[-1] / 2.0), 8)
    s = np.linspace(0, q[-1], n + 1)
    P = np.stack([np.interp(s, q, edge[:, 0]), np.interp(s, q, edge[:, 1])], -1)
    d = np.gradient(P, axis=0)
    d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
    out = np.stack([d[:, 1], -d[:, 0]], -1)                              # (round from the port bow over the stern to the starboard bow the sea is to the right)
    mid = np.array([edge[:, 0].mean(), 0.0])
    out *= np.sign(((P - mid) * out).sum(1).mean() or 1.0)
    f = np.linspace(0, 1, k)
    V, R = [], []
    for j in f:
        h = (z - low) * j
        off = .04 + .10 * math.sqrt(h)
        V.append(np.c_[P + out * off, np.full(n + 1, z - h)])
        R.append(np.c_[s, np.full(n + 1, h), np.zeros(n + 1)])
    V, R = np.concatenate(V), np.concatenate(R)
    i = (np.arange(k - 1)[:, None] * (n + 1) + np.arange(n)).ravel()
    me = bpy.data.meshes.new("Water over the side")
    me.from_pydata(V.tolist(), [], np.stack([i, i + 1, i + n + 2, i + n + 1], -1).tolist())
    me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", R.astype("f4").ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    return me


def material(what: str):
    """``FILM`` = the sheet on the deck, ``FALLS`` = the water that falls."""
    name = "FR ship water " + what.lower()
    m = bpy.data.materials.get(name)
    if m is not None and m.library is None and m.get("fr_v") == VERSION:
        return m
    if m is None or m.library is not None:
        m = bpy.data.materials.new(name)
    m["fr_v"] = VERSION
    m.use_nodes = True
    m.diffuse_color = (.45, .60, .62, .5)
    nt = m.node_tree
    nt.nodes.clear()
    b = _N(nt)
    out = b.new("ShaderNodeOutputMaterial").inputs[0]
    rest, t, runs = b.attr("GEOMETRY", "rest", "Vector"), _seconds(b), b.attr("INSTANCER", RUNS)
    x, y, share = b.split(rest)
    foam = b.new("ShaderNodeBsdfDiffuse")
    foam.inputs["Color"].default_value = (.80, .84, .84, 1)
    if what == "FILM":
        p = b.new("ShaderNodeCombineXYZ")
        away = b.m("MULTIPLY", b.m("SIGN", y), b.m("MULTIPLY", t, 1.6))    # it runs to both sides
        b.put(p.inputs[0], b.m("MULTIPLY", x, .8))
        b.put(p.inputs[1], b.m("SUBTRACT", y, away))
        b.put(p.inputs[2], b.m("MULTIPLY", t, .35))
        ripple = BB._noise(b, p.outputs[0], .55, 4.0, .6)
        normal = BB._bump(b, ripple, .55, .16)
        from . import ship_flood
        body = b.new("ShaderNodeBsdfPrincipled")                         # the deeper, the less of the plates is seen, as in the sea beside it
        body.inputs["Base Color"].default_value, body.inputs["Roughness"].default_value = (.008, .045, .050, 1), .08
        nt.links.new(normal, body.inputs["Normal"])
        deep = b.new("ShaderNodeMixShader")
        b.put(deep.inputs[0], b.m("SUBTRACT", 1.0, b.m("EXPONENT", b.m("MULTIPLY", b.m("MULTIPLY", share, b.attr("INSTANCER", HIGH)), -1 / ship_flood.CLEAR))))
        nt.links.new(ship_flood.thin(b, normal), deep.inputs[1])
        nt.links.new(body.outputs[0], deep.inputs[2])
        water = deep.outputs[0]
        # it draws back to her middle: a ragged edge where the last of it lies
        depth = b.m("SUBTRACT", b.m("MULTIPLY", share, b.attr("INSTANCER", HIGH)), b.m("MULTIPLY", b.m("ABSOLUTE", b.m("SUBTRACT", ripple, .5)), .05))
        streak = BB._noise(b, b.v("MULTIPLY", p.outputs[0], (1.0, .22, 1.0)), 1.1, 6.0, .72)
        white = b.m("MULTIPLY", b.step(streak, .55, .72), b.m("MULTIPLY", b.step(runs, .01, .30), .5))
        mx = b.new("ShaderNodeMixShader")
        b.put(mx.inputs[0], white)
        nt.links.new(water, mx.inputs[1])
        nt.links.new(foam.outputs[0], mx.inputs[2])
        clear, all_ = b.new("ShaderNodeBsdfTransparent"), b.new("ShaderNodeMixShader")
        b.put(all_.inputs[0], b.step(depth, .004, .016))
        nt.links.new(clear.outputs[0], all_.inputs[1])
        nt.links.new(mx.outputs[0], all_.inputs[2])
        nt.links.new(all_.outputs[0], out)
        return m
    # falling water: long threads that break up, faster and whiter further down
    p = b.new("ShaderNodeCombineXYZ")
    b.put(p.inputs[0], b.m("MULTIPLY", x, 1.7))
    b.put(p.inputs[1], b.m("SUBTRACT", b.m("MULTIPLY", b.m("SQRT", b.m("MAXIMUM", y, 0.0)), .9), b.m("MULTIPLY", t, 1.9)))
    fine = BB._noise(b, p.outputs[0], 1.0, 6.0, .70)
    c = b.new("ShaderNodeCombineXYZ")
    b.put(c.inputs[0], b.m("MULTIPLY", x, .16))
    b.put(c.inputs[1], b.m("MULTIPLY", t, .25))
    broad = BB._noise(b, c.outputs[0], 1.0, 2.0, .5)                     # some stretches of the edge run more than others
    much = b.m("ADD", b.m("MULTIPLY", b.step(runs, 0.0, .45), .17), b.m("MULTIPLY", b.m("SUBTRACT", b.step(broad, .34, .66), .5), .16))
    line = b.m("SUBTRACT", .60, much)
    body = b.m("MULTIPLY", b.step(b.m("SUBTRACT", fine, line), 0.0, .13), b.step(runs, .002, .02))
    fresh = b.new("ShaderNodeBsdfPrincipled")
    fresh.inputs["Base Color"].default_value = (.30, .40, .41, 1)
    fresh.inputs["Roughness"].default_value = .18
    see = b.new("ShaderNodeBsdfTransparent")
    white = b.new("ShaderNodeMixShader")
    b.put(white.inputs[0], b.m("ADD", .12, b.m("MULTIPLY", b.step(y, .4, 5.0), .45)))
    nt.links.new(fresh.outputs[0], white.inputs[1])
    nt.links.new(foam.outputs[0], white.inputs[2])
    mx = b.new("ShaderNodeMixShader")
    b.put(mx.inputs[0], b.m("MULTIPLY", body, .72))
    nt.links.new(see.outputs[0], mx.inputs[1])
    nt.links.new(white.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out)
    return m


def _ensure(scene, root, lay, lim) -> tuple:
    """Her two sheets of water, made when a film needs them for the first time or she has another deck."""
    from . import ship_moves as S
    x0, x1 = float(lay.areas["main"].x0), float(lay.areas["main"].x1)
    key = f"{VERSION}|{x0:.2f}|{x1:.2f}|{lim.deck:.3f}|{lay.beam:.2f}"
    got = {o[S.HELP]: o for o in S.help_of(scene, root) if o[S.HELP] in ("FILM", "FALLS")}
    if len(got) == 2 and all(o.get("fr_ship_key") == key for o in got.values()):
        return got["FILM"], got["FALLS"]
    for o in got.values():
        drop(o)
    film, edge = _sheet(lay.form, x0, x1, lim.deck, _share(lay, lim))
    falls = _falls(lay.form, edge, lim.deck)
    out = []
    for what, me in (("FILM", film), ("FALLS", falls)):
        me.materials.append(material(what))
        ob = _object(scene, root, what, me.name, me)
        ob["fr_ship_key"] = key
        ob.visible_shadow = False
        ob.hide_select = True
        ob.hide_render = True
        ob.hide_viewport = True
        out.append(ob)
    out[0].location.z = lim.deck
    return tuple(out)


# ------------------------------------------------------------------------------------------------- the numbers a picture

def _prop(ob, name: str, v, tol: float) -> None:
    """Keys of one of its own numbers, thinned to straight lines."""
    from . import animation
    ob[name] = float(v[0])
    f = np.arange(1, len(v) + 1)
    rows = [(int(f[i]), float(v[i]), "LINEAR", "AUTO") for i in thin_keys.thin(f, v, tol)]
    animation._write(animation._channelbag(ob, "OBJECT"), f'["{name}"]', 0, rows)


def _shown(show) -> list:
    return [(1, not bool(show[0]), "CONSTANT", "AUTO")] + [(int(f) + 1, not bool(show[f]), "CONSTANT", "AUTO") for f in np.nonzero(np.diff(show))[0] + 1]


def keys(k, scene, item, root, lay, lim, water, S_, n: int, fps: float, on_it, level: float) -> None:
    """The deck's water and her wet steel at every picture."""
    from mathutils import Matrix

    from . import ship_flood, ship_moves as S
    old = [o for o in S.help_of(scene, root) if o[S.HELP] in ("FILM", "FALLS")]
    active = water is not None and (water.wet.max() >= .02 or water.out.min() < -F.LEAST)
    if active:
        g, fl, _sw = ship_flood.bake(scene, root, lay, lim, water, S_, fps, on_it)
    runs = active and water.high.max() > .02
    if runs:
        film, falls = _ensure(scene, root, lay, lim)
        up = water.high > .012
        for ob, h in ((film, water.high), (falls, np.zeros(n))):         # (the falls too: a thing with visibility keys alone shares its action with others, and has no room for its own number)
            if T.HOME not in ob:
                ob[T.HOME] = _home(ob)
            D = np.tile(np.eye(4), (n, 1, 1))
            if ob is film:
                D[:, 2, 2] = np.maximum(h, 1e-3)                        # (stretched upright: her deck's middle has all of it, the edge next to none)
            k.okeys[ob.name] = [(f, Matrix(M_), i, e) for f, M_, i, e in T._thin(D)]
        mid = -(np.asarray(S_)[:, 2, 2] * lim.deck + np.asarray(S_)[:, 2, 3])
        k.vkeys[film.name] = _shown(up & (mid < .6))                    # (before, the sea itself is over it)
        _prop(film, HIGH, water.high, .002)
        k.vkeys[falls.name] = _shown(water.runs > .004)
        for ob in (film, falls):
            _prop(ob, RUNS, water.runs, .002)
    else:
        for o in old:
            k.vkeys[o.name] = [(1, True, "CONSTANT", "AUTO")]
    if not active:
        for o in S.help_of(scene, root, "FLOOD") + S.help_of(scene, root, "SWELL"):
            drop(o)
        ship_flood.sync(scene)
        return
    deck = np.zeros(n)
    on = (g.inside > 0) & g.main & ~g.solid
    first = np.full(g.inside.shape, F.NEVER)
    partial = False
    for q in fl:
        met = int(q.came[on].max(initial=0))
        if not met:
            continue
        if met > q.end:
            np.minimum(first, q.came, out=first)
            partial = True
            continue
        # The usual full-deck shot keeps its one second transition. If an earlier
        # front stopped short, the first full one can still wet the rest.
        start = max(met - 1 - int(fps), 0)
        deck[met - 1:] = water.shine[met - 1:]
        deck[start:met] = np.linspace(0, 1, met - start)
        break
    wet = water.wet
    if partial:
        _partial(root, g, first)
    elif fl:
        # On a complete immersion the continuous band round the hull follows
        # the waterline amidships, as in the original float-on.
        wet = np.maximum.accumulate(np.maximum(-S_[:, 2, 3], 0.))

    for ob in BB._own(root)[0]:
        if ob.type != "MESH" or not len(ob.data.vertices):
            continue
        ob[SEA] = level
        _prop(ob, WET, wet, .02)
        _prop(ob, SHINE, water.shine, .01)
        _prop(ob, FLAT, deck, .01)


def first_sea(root, sea):
    """A film built before its first sea gets a reference level when the front is attached."""
    if SEA in root:
        return
    # The new sea can still have an identity world matrix until Blender evaluates its parent.
    # Do this once, even with edge foam off. Later syncs must keep the original reference.
    bpy.context.view_layer.update()
    level = float(sea.matrix_world.translation.z)
    root[SEA] = level
    for ob in BB._own(root)[0]:
        if WET in ob:
            ob[SEA] = level
            ob.update_tag()


def _partial(root, g, first):
    """First wet picture at each plate. The shared hull mesh and its paint stay untouched."""
    from . import ship_looks
    body = next((o for o in BB._own(root)[0] if o[BB.PART] == "body"), None)
    if body is None:
        return
    slot = next((s for s in body.material_slots if s.link == "DATA" and s.name == "FR boat laydeck"), None)
    if slot is None:
        return
    image = bpy.data.images.new("Flood, first arrival", width=g.nx + 1, height=g.ny + 1, float_buffer=True, is_data=True)
    pixels = np.ones((first.size, 4), np.float32)
    pixels[:, 0] = first.ravel()
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    mat = bpy.data.materials.new("Flood, deck paint")
    mat["fr_ship_arrivals"] = image
    mat.use_nodes = True
    b = _N(mat.node_tree)
    mat.node_tree.nodes.clear()
    ship_looks.fill(b, "laydeck", b.new("ShaderNodeOutputMaterial").inputs[0], (image, g))
    slot.link, slot.material = "OBJECT", mat


def _restore_paint(ob):
    for slot in ob.material_slots:
        mat = slot.material
        if slot.link == "OBJECT" and mat and "fr_ship_arrivals" in mat:
            image = mat["fr_ship_arrivals"]
            slot.material, slot.link = None, "DATA"
            if not mat.users:
                bpy.data.materials.remove(mat)
            if image and not image.users:
                bpy.data.images.remove(image)


def _home(ob) -> str:
    import json
    return json.dumps([v for row in ob.matrix_basis for v in row] + [ob.rotation_mode])


def dry(scene) -> None:
    """Stop: no water on her deck, her steel dry, the sea as it was."""
    from . import ship_flood, ship_moves as S
    for it in S.items(scene):
        root = S.top_of(scene, it)
        if root is None:
            continue
        if SEA in root:
            del root[SEA]
        for ob in BB._own(root)[0]:
            if ob[BB.PART] == "body":
                _restore_paint(ob)
            for q in (WET, SHINE, SEA, FLAT):
                if q in ob:
                    del ob[q]
                    ob.update_tag()
        for ob in S.help_of(scene, root):
            if ob[S.HELP] in ("FILM", "FALLS"):
                ob.hide_render = ob.hide_viewport = True
    ship_flood.dry(scene)
