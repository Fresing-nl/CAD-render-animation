"""Front pressing, engine side. A recessed centre with folded side returns."""
from dataclasses import replace

import numpy as np

from .. import kit
from ._bay import layout
from ._front import Assembly, finish, groups


def recessed(parts, wall):
    """Press the dark joint backing and lining inward behind the new wall.

    Move both faces together. Retaining the mesh here keeps a continuous return
    between the centre of the scuttle and the corner posts at the doors.
    """
    x, _, z = wall.at
    plane = x + wall.says["carrier"]

    def inset(p):
        if p.name == "BUMPER BACK":
            # A closed nose has a second joint backing on the frame. Leave
            # room for the back of the lamp plug and the guard end plates.
            V = p.V.copy()
            V[:, 0] -= np.maximum(V[:, 0] - (plane-.148), 0) * .96
            return kit.true_sides(replace(p, V=V))
        if p.name == "HATCH":
            # The deep top return on a shallow hatch would sweep backwards
            # through the wiper mechanism. Shorten its hidden lip in the bay.
            a, b, c = p.V.T
            fade = np.clip((wall.wide/2 + .05 - abs(b))/.06, 0, 1)
            fade *= np.clip((c-z-.27)/.10, 0, 1)
            V = p.V.copy()
            V[:, 0] += fade * np.maximum(plane+.072-a, 0) * .98
            return kit.true_sides(replace(p, V=V)) if not np.array_equal(p.V, V) else p
        if p.name not in ("JOINT BACK", "INNER SHELL") or p.V[:, 2].max() < z:
            return p
        a, b, c = p.V.T
        fade = np.clip((wall.wide/2 - abs(b))/.18, 0, 1)
        fade *= np.clip((z+wall.high+.08-c)/.09, 0, 1) * np.clip((c-z+.32)/.10, 0, 1)
        # Keep the two sheets apart, including the little folded backs.
        stop = plane - (.040 if p.name == "JOINT BACK" else .049)
        V = p.V.copy()
        V[:, 0] -= fade * np.maximum(a-stop, 0) * .975
        return kit.true_sides(replace(p, V=V)) if not np.array_equal(p.V, V) else p
    result = []
    for p in parts:
        if p.name == "ENGINE SHIELD" and abs(p.V[:, 1].mean()) < .36:
            continue  # the light trap around the intake is now the four-sided duct
        if p.name == "BUMPER BACK":
            # Keep the backing under the corner lamps but open it across the core.
            # Cut the solid, including the returns on both cut edges.
            sheet = kit.manifold(p)
            sides = sheet.trim_by_plane((0, 1, 0), .33) + sheet.trim_by_plane((0, -1, 0), .33)
            if sides.is_empty():
                continue
            p = kit.solid(p.name, p.mat, sides, node=p.node)
        result.append(inset(p))
    return result


def make(v, grade):
    a = Assembly()
    x, w, h = v.carrier, v.wide / 2 - .105, v.high
    electric, site, old, _, _ = v.bay
    fill, header, oil, (y, z, width, height), _ = layout(v.bay, v.hand)
    apertures = [kit.rect(y-width/2+.009, z+v.sill-height/2+.009,
                          y+width/2-.009, z+v.sill+height/2-.009, .012)]
    if not old:
        # The bottom of each frame pocket stays open so the cab can tip off it.
        b = .67 if site else max(-.65, fill[0])
        apertures.append(kit.rect(b-.205, -.06, b+.205, .213+v.sill, .012))
        for (b, z), width in [(header, .23), (oil or (.715, .115), .30)]:
            apertures.append(kit.rect(b-width/2, -.08, b+width/2, z+.091+v.sill, .012))
    mat = "frame_grey" if v.finish == "usual" else finish(v, grade)
    a.parts.append(kit.plate("BULKHEAD PRESSING", mat, kit.rect(-w, 0, w, h, .025),
                             kit.FRONT, x-.003, x, holes=apertures))
    for side in (-1, 1):
        # Boxed outer posts and their returns. The field between them takes
        # the bolt-on items. The back is fluted to stiffen the pressing.
        post = min(.953, w-.025)
        a.box("EDGE SEAL", "seal", (x+.004, side*post, h/2), (.018, .021, h-.04), .007)
        a.box("SCUTTLE POST", "chassis", (x+.003, side*(post-.034), h/2), (.017, .045, h-.055), .006)
        for z in np.arange(.08, h-.045, .149):
            a.bolt((x+.0115, side*(post-.034), z))
        for i in range(2 + grade):
            y = side * (.19 - i * .047)
            a.box("PRESSED FLUTE", "chassis", (x-.009, y, h/2), (.012, .032, h-.085), .006)
        a.box("RETURN FLANGE", "steel", (x-.011, side*.89, h/2), (.018, .006, h-.01))
        for z in np.arange(.04, h-.02, .115):
            a.boss("SPOT WELD", "steel", (x, side*.886, z), .005, .001, 10)
    # Insulation and stand-offs face aft, clear of the service carrier.
    panel = min(.35, h-.06)
    z = min(h - panel/2 - .02, max(panel/2+.02, v.floor))
    a.box("ACOUSTIC MAT" if electric else "HEAT MAT", "bellows", (x-.009, 0, z), (.012, .86, panel), .006)
    a.box("SPLASH SHIELD" if electric else "HEAT SHIELD", "chassis" if electric else "alu", (x-.020, 0, z), (.002, .84, panel-.01))
    for y in np.arange(-.36, .37, .09):
        a.box("SHIELD SWAGE", "alu", (x-.023, y, z), (.004, .022, panel-.08), .002)
    for side in (-1, 1):
        for dz in (-1, 1):
            a.boss("SHIELD BUTTON", "zinc", (x-.027, side*.39, z+dz*(panel/2-.025)), .012, .012)
        y = side * .506
        a.boss("COLUMN BOOT" if side == v.hand else "HARNESS GLAND", "rubber", (x-.026, y, z), .049, .023)
        a.boss("BULKHEAD FERRULE", "steel", (x-.031, y, z), .023, .005)
    return a.model()


MODULES = tuple(replace(m, version=2) for m in groups("behind_engine_wall", make, ("wall", "floor", "carrier", "hand", "bay", "sill")))
