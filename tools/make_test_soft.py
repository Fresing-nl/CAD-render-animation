"""Prep P0648 (soft parts): invented springs, bellows and buffers as CAD-like triangle meshes (NumPy only, metres).

Widened from study 0300's ``tools/soft_proto/shapes.py`` (branch ``task/0300-study-soft-parts``): besides the plain
compression spring with closed end turns, a spring with **closed and ground** ends, **only ground** ends (open ends,
ground), a **conical** spring, a spring of **rectangular wire**, a spring **drawn squeezed** (the CAD shows it at its
fitted length), an **extension spring with machine hooks**, and a bellows with flat or round folds. Every maker returns
``(verts, faces, normals, facts)`` – facts are what a reader should find. The import gives a round face as long strips
and a point normal per vertex; these makers do the same.

Prep branch only (``prep/0648-soft-parts``): the build task 0648 turns the makers it keeps into
``tools/make_test_soft.py`` + a STEP test model (``demo_model/geom.write_step``, every part one solid).
"""

from __future__ import annotations

import math

import numpy as np


# ---------------------------------------------------------------------------------------------------------------------
# a swept wire
# ---------------------------------------------------------------------------------------------------------------------

def _frames(path: np.ndarray):
    """A turn-free frame along a path: tangent, and two normals carried along (parallel transport)."""
    tan = np.gradient(path, axis=0)
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    a = np.array([0.0, 0.0, 1.0]) if abs(tan[0, 2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    n1 = np.empty_like(path)
    n1[0] = np.cross(tan[0], a)
    n1[0] /= np.linalg.norm(n1[0])
    for i in range(1, len(path)):
        v = n1[i - 1] - tan[i] * (n1[i - 1] @ tan[i])
        n1[i] = v / np.linalg.norm(v)
    n2 = np.cross(tan, n1)
    return tan, n1, n2


def _sweep(path: np.ndarray, n1: np.ndarray, n2: np.ndarray, section: np.ndarray, sharp: bool):
    """A closed tube along ``path``: ``section`` (S x 2) in the (n1, n2) frame; end caps as fans. ``sharp``: every
    section corner gets its own normals per side (a rectangular wire's flat faces)."""
    S = len(section)
    ring = section[None, :, 0, None] * n1[:, None, :] + section[None, :, 1, None] * n2[:, None, :]
    v = (path[:, None, :] + ring).reshape(-1, 3)
    if sharp:
        # face normals per side: average of the two corners' outward directions is wrong for a box; use the side's
        # own normal at both its corners by duplicating the corners per side
        side_n = np.roll(section, -1, axis=0) - section
        side_n = np.stack([side_n[:, 1], -side_n[:, 0]], 1)
        side_n /= np.linalg.norm(side_n, axis=1)[:, None]
        verts, nrms, faces = [], [], []
        N = len(path)
        for s in range(S):
            a, b = section[s], section[(s + 1) % S]
            nn = side_n[s, 0] * n1 + side_n[s, 1] * n2
            base = sum(len(x) for x in verts)
            pa = path + a[0] * n1 + a[1] * n2
            pb = path + b[0] * n1 + b[1] * n2
            verts.append(np.vstack([pa, pb]))
            nrms.append(np.vstack([nn, nn]))
            for i in range(N - 1):
                a0, a1, b0, b1 = base + i, base + i + 1, base + N + i, base + N + i + 1
                faces += [(a0, b0, b1), (a0, b1, a1)]
        v = np.vstack(verts)
        nrm = np.vstack(nrms)
        f = faces
        v = np.vstack([v, path[0], path[-1]])
        t0 = path[1] - path[0]
        t1 = path[-1] - path[-2]
        nrm = np.vstack([nrm, -t0 / np.linalg.norm(t0), t1 / np.linalg.norm(t1)])
        c0, c1 = len(v) - 2, len(v) - 1
        for s in range(S):
            k0 = s * 2 * N            # corner a of side s at row 0
            k1 = s * 2 * N + N        # corner b of side s at row 0
            f.append((c0, k1, k0))
            f.append((c1, k0 + N - 1, k1 + N - 1))
        return v, np.array(f, np.int32), nrm
    nrm = ring.reshape(-1, 3)
    nrm = nrm / np.linalg.norm(nrm, axis=1)[:, None]
    N = len(path)
    f = []
    for i in range(N - 1):
        for j in range(S):
            a0, a1 = i * S + j, i * S + (j + 1) % S
            b0, b1 = a0 + S, a1 + S
            f += [(a0, a1, b1), (a0, b1, b0)]
    v = np.vstack([v, path[0], path[-1]])
    t0 = path[1] - path[0]
    t1 = path[-1] - path[-2]
    nrm = np.vstack([nrm, -t0 / np.linalg.norm(t0), t1 / np.linalg.norm(t1)])
    c0, c1 = len(v) - 2, len(v) - 1
    last = (N - 1) * S
    for j in range(S):
        f.append((c0, (j + 1) % S, j))
        f.append((c1, last + j, last + (j + 1) % S))
    return v, np.array(f, np.int32), nrm


def _round(r: float, seg: int = 16) -> np.ndarray:
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    return np.stack([r * np.cos(a), r * np.sin(a)], 1)


def _helix_frames(phi, path):
    """The frame a coiled wire is drawn in: n1 outward (radial, square to the tangent), n2 = tangent x n1."""
    tan = np.gradient(path, axis=0)
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    er = np.stack([np.cos(phi), np.sin(phi), 0 * phi], 1)
    n2 = np.cross(tan, er)
    n2 /= np.linalg.norm(n2, axis=1)[:, None]
    n1 = np.cross(n2, tan)
    return n1, n2


def _ground(v: np.ndarray, nrm: np.ndarray, lo: float, hi: float):
    """Grind the ends: every point below ``lo`` / above ``hi`` (z) is put on that plane, its normal along the axis."""
    v = v.copy()
    nrm = nrm.copy()
    b, t = v[:, 2] < lo, v[:, 2] > hi
    v[b, 2], v[t, 2] = lo, hi
    nrm[b] = (0.0, 0.0, -1.0)
    nrm[t] = (0.0, 0.0, 1.0)
    return v, nrm


# ---------------------------------------------------------------------------------------------------------------------
# springs
# ---------------------------------------------------------------------------------------------------------------------

def spring(od=0.040, wire=0.004, free=0.080, turns=10.0, dead=1.0, ends="closed", od_top=None, rect=None,
           per_turn=48, seg=16, hand="right"):
    """A compression spring standing on z = 0, axis +z.

    ``ends``: "closed" (``dead`` closed turns, pitch = wire, at each end – the study's spring), "ground" (closed and
    ground: the same, then the ends ground flat so it stands on a flat ring – the solid length is ``turns`` x wire),
    "open_ground" (no closed turn, the open ends ground flat), "open" (plain cut ends).
    ``od_top``: a conical spring (outer Ø at the top). ``rect``: (axial b, radial t) of a rectangular wire (``wire`` is
    then b: what it stacks to). ``hand``: "right" or "left"."""
    if rect is not None:
        b, t = rect
        wire = b
        radial = t
    else:
        radial = wire
    R0 = (od - radial) / 2
    R1 = R0 if od_top is None else (od_top - radial) / 2
    if ends == "open" or ends == "open_ground":
        dead = 0.0
    active = turns - 2 * dead
    grind = ends in ("ground", "open_ground")
    # the centre line's height: closed turns at pitch = wire; the ground ends start at wire/4 (half the wire ground
    # away at the very end; a plain closed end at wire/2)
    z_lo = wire / 2 if not grind else wire * 0.0
    z_hi = free - z_lo
    h_dead = dead * wire
    h_act = z_hi - z_lo - 2 * h_dead
    pitch = h_act / active
    n = int(turns * per_turn) + 1
    phi = np.linspace(0, 2 * math.pi * turns, n)
    tt = phi / (2 * math.pi)
    zc = z_lo + np.interp(tt, [0, dead, dead + active, turns], [0, h_dead, h_dead + h_act, 2 * h_dead + h_act])
    R = R0 + (R1 - R0) * tt / turns
    sgn = 1.0 if hand == "right" else -1.0
    path = np.stack([R * np.cos(sgn * phi), R * np.sin(sgn * phi), zc], 1)
    n1, n2 = _helix_frames(sgn * phi, path)
    if rect is not None:
        sec = np.array([[t / 2, -b / 2], [t / 2, b / 2], [-t / 2, b / 2], [-t / 2, -b / 2]])
        v, f, nrm = _sweep(path, n1, n2, sec, sharp=True)
    else:
        v, f, nrm = _sweep(path, n1, n2, _round(wire / 2, seg), sharp=False)
    if grind:
        v, nrm = _ground(v, nrm, 0.0, free)
    solid = turns * wire if grind else (turns + 1) * wire
    facts = dict(kind="compression", od=od, od_top=od_top or od, wire=wire, radial=radial, free=free, turns=turns,
                 dead=dead, active=active, pitch=pitch, solid=solid, ends=ends, hand=hand,
                 section="rect" if rect is not None else "round")
    return v, f, nrm, facts


def squeezed(fitted=0.060, **kw):
    """A compression spring drawn at its fitted length (the CAD shows it squeezed): the same turns, a smaller pitch.
    Its real free length is in ``facts['real_free']``; a reader sees only ``fitted``."""
    real = kw.pop("free", 0.080)
    v, f, n, facts = spring(free=fitted, **kw)
    facts["real_free"] = real
    return v, f, n, facts


def extension(od=0.024, wire=0.0025, body_turns=14.0, per_turn=48, seg=12, hook="machine"):
    """An extension spring standing on z = 0: a closed body (pitch = wire) and a machine loop at each end (the last
    turn bent up into a half circle over the axis, in a plane through the axis)."""
    R = (od - wire) / 2
    n = int(body_turns * per_turn) + 1
    phi = np.linspace(0, 2 * math.pi * body_turns, n)
    z0 = R + wire / 2                          # the loop below the body
    zc = z0 + wire * phi / (2 * math.pi)
    body = np.stack([R * np.cos(phi), R * np.sin(phi), zc], 1)
    z_top = zc[-1]

    def loop(at_phi, z_end, up):
        er = np.array([math.cos(at_phi), math.sin(at_phi), 0.0])
        ez = np.array([0.0, 0.0, 1.0 if up else -1.0])
        c = np.array([0.0, 0.0, z_end])
        psi = np.linspace(0.0, math.pi * 1.15, 40)[1:]
        return c[None] + R * (np.cos(psi)[:, None] * er[None] + np.sin(psi)[:, None] * ez[None])

    top = loop(phi[-1], z_top, True)
    bot = loop(phi[0], zc[0], False)[::-1]
    path = np.vstack([bot, body, top])
    # smooth the two bends a little (a real hook has a bend radius)
    k = np.ones(5) / 5
    sm = np.stack([np.convolve(np.pad(path[:, i], 2, mode="edge"), k, "valid") for i in range(3)], 1)
    _tan, n1, n2 = _frames(sm)
    v, f, nrm = _sweep(sm, n1, n2, _round(wire / 2, seg), sharp=False)
    free = float(v[:, 2].max() - v[:, 2].min())
    facts = dict(kind="extension", od=od, wire=wire, turns=body_turns, body=float(z_top - zc[0] + wire),
                 free=free, pitch=wire, active=body_turns, dead=0.0, solid=free, section="round", hand="right")
    v = v - [0.0, 0.0, v[:, 2].min()]
    return v, f, nrm, facts


# ---------------------------------------------------------------------------------------------------------------------
# solids of revolution: bellows, buffers
# ---------------------------------------------------------------------------------------------------------------------

def revolve(profile, seg=48):
    """A closed solid of revolution about +z from a profile [(r, z), …] running from the axis round to the axis; one
    strip per profile edge with its own vertices (CAD faces kept apart)."""
    prof = np.asarray(profile, float)
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    verts, faces, nrms = [], [], []
    for i in range(len(prof) - 1):
        (r0, z0), (r1, z1) = prof[i], prof[i + 1]
        dr, dz = r1 - r0, z1 - z0
        nr, nz = dz, -dr
        ln = math.hypot(nr, nz) or 1.0
        nr, nz = nr / ln, nz / ln
        base = sum(len(x) for x in verts)
        ring0 = np.stack([r0 * np.cos(a), r0 * np.sin(a), np.full(seg, z0)], 1)
        ring1 = np.stack([r1 * np.cos(a), r1 * np.sin(a), np.full(seg, z1)], 1)
        verts.append(np.vstack([ring0, ring1]))
        nn = np.stack([nr * np.cos(a), nr * np.sin(a), np.full(seg, nz)], 1)
        nrms.append(np.vstack([nn, nn]))
        for j in range(seg):
            k = (j + 1) % seg
            a0, a1, b0, b1 = base + j, base + k, base + seg + j, base + seg + k
            if r0 > 1e-9:
                faces.append((a0, a1, b1) if r1 > 1e-9 else (a0, a1, b0))
                if r1 > 1e-9:
                    faces.append((a0, b1, b0))
            elif r1 > 1e-9:
                faces.append((a0, b1, b0))
    return np.vstack(verts), np.array(faces, np.int32), np.vstack(nrms)


def bellows(od=0.050, idia=0.030, length=0.120, folds=10, cuff=0.012, round_folds=False, seg=40):
    """A bellows (folding boot): two plain cuffs of the inner Ø and ``folds`` folds between OD and ID – V folds, or
    round ones (each flank drawn with 4 points, as a spline face meshes). Drawn as the outer skin with flat ends."""
    ro, ri = od / 2, idia / 2
    prof = [(0, 0), (ri, 0), (ri, cuff)]
    pitch = (length - 2 * cuff) / folds
    z = cuff
    for _ in range(folds):
        if round_folds:
            for s in np.linspace(0, 1, 9)[1:]:
                prof.append((ri + (ro - ri) * math.sin(math.pi * s) ** 1.0, z + pitch * s))
        else:
            prof += [(ro, z + pitch / 2), (ri, z + pitch)]
        z += pitch
    prof += [(ri, length), (0, length)]
    v, f, n = revolve(prof, seg=seg)
    return v, f, n, dict(kind="bellows", od=od, id=idia, length=length, folds=folds, cuff=cuff)


def buffer(d=0.030, h=0.025, ch=0.003, rows=1, seg=48):
    """A rubber buffer (bump stop): a cylinder with a chamfered top, the side one strip high (as an import gives it)."""
    r = d / 2
    side = [(r, (h - ch) * i / rows) for i in range(1, rows + 1)]
    v, f, n = revolve([(0, 0), (r, 0)] + side + [(r - ch, h), (0, h)], seg=seg)
    return v, f, n, dict(kind="block", d=d, h=h)


# ---------------------------------------------------------------------------------------------------------------------
# the set the prep reads (name -> maker call)
# ---------------------------------------------------------------------------------------------------------------------

SET = {
    "closed": lambda: spring(),
    "closed_ground": lambda: spring(ends="ground", turns=9.5),
    "open_ground": lambda: spring(ends="open_ground", turns=8.0, od=0.032, wire=0.003, free=0.050),
    "open": lambda: spring(ends="open", turns=6.5, od=0.025, wire=0.002, free=0.040),
    "conical": lambda: spring(od=0.050, od_top=0.030, wire=0.004, free=0.070, turns=7.0),
    "rect_wire": lambda: spring(od=0.040, rect=(0.006, 0.003), free=0.090, turns=8.0, dead=1.0, ends="ground"),
    "squeezed": lambda: squeezed(fitted=0.060, free=0.080),
    "left_hand": lambda: spring(hand="left", turns=12.25, od=0.020, wire=0.0018, free=0.060),
    "extension": lambda: extension(),
    "bellows_v": lambda: bellows(),
    "bellows_round": lambda: bellows(round_folds=True, folds=7, od=0.070, idia=0.040, length=0.100, cuff=0.010),
    "buffer": lambda: buffer(),
}


def placed(name: str, angle_deg: float = 40.0, at=(0.31, -0.12, 0.47)):
    """A shape of ``SET`` turned by an angle about a tilted line and moved: the import's coordinates are never the
    spring's own. Returns (verts, faces, normals, facts, matrix 4x4 that was applied)."""
    v, f, n, facts = SET[name]()
    ax = np.array([0.3, -0.5, 0.81])
    ax /= np.linalg.norm(ax)
    a = math.radians(angle_deg)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    Rm = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
    M = np.eye(4)
    M[:3, :3] = Rm
    M[:3, 3] = at
    return v @ Rm.T + at, f, n @ Rm.T, facts, M
