#!/usr/bin/env python3
"""What a cab of ``core/vehicles/cabs/`` measures (task 0883b): its sizes beside the real one's, how far each piece stands before or behind its neighbour, a cut through
the front in the middle and three cuts from above. No Blender window: rays and planes on the finished parts.

    ~/venv/bin/python tools/cab_measure.py long_round            # the two tables as text
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def model(kind, size=""):
    import bpy  # noqa: F401  (mathutils)
    from fresing_render.core.vehicles import cab_kit
    return cab_kit.cab(kind, size, "close")


class Rays:
    """The parts of a cab, asked with straight lines."""
    def __init__(self, parts):
        from mathutils.bvhtree import BVHTree
        self.P = [(p, BVHTree.FromPolygons(p.V.tolist(), p.T.tolist())) for p in parts]

    def front(self, y, z, *names):
        """x of the first of ``names`` seen from the front at (y, z)."""
        return self._first((9.0, y, z), (-1, 0, 0), names, 0)

    def side(self, x, z, *names):
        """|y| of the first of ``names`` seen from the left at (x, z)."""
        return self._first((x, 9.0, z), (0, -1, 0), names, 1)

    def _first(self, a, d, names, k):
        best = None
        for p, t in self.P:
            if names and p.name not in names:
                continue
            h = t.ray_cast(a, d)
            if h[0] is not None and (best is None or h[3] < best[0]):
                best = (h[3], h[0][k])
        return None if best is None else float(best[1])


def edge(m, name, axis, end, near=None):
    """The outermost coordinate of a part: ``near`` = (axis, value, width) looks only at that slice."""
    V = np.concatenate([p.V for p in m.parts if p.name == name])
    if near:
        V = V[np.abs(V[:, near[0]] - near[1]) < near[2]]
    return float(getattr(V[:, axis], end)())


# what was measured on the makers' drawings and photographs (tasks/0883/REF-cabs.md), metres: (what, the real one, ours)
SIZES = {
    "long_round": [
        ("Windscreen: lower edge over the road, middle", 2.240, lambda m, r: edge(m, "WINDSCREEN EDGE", 2, "min", (1, 0, .10))),
        ("Windscreen: lower edge at the pillar", 2.270, lambda m, r: edge(m, "WINDSCREEN EDGE", 2, "min", (1, 1.10, .035))),
        ("Windscreen: upper edge", 2.964, lambda m, r: edge(m, "WINDSCREEN EDGE", 2, "max", (1, 0, .10))),
        ("Windscreen: width at the bottom", 2.284, lambda m, r: 2 * edge(m, "WINDSCREEN EDGE", 1, "max", (2, 2.31, .05))),
        ("Windscreen: width at the top", 2.220, lambda m, r: 2 * edge(m, "WINDSCREEN EDGE", 1, "max", (2, 2.93, .05))),
        ("Windscreen: slope, forward at the bottom less at the top", .103, lambda m, r: r.front(0, 2.30, "WINDSCREEN") - r.front(0, 2.92, "WINDSCREEN") + .012),
        ("Windscreen: how far it bends back to the corner", .086, lambda m, r: r.front(0, 2.5, "WINDSCREEN") - r.front(1.08, 2.5, "WINDSCREEN")),
        ("Door: rear joint, from the axle", .000, lambda m, r: edge(m, "CAB DOOR", 0, "min", (2, 2.0, .2))),
        ("Door: front edge", 1.110, lambda m, r: edge(m, "CAB DOOR", 0, "max", (2, 1.6, .3))),
        ("Door: upper edge", 3.030, lambda m, r: edge(m, "CAB DOOR", 2, "max")),
        ("Door: lower edge ahead of the wheel", .765, lambda m, r: edge(m, "CAB DOOR", 2, "min")),
        ("Side window: sill, rear", 2.330, lambda m, r: edge(m, "DOOR GLASS EDGE", 2, "min", (0, .12, .05))),
        ("Side window: sill, front", 2.130, lambda m, r: edge(m, "DOOR GLASS EDGE", 2, "min", (0, .95, .05))),
        ("Wheel arch: height over the road", 1.250, lambda m, r: edge(m, "ARCH FLARE", 2, "max")),
        ("Bumper: foremost point", 1.610, lambda m, r: edge(m, "BUMPER", 0, "max")),
        ("Hatch: lower edge over the road", 1.130, lambda m, r: edge(m, "HATCH", 2, "min")),
        ("Back wall at the bottom", -.845, lambda m, r: m.back),
        ("Roof, extra high", 3.860, lambda m, r: m.roof),
        ("Width of the body", 2.495, lambda m, r: m.width),
    ],
    "long_square": [
        ("Windscreen: lower edge over the road, middle", 1.945, lambda m, r: edge(m, "WINDSCREEN EDGE", 2, "min", (1, 0, .10))),
        ("Windscreen: upper edge", 2.645, lambda m, r: edge(m, "WINDSCREEN EDGE", 2, "max", (1, 0, .10))),
        ("Windscreen: width at the bottom", 2.150, lambda m, r: 2 * edge(m, "WINDSCREEN EDGE", 1, "max", (2, 2.0, .05))),
        ("Windscreen: slope, forward at the bottom less at the top", .063, lambda m, r: r.front(0, 1.99, "WINDSCREEN") - r.front(0, 2.62, "WINDSCREEN")),
        ("Door: rear joint, from the axle", .010, lambda m, r: edge(m, "CAB DOOR", 0, "min", (2, 1.8, .2))),
        ("Door: front edge", 1.060, lambda m, r: edge(m, "CAB DOOR", 0, "max", (2, 1.6, .3))),
        ("Door: upper edge", 2.700, lambda m, r: edge(m, "CAB DOOR", 2, "max")),
        ("Door: lower edge ahead of the wheel", .925, lambda m, r: edge(m, "CAB DOOR", 2, "min")),
        ("Wheel arch: height over the road", 1.250, lambda m, r: edge(m, "ARCH FLARE", 2, "max")),
        ("Hatch: foremost point", 1.395, lambda m, r: edge(m, "HATCH", 0, "max")),
        ("Hatch: lower edge over the road", .935, lambda m, r: edge(m, "HATCH", 2, "min")),
        ("Lamp: lower edge", .680, lambda m, r: edge(m, "HEAD LAMP COVER", 2, "min")),
        ("Lamp: upper edge", .870, lambda m, r: edge(m, "HEAD LAMP COVER", 2, "max")),
        ("Lamp: inner edge from the middle", .625, lambda m, r: float(min(np.abs(p.V[:, 1]).min() for p in m.parts if p.name == "HEAD LAMP COVER"))),
        ("Back wall", -.870, lambda m, r: m.back),
        ("Roof, high", 3.535, lambda m, r: m.roof),
        ("Width of the body", 2.490, lambda m, r: m.width),
    ],
    "town": [
        ("Windscreen: lower edge over the road, middle", 1.775, lambda m, r: edge(m, "WINDSCREEN EDGE", 2, "min", (1, 0, .10))),
        ("Windscreen: upper edge", 2.585, lambda m, r: edge(m, "WINDSCREEN EDGE", 2, "max", (1, 0, .10))),
        ("Windscreen: width at the bottom", 1.880, lambda m, r: 2 * edge(m, "WINDSCREEN EDGE", 1, "max", (2, 1.85, .05))),
        ("Windscreen: slope, forward at the bottom less at the top", .168, lambda m, r: r.front(0, 1.83, "WINDSCREEN") - r.front(0, 2.50, "WINDSCREEN")),
        ("Door: rear joint, from the axle", -.005, lambda m, r: edge(m, "CAB DOOR", 0, "min", (2, 1.8, .2))),
        ("Door: front edge", 1.020, lambda m, r: edge(m, "CAB DOOR", 0, "max", (2, 1.5, .3))),
        ("Door: upper edge", 2.605, lambda m, r: edge(m, "CAB DOOR", 2, "max")),
        ("Door: lower edge ahead of the wheel", 1.030, lambda m, r: edge(m, "CAB DOOR", 2, "min")),
        ("Wheel opening: height over the road", 1.020, lambda m, r: edge(m, "ARCH FLARE", 2, "min", (0, -.04, .05))),
        ("Bumper: foremost point", 1.320, lambda m, r: edge(m, "BUMPER", 0, "max", (1, 0, .10))),
        ("Hatch: lower edge over the road", .985, lambda m, r: edge(m, "HATCH", 2, "min")),
        ("Lamp: lower edge", .560, lambda m, r: edge(m, "HEAD LAMP COVER", 2, "min")),
        ("Lamp: upper edge", .885, lambda m, r: edge(m, "HEAD LAMP COVER", 2, "max")),
        ("Back wall, day cab", -.270, lambda m, r: m.back),
        ("Roof", 2.800, lambda m, r: m.roof),
        ("Width over the arches", 2.282, lambda m, r: m.width),
    ],
    "site": [
        ("Windscreen: lower edge over the road, middle", 1.970, lambda m, r: edge(m, "WINDSCREEN EDGE", 2, "min", (1, 0, .10))),
        ("Windscreen: lower edge at the pillar", 1.997, lambda m, r: edge(m, "WINDSCREEN EDGE", 2, "min", (1, 1.07, .035))),
        ("Windscreen: upper edge", 2.655, lambda m, r: edge(m, "WINDSCREEN EDGE", 2, "max", (1, 0, .10))),
        ("Windscreen: width at the bottom", 2.230, lambda m, r: 2 * edge(m, "WINDSCREEN EDGE", 1, "max", (2, 2.04, .05))),
        ("Windscreen: width at the top", 2.168, lambda m, r: 2 * edge(m, "WINDSCREEN EDGE", 1, "max", (2, 2.62, .05))),
        ("Windscreen: slope, forward at the bottom less at the top", .095, lambda m, r: r.front(0, 2.04, "WINDSCREEN") - r.front(0, 2.60, "WINDSCREEN") + .012),
        ("Door: rear joint, from the axle", .000, lambda m, r: edge(m, "CAB DOOR", 0, "min", (2, 1.8, .2))),
        ("Door: front edge", 1.080, lambda m, r: edge(m, "CAB DOOR", 0, "max", (2, 1.6, .3))),
        ("Door: upper edge", 2.730, lambda m, r: edge(m, "CAB DOOR", 2, "max")),
        ("Door: lower edge ahead of the wheel", .780, lambda m, r: edge(m, "CAB DOOR", 2, "min")),
        ("Wheel arch: height over the road", 1.360, lambda m, r: edge(m, "ARCH FLARE", 2, "max")),
        ("Bumper: foremost point", 1.510, lambda m, r: edge(m, "BUMPER", 0, "max")),
        ("Lamp: lower edge", .740, lambda m, r: edge(m, "HEAD LAMP COVER", 2, "min")),
        ("Lamp: upper edge", 1.160, lambda m, r: edge(m, "HEAD LAMP COVER", 2, "max")),
        ("Back wall, day cab", -.420, lambda m, r: m.back),
        ("Roof, day cab", 3.040, lambda m, r: m.roof),
    ],
}
STEPS = {                                                                          # (the piece, its neighbour, what is known of the real one in mm, how)
    "long_round": [
        ("Hatch over the bumper", "25 (drawing)", lambda m, r: r.front(0, 1.16) - r.front(0, 1.080, "BUMPER")),
        ("Hatch before the band under the screen", "15 – 40 (photograph)", lambda m, r: r.front(0, 1.86, "HATCH") - r.front(0, 1.93, "COWL")),
        ("Upper grille behind the hatch", "40 – 60 (photograph)", lambda m, r: r.front(0, 1.66, "HATCH") - r.front(0, 1.50, "GRILLE")),
        ("Bumper corner before its middle", "15 – 25 (photograph)", lambda m, r: r.front(.80, .62, "BUMPER CORNER") - r.front(.80, .62, "BUMPER") if r.front(.80, .62, "BUMPER") else r.front(.815, .52, "BUMPER CORNER") - r.front(.745, .52, "BUMPER") + .010),
        ("Grille behind its frame", "40 – 100 (rule)", lambda m, r: edge(m, "INTAKE FRAME", 0, "max", (1, 0, .3)) - edge(m, "INTAKE MESH", 0, "max", (1, 0, .3))),
        ("Cooler behind the grille", "80 or more (rule)", lambda m, r: edge(m, "INTAKE MESH", 0, "max", (1, 0, .3)) - edge(m, "COOLER TUBE", 0, "max")),
        ("Lamp glass to reflector", "50 or more (rule)", lambda m, r: r.front(1.005, .95, "HEAD LAMP COVER") - r.front(1.005, .95, "HEAD LAMP", "HEAD LAMP MASK", "HEAD LAMP REFLECTOR")),
        ("Lip behind the bumper", "20 – 40 (drawing)", lambda m, r: r.front(.45, .372, "BUMPER", "BUMPER CORNER") - r.front(.45, .33, "LOWER LIP")),
        ("Corner deflector before the hatch", "20 – 35 (photograph)", lambda m, r: r.side(1.20, 1.6, "CORNER VANE") - r.side(1.20, 1.215, "HATCH")),
        ("Wheel arch before the side", "25 – 35 (drawing)", lambda m, r: r.side(-.02, 1.19, "ARCH FLARE") - r.side(-.02, 1.35, "CAB DOOR", "CAB")),
        ("Door handle's bowl", "45 or more (rule)", lambda m, r: r.side(.185, 1.62, "CAB DOOR") - r.side(.185, 1.735, "HANDLE POCKET")),
        ("Pane behind the door's skin", "8 – 14 (photograph)", lambda m, r: r.side(.5, 2.19, "CAB DOOR") - r.side(.5, 2.33, "DOOR GLASS")),
    ],
    "long_square": [
        ("Dark bumper before the row of the lamps", "15 – 30 (photograph)", lambda m, r: r.front(0, .655, "BUMPER") - r.front(.61, .800, "BUMPER LAMP PANEL")),
        ("Hatch before the shelf under the screen", "50 – 80 (drawing)", lambda m, r: r.front(0, 1.838, "HATCH", "HATCH BAND") - r.front(0, 1.88, "COWL")),
        ("Painted corner before the hatch", "15 – 25 (photograph)", lambda m, r: r.front(.93, 1.30, "CORNER PANEL") - r.front(.865, 1.30, "HATCH")),
        ("Band behind the hatch", "8 – 15 (photograph)", lambda m, r: r.front(.50, 1.616, "HATCH") - r.front(.50, 1.69, "HATCH BAND")),
        ("Net behind the bars", "40 – 100 (rule)", lambda m, r: edge(m, "GRILLE BAR", 0, "max", (1, 0, .3)) - edge(m, "GRILLE MESH", 0, "max", (1, 0, .3))),
        ("Cooler behind the lower grille", "80 or more (rule)", lambda m, r: edge(m, "INTAKE BAR", 0, "max", (1, 0, .3)) - edge(m, "COOLER TUBE", 0, "max")),
        ("Lamp glass to reflector", "50 or more (rule)", lambda m, r: r.front(.82, .84, "HEAD LAMP COVER") - r.front(.813, .842, "HEAD LAMP", "HEAD LAMP MASK", "HEAD LAMP REFLECTOR")),
        ("Wheel arch before the side", "25 – 35 (drawing)", lambda m, r: r.side(-.02, 1.19, "ARCH FLARE") - r.side(-.02, 1.35, "CAB DOOR", "CAB")),
        ("Door handle's bowl", "45 or more (rule)", lambda m, r: r.side(.175, 1.45, "CAB DOOR") - r.side(.175, 1.565, "HANDLE POCKET")),
        ("Pane behind the door's skin", "8 – 14 (photograph)", lambda m, r: r.side(.022, 2.2, "CAB DOOR") - r.side(.110, 2.2, "DOOR GLASS")),
    ],
    "town": [
        ("Bumper before the hatch", "20 – 45 (drawing)", lambda m, r: r.front(0, .90, "BUMPER") - r.front(0, 1.02, "HATCH")),
        ("Hatch before the shelf under the screen", "50 – 80 (drawing)", lambda m, r: r.front(0, 1.735, "HATCH", "HATCH SHELF") - r.front(0, 1.752, "COWL")),
        ("Painted corner before the hatch", "8 – 15 (photograph)", lambda m, r: r.front(.880, 1.30, "CORNER PANEL") - r.front(.815, 1.30, "HATCH")),
        ("Dark lip before the bumper", "8 – 15 (photograph)", lambda m, r: r.front(.40, .575, "LOWER LIP") - r.front(.40, .610, "BUMPER")),
        ("Net behind the bar", "40 – 100 (rule)", lambda m, r: edge(m, "GRILLE BAR", 0, "max", (1, 0, .3)) - edge(m, "GRILLE MESH", 0, "max", (1, 0, .3))),
        ("Cooler behind the lower mouth", "80 or more (rule)", lambda m, r: edge(m, "INTAKE SLAT", 0, "max", (1, 0, .3)) - edge(m, "COOLER TUBE", 0, "max")),
        ("Lamp glass to reflector", "50 or more (rule)", lambda m, r: r.front(.86, .80, "HEAD LAMP COVER") - r.front(.858, .800, "HEAD LAMP", "HEAD LAMP MASK", "HEAD LAMP REFLECTOR")),
        ("Wheel arch before the side", "30 – 45 (drawing)", lambda m, r: r.side(-.04, 1.075, "ARCH FLARE") - r.side(-.04, 1.25, "CAB DOOR", "CAB")),
        ("Door handle's bowl", "45 or more (rule)", lambda m, r: r.side(.165, 1.29, "CAB DOOR") - r.side(.165, 1.385, "HANDLE POCKET")),
        ("Pane behind the door's skin", "8 – 14 (photograph)", lambda m, r: r.side(.022, 2.0, "CAB DOOR") - r.side(.110, 2.0, "DOOR GLASS")),
    ],
    "site": [
        ("Bumper before the hatch", "60 – 100 (drawing)", lambda m, r: r.front(0, 1.165, "BUMPER") - r.front(0, 1.24, "HATCH")),
        ("Hatch before the band under the screen", "25 – 40 (drawing)", lambda m, r: r.front(0, 1.84, "HATCH") - r.front(0, 1.89, "COWL")),
        ("Mask before the hatch", "10 – 20 (photograph)", lambda m, r: r.front(.70, 1.70, "GRILLE MASK") - r.front(.70, 1.73, "HATCH")),
        ("Grille slats behind the bars", "40 – 100 (rule)", lambda m, r: edge(m, "GRILLE BAR", 0, "max", (1, 0, .3)) - edge(m, "GRILLE SLAT", 0, "max", (1, 0, .3))),
        ("Lower grille behind its frame", "100 or more (photograph)", lambda m, r: edge(m, "INTAKE FRAME", 0, "max", (1, 0, .3)) - edge(m, "INTAKE MESH", 0, "max", (1, 0, .3))),
        ("Steel foot before the lamp's surround", "20 – 30 (photograph)", lambda m, r: r.front(.90, .72, "BUMPER CORNER") - r.front(.90, .752, "BUMPER LAMP PANEL")),
        ("Lamp glass to reflector", "50 or more (rule)", lambda m, r: r.front(.90, 1.06, "HEAD LAMP COVER") - r.front(.90, 1.06, "HEAD LAMP", "HEAD LAMP MASK")),
        ("Guard bars before the lamp", "50 – 70 (photograph)", lambda m, r: edge(m, "LAMP GUARD", 0, "max", (1, .95, .03)) - r.front(.95, .93, "HEAD LAMP COVER")),
        ("Wheel arch before the side", "40 – 50 (drawing)", lambda m, r: r.side(-.02, 1.25, "ARCH FLARE") - r.side(-.02, 1.5, "CAB DOOR", "CAB")),
        ("Pane behind the door's skin", "8 – 14 (photograph)", lambda m, r: r.side(.5, 1.95, "CAB DOOR") - r.side(.5, 2.07, "DOOR GLASS")),
    ],
}
SIZED = {"long_round": "extra_high", "site": "day", "long_square": "high", "town": "day"}


def tables(kind):
    """([(what, real, ours, difference)] in mm, [(what, real, ours)])"""
    m = model(kind, SIZED[kind])
    r = Rays(m.parts)
    a = [(n, round(1000 * q), round(1000 * f(m, r))) for n, q, f in SIZES[kind]]
    b = []
    for n, q, f in STEPS[kind]:
        try:
            b.append((n, q, round(1000 * f(m, r))))
        except (TypeError, ValueError):
            b.append((n, q, None))
    return [(n, q, o, o - q) for n, q, o in a], b


def cut(parts, axis, at):
    """The lines in which a plane cuts the parts -> [(name, material, [((a, b), (a, b)) …])], in the two other coordinates."""
    k = [i for i in range(3) if i != axis]
    out = []
    for p in parts:
        d = p.V[:, axis] - at + 1e-7
        s = d[p.T] > 0
        hit = s.any(1) & ~s.all(1)
        if not hit.any():
            continue
        T, seg = p.T[hit], []
        e = [(0, 1), (1, 2), (2, 0)]
        for t in T:
            q = []
            for i, j in e:
                a, b = d[t[i]], d[t[j]]
                if (a > 0) != (b > 0):
                    w = a / (a - b)
                    q.append((p.V[t[i]] * (1 - w) + p.V[t[j]] * w)[k])
            if len(q) == 2:
                seg.append(q)
        out.append((p.name, p.mat, np.array(seg)))
    return out


def main():
    for kind in sys.argv[1:] or list(SIZES):
        a, b = tables(kind)
        print(kind)
        for n, q, o, d in a:
            print(f"  {n:62s}{q:6d}{o:6d}{d:+5d}{'   <<<' if abs(d) > 30 else ''}")
        for n, q, o in b:
            print(f"  {n:62s}{q:>28s}  {o}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
