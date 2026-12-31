"""Port fittings for 1018g5. draw has the signature of building_draw.draw.

1018t calls dress after choosing the level. The small wrapper also lets the
1018c base used by this branch render the same buildings independently.
"""

from dataclasses import replace

import numpy as np

from .. import building as B
from .. import building_shape as S
from . import BLOCK, FULL, LIGHT, STEP, WHAT, Pack, single
from . import g5_fronts, g5_tank, looks

KINDS = {"sheet_depot": "industry", "quay_office": "office", "liquid_store": "silo"}


def draw(b, level=FULL):
    """Draw the ordinary building and its port fittings, without editing the recipe."""
    from .. import building_draw as D

    d = D.draw(b, level)
    if any(put.key[0].startswith("g5/") for put in d.puts):
        return d
    return dress(b, d)


def _without(pack, what):
    """Filter faces and their corner data together. Shared packs stay immutable."""
    faces = pack.tag % STEP != WHAT[what]
    corners = np.repeat(faces, pack.N)
    data = {}
    for key in pack.KEYS:
        values = getattr(pack, key)
        keep = corners if key in ("V", "UV", "D", "P") else faces
        data[key] = None if values is None else values[keep]
    return Pack(pack.looks, **data)


def _standard_parts(b, d):
    mesh, puts = d.mesh, list(d.puts)
    # Continuous apron instead of individual garden paths to the loading bays.
    if b.plot.get("fence") == "none" and "plot" in d.slots:
        mesh = _without(mesh, "path")
    if b.style == "quay_office" and g5_fronts.working_rail(b):
        p = b.parts[0]
        slots = {q.slot(p.id, i) for i in range(len(p.walls))
                 for q in B.openings(b, p, i) if q.letter == "B" and q.storey == 1}
        for i, piece in enumerate(puts):
            if piece.key[0] == "balcony" and d.slots[piece.tag//STEP] in slots:
                puts[i] = replace(piece, key=("g5/platform", *piece.key), pack=_without(piece.pack, "rail"))
    if b.style == "liquid_store" and b.parts[0].body == "round" and g5_tank.standard_cover(b):
        # The round cover replaces only the automatic service marker.
        slots = {q.slot("main", i) for i in range(len(b.parts[0].walls))
                 for q in B.openings(b, b.parts[0], i) if q.letter == "X"}
        puts = [x for x in puts if x.key[0] != "door" or d.slots[x.tag//STEP] not in slots]
    return replace(d, mesh=mesh, puts=puts)


def dress(b, d):
    """Attach shared pieces at their actual slots, reducing detail as a unit."""
    from .. import building_draw as D

    if KINDS.get(b.style) != b.kind:
        return d
    p = b.parts[0]
    if p.taper != 1:
        return d
    base = _standard_parts(b, d)
    free = D.MOST[d.level] - base.triangles()
    for level in range(min(FULL, d.level), BLOCK - 1, -1):
        slots, puts = list(d.slots), []

        def put(name, slot, at, direction, *args):
            key, piece = single(name, *args, level=level)
            if piece.said:
                d.said.update(piece.said)
            pack = piece.shared
            if not len(pack.N):
                return
            if slot not in slots:
                slots.append(slot)
            choices = [looks.choice(field, b.looks.get(word[1:-1], "steel grey") if word.startswith("{") else word)
                       for field, word in pack.looks]
            puts.append(D.Put(key, pack, choices, at, direction, tag=slots.index(slot)*STEP,
                              own=B.place_number(B.number_of(b), slot)))

        if b.style == "liquid_store":
            if p.body == "round":
                g5_tank.fit(b, p, put)
        else:
            if b.style == "quay_office" and level == LIGHT:
                slots_of_doors = {q.slot(p.id, i) for i in range(len(p.walls))
                                  for q in B.openings(b, p, i) if q.letter == "D"}
                g5_fronts.seals(d, slots_of_doors, put)
            for i, edge in enumerate(B.wall_edges(p)):
                if p.walls[i].role in ("joint", "party", "yard"):
                    continue
                openings = B.openings(b, p, i)
                along = S.direction(edge)

                def wall(name, *args, q=None):
                    slot = q.slot(p.id, i) if q else f"{p.id}/{i}"
                    put(name, slot, (*edge[0], 0), along, *args)

                if b.style == "sheet_depot":
                    g5_fronts.depot(b, p, i, edge, openings, wall)
                else:
                    g5_fronts.office(b, p, i, edge, openings, wall)
        if sum(x.pack.triangles() for x in puts) <= free:
            if level == BLOCK and d.level > BLOCK:
                return d  # retain standard rail and access door when no fitting fits
            return replace(base, slots=slots, puts=base.puts+puts)
    return d


PIECES = {"building/" + style: dress for style in KINDS}
