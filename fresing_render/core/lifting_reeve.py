"""The hoist rope reeved in its falls (task 0232, Lifting lane L5) – plain Python + NumPy, no Blender.

A crane's hook block hangs in ``falls`` parts of line. The rope comes off the winch drum, runs up to the boom head,
over the head's **lead sheave**, down to the first block sheave, round it, up over the next head sheave … and ends
at the **dead end**: on the head when the falls are even, on the block when they are odd. So ``falls`` = 8 has 4 head
sheaves (the lead sheave and three more) and 4 block sheaves; 7 falls have 4 head and 3 block sheaves.

**Frames** (``Reeving``): the head frame has its origin on the head sheaves' axle, in the middle of them; x points
along the boom (seen from above), y along the axle, z up. The block frame is the same at the block sheaves' axle;
the drum frame at the drum's axle (x, y, z as the head's at the CAD pose). Sheave k of n lies at
y = (k − (n − 1) / 2) · pitch. Ropes going down leave a sheave on its +x side, ropes going up on its −x side; the
falls are the straight lines between them (they lean a little across where a head and a block sheave are not in
line). ``path`` gives the rope's middle line as points, each in one frame: a drawing whose points follow their
frames (Blender: hooks) stays right whatever the hoist does, because only the straight falls change length.

**Paying out.** Lowering the hook by dh pays out falls x dh of rope off the drum (``payout``). The drum's layers come
from ``core/spool.py`` (``drum_table``): the turn of the drum and the outside of the rope on it for every hoist value.

**Two ropes, guide rollers** (task 0833e). A big crane's block hangs on **two ropes** (``ropes`` = 2), each from a winch of
its own on one shaft: each has half of the falls, its lead sheave in the middle of the head and its dead end outside,
the one the other's mirror picture. ``guides`` (``Guide``) are the rollers the lead runs over on its way along the boom,
each riding on a joint. The lead can run over or under a roller. In older files the
last one is the lead sheave itself where the lead comes onto it: that point turns with the boom, the point where the rope
leaves it hangs plumb, so the arc between is drawn in two pieces, one in each frame (they lie on one another in the
groove while the boom is flat). A crane file without them is reeved as before: straight from the drum to the lead sheave.

**Line pull** (check C10 in ``core/lifting.py``): gross / (falls x E), E the reeving efficiency of API RP 9B.

Units: m, rad.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import lifting, spool as S

ARC_STEP = math.radians(12.0)     # rad: the points round a sheave this far apart


def sheaves_for(falls: int) -> tuple[int, int, str]:
    """(head sheaves, block sheaves, dead end 'head' | 'block') for a rope in ``falls`` parts of line."""
    n = int(falls)
    if n < 1:
        raise ValueError("The rope needs at least one fall.")
    return 1 + (n - 1) // 2, n // 2, ("head" if n % 2 == 0 else "block")


def payout(falls: int, dh: float) -> float:
    """Rope off the drum when the hook goes down by dh (m): falls x dh."""
    return int(falls) * float(dh)


def efficiency(falls: int, k: float = lifting.K_ROLLER) -> float:
    """Reeving efficiency (API RP 9B) with as many sheaves as falls (the lead sheave counted)."""
    return lifting.reeving_efficiency(falls, None, k)


def line_pull(gross: float, falls: int, k: float = lifting.K_ROLLER) -> float:
    """The pull in the line from the drum, kg (as a mass): gross / (falls x E)."""
    return float(gross) / (int(falls) * efficiency(falls, k))


@dataclass(frozen=True)
class Guide:
    """A roller on the lead's way (m, rad): ``centre`` in the crane's CAD pose, ``r`` the rope's middle round it, the rope
    lies on it from angle ``a0`` to ``a1`` (x-z plane of the CAD pose, from +x towards +z, clockwise = falling), ``y`` where
    across; it rides on the crane's joint ``joint``."""
    joint: str
    centre: tuple
    r: float
    a0: float
    a1: float
    y: float = 0.0
    name: str = ""
    under: bool = False


@dataclass
class Reeving:
    """A crane's reeving, m. ``head_r`` / ``block_r``: the rope's middle round a sheave (sheave radius − half a rope);
    ``drum_r``: the drum's barrel radius; ``drum_w``: between its flanges. ``falls`` are ONE rope's; ``ropes``: how many
    ropes the block hangs on (1 or 2)."""
    falls: int
    head_r: float
    block_r: float
    head_pitch: float
    block_pitch: float
    rope_d: float
    drum_r: float = 0.3
    drum_w: float = 0.8
    k: float = lifting.K_ROLLER
    ropes: int = 1
    dead: float = 0.0              # the dead end beside the last sheave (0: one pitch)
    drum_y: float = 0.0            # two ropes: their drums' middles at -/+ this
    leave: float | None = None     # rad: where the rope leaves the drum (None: worked out from the pose)
    guides: tuple = ()             # ``Guide``s in the order the lead passes them
    own_drum: bool = False         # the drum is a part of the crane's model: only the rope on it is drawn (task 0858b)
    onto: float | None = None      # rad: where the plumb piece of the lead sheave's arc begins (with ``guides``)

    head_centre: tuple = ()      # live guides (1023d): CAD centres for the unposed drawing
    drum_centre: tuple = ()

    @property
    def total(self) -> int:
        """The falls of all the ropes together."""
        return self.falls * self.ropes

    @property
    def head(self) -> int:
        return sheaves_for(self.falls)[0]

    @property
    def block(self) -> int:
        return sheaves_for(self.falls)[1]

    @property
    def dead_end(self) -> str:
        return sheaves_for(self.falls)[2]


def from_data(d: dict, falls: int) -> Reeving:
    """A Reeving from a crane file's ``reeving`` table (mm, as the files write lengths for the rig) and its falls."""
    mm = 0.001
    rope = float(d.get("rope_d", 16.0)) * mm
    head_r = float(d["head_r"]) * mm
    block_r = float(d["block_r"]) * mm
    drum = d.get("drum") if isinstance(d.get("drum"), dict) else {}      # its own size (task 0848: it was never read)
    ropes = ropes_in(d, falls)
    guides = tuple(Guide(str(q["joint"]), tuple(float(v) * mm for v in q["centre"]), float(q["r"]) * mm,
                         math.radians(float(q.get("from", 0.))), math.radians(float(q.get("to", 0.))), float(q.get("y", 0.0)) * mm,
                         str(q.get("name", "")), bool(q.get("under"))) for q in d.get("guides") or [])
    leave, onto = drum.get("leave"), d.get("onto")
    return Reeving(falls=int(falls) // ropes, head_r=head_r, block_r=block_r,
                   head_pitch=float(d.get("head_pitch", max(2.5 * rope * 1000, 40.0))) * mm,
                   block_pitch=float(d.get("block_pitch", max(2.5 * rope * 1000, 40.0))) * mm,
                   rope_d=rope, drum_r=float(drum.get("r") or 300.0) * mm, drum_w=float(drum.get("w") or 800.0) * mm,
                   k=float(d.get("k", lifting.K_ROLLER)), ropes=ropes, dead=float(d.get("dead_end", 0.0)) * mm,
                   drum_y=float(drum.get("y") or 0.0) * mm, guides=guides, own_drum=drum.get("own") is True,
                   head_centre=tuple(float(v) * mm for v in d.get("head_centre") or ()),
                   drum_centre=tuple(float(v) * mm for v in drum.get("centre") or ()),
                   leave=None if leave is None else math.radians(float(leave)),
                   onto=None if onto is None else math.radians(float(onto)))


def ropes_in(d: dict | None, falls: int) -> int:
    """How many ropes a crane file's ``reeving`` table says the block hangs on: 2 only when the falls divide by it."""
    try:
        n = int((d or {}).get("ropes", 1) or 1)
    except (TypeError, ValueError):
        return 1
    return n if n == 2 and int(falls) % 4 == 0 and int(falls) >= 4 else 1


def guess(rig, drum: dict | None = None) -> dict:
    """A reeving table (mm, a crane file's ``reeving``) for a crane whose file has none (an own crane set up from its
    STEP): sheaves and drum of a usual size, the drum a little behind and below the boom's foot, turning with the
    slew. ``rig``: ``lifting_reach.Rig``. Marked ``"guessed": true``. ``drum`` (task 0858b): the crane's own winch drum, as
    Set up a crane read it from the picked part."""
    if drum is not None:
        return {**guess(rig), "drum": dict(drum)}
    luff = np.asarray(rig._p[rig.role["luff"]], float)
    d = 16.0
    if getattr(rig, "frame", False):                        # task 0858b: an A-frame's winch stands on deck
        c = rig.lead if rig.lead is not None else luff - 0.8 * rig.leg * rig.out
        return {"units": "mm", "rope_d": d, "head_r": 250.0, "block_r": 200.0, "head_pitch": 3 * d, "block_pitch": 3 * d,
                "block_above_hook": 800.0, "drum": {"centre": [round(float(v), 1) for v in c], "r": 250.0, "w": 600.0,
                                                    "joint": None}, "k": lifting.K_ROLLER, "guessed": True}
    return {"units": "mm", "rope_d": d, "head_r": 250.0, "block_r": 200.0, "head_pitch": 3 * d, "block_pitch": 3 * d,
            "block_above_hook": 800.0,
            "drum": {"centre": [round(float(luff[0] - 1200.0), 1), 0.0, round(float(max(luff[2] - 900.0, 600.0)), 1)],
                     "r": 250.0, "w": 600.0, "joint": rig.role["slew"]},
            "k": lifting.K_ROLLER, "guessed": True}


def ys(n: int, pitch: float) -> np.ndarray:
    return (np.arange(n) - (n - 1) / 2.0) * pitch


def rope_ys(rv: Reeving, n: int, pitch: float, rope: int = 0) -> np.ndarray:
    """Where across one rope's ``n`` sheaves stand, its lead sheave first. Two ropes: from the middle outwards, the first
    rope towards -y, the second towards +y."""
    if rv.ropes < 2:
        return ys(n, pitch)
    return (np.arange(n) + 0.5) * pitch * (1.0 if rope else -1.0)


def _arc(r: float, y: float, a0: float, a1: float, count=None) -> list:
    """Points round a sheave of rope radius r at y, from angle a0 to a1 (x-z plane, angle from +x towards +z)."""
    n = count or max(2, int(math.ceil(abs(a1 - a0) / ARC_STEP)) + 1)
    return [np.array([r * math.cos(a), y, r * math.sin(a)]) for a in np.linspace(a0, a1, n)]


def tangent_in(r: float, p) -> float:
    """The angle on a sheave (radius r, centre 0, x-z plane) where a rope coming straight from the point p (x, z)
    touches it and then runs round over the top towards +x (clockwise seen along +y). Between 0 and 2 pi."""
    px, pz = float(p[0]), float(p[1])
    rho = math.hypot(px, pz)
    if rho <= r:
        return math.pi / 2
    phi = math.atan2(pz, px)
    al = math.acos(r / rho)
    best = None
    for th in (phi + al, phi - al):
        T = np.array([r * math.cos(th), r * math.sin(th)])
        travel = np.array([math.sin(th), -math.cos(th)])        # clockwise direction at th
        if float((T - np.array([px, pz])) @ travel) > 0:
            best = th
    th = best if best is not None else phi + al
    return th % (2 * math.pi)


def tangent_out(r: float, p) -> float:
    """The angle on a drum (radius r) where a rope running off its top towards the point p (x, z) leaves it."""
    px, pz = float(p[0]), float(p[1])
    rho = math.hypot(px, pz)
    if rho <= r:
        return math.pi / 2
    phi = math.atan2(pz, px)
    al = math.acos(r / rho)
    cands = [phi + al, phi - al]
    return max(cands, key=lambda th: math.sin(th))               # the upper one: the rope comes off the top


def lead_wheels(rv, rope, rd):
    """Frame, signed pitch radius, lane and CAD centre in order of travel.
    Negative radius means the rope passes underneath, reversing the bend."""
    side = -1 if rv.ropes > 1 and not rope else 1
    y = rope_ys(rv, rv.head, rv.head_pitch, rope)[0]
    # Two drums: pay off just inside each inner flange. The drum centre
    # itself is too far outboard to feed the first roller at a low fleet angle.
    yd = (side * (rv.drum_y - rv.drum_w / 2 + rv.rope_d) if rv.ropes > 1
          else _in(y, rv.drum_w / 2 - rv.rope_d))
    yield "drum", rd, yd, rv.drum_centre
    for i, g in enumerate(rv.guides, 1):
        yield f"guide {i}", -g.r if g.under else g.r, side * g.y, g.centre
    yield "head", rv.head_r, y, rv.head_centre


def _lead(rv, rope, rd, frames):
    """Common tangents in the plane normal to the axles. Share the
    normal at both ends of a span, even across a reverse bend."""
    wheels = list(lead_wheels(rv, rope, rd))
    if frames is None:
        frames = {}
        for key, _, _, centre in wheels:
            frames[key] = np.eye(4)
            frames[key][:3, 3] = centre
    head = frames["head"]
    scale = np.linalg.norm(head[:3, 1])
    rot = head[:3, :3] / scale
    centres = [rot.T @ (frames[k][:3, 3] - head[:3, 3]) / scale for k, *_ in wheels]
    angles = []
    for i, (a, b) in enumerate(zip(centres, centres[1:])):
        dx, _, dz = b - a
        cos = (wheels[i][1] - wheels[i + 1][1]) / math.hypot(dx, dz)
        angles.append(math.atan2(dz, dx) + math.acos(max(-1., min(1., cos))))
    angles.append(0.)  # first fall leaves the head vertically
    # Fixed topology over the entire stroke. The telescopic boom has
    # at most 72°, 3°, 90° and 86° of wrap, respectively. A folding
    # loader can require nearly half a turn at the last sheave.
    mobile = tuple(g.name for g in rv.guides) == ("boom foot", "boom mouth", "boom head")
    for i, (key, r, y, _) in enumerate(wheels):
        end = angles[i]
        sweep = math.remainder(angles[i - 1] - end, math.tau) if i else 0.
        local = frames[key][:3, :3].T @ rot / scale
        count = (0, 8, 2, 9, 9)[i] if mobile else (16 if key == "head" else 11)
        points = _arc(r, y, end + sweep, end, count) if i else [np.array([rd * math.cos(end), y, rd * math.sin(end)])]
        for point in points:
            yield key, local @ point


def path(rv: Reeving, drum_in_head, head_in_drum, drum_out: float | None = None, rope: int = 0, *, frames=None) -> list:
    """The rope's middle line from the drum to the dead end: a list of (frame, point) with frame 'drum', 'head' or
    'block' and the point in that frame (m). ``drum_in_head``: the drum's centre in the head frame (to find where the
    lead comes onto the lead sheave); ``head_in_drum``: the head's centre in the drum frame. ``drum_out``: the rope's
    radius on the drum (default: its first layer). ``rope``: 0, or 1 = the second of two. With guide rollers there are
    frames 'guide 1', 'guide 2' … between drum and head, each with its origin on its roller's axle.
    Supply their current 4 × 4 transforms in frames for moving tangents, or omit for the CAD pose."""
    hy = rope_ys(rv, rv.head, rv.head_pitch, rope)
    by = rope_ys(rv, max(rv.block, 1), rv.block_pitch, rope)
    side = -1.0 if rv.ropes > 1 and rope == 0 else 1.0
    dead = side * (rv.dead or rv.head_pitch)
    R, r = rv.head_r, rv.block_r
    rd = rv.drum_r + rv.rope_d / 2 if drum_out is None else float(drum_out)
    dh = np.asarray(drum_in_head, float)
    hd = np.asarray(head_in_drum, float)
    out = []
    live = rv.guides and rv.head_centre
    if live:
        out.extend(_lead(rv, rope, rd, frames))
    elif rv.guides and rv.leave is not None:
        yd = side * rv.drum_y if rv.ropes > 1 else _in(hy[0], 0.5 * rv.drum_w - rv.rope_d)
        out.append(("drum", np.array([rd * math.cos(rv.leave), yd, rd * math.sin(rv.leave)])))
        for k, q in enumerate(rv.guides, 1):
            y = side * q.y if rv.ropes > 1 else q.y
            out += [(f"guide {k}", p) for p in _arc(q.r, y, q.a0, q.a1)]
        th_in = rv.onto if rv.onto is not None else math.pi / 4
    else:
        # the lead: off the drum's top towards the lead sheave, onto it, over its top to the +x side
        # where the lead touches the lead sheave, seen from the drum (two rounds: each tangent depends on the other)
        th_in = tangent_in(R, (dh[0], dh[2]))
        for _ in range(3):
            t_head = np.array([R * math.cos(th_in), R * math.sin(th_in)])           # head frame (x, z)
            th_out = tangent_out(rd, (hd[0] + t_head[0], hd[2] + t_head[1]))
            t_drum = np.array([rd * math.cos(th_out), rd * math.sin(th_out)])         # drum frame
            th_in = tangent_in(R, (dh[0] + t_drum[0], dh[2] + t_drum[1]))
        out.append(("drum", np.array([t_drum[0], side * rv.drum_y if rv.ropes > 1 else hy[0], t_drum[1]])))
    if not live:
        out += [("head", p) for p in _arc(R, hy[0], th_in, 0.0)]
    hi, bi = 0, 0
    for i in range(1, rv.falls + 1):
        if i % 2 == 1:                                    # down from head sheave hi (+x side)
            if i < rv.falls:
                out += [("block", p) for p in _arc(r, by[bi], 0.0, -math.pi)]
            else:                                         # odd falls: the dead end on the block, at its axle
                ya = (by[-1] + rv.block_pitch) if rv.block else 0.0
                out.append(("block", np.array([r, ya, 0.0])))
        else:                                             # up from block sheave bi (-x side)
            if i < rv.falls:
                hi += 1
                out += [("head", p) for p in _arc(R, hy[hi], math.pi, 0.0)]
                bi += 1
            else:                                         # even falls: the dead end on the head
                out.append(("head", np.array([-R, hy[-1] + dead, 0.0])))
    return out


def _in(v: float, most: float) -> float:
    return max(-abs(most), min(abs(most), float(v)))


def falls_of(points) -> int:
    """How many straight pieces of a ``path`` run between the head and the block (= the falls)."""
    n = 0
    for (fa, _), (fb, _) in zip(points, points[1:]):
        if {fa, fb} == {"head", "block"}:
            n += 1
    return n


def sheave_list(rv: Reeving) -> list:
    """(frame, y, rope radius) of every sheave, both ropes': the head's, then the block's."""
    return ([("head", float(y), rv.head_r) for y in ys(rv.ropes * rv.head, rv.head_pitch)]
            + [("block", float(y), rv.block_r) for y in ys(rv.ropes * rv.block, rv.block_pitch)])


# ---------------------------------------------------------------------------------------------------------------------
# the drum

@dataclass
class DrumTable:
    hoist: np.ndarray      # m, the hoist joint's value (0 = hook highest)
    angle: np.ndarray      # rad, the drum's turn about its axle (grows as rope pays out)
    outside: np.ndarray    # m, the outside radius of the rope on the drum
    wound0: float          # m of rope on the drum at hoist 0
    layers: int


def drum_spool(rv: Reeving, layers: int) -> S.Spool:
    d = rv.rope_d
    return S.Spool(kind=S.DRUM, d=d, r1=rv.drum_r + d / 2.0, a_lo=-rv.drum_w / 2.0, a_hi=rv.drum_w / 2.0,
                   layers=int(layers))


def drum_table(rv: Reeving, hmax: float, dead_turns: float = 3.0) -> DrumTable:
    """The drum's turn and the rope's outside radius for hoist values 0 … hmax (the hoist joint's value: 0 = the hook
    at its highest = the drum fullest; hmax = the hook lowest, only ``dead_turns`` left on the drum). Every metre the
    hook goes down pays falls metres off (spool.py's drum, layer by layer)."""
    hmax = max(float(hmax), 1e-3)
    d = rv.rope_d
    w0 = rv.falls * hmax + dead_turns * 2 * math.pi * (rv.drum_r + d / 2.0)
    # the fewest layers that hold it, looked for from a guess (task 0833e: a drum of 15 layers wound anew for each of them
    # took 7 s): one layer's rope is about its turns round its middle
    layers, held = 1, 0.0
    while layers < 60:
        held += max(1.0, rv.drum_w / d) * 2 * math.pi * (rv.drum_r + d * (0.5 + 0.9 * (layers - 1)))
        if held >= w0:
            break
        layers += 1
    path_ = S.wind(drum_spool(rv, layers))
    while layers > 1 and S.capacity(path_) >= w0:
        less = S.wind(drum_spool(rv, layers - 1))
        if S.capacity(less) < w0:
            break
        layers, path_ = layers - 1, less
    while layers < 60 and S.capacity(path_) < w0:
        layers += 1
        path_ = S.wind(drum_spool(rv, layers))
    p_hi = rv.falls * hmax
    pts = S.breaks(path_, w0, 0.0, p_hi)
    if len(pts) > 400:                                    # many layers: thin out (the angle is linear between)
        pts = np.unique(np.concatenate([pts[:: max(1, len(pts) // 400)], [0.0, p_hi]]))
    ang = S.angle_table(path_, w0, None, pts)
    if ang[-1] < ang[0]:
        ang = -ang
    _low, solid = S.stack(path_, w0, pts, 0)
    outside = np.where(solid > 0, solid, rv.drum_r)
    return DrumTable(hoist=pts / rv.falls, angle=ang - ang[0], outside=outside, wound0=w0,
                     layers=path_.layer_count)
