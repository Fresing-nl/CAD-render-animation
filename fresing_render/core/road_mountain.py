"""1035b · Fit a mountain road before joining it to the terrain. See tasks/1035/b-API.md.

Stations are horizontal metres. The section samples are shared by every strip,
including the transition between two retaining systems. No Blender or saved state.
"""
from __future__ import annotations

import math
from functools import cached_property
from dataclasses import dataclass

import numpy as np

from . import place_region, roads

# roads preset, maximum grade, grade through a return, inner radius, extra paving
CLASSES = {
    "main": ("road", .06, .04, 15., 3.),
    "local": ("road", .08, .05, 11., 2.4),
    "lane": ("lane", .10, .06, 8., 1.8),
    "gravel": ("track", .12, .07, 8., 1.6),
    "forest": ("track", .12, .07, 7., 1.6),
    "farm": ("farm", .14, .08, 6., 1.4),
}
MAX_LENGTH = 100000
STEP = roads.MESH_STEP
RUNOUT = 15.  # crown to bank, m


@dataclass
class Side:
    edge: np.ndarray       # unsigned distance to the edge of the paving, including bays
    verge: np.ndarray      # unsigned distance to the wall
    level: np.ndarray      # top of the shoulder
    toe: np.ndarray        # XYZ where bank or wall meets the unmodified ground
    systems: np.ndarray
    barriers: np.ndarray


@dataclass
class Plan:
    name: str
    kind: str
    region: dict
    surface: str
    s: np.ndarray
    xy: np.ndarray
    tangent: np.ndarray
    curve: np.ndarray
    z: np.ndarray
    width: np.ndarray
    bank: np.ndarray
    crown: np.ndarray
    turns: list
    sides: dict
    galleries: list
    gullies: list
    bays: list
    snow: bool
    guesses: list

    @cached_property
    def normal(self):
        return np.column_stack((-self.tangent[:, 1], self.tangent[:, 0]))

    @property
    def ends(self):
        return [dict(line=self.xy[j].tolist(), level=float(self.z[i]), width=float(self.width[i]),
                     cross_fall=[float(sign*self.bank[i]-self.crown[i]) for sign in (1, -1)],
                     direction=self.tangent[i].tolist(), surface=self.surface)
                for i, j in [(0, slice(2)), (-1, slice(-2, None))]]


def _sample(ground, xy):
    h = np.broadcast_to(np.asarray(ground(*xy.T), float), (len(xy),))
    if not np.all(np.isfinite(h)):
        raise ValueError("Missing height on the mountain road")
    return h


def _lengths(xy):
    return np.hypot(*np.diff(xy, axis=0).T)


def _mapped(points, preset, half):
    # Limit spline overshoot on sparse map lines. Test against the corresponding
    # chord, not a possibly much closer chord on the other side of a valley.
    pts = np.asarray(points, float)
    if pts.ndim != 2 or pts.shape[1] != 2 or len(pts) < 2 or not np.isfinite(pts).all():
        raise ValueError("Give at least two finite XY points")
    pts = pts[np.r_[True, _lengths(pts) > .001]]
    if len(pts) < 2 or _lengths(pts).sum() > MAX_LENGTH:
        raise ValueError("Give a road of positive length up to 100 km")
    for step in (np.inf, 12., 6., 3.):
        if np.isfinite(step):
            n = np.ceil(_lengths(pts)/step).astype(int)
            knots = np.cumsum(np.r_[0, n])
            clicks = np.column_stack([np.interp(np.arange(knots[-1]+1), knots, v) for v in pts.T])
        else:
            clicks = pts
        line = roads.new(preset, clicks).line()
        k = np.searchsorted(line.knot_s[1:], line.s).clip(max=len(clicks)-2)
        ab = clicks[k+1]-clicks[k]
        ap = line.xy-clicks[k]
        t = ((ap*ab).sum(1)/(ab*ab).sum(1)).clip(0, 1)
        if np.max(np.linalg.norm(ap-t[:, None]*ab, axis=1)) <= 2.85:
            break
    else:
        raise ValueError("The road would leave the mapped line by over 3 m")
    if line.turns_back() or line.tightest() <= half+1.9:
        raise ValueError("Too tight for the road and shoulders")
    if line.length > MAX_LENGTH:
        raise ValueError("Split the climb into roads under 100 km")
    # Keep every map knot, with at most half a metre between stations.
    s = np.unique(np.r_[np.linspace(0, line.length, math.ceil(line.length/.5)+1), line.knot_s])
    s = s[np.r_[np.diff(s) > .001, True]]
    xy, tangent, curve = line.at(s)
    check = line.xy[::8]
    check = np.vstack([check, line.xy[-1]])
    if len(roads._segments_cross(check, check, same=True)):
        raise ValueError("Split the crossing at a junction")
    return xy, tangent, curve


def _switchbacks(a, b, ground, span, r, grade, bend):
    """Minimum number of full traverses. Two half traverses at the ends.

    For a tangent at angle alpha to the contour, the rise *in plan* of
    one traverse is span*tan(alpha) + 2*r*cos(alpha). A circular return
    turns through pi - 2*alpha. Solve for the pitch before sampling.
    """
    ab = np.asarray([a, b], float)
    if ab.shape != (2, 2) or not np.isfinite(ab).all() or not 0 < span <= MAX_LENGTH:
        raise ValueError("Check the two end points and the span")
    d = math.dist(a, b)
    if not .01 < d <= MAX_LENGTH:
        raise ValueError("Check the distance between the ends")
    rise = abs(np.diff(_sample(ground, ab))[0])
    if rise <= d*grade:
        return _mapped(ab, "road", 0)
    if grade == 0:
        raise ValueError("A level road cannot reach the second height")
    if span < 2*r:
        raise ValueError("Allow more room across the slope for a turn")
    for count in range(1, int(d/(2*r))+1):
        lo, hi = 0., math.pi/2
        for _ in range(40):
            angle = (lo+hi)/2
            if span*math.tan(angle)+2*r*math.cos(angle) < d/count:
                lo = angle
            else:
                hi = angle
        straight = span/math.cos(angle)
        arc = r*(math.pi-2*angle)
        # One metre on each tangent also takes the lower grade.
        if count*((straight-2)*grade+(arc+1.9)*bend) >= rise:
            break
    else:
        raise ValueError("Allow a wider traverse or more space between the ends")
    if count*(straight+arc) > MAX_LENGTH:
        raise ValueError("Split the climb into roads under 100 km")
    up = (ab[1]-ab[0])/d
    axes = np.array([[up[1], -up[0]], up])
    # Spend some spare length pulling bends in where their trial positions
    # run into a spur or hollow. Keep the same tangent angle on every leg.
    trial = np.arange(count)
    sign = 1-2*(trial % 2)
    mid = (trial+.5)/count
    centres = ab[0]+mid[:, None]*(ab[1]-ab[0])+sign[:, None]*axes[0]*(span/2+r)
    heights = _sample(ground, centres)
    mismatch = abs(heights-np.interp(mid, [0,1], _sample(ground, ab)))
    spare = max(0., count*((straight-2)*grade+(arc+1.9)*bend)-rise)
    retract = np.minimum(.17*span, mismatch*4)
    retract *= min(1., .82*spare/(2*grade*max(.001, sum(retract))))
    offsets = np.r_[0., sign*(span/2-retract), 0.]
    lengths = abs(np.diff(offsets))
    if retract.any():
        lo, hi = angle, math.pi/2
        for _ in range(40):
            angle = (lo+hi)/2
            if sum(lengths)*math.tan(angle)+count*2*r*math.cos(angle) < d:
                lo = angle
            else:
                hi = angle
        arc = r*(math.pi-2*angle)
    p = np.zeros(2)
    rows = []
    for i in range(count+1):
        sign = (-1)**i
        length = lengths[i]/math.cos(angle)
        u = np.linspace(0, length, math.ceil(length/STEP)+1)[:-1]
        v = np.array([sign*math.cos(angle), math.sin(angle)])
        rows.append(np.column_stack((p+u[:, None]*v, np.tile(v, (len(u), 1)), u*0)))
        p = p+length*v
        if i < count:
            theta = np.linspace(angle, math.pi-angle, math.ceil(arc/.5)+1)
            q = p+r*np.column_stack((sign*(np.sin(theta)-math.sin(angle)), math.cos(angle)-np.cos(theta)))
            rows.append(np.column_stack((q[:-1], sign*np.cos(theta[:-1]), np.sin(theta[:-1]), theta[:-1]*0+sign/r)))
            p = q[-1]
    result = np.vstack([*rows, [*p, *v, 0.]])
    xy = result[:, :2] @ axes + ab[0]
    xy[-1] = ab[1]
    return xy, result[:, 2:4] @ axes, result[:, 4]


def _runs(values):
    return zip(*[np.flatnonzero(np.diff(np.r_[False, values, False].astype(int)) == k) for k in (1, -1)])


def _turns(s, tangent, curve, radius):
    angle = np.unwrap(np.arctan2(*tangent.T[::-1]))
    bends = sorted(pair for side in (-1, 1) for pair in _runs(side*curve > 1/(radius*3)))
    for a, b in bends:
        if abs(angle[min(b, len(s)-1)]-angle[a]) > math.radians(110):
            yield int(a), int(b)


def _levels(target, allowance, pins):
    """Envelope in metres of available climb. Both envelopes obey every
    local grade limit, so their midpoint and the endpoint clamps do too."""
    u = np.r_[0., np.cumsum(allowance)]

    def lower(h):
        return np.minimum(np.minimum.accumulate(h-u)+u, np.minimum.accumulate((h+u)[::-1])[::-1]-u)

    z = (lower(target)-lower(-target))*.5
    if pins is not None:
        a, b = pins
        if abs(a-b) > u[-1]+1e-7:
            raise ValueError("Too little length to reach the second level at the allowed grade")
        z = np.clip(z, np.maximum(a-u, b-(u[-1]-u)), np.minimum(a+u, b+(u[-1]-u)))
    return z


def _number(value, default):
    try:
        f = abs(float(str(value).strip().rstrip("%")))
        return f if math.isfinite(f) and f else default
    except ValueError:
        return default


def _kind(tags):
    highway = tags.get("highway")
    if highway == "track" and tags.get("surface") in ("asphalt","concrete","paved"):
        return "lane"
    if highway == "track":
        return "forest" if tags.get("access") == "forestry" else "farm"
    if tags.get("surface") in ("gravel", "fine_gravel", "unpaved", "dirt"):
        return "gravel"
    if highway in ("primary", "secondary", "trunk"):
        return "main"
    return "lane" if tags.get("lanes") == "1" or highway == "service" else "local"


def _side(p, sign, edge, ground, year, wall, barrier):
    verge = edge+1.15
    level = p.z + edge*(sign*p.bank-p.crown) - .045
    out = sign*p.normal
    delta = _sample(ground, p.xy+out*verge[:, None])-level
    h = abs(delta)
    historic = year < 1960
    stone = p.region["profile"] in ("IT", "FR", "GB", "ES")
    systems = np.select([h > 7, h > 4, h > 2, h > .65],
                        [np.where(delta > 0, "rock", "anchored"), "anchored" if year >= 1980 else "mortared",
                         "mortared" if historic or stone else "concrete",
                         "dry" if historic or stone else "gabion"], default="grass")
    # Local building traditions where neither the map nor an edit specifies a system.
    country = p.region["country"]
    custom = {
        "IT": ("dry", "parapet") if historic else ("mortared","steel"),
        "AT": ("mortared","blocks") if historic else ("anchored","steel"),
        "FR": ("dry","blocks") if historic else ("mortared","wood"),
        "NO": ("rock","steel"), "CH": ("dry","blocks") if historic else ("gabion","steel"),
        "JP": ("concrete","steel"),
    }.get(country)
    if not wall and custom:
        use = (delta > .65) & (delta < 5.)
        systems = np.where(use, custom[0], systems)
    if not wall and p.kind in ("farm","forest"):
        systems = np.where(h < 1.8, "grass", systems)
    if wall:
        systems = np.full(len(h), wall)
    else:
        for a, b in p.turns:
            systems[a:b] = np.where(systems[a:b] == "grass", "dry" if stone else "concrete", systems[a:b])
    # Bank toes intersect the original slope. Bound the reach on the
    # inside of a bend so even the back of the wall cannot fold over.
    reach = np.clip(np.where(systems == "grass", h*1.6+.45, .55+.10*h), .4, 4.)
    room = 1/np.maximum(sign*p.curve, .00001)-verge-.15
    if min(room) < .3:
        raise ValueError("No room for the retaining wall at this width")
    toe = p.xy + out*np.minimum(verge+reach, verge+room)[:, None]
    toe = np.column_stack((toe, _sample(ground, toe)))
    if not barrier:
        rail = "wood" if p.region["profile"] in ("FR", "NO") else "steel"
        barrier = np.select([delta < -2., delta < -.55, delta < .15],
                            ["parapet" if historic else rail, "blocks" if historic or stone else rail, "posts"],
                            default="none")
        if custom:
            barrier = np.where(delta < -.55, custom[1], barrier)
        if p.kind in ("farm", "forest"):
            barrier = np.where(delta > -1.8, "none", barrier)
    return Side(edge, verge, level, toe, systems, np.broadcast_to(barrier, h.shape).copy())


def fit(way, ground, *, country="", year=2000, edits=None):
    """Make one editable road. See the hand-over for map and user fields."""
    name = str(way["id"])
    data = {**way, **(edits or {}).get(name, {})}
    tags = data.get("tags", {})
    date = str(tags.get("start_date",""))[:4]
    year = int(data.get("year", int(date) if date.isdecimal() and int(date) else year))
    region = place_region.for_country(country, year)
    kind = data.get("kind", _kind(tags))
    if kind not in CLASSES:
        raise ValueError("Unknown mountain road class")
    preset, grade, bend, inner, extra = CLASSES[kind]
    base = roads.KINDS[preset]
    lanes = max(base.lanes, int(_number(tags.get("lanes"), 1)))
    width = max(base.width*lanes/base.lanes, float(data.get("width", _number(tags.get("width"), 0))))
    incline = str(tags.get("incline", "")).strip()
    signed_limit = _number(incline, 100*grade)/100
    if incline in ("0", "0%", "0.0%"):
        signed_limit = 0.
    grade = min(grade, float(data.get("grade", signed_limit)))
    bend = min(grade, bend, float(data.get("bend_grade", bend)))
    if not (0 <= bend <= grade and 0 < width <= 30):
        raise ValueError("Check grade and width")
    radius = inner*(.85 if year < 1960 else 1)+(width+extra)*.5
    mapped = "line" in data
    if mapped:
        xy, tangent, curve = _mapped(data["line"], preset, width/2)
    else:
        xy, tangent, curve = _switchbacks(data["a"], data["b"], ground, data.get("span", 300.), radius, grade, bend)
    ds = _lengths(xy)
    s = np.r_[0., np.cumsum(ds)]
    turns = list(_turns(s, tangent, curve, radius))
    roll = np.clip(curve*radius, -1., 1.)
    for a, b in turns:
        if mapped and max(abs(curve[a:b])) > 1/(radius-.3):
            raise ValueError("The mapped return is too tight for this class and age")
        lo, hi = np.searchsorted(s, [s[a]-RUNOUT, s[b-1]+RUNOUT])
        d = np.maximum(0, np.maximum(s[a]-s[lo:hi], s[lo:hi]-s[b-1]))
        f = 1-d/RUNOUT
        roll[lo:hi] = np.sign(curve[(a+b)//2])*f*f*(3-2*f)
    widths = width+extra*abs(roll)
    bank = -.055*roll
    crown = base.camber*(1-abs(roll))
    normal = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    left, right = [_sample(ground, xy+sign*normal*(widths/2+1.15)[:, None]) for sign in (1, -1)]
    # Equal areas of cut and fill on a planar cross slope before grade clipping.
    target = (left+right)*.5+crown*widths/2+.045
    limits = np.where(abs(curve) > .4/radius, bend, grade)
    for a, b in turns:
        limits[a:b] = bend
    pins = None if mapped else _sample(ground, xy[[0, -1]])
    z = _levels(target, ds*np.minimum(limits[1:], limits[:-1]), pins)
    loose = kind in ("farm", "forest", "gravel")
    surface = data.get("surface", tags.get("surface", "gravel" if loose else "asphalt"))
    facts = {"surface": "surface" in tags, "width": _number(tags.get("width"), 0) >= width,
             "grade": incline.endswith("%") and signed_limit <= grade,
             "edge": tags.get("barrier") in ("guard_rail","wall","no"),
             "wall": tags.get("retaining_wall") in ("yes","no"),
             "galleries": tags.get("covered") in ("yes","avalanche_protector")}
    guesses = [k for k in ("kind", "width", "grade", "bend_grade", "surface", "wall", "edge", "snow",
                           "bays", "gullies", "galleries") if k not in data and not facts.get(k)]
    snow = data.get("snow", region["profile"] in ("NO", "SE", "JP") or max(z) > 1100)
    p = Plan(name, kind, region, surface, s, xy, tangent, curve, z, widths, bank, crown, turns,
             {}, [], [], [], snow, guesses)
    covered = tags.get("covered") in ("yes", "avalanche_protector") or tags.get("tunnel") == "avalanche_protector"
    p.galleries = sorted((float(a), float(b)) for a, b in data.get("galleries", [(0,s[-1])] if covered else ()))
    last = -1
    for a, b in p.galleries:
        if not (last <= a < b <= s[-1] and b-a >= 3):
            raise ValueError("Give separate gallery reaches of at least 3 m on the road")
        last = b
    # A local trough in the uphill ground at least 0.6 m below both flanks.
    high = np.maximum(left, right)
    trough = np.minimum(np.interp(s-8, s, high), np.interp(s+8, s, high))-high
    channels = [float(s[a+np.argmax(trough[a:b])]) for a, b in _runs(trough > .6)]
    p.gullies = sorted(set(float(v) for v in data.get("gullies", channels) if 0 <= v <= s[-1]))
    spacing = 140 if lanes == 1 else 600
    bays = []
    for v in np.arange(spacing/2, s[-1]-20, spacing):
        # Prefer views into a valley over equally spaced paved pockets.
        a, b = np.searchsorted(s, [v-.19*spacing, v+.19*spacing])
        nearby = a+np.flatnonzero((s[a:b] > 20) & (s[a:b] < s[-1]-20) & (abs(roll[a:b]) < .01))
        if len(nearby):
            v = s[nearby[np.argmax(abs(left[nearby]-right[nearby]))]]
        i = np.searchsorted(s, v)
        approach = slice(*np.searchsorted(s, [v-20,v+20]))
        if any(a-20 < v < b+20 for a, b in p.galleries) or max(abs(roll[approach])) > .2:
            continue
        bays.append((v, "passing" if lanes == 1 else "view" if abs(left[i]-right[i]) > 3 else "layby"))
    additions = {-1: np.zeros(len(s)), 1: np.zeros(len(s))}
    for v, use in data.get("bays", bays):
        if not 0 <= v <= s[-1]:
            raise ValueError("Bay outside road")
        i = np.searchsorted(s, v)
        side = 1 if left[i] < right[i] else -1
        if use not in ("passing", "view", "layby"):
            raise ValueError("Choose passing, view or layby")
        reach = slice(*np.searchsorted(s, [v-16,v+16]))
        f = np.clip((16-abs(s[reach]-v))/8, 0, 1)
        extra = f*f*(3-2*f)*{"passing": 2.6, "view": 4., "layby": 3.}[use]
        additions[side][reach] = np.maximum(additions[side][reach], extra)
        p.bays.append((float(v), use, side))
    barrier = data.get("edge", {"guard_rail": "steel", "wall": "parapet", "no": "none"}.get(tags.get("barrier")))
    wall = data.get("wall", {"yes": "concrete", "no": "grass"}.get(tags.get("retaining_wall")))
    if wall not in (None, "dry", "mortared", "concrete", "gabion", "anchored", "rock", "grass"):
        raise ValueError("Unknown retaining system")
    if barrier not in (None, "wood", "steel", "blocks", "posts", "parapet", "none"):
        raise ValueError("Unknown barrier")
    for sign in (-1, 1):
        p.sides[sign] = _side(p, sign, widths/2+additions[sign], ground, year, wall, barrier)
    return p
