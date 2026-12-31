"""A single painted daymark and a glazed light with an outside gallery. No simulated signal."""
import math

from .. import building as B
from .. import building_shape as S
from .g4_parts import Detail

IRON = ("frame", "{rail}")
FRAME = ("frame", "{frame}")


def lighthouse(b, d):
    shaft, lamp = b.parts[0], B.part(b, "lantern")
    if b.kind != "lighthouse" or not lamp or lamp.on != shaft.id or lamp.body != "round":
        return
    m = Detail(b, d)
    c = S.centre(lamp.outline)
    r = math.dist(c, lamp.outline[0])
    deck, cap = lamp.base, B.eaves(lamp)
    glass = cap - 2.5
    gallery = r + 1.4
    if glass < deck or r < 1:
        return
    peak = max(v[2] for face in B.roof_faces(lamp) for v in face.points)
    if m.block:
        # Keep the original walls on supplied outlines. The gallery closes the shaft.
        m.omit(lambda slot, what: slot.split("/")[0] == lamp.id or
               (shaft.body == "round" and slot.split("/")[0] == shaft.id))
        m.mark(lamp.id, "glass")
        m.lathe([(r, deck), (r, cap)], ("glass", "dark"), c, len(lamp.outline), False, (False, False))
        m.mark(lamp.id, "roof")
        m.lathe([(r, cap), (0, peak)], ("roof", "{roof}"), c, len(lamp.outline), False)
    else:
        _drum(m, lamp, c, r, deck, cap, glass)
        m.mark(lamp.id, "roof")
        m.lathe([(r+.15, cap-.07), (r+.15, cap+.014), (0, peak+.025)],
                ("roof", "{roof}"), c, 12, False, (True, False))
    if shaft.body == "round":
        # Stop between the openings, leaving the jambs and their reveals clear.
        m.mark(shaft.id, "band")
        lo, hi = deck*.40, deck*.64
        def size(h):
            return math.dist(c, B.rings_at(shaft, h)[0][0])
        if m.block:
            for a, end, look in ((0, lo, "{wall}"), (lo, hi, "{trim}"), (hi, deck, "{wall}")):
                m.mark(shaft.id, "band" if look == "{trim}" else "wall")
                m.lathe([(size(a), a), (size(end), end)], ("wall", look), c, len(shaft.outline), caps=(False, False))
        elif any(o.z1 > lo and o.z0 < hi for i in range(len(shaft.walls)) for o in B.openings(b, shaft, i)):
            # Apply the stripe on the taper itself, split at each landing light.
            from .shell import cells
            for i, edge in enumerate(B.wall_edges(shaft)):
                n = S.length(edge)
                cuts = [(o.u0-.045, o.u1+.045, o.z0-.05, o.z1+.05) for o in B.openings(b, shaft, i)]
                def point(u, z):
                    shrink = B.shrink(shaft, z)
                    return tuple(c[k] + (edge[0][k]+u*S.direction(edge)[k]-c[k])*shrink
                                 + .009*S.outward(edge)[k] for k in (0, 1)) + (z,)
                for q in cells([(0, lo), (n, lo), (n, hi), (0, hi)], cuts, []):
                    m.face([point(u, z) for u, z in q], ("wall", "{trim}"), smooth=True)
        else:
            profile = [(size(lo)+.009, lo), (size(hi)+.009, hi)]
            profile = [(size(lo)-.01, lo), *profile, (size(hi)-.01, hi)]
            m.lathe(profile, ("wall", "{trim}"), c, len(shaft.outline), caps=(False, False))
        if not m.block:
            # Splayed splash course, stopping at the front door.
            m.mark(shaft.id, "plinth")
            for i, (a, end) in enumerate(S.edges(shaft.outline)):
                if not B.openings(b, shaft, i) or all(q.z0 > .7 for q in B.openings(b, shaft, i)):
                    m.plank(a, end, -.065, .065, -.01, .64, ("wall", "{base}"))
    m.mark(shaft.id, "balcony")
    m.lathe([(gallery, deck-.14), (gallery, deck+.18)], ("plinth", "{base}"), c,
            12 if m.block else 32, False, (True, True))
    if m.block:
        m.finish()
        return
    # The outer edge sits clear of the masonry. The guard has two open courses.
    m.mark(shaft.id, "rail")
    for h in (.18, .73, 1.28):
        z, width = deck+h, .045 if h > .18 else .115
        m.lathe([(gallery-.12, z), (gallery-.05, z), (gallery-.05, z+width),
                 (gallery-.12, z+width), (gallery-.12, z)], IRON, c, 24, caps=(False, False))
    for x, y in S.ring(*c, gallery-.085, 24):
        m.tube([(x, y, deck+.17), (x, y, deck+1.31)], .033, IRON, 6, (True, True))
    m.mark(lamp.id, "frame")
    for x, y in S.ring(*c, r-.04, 12):
        m.tube([(x, y, glass-.03), (x, y, cap+.02)], .045, FRAME, 4, (True, True))
    for z in (glass, cap-.09):
        m.lathe([(r+.03, z-.046), (r+.03, z+.046)], FRAME, c, 12, False, (True, True))
    m.mark(lamp.id, "ridge")
    m.lathe([(.16, peak-.13), (.16, peak+.13), (.075, peak+.22), (.025, peak+.56)], IRON, c, 10)
    if m.full:
        m.mark(shaft.id, "balcony")
        for a in range(12):
            u, v = math.cos(a*math.pi/6), math.sin(a*math.pi/6)
            def point(radius, z):
                return (c[0]+radius*u, c[1]+radius*v, deck+z)
            m.tube([point(1.95, -1.02), point(gallery-.21, -.09)], .097, IRON, 4, (True, True))
        m.mark(lamp.id, "vent")
        for a in range(12):
            u, v = math.cos(a*math.pi/6), math.sin(a*math.pi/6)
            for i in range(4):
                z = deck+.30+.077*i
                m.tube([(c[0]+r*.97*u+t*v, c[1]+r*.97*v-t*u, z) for t in (-.17, .17)],
                       .031, IRON, 4, (True, True))
        m.mark(lamp.id, "ridge")
        for x, y in S.ring(*c, r, 12):
            m.tube([(x, y, cap+.035), (*c, peak+.04)], .027, FRAME, 5, (True, True))
        m.mark(lamp.id, "glass")
        for j in range(13):
            z = glass+.48+j*.12
            m.lathe([(.50, z), (.55, z+.035), (.50, z+.115)], ("glass", "frosted"), c, 24, caps=(True, True))
    m.finish()


def _drum(m, lamp, c, r, deck, cap, glass):
    # The core draws a dark drum under the spire. Replace it with a sill and twelve lights.
    m.omit(lambda slot, what: slot.split("/")[0] == lamp.id)
    m.mark(lamp.id, "frame")
    m.lathe([(r, deck), (r, glass-.012)], FRAME, c, 12, False, (True, True))
    m.mark(lamp.id, "glass")
    m.lathe([(r-.04, glass-.01), (r-.04, cap)], ("glass", "dark"), c, 12, False, (False, False))


PIECES = {"building/coast_light": lighthouse}
