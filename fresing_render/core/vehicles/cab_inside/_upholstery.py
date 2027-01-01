"""1017b2 · Padded panels. The same section runs towards the knees and up the back.
All dimensions are metres. The side rolls are separate from the pressed centre.
"""
from __future__ import annotations

import numpy as np

from .. import kit


def trim(v):
    show = v._module.choice == "show_seat"
    colour = v.cover
    if colour == "usual":
        colour = {"plain_seat": "graphite", "comfort_seat": "blue", "show_seat": "claret"}[v._module.choice]
    insert = ("hide_" + ("black" if colour == "graphite" else colour)) if show else "seat_" + colour
    side = {"plain_seat": "seat_graphite", "comfort_seat": "hide_black", "show_seat": insert}[v._module.choice]
    return insert, side, "seat_piping" if show else "grey"


def waist(t):
    """Fraction of width retained at each height. Round off the shoulders."""
    return 1 - .078 * np.exp(-((t - .36) / .20) ** 2) - .16 * np.maximum(0, (t - .83) / .17) ** 2


def _pad(name, mat, length, width, thick, node, raised, back, style, small):
    # Closed sections. A return under the pad, two rounded edges and a sampled top.
    # Densify only near the transverse seams. Creases fan out from the side seam.
    n = 6 if raised or small else 14
    s = np.linspace(0, length, 13 if small else 23)
    s = np.sort(np.r_[s, length - .004, length - .010])
    count = (2 if back else 1) if style == "plain_seat" else (4 if back else 2)
    if style == "show_seat":
        count += 3
    seams = [] if raised else np.linspace(.075, length - .085, count + 2)[1:-1]
    if len(seams):
        s = np.sort(np.r_[s, (seams[:, None] + [-.009, 0, .009]).ravel()])
        s = s[np.r_[True, np.diff(s) > .001]]
    t = s[:, None] / length
    y = np.linspace(-1, 1, n + 1)[None, :]
    # The load is towards the rear, with support under the knees and at the waist.
    end = np.maximum(0, 1 - np.minimum(s, length - s) / .046)[:, None] ** 2
    arc = np.sin(np.pi * t)
    w = width / 2 - .010 * end
    top = thick - .017 * end
    if not back:
        # Rounded waterfall: roll the cover further down at the front of the thighs.
        top -= .018 * np.maximum(0, (t - .86) / .14) ** 3
    if raised:
        top = top + (.034 if back else .022) * arc - .014 * y ** 2
    else:
        centre = 1 - y ** 2
        top = top + centre * (.021 * np.sin(2 * np.pi * t) if back else -.017 * np.exp(-((t - .31) / .28) ** 2))
        top -= .003 * arc * y ** 4 * (1 + np.sin(53 * t + 6 * y))
        for seam in seams:
            top -= .006 * np.exp(-((s[:, None] - seam) / .006) ** 2)
    lip = .012 if raised else .009
    edge = w - lip
    # Counter-clockwise viewed from the last section.
    Y = np.column_stack((-edge, edge, w, w, w - .003, edge * y[:, ::-1], -w + .003, -w, -w))
    Z = np.column_stack((.003 * end, .003 * end, .009 + .003 * end, top[:, -1] - .014, top[:, -1] - .005,
                         top[:, ::-1], top[:, 0] - .005, top[:, 0] - .014, .009 + .003 * end))
    V = np.stack((np.broadcast_to(s[:, None], Y.shape), Y, Z), -1)
    if not back:
        # Ease both corners of the nose with an extra return into the underside.
        V[:, :, 0] -= np.maximum(0, (t - .92) / .08) * .010 * ((Z - .039) / .046) ** 2
    # End caps fan out from the bottom middle, including the dished face.
    m, k = Y.shape
    a = np.arange((m - 1) * k).reshape(-1, k)
    b = np.roll(a, -1, 1)
    faces = [np.stack((a, b, b + k), -1), np.stack((a, b + k, a + k), -1)]
    points = V.reshape(-1, 3)
    for i, flip in ((0, True), (m - 1, False)):
        ring = np.arange(k) + i * k
        cap = np.stack((ring, np.roll(ring, -1), np.full(k, len(points))), -1)
        faces.append(cap[:, ::-1] if flip else cap)
        points = np.vstack((points, (s[i], 0, thick * .30)))
    mesh = kit.part(name, mat, points, np.concatenate([a.reshape(-1, 3) for a in faces]), 63, node)
    return mesh, V[:, 5, :]


def panels(v, width, origin, node, back=False, crew=False):
    """The centre, its two flanking rolls, and welts following the rolls' actual edges."""
    centre, side, welt = trim(v)
    label = "BACK" if back else "CUSHION"
    length = (.555 if crew else .61) if back else (.422 if crew else .45)
    roll = .070 if crew else .087
    middle = width - 2 * roll
    # Local +z is the contact surface, +x goes from the waist to the shoulders on the back.
    turn = np.array([[0, 0, 1], [0, 1, 0], [1, 0, 0]]) if back else np.eye(3)
    out = []
    for sign, end in ((0, "CENTRE"), (-1, "RIGHT"), (1, "LEFT")):
        thick = (.078 if back else .100) + (0 if not sign else .017)
        pad, line = _pad(label + " " + end, side if sign else centre, length, roll if sign else middle,
                         thick, node, bool(sign), back, v._module.choice, crew)
        offset = np.add(origin, (0, sign * (middle + roll) / 2, 0))
        out.append(pad.moved(turn, offset))
        if sign:
            line = line * (1, -sign, 1)
            seam = kit.tube(label + " " + end + " WELT", welt, line, .0019, 6, node)
            out.append(seam.moved(turn, offset))
            if not crew and v._module.choice == "show_seat":
                for i in range(1, len(line) - 2):
                    a, b = line[i:i + 2] + [0, sign * .005, .0030]
                    thread = kit.tube(f"{label} {end} STITCH {i}", welt, (a, a + .68 * (b - a)), .0007, 5, node)
                    out.append(thread.moved(turn, offset))
    if back:
        # Warp the shell and the welts with the cushion, including each stitch.
        for p in out:
            p.V[:, 1] *= waist((p.V[:, 2] - origin[2]) / length)
            p.N = kit.vertex_normals(p.V, p.T)
    return out
