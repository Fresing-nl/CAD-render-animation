"""Close wear on the selected surface. Lengths in metres in the part's CAD axes, no UVs."""

from __future__ import annotations

import re

import numpy as np
from mathutils.kdtree import KDTree

from ..core import wear_areas as WA
from . import build, condition

FIXINGS = 8
_SOURCE = re.compile(r"\b(bolt|rivet|nut|screw|washer|weld|seam|klinknagel|bout|schraube)", re.I)


def _name(ob):
    return str(ob.get(build.PROP_NAME) or ob.name).replace("_", " ")


def sources(obs, root, memo):
    """Nearby heads and seams, including ones outside a selected panel. One index per pass."""
    points = []
    for ob in obs:
        if not _SOURCE.search(_name(ob)):
            continue
        place = condition._drawn_place(ob, root, memo)
        corners = np.array(ob.bound_box)
        centre = corners.mean(axis=0)
        extent = np.ptp(corners, axis=0)
        # A long seam can shed water at more than one low point.
        n = min(7, 1 + int(max(extent) / .07))
        axis = np.argmax(extent)
        for k in range(n):
            pos = centre.copy()
            pos[axis] += extent[axis] * ((k + .5) / n - .5)
            points.append(place[:3, :3] @ pos + place[:3, 3])
    if not points:
        return None
    tree = KDTree(len(points))
    for j, p in enumerate(points):
        tree.insert(p, j)
    tree.balance()
    return tree


def placement(ob, role, place, ways, tree):
    """Motion wins over shape. Without a joint use a wheel's thin axis or a slide's long axis."""
    box = np.array(ob.bound_box)
    centre = box.mean(axis=0)
    extent = np.ptp(box, axis=0)
    turned = role in ("SHEAVE", "RING") or bool(re.search(r"\b(gear|wheel|sprocket|pulley|roller)\b", _name(ob), re.I))
    axis = np.eye(3)[extent.argmin()] if turned else condition._along(ob, 1., ways)
    pivot = centre
    parent = ob.parent
    while parent is not None and not parent.get(build.PROP_ROOT):
        if parent.get(build.PROP_KIND) == "joint":
            relative = ob.matrix_world.inverted_safe() @ parent.matrix_world
            axis = tuple(relative.col[2].xyz.normalized())
            pivot = tuple(relative.translation)
            drivers = parent.animation_data.drivers if parent.animation_data else ()
            turned = any(d.data_path == "rotation_euler" for d in drivers)
            break
        parent = parent.parent
    name = _name(ob).lower()
    seam = bool(_SOURCE.search(name))
    dig = any(word in name for word in ("bucket", "tooth", "lip", "track shoe", "track pad"))
    if dig and not turned:
        axis = (0., 1., 0.) if "track" not in name else (1., 0., 0.)
    contact = role in ("ROD", "SLIDE", "ROPE", "TREAD", "HOOK", "JOINT", "SHEAVE") or turned or dig
    data = {"axis": axis, "pivot": pivot, "work": (float(turned), 2. if dig else float(contact), float(seam))}
    if tree:
        world = place[:3, :3] @ centre + place[:3, 3]
        i = 0
        for p, _, _ in tree.find_n(world, 2 * FIXINGS):
            local = place[:3, :3].T @ (np.array(p) - place[:3, 3])
            if np.all(np.abs(local - centre) <= extent / 2 + .035):
                data["head" + str(i)] = tuple(local)
                i += 1
                if i == FIXINGS:
                    break
    return {WA.PREFIX + k: v for k, v in data.items()}


def finish(b, w, base, p, up, face, rim, low, ground, big, mid, fine, inputs, lines):
    """A broken coat, a rough oxide layer and deposits. Use the existing edge rays just once."""
    from .wear_areas import _split
    m, vm, lin = b.math, b.vmath, condition._lin
    col, met, rough, normal, coat = base

    def mul(*args):
        v = args[0]
        for x in args[1:]:
            v = m("MULTIPLY", v, x)
        return v

    def add(*args):
        v = args[0]
        for x in args[1:]:
            v = m("ADD", v, x)
        return v

    def soft(x, lo, hi):
        return b.map(x, lo, hi, 0., 1.)

    def inv(x):
        return m("SUBTRACT", 1., x)

    def peak(a, c):
        return m("MAXIMUM", a, c)

    def tint(x, c, d):
        return b.mix("RGBA", x, lin(c), lin(d))

    def lay(amount, colour, metal, r):
        nonlocal col, met, rough, coat
        col = b.mix("RGBA", amount, col, colour)
        met = b.mix("FLOAT", amount, met, metal)
        rough = b.mix("FLOAT", amount, rough, r)
        coat = mul(coat, inv(m("MINIMUM", amount, 1.)))

    def attr(key):
        return condition._own(b, WA.PREFIX + key)

    turned, contact, seam = _split(b, attr("work"))
    here, axis = b.coord(), attr("axis")
    rel = vm("SUBTRACT", here, attr("pivot"))
    radial = vm("CROSS_PRODUCT", axis, rel)
    tangent = vm("NORMALIZE", radial)
    travel = vm("ADD", vm("SCALE", axis, scale=inv(turned)), vm("SCALE", tangent, scale=turned))
    # Cylindrical coordinates keep circumferential scoring continuous across a full revolution.
    arc = vm("ADD", vm("SCALE", (1., 0., 0.), scale=vm("LENGTH", radial)),
             vm("SCALE", (0., 1., 0.), scale=vm("DOT_PRODUCT", axis, rel)))
    mid = b.noise(p, 21., 3.)
    fine = b.noise(p, 127., 3.)
    grain = b.noise(p, 615., 2.)
    grooves = b.mix("FLOAT", turned, lines(travel, 480., 4., 37., p), b.noise(arc, 590., 2.))
    upward = soft(face, -.25, .92)
    vertical = soft(m("ABSOLUTE", face), .8, .28)
    rusts = inputs["Rusts"]
    painted = mul(inputs["Paint"], rusts)
    metal = peak(rusts, soft(inputs["Metallic"], .25, .65))
    field = add(mul(.38, big), mul(.32, mid), mul(.22, fine), mul(.08, grain))
    exposed = peak(rim, mul(seam, .42))
    dig = soft(contact, 1., 2.)
    contact = m("MINIMUM", contact, 1.)
    worn = add(field, mul(.21, exposed), mul(.19, low))
    # Top coat chalks first. A thin red-brown primer lip remains round a deeper cut.
    bleached = mul(w["sun"], painted, add(.22, mul(.78, upward)), soft(big, .22, .58))
    lay(bleached, b.mix("RGBA", .34, col, lin((.87, .86, .8))), 0., .86)
    cut = mul(w["chips"], painted, peak(exposed, soft(field, .59, .62)), soft(fine, .32, .49))
    score = mul(w["scores"], metal, soft(grooves, .575, .63), soft(mid, .38, .56))
    damage = peak(cut, score)
    primer = mul(painted, soft(damage, .12, .23))
    bare = soft(damage, .21, .3)
    lay(primer, tint(fine, (.30, .13, .08), (.62, .34, .18)), .02, .72)
    lay(bare, tint(grain, (.42, .44, .45), (.8, .8, .77)), .91, .32)

    # Bloom, raised islands and deep scale have different footprints and heights.
    ochre = tint(soft(fine, .29, .7), (.34, .12, .036), (.83, .405, .099))
    bloom = mul(w["oxide"], rusts, soft(add(worn, mul(.15, damage)), .55, .595))
    lay(bloom, ochre, .14, .74)
    dome = soft(add(fine, mul(grain, .24)), .68, .80)
    lifted = mul(w["blisters"], painted, soft(worn, .55, .59), dome)
    lay(mul(lifted, .72), ochre, .01, .81)
    scale = mul(w["pits"], rusts, soft(add(worn, mul(.16, grain)), .65, .674))
    hole = soft(add(grain, mul(fine, .32)), .72, .81)
    crust = tint(soft(add(fine, mul(grain, .52)), .59, .92), (.12, .065, .049), (.55, .235, .084))
    lay(scale, b.mix("RGBA", hole, crust, lin((.085, .05, .035))), 0., .94)

    # Stains start at a real head or seam and thin as they run down the face.
    streaks = lines(up, 235., 3., 7., p)
    run = 0.
    for j in range(FIXINGS):
        head = attr("head" + str(j))
        delta = vm("SUBTRACT", head, here)
        down = vm("DOT_PRODUCT", delta, up)
        across = vm("LENGTH", vm("CROSS_PRODUCT", delta, up))
        run = peak(run, mul(head.node.outputs["Alpha"], soft(down, -.002, .005), soft(down, .23, .008),
                           soft(add(across, mul(.013, mid)), .026, .012)))
    trail = mul(w["drips"], rusts, vertical, run, soft(streaks, .29, .56))
    lay(trail, tint(fine, (.34, .11, .03), (.68, .31, .073)), 0., .71)
    salt = mul(w["saltline"], soft(add(fine, mul(mid, .48)), .61, .82))
    weed = mul(w["slime"], soft(field, .465, .56))
    lay(weed, tint(fine, (.043, .075, .021), (.35, .39, .105)), 0., .36)
    lay(salt, tint(grain, (.63, .59, .45), (.96, .95, .88)), 0., .91)

    # Water darkens packed mud, while dust dries on its rim. Oil pools in working recesses.
    near = peak(soft(ground, 1.3, .04), dig)
    mud = mul(w["earth"], near, soft(add(field, mul(.12, near), mul(.08, dig)), .67, .706))
    wet = soft(mid, .44, .61)
    lay(mud, tint(wet, (.55, .43, .30), (.18, .116, .068)), 0., b.mix("FLOAT", wet, .97, .28))
    oily = mul(w["oil"], peak(contact, mul(.38, exposed)), soft(mid, .39, .64))
    lay(oily, tint(fine, (.038, .029, .022), (.18, .139, .075)), .04, .21)
    # Running faces wipe through even old deposits.
    working = peak(mul(contact, soft(grooves, .4, .66)), mul(peak(contact, seam), rim))
    rub = mul(w["rub"], metal, working, soft(mid, .28, .53))
    nick = mul(rim, soft(fine, .48, .54), metal, peak(w["chips"], w["scores"]))
    lay(nick, lin((.69, .68, .64)), .85, .38)
    lay(rub, tint(grooves, (.53, .54, .54), (.88, .87, .84)), .94, .22)

    # Bump height is evaluated three times in Cycles. Keep the bevel rays and the
    # search under bolts off that path. Height is in mm, including a recessed paint step.
    # Do not feed the edge rays into the derivatives via the coloured masks.
    island = soft(add(fine, mul(grain, .24)), .58, .72)
    height = add(mul(-.21, soft(fine, .42, .53), w["chips"], painted),
                 mul(-.085, score), mul(.55, w["blisters"], painted, dome, soft(field, .49, .56)),
                 mul(w["pits"], rusts, island, add(mul(.82, grain), mul(-1.35, hole))),
                 mul(.37, salt), mul(.48, weed, fine), mul(1.7, mud, fine), mul(.08, w["oxide"], rusts, grain))
    bump = b.node("ShaderNodeBump", Strength=.82, Distance=.001)
    b.put(bump.inputs["Height"], height)
    b.put(bump.inputs["Normal"], normal)
    pick = b.node("ShaderNodeMix")
    pick.data_type = "VECTOR"
    b.put(pick.inputs[0], m("GREATER_THAN", add(*[w[k] for k in WA.FINISHES]), 0.))
    b.put(pick.inputs[4], normal)
    b.put(pick.inputs[5], bump.outputs["Normal"])
    return col, met, rough, pick.outputs[1], coat
