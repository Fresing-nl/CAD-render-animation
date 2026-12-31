"""The sea over a big ship's deck and round her hull as she sinks and rises (task 0890f, round 2). Without Blender: ``core/ship_flood.py``.

**One sea.** Nothing is laid over the sea: its own mesh gets one more modifier a ship, "Flood …" (before "Water's edge", which stays last). Over her deck
the sea is where the front has come and nowhere else – elsewhere it is kept under her plates, and inside her hull it is cut out; round her it is moved by
the swell she makes. The sea's own material gets a node ("FR ship flood") that makes thin water clear and puts foam on it.

**The numbers** are worked out once, at Build, and lie in two small meshes of points that are never drawn, "Flood, deck" and "Flood, swell" (tags ``FLOOD``,
``SWELL``); the modifier reads them at the picture's number (Scene Time). No handler, nothing worked out while a film plays; Stop takes the modifier away
(``dry``). ``surroundings.ensure`` may make the sea again: ``sync`` puts the modifier and the node back."""

from __future__ import annotations

import json

import bpy
import numpy as np

from ..core import ship_flood as F, ship_moves as M
from . import live_made

MOD = "Flood"
GROUP, LOOK, NODE = "FR ship flood", "FR ship flood look", "fr_ship_flood"
TAG = "fr_ship_flood"
NUMBERS = "fr_ship_flood_numbers"      # on the deck's carrier: the modifier's numbers
VERSION = 2                            # raise it when a node changes
LOOPS = 14
FINE, ROUND = 1.1, 3.0                 # m: the sea's faces on her deck, round her
EDGE = 1.4                             # m inside her edge over which the sea goes over into the water on her deck
INSIDE = 2.0                           # m inside her hull from which there is no sea
AGAIN = 2.6                            # s a patch of the foam's pattern is carried along before it starts afresh
CLEAR = .55                            # m of water through which a third of the plates' colour is seen
# (Level = the still sea in the sea's own coordinates: always 0, wherever it is moved to)
PACK = 50.0                            # the swell's drift: two numbers in one
NUMS = ("Level", "Deck", "FPS", "X", "Y", "Size", "NX", "NY", "SX", "SY", "SSize", "SNX", "SNY", "SFirst", "SEvery", "SCount", "Begin 1", "Timeline")


def carriers(scene) -> list:
    """[(the deck's carrier, the ship)] of the films that are built."""
    from . import ship_moves as S
    out = []
    for it in S.items(scene):
        root = S.top_of(scene, it)
        for o in (S.help_of(scene, root, "FLOOD") if root is not None else ()):
            if o.get(NUMBERS):
                out.append((o, root))
    return out


# ------------------------------------------------------------------------------------------------- Build

def things(lay, lim) -> list:
    """(x0, x1, y0, y1) of what stands on her low deck."""
    return [b[:4] for b in M.boxes(lay) if b[4] < lim.deck + .6]


def bake(scene, root, lay, lim, water, S, fps: float, on_it=None) -> tuple:
    """The numbers of this film: her deck, the floods, the swell. ``on_it(grid, i)`` = the deck with what stands on it at a picture (an index)."""
    f, a = lay.form, lay.areas["main"]
    side = lambda x: f.side(x, 0.0)                                        # noqa: E731
    g = F.grid(f.edge, side, float(a.x0), float(a.x1), float(f.bow), float(lay.beam), float(lim.deck), things(lay, lim))
    fl = F.floods(g, S, water.high, fps, (lambda i: on_it(g, i)) if on_it is not None else None)
    vol = np.zeros(len(S))
    on = (g.inside > 0) & g.main & ~g.solid
    for q in fl:
        # A sheet across the whole deck can only run off after a complete crossing.
        if (q.came[on] >= F.NEVER).any():
            water.high[q.begin - 1:q.end] = 0.
            water.runs[q.begin - 1:q.end] = 0.
        vol += F.on_deck(g, q, S, water.high, fps)
    corners = [(x, y) for b in things(lay, lim) for x in b[:2] for y in b[2:4]]
    sw = F.swell(g, side, S, corners, vol, fps, float(f.stern), float(f.bow), float(lay.beam))
    _write(scene, root, g, fl, sw, water, fps)
    return g, fl, sw


def _carrier(scene, root, what: str, name: str, P):
    from . import ship_moves as S, ship_water as SW
    ob = next(iter(S.help_of(scene, root, what)), None)
    if ob is None:
        ob = SW._object(scene, root, what, name, bpy.data.meshes.new(name))
        ob.hide_render = ob.hide_viewport = ob.hide_select = True
    me = ob.data
    if len(me.vertices) != len(P):
        me.clear_geometry()
        me.vertices.add(len(P))
    me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
    me.update()
    return ob


def _write(scene, root, g, fl, sw, water, fps) -> None:
    n = g.inside.size
    flat = lambda a: np.asarray(a, float).ravel()                          # noqa: E731
    rows = [np.c_[flat(g.inside), flat(g.keel), flat(F.share(g) * g.main)]]
    # One direct lookup per picture regardless of the number of entries. A zero row means dry.
    timeline = np.c_[water.high, np.zeros((len(water.high), 2))]
    for q in fl:
        timeline[q.begin - 1:q.end, 1:] = len(rows), q.rise
        # A dry point stays at least DRY below its plate through the last frame.
        # A finite bound keeps the interpolated edge smooth beside that point.
        came = np.minimum(q.came, q.end + fps * F.DRY / F.LEAN)
        gy, gx = np.gradient(came)
        d = np.maximum(np.hypot(gx, gy), 1e-6)
        rows += [np.c_[flat(came), flat(q.gone), np.zeros(n)], np.c_[flat(gx / d), flat(gy / d), np.zeros(n)]]
    start = n * len(rows)
    rows.append(timeline)
    deck = _carrier(scene, root, "FLOOD", "Flood, deck", np.concatenate(rows))
    if sw is None:
        P, s = np.zeros((4, 3)), (0.0, 0.0, 1.0, 1, 1, 0, 1, 1)
    else:
        packed = np.round((sw.u + 2) * 20) * PACK * 2 + np.round((sw.v + 2) * 20)
        P = np.stack([sw.eta, sw.foam, packed], -1).reshape(-1, 3)
        s = (sw.x0, sw.y0, sw.dx, sw.nx, sw.ny, sw.first, sw.every, len(sw.eta))
    swell = _carrier(scene, root, "SWELL", "Flood, swell", P)
    nums = [0.0, g.deck, fps, g.x0, g.y0, g.dx, g.nx, g.ny, *s]
    nums += [fl[0].begin if fl else F.NEVER, start]
    deck[NUMBERS] = json.dumps([round(float(v), 5) for v in nums])
    deck["fr_ship_swell"] = swell
    sync(scene)


def dry(scene) -> None:
    """Stop: the sea is as it was."""
    from . import ship_moves as S, ship_water as SW
    for it in S.items(scene):
        root = S.top_of(scene, it)
        if root is not None:
            for o in S.help_of(scene, root, "FLOOD") + S.help_of(scene, root, "SWELL"):
                SW.drop(o)
    sync(scene)


def sync(scene) -> None:
    """The sea's modifiers and the look, as the built film wants them."""
    from . import ship_water, wading, water_edge
    sea = wading.sea_object(scene)
    if sea is None:
        return
    have = carriers(scene)
    names = [f"{MOD} {i + 1}" for i in range(len(have))]
    for m in [m for m in sea.modifiers if m.name.startswith(MOD + " ") and m.name not in names]:
        sea.modifiers.remove(m)
    mats = [m for m in sea.data.materials if m is not None][:1]
    if not have:
        for m in mats:
            detach(m)
        return
    for name, (deck, root) in zip(names, have):
        nums = json.loads(deck[NUMBERS])
        if len(nums) != len(NUMS):
            # A saved three-entry bake has no timeline. Keep its own nodes until Build.
            continue
        ship_water.first_sea(root, sea)
        mod = sea.modifiers.get(name)
        if mod is None:
            mod = sea.modifiers.new(name, "NODES")
        ng = _tree()
        if mod.node_group != ng:
            mod.node_group = ng
        last = next((i for i, m in enumerate(sea.modifiers) if m.name == water_edge.MOD), None)
        if last is not None and sea.modifiers.find(name) > last:
            sea.modifiers.move(sea.modifiers.find(name), last)
        socks = wading._socks(mod)
        for k, v in (("Ship", root), ("Numbers", deck), ("Swell", deck.get("fr_ship_swell"))):
            if socks[k].value != v:
                socks[k].value = v
        for k, v in zip(NUMS, nums):
            wading._set(socks[k], v)
    for m in mats:
        attach(m)


# ------------------------------------------------------------------------------------------------- the sea's mesh

def _tree():
    ng = next((g for g in bpy.data.node_groups if g.library is None and g.get(TAG) == f"sea {VERSION}"), None)
    if ng is not None:
        return ng
    from . import shore as H, surroundings as SU
    ng = live_made.made("node_groups", bpy.data.node_groups.new(GROUP, "GeometryNodeTree"))
    ng[TAG] = f"sea {VERSION}"
    face = ng.interface.new_socket
    face("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for k in ("Ship", "Numbers", "Swell"):
        face(k, in_out="INPUT", socket_type="NodeSocketObject")
    for k in NUMS:
        face(k, in_out="INPUT", socket_type="NodeSocketFloat")
    face("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    b = SU._NB(ng)
    m, v3 = b.math, b.vec
    gin, gout = b.new("NodeGroupInput").outputs, b.new("NodeGroupOutput").inputs
    add, sub, mul, div = (lambda x, y, op=op: m(op, x, y) for op in ("ADD", "SUBTRACT", "MULTIPLY", "DIVIDE"))
    lo_, hi_ = (lambda x, y: m("MINIMUM", x, y)), (lambda x, y: m("MAXIMUM", x, y))

    def on(kind, value, domain):
        n = b.new("GeometryNodeFieldOnDomain", data_type=kind, domain=domain)
        b.put(n.inputs[0], value)
        return n.outputs[0]

    def mix(f, x, y):
        return m("MULTIPLY_ADD", f, sub(y, x), x)

    def info(k, space="ORIGINAL"):
        n = b.new("GeometryNodeObjectInfo", transform_space=space)
        b.put(n.inputs["Object"], gin[k])
        return n.outputs

    ship = info("Ship", "RELATIVE")["Transform"]
    back = b.new("FunctionNodeInvertMatrix")
    b.put(back.inputs[0], ship)

    def through(M_, p):
        n = b.new("FunctionNodeTransformPoint")
        b.put(n.inputs[0], p)
        b.put(n.inputs[1], M_)
        return n.outputs[0]
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    here = through(back.outputs[0], pos)

    # 1. as fine as the front: her deck's faces and those round her are halved, their new points on the old faces
    enter, leave = b.new("GeometryNodeRepeatInput"), b.new("GeometryNodeRepeatOutput")
    enter.pair_with_output(leave)
    if "done" not in [it.name for it in leave.repeat_items]:
        leave.repeat_items.new("GEOMETRY", "done")
    enter.inputs["Iterations"].default_value = LOOPS
    b.put(enter.inputs["Geometry"], gin["Geometry"])
    ends = b.new("GeometryNodeFieldMinAndMax", data_type="FLOAT_VECTOR", domain="CORNER")
    b.put(ends.inputs["Value"], here)
    b.put(ends.inputs["Group ID"], b.new("GeometryNodeFaceOfCorner").outputs["Face Index"])
    lo, hi = b.sep(ends.outputs["Min"]), b.sep(ends.outputs["Max"])
    cell = None
    for p, size in (("", FINE), ("S", ROUND)):
        over = m("GREATER_THAN", gin["SCount"] if p else gin["FPS"], .5)
        for axis, a0, cells in (("X", gin[p + "X"], gin[p + "NX"]), ("Y", gin[p + "Y"], gin[p + "NY"])):
            over = mul(over, m("LESS_THAN", lo[axis], m("MULTIPLY_ADD", cells, gin[p + "Size"], a0)))
            over = mul(over, m("GREATER_THAN", hi[axis], a0))
        want = mix(over, 1e6, size)
        cell = want if cell is None else lo_(cell, want)
    of = on("FLOAT", cell, "FACE")
    pick = m("GREATER_THAN", b.new("GeometryNodeInputMeshFaceArea").outputs[0], mul(mul(of, of), 2.2))
    split = b.new("GeometryNodeSeparateGeometry", domain="FACE")
    b.put(split.inputs["Geometry"], enter.outputs["Geometry"])
    b.put(split.inputs["Selection"], pick)
    b.put(leave.inputs["Geometry"], H._halve(b, split.outputs["Selection"], 1))
    b.put(leave.inputs["done"], H._join(b, enter.outputs["done"], split.outputs["Inverted"]))
    weld = b.new("GeometryNodeMergeByDistance")
    b.put(weld.inputs["Geometry"], H._join(b, leave.outputs["done"], leave.outputs["Geometry"]))
    lone = m("COMPARE", b.new("GeometryNodeInputMeshEdgeNeighbors").outputs[0], 1.0, .1)
    b.put(weld.inputs["Selection"], m("GREATER_THAN", on("FLOAT", lone, "POINT"), .01))
    weld.inputs["Distance"].default_value = .002
    geo = weld.outputs[0]

    # 2. her numbers there
    q = b.sep(here)

    def points(k):
        got = info(k)["Geometry"]

        def at(index):
            s = b.new("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR", domain="POINT", clamp=True)
            b.put(s.inputs["Geometry"], got)
            b.put(s.inputs["Value"], pos)
            to = b.new("FunctionNodeFloatToInt", rounding_mode="ROUND")
            b.put(to.inputs[0], index)
            b.put(s.inputs["Index"], to.outputs[0])
            return s.outputs[0]
        return at

    def spot(p):
        """(1 in the window, first index, u, v, points a row) of a grid."""
        x, y = (div(sub(q[a], gin[p + a]), hi_(gin[p + "Size"], 1e-6)) for a in ("X", "Y"))
        nx, ny = gin[p + "NX"], gin[p + "NY"]
        within = mul(mul(m("GREATER_THAN", x, 0.0), m("LESS_THAN", x, nx)), mul(m("GREATER_THAN", y, 0.0), m("LESS_THAN", y, ny)))
        x, y = (lo_(hi_(v, 0.0), sub(n, .0001)) for v, n in ((x, nx), (y, ny)))
        i, j, wide = m("FLOOR", x), m("FLOOR", y), add(nx, 1.0)
        return within, m("MULTIPLY_ADD", j, wide, i), sub(x, i), sub(y, j), wide, mul(wide, add(ny, 1.0))

    def four(at, first, u, v, wide, change=lambda s: s):
        total = None
        for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)):
            k = add(first, float(di)) if di else first
            k = add(k, wide) if dj else k
            part = v3("SCALE", change(at(k)), scale=mul(u if di else sub(1.0, u), v if dj else sub(1.0, v)))
            total = part if total is None else v3("ADD", total, part)
        return total
    frame = b.new("GeometryNodeInputSceneTime").outputs["Frame"]
    deck, swell = points("Numbers"), points("Swell")
    win, first, u, v, wide, many = spot("")
    now = b.sep(deck(add(gin["Timeline"], hi_(sub(frame, 1.0), 0.0))))
    high, row = now["X"], now["Y"]
    base = four(deck, first, u, v, wide)
    front = four(deck, m("MULTIPLY_ADD", many, row, first), u, v, wide)
    way = four(deck, m("MULTIPLY_ADD", many, add(row, 1.0), first), u, v, wide)
    swin, sfirst, su, sv, swide, smany = spot("S")
    when = lo_(hi_(div(sub(frame, gin["SFirst"]), hi_(gin["SEvery"], 1.0)), 0.0), hi_(sub(gin["SCount"], 1.0001), 0.0))
    k0 = m("FLOOR", when)
    kt = sub(when, k0)
    busy = mul(swin, mul(m("GREATER_THAN", gin["SCount"], .5), m("GREATER_THAN", frame, sub(gin["SFirst"], .5))))

    def swells(change):
        a = four(swell, m("MULTIPLY_ADD", k0, smany, sfirst), su, sv, swide, change)
        c = four(swell, m("MULTIPLY_ADD", lo_(add(k0, 1.0), hi_(sub(gin["SCount"], 1.0), 0.0)), smany, sfirst), su, sv, swide, change)
        return b.sep(v3("SCALE", v3("ADD", v3("SCALE", a, scale=sub(1.0, kt)), v3("SCALE", c, scale=kt)), scale=busy))

    def drift(s):
        z = b.sep(s)["Z"]
        a = m("FLOOR", div(add(z, .5), PACK * 2))
        return b.comb(sub(div(a, 20.0), 2.0), sub(div(sub(z, mul(a, PACK * 2)), 20.0), 2.0), 0.0)
    sea_, run = swells(lambda s: s), swells(drift)
    geo, (base, front, way, sea_, run, was, mine) = H._capture(b, geo, [base, front, way, b.comb(sea_["X"], sea_["Y"], 0.0), b.comb(run["X"], run["Y"], 0.0), pos, here])
    base, front, way, sea_, run, w, q = (b.sep(s) for s in (base, front, way, sea_, run, was, mine))

    # 3. where the sea stands: ``core/ship_flood.depth``
    inside, keel, much = mul(win, base["X"]), mul(win, base["Y"]), base["Z"]
    main = mul(win, m("GREATER_THAN", much, .03))
    z = add(w["Z"], sea_["X"])
    plate = b.sep(through(ship, b.comb(q["X"], q["Y"], gin["Deck"])))["Z"]
    H_ = sub(gin["Level"], plate)
    wave = sub(z, gin["Level"])
    live = m("GREATER_THAN", row, .5)
    age = div(sub(frame, front["X"]), gin["FPS"])
    came = mul(mul(live, main), m("GREATER_THAN", age, 0.0))
    full = sub(1.0, m("EXPONENT", mul(hi_(age, 0.0), -1.0 / F.FILL)))
    sinks = add(mul(hi_(H_, 0.0), full), mul(mul(F.THIN, b.ramp(age, 0.0, .3)), b.ramp(H_, 0.0, .05)))
    sinks = mix(m("GREATER_THAN", H_, 0.0), H_, sinks)                       # (a sea that lies lower than her film took it: nothing comes over)
    rises = add(mul(H_, full), mul(high, much))
    rise = m("GREATER_THAN", frame, sub(now["Z"], .5))
    d = add(mix(rise, sinks, rises), mul(mul(wave, full), b.ramp(H_, 0.0, F.CALM)))
    before = lo_(add(H_, wave), hi_(mul(age, F.LEAN), -F.DRY))
    none = lo_(add(H_, wave), -F.DRY)
    d = mix(came, mix(mul(live, main), none, before), d)
    k = b.ramp(inside, 0.0, EDGE, smooth=True)
    z2 = mix(k, z, add(plate, d))
    # 4. no sea inside her: where no front is near, away from her plates, as long as she lies in the water as she floats
    afloat = m("GREATER_THAN", sub(gin["Level"], b.sep(through(ship, b.comb(q["X"], q["Y"], 0.0)))["Z"]), -.3)
    away = mul(mul(m("GREATER_THAN", lo_(inside, keel), INSIDE), afloat), m("LESS_THAN", d, -F.DRY + .02))
    window = m("GREATER_THAN", add(win, busy), .5)
    total = b.new("GeometryNodeEdgesOfVertex").outputs["Total"]
    odd = mul(m("COMPARE", total, 3.0, .1), m("COMPARE", on("FLOAT", lone, "POINT"), 2 / 3, .05))
    geo = H._store(b, geo, "fr_odd", "FLOAT", mul(odd, window))

    # 5. foam, and where it drifts
    speed = m("SQRT", mul(F.G, hi_(H_, 0.0)))
    inward = mul(mul(speed, .55), m("EXPONENT", mul(hi_(age, 0.0), -.35)))
    off = mul(-1.3, b.ramp(high, .01, .2))
    deckrun = mul(mul(mix(rise, inward, off), came), k)
    vx, vy = (add(mul(run[a], sub(1.0, mul(k, came))), mul(way[a], deckrun)) for a in ("X", "Y"))
    line = add(mul(.55, m("EXPONENT", mul(hi_(age, 0.0), -1 / .35))), mul(.16, m("EXPONENT", mul(hi_(age, 0.0), -.35))))
    runs = mul(.12, b.ramp(high, .02, .25))
    white = add(sea_["Y"], mul(mul(mix(rise, line, runs), came), b.ramp(inside, 0.0, .6)))
    vel = v3("SUBTRACT", through(ship, b.comb(add(q["X"], vx), add(q["Y"], vy), q["Z"])), through(ship, mine))
    p1 = m("FRACT", div(frame, mul(gin["FPS"], AGAIN)))
    p2 = m("FRACT", add(p1, .5))
    names = {}
    for name, p in (("fr_fl1", p1), ("fr_fl2", p2)):
        names[name] = v3("SCALE", vel, scale=mul(sub(p, .5), AGAIN))
    names["fr_flm"] = b.comb(sub(1.0, m("ABSOLUTE", sub(mul(p1, 2.0), 1.0))), 0.0, 0.0)
    names["fr_fl"] = b.comb(lo_(white, 1.0), mul(came, k), d)
    geo = H._place(b, geo, b.comb(w["X"], w["Y"], z2), window)
    geo = H._stitch(b, geo)
    for name, value in names.items():
        st = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT")
        for s, x in (("Geometry", geo), ("Selection", window), ("Name", name), ("Value", value)):
            b.put(st.inputs[s], x)
        geo = st.outputs[0]
    gone = b.new("GeometryNodeDeleteGeometry", domain="POINT")
    b.put(gone.inputs["Geometry"], geo)
    b.put(gone.inputs["Selection"], away)
    smooth = b.new("GeometryNodeSetShadeSmooth")
    b.put(smooth.inputs[0], gone.outputs[0])
    b.put(gout[0], smooth.outputs[0])
    return ng


# ------------------------------------------------------------------------------------------------- the sea's look

def thin(b, normal=None):
    """Water a hand deep: the plates are seen through it."""
    see, g, fr, mx = b.new("ShaderNodeBsdfTransparent"), b.new("ShaderNodeBsdfAnisotropic"), b.new("ShaderNodeFresnel"), b.new("ShaderNodeMixShader")
    see.inputs["Color"].default_value = (.60, .74, .72, 1)
    g.inputs["Roughness"].default_value = .05
    fr.inputs["IOR"].default_value = 1.33
    for n in (g, fr) if normal is not None else ():
        b.nt.links.new(normal, n.inputs["Normal"])
    b.nt.links.new(fr.outputs[0], mx.inputs[0])
    b.nt.links.new(see.outputs[0], mx.inputs[1])
    b.nt.links.new(g.outputs[0], mx.inputs[2])
    return mx.outputs[0]


def _look():
    ng = next((g for g in bpy.data.node_groups if g.library is None and g.get(TAG) == f"look {VERSION}"), None)
    if ng is not None:
        return ng
    from . import moving_water_look as L, surroundings as SU
    ng = live_made.made("node_groups", bpy.data.node_groups.new(LOOK, "ShaderNodeTree"))
    ng[TAG] = f"look {VERSION}"
    ng.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    ng.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    b = SU._NB(ng)
    gin, gout = b.new("NodeGroupInput").outputs, b.new("NodeGroupOutput").inputs
    n = b.sep(L._two(b, "fr_fl"))
    noise = b.new("ShaderNodeTexNoise")
    b.put(noise.inputs["Vector"], b.vec("SUBTRACT", b.new("ShaderNodeNewGeometry").outputs["Position"], L._two(b, "fr_fl1")))
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = .9, 3.0
    patch = b.new("ShaderNodeTexNoise")                                  # foam lies in patches, never in one even band
    b.put(patch.inputs["Vector"], b.vec("SUBTRACT", b.new("ShaderNodeNewGeometry").outputs["Position"], L._two(b, "fr_fl1")))
    patch.inputs["Scale"].default_value, patch.inputs["Detail"].default_value = .22, 4.0
    white = b.math("MULTIPLY", n["X"], b.ramp(patch.outputs["Fac"], .38, .62, .15, 1.25, smooth=True))
    bump = b.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value, bump.inputs["Strength"].default_value = .10, .5
    b.put(bump.inputs["Height"], noise.outputs["Fac"])
    clear = b.math("MULTIPLY", n["Y"], b.math("EXPONENT", b.math("MULTIPLY", b.math("MAXIMUM", n["Z"], 0.0), -1 / CLEAR)))
    mx = b.new("ShaderNodeMixShader")
    b.put(mx.inputs[0], clear)
    b.put(mx.inputs[1], gin[0])
    b.put(mx.inputs[2], thin(b, bump.outputs["Normal"]))
    b.put(gout[0], L._foam(b, white, mx.outputs[0], names=("fr_flm", "fr_fl1", "fr_fl2")))
    return ng


def attach(mat) -> None:
    from . import wading_look
    wading_look.attach(mat, NODE, _look)


def detach(mat) -> None:
    from . import wading_look
    wading_look.detach(mat, NODE)
