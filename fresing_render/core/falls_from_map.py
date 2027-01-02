"""1035h. Reconcile mapped drops with coarse heights and throw 0850 drops.
Distances run along the downstream line. A step owns [along, toe].
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import falls, real_water, water

SHELVES = np.array([0., .45, .64, 1.])
# Lip aperture, widest part of the jet, breakup, number of channels.
# Dimensions relative to mapped width. Keep both joins at full width.
STYLES = {
    "veil": (.47, .57, .92, 3), "horse tail": (.52, .94, .72, 2),
    "steps": (.85, .68, .68, 4), "block": (.97, .94, .48, 2),
    "curtain": (.99, 1., .64, 9), "slide": (.86, .72, .46, 3),
    "fan": (.29, 1., .81, 5), "strands": (.96, .91, .94, 5),
    "plunge": (.32, .39, .75, 1), "fork": (.89, .98, .83, 2),
}


def aperture(style, t):
    lip, foot, _, _ = STYLES[style]
    span = lip + (foot-lip)*t
    if style == "steps":
        # Successive benches spread the water out towards the flanks.
        span = np.interp(t, [0., .22, .33, .54, .67, .91, 1.], [.52, .55, .68, .69, .81, .94, 1.])
    # Narrowest at the lip, then flare into the pool.
    return 1 - (1-span)*np.minimum(1., np.minimum(18*t, 9*(1-t)))


def breakup(style, a, phase, seed):
    """Channels left open between the rock teeth. Smooth at each new lip."""
    _, _, loss, count = STYLES[style]
    # A tooth seeds a gap. Its sides wander and split during flight.
    bend = .58*np.sin(11*a+seed) + phase*(1.3*np.sin(17*a+5*phase)+.8*np.sin(32*a-4*phase))
    vein = np.cos(np.pi*count*a + bend)
    ridge = np.clip(.46-.54*vein+.17*np.sin(37*a+seed), 0., 1.)
    if style == "fork":
        ridge = np.maximum(ridge*(.29+.17*a), np.exp(-((a-.16)/.23)**2))
    if style in ("veil", "curtain", "steps"):
        ridge *= .77+.23*np.abs(a)
        loss *= .65
    broken = style in ("strands", "fork")
    split = (1.14 if broken else .68)*ridge
    # Rejoin only at the toe. Vary that distance across the impact.
    regain = np.minimum(1., (1-phase)*(12.+30.*ridge))
    return np.minimum(1.35, (loss*phase**1.5*(1.-.56*ridge) + split*np.minimum(1., 9*phase))*regain)


@dataclass(frozen=True)
class Drop:
    id: str
    kind: str
    along: float
    toe: float
    height: float
    source: str
    style: str


def _station(p, s, xy):
    d = np.diff(xy, axis=0)
    t = np.clip(np.sum((p-xy[:-1])*d, axis=1) / np.diff(s)**2, 0, 1)
    dist = np.linalg.norm(xy[:-1] + t[:, None]*d - p, axis=1)
    i = dist.argmin()
    return s[i] + t[i]*(s[i+1]-s[i]), dist[i]


def detect(name, s, xy, ground, width, features, edits):
    """Use a mapped feature once, even if the same cliff spans several DEM cells."""
    candidates = []
    anchors = []
    rapid_length = {}
    for item in features:
        tags = item["tags"]
        kind = tags.get("waterway")
        if kind not in ("waterfall", "rapids", "weir", "dam"):
            if tags.get("whitewater") in ("rapid", "rapids", "waterfall"):
                kind = "waterfall" if tags["whitewater"] == "waterfall" else "rapids"
            else:
                continue
        at, distance = _station(item["xy"], s, xy)
        if not np.isfinite(at) or distance > max(3, width/2):
            continue
        anchors.append(at)
        h = real_water.metres(tags.get("height") or tags.get("waterfall:height"))
        source = "map"
        if h is None:
            a, b = np.interp([at-30, at+30], s, ground)
            h, source = a-b, "ground guess"
            if h < .15:
                h, source = (.4 if kind == "rapids" else 1.), "class guess"
        candidates.append((str(item["id"]), kind, at, h, source, tags.get("waterfall", "")))

    # Require sustained descent, combine adjacent steep samples into one site.
    dz = -np.diff(ground)
    high = dz > .08*np.diff(s)
    boundaries = np.flatnonzero(np.diff(np.r_[False, high, False]))
    for i, j in boundaries.reshape(-1, 2):
        height, length = ground[i]-ground[j], s[j]-s[i]
        if height < .6 or any(s[i]-30 <= x <= s[j]+30 for x in anchors):
            continue
        kind = "waterfall" if height >= 2 and height > .45*length else "rapids"
        at = (s[i]+s[j])*.5 if kind == "waterfall" else s[i]
        key = f"{name}/step/{i}"
        if kind == "rapids":
            rapid_length[key] = length
        candidates.append((key, kind, at, height, "ground guess", ""))

    out = []
    for key, kind, at, h, source, style in sorted(candidates, key=lambda a: a[2]):
        edit = edits.get(key, {})
        if edit.get("deleted"):
            continue
        if "height" in edit:
            h, source = float(edit["height"]), "user"
        if not np.isfinite(h) or h <= 0:
            continue
        if h > 300:
            h, source = 300., source + " (limited)"
        at = float(np.clip(edit.get("along", at), 0, s[-1]))
        if not np.isfinite(at):
            raise ValueError("Give a finite distance for the drop")
        style = edit.get("style", style).replace("_", " ")
        style = {"cascade": "steps", "horsetail": "horse tail", "segmented": "strands",
                 "punchbowl": "plunge", "plunging": "plunge"}.get(style, style)
        if style not in STYLES:
            style = "curtain" if width > 1.5*h else "veil" if h > 6*width else "block"
        out.append((at, key, kind, h, source, style))
    out.sort()
    result = []
    for i, (at, key, kind, h, source, style) in enumerate(out):
        end = out[i+1][0] if i+1 < len(out) else s[-1]
        if end-at < 1e-4:
            continue
        run = min(40., 5*h) if kind == "rapids" else (2.4 if style == "steps" else 1.6)*np.sqrt(2*h/falls.G)
        if kind == "waterfall":
            if style == "slide":
                run = 1.38*h
            elif style == "steps":
                run = max(run, min(.86*h, .65*(end-at)))
            elif style == "plunge":
                run *= 1.65
        result.append(Drop(key, kind, at, min(end, at+rapid_length.get(key, run)), float(h), source, style))
    return result


def fraction(drop, t):
    """Fraction of vertical descent. Shelves interrupt the parabola."""
    if drop.kind == "rapids" or drop.style == "slide":
        return t
    if drop.style == "steps":
        step = np.minimum(np.floor(3*t), 2)
        k = step.astype(int)
        return SHELVES[k] + np.diff(SHELVES)[k]*np.minimum((3*t-step)/.85, 1)**2
    return t**2


def profile(s, ground, stations, drops, lake):
    """Fit the free reaches after removing known jumps. One base level across
    each jump, including adjacent jumps, keeps the full marked height.
    """
    base = np.interp(stations, s, ground)
    loss = np.zeros_like(stations)
    spans = []
    for drop in drops:
        i, j = np.searchsorted(stations, (drop.along, drop.toe))
        t = (stations[i:j+1]-drop.along)/(drop.toe-drop.along)
        loss[i:j+1] += drop.height*fraction(drop, t)
        loss[j+1:] += drop.height
        if spans and i == spans[-1][1]:
            i = spans.pop()[0]
        spans.append((i, j))
    base += loss
    for k, (i, j) in enumerate(spans):
        # A DEM spreads the same step over one or two cells. Pin the free
        # line to samples beyond that ramp before putting the jump back.
        left = spans[k-1][1] if k else 0
        right = spans[k+1][0] if k+1 < len(spans) else len(base)-1
        a = max(left, np.searchsorted(stations, stations[i]-30.))
        b = min(right, np.searchsorted(stations, stations[i]+30.))
        b = max(j, b)
        upper, lower = base[a], base[b]
        target = (upper+lower)/2
        if upper >= lower:
            target = np.clip(base[i], lower, upper)
        base[a:i+1] = np.interp(stations[a:i+1], [stations[a], stations[i]], [upper, target])
        base[j:b+1] = np.interp(stations[j:b+1], [stations[j], stations[b]], [target, lower])
        base[i:j+1] = target
    base = water._falling_fit(base)
    if lake is not None:
        mouth = float(lake)+loss[-1]
        base = np.maximum(base, mouth)
        i = spans[-1][0] if spans and spans[-1][1] == len(base)-1 else len(base)-1
        base[i:] = mouth
    levels = base-loss
    if lake is not None:
        levels = np.maximum(levels, lake)
        levels[-1] = lake
    return levels


def spray(drop, start, end, width, wind, rng, detail):
    """World-space 0850 point batches. Same budget at 10 and 300 m.
    Drops peel off in flight. Splash follows shorter ballistic arcs from
    the pool, mist slows and drifts. Steps relaunch at each shelf.
    """
    if detail == "far":
        return {}
    n = 6000 if detail == "near" else 1600
    if drop.kind == "rapids":
        n //= 3
    across = np.array([start[1]-end[1], end[0]-start[0], 0.])
    across /= max(np.linalg.norm(across), 1e-8)
    steps = 3 if drop.style == "steps" and drop.kind != "rapids" else 1
    levels = SHELVES if steps > 1 else np.array([0., 1.])
    shelf = rng.integers(0, steps, n)
    height = start[2]-end[2]
    flight = np.sqrt(2*height*np.diff(levels)[shelf]/falls.G)
    drift = np.array([*wind, 0.])
    # A slide sheds splash along the slope rather than a free jet above it.
    slide = drop.style == "slide" and drop.kind == "waterfall"
    side = rng.uniform(-.48, .48, n)*width
    if drop.kind == "waterfall":
        if drop.style in ("strands", "fork"):
            count = STYLES[drop.style][3]
            side = (np.round(side*count/width)+rng.normal(0., .105, n))*width/count
            if drop.style == "fork":
                side = (np.sign(side)*rng.uniform(.14, .39, n)+.042)*width
        side *= aperture(drop.style, (shelf+.45)/steps)
    origin = start + shelf[:, None]*(end-start)/steps
    origin[:, 2] = start[2] - height*levels[shelf]
    spread = .35 if drop.style == "horse tail" else .13
    vel = (end-start)/(steps*flight[:, None])
    vel[:, 2] = 0.
    if steps > 1:
        vel /= .85
    v = vel + rng.normal(size=(n, 3))*(spread, spread, 0.)
    v += .08*drift
    late = rng.uniform(.04, .85, n)*flight
    pos = origin + across*side[:, None] + v*late[:, None]
    pos[:, 2] -= .5*falls.G*late**2
    v[:, 2] -= falls.G*late
    size = min(3., max(.5, np.sqrt(height/6)))
    times = rng.uniform(0, 40, n)
    gate = rng.random(n)*.6
    out = {}
    if drop.kind != "rapids" and not slide:
        out["drops"] = falls._points(pos, v, times, flight-late, rng.uniform(.002, .009, n)*size,
                                     side, late, gate, rng)
    impact = origin + (end-start)/steps + across*side[:, None]
    impact[:, 2] = start[2] - height*levels[shelf+1]
    if slide or drop.kind == "rapids":
        impact -= rng.uniform(0., 1., (n, 1))*(end-start)
    impact += rng.normal(size=(n, 3))*(.13, .13, 0)
    v = rng.normal(size=(n, 3))*(1., 1., 1.6)
    v[:, 2] = abs(v[:, 2])+.1
    v = v*np.sqrt(size) + .1*drift
    out["splash"] = falls._points(impact, v, times+flight, 2*v[:, 2]/falls.G,
                                  rng.uniform(.003, .012, n)*size, side, flight, gate, rng)
    if drop.height > 1:
        # Limit overlapping transparent cards in narrow gorges. Beyond
        # Cycles' transparent bounce budget a cloud turns into a black box.
        # Keep coverage roughly constant as each puff grows with height.
        m = min(n//12, max(18, int(width*5/size)))
        p = impact[:m].copy()
        p[:, 2] += size*.29
        # The rebound starts on the downstream side of the impact.
        forward = np.array([across[1], -across[0], 0.])
        p += rng.uniform(.12, 1.4, (m, 1))*size*forward
        if height > 10 and not slide:
            p[::3] = pos[:m:3]
        v = rng.uniform(.08, .73, (m, 1))*drift + rng.normal(size=(m, 3))*.57
        v += forward*size*.57
        v[:, 2] += .6*size
        out["mist"] = falls._points(p, v, times[:m], rng.uniform(1., 4., m),
                                    rng.uniform(.80, 1.85, m)*size, side[:m], flight[:m],
                                    gate[:m], rng, gravity=0., slow=1.)
    return out
