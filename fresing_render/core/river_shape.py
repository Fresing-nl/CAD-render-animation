"""1035h. One downstream section grid for the channel, its banks and falling water.
No Blender, networking or project state. See tasks/1035/h-API.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import falls, falls_from_map as steps, real_water, river_data as data, river_detail, water

# Longitudinal spacing, half-section subdivisions, rows per fall
DETAIL = {"near": (.24, 40, 96), "normal": (2.4, 16, 36), "far": (6., 6, 12)}


@dataclass
class Reach:
    id: str
    flow: data.Flow
    s: np.ndarray
    xy: np.ndarray
    levels: np.ndarray
    widths: np.ndarray
    depths: np.ndarray
    speeds: np.ndarray
    drops: list
    discharge: np.ndarray
    ends: list = field(default_factory=list)
    pieces: list = field(default_factory=list)
    meshes: dict = field(default_factory=dict)
    points: dict = field(default_factory=dict)
    sources: dict = field(default_factory=dict)


def _line(points, ground, widths):
    xy = water._poly(points, "A river")
    if len(xy) < 2:
        raise ValueError("A river needs two different points")
    z = ground(*xy.T) if callable(ground) else ground
    z = np.broadcast_to(np.asarray(z, float), (len(xy),))
    s = water._arc(xy)
    keep = np.r_[True, np.diff(s) > 1e-5]
    s, xy, z = s[keep], xy[keep], z[keep]
    if len(s) < 2 or s[-1] < .01:
        raise ValueError("A river needs two different points")
    if widths is not None:
        widths = np.broadcast_to(np.asarray(widths, float), keep.shape)[keep]
        good = np.isfinite(widths) & (widths > 0)
        widths = np.interp(s, s[good], widths[good]) if good.any() else None
    if s[-1] > 100000:
        raise ValueError("Clip the river to the local place first")
    if callable(ground):
        s0 = s
        s = np.unique(np.r_[s, np.linspace(0, s[-1], int(np.ceil(s[-1]/15))+1)])
        xy = _at(s, s0, xy)
        z = np.broadcast_to(ground(*xy.T), s.shape)
        if widths is not None:
            widths = np.interp(s, s0, widths)
    good = np.isfinite(z) & (np.abs(z) <= water.LEVEL_MAX)
    if not good.any():
        raise ValueError("A river needs ground heights")
    return s, xy, np.interp(s, s[good], z[good]), widths


def _at(s, original, xy):
    return np.column_stack([np.interp(s, original, c) for c in xy.T])


def _unit(a):
    return a / np.maximum(1e-9, np.linalg.norm(a, axis=1, keepdims=True))


def _stations(s, drops, spacing, rows):
    grid = np.linspace(0, s[-1], min(50000, int(np.ceil(s[-1]/spacing)))+1)
    # Do not let two almost identical rows collapse into a black crease
    # when the renderer stores world coordinates as float32.
    parts = [s]
    for d in drops:
        parts.append(np.linspace(d.along, d.toe, rows+1))
    fixed = np.unique(np.concatenate(parts))
    i = np.searchsorted(fixed, grid)
    gap = np.minimum(fixed[i]-grid, grid-fixed[i-1])
    return np.sort(np.r_[fixed, grid[gap > spacing*.06]])


def _bend(s, xy, u, width):
    """Average directions over a width, even on densely split ways."""
    reach = np.clip(width, 1, 50)
    here = _at(u, s, xy)
    before = here-_at(u-reach, s, xy)
    after = _at(u+reach, s, xy)-here
    fwd = _unit(before+after)
    turn = np.clip(2*(before[:, 0]*after[:, 1]-after[:, 0]*before[:, 1])/reach**2, -1, 1)
    return here, fwd, turn


def build(name, points, ground, *, tags=None, features=(), reach=None, widths=None, islands=(),
          area_km2=None, runoff_mm=350, stage=0., tide=0., lake=None, wind=(0., 0.),
          detail="normal", seed=1, edits=None, reserved=None):
    """Build one continuous downstream line. reserved(x,y,radius) excludes clutter."""
    edits, tags = edits or {}, tags or {}
    change = edits.get(name, {})
    if change.get("deleted"):
        return None
    spacing, half, rows = DETAIL[detail]
    stage = float(np.clip(change.get("stage", stage), -1, 1))
    offset = np.asarray(change.get("offset", (0., 0., 0.)), float)
    if offset.shape != (3,) or np.shape(wind) != (2,) or not np.isfinite([stage, tide, *wind, *offset]).all() or (lake is not None and not np.isfinite(lake)):
        raise ValueError("River settings must be finite")
    s, p, z, widths = _line(points, ground, widths)
    stream = tags.get("waterway") == "stream"
    # Several matched reaches can share the same fitted line, including
    # their changing discharge. Interpolate between sample stations.
    samples = reach if isinstance(reach, (tuple, list)) else [reach]
    readings = []
    for row in samples or [None]:
        at = float((row or {}).get("along", 0.))
        if not np.isfinite(at) or (readings and at <= readings[-1][0]):
            raise ValueError("Give discharge samples in downstream order")
        value = data.flow(row, area_km2, runoff_mm, change.get("discharge"), .15 if stream else 8.)
        readings.append((at, value))
    flow = readings[0][1]
    slope = (z[0]-z[-1])/s[-1]
    measured = real_water.metres(tags.get("width"))
    source = "outline" if widths is not None else "map" if measured else "guess"
    if widths is None and measured:
        widths = np.full_like(s, measured)
    if "width" in change:
        widths, source = np.full_like(s, float(change["width"])), "user"
    if widths is not None:
        if not np.all(np.isfinite(widths) & (widths > 0)):
            raise ValueError("A river needs positive widths")
        widths = np.clip(widths, .1, water.WIDTH_MAX)
    typical = np.median(widths) if widths is not None else data.sections(flow.q, slope)[0]
    drops = steps.detect(name, s, p, z, typical, features, edits)
    if detail != "near" and typical < 4 and not drops:
        half = 6 if detail == "normal" else 4
    u = _stations(s, drops, spacing, rows)
    # Estimate free-channel slope outside the falls, so one cliff does not
    # turn the whole valley into white water.
    free = max(1., s[-1]-sum(d.toe-d.along for d in drops))
    grade = max(0., (z[0]-z[-1]-sum(d.height for d in drops))/free)
    if any(d.kind == "rapids" for d in drops):
        grade = max(grade, (z[0]-z[-1]-sum(d.height for d in drops if d.kind != "rapids"))/s[-1])
    if widths is not None:
        # A flat mapped ditch otherwise inherits an 8 m³/s river. Limit only
        # the fallback, by inverting the same Manning depth law (d ~ Q**.6).
        # A centre depth of a quarter of the typical width is a drawing guess.
        unit_depth = data.sections(1., grade, typical)[1]
        capacity = float((.25*typical/unit_depth)**(1/.6))
        readings = [(at, data.Flow(capacity, "width guess")
                     if v.source == "class guess" and v.q > capacity else v)
                    for at, v in readings]
        flow = readings[0][1]
    stations = [at for at, _ in readings]
    q = np.interp(u, stations, [v.q for _, v in readings])
    # Preserve the bed at zero flow, but let a narrow ditch carry less
    # than the usual 10 L/s drawing minimum. Blend at sample boundaries.
    floor = .01
    if any(v.source == "width guess" and v.q < floor for _, v in readings):
        floor = np.interp(u, stations, [min(floor, v.q) if v.source == "width guess" else floor
                                        for _, v in readings])
    w, depth, speed = data.sections(q, grade, None if widths is None else np.interp(u, s, widths),
                                    depth_flow_floor=floor)
    tidal = tags.get("tidal") == "yes"
    delta = tags.get("delta") == "yes"
    if widths is None:
        w *= 1 + .055*np.sin(7*u/typical+seed) + .08*np.cos(u/typical)
        if tidal or delta:
            w *= 1 + (1.5 if delta else 1.)*(u/u[-1])**2
        w, depth, speed = data.sections(q, grade, w)
    xy, fwd, bend = _bend(s, p, u, w)
    # Stage changes the water over a fixed bed. A receiving lake pins the join.
    base = steps.profile(s, z, u, drops, lake)
    lift = stage*min(2., .55*np.median(depth))
    raised = base + lift
    if tidal:
        raised = np.maximum(raised, tide)
    if lake is not None:
        raised = np.maximum(raised, lake)
        raised[-1] = lake
    dry = not q.any() or (tags.get("intermittent") == "yes" and stage <= -.95)
    levels = raised + offset[2]
    r = Reach(name, flow, u, xy+offset[:2], levels, w, depth, speed, drops, q)
    r.sources = dict(width=source, flow=flow.source, depth="guess", speed="guess",
                     bed="guess", level="fitted ground", stage=stage,
                     samples=[(at, v.reach, v.source) for at, v in readings])
    if dry:
        r.speeds[:] = 0.
    if not dry and np.max(np.abs(levels)) > water.LEVEL_MAX:
        raise ValueError("River level out of range")
    for i in (0, -1):
        across = np.array([-fwd[i, 1], fwd[i, 0]]) * w[i]/2
        r.ends.append(dict(line=[(r.xy[i]-across).tolist(), (r.xy[i]+across).tolist()],
                           level=float(levels[i]), width=float(w[i]), cross_fall=0.,
                           direction=fwd[i].tolist(), surface="dry" if dry else "water"))
    _channel(r, base+offset[2], fwd, bend, grade, tags, half, seed, dry, wind, detail,
             [np.asarray(a)+offset[:2] for a in islands], edits, reserved)
    return r


def _bars(r, a, tags, seed):
    """Long lenticular shoals with staggered noses. Delta channels stay divided."""
    x = r.s[:, None]/np.median(r.widths)
    bars = np.zeros((len(x), a.size))
    if tags.get("braided") == "yes" or tags.get("waterway") == "braided":
        for i, centre in enumerate((-.54, -.02, .54)):
            y = centre + .15*np.sin(2.1*x+i+seed) + .09*np.cos(6*x-2*i)
            envelope = np.clip(.8 + .44*np.cos(x*4.8+4*i+seed), 0, 1)
            bars = np.maximum(bars, envelope*np.exp(-((a-y)/(.058+.21*envelope**1.6))**2))
    if tags.get("delta") == "yes":
        t = r.s[:, None]/r.s[-1]
        for side in (-1, 1):
            bars = np.maximum(bars, np.clip(4*t-1.6, 0, 1)*np.exp(-((a-side*.4*t)/.17)**2))
    if tags.get("side_arm") == "yes" or tags.get("island") == "yes":
        bars = np.maximum(bars, np.exp(-((a-.34)/.28)**2 - ((x-.5*x[-1])/1.65)**2))
    return bars


def _channel(r, base, fwd, bend, grade, tags, half, seed, dry, wind, detail, islands, edits, reserved):
    # Right to left, with two extra rows beyond the undercut on each bank.
    a = np.linspace(-1, 1, 2*half+1)[None, :]
    u, w, depth = r.s[:, None], r.widths[:, None], r.depths[:, None]
    normal = np.column_stack([-fwd[:, 1], fwd[:, 0]])
    lateral = a*w/2
    pos = r.xy[:, None] + lateral[:, :, None]*normal[:, None]
    x, y = pos.transpose(2, 0, 1)
    kind = river_detail.channel(tags, grade, np.median(w), r.drops)
    r.sources.update(channel=kind, colour=tags.get("water_colour", ""), detail=detail)
    riffle = np.cos(u*np.pi/(3*np.median(w))+seed)
    # Sub-metre grain is unresolved in the two cheaper meshes. Sample
    # only a few long waves there instead of evaluating 3D noise at every vertex.
    def relief_at(x, y, seed, octaves=4):
        if detail == "near":
            return falls.fbm(x, y, seed=seed, octaves=octaves)
        return .26*np.sin(1.7*x+2.9*y+seed) + .21*np.sin(4.3*y-2.6*x-seed)

    relief = relief_at(x*.63, y*.63, seed=seed, octaves=3)
    # A left turn scours the right bank. The dry crescent grows on the left.
    cut = np.clip(bend[:, None]*1.8, -1, 1)*a
    shape = (1-a*a)*(1-.24*riffle-.92*cut)
    shape += 1.65*np.maximum(-cut, 0)*np.exp(-((abs(a)-.71)/.27)**2)*(1-a**8)
    if kind == "step pool":
        # Partially buried cross-channel rock ribs with scour in their lee.
        phase = u*1.6 + .68*np.sin(u*.75+seed) + a*.94
        shape -= .62*np.exp(-6*(1.-np.cos(phase)))
        shape += .38*np.exp(-2*(1.-np.sin(phase)))
    bars = _bars(r, a, tags, seed)
    bars = np.maximum(bars, np.maximum(cut, 0)*1.13 * np.exp(-((abs(a)-.71)/.32)**2))
    if kind == "braided":
        # Secondary tongues grow out from the main bars and trail off.
        along = u/np.median(w)
        for k in range(5):
            axis = -.75+.37*k+.17*np.sin(3*along+k)
            reach = np.clip(.54+.56*np.cos(2.9*along-2.7*k), 0., 1.)
            bars = np.maximum(bars, reach*np.exp(-((a-axis)/(.028+.086*reach))**2))
    if r.sources["colour"] == "PEAT":
        bars *= .29
    bars *= 1 + .26*relief_at(x*.16, y*.16, seed=seed+3, octaves=2)
    bed = base[:, None] - depth*(shape-1.44*bars) + np.minimum(.14, .25*depth)*relief
    if kind == "lowland":
        # A deeper outer channel need not make a taller inner beach.
        # Roll off above mean level, keeping both the shore and the scour.
        exposed = np.maximum(0., bed-base[:, None])
        bed += .45*np.tanh(exposed/.45)-exposed
    for ring in islands:
        # A signed ramp crosses the water at the mapped edge. A binary
        # inside mask left steps as high as the full channel depth.
        shore = water._signed(x, y, ring)
        slope = np.clip(.63+.14*relief, .44, .85)
        bar = base[:, None] + np.minimum(.35, -slope*shore)
        bed = np.maximum(bed, bar)
    z = np.broadcast_to(r.levels[:, None], bed.shape).copy()
    foam = np.zeros_like(z)
    tear = np.zeros_like(z)
    wet = np.zeros_like(z)
    sheet = np.zeros_like(z) if r.drops else None
    recess = np.zeros_like(z) if r.drops else None
    thickness = np.full_like(z, -1.) if r.drops else None
    rings = np.zeros((*z.shape, 3), "f") if r.drops else None
    age = np.full_like(z, 9.)
    travel = np.diff(r.s, prepend=0)/np.maximum(.05, r.speeds)
    bank_level = base.copy()
    avoid = np.zeros(len(u), bool)
    for k, d in enumerate(r.drops):
        i, j = np.searchsorted(r.s, [d.along, d.toe])
        sl = slice(i, j+1)
        t = (u[sl]-d.along)/(d.toe-d.along)
        avoid[sl] = True
        h = r.levels[i]-r.levels[j]
        if d.kind == "rapids":
            foam[sl] = np.clip(.58 + 1.5*relief[sl], 0, 1)
            bed[sl] += np.minimum(.5, depth[sl])*.36
        else:
            # Drop the bed hard at the lip, before the free sheet turns down.
            # Outboard rock is continuous with the cut bank.
            stair = d.style == "steps"
            phase = np.mod(3*t, 1) if stair else t
            descent = np.minimum(t*9, 1)
            if stair:
                ledge = np.minimum((3*t).astype(int), 2)
                descent = steps.SHELVES[ledge] + np.diff(steps.SHELVES)[ledge]*np.minimum((3*t-ledge)*8, 1)
            if d.style == "slide":
                descent = t
            rock = base[i] - d.height*descent - np.minimum(.4, depth[sl])
            rough = 0. if d.kind in ("dam", "weir") else .28
            lip_depth = np.maximum(0., z[i]-bed[i])
            bed[sl] = rock + rough*relief[sl] + .7*abs(a)**8
            bank_level[sl] = base[i] - d.height*descent[:, 0]
            wet[sl] = 1
            flight = np.sqrt(2*h/falls.G)
            travel[i+1:j+1] = flight*np.diff(t[:, 0])
            age[sl] = phase*flight
            if h > .01:
                envelope = 4*phase*(1-phase)
                ropes = np.sin(a*41+seed)+.5*np.sin(a*73)
                scale = steps.aperture(d.style, t)
                if stair:
                    z[sl] += np.sin(t*np.pi)*min(.69, .04*h)*np.sin(5*a)
                    # Flight time restarts over each bench.
                    flights = np.sqrt(np.diff(steps.SHELVES))*flight
                    clock = np.r_[0., flights.cumsum()][ledge] + flights[ledge]*(3*t-ledge)
                    travel[i+1:j+1] = np.diff(clock[:, 0])
                    age[sl] = phase*flights[ledge]
                # The take-off and landing run round teeth of different lengths.
                # Shift the front in plan without changing the level or either end.
                run = d.toe-d.along
                tooth = (.55*np.sin(8*a+seed)+.23*np.sin(23*a)+.17*ropes)
                bend_front = np.minimum(1., np.minimum(4*t, 5*(1-t)))
                offset_front = min(.24*run, .92)*bend_front*tooth
                # Break the slab behind the sheet into uneven shelves.
                # Keep the outer boundary and both river joins fixed.
                if d.kind == "waterfall" and d.style != "slide":
                    crag = np.sin(12*a+seed)+.48*np.sin(27*a)+relief[sl]
                    recess[sl] = (1-a**6)*np.sin(np.pi*t)*min(run*.19, 3.)*(crag-.52)
                    if stair:
                        offset_front += recess[sl]*.87
                        # Uneven worn ledges spread each new launch.
                        scale *= 1.+.085*np.sin(10*t)*np.sin(np.pi*t)
                        offset_front += min(2., .07*run)*np.sin(np.pi*t)*np.sin(9*a+8*t)
                lateral[sl] *= scale
                offset = offset_front + envelope*(.09*ropes + .24*relief[sl])*min(2., h*.4)
                pos[sl] = (r.xy[sl, None] + lateral[sl, :, None]*normal[sl, None]
                           + offset[:, :, None]*fwd[sl, None])
                # Measure the sheet, not the air between it and the cliff.
                # Speed grows with vertical descent, restarting at each ledge.
                drop = h*np.diff(steps.SHELVES)[ledge] if stair else h
                fall = drop*np.minimum(phase/.85, 1.)**2 if stair else h*steps.fraction(d, t)
                launch = max(.5, r.speeds[i])
                thin = launch/np.sqrt(launch**2+2*falls.G*fall)
                # At the foot the depth belongs to the pool again.
                thickness[i:j] = lip_depth*thin[:-1]
                # A continuous wet lip, a few metres of clear sheet, then
                # scalloped gaps and aerated filaments. Short jets break late.
                onset = np.minimum(1.15, .29*drop)
                opened = np.clip((fall-onset)/np.minimum(1.9, .42*drop), 0., 1.)
                contact = np.clip((phase-(.74 if stair else .88) + .048*relief[sl]+.025*ropes)/.10, 0., 1.)
                if d.style == "slide":
                    contact = np.maximum(contact, np.clip(2*relief[sl]+.22, 0, 1)*opened)
                sheet[sl] = np.minimum(1., fall/.32)*np.clip((1.-phase)*14, 0., 1.)
                tear[sl] = steps.breakup(d.style, a, phase, seed)*opened
                bubbles = .28+.047*ropes+.26*relief[sl]
                if d.style in ("veil", "steps", "curtain"):
                    bubbles += .095*(1.-a*a)
                if stair:
                    contact = np.maximum(contact, (ledge > 0)*np.clip(1.-3.6*phase, 0., 1.))
                    # The next lip sits in the boil of the preceding shelf.
                    contact = np.where((t > .99), 1., contact)
                foam[sl] = np.maximum(contact, opened*np.clip(bubbles, .04, .44))
                sheet[[i, j]] = 0.
                tear[[i, j]] = 0.
        downstream = (u-d.toe)/max(1., min(15., r.widths[j]))
        pool = np.where(downstream >= 0, np.exp(-downstream**2), 0.)
        # Landing scallops continue into the boil, then vanish downstream.
        if d.kind == "waterfall":
            # Smooth short lips in proportion to width. Do not disturb the
            # fixed end sections, including on very short mapped drops.
            run = d.toe-d.along
            span = min(run, max(.2, min(2., r.widths[j]*.25)))
            crest = np.exp(-((u-d.along)/span)**2)*np.clip((d.toe-u)/span, 0., 1.)
            crest *= np.minimum(1., u/span)
            change = min(.29*span, .04*r.widths[i])*(.61*np.sin(7*a+seed)+.26*np.sin(16*a))
            pos += (crest*change)[:, :, None]*fwd[:, None]
            front = np.exp(-((u-d.toe)/span)**2)
            front *= np.minimum(1., np.maximum(0., u-d.along)/max(.001, d.toe-d.along))
            front *= np.minimum(1., (u[-1]-u)/2.)
            shift = front*min(.42*span, .048*r.widths[j])*(.71*np.sin(9*a+seed)+.21*np.sin(19*a))
            pos += shift[:, :, None]*fwd[:, None]
        bed -= pool*(1-a*a)*min(3., d.height*.24)
        # A scalloped landing zone feeds fine trails downstream.
        lanes = .5+.5*np.cos(19*a+2.6*downstream+3*relief)
        foam = np.maximum(foam, pool*np.clip(1.04-.62*a*a+.85*relief, 0, 1))
        # Rings spread from impact and flatten as the foam drifts off.
        span = np.clip(r.widths[j]*.6, 2., 12.)
        distance = np.hypot(u-d.toe, lateral*.85)
        wave = np.where(downstream >= 0, np.exp(-distance/span), 0.)
        stronger = wave > rings[:, :, 1]
        rings[stronger, 0] = distance[stronger]
        rings[stronger, 1] = wave[stronger]
        rings[stronger, 2] = np.broadcast_to(np.maximum(0., u-d.toe), z.shape)[stronger]
        tail = np.exp(-np.maximum(downstream, 0.)*.63)*(downstream >= 0)
        foam = np.maximum(foam, tail*lanes*.58*(1.-a**4))
        if not dry and h > .01 and detail != "far":
            start, end = np.r_[r.xy[i], r.levels[i]], np.r_[r.xy[j], r.levels[j]]
            r.points[d.id] = steps.spray(d, start, end, r.widths[i], wind,
                                         np.random.default_rng([seed, k]), detail)
    bank = np.clip(.22+.39*depth, .32, 3.)*(1 + .38*relief_at(u*.14, 0., seed=seed))
    bank = np.maximum(bank, .12)
    # Three bank vertices each side. The middle projects over the scoured foot.
    cross = np.column_stack([np.full(len(u), b) for b in (-1, 1)])
    lip = np.maximum(-cross*bend[:, None], 0)*np.minimum(.42, w*.12)
    bank_noise = relief_at(u*.34, cross*3., seed=seed)
    bank = bank*(1+.56*bank_noise)
    # A scoured bank reaches the water with little or no exposed beach.
    toe = 1.-.86*np.clip(-cross*bend[:, None]*2, 0, 1)
    edge = w/2
    spans = np.stack([edge+.18*bank*toe, edge+.24*bank*toe-lip, edge+1.3*bank*toe], axis=1)
    # Carry the outer shoulder along a fair curve even over short map segments.
    if detail == "near":
        for _ in range(4):
            spans[1:-1] = .25*(spans[:-2]+2*spans[1:-1]+spans[2:])
    rim = r.xy[:, None, None] + (spans*cross[:, None])[:, :, :, None]*normal[:, None, None]
    rim_z = bank_level[:, None, None] + bank[:, None, :]*np.array([.22, .72, 1.])[None, :, None]
    rim_z = rim_z + .16*relief_at(*rim.transpose(3, 0, 1, 2), seed=seed)
    if detail == "near":
        for _ in range(4):
            rim[1:-1] = .25*(rim[:-2]+2*rim[1:-1]+rim[2:])
            # Keep the shoulder on the high side at the crest.
            residual = rim_z - bank_level[:, None, None]
            rim_z[1:-1] = bank_level[1:-1, None, None] + .25*(residual[:-2]+2*residual[1:-1]+residual[2:])
    floor_xy = r.xy[:, None]+(a*w/2)[:, :, None]*normal[:, None]
    if r.drops:
        floor_xy += recess[:, :, None]*fwd[:, None]
    coords = np.concatenate([rim[:, ::-1, 0], floor_xy, rim[:, :, 1]], axis=1)
    floor = np.column_stack([rim_z[:, ::-1, 0], bed, rim_z[:, :, 1]])
    _pieces(r, coords, floor, normal, bend, avoid, grade, seed, detail, edits, reserved)
    if detail != "far":
        for k, d in enumerate(r.drops):
            if d.kind == "waterfall":
                river_detail.walls(r, d, fwd, normal, np.asarray(wind), seed+k, edits, reserved, dry)
    stone = np.pad(wet, ((0, 0), (3, 3)), mode="edge")
    r.meshes["bed"] = dict(V=np.dstack([coords, floor]).reshape(-1, 3).astype('f'),
                           F=falls._grid_faces(*floor.shape), fr_wet=stone.ravel().astype('f'))
    if r.sources["colour"] == "PEAT":
        turf = np.zeros_like(floor, dtype="f")
        turf[:, :3] = [1., .49, .03]
        turf[:, -3:] = [.03, .49, 1.]
        r.meshes["bed"]["fr_river_turf"] = turf.ravel()
    if not dry:
        # Keep a submerged margin at high stage. Each station is shared by
        # both neighbouring rows, including the lip and the foot.
        time = np.cumsum(travel)[:, None]
        bank = np.max(bank, axis=1, keepdims=True)
        extra = np.clip((r.levels-base)[:, None]/bank, 0, .97)
        extension = np.where(wet[:, :1] > 0, 0., bank*(.05+extra))
        pos += (a**9*extension)[:, :, None]*normal[:, None]
        if grade > .015:
            river_detail.wakes(r, pos, z, foam, avoid, fwd)
            shallow = np.clip(1.-(z-bed)/np.maximum(.05, depth), 0., 1.)
            churn = np.clip((r.speeds[:, None]-.86)*.67, 0., 1.)
            foam = np.maximum(foam, .56*churn*shallow*np.clip(riffle+relief, 0, 1))
            foam *= np.clip((z-bed+.08)/.19, 0., 1.)
            np.minimum(foam, 1., out=foam)
        # Track the same source across the lip as the jet narrows or fans.
        waterline = falls._surface(*pos.transpose(2, 0, 1), z, a*w/2, time*falls.RATE,
                                   lateral, foam, (tear, 1.), .14*sheet if r.drops else 0., .12*foam, age=age,
                                   ripple=np.minimum(1., foam*1.6+min(.48, grade*10)), lanes=foam)
        if r.drops:
            waterline["fr_river_ring"] = rings.reshape(-1, 3)
        optical = np.maximum(z-bed, 0.)
        if r.drops:
            optical = np.where(thickness >= 0., thickness, optical)
        waterline["fr_depth"] = optical.ravel().astype("f")
        r.meshes["water"] = waterline


def _pieces(r, coords, floor, normal, bend, avoid, grade, seed, detail, edits, reserved):
    """Fixed-distance slots. Draw progressively fewer of the same pieces.
    Anchor each to an actual bed vertex. Keep their footprints disjoint.
    """
    grain = "boulder" if grade > .015 else "gravel" if grade > .001 else "sand"
    r.sources["grain"] = grain
    if detail == "far":
        return
    occupied = {}
    cols = floor.shape[1]

    def put(key, kind, i, j, size, angle):
        edit = edits.get(key, {})
        if edit.get("deleted"):
            return
        radius = size*float(edit.get("scale", 1.))
        if not 0 < radius <= 2:
            return
        dx, dy, dz = edit.get("offset", (0, 0, 0))
        x, y = coords[i, j]
        x, y, z = x+dx, y+dy, floor[i, j]+dz
        if not np.isfinite(x+y+z) or (reserved and reserved(x, y, radius)):
            return
        if kind in ("slab", "boulder") and grade > .015 and j > 2 and j < cols-3:
            # Leave at least a third of an emergent stone buried in the bed.
            z += min(radius*(.17 if kind == "slab" else .33), max(0., r.levels[i]-z))
        cell = int(x//4), int(y//4)
        for a in range(cell[0]-1, cell[0]+2):
            for b in range(cell[1]-1, cell[1]+2):
                for px, py, pr in occupied.get((a, b), ()):
                    if (px-x)**2+(py-y)**2 < (pr+radius)**2:
                        return
        occupied.setdefault(cell, []).append((x, y, radius))
        r.pieces.append(dict(id=key, kind=kind, at=(x, y, z), radius=radius,
                             angle=float(angle), row=int(i), source="user" if edit else "guess"))

    rng = np.random.default_rng(seed)
    # Large features first so small gravel cannot crowd out a trunk.
    slots = np.arange(1., r.s[-1], 3.)
    for k, i in enumerate(np.searchsorted(r.s, slots)):
        if avoid[i]:
            continue
        side = 0 if bend[i] > 0 else 1
        angle = np.arctan2(-normal[i, 0], normal[i, 1])
        if grain == "boulder" and rng.random() < .64:
            sizes = rng.uniform(.22, .76, 5)
            visible = range(5) if detail == "near" or edits else range(int(k % 3 == 0))
            for n in visible:
                row = min(len(r.s)-1, i+n)
                key = f"{r.id}/bank/{k}/{n}"
                if not avoid[row] and (detail == "near" or (k % 3 == 0 and n == 0) or key in edits):
                    j = 2 if side == 0 else cols-3
                    put(key, "boulder", row, j, min(.19*r.widths[i], sizes[n]), angle+n)
        if abs(bend[i]) > .12 and rng.random() < .33:
            put(f"{r.id}/roots/{k}", "roots", i, 1 if not side else cols-2,
                min(.65, r.widths[i]*.16), angle + side*np.pi)
        elif k % 5 == seed % 5:
            put(f"{r.id}/wood/{k}", "wood", i, 2 if not k%2 else cols-3,
                min(.83, r.widths[i]*.22), angle+.18)
    if grain == "boulder":
        # Broken transverse ribs appear before the small stones fill their gaps.
        ribs = np.random.default_rng(seed+493)
        for k, i in enumerate(np.searchsorted(r.s, np.arange(2., r.s[-1], 3.8))):
            if avoid[i]:
                continue
            j = int((cols-6)*ribs.uniform(.24, .76))+3
            radius = min(1.48, r.widths[i]*ribs.uniform(.19, .32))
            put(f"{r.id}/rib/{k}", "boulder", i, j, radius, ribs.random()*6)
    if r.sources["colour"] == "PEAT" or (detail == "near" and not r.drops):
        banks = np.random.default_rng(seed+864)
        count = int(r.s[-1]/(.29 if detail == "near" else 1.15))
        for k, i in enumerate(np.searchsorted(r.s, banks.uniform(0, r.s[-1], count))):
            if avoid[i]:
                continue
            angle = np.arctan2(-normal[i, 0], normal[i, 1])
            for side in (0, 1):
                put(f"{r.id}/sedge/{side}/{k}", "sedge", i,
                    1 if not side else cols-2, banks.uniform(.19, .52), angle+side*np.pi)
    # Broken edges, including projecting ledges in the middle of a cascade.
    for d in r.drops:
        if d.kind in ("dam", "weir", "rapids"):
            continue
        shelves = [0., 1/3, 2/3] if d.style == "steps" else [0.]
        for m, f in enumerate(shelves):
            i = np.searchsorted(r.s, d.along+f*(d.toe-d.along)-1e-6)
            for k, j in enumerate(rng.integers(3, cols-3, int(4*r.widths[i])+3)):
                if d.style != "steps" and abs(j-cols//2) < cols*.27 and rng.random() < .83:
                    continue
                size = min(.6, r.widths[i]*.1, d.height*.1)*rng.uniform(.55, 1.55)
                put(f"{d.id}/ledge/{m}/{k}", "slab", i, j, size, rng.random()*6)
        # Rockfall collects at the foot of the wall and breaks the straight toe.
        pool = np.searchsorted(r.s, d.toe)
        for k in range(48 if detail == "near" else 14):
            row = min(len(r.s)-1, pool+1+int(rng.exponential(5.)))
            j = int(rng.uniform(.02, .19)*cols)
            size = min(1.65, r.widths[row]*.17)*rng.uniform(.28, 1.04)
            put(f"{d.id}/talus/{k}", "boulder", row, j if k%2 else cols-1-j, size, rng.random()*6)
    count = min(30000, int(r.s[-1]*np.median(r.widths)*2)+1)
    samples = rng.random((count, 4))
    stride = 1 if detail == "near" else 18
    keep = range(0, count, stride)
    if edits and stride > 1:
        keep = sorted(set(keep).union(k for k in range(count) if f"{r.id}/stone/{k}" in edits))
    for k in keep:
        t, a, b, turn = samples[k]
        i = np.searchsorted(r.s, t*r.s[-1])
        if avoid[i]:
            continue
        j = 3+int(a*(cols-6))
        if grain != "boulder" and floor[i, j] < r.levels[i]-.16:
            continue
        size = min(.22*r.widths[i], (.18+1.07*b**2) if grain == "boulder" else .025+.085*b)
        if grain == "sand":
            size *= .48
        kind = ("slab" if k % 4 == 0 else "boulder") if size > .15 else "gravel"
        put(f"{r.id}/stone/{k}", kind, i, j, size, turn*6.28)


def _twig(path, radius):
    """A taper swept around a branching centreline."""
    axis = _unit(np.gradient(path, axis=0))
    right = _unit(np.cross(axis, [0., 1., 0.]))
    up = np.cross(right, axis)
    theta = np.linspace(0, 2*np.pi, 8, endpoint=False)
    ring = right[:, None]*np.cos(theta)[:, None]+up[:, None]*np.sin(theta)[:, None]
    v = path[:, None]+radius[:, None, None]*ring
    q = np.arange(len(path)*8).reshape(-1, 8)
    q1 = np.roll(q, -1, axis=1)
    f = np.stack([q[:-1], q1[:-1], q1[1:], q[1:]], axis=-1).reshape(-1, 4)
    return v.reshape(-1, 3), f


def shapes(pieces, detail="normal"):
    """Expand only the visible subset. Cluster by material for drawing."""
    batches = {}
    for item in pieces:
        angle, radius = item["angle"], item["radius"]
        c, s = np.cos(angle), np.sin(angle)
        rot = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        kind = item["kind"]
        vs, fs, count = batches.setdefault(kind, ([], [], 0))
        if kind == "strata":
            parts = [river_detail.strata(item, detail)]
        elif kind == "sedge":
            parts = [river_detail.sedge(item["row"], detail)]
        elif kind in ("wood", "roots"):
            if kind == "wood":
                paths = [([(-.94, 0, 0), (-.4, .07, .1), (.24, .10, .09), (.93, 0, .05)], [.11, .13, .09, .05]),
                         ([(.24, .1, .09), (.43, .23, .21), (.56, .35, .29)], [.076, .049, .01])]
            else:
                paths = []
                for i in (-1, 0, 1):
                    end = (.49*i+.06, .48, -.51)
                    paths.extend([([(0, 0, 0), (.28*i, .4, -.16), end, (.66*i, .55, -.73)],
                                   [.095, .07, .044, .014]),
                                  ([end, (.42*i-.05, .58, -.64), (.4*i-.08, .63, -.8)], [.046, .022, .004])])
            parts = [_twig(np.asarray(path, float), np.array(thickness)) for path, thickness in paths]
        else:
            sub = (2 if detail == "near" else 1) if kind in ("boulder", "slab") else 0
            slab = kind == "slab"
            v, f = falls._boulder(int(angle*2) % 12 + (falls.BLOCKS if slab else 0), sub)
            parts = [(v*(1., .84, .36 if slab else .71), f)]
        for v, f in parts:
            vs.append((radius*v)@rot+item["at"])
            fs.append(f+count)
            count += len(v)
        batches[kind] = vs, fs, count
    return {k: dict(V=np.concatenate(v).astype("f"), F=np.concatenate(f).astype("i"))
            for k, (v, f, _) in batches.items()}
