"""1035h. Reconcile mapped drops with coarse heights and throw 0850 drops.
Distances run along the downstream line. A step owns [along, toe].
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import falls, real_water, water

SHELVES = np.array([0., .45, .64, 1.])
STYLES = ("veil", "horse tail", "steps", "block", "curtain")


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
        result.append(Drop(key, kind, at, min(end, at+rapid_length.get(key, run)), float(h), source, style))
    return result


def fraction(drop, t):
    """Fraction of vertical descent. Shelves interrupt the parabola."""
    if drop.kind == "rapids":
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
    side = rng.uniform(-.48, .48, n)*width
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
    if drop.kind != "rapids":
        out["drops"] = falls._points(pos, v, times, flight-late, rng.uniform(.002, .009, n)*size,
                                     side, late, gate, rng)
    impact = origin + (end-start)/steps + across*side[:, None]
    impact[:, 2] = start[2] - height*levels[shelf+1]
    impact += rng.normal(size=(n, 3))*(.13, .13, 0)
    v = rng.normal(size=(n, 3))*(1., 1., 1.6)
    v[:, 2] = abs(v[:, 2])+.1
    v = v*np.sqrt(size) + .1*drift
    out["splash"] = falls._points(impact, v, times+flight, 2*v[:, 2]/falls.G,
                                  rng.uniform(.003, .012, n)*size, side, flight, gate, rng)
    if drop.height > 1:
        # Limit overlapping transparent cards in narrow gorges. Beyond
        # Cycles' transparent bounce budget a cloud turns into a black box.
        m = min(n//12, max(12, int(width*6/size)))
        p = impact[:m].copy()
        p[:, 2] += size*.15
        if height > 10:
            p[::3] = pos[:m:3]
        v = .55*drift + rng.normal(size=(m, 3))*.4
        v[:, 2] += .6*size
        out["mist"] = falls._points(p, v, times[:m], rng.uniform(1., 4., m),
                                    rng.uniform(.12, .43, m)*size, side[:m], flight[:m],
                                    gate[:m], rng, gravity=0., slow=1.)
    return out
