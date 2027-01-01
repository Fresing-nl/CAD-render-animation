"""How worn and how dirty (tasks 0807b – d, 0848, 0921a): what ``core/condition.py`` says, drawn.

Each part carries its own numbers (``CO.PROPS``); the materials of those parts get one shared node group, "FR condition",
behind their look (``wire``, called by ``materials.build_nodes`` too: a colour changed later keeps it). It reads the part's
numbers with Attribute nodes of type Instancer – no driver, no picture, no script – so the same yellow is new on one crane
and worn on the next, and two copies of one shared Close-up form each show their own. A part without the numbers reads 0
and looks exactly as before; a material no worn part uses has no extra nodes.

What it draws, from below to the top: chalky paint; bare steel in slide marks, scratches and at chipped edges; rust in
patches, at a panel's lower edge and in streaks below; grease; dirt from the ground up and dust on top; edges that run on
something, bright through it all. Only the chipped edges trace rays (Cycles' bevel: two of them, and none on a part
without chipped edges); EEVEE has no such edges, the rest is there. The drawn hoist rope rusts along its own length
(``CO.ROPE_ATTR``), so the rust travels with it.

Where a part sits (its up, its height, its long way) is written once, **as the machine was drawn**: dirt stays on a part
however the machine moves, and nothing runs per frame.

**Who chooses** (``chosen``): the nearest one wins – the part, the sub-assemblies above it up to its machine's top, each
with the user's own group it is in, then the scene, then what a thing of the libraries begins with. The choice is kept where
it was made (``fr_condition``); parts that come later – the reeved rope, a model update, a new machine – get theirs through
``follow`` and ``newcomers``. **A part that follows the scene** carries its role's own share and ``CO.VARY``; the scene's own
numbers (``CO.S_…``, read as View Layer attributes) do the rest, so a slider for the whole scene writes no part at all.

The 3D page has no such shader: ``before`` hands it the look under the wear, ``web_tone`` an even tone on top."""

from __future__ import annotations

import json
from functools import lru_cache

import bpy
import numpy as np

from ..core import condition as CO
from ..core import ral
from ..core import wear_areas as WA

GROUP = "FR condition"
NUMBERS = "FR wear numbers"
NODE = "FR condition"
VERSION = 4                                    # raise when the nodes change: the group is made again
WIRED = "fr_condition_on"                      # on a material: it has the node (build_nodes puts it back)

MUD = (0.47, 0.40, 0.32)                       # sRGB
DUST = (0.61, 0.57, 0.50)
GREASE = (0.16, 0.14, 0.12)
BARE = (0.665, 0.665, 0.67)
CHALK = (0.81, 0.80, 0.78)
BRIGHT = (0.735, 0.725, 0.715)


def _lin(c):
    return (*(ral.srgb_to_linear(x) for x in c), 1.0)


def _group(name: str, build_):
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.bl_idname == "ShaderNodeTree" and int(ng.get("fr_version", 0)) >= VERSION:
        return ng
    if ng is None or ng.bl_idname != "ShaderNodeTree":
        ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
    ng.nodes.clear()
    if ng.get("fr_version") != 3:  # version 4 keeps the existing sockets and material links
        ng.interface.clear()
    build_(ng)
    ng["fr_version"] = VERSION
    return ng


def node_group():
    return _group(GROUP, _build)


def _own(b, name: str, kind: str = "INSTANCER"):
    """A property of the thing that is drawn (three numbers). Instancer, never Object: on a shared Close-up form Object is the
    form, not the thing that shows it (0; tried in Cycles and EEVEE, task 0921a); on an ordinary object they are the same."""
    a = b.node("ShaderNodeAttribute", -2600, -700)
    a.attribute_type, a.attribute_name = kind, name
    return a.outputs["Vector"]


def _scene_curves(layout):
    # No part can follow a scene choice if there is none in the file. Changing that choice
    # calls tidy(), which restores the curves before the first scene slider is used.
    return not layout or any(CO.CHOICE in sc for sc in bpy.data.scenes)


def _build_numbers(ng) -> None:
    """The ten amounts of the thing that is drawn: its own, times the scene's where it follows the scene; 0 with "Show wear and
    dirt" off."""
    from .materials import _Nodes
    layout = json.loads(ng.get(WA.LAYOUT, "[]"))
    if not ng.interface.items_tree:
        for k in (*CO.KEYS, "shown"):
            ng.interface.new_socket(k, in_out="OUTPUT", socket_type="NodeSocketFloat")
    for name in ("growth", "salt", "base rust", *WA.FINISHES):
        needed = any(("salt" if name == "base rust" else name) in keys for sig in layout for keys in WA.groups(sig))
        if name in WA.FINISHES:
            # Leave disconnected outputs at constant zero so Cycles can discard
            # every unused finish without rebuilding the outer graph on a drag.
            needed = any(sig.endswith("_F") for sig in layout)
        socket = ng.interface.items_tree.get(name)
        if needed and not socket:
            ng.interface.new_socket(name, in_out="OUTPUT", socket_type="NodeSocketFloat")
        elif socket and not needed:
            ng.interface.remove(socket)
    b = _Nodes(ng)
    m = b.math
    go = b.node("NodeGroupOutput", 900, 0)

    def three(sock):
        n = b.node("ShaderNodeSeparateXYZ", -300, 0)
        b.put(n.inputs[0], sock)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    slide, differ, hidden = three(_own(b, CO.S_MORE, "VIEW_LAYER"))
    shown = m("SUBTRACT", 1.0, hidden)
    scene_curves = _scene_curves(layout)
    if scene_curves:
        at = b.node("ShaderNodeAttribute", -2600, 0)
        at.attribute_type, at.attribute_name = "INSTANCER", CO.VARY
        follows = at.outputs["Alpha"]                       # (there at all: 1)
        off = three(at.outputs["Vector"])
        by = [m("ADD", 1.0, m("MULTIPLY", differ, x)) for x in off]
    rows = [(k, part, scene) for keys, own, layer in (
        (("fade", "dirt", "dust"), CO.USED, CO.S_USED), (("edge", "scrape", "polish"), CO.EDGE, CO.S_EDGE),
        (("rust", "streak", "grease"), CO.RUST, CO.S_RUST))
        for k, part, scene in zip(keys, three(_own(b, own)), three(_own(b, layer, "VIEW_LAYER")))]
    rows.append(("slide", b.vmath("LENGTH", _own(b, CO.ALONG)), slide))
    values = {}
    for k, part, scene in rows:
        if not scene_curves:
            values[k] = part
            continue
        at = m("MULTIPLY", scene, by[CO.DIFFERS[k]])                    # ``CO.much``, in nodes
        first = b.map(at, 0.0, 1.0, 0.0, 1.0)
        more = m("MULTIPLY", b.map(at, 1.0, 2.0, 0.0, 1.0),
                 m("SUBTRACT", m("MAXIMUM", part, m("MINIMUM", CO.TOP, m("MULTIPLY", part, CO.TIMES))), part))
        times = m("ADD", m("SUBTRACT", 1.0, follows), m("MULTIPLY", follows, first))
        values[k] = m("ADD", m("MULTIPLY", part, times), m("MULTIPLY", follows, more))
    if layout:
        from . import wear_areas
        if ng.interface.items_tree.get("base rust"):
            values["base rust"] = values["rust"]
        values = wear_areas.shade(b, layout, values, shown)
    else:
        values = {k: m("MULTIPLY", v, shown) for k, v in values.items()}
    for k, v in values.items():
        ng.links.new(v, go.inputs[k])
    ng.links.new(shown, go.inputs["shown"])


def numbers(b) -> dict:
    """For a look of your own nodes (``b`` = ``materials._Nodes`` of its tree): {kind of wear (``CO.KEYS``): a socket, 0 … 1} –
    how much of it the thing that is drawn has. ``tasks/0921/WEAR-API.md``."""
    n = b.node("ShaderNodeGroup", -2450, 300)
    n.node_tree = _group(NUMBERS, _build_numbers)
    return {k.name: k for k in n.outputs}


def workshop_numbers(b, used, full) -> dict:
    """Map the role's six channels through the approved Used sample. Both ranges clamp."""
    values = numbers(b)
    middle, worn = (CO.amounts("THING", level) for level in ("SLIGHT", "WORN"))
    out = {}
    for name, sample in used.items():
        k = {"paint": "edge", "faded": "fade"}.get(name, name)
        first = b.map(values[k], 0.0, middle[k], 0.0, sample / full)
        more = b.map(values[k], middle[k], worn[k], 0.0, 1.0 - sample / full)
        out[name] = b.math("ADD", first, more)
    return out


def _build(ng, areas_only=False) -> None:
    from . import rust as rs
    from .materials import _bump, _Nodes
    if not ng.interface.items_tree:
        for name, kind, d in (("Colour", "NodeSocketColor", (0.8, 0.8, 0.8, 1.0)), ("Metallic", "NodeSocketFloat", 0.0),
                              ("Roughness", "NodeSocketFloat", 0.4), ("Normal", "NodeSocketVector", (0.0, 0.0, 1.0)),
                              ("Coat", "NodeSocketFloat", 0.0), ("Rusts", "NodeSocketFloat", 1.0), ("Paint", "NodeSocketFloat", 1.0),
                              ("Clear", "NodeSocketFloat", 0.0)):
            ng.interface.new_socket(name, in_out="INPUT", socket_type=kind).default_value = d
        for name, kind in (("Colour", "NodeSocketColor"), ("Metallic", "NodeSocketFloat"), ("Roughness", "NodeSocketFloat"),
                           ("Normal", "NodeSocketVector"), ("Coat", "NodeSocketFloat")):
            ng.interface.new_socket(name, in_out="OUTPUT", socket_type=kind)
    b = _Nodes(ng)
    i = b.node("NodeGroupInput", -2600, 0).outputs
    go = b.node("NodeGroupOutput", 1800, 0)
    m = b.math

    def soft(v, lo, hi):
        return b.map(v, lo, hi, 0.0, 1.0)

    def times(*vs):
        out = vs[0]
        for v in vs[1:]:
            out = m("MULTIPLY", out, v)
        return out

    def less(v):
        return m("SUBTRACT", 1.0, v)

    def three(name):
        n = b.node("ShaderNodeSeparateXYZ", -2450, 0)
        b.put(n.inputs[0], _own(b, name))
        return n.outputs[0], n.outputs[1], n.outputs[2]

    worn = numbers(b)                                   # the part's own numbers: 0 on a part that is not worn
    fade, dirt, dust, edge, scrape, polish, patch, streak, grease, slide = (
        worn[k] for k in ("fade", "dirt", "dust", "edge", "scrape", "polish", "rust", "streak", "grease", "slide"))
    floor, lowest, size = three(CO.AT)
    up, along = _own(b, CO.UP), _own(b, CO.ALONG)
    paint, rusts, clear = i["Paint"], i["Rusts"], i["Clear"]
    patch, streak = times(patch, rusts), times(streak, rusts)
    col, met, rough = i["Colour"], i["Metallic"], i["Roughness"]

    def lay(mask, colour, metal, r):
        nonlocal col, met, rough
        col, met, rough = b.mix("RGBA", mask, col, colour), b.mix("FLOAT", mask, met, metal), b.mix("FLOAT", mask, rough, r)

    # where a point is: the part's own coordinates, every part its own pattern (300 track shoes are one mesh); on the drawn
    # hoist rope the metres along it
    here = b.coord()
    info = b.node("ShaderNodeObjectInfo", -2600, -300)
    rope_at = b.node("ShaderNodeAttribute", -2600, -500)
    rope_at.attribute_name = CO.ROPE_ATTR
    metres = b.node("ShaderNodeSeparateXYZ", -2450, -500)
    b.put(metres.inputs[0], rope_at.outputs["Vector"])
    metres = metres.outputs[0]
    roped = m("GREATER_THAN", metres, 0.5)
    if "chips" in worn:
        surface = b.vmath("ADD", here, b.vmath("SCALE", (17., 31., 23.), scale=info.outputs["Random"]))
    p = b.vmath("ADD", b.vmath("SCALE", here, scale=m("POWER", m("MAXIMUM", size, 1.0), 0.5)),
                b.vmath("SCALE", (17.0, 31.0, 23.0), scale=info.outputs["Random"]))
    p = b.vmath("ADD", b.vmath("SCALE", p, scale=less(roped)), b.vmath("SCALE", rope_at.outputs["Vector"], scale=roped))
    big, mid, fine = b.noise(surface if areas_only else p, 2.2, 1. if areas_only else 3.), b.noise(p, 14.0, 5.0), b.noise(p, 90.0, 4.0)
    face = b.vmath("DOT_PRODUCT", b.coord("Normal"), up)              # the face against the machine's up, as drawn
    height = m("ADD", b.vmath("DOT_PRODUCT", here, up), floor)
    ground = times(height, size)

    def lines(axis, across, length, seed, p=p, detail=3.):
        """A noise drawn out along ``axis``: ``across`` / ``length`` features per metre."""
        q = b.vmath("ADD", b.vmath("SCALE", p, scale=across),
                    b.vmath("SCALE", axis, scale=m("MULTIPLY", b.vmath("DOT_PRODUCT", p, axis), length - across)))
        return b.noise(b.vmath("ADD", q, (seed, 1.7 * seed, 2.3 * seed)), 1.0, detail)

    # 1 chalky paint: lighter and dull, more on what looks up
    f = times(fade, paint, m("ADD", 0.55, m("MULTIPLY", soft(face, -0.2, 0.9), 0.45)), b.map(big, 0.3, 0.7, 0.6, 1.0))
    col = b.mix("RGBA", m("MULTIPLY", f, 0.42), col, _lin(CHALK))
    rough = b.mix("FLOAT", f, rough, 0.78)

    # 2 bare steel: slide marks along a boom section (thin ones, a few broad ones), scratches every way, chipped edges
    layout = json.loads(bpy.data.node_groups[NUMBERS].get(WA.LAYOUT, "[]"))
    direction = along
    if any("0" in sig.split("_")[2] for sig in layout):
        direction = b.vmath("ADD", along, _own(b, WA.DIRECTION))
    way = b.vmath("NORMALIZE", direction)
    marks = m("MAXIMUM", soft(lines(way, 130.0, 0.8, 3.0), 0.56, 0.66), soft(lines(way, 16.0, 0.35, 11.0), 0.565, 0.62))
    marks = times(marks, slide, b.map(big, 0.35, 0.65, 0.55, 1.0))
    scratches = m("MAXIMUM", soft(lines((0.62, 0.71, 0.33), 160.0, 6.0, 5.0), 0.66, 0.72),
                  soft(lines((-0.80, 0.55, 0.24), 110.0, 5.0, 8.0), 0.66, 0.72))
    scratches = times(m("MAXIMUM", scratches, soft(m("ADD", mid, m("MULTIPLY", big, 0.5)), 0.96, 0.99)), scrape)
    rounded = b.node("ShaderNodeBevel", -2400, -1650)
    rounded.samples = 1 if areas_only else 2                                 # (radius 0 = no rays: a part without chipped or bright edges)
    sharp = m("MAXIMUM", edge, polish)
    if "chips" in worn:
        # Keep the contact edge rays for the eye and specular reflections.
        # A diffuse bounce sees the surrounding finish without extra bevel rays.
        path = b.node("ShaderNodeLightPath")
        direct = less(path.outputs["Is Diffuse Ray"])
        local = times(direct, m("MAXIMUM", worn["chips"], worn["rub"]))
        sharp = local if areas_only else m("MAXIMUM", sharp, local)
    b.put(rounded.inputs["Radius"], m("DIVIDE", times(m("GREATER_THAN", sharp, 0.0), m("ADD", 0.003, m("MULTIPLY", sharp, 0.006))),
                                      m("MAXIMUM", size, 1.0)))
    geo = b.node("ShaderNodeNewGeometry", -2400, -1850)
    rim = b.map(less(b.vmath("DOT_PRODUCT", rounded.outputs["Normal"], geo.outputs["Normal"])), 0.004, 0.06, 0.0, 1.0)
    if areas_only:
        # A new machine needs no second copy of scratches, rust and relief.
        # Leave the old graph out of Cycles altogether until another choice uses it.
        from . import wear_finish
        go.name = "Area finishes only"
        low = b.map(m("SUBTRACT", height, lowest), .0, .13, .17, .0)
        base = i["Colour"], i["Metallic"], i["Roughness"], i["Normal"], i["Coat"]
        result = wear_finish.finish(b, worn, base, surface, up, face, rim, low, ground, big, i, lines)
        for name, value in zip(("Colour", "Metallic", "Roughness", "Normal", "Coat"), result):
            ng.links.new(value, go.inputs[name])
        return
    knocked = times(rim, soft(mid, 0.66, 0.40), m("MULTIPLY", edge, 1.3))
    knocked = m("MAXIMUM", scratches, knocked)
    bare = m("MAXIMUM", marks, m("MINIMUM", knocked, 1.0))
    lay(bare, _lin(BARE), 0.9, 0.38)

    # 3 rust: patches that grow out of the scratches, low places and a panel's lower edge; the stain round them; streaks down
    # upright faces. The drawn rope: stretches of its length, and by its end fitting
    low = m("MAXIMUM", b.map(ground, 0.2, 1.5, 0.16, 0.0), b.map(times(m("SUBTRACT", height, lowest), size), 0.0, 0.30, 0.17, 0.0))
    t = m("ADD", m("ADD", m("ADD", m("MULTIPLY", big, 0.55), m("MULTIPLY", mid, 0.45)), low), m("MULTIPLY", knocked, 0.10))
    if "salt" in worn:
        # Wet edges lose their coat first. Keep islands of paint between pits on the flat.
        edge_loss = m("ADD", times(rim, .21), times(fine, .13))
        t = m("ADD", t, times(worn["salt"], m("ADD", edge_loss, .052)))
    d = m("SUBTRACT", t, m("SUBTRACT", 0.80, m("MULTIPLY", patch, 0.32)))
    on = times(soft(patch, 0.0, 0.02), less(roped))
    rust = times(soft(d, 0.0, 0.035), on)
    upright = b.map(m("ABSOLUTE", face), 0.5, 0.85, 1.0, 0.0)
    run = times(soft(lines(up, 55.0, 1.3, 23.0), 0.56, 0.68), upright, soft(m("ADD", big, low), 0.46, 0.66),
                m("MULTIPLY", streak, 0.75), less(roped))
    halo = m("MAXIMUM", times(soft(d, -0.09, 0.02), m("MULTIPLY", patch, 0.45), on), run)
    lay(halo, rs._lin((0.42, 0.24, 0.13)), 0.0, 0.8)
    far = b.node("ShaderNodeTexNoise", -1100, 1500)
    far.noise_dimensions = "1D"
    b.put(far.inputs["W"], metres)
    b.put(far.inputs["Scale"], 0.55)
    stretch = m("MAXIMUM", soft(far.outputs["Fac"], 0.44, 0.62), b.map(metres, 1.3, 2.8, 0.85, 0.0))
    rope = times(stretch, b.map(fine, 0.35, 0.6, 0.35, 1.0), patch, roped)
    rust = m("MAXIMUM", rust, rope)
    rust.node.use_clamp = True
    rs.named(rust, "FR rust")
    fresh = b.mix("RGBA", soft(m("ADD", m("MULTIPLY", fine, 0.7), m("MULTIPLY", mid, 0.3)), 0.40, 0.62),
                  rs.color(b, 420.0, x=-300, y=-900), rs._lin((0.60, 0.33, 0.15)))         # orange where it is fresh
    if "salt" in worn:
        oxide = b.mix("RGBA", soft(d, .0, .065), _lin((.79, .41, .12)), fresh)
        fresh = b.mix("RGBA", worn["salt"], fresh, oxide)
    lay(rust, fresh, 0.0, 0.88)

    # 4 grease: a dark film, thick in places, wet
    smear = b.mix("FLOAT", roped, lines(b.vmath("NORMALIZE", b.vmath("ADD", along, (0.0, 0.0, 1e-6))), 9.0, 1.2, 17.0), fine)
    film = times(grease, b.map(m("ADD", m("MULTIPLY", big, 0.45), m("MULTIPLY", smear, 0.55)), 0.42, 0.62, 0.06, 1.0), 0.85)
    lay(film, _lin(GREASE), 0.0, 0.42)

    # 5 dirt from the ground up, thrown in splashes, with a ragged edge; dust on what looks up
    near = b.node("ShaderNodeMapRange", -950, -2200, From_Min=CO.DIRT_TOP, From_Max=CO.DIRT_FULL, To_Min=0.0, To_Max=1.0)
    near.interpolation_type = "SMOOTHSTEP"
    b.put(near.inputs["Value"], m("ADD", ground, m("MULTIPLY", m("SUBTRACT", mid, 0.5), 1.3)))
    thrown = times(near.outputs["Result"], dirt, b.map(fine, 0.3, 0.65, 0.55, 1.0))
    spots = times(soft(b.noise(p, 45.0, 1.0), 0.66, 0.70), thrown, 1.2)
    thrown = m("MAXIMUM", m("MULTIPLY", thrown, 0.92), spots)
    thrown.node.use_clamp = True
    lay(thrown, b.mix("RGBA", soft(mid, 0.35, 0.65), _lin(MUD), _lin(DUST)), 0.0, 0.92)
    lay(times(soft(face, 0.45, 0.95), dust, b.map(mid, 0.3, 0.7, 0.35, 0.9), 0.8), _lin(DUST), 0.0, 0.9)

    if "growth" in worn:
        weed = soft(m("ADD", mid, times(fine, .4)), .75, .81)
        lay(times(worn["growth"], weed, 2.8), b.mix("RGBA", fine, _lin((.11, .14, .06)), _lin((.34, .39, .17))), 0., .87)

    # 6 edges that run on something: bright through mud and rust
    shine = times(rim, polish, soft(fine, 0.36, 0.50), rusts)
    lay(shine, _lin(BRIGHT), 1.0, 0.28)

    # (a bump works its height out three times: from the three noises only, not from the scratches and the bevel's rays)
    # Keep the original relief outside the selected area. Bump samples Height three times.
    # Use its ordinary flake pattern on aged steel and fine grain on newly exposed steel.
    base = times(worn["base rust"], rusts) if "salt" in worn else patch
    active = times(soft(base, 0.0, 0.02), less(roped)) if "salt" in worn else on
    grown = m("ADD", m("ADD", m("MULTIPLY", big, 0.55), m("MULTIPLY", mid, 0.45)), low)
    grown = times(soft(m("SUBTRACT", grown, m("SUBTRACT", 0.80, m("MULTIPLY", base, 0.32))), 0.0, 0.035), active)
    flakes = times(grown, m("ADD", 0.5, fine))
    if "salt" in worn:
        aged = m("GREATER_THAN", base, 0.)
        flakes = b.mix("FLOAT", aged, fine, flakes)
        left = m("MINIMUM", 1., m("DIVIDE", patch, base))
        relief = b.node("ShaderNodeBump", 1400, -300, Distance=.0005)
        b.put(relief.inputs["Strength"], times(b.mix("FLOAT", aged, rust, left), .6))
        b.put(relief.inputs["Height"], flakes)
        b.put(relief.inputs["Normal"], i["Normal"])
        flake = relief.outputs["Normal"]
    else:
        flake = _bump(b, flakes, 0.6, 0.0005, i["Normal"], 1400, -300)
    # (a part without the numbers keeps its look's own normal: a bump of nothing still costs a little rounding)
    pick = b.node("ShaderNodeMix", 1600, -500)
    pick.data_type = "VECTOR"
    b.put(pick.inputs[0], m("MULTIPLY", m("GREATER_THAN", size, 0.0), worn["shown"]))
    b.put(pick.inputs[4], i["Normal"])
    b.put(pick.inputs[5], flake)
    dull = m("MAXIMUM", m("MAXIMUM", f, thrown), m("MAXIMUM", rust, film))
    dull.node.use_clamp = True
    result = col, met, rough, pick.outputs[1], times(i["Coat"], less(times(dull, 0.9)))
    if "chips" in worn:
        from . import wear_finish
        result = wear_finish.finish(b, worn, result, surface, up, face, rim, low, ground, big, i, lines)
    for name, value in zip(("Colour", "Metallic", "Roughness", "Normal", "Coat"), result):
        ng.links.new(value, go.inputs[name])


def wire(mat, spec: dict, rusts: bool) -> bool:
    """Put the node between a material's look and its BSDF (once)."""
    nt = mat.node_tree if mat is not None else None
    if nt is None or nt.nodes.get(NODE) is not None or spec.get("emission"):
        return False
    bsdf = next((x for x in nt.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if bsdf is None:
        return False
    n = nt.nodes.new("ShaderNodeGroup")
    n.node_tree = node_group()
    n.name = n.label = NODE
    n.location = (80, -420)
    ins = {"Colour": "Base Color", "Metallic": "Metallic", "Roughness": "Roughness", "Normal": "Normal", "Coat": "Coat Weight"}
    geo = None
    for mine, theirs in ins.items():
        s = bsdf.inputs[theirs]
        if s.is_linked:
            nt.links.new(s.links[0].from_socket, n.inputs[mine])
        elif mine == "Normal":
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            geo.location = (-120, -620)
            nt.links.new(geo.outputs["Normal"], n.inputs[mine])
        else:
            n.inputs[mine].default_value = s.default_value
        nt.links.new(n.outputs[mine], s)
    clear = bool(spec.get("transmission"))
    rod = (mat.get("fr_material") or mat.get("fr_src_material")) == "chrome_rod"
    n.inputs["Rusts"].default_value = 1.0 if rusts and not clear and not rod else 0.0
    n.inputs["Paint"].default_value = 1.0 if float(spec.get("metallic", 0.0)) < 0.5 and not clear else 0.0
    n.inputs["Clear"].default_value = 1.0 if clear else 0.0
    mat[WIRED] = True
    return True


def nodes_of(mat) -> int:
    """How many of its nodes ``wire`` put in."""
    n = mat.node_tree.nodes.get(NODE) if mat.node_tree is not None else None
    if n is None:
        return 0
    s = n.inputs["Normal"]
    return 1 + (s.is_linked and s.links[0].from_node.type == "NEW_GEOMETRY")


def unwire(mat) -> None:
    """The node out again: the look exactly as it was."""
    if WIRED in mat:
        del mat[WIRED]
    nt = mat.node_tree
    n = nt.nodes.get(NODE) if nt is not None else None
    if n is None:
        return
    for out in n.outputs:
        for link in list(out.links):
            to, src = link.to_socket, n.inputs[out.name]
            if src.is_linked and not (out.name == "Normal" and src.links[0].from_node.type == "NEW_GEOMETRY"):
                nt.links.new(src.links[0].from_socket, to)
            else:
                nt.links.remove(link)
                if out.name != "Normal":
                    to.default_value = src.default_value
    src = n.inputs["Normal"]
    if src.is_linked and src.links[0].from_node.type == "NEW_GEOMETRY" and len(src.links[0].from_socket.links) == 1:
        nt.nodes.remove(src.links[0].from_node)
    nt.nodes.remove(n)


def ensure(mat) -> None:
    """A worn part uses this material: it gets the node. The app's own looks only – a Blender material or a file's keeps
    its nodes."""
    if mat is None or mat.get(WIRED):
        return
    from . import materials
    from ..core import materials_lib
    mid = mat.get("fr_material") or mat.get("fr_src_material")       # (a weld's own copy of the paint, ``weld_looks.painted``)
    if not mid or mid in ("blender_material", "from_file"):
        return
    from ..core import finishes as fin_core
    fs = fin_core.parse(mid, str(mat.get("fr_finish_set", ""))) if fin_core.get(mid) else {}      # its Metal / Kind
    wire(mat, materials_lib.get(mid), bool(materials.rust_kind_of(mid, fs)))


def looked(ob, mat) -> None:
    """A worn part got this look (``materials.assign``, ``faces``): the look is worn too, and the part wears as what it is
    made of now (picked as glass or chrome: no rust)."""
    from . import build
    ensure(mat)
    if ob.get(build.PROP_KIND) != "part":
        return
    scene = bpy.context.scene
    _again(scene, [ob], Chosen(scene))


def is_worn(ob) -> bool:
    return ob.get(CO.USED) is not None


def materials_on(ob) -> set:
    return {sl.material for sl in ob.material_slots if sl.material is not None}


# ---------------------------------------------------------------------------------------------------------------------
# where a part sits

def _drawn_place(ob, root, memo: dict) -> np.ndarray:
    """The part's place in the machine as it was drawn (its top's coordinates), whatever pose it stands in."""
    from . import build
    if ob is None or ob == root:
        return np.eye(4)
    got = memo.get(ob.name)
    if got is None:
        got = memo[ob.name] = _drawn_place(build.logical_parent(ob), root, memo) @ np.array(build.cad_basis(ob))
    return got


def long_way(me) -> np.ndarray:
    """The direction a part is long in (its own coordinates): the one its faces look away from – the axis of a tube or a
    beam, whatever is bolted to it."""
    n = len(me.polygons)
    if not n:
        return np.array([1.0, 0.0, 0.0])
    N, A = np.empty(3 * n, np.float32), np.empty(n, np.float32)
    me.polygons.foreach_get("normal", N)
    me.polygons.foreach_get("area", A)
    N = N.reshape(-1, 3).astype(float)
    _w, v = np.linalg.eigh((N * A[:, None]).T @ N)
    return v[:, 0]


def _role(ob, drawn: dict) -> str:
    """What kind of part it is: by its name, else its look; the rope, drum and sheaves the app draws by what they are."""
    from . import build
    if ob.name in drawn:
        return drawn[ob.name]
    if CO.ROLE in ob:
        return str(ob[CO.ROLE])
    mat = ob.material_slots[0].material if ob.material_slots else None
    mid = str(mat.get("fr_material", "")) if mat is not None else ""
    return _role_of(str(ob.get(build.PROP_NAME) or ob.name), mid)


@lru_cache(maxsize=20000)
def _role_of(name: str, mid: str) -> str:
    from ..core import materials_lib
    metal = float((materials_lib.get(mid) or {}).get("metallic", 0.0)) if mid else 0.0
    return CO.role_of(name, mid, metal)


# ---------------------------------------------------------------------------------------------------------------------
# who chooses

def sets_of(scene) -> dict:
    """The user's own groups: {id: {"name": …, "c": the choice's text or ""}}."""
    text = scene.get(CO.SETS)
    if not text:
        return {}
    try:
        d = json.loads(text)
        return {str(k): {"name": str(v.get("name", "")), "c": str(v.get("c", ""))} for k, v in d.items()}
    except (ValueError, AttributeError, TypeError):
        return {}


def _store_sets(scene, sets: dict) -> None:
    if sets:
        scene[CO.SETS] = json.dumps(sets)
    elif CO.SETS in scene:
        del scene[CO.SETS]


class Chosen:
    """Whose choice counts for a thing, for many things in one pass."""

    def __init__(self, scene):
        self.scene = CO.parse(scene.get(CO.CHOICE))
        self.sets = {k: CO.parse(v["c"]) for k, v in sets_of(scene).items()}
        self.memo: dict = {}

    def of(self, holder) -> tuple:
        """(the choice, "thing" / "group" / "scene" / "start", who made it: an object, a group's id or None)."""
        from . import build
        way, got = [], None
        ob = holder
        while ob is not None:
            got = self.memo.get(ob.name)
            if got is not None:
                break
            way.append(ob)
            c = CO.parse(ob.get(CO.CHOICE))
            if c is not None:
                got = (c, "thing", ob)
                break
            c = self.sets.get(ob.get(CO.IN_SET)) if CO.IN_SET in ob else None
            if c is not None:
                got = (c, "group", str(ob[CO.IN_SET]))
                break
            up = build.logical_parent(ob)
            if up is None:
                got = (self.scene, "scene", None) if self.scene is not None else (CO.of(ob.get(CO.START)), "start", None)
            ob = up
        for x in way:
            self.memo[x.name] = got
        return got

    def load(self, ld) -> tuple:
        """The same for the lifting gear of a load: its own choice, else the scene's."""
        c = CO.parse(ld.get(CO.CHOICE))
        if c is not None:
            return c, "thing", ld
        return (self.scene, "scene", None) if self.scene is not None else (CO.of(ld.get(CO.START)), "start", None)


def level_of(root) -> str:
    """The ready one a machine is ("" = a mix of its own), whoever chose it."""
    return Chosen(_scene_of(root)).of(root)[0].ready() if root is not None else "NEW"


def _scene_of(ob):
    return next(iter(ob.users_scene), None) or bpy.context.scene


def _parts(scene, root) -> tuple:
    """(the machine's parts, {name: role} of the rope, drum and sheaves the app draws for a crane)."""
    from . import lifting, lifting_rig, lifting_rope, logic
    obs = [ob for ob in logic.descendants(root) if ob.type == "MESH" and lifting_rig.TAG not in ob]      # (the slings are the load's)
    drawn: dict = {}
    crane = lifting.crane_of_root(scene, root)
    if crane is not None:
        have = {ob.name for ob in obs}
        for r in crane.rope_objects:
            ob = r.obj
            if ob is None or ob.type != "MESH":
                continue
            drawn[ob.name] = "ROPE" if ob.name.startswith((lifting_rope.ROPE, lifting_rope.COIL)) else \
                "RING" if ob.name.startswith(lifting_rope.DRUM) else "SHEAVE"
            if ob.name not in have:
                obs.append(ob)
    return obs, drawn


def parts_of(scene, root) -> list:
    """The parts of a machine; a crane's hoist rope, sheaves and drum the app draws belong to it."""
    return _parts(scene, root)[0]


def _clean(ob) -> bool:
    if CO.USED not in ob:
        return False
    for k in (*CO.PROPS, CO.VARY, CO.ROLE):
        if k in ob:
            del ob[k]
    ob.update_tag(refresh={"OBJECT"})
    return True


def _put(ob, v: dict) -> bool:
    """These numbers on the part (None = take that one off)."""
    changed = False
    for k, want in v.items():
        have = ob.get(k)
        if want is None:
            if have is not None:
                del ob[k]
                changed = True
        elif have is None or any(abs(x - y) > 1e-5 for x, y in zip(have, want)):
            ob[k] = want
            changed = True
    if changed:
        ob.update_tag(refresh={"OBJECT"})
    return changed


_FULL = CO.ready("WORN")


class _Much:
    """How much a part gets, for many parts of one refresh."""

    def __init__(self):
        self.curves: dict = {}
        self.alike: dict = {}                    # (choice, role) -> its numbers, when no part differs

    def of(self, ob, role: str, chosen: tuple, thing: str) -> dict:
        """The part's amounts and, when it follows the scene, how far it is off the scene's (``CO.VARY``)."""
        c, whose, _who = chosen
        if whose != "scene" and not c.differ:
            got = self.alike.get((c, role))
            if got is None:
                a = CO.amounts(role, c)
                got = self.alike[(c, role)] = {**CO.vectors(a), CO.VARY: None, "slide": a["slide"]}
            return dict(got)
        off = CO.vary(thing, ob.name)
        if whose == "scene":
            a = CO.amounts(role, _FULL)
            return {**CO.vectors(a), CO.VARY: off, "slide": a["slide"]}
        at = self.curves.get(c)
        if at is None:
            at = self.curves[c] = CO.curves(c)
        a = CO.amounts(role, c, off, at)
        return {**CO.vectors(a), CO.VARY: None, "slide": a["slide"]}


def _along(ob, slide: float, ways: dict) -> tuple:
    if slide <= 0.0:
        return (0.0, 0.0, 0.0)
    if ob.data.name not in ways:
        ways[ob.data.name] = long_way(ob.data)
    return tuple(float(x) * slide for x in ways[ob.data.name])


def _seats(scene, root, obs, drawn) -> list:
    """(part, {UP, AT}) for every part: where it sits in the machine as it was drawn."""
    from . import build, logic
    memo: dict = {}
    ways: dict = {}
    up = np.array([0.0, 1.0, 0.0] if logic.up_axis_of(root) == "Y" else [0.0, 0.0, 1.0])
    back = None
    seats = []
    for ob in obs:
        if ob.name in drawn or ob.get(build.PROP_KIND) != "part":
            if back is None:
                back = np.linalg.inv(np.array(logic.world(root)))
            M = back @ np.array(logic.world(ob))
        else:
            M = _drawn_place(ob, root, memo)
        way = up @ M[:3, :3]                                  # a height is ``way`` · point + ``z``
        z = float(up @ M[:3, 3])
        box = np.array([c[:] for c in ob.bound_box]) @ way + z
        seats.append((way, z, float(box.min()), float(box.max())))
    low = min((s[2] for s, ob in zip(seats, obs) if ob.name not in drawn), default=0.0)
    high = max((s[3] for s, ob in zip(seats, obs) if ob.name not in drawn), default=0.0)
    size = CO.dirt_scale(high - low)
    return [(ob, {CO.UP: tuple(float(x) for x in way), CO.AT: (z - low, lo - low, size)})
            for ob, (way, z, lo, _hi) in zip(obs, seats)]


def _amounts(scene, obs, drawn, chosen, thing: str, seats: dict | None = None, root=None) -> int:
    """The amounts on these parts (and where they sit, ``seats`` {name: numbers}), their materials ready for it. Returns how
    many changed."""
    from . import wear_areas
    layers = wear_areas.slots(root)
    memo = {}
    tree = None
    if any(sig.endswith("_F") for sig, _ in layers):
        from . import wear_finish
        tree = wear_finish.sources(parts_of(scene, root), root, memo)
    ordinary = False
    much, ways, mats, n = _Much(), {}, set(), 0
    for ob in obs:
        got = chosen(ob)
        ordinary |= not got[0].new
        local = False
        if layers or WA.ACTIVE in ob:
            local = wear_areas.write_part(ob, root, layers, memo, _role(ob, drawn), got[0], ways, tree)
        if not local and (got[0] == CO.NEW if got[1] == "scene" else got[0].new):
            n += _clean(ob)
            continue
        v = much.of(ob, _role(ob, drawn), got, thing)
        v[CO.ALONG] = _along(ob, v.pop("slide"), ways)
        if seats is not None:
            v.update(seats[ob.name])
        mats |= materials_on(ob)
        n += _put(ob, v)
    if mats:
        outer = node_group()
        if ordinary and outer.nodes.get("Area finishes only"):
            outer.nodes.clear()
            _build(outer)
    for mat in mats:
        ensure(mat)
    return n


def write(scene, root, obs, drawn, chosen=None) -> int:
    """The numbers on all parts of a machine. Returns how many changed."""
    chosen = chosen or Chosen(scene)
    ways = {ob.name: chosen.of(ob if ob.name not in drawn else root) for ob in obs}
    seats = None
    if WA.AREAS in root or any(not (c[0].new if c[1] != "scene" else c[0] == CO.NEW) for c in ways.values()):
        seats = {ob.name: v for ob, v in _seats(scene, root, obs, drawn)}
    return _amounts(scene, obs, drawn, lambda ob: ways[ob.name], root.name, seats, root)


def _again(scene, obs, chosen) -> int:
    """New amounts for parts that already know where they sit: a slider that is dragged."""
    from . import build
    by: dict = {}
    for ob in obs:
        root = build.model_root_of(ob)
        by.setdefault(root, []).append(ob)
    return sum(_amounts(scene, some, {}, chosen.of, r.name if r else "", root=r) for r, some in by.items())


def tidy(areas_changed=False) -> None:
    """The node out of every material that no worn part uses any more (it costs time to draw)."""
    numbers_group = bpy.data.node_groups.get(NUMBERS)
    if areas_changed or numbers_group is not None and WA.LAYOUT in numbers_group:
        from . import wear_areas
        wear_areas.sync_nodes()            # also when the last machine with an area has just been deleted
    wired = {m for m in bpy.data.materials if m.get(WIRED)}
    if not wired:
        return
    for ob in bpy.data.objects:
        if is_worn(ob):
            wired -= materials_on(ob)
            if not wired:
                return
    for m in wired:
        unwire(m)


def _under(scene, holder) -> tuple:
    """(the machine of a thing, its parts under that thing, all parts, the drawn ones' roles)."""
    from . import build, logic
    root = build.model_root_of(holder)
    if root is None:
        return None, [], [], {}
    if holder != root and holder.type == "MESH" and CO.AT in holder and holder.get(build.PROP_KIND) == "part":
        return root, [holder], [holder], {}          # (one part that knows where it sits: no walk over the machine)
    obs, drawn = _parts(scene, root)
    if holder == root:
        return root, obs, obs, drawn
    want = {ob.name for ob in logic.descendants(holder)} | {holder.name}
    return root, [ob for ob in obs if ob.name in want], obs, drawn


def is_workshop(ob):
    from . import maker_workshop
    from . import maker_workshop_things
    return ob.type == "MESH" and (maker_workshop_things.TAG in ob or str(ob.get(maker_workshop.TAG, "")).startswith("small "))


def _follow_part(scene, holder) -> int:
    """The parts under a thing as the choices say now; quick when they all know where they sit already."""
    if is_workshop(holder):
        return dress(scene, [holder])
    root, mine, obs, drawn = _under(scene, holder)
    if root is None:
        return 0
    if mine and all(CO.AT in ob for ob in mine):
        chosen = Chosen(scene)
        return _amounts(scene, mine, drawn, lambda ob: chosen.of(root if ob.name in drawn else ob), root.name, root=root)
    return write(scene, root, obs, drawn)


def set_choice(scene, holder, what) -> int:
    """``what`` (a ready one's key, a ``CO.Choice``; None = none of its own any more) for a thing: a part, a sub-assembly, a
    machine's top. Returns how many parts changed."""
    if what is None:
        if CO.CHOICE in holder:
            del holder[CO.CHOICE]
    else:
        holder[CO.CHOICE] = CO.pack(CO.of(what))
    n = _follow_part(scene, holder)
    if Chosen(scene).of(holder)[0].new:
        tidy()
    return n


def set_machine(scene, root, level: str) -> int:
    """A ready one for a whole machine (its top object): nothing in it keeps a choice of its own."""
    for ob in _parts(scene, root)[0]:
        if CO.CHOICE in ob:
            del ob[CO.CHOICE]
    return set_choice(scene, root, CO.clean(level))


def follow(scene, root) -> int:
    """Every part of the machine as the choices say: after new parts came (a reeved rope, a model update)."""
    obs, drawn = _parts(scene, root)
    return write(scene, root, obs, drawn)


def newcomers(scene, obs=None) -> int:
    """After an import or a sorting: parts that came into a scene that has a choice of its own get it (``obs``: only these
    can be new). Nothing to do, and nothing walked, in a scene without one."""
    if CO.parse(scene.get(CO.CHOICE)) is None:
        return 0
    from . import build
    chosen, roots, memo = Chosen(scene), {}, {}
    for ob in (build.iter_parts(scene) if obs is None else obs):
        if CO.USED in ob or ob.get(build.PROP_KIND) != "part" or ob.type != "MESH":
            continue
        got = chosen.of(ob)
        if got[0] == CO.NEW or got[1] != "scene" and got[0].new:
            continue
        root = build.model_root_of(ob, memo)
        if root is not None:
            roots[root.name] = root
    return sum(follow(scene, r) for r in roots.values())


def begins(holder) -> None:
    """A thing out of the app's libraries: "Nearly new" while nobody chose anything for it, its group or the scene."""
    holder[CO.START] = "NEARLY"


# ---- the whole scene

def shown(scene) -> bool:
    at = scene.get(CO.S_MORE)
    return at is None or at[2] < 0.5


def _scene_numbers(scene, show: bool) -> None:
    c = CO.parse(scene.get(CO.CHOICE))
    if c is None and show:
        gone = [k for k in (CO.S_USED, CO.S_EDGE, CO.S_RUST, CO.S_MORE) if k in scene]
        for k in gone:
            del scene[k]
    else:
        for k, v in CO.scene_vectors(c, show).items():
            scene[k] = v
    scene.update_tag(refresh={"TIME"})             # (the lightest that reaches the renderers: half of a plain tag's time)


def show(scene, on: bool) -> None:
    """The scene's tick: off = everything brand new, every choice stays."""
    _scene_numbers(scene, bool(on))


def set_scene(scene, what) -> int:
    """The whole scene (``what`` as in ``set_choice``): every machine and part without a choice of its own or of its group. Only
    the first time writes them; after that a slider writes four things on the scene."""
    was = CO.parse(scene.get(CO.CHOICE))
    now = None if what is None else CO.of(what)
    if now is None:
        if CO.CHOICE in scene:
            del scene[CO.CHOICE]
    else:
        scene[CO.CHOICE] = CO.pack(now)
    _scene_numbers(scene, shown(scene))

    def carried(c):                              # do the parts that follow carry numbers?
        return c is not None and c != CO.NEW
    if was is not None and now is not None and carried(was) == carried(now):
        numbers_group = bpy.data.node_groups.get(NUMBERS)
        if numbers_group is None or WA.LAYOUT not in numbers_group:
            return 0
        # Only machines with areas need new relative targets. Other parts still read the scene directly.
        from . import build
        return sum(follow(scene, r) for r in build.model_roots(scene) if WA.AREAS in r)
    n = refresh(scene)
    tidy()
    return n


def refresh(scene, roots=None) -> int:
    """Every machine (or these) and the lifting gear as the choices say now."""
    from . import build, lifting
    n = sum(follow(scene, r) for r in (build.model_roots(scene) if roots is None else roots))
    if roots is None:
        n += sum(follow_gear(scene, ld) for ld in lifting.plan(scene).loads)
        n += dress(scene, (ob for ob in scene.objects if is_workshop(ob)))
    return n


# ---- the user's own groups

def make_set(scene, things, name: str = "") -> str:
    """A group of these things (a thing is in one group at a time); its id. It takes no choice yet."""
    sets = sets_of(scene)
    k = next(str(i) for i in range(1, len(sets) + 2) if str(i) not in sets)
    names = {v["name"] for v in sets.values()}
    name = name.strip() or "Group"
    sets[k] = {"name": next(x for x in (name, *(f"{name} {i}" for i in range(2, len(names) + 3))) if x not in names), "c": ""}
    _store_sets(scene, sets)
    was = {str(ob.get(CO.IN_SET, "")) for ob in things}
    for ob in things:
        ob[CO.IN_SET] = k
    if any(sets.get(x, {}).get("c") for x in was):               # (they leave a group that had a choice)
        _follow_all(scene, things)
    return k


def members(scene, k: str) -> list:
    return [ob for ob in scene.objects if ob.get(CO.IN_SET) == k]


def _follow_all(scene, things) -> int:
    n = sum(_follow_part(scene, ob) for ob in things)
    return n


def set_group(scene, k: str, what) -> int:
    """A choice for one of the user's own groups."""
    sets = sets_of(scene)
    if k not in sets:
        return 0
    c = None if what is None else CO.of(what)
    sets[k]["c"] = "" if c is None else CO.pack(c)
    _store_sets(scene, sets)
    n = _follow_all(scene, members(scene, k))
    if c is None or c.new:
        tidy()
    return n


def rename_set(scene, k: str, name: str) -> None:
    sets = sets_of(scene)
    if k in sets and name.strip():
        sets[k]["name"] = name.strip()
        _store_sets(scene, sets)


def drop_set(scene, k: str) -> int:
    """The group is gone, its things stay and follow what is above them again."""
    things = members(scene, k)
    for ob in things:
        del ob[CO.IN_SET]
    sets = sets_of(scene)
    sets.pop(k, None)
    _store_sets(scene, sets)
    n = _follow_all(scene, things)
    tidy()
    return n


def clear_inside(scene, kind: str, holder) -> int:
    """No single choices any more under what the panel is about ("ob", "set", "load", "scene"): how many went."""
    from . import build, logic
    if kind == "load":
        return 0
    if kind == "scene":
        tops = list(build.model_roots(scene)) + [ob for ob in scene.objects if is_workshop(ob)]
    else:
        tops = [holder] if kind == "ob" else members(scene, holder)
    n, tree = 0, logic.Tree(scene)
    for top in tops:
        for ob in ([] if kind == "ob" else [top]) + tree.descendants(top):
            if CO.CHOICE in ob:
                del ob[CO.CHOICE]
                n += 1
    if kind == "scene":
        sets = sets_of(scene)
        for v in sets.values():
            n += bool(v["c"])
            v["c"] = ""
        _store_sets(scene, sets)
        from . import lifting
        for ld in lifting.plan(scene).loads:
            if CO.CHOICE in ld:
                del ld[CO.CHOICE]
                n += 1
    if n:
        if kind == "scene":
            refresh(scene)
        else:
            _follow_all(scene, tops)
        tidy()
    return n


# ---- things that are no part of a model

def dress(scene, obs, role: str = "THING", chosen: tuple | None = None, thing: str = "") -> int:
    """The numbers on things the app drew itself (lifting gear; tasks/0921/WEAR-API.md): each stands on its own lowest spot, up
    is up as it is now. ``chosen``: whose choice (``Chosen.of``'s answer; without it their own, their group's, the scene's)."""
    from . import logic
    who = Chosen(scene)
    n = 0
    for ob in obs:
        if ob is None or ob.type != "MESH":
            continue
        got = chosen or who.of(ob)
        if got[0].new and got[1] != "scene" or got[0] == CO.NEW:
            n += _clean(ob)
            continue
        if ob.get(CO.ROLE) != role:
            ob[CO.ROLE] = role
        M = np.array(logic.world(ob))
        way = M[2, :3]
        box = np.array([c[:] for c in ob.bound_box]) @ way
        size = CO.dirt_scale(float(box.max() - box.min()))
        seat = {CO.UP: tuple(float(x) for x in way), CO.AT: (-float(box.min()), 0.0, size)}
        n += _amounts(scene, [ob], {}, lambda o: got, thing or ob.name, {ob.name: seat})
    return n


def _gear_role(ob):
    from . import close_up
    # The approved close-up paintings need the polish channel, even on steel beams.
    if ob.type == "MESH" and any(str(r["r"].get("f", "")).startswith("gear_beams.") for r in close_up.marks(ob.data)):
        return "GEAR"
    return CO.gear_role(ob.name, _mid(ob))


def follow_gear(scene, ld) -> int:
    """The slings, shackles, hooks and spreader drawn for a load as its choice says."""
    got = Chosen(scene).load(ld)
    return sum(dress(scene, [ob], _gear_role(ob), got, f"gear {ld.name}") for ob in gear_of(scene, ld))


def gear_of(scene, ld) -> list:
    """What the app drew to lift this load: on one hook, and in a lift with several cranes."""
    from . import lifting_multi, lifting_multi_gear, lifting_multi_sets
    out = [r.obj for r in ld.rig_objects if r.obj is not None]
    for it in lifting_multi.lifts(scene):
        if it.load == ld.name:
            out += lifting_multi_gear.objects(it) + [ob for body in lifting_multi_sets.spreader_objects(scene, it) for ob in body]
    return out


def _mid(ob) -> str:
    mat = ob.material_slots[0].material if ob.material_slots else None
    return str(mat.get("fr_material", "")) if mat is not None else ""


def set_gear(scene, ld, what) -> int:
    """A choice for the lifting gear of a load; it stays when the gear is drawn again."""
    if what is None:
        if CO.CHOICE in ld:
            del ld[CO.CHOICE]
    else:
        ld[CO.CHOICE] = CO.pack(CO.of(what))
    n = follow_gear(scene, ld)
    if Chosen(scene).load(ld)[0].new:
        tidy()
    return n


def carry_over(old, new) -> None:
    """A model update: a part keeps the choice made for it and the group it is in."""
    if old == new:
        return
    for k in (CO.CHOICE, CO.IN_SET, CO.START, WA.AREAS, WA.MARKS):
        if k in old:
            new[k] = old[k]


# ---------------------------------------------------------------------------------------------------------------------
# the 3D page (``web3d.py``): no shader there – the look under the wear, and an even tone

def before(sock):
    """What feeds a shader's input under the wear: (the output linked there or None, the input that holds the value)."""
    if not sock.is_linked:
        return None, sock
    link = sock.links[0]
    n = link.from_node
    if n.name != NODE or n.bl_idname != "ShaderNodeGroup":
        return link.from_socket, sock
    src = n.inputs[link.from_socket.name]
    if not src.is_linked or (src.name == "Normal" and src.links[0].from_node.type == "NEW_GEOMETRY"):
        return None, src
    return src.links[0].from_socket, src


def web_tone(ob) -> tuple | None:
    """A worn part's even tone (``CO.average``), None for any other."""
    if not is_worn(ob):
        return None
    scene = _scene_of(ob)
    if not shown(scene):
        return None
    v = [*ob.get(CO.USED), *ob.get(CO.EDGE, (0.0,) * 3), *ob.get(CO.RUST, (0.0,) * 3)]
    a = dict(zip(("fade", "dirt", "dust", "edge", "scrape", "polish", "rust", "streak", "grease"), v))
    at = ob.get(CO.AT, (0.0, 0.0, 1.0))
    if CO.VARY in ob:                               # it follows the scene: times the scene's own numbers
        c = CO.of(scene.get(CO.CHOICE))
        now, off = CO.curves(c), ob[CO.VARY]
        a = {k: CO.much(x, now[k] * (1.0 + c.differ * off[CO.DIFFERS[k]])) for k, x in a.items()}
    a["dirt"] *= max(0.0, min(1.0, (CO.DIRT_TOP + 0.4 - at[1] * at[2]) / CO.DIRT_TOP))      # none high up
    return CO.average(a)


def web_material(mat: dict, tone: tuple) -> dict:
    """The page's material in that tone (a copy)."""
    import copy
    brown, pale, metal, dull = tone
    out = copy.deepcopy(mat)
    pbr = out["pbrMetallicRoughness"]
    c = list(pbr.get("baseColorFactor", (1.0, 1.0, 1.0, 1.0)))
    earth, chalk = _lin((0.40, 0.32, 0.25)), _lin(CHALK)
    # a factor on a picture can only darken: there the chalk is left out
    c[:3] = [min(1.0, (x * (1 - pale) + chalk[k] * pale) * (1 - brown) + earth[k] * brown) if "baseColorTexture" not in pbr
             else x * (1 - brown + earth[k] * brown) for k, x in enumerate(c[:3])]
    pbr["baseColorFactor"] = c
    pbr["metallicFactor"] = float(pbr.get("metallicFactor", 1.0)) * metal
    if "metallicRoughnessTexture" not in pbr:
        r = float(pbr.get("roughnessFactor", 1.0))
        pbr["roughnessFactor"] = r + (0.85 - r) * dull if r < 0.85 else r
    coat = out.get("extensions", {}).get("KHR_materials_clearcoat")
    if coat is not None:
        coat["clearcoatFactor"] = float(coat["clearcoatFactor"]) * (1.0 - 0.9 * dull)
    return out
