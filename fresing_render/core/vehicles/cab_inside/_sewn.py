"""1017l · A closed padded panel cut on a caller's curved surface, metres.
The rows of thread run along actual mesh edges, at pitch measured in 3D.
"""
from __future__ import annotations

import numpy as np

from .. import kit, modular
from ..looks.cab_materials import Piece, SOFT


def role(part):
    """Index into Choice.palette(). Keep the same stable shelf key on every piece."""
    if part.name.endswith(" THREAD"):
        return 2
    return int(part.name.endswith(" WELT") or " BUTTON " in part.name)


def _unit(a):
    length = np.linalg.norm(a, axis=-1, keepdims=True)
    if not np.all(np.isfinite(length) & (length > 1e-10)):
        raise ValueError("The cut must have a width and a length everywhere.")
    return a / length


def _check_room(count, remaining):
    if count > remaining:
        raise ValueError("This trim would exceed the triangle limit. Use a smaller panel or a wider repeat.")


def _thread(name, key, paths, pitch, node, remaining):
    """Batch all stitches. Six points a stitch, a raised middle and two ends sunk in the cloth."""
    pieces = []
    for line, normals in paths:
        arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        count = int(arc[-1] / pitch)
        _check_room(8 * count, remaining)
        remaining -= 8 * count
        if not count:
            continue
        mid = arc[-1] / 2 + pitch * (np.arange(count) - (count - 1) / 2)

        def at(values, distances):
            return np.stack([np.interp(distances, arc, x) for x in values.T], -1)

        n = _unit(at(normals, mid))
        a, b = [at(line, mid + end * pitch) - .00018 * n for end in (-.43, .43)]
        side = .00043 * _unit(np.cross(b - a, n))
        c = at(line, mid) + .00019 * n
        pieces.append(np.stack((a, b, c + side, c + .00041*n, c - side, c - .00041*n), 1))
    if not pieces:
        raise ValueError("No row has room for a stitch of that length.")
    v = np.concatenate(pieces).reshape(-1, 3)
    faces = [(end, i, 2 + (i - 1) % 4) for i in range(2, 6) for end in (0, 1)]
    f = np.array(faces)
    f[1::2] = f[1::2, ::-1]
    t = (f + np.arange(0, len(v), 6)[:, None, None]).reshape(-1, 3)
    return kit.part(name + " THREAD", key, v, t, 78., node)


def _slab(name, key, top, under, node):
    """Split each cell along its quilting line. Return along the perimeter to a closed underside."""
    rows, cols = top.shape[:2]
    grid = np.arange(rows * cols).reshape(rows, cols)
    i, j = np.indices((rows - 1, cols - 1))
    a = grid[:-1, :-1]
    corners = np.stack((a, a + 1, a + 1 + cols, a + cols), -1)
    diagonal = (i + j + 1) % 12 == 0
    corners[diagonal] = np.roll(corners[diagonal], 1, axis=1)
    face = kit.tris(corners.reshape(-1, 4))
    rim = np.r_[grid[0, :-1], grid[:-1, -1], grid[-1, :0:-1], grid[:0:-1, 0]]
    r = np.roll(rim, -1)
    sides = kit.tris(np.stack((r, rim, rim + grid.size, r + grid.size), -1))
    v = np.stack((top, under)).reshape(-1, 3)
    t = np.vstack((face, face[:, ::-1] + grid.size, sides))
    return kit.part(name, key, v, t, 80., node)


def panel(name, choice, size, surface, *, node="body", depth=.012, repeat=(.088, .112), remaining=None):
    """surface(u, v) maps arrays in [0,width] × [0,length] to (...,3).
    Across × along points out. repeat = full diamond or pair of rolls.
    """
    if remaining is None:
        remaining = modular.FULL_MOST["inside"]
    key, pattern = choice.material, choice.pattern
    Piece(SOFT, key).write(choice)
    w, h = size
    if not (.025 <= w <= 3 and .025 <= h <= 3 and .006 <= depth <= .2
            and all(.04 <= v <= .4 for v in repeat)):
        raise ValueError("Check the size, padding and repeat in metres.")
    quilt = pattern in ("diamonds", "buttons")
    nx, ny = (max(1, round(2 * length / pitch)) for length, pitch in zip(size, repeat))
    # Six intervals per half repeat put both families of diagonals on edges.
    if quilt or pattern == "pipes":
        nx, ny = max(2, nx), max(2, ny)
    x = np.linspace(0, w, 6 * nx + 1)
    y = np.linspace(0, h, 6 * ny + 1 if quilt else max(4, round(h / .012)) + 1)
    rows = ()
    if pattern in ("seam", "double", "piping"):
        rows = (w/2 - .003, w/2 + .003) if pattern == "double" else (w/2,)
        x = np.array(sorted([s for s in x if min(abs(s - r) for r in rows) > .005]
                            + [r + d for r in rows for d in (-.002, 0, .002)]))
    # Two sides plus the four returns. Reject an oversized grid before
    # allocating it, and count stitches before splitting their normals.
    _check_room(4 * (len(x) * len(y) - 1), remaining)
    u, v = np.meshgrid(x, y)
    base = np.asarray(surface(u, v), float)
    if base.shape != (*u.shape, 3):
        raise ValueError("Return one point per place on the cut.")
    along, across = np.gradient(base, y, x, axis=(0, 1))
    normal = _unit(np.cross(across, along))
    lift = np.zeros_like(u)
    lines, buttons = [], []
    j, i = np.indices(u.shape)
    if quilt:
        a, b = (i + j) % 12, (i - j) % 12
        pill = np.sin(np.pi * a / 12) * np.sin(np.pi * b / 12)
        lift = .009 * pill ** .55
        if pattern == "buttons":
            radius = np.hypot(np.minimum(a, 12 - a), np.minimum(b, 12 - b))
            # Extra fullness between tacks, pulled into four short diagonal folds.
            lift += .008 * (1 - np.exp(-radius**2 / 10)) - .003 * np.exp(-radius**2 / 3)
            buttons = np.argwhere((a == 0) & (b == 0) & (i > 0) & (i < 6*nx) & (j > 0) & (j < 6*ny))
        else:
            for index in (i + j, i - j):
                for label in np.unique(index[index % 12 == 0]):
                    line = np.where(index == label)
                    if len(line[0]) > 1:
                        lines.append(line)
    elif pattern == "pipes":
        lift = .009 * np.sin(np.pi * (i % 6) / 6) ** .64
        lines = [(slice(None), col) for col in range(6, len(x)-1, 6)]
    for row in rows:
        lift -= .0016 * np.exp(-((u - row) / .002)**2)
        lines.append((slice(None), np.searchsorted(x, row)))
    top = base + normal * lift[..., None]
    out = [_slab(name, key, top, base - depth * normal, node)]
    remaining -= len(out[0].T)
    paths = [(top[line], normal[line]) for line in lines]
    if pattern == "piping":
        line, n = paths[0]
        welt = kit.tube(name + " WELT", key, line + .002*n, .0025, 10, node)
        _check_room(len(welt.T), remaining)
        out.append(welt)
    elif paths:
        out.append(_thread(name, key, paths, choice.stitch / 1000, node, remaining))
    if len(buttons):
        cap = kit.revolve("BUTTON", key, [(0, -.002), (.006, -.002), (.007, .001), (.006, .004),
                                          (.004, .005), (0, .0055)], 12, "z", 65, node)
        _check_room(len(buttons) * len(cap.T), remaining)
        for k, (row, col) in enumerate(buttons):
            n, t = normal[row, col], _unit(across[row, col])
            rotation = np.stack((t, np.cross(n, t), n), 1)
            out.append(cap.moved(rotation, top[row, col], f"{name} BUTTON {k + 1}"))
    return out
