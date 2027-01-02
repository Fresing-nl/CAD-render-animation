"""1047a. Evaluate the travelling gust once per foot. Only close plants need vertices."""
import math

import bpy
import numpy as np

from ..core import plant_motion as motion
from . import maker_scatter as MS, mountain_pieces, weather_fx


def flexibility(p):
    return motion.profile(p["plant"], p["role"]).flex


def prepare(mesh, rows, walls, radii):
    """Metres. Group the tree line into porous screens, not one shadow per twig."""
    def put(name, data, kind="FLOAT"):
        a = mesh.attributes.new(name, kind, "POINT")
        a.data.foreach_set("value" if kind == "FLOAT" else "vector", np.asarray(data, np.float32).ravel())

    profiles = [motion.profile(p["plant"], p["role"]) for p in rows]
    roots = np.array([p["place"] for p in rows])
    h = np.array([p["size"][2] for p in rows])
    cells = {}
    for (x, y, z), height in zip(roots, h):
        if height > 4:
            cells.setdefault((x//9*9, y//9*9), []).append((z, z+height))
    woods = [((x, y, min(v)[0]), (x+9, y+9, max(a[1] for a in v)))
             for (x, y), v in cells.items() if len(v) >= 2]
    screen, room = motion.shelter(roots, h, walls, woods)
    put("fr_wind_screen", screen, "FLOAT_VECTOR")
    put("fr_height", h)
    put("fr_sway_room", np.clip((room-radii)/np.maximum(2*h, .01), 0, 1))
    put("fr_flex", [p.flex for p in profiles])
    put("fr_beat", [p.hz for p in profiles])
    put("fr_crown", [p.crown for p in profiles])
    put("fr_soft", [p.soft for p in profiles])
    put("fr_strip", np.zeros_like(roots), "FLOAT_VECTOR")


def group():
    name = "FR seasonal plant bend"
    ng = bpy.data.node_groups.get(name)
    if ng is not None:
        return ng
    ng = mountain_pieces._stone_group().copy()
    ng.name = name
    for axis in "XY":
        MS._sock(ng, "Wind "+axis, "INPUT", "NodeSocketFloat", 0.)
    MS._sock(ng, "Movement", "INPUT", "NodeSocketFloat", 1.)
    MS._sock(ng, "Contacts", "INPUT", "NodeSocketObject")
    MS._sock(ng, "Interval", "INPUT", "NodeSocketFloat", 1.)
    t = MS._Tree(ng)
    gi = next(n for n in ng.nodes if n.type == "GROUP_INPUT").outputs
    go = next(n for n in ng.nodes if n.type == "GROUP_OUTPUT")
    inst = next(n for n in ng.nodes if n.bl_idname == "GeometryNodeInstanceOnPoints")
    rot = inst.inputs["Rotation"].links[0].from_socket
    pos = t.out(t.n("GeometryNodeInputPosition"))
    secs = t.out(t.n("GeometryNodeInputSceneTime"), "Seconds")

    def add(a, b):
        return t.math("ADD", a, b)

    def mul(a, b, *rest):
        result = t.math("MULTIPLY", a, b)
        return mul(result, *rest) if rest else result

    def sub(a, b):
        return t.math("SUBTRACT", a, b)

    def sat(a):
        return t.out(t.n("ShaderNodeClamp", {0: a}))

    def vec(x, y, z=0.):
        return t.out(t.n("ShaderNodeCombineXYZ", {0: x, 1: y, 2: z}))

    def split(v):
        return t.n("ShaderNodeSeparateXYZ", {0: v}).outputs[:3]

    def vector(op, a, b=None):
        ins = {0: a}
        if b is not None:
            ins[1] = b
        return t.out(t.n("ShaderNodeVectorMath", ins, operation=op),
                     "Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector")

    def attr(name):
        return t.attr("fr_"+name, "FLOAT")

    def store(points, key, value):
        return t.out(t.n("GeometryNodeStoreNamedAttribute", {"Geometry": points, "Name": key, "Value": value},
                         data_type="FLOAT_VECTOR", domain="POINT"))

    def sine(angle):
        return t.math("SINE", angle)

    # Sample a pair of rows in each affected foot's strip. Materialise the
    # result on the feet before instancing so vertices share the lookup.
    table = t.out(t.n("GeometryNodeObjectInfo", {"Object": gi["Contacts"]}), "Geometry")
    base, first, last = split(t.attr("fr_strip", "FLOAT_VECTOR"))
    frame = t.out(t.n("GeometryNodeInputSceneTime"), "Frame")
    cursor = sub(t.math("DIVIDE", sub(frame, 1.), gi["Interval"]), first)
    cursor = add(base, t.math("MINIMUM", last, t.math("MAXIMUM", 0., cursor)))
    left = t.math("FLOOR", cursor)

    def sample(value):
        def at(index):
            return t.out(t.n("GeometryNodeSampleIndex", {"Geometry": table, "Index": index, "Value": value},
                             data_type="FLOAT_VECTOR", domain="POINT"))
        a, b = at(left), at(add(left, 1.))
        part = t.out(t.n("ShaderNodeVectorMath", {0: vector("SUBTRACT", b, a),
                                                  "Scale": sub(cursor, left)}, operation="SCALE"))
        return vector("ADD", a, part)

    points = inst.inputs["Points"].links[0].from_socket
    points = store(points, "fr_push", sample(pos))
    points = store(points, "fr_stop", sample(t.attr("fr_stop", "FLOAT_VECTOR")))
    wind = vec(gi["Wind X"], gi["Wind Y"])
    unit = vector("NORMALIZE", wind)
    along = vector("DOT_PRODUCT", pos, unit)
    clock = sub(secs, mul(along, 1/motion.FRONT_SPEED))
    gust = motion.MEAN
    for a, w in motion.WAVES:
        gust = add(gust, mul(a, sine(mul(w, clock))))
    yaw = attr("yaw")
    beat = mul(math.tau, attr("beat"), add(1., mul(.067, sine(yaw))))
    wave = add(gust, mul(.105, gust, sine(add(mul(beat, secs), yaw))))
    lee = sat(vector("DOT_PRODUCT", unit, t.attr("fr_wind_screen", "FLOAT_VECTOR")))
    gain = attr("sway_room")
    angle = mul(gi["Movement"], gain, attr("flex"), sub(1., lee), wave)
    px, py, pressure = split(t.attr("fr_push", "FLOAT_VECTOR"))
    press = mul(sat(pressure), attr("soft"))
    wx, wy, _ = split(wind)
    ax = add(mul(angle, wx, sub(1., press)), mul(px, gain))
    ay = add(mul(angle, wy, sub(1., press)), mul(py, gain))
    height = attr("height")
    cam = t.camera(pos)
    # The same stem phase across all drawing levels. Let local motion vanish
    # continuously before handing back to the cheap rigid rotation.
    near = mul(cam[6], sat(mul(.4, sub(add(5., mul(.65, height)), cam[5]))))
    fade = t.math("MAXIMUM", near, sat(mul(20., add(t.math("ABSOLUTE", px), t.math("ABSOLUTE", py)))))
    sx, sy, ceiling = split(t.attr("fr_stop", "FLOAT_VECTOR"))
    edge = vec(sx, sy)
    gap = vector("LENGTH", edge)
    has_edge = t.math("GREATER_THAN", gap, .0001)
    fade = t.math("MAXIMUM", fade, has_edge)
    fade = mul(fade, t.math("GREATER_THAN", attr("flex"), 0.))
    points = store(store(points, "fr_foot", pos), "fr_bend", vec(ax, ay, fade))
    t.L.new(points, inst.inputs["Points"])
    x, y, f = split(t.attr("fr_bend", "FLOAT_VECTOR"))
    axes = vec(mul(-1., y), x)
    turn = t.out(t.n("FunctionNodeEulerToRotation", {0: axes}))
    spun = t.out(t.n("FunctionNodeRotateRotation", {"Rotation": rot, "Rotate By": turn}, rotation_space="GLOBAL"))
    # Nearby vertices rotate below, about the unrotated root.
    t.L.new(t.out(t.n("GeometryNodeSwitch", {"Switch": f, "True": rot, "False": spun},
                      input_type="ROTATION")), inst.inputs["Rotation"])
    t.L.new(t.math("LESS_THAN", pressure, 1.5), inst.inputs["Selection"])
    realized = t.out(t.n("GeometryNodeRealizeInstances", {"Geometry": inst.outputs[0], "Selection": f}))
    foot = t.attr("fr_foot", "FLOAT_VECTOR")
    local = vector("SUBTRACT", pos, foot)
    lx, ly, z = split(local)
    level = sat(t.math("DIVIDE", z, height))
    # A slow trunk, lagged boughs, ripples on their ends. Continuous in space
    # so forks stay connected, even where bark and twigs have separate meshes.
    radial = sat(t.math("DIVIDE", vector("LENGTH", vec(lx, ly)), mul(.31, height)))
    phase = add(yaw, add(mul(lx, 1.6), mul(ly, 2.3)))
    bough = sine(add(sub(mul(math.tau, secs), mul(1.45, level)), phase))
    twig = sine(add(mul(17., secs), add(mul(3., phase), mul(4., z))))
    tip = mul(attr("crown"), radial, level, add(mul(.44, bough), mul(.18, twig)))
    curve = add(1., mul(f, add(mul(.79, sub(level, 1.)), tip)))
    bent = t.out(t.n("ShaderNodeVectorRotate", {"Vector": local, "Rotation": vec(mul(-1., y, curve), mul(x, curve))},
                     rotation_type="EULER_XYZ"))
    bx, by, bz = split(bent)
    # Signed distance from the midrib. Opposite edges rise and fall together
    # around it, showing the existing two-sided leaf material.
    # A single 8 Hz beat repeats every three pictures at 24 fps. Spread
    # torsion about that measured mean, preserving each blade's own phase.
    hz = add(6.7, mul(2.6, sat(attr("leaf"))))
    flutter = mul(.73, sine(add(mul(hz, math.tau, secs), add(yaw, mul(53., attr("leaf"))))))
    flap = mul(f, sat(mul(45., vector("LENGTH", vec(x, y)))), attr("wing"), attr("size"), flutter)
    raised = t.math("MINIMUM", add(bz, flap), mul(height, sub(1., press)))
    high = t.math("MAXIMUM", t.math("MINIMUM", z, 0.), raised)
    # Slide the tips along the nearest side once they reach the
    # underside of a passing part. A stem below it is still free.
    normal = vector("NORMALIZE", edge)
    side = add(gap, vector("DOT_PRODUCT", normal, vec(bx, by)))
    overlap = t.math("MAXIMUM", 0., sub(.008, side))
    length = mul(has_edge, overlap, t.math("GREATER_THAN", high, ceiling))
    offset = t.out(t.n("ShaderNodeVectorMath", {0: normal, "Scale": length}, operation="SCALE"))
    final = vector("ADD", foot, vector("ADD", vec(bx, by, high), offset))
    moved = t.out(t.n("GeometryNodeSetPosition", {"Geometry": realized, "Position": final,
                                                   "Selection": t.math("GREATER_THAN", z, 0.)}))
    t.L.new(moved, go.inputs[0])
    return ng


def bind(scene, ob):
    """At handover use the lasting scene, never the temporary builder."""
    mod = ob.modifiers["Plants"]
    for axis in "XY":
        key = weather_fx._ident(mod.node_group, "Wind "+axis)
        weather_fx._drive(ob, mod, key, "min(max(w, 0), 26) * d",
                          {"w": "wind", "d": "wind_"+axis.lower()}, scene)
        for var in ob.animation_data.drivers[-1].driver.variables:
            target = var.targets[0]
            target.use_fallback_value = True
            # No weather channels yet on a new background. An explicit
            # zero wind still takes precedence over this light breeze.
            target.fallback_value = 2. if var.name == "w" else float(axis == "X")

    if hasattr(scene, "fresing"):
        key = weather_fx._ident(mod.node_group, "Movement")
        weather_fx._drive(ob, mod, key, "amount", {"amount": "wind"}, scene)
        target = ob.animation_data.drivers[-1].driver.variables[0].targets[0]
        target.data_path = "fresing.maker.plant_wind"
