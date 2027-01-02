"""North Sea fish. Rings run nose to tail in fractions of length. Coordinates in metres, X forward."""
from functools import partial

import numpy as np

from .life import Kind, Track, distance
from .life_birds import Buf, _grid

# Length, half depth, half beam, tail fork, back, flank
FISH = {
    "mackerel": (.31, .101, .057, .082, (.034, .084, .092), (.48, .57, .56)),
    "pouting": (.245, .161, .071, .024, (.116, .072, .043), (.49, .32, .21)),
    "sprat": (.135, .094, .046, .078, (.024, .065, .087), (.62, .68, .69)),
    "cod": (.56, .112, .076, .008, (.095, .097, .043), (.32, .28, .14)),
    "wrasse": (.355, .154, .082, -.011, (.043, .092, .066), (.13, .26, .19)),
    "plaice": (.37, .198, .039, -.012, (.15, .12, .074), (.389, .342, .234)),
}
FINS = {
    "mackerel": ((.25, .44, .072), (.46, .855, .047)),
    "sprat": ((.42, .61, .078),),
    "wrasse": ((.23, .807, .067),),
    "cod": ((.24, .39, .078), (.4, .64, .061), (.68, .853, .048)),
    "pouting": ((.205, .35, .117), (.36, .623, .055), (.64, .845, .045)),
    "plaice": ((.068, .868, .046),),
}
TAU = np.pi * 2
DARK = (.007, .01, .012)
STEPS = 20


def oval(b, centre, radii, colour, sides=10):
    a = np.arange(sides) * TAU / sides
    v = np.linspace(-1.57, 1.57, 7)[:, None]
    pts = np.stack(np.broadcast_arrays(np.cos(v)*np.cos(a), np.cos(v)*np.sin(a), np.sin(v)), -1)
    b.add(centre + pts.reshape(-1, 3)*radii, _grid(len(v), sides, True), colour)


def ribbon(b, root, edge, colour):
    points = np.stack((root, edge), 1).reshape(-1, 3)
    b.add(points, _grid(len(root), 2), np.tile([np.array(colour)*.66, colour], (len(root), 1)))


def tube(b, path, radii, colour, sides=7):
    path = np.array(path)
    tangent = np.gradient(path, axis=0)
    tangent /= np.maximum(1e-8, distance(tangent))[:, None]
    axis = np.eye(3)[np.argmin(np.max(abs(tangent), axis=0))]
    u = np.cross(tangent, axis)
    u /= np.maximum(1e-8, distance(u))[:, None]
    v = np.cross(tangent, u)
    a = np.arange(sides)[:, None]*TAU/sides
    rings = path[:, None] + np.asarray(radii)[:, None, None]*(u[:, None]*np.cos(a)+v[:, None]*np.sin(a))
    b.add(rings.reshape(-1, 3), _grid(len(path), sides, True), colour)


def shape(key, pose, far):
    length, d, w, fork, back, flank = FISH[key]
    phase = TAU * (pose % STEPS) / STEPS
    flat = key == "plaice"
    b = Buf()
    n = 8 if far else 28
    sections = [0, .034, .09, .18, .32, .443, .56, .70, .8, .86, .9]
    profile = [.086, .34, .57, .83, 1, .99, .82, .55, .28, .19, .16]
    if flat:
        profile = [.075, .19, .41, .68, .96, 1, .89, .61, .31, .19, .16]
    if key in ("cod", "wrasse"):
        profile[-3:] = [.43, .315, .31]

    def depth(s):
        return d*np.interp(s, sections, profile)

    s = np.array(sections) if far else np.linspace(0, .9, 47)
    a = np.arange(n)*TAU/n
    h = np.sin(a)
    y = w*np.interp(s, sections, [.13, .37, .68, .92, 1, .91, .69, .41, .23, .15, .115])
    x, y, z = np.broadcast_arrays(.5-s[:, None], y[:, None]*np.cos(a), depth(s)[:, None]*h)
    rgb = np.broadcast_to(flank, (*x.shape, 3)).copy()
    rgb[:, h > .47] = back
    rgb[:, h < -.52] = (.72, .69, .57)
    t = s[:, None]
    if flat:
        rgb[:] = flank
        rgb[y < 0] = (.65, .60, .51)
    if key == "pouting":
        rgb[(np.cos((t-.3)*36) > .04) & (t > .22) & (h > -.42)] *= .52
    if not far:
        g = np.random.default_rng(430)
        rgb *= g.uniform(.79, 1.12, x.shape)[..., None]
        if key in ("wrasse", "cod", "plaice"):
            mask = (h > -.58) if not flat else (y > 0)
            rgb[(g.random(x.shape) < .24) & mask] *= .46
            if key == "wrasse":
                rgb[(g.random(x.shape) < .2) & mask] = (.68, .365, .14)
            if flat:
                for u, v in zip(g.uniform(.13, .79, 26), g.uniform(-.135, .135, 26)):
                    rgb[((t-u)**2 + (z-v)**2 < .00029) & mask] = (.73, .197, .035)
        if key in ("mackerel", "cod", "sprat"):
            for side in (-1, 1):
                line = np.arange(.21, .885, .025)
                height = .031*np.exp(-((line-.32)/.21)**2)
                width = np.interp(line, s, y[:, 0])*np.sqrt(1-(height/depth(line))**2)
                tube(b, np.c_[.5-line, side*width, height], np.full(len(line), .0027), (.75, .77, .65), 4)
        rgb[abs(t+.041*h**2-.211) < .01] *= .42
    faces = [tuple(reversed(f)) for f in _grid(len(s), n, True)]
    faces += [tuple(range(n)), tuple(range(x.size-1, x.size-1-n, -1))]
    b.add(np.stack((x, y, z), -1).reshape(-1, 3), faces, rgb.reshape(-1, 3))
    fin = np.array(flank)*(.97 if flat else .56)
    fringe = np.zeros(0, int)
    tail_start = b.n
    v = np.linspace(-1, 1, 5 if far else 19)
    ribbon(b, np.c_[v*0-.378, v*0, v*d*.185],
           np.c_[v*0-.5+fork*(1-abs(v)**1.4), v*0, v*(.108 if fork > .04 else .084)], fin)
    tail_end = b.n
    for side in (-1, 1):
        folds = FINS[key] if side > 0 or flat else ((.48 if key != "sprat" else .62, .84, .042),)
        for start, end, size in folds:
            u = np.linspace(0, 1, 5 if far else 24)
            r = start+(end-start)*u
            sweep = .026*np.sin(u*np.pi)
            lift = np.sin(u*np.pi)**.49 * size
            if not flat:
                lift *= np.interp(u, [0, .17, .39, .87, 1], [.9, 1.53, .84, .57, .16])
            fringe = np.r_[fringe, np.arange(b.n, b.n+2*len(r))]
            ribbon(b, np.c_[.5-r, u*0, side*depth(r)*.89],
                   np.c_[.5-r-sweep, u*0, side*(depth(r)+lift)], fin)
        if flat and side < 0:
            continue
        ribbon(b, [[.29, side*w*.89, .01], [.246, side*w*.94, -.039]],
               [[.17, side*w*1.72, -.013], [.144, side*w*1.53, -.051]], fin)
        if far:
            continue
        for eye in ([.038, -.014] if flat else [.024]):
            centre = np.array([.388 if eye >= 0 else .361, side*w*.74, eye])
            oval(b, centre, (.024, .012, .023), (.67, .52, .23))
            oval(b, centre+[0, side*.01, 0], (.016, .009, .016), DARK)
            oval(b, centre+[.006, side*.018, .006], (.003, .002, .003), (.89, .96, 1))
        if key in ("mackerel", "pouting"):
            oval(b, (.304, side*w*.906, .021), (.017, .005, .02), DARK)
        tube(b, [(.502, 0, 0), (.467, side*w*.38, -.012), (.413, side*w*.63, -.018)],
             [.003, .004, .001], DARK)
    if not far and key in ("cod", "pouting"):
        tube(b, [(.478, 0, -.024), (.475, 0, -.067), (.463, 0, -.092)], [.005, .003, .0005], fin)
    pts, faces, rgb = b.out()
    u = .5-pts[:, 0]
    wave = (.009-.036*u+.124*u*u)*np.sin(phase-TAU*u/.95)
    if flat:
        # The eyed side faces up. At rest sink the pale side into the sand.
        pts[:, 1], pts[:, 2] = -pts[:, 2].copy(), pts[:, 1].copy()
        # After the fast strokes, damp the last phase over eight poses.
        strength = 1. if pose < STEPS else (pose-STEPS)/8.
        if pose >= STEPS:
            wave = (.009-.036*u+.124*u*u)*np.sin(.84*TAU-TAU*u/.95)
        pts[:, 2] *= .54+.46*strength
        pts[:, 2] += wave*.7*strength
        pts[fringe, 2] += strength*.009*np.sin(phase*2-17*u[fringe])
        rgb = np.c_[rgb, np.ones(len(rgb))]
        rgb[fringe, 3] = .57
        rgb[tail_start:tail_end, 3] = .69
    else:
        pts[:, 1] += wave
    return pts*length, faces, rgb


def swim(xyz, fps, length, phase, roll=0.):
    """Integrate distance, so a stopped tail stays stopped and a fast turn costs beats."""
    delta = np.diff(xyz, axis=0)
    beats = np.r_[0., np.cumsum(distance(delta))]/(.65*length)
    pose = np.floor(STEPS*(phase+beats)).astype(int) % STEPS
    v = np.gradient(xyz, axis=0)*fps if len(xyz) > 1 else np.zeros_like(xyz)
    yaw = np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
    pitch = -np.arctan2(v[:, 2], np.maximum(distance(v[:, :2]), .001))
    return Track(xyz, np.column_stack((np.broadcast_to(roll, yaw.shape), pitch, yaw)), pose)


class MarineKind(Kind):
    """Uses the underwater finish in the Blender player."""


def fish(key, label, paths):
    return MarineKind(key, label, lambda w: w.sea and "mackerel" in w.extra, partial(paths, key),
                partial(shape, key), FISH[key][0]*.54, 7., camera_min=1.5)
