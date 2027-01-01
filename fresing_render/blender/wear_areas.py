"""Chosen areas on a machine (1037i). The shader is self-contained, including in a background .blend."""

from __future__ import annotations

import json

import bpy
import numpy as np

from ..core import condition as CO
from ..core import wear_areas as WA
from . import build, condition, logic


def read(root):
    if root is None or WA.AREAS not in root:
        return [], -1
    data = json.loads(root[WA.AREAS])
    return data["areas"], data["index"]


def active(root):
    areas, i = read(root)
    return areas[i] if areas else None


def _marks(ob):
    return json.loads(ob[WA.MARKS]) if WA.MARKS in ob else {}


def _mark(obs, key, values):
    for ob in obs:
        marks = _marks(ob)
        if ob in values:
            marks[key] = values[ob]
        elif key in marks:
            del marks[key]
        else:
            continue
        if marks:
            ob[WA.MARKS] = json.dumps(marks)
        else:
            del ob[WA.MARKS]


def axes(root):
    return WA.axes(logic.up_axis_of(root) == "Y")


def bounds(root, obs):
    memo, up = {}, axes(root)
    corners = []
    for ob in obs:
        place = up @ condition._drawn_place(ob, root, memo)
        corners.append(np.array(ob.bound_box) @ place[:3, :3].T + place[:3, 3])
    if not corners:
        raise ValueError("This machine has no parts to mark")
    return np.min(corners, axis=(0, 1)), np.max(corners, axis=(0, 1))


def scan(scene, obs):
    """Sample the drawn waves at each part centre. Save the plane at greatest immersion in that part's own axes."""
    from . import floaters, surroundings
    from ..core.floaters import Sea
    water = next((o for o in scene.objects if o.get(surroundings.TAG) == "sea"), None)
    if water is None:
        raise ValueError("Choose a background with a sea and build the animation first")
    corners = np.array([np.array(ob.bound_box) for ob in obs])
    centres = corners.mean(axis=1)
    # A rotating beam can dip either end while its centre never touches water. The deepest
    # frame at each extremity, plus the centre, bounds the saved work independently of film length.
    samples = np.concatenate((centres[:, None], corners), axis=1)
    high = np.full(samples.shape[:2], -np.inf)
    planes = np.zeros((*high.shape, 4))
    here, fraction = scene.frame_current, scene.frame_subframe
    waves = Sea(floaters._drawn(scene))
    try:
        for frame in range(scene.frame_start, scene.frame_end + 1):
            scene.frame_set(frame)
            world = np.array([np.array(ob.matrix_world) for ob in obs])
            p = np.einsum("ijk,ik->ij", world[:, :3, :3], centres) + world[:, :3, 3]
            x, y, z = water.matrix_world.translation
            level = z + waves.surface(p[:, 0] - x, p[:, 1] - y, floaters.seconds(scene))[0]
            offset = level - world[:, 2, 3]
            depth = offset[:, None] - np.einsum("ijk,ik->ij", samples, world[:, 2, :3])
            deeper = depth > high + 1.e-6
            idx, sample = np.nonzero(deeper)
            high[deeper] = depth[deeper]
            planes[idx, sample, :3] = world[idx, 2, :3]
            planes[idx, sample, 3] = offset[idx]
    finally:
        scene.frame_set(here, subframe=fraction)
    return {ob: list(dict.fromkeys(map(tuple, lines))) for ob, lines in zip(obs, planes)}


def _water_mark(scene, obs, a):
    marks = scan(scene, obs)
    a["planes"] = max(map(len, marks.values()), default=1)
    _mark(obs, a["id"], marks)


def add(scene, root, kind, picked=()):
    areas, _ = read(root)
    obs = condition.parts_of(scene, root)
    a = WA.area(kind, *bounds(root, obs))
    WA.set_age(a, .52)
    if kind == "PARTS":
        selected = set(picked)
        for ob in picked:
            if ob.type != "MESH":
                selected.update(logic.descendants(ob))
        marks = {ob: True for ob in obs if ob in selected}
        if not marks:
            raise ValueError("Pick parts of this machine first")
        _mark(obs, a["id"], marks)
    elif kind == "SEA":
        _water_mark(scene, obs, a)
    save(scene, root, areas + [a], len(areas))


def rescan(scene, root):
    areas, i = read(root)
    obs = condition.parts_of(scene, root)
    _water_mark(scene, obs, areas[i])
    save(scene, root, areas, i)


def remove(scene, root):
    areas, i = read(root)
    a = areas.pop(i)
    _mark(condition.parts_of(scene, root), a["id"], {})
    save(scene, root, areas, min(i, len(areas) - 1))


def save(scene, root, areas, i, redraw=True):
    if areas:
        root[WA.AREAS] = json.dumps(dict(areas=areas, index=i))
    elif WA.AREAS in root:
        del root[WA.AREAS]
    if redraw:
        condition.follow(scene, root)
        condition.tidy(areas_changed=True)


def slots(root):
    return [(sig, a) for i, a in enumerate(read(root)[0]) if (sig := WA.signature(i, a))]


def write_part(ob, root, layers, memo, role, choice, ways, tree=None):
    """Called from the ordinary condition pass including on a change of look and a model update."""
    values = {}
    if layers:
        place = axes(root) @ condition._drawn_place(ob, root, memo)
        marks, off = _marks(ob), CO.vary(root.name, ob.name)
        for sig, a in layers:
            values.update(WA.vectors(sig, a, place, marks.get(a["id"]), role, choice, off))
    if values:
        if any(sig.endswith("_F") for sig, _ in layers):
            from . import wear_finish
            values.update(wear_finish.placement(ob, role, condition._drawn_place(ob, root, memo), ways, tree))
        values[WA.ACTIVE] = (1., 0., 0.)
        if CO.ROLES.get(role, CO.ROLES["STEEL"])[CO.KEYS.index("slide")] and any(a["delta"][0] for _, a in layers):
            values[WA.DIRECTION] = condition._along(ob, 1., ways)
    for k in list(ob.keys()):
        if k.startswith(WA.PREFIX) and k not in values:
            values[k] = None
    condition._put(ob, values)
    return any(v is not None for v in values.values())


def _features(layout):
    """Only these features change the surrounding material, independent of order and shape."""
    return (any("0" in s.split("_")[2] for s in layout),
            any("1" in s.split("_")[2] for s in layout),
            any(s.split("_")[1][1] == "U" for s in layout),
            any(s.endswith("_F") for s in layout),
            any(s.split("_")[2] for s in layout))


def sync_nodes():
    """Only add operations that have users. Editing a level or amount normally changes just the part attributes."""
    layout = sorted({sig for root in bpy.data.objects if WA.AREAS in root for sig, _ in slots(root)},
                    key=lambda s: (int(s.split('_')[0]), s))
    ng = bpy.data.node_groups.get(condition.NUMBERS)
    if ng is None:
        return
    old = json.loads(ng.get(WA.LAYOUT, "[]"))
    if layout == old:
        if not layout:
            return
        curves = any(n.type == "ATTRIBUTE" and n.attribute_name == CO.VARY for n in ng.nodes)
        if curves == condition._scene_curves(layout):
            return
    ng.nodes.clear()
    if layout:
        ng[WA.LAYOUT] = json.dumps(layout)
    else:
        del ng[WA.LAYOUT]
    condition._build_numbers(ng)
    # The outer group reads growth and the slide direction only while needed. Preserve sockets and links to looks.
    outer = bpy.data.node_groups.get(condition.GROUP)
    if outer is not None and _features(layout) != _features(old):
        outer.nodes.clear()
        simple = (bool(layout) and all(sig.endswith("_F") and not sig.split("_")[2] for sig in layout)
                  and not any(CO.USED in ob and any(any(ob.get(k, ())) for k in (CO.USED, CO.EDGE, CO.RUST, CO.ALONG))
                              for ob in bpy.data.objects))
        condition._build(outer, areas_only=simple)


def _split(b, v):
    n = b.node("ShaderNodeSeparateXYZ")
    b.put(n.inputs[0], v)
    return n.outputs[0], n.outputs[1], n.outputs[2]


def _distance(b, vector, shape, count):
    """Positive inside. The box uses the distance to the nearest wall."""
    p, m, vm = b.coord(), b.math, b.vmath
    offset, inverse, rough = _split(b, vector("rim"))
    if shape == "L":
        d = m("SUBTRACT", offset, vm("DOT_PRODUCT", p, vector("n")))
        for i in range(1, count):
            extra = m("SUBTRACT", _split(b, vector(f"o{i}"))[0], vm("DOT_PRODUCT", p, vector(f"n{i}")))
            d = m("MAXIMUM", d, extra)
        return d, inverse, rough
    if shape == "B":
        return m("SUBTRACT", offset, vm("DISTANCE", p, vector("p"))), inverse, rough
    xyz = b.node("ShaderNodeCombineXYZ")
    for j, k in enumerate("xyz"):
        b.put(xyz.inputs[j], vm("DOT_PRODUCT", p, vector(k)))
    local = vm("ADD", xyz.outputs[0], vector("p"))
    x, y, z = _split(b, vm("SUBTRACT", vector("half"), vm("ABSOLUTE", local)))
    d = m("MINIMUM", x, m("MINIMUM", y, z))
    return d, inverse, rough


def shade(b, layout, values, shown):
    """Blend only the channels set by a layer. A zero slider lets an earlier layer through."""
    m = b.math
    noise = None
    for sig in layout:
        shape, style, ragged, count = sig.split("_")[1]
        prefix = WA.PREFIX + sig

        def vector(name):
            return condition._own(b, prefix + name)

        first = b.node("ShaderNodeAttribute")
        first.attribute_type, first.attribute_name = "INSTANCER", prefix + "0"
        mask = first.outputs["Alpha"]
        salt = mask
        if shape != "P":
            d, inverse, rough = _distance(b, vector, shape, int(count))
            plane = d
            if ragged == "1":
                if noise is None:
                    seed = b.node("ShaderNodeObjectInfo").outputs["Random"]
                    p = b.vmath("ADD", b.coord(), b.vmath("SCALE", (5., 7., 13.), scale=seed))
                    noise = b.map(b.noise(p, 12., 1.), .24, .76, -1., 1.)
                d = m("ADD", d, m("MULTIPLY", rough, noise))
            if style == "S":
                # Strongest just above the line. Moving the soft edge widens the fall-off too.
                d = m("SUBTRACT", .055, m("ABSOLUTE", m("ADD", d, .035)))
                if noise is not None and ragged == "1":
                    d = m("ADD", d, m("MULTIPLY", rough, noise))
            mask = m("MULTIPLY", mask, m("ADD", .5, m("MULTIPLY", d, inverse), clamp=True))
            if sig.endswith("_F"):
                # The crust sits at the high water mark even on one large, flat CAD face.
                line = b.map(m("ABSOLUTE", plane), .003, .026, 1., 0.)
                salt = m("MULTIPLY", mask, line)
        for i, keys in enumerate(WA.groups(sig)):
            v = first.outputs["Vector"] if i == 0 else vector(str(i))
            for key, target in zip(keys, _split(b, v)):
                values[key] = b.mix("FLOAT", salt if key == "saltline" else mask, values.get(key, 0.), target)
    return {k: m("MULTIPLY", v, shown) for k, v in values.items()}
