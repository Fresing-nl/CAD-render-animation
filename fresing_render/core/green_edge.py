"""Soft edges to the green finish. Only evaluate the few metres around the eye."""
import math

import numpy as np

from . import real_shapes


def strips(t, mask, focus, radius=8.):
    """Quadratic splines through successive sides of occupied ground cells.

    Use a halo of two cells so the ends of the window never become edges.
    Each output row is a point in metres. Only plant on the owned side.
    """
    g = real_shapes.Grid.of(t)
    x, y = focus
    r = radius+2*g.step
    rs, cs = g.window(x-r, y-r, x+r, y+r)
    local = mask[rs, cs]
    if not local.any() or local.all():
        return
    local = np.pad(local, 1)
    edges = {}
    # Directed grid edges, inside at left. Turning left at a diagonal
    # contact keeps the two islands separate.
    for i, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        neighbour = np.roll(local, (-dy, -dx), (0, 1))
        row, col = np.nonzero(local & ~neighbour)
        for j, k in zip(row+rs.start-1, col+cs.start-1):
            start = (int(k+(dx+dy+1)//2), int(j+(dy-dx+1)//2))
            edges.setdefault(start, set()).add(i)
    delta = ((1, 0), (0, 1), (-1, 0), (0, -1))
    steps = max(4, math.ceil(g.step/.12))
    u = np.arange(steps)[:, None]/steps
    while edges:
        p = next(iter(edges))
        direction = min(edges[p])
        path = []
        while p in edges:
            path.append(p)
            options = edges[p]
            direction = next(d % 4 for d in (direction+1, direction, direction-1, direction+2)
                             if d % 4 in options)
            options.remove(direction)
            if not options:
                del edges[p]
            dx, dy = delta[direction]
            p = (p[0]+dx, p[1]+dy)
        if len(path) < 4:
            continue
        a = (np.array(path)-.5)*g.step+g.origin
        mid = (a+np.roll(a, -1, axis=0))*.5
        pts = ((1-u)**2*np.roll(mid, 1, axis=0)[:, None]+2*u*(1-u)*a[:, None]+u**2*mid[:, None])
        pts = pts.reshape(-1, 2)
        # A smooth wavering line through the turf, including on long straights.
        east, north = pts.T.copy()
        pts[:, 0] += .087*np.sin(2.3*north+.4*east)
        pts[:, 1] += .096*np.sin(2.1*east-.5*north)
        inside = np.sum((pts-focus)**2, axis=1) < radius**2
        for line in np.split(pts, np.flatnonzero(np.diff(inside))+1):
            if len(line) > 2 and np.linalg.norm(line[0]-focus) < radius:
                yield line


def fringe(t, mask, patch, focus):
    """Fine tufts straddle the paint boundary. Feet stay on allowed cells."""
    g = real_shapes.Grid.of(t)
    kind = patch["recipe"]
    if kind not in ("wood_edge", "lawn", "reed_bed", "ditch_foot", "hay_meadow", "verge", "pasture"):
        return
    for line in strips(t, mask, focus):
        x, y = line.T
        x = x+.072*np.sin(17*x+12*y)
        y = y+.061*np.sin(20*y-9*x)
        keep = mask[g.cell(x, y)]
        for a, b in zip(x[keep], y[keep]):
            i, j = round(float(a)*100), round(float(b)*100)
            k = (i*73856093 ^ j*19349663 ^ patch["seed"]) % 997
            pid, height = "meadow", .115
            if kind in ("reed_bed", "ditch_foot"):
                pid, height = ("sedge", .48) if k % 5 else ("hay_tuft", .55)
            elif kind == "lawn":
                pid, height = ("trodden", .046) if k % 4 else ("mown", .078)
            elif k % 4 == 0:
                pid, height = "hay_tuft", .39
            yield dict(id=f'{patch["id"]}/fringe/{i}/{j}', kind="plant", role="herbs", plant=pid,
                       place=[float(a), float(b)], turn=k*.021, size=[.025, .025, height*(.65+k/1500)],
                       variant=k % 4, month=patch["month"], why=kind, source="guess")
