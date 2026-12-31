"""1017c2. Pressed transverse bows, side members and the hatch cassette."""
import numpy as np

from ..cab_room import loft, repeats
from ..kit import Door, Model, rbox, rect, tube
from .fittings import families, fastener, fitted, materials, middle


def make(v):
    style, metal, bright = materials(v)
    cx, length, width = v.vent
    a, b = cx - length / 2, cx + length / 2
    edge = width / 2
    rear, front = .101, v.deep - .085
    half = .389 * v.wide
    parts = []

    def box(name, mat, at, size, node="body"):
        parts.append(rbox(name, mat, size, at, .002, 1, node))

    def channel(name, at, start, end, along=False):
        # A hat section with two flanges against the roof and the web facing the lining.
        profile = [(-.030, .038), (-.030, .035), (-.020, .035), (-.015, .009), (.015, .009),
                   (.020, .035), (.030, .035), (.030, .038), (.018, .038), (.013, .012),
                   (-.013, .012), (-.018, .038)]
        path = np.linspace(start, end, max(3, int((end - start) / .055) + 1))
        parts.append(loft(name, metal, [[(t, at + w, h) if along else (at - w, t, h)
                                        for w, h in profile] for t in path]))
        for t in (start + .023, end - .023):
            fastener(parts, name, (t, at, .009) if along else (at, t, .009), (0, 0, -1))

    for sign in (-1, 1):
        channel("ROOF SIDE RAIL", sign * half, rear - .025, front + .025, True)
        channel("VENT SIDE MEMBER", sign * (edge + .043), max(rear, a - .04), min(front, b + .04), True)
        for t in (rear + .042, front - .042):
            y = sign * (half - .051)
            box("FAIRING FOOT PLATE", bright, (t, y, .032), (.081, .072, .008))
            for dy in (-.019, .019):
                fastener(parts, "FAIRING", (t, y + dy, .028), (0, 0, -1))
    # A full bow on each side of the opening. On a short cab the header itself takes the ring.
    rows = [rear, front]
    for x in (a - .043, b + .043):
        if rear + .075 < x < front - .075:
            rows.append(x)
    for start, end in zip(sorted(rows), sorted(rows)[1:]):
        if start < cx < end:
            continue
        n, gap = repeats(end - start - .06, .06, .24)
        rows.extend(start + (i + 1) * (.06 + gap) for i in range(n))
    for x in sorted(rows):
        if a < x < b:
            for lo, hi in ((-half, -edge - .042), (edge + .042, half)):
                channel("ROOF HALF BOW", x, lo, hi)
        else:
            channel("ROOF HEADER" if x == front else "ROOF BOW", x, -half, half)
    for i, inset in enumerate((.007, .019)):
        ring = rect(a - inset, -edge - inset, b + inset, edge + inset, .075 + inset, 8)
        points = []
        for u, w in zip(ring, np.roll(ring, -1, 0)):
            points.extend((x, y, .022) for x, y in np.linspace(u, w, max(1, int(np.linalg.norm(w - u) / .045)), endpoint=False))
        if i:
            # Closed upstand between the inner seal and the hatch frame.
            for level in (.012, .032):
                parts.append(tube("VENT RETURN", metal, [(x, y, level) for x, y, z in points], .005, 8, closed=True))
        parts.append(tube("HATCH CURB" if i else "HATCH GASKET", bright if i else "seal", points, .006, 10, closed=True))
    for sign in (-1, 1):
        y = sign * .165
        box("VENT HINGE LEAF", bright, (b + .024, y, .020), (.038, .09, .005))
        parts.append(tube("VENT HINGE PIN", "steel", [(b + .013, y - .05, .014), (b + .013, y + .05, .014)], .005, 12))
        for dy in (-.029, .029):
            box("HINGE EAR", metal, (b + .013, y + dy, .016), (.016, .016, .017))
    box("VENT LOCK BASE", "black", (max(.021, a - .024), 0, .023), (.040, .080, .017))
    parts.append(tube("VENT LOCK PIN", "zinc", [(max(.021, a - .024), 0, .004), (max(.021, a - .024), 0, .022)], .006, 16))
    box("VENT RELEASE", bright, (max(.021, a - .024), .027, .009), (.020, .071, .009), "catch")
    # End the loom at the two light sockets and at the plug in the header.
    for sign in (-1, 1):
        y = sign * (half - .103)
        for x in (rear, front):
            box("MARKER SOCKET", "case_black", (x, y, .022), (.043, .048, .024))
            box("MARKER TERMINAL", "brass", (x, y, .008), (.018, .025, .005))
        path = [(x, y, .020) for x in np.linspace(rear, front, 28)]
        parts.append(tube("ROOF WIRE", "black", path, .004, 10))
        for x in rows:
            if x not in (rear, front):
                box("HARNESS CLIP", "case_yellow", (x, y, .023), (.013, .018, .022))
        if style != "work":
            # Carrier strips from bow to bow hold the pads even with the outer sheet off.
            for dy in (edge + .107, half - .172):
                channel("PAD CARRIER", sign * dy, rear, front, True)
            # Short pads follow the crown between the coaming and the cantrail.
            n, gap = repeats(front - rear - .16, .123, .016)
            for i in range(n):
                x = rear + .08 + gap + .0615 + i * (.123 + gap)
                if min(abs(x - k) for k in rows) > .09:
                    box("ROOF DEADENING", "cloth" if style == "comfort" else "vinyl",
                        (x, sign * (edge + half - .065) / 2, .034), (.123, half - edge - .24, .009))
        if style == "show":
            parts.append(tube("POLISHED CANTRAIL", bright, [(x, sign * half, .006) for x in np.linspace(rear, front, 32)], .003, 10))
    parts = fitted(parts, v.crown, 2)
    hinge = middle(parts, "VENT HINGE PIN")
    return Model(parts, doors={"vent": Door((hinge[0], 0., hinge[2]), "y", -12),
                               "catch": Door(middle(parts, "VENT LOCK PIN"), "z", 90)})


MODULES = families("behind_roof", make, ("vent", "crown"), {"catch": "Roof vent catch", "vent": "Roof vent"})
