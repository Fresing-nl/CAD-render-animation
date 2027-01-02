"""Finite following seas released as the stern settles (1037a). Metres, seconds, water coordinates.

The old passage picture has no samples in front of a stopped bow. Store the loss of dynamic
support per second separately, including the place and heading of the stern then. A row is
three RGBA texels. Only the last LIFE rows can contribute. No integration at playback time.
"""
from __future__ import annotations

import numpy as np

LIFE = 10
FADE = (6., float(LIFE))
OLD = (55., 100.)  # s, smooth end of the far wave trains in a changing-speed film
DETACH = .35  # s from the transom passing to free propagation
CHANGE = 1.5  # seconds from first change to fully detached ridges
RISE = .65
FAN = .55
SPREAD = .28


def onset(track):
    """Last steady sample. Moving the whole take in time must not change its waves."""
    u = track.speed
    changed = np.flatnonzero(np.abs(u-u[0]) > 1e-5)
    return float(track.t[changed[0]-1] if changed.size else track.t[0])


def table(track, hull):
    from . import wake as W
    # Bin relative to the first speed change, retaining a steady lead-in.
    t, u = track.t, np.maximum(track.u, 0.)
    change = onset(track)
    start = change - np.ceil(change-t[0]) - LIFE
    count = int(np.ceil(t[-1]-start))
    if not count or np.max(u) < W.FAST[0] * np.sqrt(W.G * hull.length):
        return None
    if count > 32766:
        raise W.WakeError("The changing-speed film exceeds nine hours of wake samples.")
    clock = start + np.arange(count + 1)
    speed = np.interp(clock, t, u)
    lost = np.maximum(speed[:-1] - speed[1:], 0.)
    # An estimate of the water released, limited by the beam and planing support.
    support = W.smoothstep(.30, .85, hull.froude(speed[:-1]))
    amp = .34 * hull.hb * support * np.minimum(lost / np.sqrt(W.G * hull.length), 1.)
    angle = np.interp(clock[1:], t, np.unwrap(track.psi))
    co, si = np.cos(angle), np.sin(angle)
    x, y = (np.interp(clock[1:], t, a) for a in (track.x, track.y))
    before = np.minimum(clock[1:] - t[0], 0.)
    x += before * (u[0]*co - track.v[0]*si)
    y += before * (u[0]*si + track.v[0]*co)
    # A finite transom releases much shorter waves than the bow's transverse train.
    # Limit wavelength to two hull lengths. Deep water dispersion fixes c, not a later speed.
    c = np.minimum(speed[:-1], np.sqrt(W.G * hull.length / np.pi))
    k = W.G / np.maximum(c, 1.) ** 2
    back = hull.length * .58
    out = np.zeros((3, count + 2, 4), np.float32)  # zero guards for texture extension
    out[0, 1:-1] = np.stack((x - back*co, y - back*si, co, si), axis=1)
    out[1, 1:-1] = np.stack((c, k, amp, 1. / (hull.hb + c)), axis=1)
    # A pair of plane waves. Their normal makes angle atan(tv) with the track.
    # c = U cos(angle), kx = g / (U c). The centre travels at c/2 along that normal.
    U = speed[1:]
    tv = 1. / (W.RIDGE * np.tan(W.wake_angle(hull.froude(U))))
    kx = W.G * np.sqrt(1 + tv*tv) / np.maximum(U, 1.)**2
    high = .28 * W.wave_high(U, hull) * W.smoothstep(.22, .55, hull.froude(U)) / hull.hb**(1/3)
    out[2, 1:-1] = np.stack((U, tv, kx, high), axis=1)
    return start, out


def _mesh_window(x, y):
    """For a regular sea mesh, take only rows and columns the wave can touch."""
    if x.ndim != 2 or x.size < 512:
        return None
    a, b = x[0], y[:, 0]
    if not (np.all(x == a) and np.all(y == b[:, None]) and np.all(np.diff(a) >= 0.) and np.all(np.diff(b) >= 0.)):
        return None

    def window(x0, y0, co, si, along, side):
        dx, dy = abs(co)*along + abs(si)*side, abs(si)*along + abs(co)*side
        return (slice(*np.searchsorted(b, [y0-dy, y0+dy])), slice(*np.searchsorted(a, [x0-dx, x0+dx])))
    return window


def packets(data, x, y, t, hb, stern_only=False, fixed_slots=False, heights=False):
    """Yield height, horizontal velocity components and wave number for each living group."""
    if data is None:
        return
    window = None
    if heights and np.ndim(t) == 0:
        x, y = np.broadcast_arrays(x, y)
        window = _mesh_window(x, y)
    start, rows = data
    stamp = np.floor(t-start).astype(int)
    for lag in range(LIFE):
        i = stamp - lag
        age = t - start - stamp + lag
        i = np.clip(i, 0, rows.shape[1]-1)
        c, k, amp, inv = np.moveaxis(rows[1, i].astype(float), -1, 0)
        speed, tv, kx, high = np.moveaxis(rows[2, i].astype(float), -1, 0)
        if not fixed_slots and not np.any(amp) and not np.any(high):
            continue
        x0, y0, co, si = np.moveaxis(rows[0, i].astype(float), -1, 0)
        area = Ellipsis
        if window:
            # Beyond five envelope radii the relative height is below exp(-25).
            reach = 5*(hb+.72*speed)
            centre = .5*speed*age/(1+tv*tv)
            along = centre + reach if high else 0.
            across = (speed*age-centre+2*reach)/tv if high else 0.
            if amp:
                side = 5*(2*hb + SPREAD*c*age)
                along = max(along, .5*c*age + 5/inv + FAN*side)
                across = max(across, side)
            area = window(x0, y0, co, si, along, across)
        dx, dy = (x[area]-x0, y[area]-y0) if window else (x-x0, y-y0)
        u = dx*co + dy*si
        v = dy*co - dx*si
        from .wake import smoothstep
        fade = smoothstep(0., RISE, age) * (1.-smoothstep(*FADE, age))
        if not stern_only and (fixed_slots or np.any(high)):
            apex = speed*age
            centre = .5*apex / (1 + tv*tv)
            # Window along the crest and across it, each end feathered to zero.
            r = u + tv*np.abs(v) - apex
            q = ((u-centre)/(hb+.72*speed))**2 + (r/(hb+.6*speed))**2
            size = high * fade / (1.+.23*age)
            z = size * np.exp(-q) * np.cos(kx*r)
            if heights:
                yield area, z
            else:
                a = tv*np.sign(v)
                vel = z * kx * speed / np.sqrt(1+tv*tv)
                yield z, vel*(co-a*si), vel*(si+a*co), kx*np.sqrt(1+tv*tv)
        if not fixed_slots and not np.any(amp):
            continue
        run = c * age
        side = np.sqrt(v*v + hb*hb)
        along = u + FAN * (side - hb)
        wide = 2*hb + SPREAD*run
        q = ((along - .5*run)*inv)**2 + (v/wide)**2
        size = amp * fade * (2*hb / wide)
        z = size * np.exp(-q) * np.cos(k*(along - run))
        if heights:
            yield area, z
        else:
            a = FAN * v / side
            vel = z * k * c / np.sqrt(1 + a*a)
            yield z, vel*(co - a*si), vel*(si + a*co), k


def height(data, x, y, t, hb):
    if data is None:
        return 0.
    total = np.zeros(np.broadcast(x, y, t).shape)
    for area, z in packets(data, x, y, np.asarray(t, float), hb, heights=True):
        total[area] += z
    return total


def ride(track, data, hull, t):
    """Extra rise and bow-up angle from the following crest, averaged over two supports.
    At speed the boat planes above it. Avoid feeding her own attached pressure wave back.
    """
    from .wake import smoothstep
    if data is None:
        return 0., 0.
    x, y, psi, speed = (np.interp(t, track.t, a) for a in
                        (track.x, track.y, np.unwrap(track.psi), track.speed))
    span = .8 * hull.length
    share = .65 * (1.-smoothstep(.2, .65, hull.froude(speed)))

    def at(offset):
        groups = packets(data, x+offset*np.cos(psi), y+offset*np.sin(psi), t, hull.hb, stern_only=True)
        return share * sum(row[0] for row in groups)
    stern, bow = at(-.5*span), at(.5*span)
    return .5*(stern+bow), np.arctan((bow-stern)/span)
