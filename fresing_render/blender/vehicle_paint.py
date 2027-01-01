"""The paint, dirt and letters of a vehicle as shader nodes (tasks 0836b, 0883k). Everything is worked out from where a point is on the whole vehicle
(``vehicles._rest``) and from the few numbers the vehicle carries (``core/vehicles/paint.numbers``: the properties ``fr_v_…``), so vehicles of every
scheme share the materials and their meshes, also far away and also as points of a crowd. ``paint.colour_at`` is the same formula in Python: change both.
"""
from __future__ import annotations

import bpy

from ..core.vehicles import lettering, paint

VERSION = 7                         # of these node groups: raise it (and ``vehicles.VERSION``) when they change
LETTERS = "FR vehicle letters"


def _group(name, ins, outs):
    """(the group to fill – or None when it is there already –, the group)."""
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get("fr_v") == VERSION:
        return None, ng
    from .lamps import _N
    if ng is None:
        ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    have = {(i.name, i.in_out) for i in ng.interface.items_tree}
    for way, names in (("INPUT", ins), ("OUTPUT", outs)):
        for n in names:
            if (n, way) not in have:
                ng.interface.new_socket(n, in_out=way, socket_type="NodeSocketColor" if n in ("Color", "Tone") else "NodeSocketFloat")
    ng.nodes.clear()
    ng["fr_v"] = VERSION
    return _N(ng), ng


class _Calc:
    """Short words for the sums below."""

    def __init__(self, b):
        self.b = b

    def add(self, x, y): return self.b.m("ADD", x, y)
    def sub(self, x, y): return self.b.m("SUBTRACT", x, y)
    def mul(self, x, *more):
        for y in more:
            x = self.b.m("MULTIPLY", x, y)
        return x
    def div(self, x, y): return self.b.m("DIVIDE", x, y)
    def lt(self, x, y): return self.b.m("LESS_THAN", x, y)
    def gt(self, x, y): return self.b.m("GREATER_THAN", x, y)
    def abs(self, x): return self.b.m("ABSOLUTE", x)
    def floor(self, x): return self.b.m("FLOOR", x)
    def fract(self, x): return self.b.m("FRACT", x)
    def no(self, x): return self.b.m("SUBTRACT", 1.0, x)
    def either(self, x, y): return self.b.m("MAXIMUM", x, y)
    def between(self, x, a, c): return self.mul(self.no(self.lt(x, a)), self.lt(x, c))
    def pick(self, f, x, y): return self.add(self.mul(self.no(f), x), self.mul(f, y))


def _face(b):
    """Which way a face looks, in the vehicle's own directions."""
    from .vehicles import _own
    t = b.new("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT")
    b.put(t.inputs[0], b.new("ShaderNodeNewGeometry").outputs["True Normal"])
    return b.split(b.v("MULTIPLY", t.outputs[0], b.v("ADD", (1.0, 1.0, 1.0), _own(b, "sg"))))


def letters_picture():
    img = bpy.data.images.get(LETTERS)
    if img is None or img.get("fr_v") != VERSION:
        img = bpy.data.images.load(lettering.PICTURE, check_existing=False) if img is None else img
        img.name, img.filepath = LETTERS, lettering.PICTURE
        img.colorspace_settings.name = "Non-Color"
        img["fr_v"] = VERSION
        img.reload()
        img.pack()
    return img


def _tell(b, name):
    """(1 when this colour was set, the colour): ``paint.said``."""
    from .vehicles import _own
    c = _own(b, name)
    return b.m("GREATER_THAN", b.split(c)[0], .5), b.v("SUBTRACT", c, (1.0, 1.0, 1.0))


def _letters(b, col, metal, x, y, z, nx, ny, zone):
    """The names and numbers over the paint -> colour, metal."""
    from .vehicles import _mix, _own
    k = _Calc(b)
    sy = b.m("SIGN", y)
    side = k.mul(k.gt(k.mul(ny, sy), .55), k.either(k.lt(zone, 2.5), k.between(zone, 3.5, 5.5)))
    row, _shade, at = b.split(_own(b, "l5"))
    rear = k.mul(k.lt(nx, -.55), k.lt(x, k.sub(at, 99.7)), k.lt(zone, 2.5))
    L = lettering
    U, V, on, cab = 0.0, 0.0, 0.0, 0.0
    number, lean, _ = b.split(_own(b, "n2"))
    number = k.sub(number, 1.0)
    two = k.gt(number, 9.5)
    count = k.add(1.0, two)
    top = k.mul(k.sub(row, 1.0), float(L.NAME + L.LINE))                      # pixels from the picture's upper edge
    for name, where, kind in (("l0", side, "name"), ("l1", side, "line"), ("l2", side, "name"), ("l3", rear, "name"), ("l4", rear, "line"), ("n0", side, "digit"), ("n1", rear, "digit")):
        a0, z0, high = b.split(_own(b, name))
        s = b.m("DIVIDE", 1.0, k.either(high, .001))
        up = k.sub(z, k.mul(lean, k.sub(a0, x))) if name in ("l0", "l1") else z                  # (along a drum that leans)
        t = k.add(k.mul(k.sub(up, z0), s), .5)
        across = k.mul(k.sub(a0, x), sy) if where is side else k.sub(a0, y)
        if kind == "digit":
            q = k.add(k.div(k.mul(across, s), L.DIGIT / L.NAME), k.mul(count, .5))              # in digits from the left
            u = k.div(q, count)
            i = k.floor(q)
            tens = k.floor(k.div(number, 10.0))
            digit = k.pick(k.mul(two, k.lt(i, .5)), k.sub(number, k.mul(tens, 10.0)), tens)
            px = k.div(k.mul(k.add(digit, k.fract(q)), float(L.DIGIT)), float(L.WIDE))
            down = k.sub(float(L.HIGH), k.mul(t, float(L.NAME)))
        else:
            h = L.NAME if kind == "name" else L.LINE
            u = px = k.add(k.mul(across, s, h / L.WIDE), .5)
            down = k.sub(k.add(top, float(L.NAME if kind == "name" else L.NAME + L.LINE)), k.mul(t, float(h)))
        f = k.mul(where, k.gt(high, .001), k.between(u, 0.0, 1.0), k.between(t, .01, .99))
        U, V, on = k.pick(f, U, px), k.pick(f, V, k.no(k.div(down, float(L.HIGH)))), k.either(on, f)
        if name in ("l2", "n0"):
            cab = k.either(cab, f)
    at = b.new("ShaderNodeCombineXYZ")
    b.put(at.inputs[0], U)
    b.put(at.inputs[1], V)
    tex = b.new("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND")
    tex.image = letters_picture()
    b.put(tex.inputs[0], at.outputs[0])
    sep = b.new("ShaderNodeSeparateColor")
    b.put(sep.inputs[0], tex.outputs[0])
    ink, second = k.mul(on, b.step(sep.outputs[0], .40, .60)), k.mul(on, b.step(sep.outputs[1], .40, .60))
    col = _mix(b, second, col, _tell(b, "i3")[1])
    col = _mix(b, ink, col, _mix(b, rear, _mix(b, cab, _tell(b, "i1")[1], _tell(b, "i2")[1]), _tell(b, "i4")[1]))
    return col, k.mul(metal, k.no(k.either(ink, second)))


def paint_group():
    """"FR vehicle paint": Zone (0 cab, 1 body, 2 its rear, 3 crane), Cloth -> Color, Metallic, Rough, Coat."""
    b, ng = _group("FR vehicle paint", ("Zone", "Cloth"), ("Color", "Metallic", "Rough", "Coat"))
    if b is None:
        return ng
    from .vehicles import _mix, _own, _rest
    k = _Calc(b)
    zone, cloth = b.new("NodeGroupInput").outputs[:2]
    x, y, z = b.split(_rest(b))
    nx, ny, _nz = _face(b)
    line, half, hatch = b.split(_own(b, "p"))
    s0, slope, wide = b.split(_own(b, "q"))
    _r, shiny, fine = b.split(_own(b, "r"))
    waist, cab_as, body_as = b.split(_own(b, "g"))
    front, per, pearl = b.split(_own(b, "x"))
    body = k.gt(zone, .4)
    f0, f1, wider = b.split(_own(b, "f"))
    flat = k.lt(k.abs(y), k.add(k.add(1.29, wider), k.mul(body, .11)))                      # (not over the mirrors)
    first, second = _own(b, "c"), _own(b, "d")
    col = _mix(b, body, _own(b, "a"), _own(b, "b"))
    given, own = _tell(b, "ct")
    col = _mix(b, k.mul(cloth, given), col, own)
    t = k.mul(k.sub(front, x), per)                                           # 0 at the front, 1 at the rear of the whole train
    f = b.m("DIVIDE", k.sub(t, f0), k.either(k.sub(f1, f0), .001), clamp=True)
    col = _mix(b, k.mul(k.gt(f1, 0.0), f, f, k.sub(3.0, k.mul(f, 2.0))), col, first)
    given, own = _tell(b, "cl")
    low = k.mul(k.no(body), given, k.lt(z, waist))
    col = _mix(b, low, col, own)
    col = _mix(b, k.mul(k.lt(z, line), k.no(low)), col, first)
    col = _mix(b, k.mul(k.lt(k.abs(k.sub(z, line)), half), k.gt(half, 0.0)), col, second)
    wide = k.mul(wide, flat)                                                  # two slanting stripes, a wide one and a narrow one above
    up, on = k.sub(z, k.add(s0, k.mul(x, slope))), k.gt(wide, 0.0)
    col = _mix(b, k.mul(on, k.lt(k.abs(up), k.mul(wide, .5))), col, first)
    col = _mix(b, k.mul(on, k.lt(k.abs(k.sub(up, k.mul(wide, .85))), k.mul(wide, .15))), col, second)
    c0, c1, c2 = b.split(_own(b, "s"))                                        # a curve from the front to the rear: a band along it, or all below it
    w0, w1, fill = b.split(_own(b, "w"))
    up, band = k.sub(z, k.add(c0, k.mul(t, k.add(c1, k.mul(t, c2))))), k.add(w0, k.mul(w1, t))
    on, fill = k.mul(k.gt(w0, 0.0), flat), k.gt(fill, .5)
    col = _mix(b, k.mul(on, k.pick(fill, k.mul(k.gt(up, 0.0), k.lt(up, band)), k.lt(up, 0.0))), col, first)
    a, c = k.mul(band, k.pick(fill, 1.15, .35)), k.mul(band, k.pick(fill, 1.42, 1.0))
    col = _mix(b, k.mul(on, k.gt(up, a), k.lt(up, c)), col, second)
    n0, step, many = b.split(_own(b, "n"))                                    # fine lines
    i = k.floor(k.add(k.div(k.sub(z, n0), k.either(step, .001)), .5))
    on = k.mul(k.gt(many, 0.0), flat, k.gt(i, -.5), k.lt(i, k.sub(many, .5)))
    col = _mix(b, k.mul(on, k.lt(k.abs(k.sub(k.sub(z, n0), k.mul(i, step))), fine)), col, second)
    k0, size, rows = b.split(_own(b, "k"))                                    # squares
    size = k.either(size, .001)
    on = k.mul(k.gt(rows, 0.0), flat, k.between(z, k0, k.add(k0, k.mul(size, rows))))
    odd = k.mul(k.fract(k.mul(k.add(k.floor(k.div(k.sub(z, k0), size)), k.floor(k.div(x, size))), .5)), 2.0)
    col = _mix(b, on, col, _mix(b, k.gt(odd, .5), first, second))

    def hazard(which, along):
        """Two colours in slanting bands: ``paint.HAZARD``."""
        red, dark = k.gt(which, 1.5), k.gt(which, 2.5)
        blue = k.gt(which, 3.5)
        light = _mix(b, k.mul(red, k.no(blue)), paint.HAZARD[1][0], paint.HAZARD[2][0])
        return _mix(b, k.lt(k.fract(along), .5), light, _mix(b, blue, _mix(b, dark, paint.HAZARD[1][1], paint.HAZARD[3][1]), paint.HAZARD[4][1]))
    h0, high, which = b.split(_own(b, "h"))                                   # a strip along the sides, and on the bumper
    side = k.gt(k.abs(ny), .7)
    ahead = k.mul(k.gt(nx, .7), k.gt(which, 9.5), k.no(body), k.between(z, .48, .92))
    on = k.either(ahead, k.mul(side, k.between(z, h0, k.add(h0, high))))
    along = k.div(k.pick(side, k.add(z, k.abs(y)), k.sub(z, x)), .28)
    col = _mix(b, on, col, hazard(k.sub(which, k.mul(k.gt(which, 9.5), 10.0)), along))
    # the hatched rear: 45 degrees, down towards the outside
    rear = k.mul(k.gt(hatch, .5), k.gt(zone, 1.5), k.lt(z, 1.95))
    col = _mix(b, rear, col, hazard(hatch, k.div(k.add(k.abs(y), z), .40)))
    crane = k.between(zone, 2.5, 3.5)
    for on, name, plain in ((crane, "cr", "a"), (k.between(zone, 3.5, 4.5), "cv", "b"), (k.between(zone, 4.5, 5.5), "cs", "a"), (k.gt(zone, 5.5), "ck", "b")):
        given, own = _tell(b, name)
        col = _mix(b, on, col, _mix(b, given, _own(b, plain), own))
    # the finish
    behind = k.mul(body, k.no(crane))
    grade = k.pick(behind, cab_as, body_as)
    is_ = lambda n: b.m("COMPARE", grade, float(n), .1)                       # noqa: E731
    metal = b.m("ADD", k.mul(shiny, k.no(body)), k.add(k.mul(is_(4), .55), k.mul(is_(3), .95)), clamp=True)
    face = b.new("ShaderNodeLayerWeight")
    face.inputs["Blend"].default_value = .45
    col = _mix(b, k.mul(pearl, k.no(body), face.outputs["Facing"]), col, _mix(b, .75, col, (.30, .17, .52)))
    metal = k.either(metal, k.mul(pearl, k.no(body), .30))
    col, metal = _letters(b, col, metal, x, y, z, nx, ny, zone)
    dull = k.add(is_(1), k.add(is_(2), is_(3)))
    out = b.new("NodeGroupOutput")
    b.put(out.inputs["Color"], col)
    b.put(out.inputs["Metallic"], metal)
    b.put(out.inputs["Rough"], k.add(.38, k.add(k.mul(is_(1), .18), k.add(k.mul(is_(2), .36), k.mul(is_(3), -.02)))))
    b.put(out.inputs["Coat"], k.no(dull))
    return ng


def dirt_group():
    """"FR vehicle dirt": Frame (1 = under the vehicle), Zone -> Dirt 0 … 1 by the vehicle's own amount – thick low down, fans behind the wheels, dust on the
    back; broken up by noise –, Tone = its colour (dust, mud, salt), Age = how faded the paint is here, Rust."""
    b, ng = _group("FR vehicle dirt", ("Frame", "Zone"), ("Dirt", "Tone", "Age", "Rust"))
    if b is None:
        return ng
    from .vehicles import _fans, _mix, _own, _rest
    k = _Calc(b)
    frame, zone = b.new("NodeGroupInput").outputs[:2]
    rest = _rest(b)

    def noise(scale, detail, rough, vec=rest):
        nd = b.new("ShaderNodeTexNoise")
        for n, v in (("Vector", vec), ("Scale", scale), ("Detail", detail), ("Roughness", rough)):
            b.put(nd.inputs[n], v)
        return nd.outputs[0]
    z = b.split(rest)[2]
    low = b.m("POWER", b.m("SUBTRACT", 1.0, k.div(z, 1.35), clamp=True), 2.2)
    streak = noise(2.2, 6.0, .7, b.v("MULTIPLY", rest, (2.0, 14.0, 1.1)))
    coarse, dots = noise(2.6, 5.0, .62), noise(85.0, 3.0, .7)
    fan = b.m("ADD", b.attr("GEOMETRY", "spray"), _fans(b, rest), clamp=True)
    m = k.add(k.mul(low, 1.25), k.mul(fan, .8))
    m = k.mul(m, k.add(.25, k.mul(k.add(coarse, streak), .8)))
    m = k.mul(k.add(m, .06), k.add(.55, k.mul(dots, .9)))
    much = b.split(_own(b, "r"))[0]
    dirt = k.mul(m, much, 1.9)
    mud, salt, age = b.split(_own(b, "e1"))
    e = b.split(_own(b, "e2"))                                                # how much of it the cab, the body and the frame get: 1 + share, 0 = all
    share = k.pick(frame, k.pick(k.gt(zone, .4), e[0], e[1]), e[2])
    share = k.pick(k.gt(share, .5), 1.0, k.sub(share, 1.0))
    # mud: thrown up in splashes that end about as high as the wheels
    splash = b.step(k.add(k.add(coarse, k.mul(dots, .16)), k.add(k.mul(low, .42), k.mul(fan, .22))), .62, .72)
    mud = k.mul(mud, splash, b.m("SUBTRACT", 1.0, b.step(z, .7, 1.9), clamp=True))
    # salt: a grey film with runs, up to the windows
    film = k.mul(salt, k.add(.18, k.mul(b.m("SUBTRACT", 1.15, k.mul(z, .30), clamp=True), k.add(.15, k.mul(streak, .8)))))
    dirt = k.mul(b.m("ADD", k.either(dirt, mud), film, clamp=True), share)
    tone = _mix(b, salt, (.20, .165, .125), (.44, .44, .425))
    out = b.new("NodeGroupOutput")
    b.put(out.inputs["Dirt"], b.m("MULTIPLY", dirt, 1.0, clamp=True))
    b.put(out.inputs["Tone"], _mix(b, mud, tone, (.105, .070, .042)))
    b.put(out.inputs["Age"], k.mul(age, share, k.add(.35, k.mul(coarse, .9))))
    # a body rusts from its lower edge upwards; high on a panel hardly at all
    foot = k.mul(k.gt(zone, .4), b.m("SUBTRACT", 1.0, frame, clamp=True), k.sub(k.mul(b.m("SUBTRACT", 1.0, b.step(z, 1.15, 1.9), clamp=True), .20), .095))
    spots = b.step(k.add(k.mul(noise(7.0, 8.0, .68), .75), k.add(k.mul(noise(1.3, 2.0, .5), .25), k.add(k.add(k.mul(low, .22), k.mul(frame, .12)), foot))), .595, .65)
    b.put(out.inputs["Rust"], k.mul(age, share, spots))
    return ng
