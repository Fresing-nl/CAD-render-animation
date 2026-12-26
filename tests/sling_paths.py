"""Task 0603: hand-made wrap paths (the dict form of tasks/0602/WRAP-PATH.md) round simple invented parts – a pipe,
a box beam – for ``tests/test_lifting_shapes.py`` and the pictures of ``tasks/0603/``. Nothing here imports
``core/lifting_wrap``: the shapes are tested on paths written out by hand."""

from __future__ import annotations

import math

import numpy as np

from fresing_render.core import lifting_shapes as S

COLOURS = ((1.0, "violet"), (2.0, "green"), (3.0, "yellow"), (4.0, "grey"), (5.0, "red"), (6.0, "brown"),
           (8.0, "blue"), (1e9, "orange"))


def colour_of(wll_t: float) -> str:
    return next(name for top, name in COLOURS if wll_t <= top + 1e-9)


def sling(kind: str, wll_t: float, length: float, d_mm: float = 10.0) -> dict:
    if kind == "chain":
        d = d_mm / 1000.0
        return {"kind": "chain", "strands": 1, "strand_width": 3.35 * d, "lay_width": 3.35 * d, "thickness": 3.35 * d,
                "diameter": d, "length": length, "wll": wll_t * 1000.0, "colour": ""}
    out = {"kind": kind, "length": length, "wll": wll_t * 1000.0, "colour": colour_of(wll_t)}
    out.update(S.sling_sizes(kind, wll_t))
    return out


def section_round(radius: float, n: int = 120):
    """A round section in its plane (2D, counter-clockwise): points and outward normals."""
    a = np.linspace(0.0, 2 * math.pi, n, endpoint=False)
    nrm = np.c_[np.cos(a), np.sin(a)]
    return radius * nrm, nrm


def section_facets(radius: float, n: int = 48):
    """A round section as a part's mesh has it: ``n`` flats. Every vertex is three points at one place with the
    normal of the flat before it, the one between and the flat after it (grown by the sling's thickness they are the
    small arc round the vertex – what 0602's core hands over on a faceted part)."""
    P, Nn = [], []
    for k in range(n):
        a = 2 * math.pi * k / n
        v = (radius * math.cos(a), radius * math.sin(a))
        for da in (-math.pi / n, 0.0, math.pi / n):
            P.append(v)
            Nn.append((math.cos(a + da), math.sin(a + da)))
    return np.array(P), np.array(Nn)


def section_box(width: float, height: float, corner: float, per_corner: int = 8, per_side: int = 6):
    """A box section with rounded corners (2D, counter-clockwise, its middle at 0)."""
    hx, hy = width / 2 - corner, height / 2 - corner
    P, Nn = [], []
    for k, (cx, cy) in enumerate(((hx, hy), (-hx, hy), (-hx, -hy), (hx, -hy))):
        a0 = k * math.pi / 2
        for a in np.linspace(a0, a0 + math.pi / 2, per_corner + 1):
            P.append((cx + corner * math.cos(a), cy + corner * math.sin(a)))
            Nn.append((math.cos(a), math.sin(a)))
        nxt = ((-hx, hy), (-hx, -hy), (hx, -hy), (hx, hy))[k]
        a1 = a0 + math.pi / 2
        p0 = np.array((cx + corner * math.cos(a1), cy + corner * math.sin(a1)))
        p1 = np.array((nxt[0] + corner * math.cos(a1), nxt[1] + corner * math.sin(a1)))
        for f in np.linspace(0.0, 1.0, per_side + 2)[1:-1]:
            P.append(tuple(p0 + (p1 - p0) * f))
            Nn.append((math.cos(a1), math.sin(a1)))
    return np.array(P), np.array(Nn)


def _tangent(P, p, side: int) -> int:
    """The hull point where a line from p touches the section: side +1 = the one seen on the left."""
    v = P - p
    ang = np.arctan2(v[:, 1], v[:, 0])
    ref = math.atan2(-p[1] + P[:, 1].mean(), -p[0] + P[:, 0].mean())
    d = (ang - ref + math.pi) % (2 * math.pi) - math.pi
    return int(np.argmax(d * side))


def wrap(sec, sling_: dict, hitch: str, hook2, origin=(0.0, 0.0, 0.0), axis=(1.0, 0.0, 0.0), up=(0.0, 0.0, 1.0),
         wraps: int = 1, hook_off: float = 0.0, target: str = "crane_hook", padded=()) -> dict:
    """A wrap path round a section (points, normals) grown by half the sling's thickness. The plane: e1 = up × axis…
    2D (x, y) → origin + x e1 + y e2 with e2 = up. ``hook2``: the top in the plane; ``hook_off``: the top moved along
    the axis (a leaning leg). A choke sits where its three pulls balance on the line to the hook (bisection)."""
    P2, N2 = sec
    th = sling_["thickness"]
    G = P2 + N2 * th / 2
    axis = S._unit(np.asarray(axis, float))
    e2 = S._unit(np.asarray(up, float))
    e1 = np.cross(e2, axis)
    origin = np.asarray(origin, float)
    to3 = lambda q: origin + np.outer(q[:, 0], e1) + np.outer(q[:, 1], e2)          # noqa: E731
    n = len(G)
    hook2 = np.asarray(hook2, float)
    top = origin + hook2[0] * e1 + hook2[1] * e2 + hook_off * axis

    def arc(i, j):
        k = (j - i) % n
        idx = (i + np.arange(k + 1)) % n
        return idx
    if hitch == "basket":
        r, l = _tangent(G, hook2, -1), _tangent(G, hook2, +1)
        idx = arc(r, l)                                   # from one tangent point down under the part to the other
        C = None
    else:
        c0 = G.mean(axis=0)
        dirn = (hook2 - c0) / np.linalg.norm(hook2 - c0)
        reach = float(((G - c0) @ dirn).max())

        def err(s):
            C = c0 + dirn * s
            r, l = _tangent(G, C, -1), _tangent(G, C, +1)
            u = (hook2 - C) / np.linalg.norm(hook2 - C)
            dt = (G[l] - C) / np.linalg.norm(G[l] - C)
            de = (G[r] - C) / np.linalg.norm(G[r] - C)
            sres = u + dt
            return float(sres[0] * -de[1] + sres[1] * de[0]), C, r, l
        lo, hi = reach * 1.0005, reach * 3.0
        e_lo = err(lo)[0]
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            if (err(mid)[0] > 0) == (e_lo > 0):
                lo = mid
            else:
                hi = mid
        _, C, r, l = err(0.5 * (lo + hi))
        idx = arc(r, l)                                   # the eye's piece to r, under the part, back up from l
    body2, nrm2 = G[idx], N2[idx]
    body, nrm = to3(body2), np.outer(nrm2[:, 0], e1) + np.outer(nrm2[:, 1], e2)
    if wraps == 2:
        full = (np.arange(n + 1) + idx[0]) % n
        pitch = sling_["lay_width"] * 1.1
        turn3 = to3(G[full])
        turnn = np.outer(N2[full][:, 0], e1) + np.outer(N2[full][:, 1], e2)
        body = np.vstack([turn3[:-1], body])
        run = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(body, axis=0), axis=1))]
        turn = float(np.linalg.norm(np.diff(turn3, axis=0), axis=1).sum())
        body = body + ((run - run[-1] / 2) / turn * pitch)[:, None] * axis  # a helix: one lay width a turn
        nrm = np.vstack([turnn[:-1], nrm])
    C3 = None if C is None else origin + C[0] * e1 + C[1] * e2
    corners = [{"at": (origin + c[0] * e1 + c[1] * e2).tolist(), "radius": float(rad), "turn": 90.0, "sharp": True,
                "padded": True} for c, rad in padded]
    return assemble(sling_, hitch, body, nrm, axis, e1, e2, origin, top, C3, wraps, target, corners)


def assemble(sling_: dict, hitch: str, body, nrm, axis, e1, e2, origin, top, C3=None, wraps: int = 1,
             target: str = "crane_hook", corners=()) -> dict:
    """The dict form from the line on the part (``body``, its outward normals ``nrm``), the top and – a choke – the
    choke point."""
    body, nrm = np.asarray(body, float), np.asarray(nrm, float)
    axis, top = np.asarray(axis, float), np.asarray(top, float)
    m = len(body)
    role = {"round_sling": "bight", "web_sling": "eye", "chain": "link"}[sling_["kind"]]
    if hitch == "basket":
        pts = np.vstack([top, body, top])
        on = np.r_[False, np.ones(m, bool), False]
        stretches = [{"what": "leg", "first": 0, "last": 1}, {"what": "on_part", "first": 1, "last": m},
                     {"what": "leg", "first": m, "last": m + 1}]
        tops = [{"role": role, "target": target, "node": "n1", "point": top.tolist(), "point_rest": top.tolist(),
                 "index": 0},
                {"role": role, "target": target, "node": "n1", "point": top.tolist(), "point_rest": top.tolist(),
                 "index": m + 1}]
        choke = None
    else:
        C3 = np.asarray(C3, float)
        pts = np.vstack([C3, body, C3, top])
        on = np.r_[False, np.ones(m, bool), False, False]
        stretches = [{"what": "free", "first": 0, "last": 1}, {"what": "on_part", "first": 1, "last": m},
                     {"what": "free", "first": m, "last": m + 1}, {"what": "leg", "first": m + 1, "last": m + 2}]
        tops = [{"role": role, "target": target, "node": "n1", "point": top.tolist(), "point_rest": top.tolist(),
                 "index": m + 2}]
        u3 = S._unit(top - C3)
        dt3 = S._unit(body[-1] - C3)
        choke = {"point": C3.tolist(), "index_eye": 0, "index_through": m + 1,
                 "passes": {"round_sling": "bight_through_bight", "web_sling": "band_through_eye",
                            "chain": "hook_on_chain"}[sling_["kind"]],
                 "angle": math.degrees(math.acos(max(-1.0, min(1.0, float(u3 @ dt3))))), "natural": True, "slid": 0.0,
                 "lean": math.degrees(math.asin(max(-1.0, min(1.0, float(u3 @ axis)))))}
    # normals / side carried along off the part
    T = S._tangents(pts, False)
    Nn = np.zeros_like(pts)
    Nn[on] = nrm
    first, last = int(np.flatnonzero(on)[0]), int(np.flatnonzero(on)[-1])
    for i in range(first - 1, -1, -1):
        Nn[i] = Nn[i + 1]
    for i in range(last + 1, len(pts)):
        Nn[i] = Nn[i - 1]
    sq = S._unit(Nn - T * (Nn * T).sum(1, keepdims=True))
    Nn = np.where(on[:, None], S._unit(Nn), sq)       # on the part: the part's own normal, as 0602 hands it over
    Sd = np.tile(axis, (len(pts), 1))
    off = S._unit(Sd - T * (Sd * T).sum(1, keepdims=True))            # in the free run: kept square to the line
    Sd = np.where(on[:, None], Sd, off)
    d = dict(sling_)
    d.update({"end": "n9", "name": "A", "hitch": hitch, "wraps": wraps, "points": pts.tolist(), "normal": Nn.tolist(),
              "side": Sd.tolist(), "on_part": [bool(x) for x in on], "stretches": stretches, "tops": tops,
              "choke": choke, "corners": list(corners),
              "plane": {"origin": np.asarray(origin, float).tolist(), "axis": axis.tolist(),
                        "e1": np.asarray(e1, float).tolist(), "e2": np.asarray(e2, float).tolist()},
              "pose": np.eye(4).tolist(), "lean": 0.0, "rating": {"wll": sling_["wll"], "factor": 1.0, "words": "",
                                                                 "checks": []}, "notes": []})
    return d
