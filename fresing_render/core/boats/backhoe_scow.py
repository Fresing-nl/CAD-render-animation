"""0890e4 · A separate floating body. Only its moorings touch the dredger.
The sides rise vertically over a raked bottom. Each end adds half a wedge
of water. Integrate the same wedges when finding the loaded waterline.
"""

import math
from dataclasses import dataclass

import numpy as np

from . import fit as F
from . import plain as P
from . import ship_kit as K
from .dredge_gear import about, beam
from .ship_goods import Cargo

DENSITY = 1.8


@dataclass(frozen=True)
class Scow:
    p: object

    @property
    def y(self):
        return self.p.beam / 2 + 1 + 6 * self.p.g

    @property
    def previous(self):
        return 32 * 10 * 1.68 * self.p.g**3 * self.p.fill / 100

    def displacement(self, t):
        g = self.p.g
        return 1.025 * 12 * g * (50 * g * t + 3 * t * t / 3.6)

    @property
    def weight(self):
        return self.displacement(1.13 * self.p.g) + DENSITY * (self.previous + self.p.landed)

    @property
    def draught(self):
        g = self.p.g
        a, b = 3 / 3.6, 50 * g
        return 2 * self.weight / (1.025 * 12 * g) / (b + math.sqrt(b * b + 4 * a * self.weight / (1.025 * 12 * g)))

    @property
    def deck(self):
        return self.p.water - self.draught + 3.6 * self.p.g

    @property
    def floor(self):
        return self.deck - 3.1 * self.p.g

    @property
    def depth(self):
        return self.previous / (320 * self.p.g**2)

    @property
    def heap(self):
        # Cone of wet soil. Same polygon area and centroid as the rendered pile.
        radius = (self.p.landed * 3 / (0.54 * 12 * math.sin(math.pi / 12))) ** (1 / 3)
        y = float(np.clip(14.2 * self.p.k, self.y - 5 * self.p.g + radius, self.y + 5 * self.p.g - radius))
        return y, radius, 0.54 * radius

    @property
    def cargo(self):
        y, _, h = self.heap
        return (
            Cargo(DENSITY * self.previous, (0, self.y, self.floor + self.depth / 2)),
            Cargo(DENSITY * self.p.landed, (0, y, self.floor + self.depth + h / 4)),
        )


def _lines(p, scow, out):
    edge = p.beam / 2
    g = p.g
    for i, (a, b) in enumerate(((-7, -7), (-24, -24), (-13, -21), (-23.5, -12))):
        x, xx = a * g, b * g
        top = 0.86 if i == 3 else 0.56
        path = []
        for u, y, s, z in ((x, edge, 1, 0), (xx, edge + 1, -1, scow.deck)):
            # Wrap on the post inboard of the captive roller.
            out.extend(F.bitts((u, y - s * 0.69, z), h=top + 0.1, r=0.126, mat="engine"))
            out.extend(
                [
                    P.rbox("FAIRLEAD STOOL", "casing", (0.47, 0.35, top - 0.12), (u, y - s * 0.15, z + top / 2 - 0.06)),
                    P.cyl("ROLLER", "steel", (u - 0.24, y - s * 0.16, z + top - 0.10), (u + 0.24, y - s * 0.16, z + top - 0.10), 0.078),
                ]
            )
            turn = [
                (u + 0.22 + 0.15 * np.cos(t), y - s * (0.69 + 0.15 * np.sin(t)), z + top - 0.18 + 0.02 * t) for t in np.linspace(0, math.pi, 8)
            ]
            turn.append((u, y - s * 0.16, z + top))
            path += turn if s > 0 else turn[::-1]
        # Short straight leads on either side of the long span prevent
        # a tight reversal of the rope skin around the fairlead.
        a, b = np.array(path[8]), np.array(path[9])
        direction = (b - a) / np.linalg.norm(b - a)
        path[9:9] = [a + 0.24 * direction, b - 0.24 * direction]
        out.append(P.tube("BREAST" if i < 2 else "SPRING", "rope", path, 0.028, 8))


def draw(p, v, out, many):
    scow = Scow(p)
    g, y, z = p.g, scow.y, scow.deck
    floor = scow.floor
    # Solid bottom, then two side walls and two end tanks. No hidden deck in the well.
    out.append(
        K.side(
            "SCOW BOTTOM",
            "belly",
            [(x * g, z + h * g) for x, h in ((-25, -3.6), (25, -3.6), ((25 + 1.5 / 3.6), -3.1), (-(25 + 1.5 / 3.6), -3.1))],
            y - 6 * g,
            y + 6 * g,
        )
    )
    for sign in (-1, 1):
        yy = y + sign * 5.5 * g
        out.append(P.rbox("SCOW SIDE", "topside", (32 * g, g, 3.1 * g), (0, yy, (floor + z) / 2)))
        out.append(
            K.side(
                "END TANK",
                "topside",
                [(sign * x * g, z + h * g) for x, h in ((16, -3.1), ((25 + 1.5 / 3.6), -3.1), (28, 0), (16, 0))],
                y - 6 * g,
                y + 6 * g,
            )
        )
        out.append(P.rbox("COAMING", "green", (32 * g, 0.18 * g, 0.8 * g), (0, y + sign * 5.09 * g, z + 0.4 * g)))
        out.append(P.rbox("END COAMING", "green", (0.18 * g, 10.52 * g, 0.8 * g), (sign * 16.09 * g, y, z + 0.4 * g)))
        if v.near:
            out.append(P.rbox("RUBBING STRAKE", "fender", (55 * g, 0.12, 0.19), (0, y + sign * 6 * g, z - 0.23)))
            out.append(P.rbox("CAP RAIL", "steel", (32 * g, 0.31 * g, 0.055), (0, y + sign * 5.09 * g, z + 0.8 * g)))
            for x in np.linspace(-15.6, 15.6, 21) * g:
                out.append(beam("COAMING KNEE", "green", (x, yy, z), (x, y + sign * 5.17 * g, z + 0.72 * g), 0.085, 0.14))
            many += K.guard([(sign * 17 * g, y - 4.9 * g, z), (sign * 17 * g, y + 4.9 * g, z)])
            for j in range(8):
                out.append(P.rbox("BOTTOM DOOR", "worn", (3.97 * g, 2.97 * g, 0.06), ((4 * j - 14) * g, y + sign * 1.5 * g, floor - 0.029)))
                out.append(
                    P.cyl("DOOR HINGE", "steel", ((4 * j - 16) * g, y + sign * 3 * g, floor), ((4 * j - 12) * g, y + sign * 3 * g, floor), 0.046)
                )
    if scow.depth:
        out.append(P.rbox("EARLIER SPOIL", "sand", (32 * g, 10 * g, scow.depth), (0, y, floor + scow.depth / 2)))
    if p.landed:
        yy, r, h = scow.heap
        out.append(F.cyl("NEW HEAP", "sand", (0, yy, floor + scow.depth), (0, yy, floor + scow.depth + h), r, 24, r2=0))
    falling = p.bite * max(0.0, 1 - p.retained / p.bite - p.landed / p.bite) if 18.5 < p.scoop < 21.2 else 0
    if falling:
        tip = p.point("tooth")
        yy, _, h = scow.heap
        # Break up the stream as it accelerates. Keep the sum of the
        # individual volumes equal to what has left but has not landed.
        clod = F.revolve("FALLING CLAY", "sand", [(0, -0.7), (0.59, -0.41), (0.68, 0.1), (0.4, 0.55), (0, 0.63)], 7, "z")
        a, b, c = clod.V[clod.T].transpose(1, 0, 2)
        volume = abs(np.einsum("ij,ij->", a, np.cross(b, c))) / 6
        count = 31 if v.near else 9
        fractions = 1 + 0.8 * np.sin(2.4 * np.arange(count))
        for i, share in enumerate(fractions / fractions.sum()):
            u = (i + 0.5) / count
            at = (
                0.63 * g * np.sin(2 * i),
                tip[1] * (1 - u) + yy * u + 0.28 * g * np.cos(4 * i),
                tip[2] - (tip[2] - floor - scow.depth - h) * u * u,
            )
            stretch = 1 + 0.3 * math.sin(5 * i)
            scale = (falling * share / volume) ** (1 / 3)
            piece = clod.moved(about((1, 1, 0), 67 * i), at)
            piece.V = at + (piece.V - at) * [scale * stretch, scale / stretch, scale]
            piece.N = piece.N / [stretch, 1 / stretch, 1]
            piece.N /= np.linalg.norm(piece.N, axis=1, keepdims=True)
            out.append(piece)
    out.append(P.rbox("SCOW SHELTER", "upper", (4, 6, 2.7), (-22 * g, y, z + 1.35), 0.08))
    out.append(P.rbox("SCOW WINDOWS", "glass", (3.45, 5.25, 1.35), (-22 * g, y, z + 3.375)))
    out.append(P.rbox("SCOW ROOF", "upper", (4, 6, 0.16), (-22 * g, y, z + 4.13)))
    if v.near:
        many += K.door((-22 * g + 2, y, z), 0)
        for t in np.linspace(-2.56, 2.56, 6):
            out.append(P.rbox("SCOW MULLION", "upper", (3.53, 0.1, 1.37), (-22 * g, y + t, z + 3.38)))
        _lines(p, scow, out)
        # Brow folded along the end tank, secured while the machine is working.
        x = -26 * g
        out.append(P.rbox("BROW", "grating", (0.9, 3.2, 0.11), (x, y, z + 0.18)))
        for s in (-1, 1):
            out.append(P.cyl("BROW ROLLER", "steel", (x - 0.49, y + s * 1.51, z + 0.09), (x + 0.49, y + s * 1.51, z + 0.09), 0.09))
            out.append(P.rbox("BROW RAIL", "steel", (0.06, 3.2, 0.09), (x + s * 0.43, y, z + 0.26)))
            out.append(
                P.tube(
                    "TIE DOWN",
                    "rope",
                    [(x - 0.6, y + s, z), (x - 0.44, y + s, z + 0.33), (x + 0.44, y + s, z + 0.33), (x + 0.6, y + s, z)],
                    0.027,
                )
            )
    for x in (-5, -11, -17, -23):
        zf = p.water + 0.18
        out.append(
            P.cyl("CONTACT FENDER", "fender", (x * g - 1.1, p.beam / 2 + 0.5, zf), (x * g + 1.1, p.beam / 2 + 0.5, zf), 0.5, v.pick(28, 16, 8))
        )
        if v.near:
            for t in (-1, 1):
                out.append(
                    P.tube(
                        "FENDER CHAIN",
                        "steel",
                        [(x * g + t, p.beam / 2 + 0.5, zf), (x * g + t, p.beam / 2 + 0.56, zf + 0.45), (x * g + t, p.beam / 2, 0)],
                        0.029,
                    )
                )
