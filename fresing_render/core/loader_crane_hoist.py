"""Plan the winch moves of a truck crane. The arm sets radius, the rope sets height."""
from __future__ import annotations

import math

import numpy as np

from . import loader_crane_move as L
from .vehicles.cranes import moving as M, hoist, stiff


def transition(row, way, fps, **values):
    """Stop either side of a control change. Speeds are per second at normal speed."""
    rates = {**L.SPEED, "drop": 1., "yaw": .8}
    seconds = max(abs(v - getattr(row, k)[0]) / rates[k] for k, v in values.items())
    n = max(2, math.ceil((1.9 * seconds / way.speed) * fps) + 1)
    st = L.still(row, n / fps, fps)
    u = L.ease(np.linspace(0., 1., n))
    for k, v in values.items():
        a = getattr(row, k)[0]
        setattr(st, k, a + u * (v - a))
    return st


def reach(c, row, radius, high):
    """Candidate head positions at exactly this radius. Prefer the present arm,
    then a telescope stroke, then changing the pitch. No arm motion to lower."""
    w = c.winch
    if radius <= c.off:
        raise L.No("Too near the column. Pick a place farther out.")
    u = math.sqrt(radius**2 - c.off**2)
    if c.stiff:
        a = b = np.r_[row.a[0], np.radians(1.0), np.linspace(.05, stiff.steepest(c.S), 300)]
        x, z = c.p1
    else:
        a, b = np.meshgrid(np.r_[row.a[0], L.grid(c)], np.r_[row.b[0], np.radians(np.arange(-50., 43., 1.))])
        a, b = a.ravel(), b.ravel()
        x, z = M.N_along(c.p1, a, c.S.main)
        u -= w.r
    length = (u - x + w.height * np.sin(b)) / np.cos(b)
    height = z + length * np.sin(b) + w.height * np.cos(b)
    ext = length - c.shortest - w.nose
    valid = (ext >= -1.e-7) & (ext <= c.longest - c.shortest + 1.e-7)
    if not c.stiff:
        valid &= (b - a >= c.low_rel) & (b - a <= c.high_rel)
    if not valid.any():
        raise L.No(f"Out of reach at {radius:.2f} m. Move the truck or pick a place nearer the middle of its reach.")
    valid &= height >= high + w.short + w.seat
    if not valid.any():
        raise L.No("Too high for the hook at this reach. Lower the lift or move the truck closer.")
    delta = abs(a-row.a[0]) + abs(b-row.b[0]) + .055*abs(ext-row.ext[0])
    i = np.argmin(np.where(valid, delta, np.inf))
    return dict(a=float(a[i]), b=float(b[i]), ext=max(0., float(ext[i])))


def vertical(c, row, z, way, fps, soft=False):
    at = M.tips(c, row)[0, 2]
    want = at - z - c.seat
    if soft:
        want = max(c.winch.short, want)
    st = transition(row, way, fps, drop=want)
    hoist.check(c, st)
    return st


def travel(c, room, row, to, load, way, fps, base, side):
    x, y, z, yaw = to
    w = c.winch
    radius = math.hypot(x, y)
    start = L.seat_of(c, row)
    lead = math.atan2(c.off, float(L.upright(c, radius)))
    first = None
    for angle in L.turns(c, start[0], x, y, side):
        try:
            swing = transition(row, way, fps, slew=angle+lead, yaw=yaw)
            # Sample the turn and the actual change of radius. The path of the
            # load can differ from a straight line between the two clicks.
            high = max(start[2] if load.low > .3 else -np.inf, z + .3, base + load.low)
            for _ in range(4):
                arm = transition(swing.row(-1), way, fps, **reach(c, row, radius, high))
                st = M.State.joined([swing, arm])
                tips = M.tips(c, st)
                required = room.need(tips[:, :2], st.yaw, load) + L.OVER + load.low
                clearance = max(float(required.max()), base + load.low, z + .15)
                if clearance <= tips[-1, 2] - c.seat - w.short + 1.e-7:
                    break
                high = clearance + .05
            possible = tips[:, 2] - c.seat - w.short
            if (possible < required - 1.e-6).any() or (possible < base + load.low - 1.e-6).any():
                who = room.highest(tips[:, :2], st.yaw, load)
                raise L.No(f"Too high to pass over {L.said(who)} on this route. Move the truck or clear the way.")
            carry = min(float(possible.min()), max(clearance, start[2] + .3))
            if carry < start[2] and load.low > .3:
                raise L.No("Too high to clear the pickup. Move the truck closer.")
            # Hold the load level through the boom stroke. An empty hook can
            # start higher and travel with the head when it comes down.
            h = np.minimum(possible, max(start[2], carry))
            up = vertical(c, row, h[0], way, fps)
            st.drop = tips[:, 2] - h - c.seat
            hoist.check(c, st)
            down = vertical(c, st.row(-1), z, way, fps)
            return M.State.joined([up, st, down]), float(np.linalg.norm(tips[:, :2], axis=1).max())
        except L.No as exc:
            first = first or exc
    raise first


def unfold(c, room, way, fps, legs):
    if c.stiff:
        a = min(math.radians(42), stiff.steepest(c.S))
        st = transition(legs, way, fps, a=a, b=a)
    else:
        st = L.unfold(c, room, way, fps, legs)
        st.drop[:] = c.winch.short
    hoist.check(c, st)
    return st


def fold(c, room, row, way, fps):
    back = unfold(c, room, way, fps, L._legs(c, row.feet[0], way, fps).row(-1))
    up = transition(row, way, fps, drop=c.winch.short)
    ready = back.row(-1)
    arm = transition(up.row(-1), way, fps, a=ready.a[0], b=ready.b[0], ext=ready.ext[0])
    slew = transition(arm.row(-1), way, fps, slew=ready.slew[0], yaw=ready.yaw[0])
    legs = L._legs(c, row.feet[0], way, fps)
    reverse = lambda s: M.State(*(getattr(s, k)[::-1].copy() for k in M.FIELDS))  # noqa: E731
    st = M.State.joined([up, arm, slew, reverse(back), reverse(legs)])
    hoist.check(c, st)
    return L.Motion(st, marks={"legs": len(st)-len(legs)})
