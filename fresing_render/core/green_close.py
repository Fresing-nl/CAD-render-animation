"""Small plants of Real place. One shared mesh per species, season, tier and seed.

Dimensions in metres at the plant's nominal height. The plant_close helpers
provide folded surfaces, tubes for stalks and rounded solids for fruit and buds.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from . import plant_close as C, plant_sets, plant_shapes as P, plant_ways as W

UP = np.array([0., 0., 1.])


def _ray(a):
    return np.stack((np.cos(a), np.sin(a), np.zeros_like(a)), axis=-1)


def _fruit(b, centres, radius, height, mat, rng, level=0):
    centres = np.atleast_2d(centres)
    C._solids(b, centres, np.broadcast_to(UP, centres.shape), radius, height, mat,
              rng.uniform(.14, .96, len(centres)), level)


def _leaves(b, rng, origins, dirs, length, width, mat, rows, stalk=.18, kind="", curl=.46):
    p, way = np.array(origins), P._unit(np.array(dirs))
    n = len(p)
    normal = P._unit(UP - way[:, 2:] * way)
    length = np.broadcast_to(length, (n,)) * rng.uniform(.83, 1.12, n)
    shade = rng.uniform(.085, 1., n)
    if stalk:
        end = p + way * (stalk * length[:, None])
        C._stalks(b, p, end, .00086, "bark_green", shade)
        p = end
    C.blades(b, p, way, normal, length, width, mat, shade, rng, rows,
             sickle=.13, curl=curl, fold=.47 if kind == "nettle" else .26, wave=.043)
    # Both sides of the rib share a centreline. Shape just the outer margins.
    if kind in ("holly", "ivy", "nettle", "bramble"):
        v = b.v[-1].reshape(n, rows+1, 4, 3)
        t = np.linspace(0, 1, rows+1)
        if kind == "ivy":
            wave = np.interp(t, [0, .18, .34, .57, .72, 1], [1, 1.6, .69, 1.2, .48, 1])
        elif kind == "holly":
            wave = np.where(np.arange(rows+1) % 3 == 1, 1.24, .83)
        else:
            wave = np.where(np.arange(rows+1) % 2, 1.08, .9)
        for side in (0, 3):
            v[:, :, side] += (wave-1)[None, :, None] * (v[:, :, side]-v[:, :, 1])


def _flower(b, rng, tip, poppy, bloom, fine):
    if not bloom:
        _fruit(b, tip, .006, .009, "seed_husk", rng, 1)
        return
    n = 6 if poppy else (24 if fine else 14)
    a = np.arange(n)*np.pi*2/n + rng.uniform(0, 1)
    tilt = _ray(rng.uniform(0, 6.28)) * rng.uniform(.05, .52)
    ray = _ray(a)
    up = P._unit(UP + tilt)
    ray[:, 2] = -(ray @ tilt) + rng.uniform(-.17, .18, n) + (.59 if poppy else .06)
    length = .034 if poppy else .021
    C.blades(b, np.tile(tip, (n, 1)), P._unit(ray), np.tile(up, (n, 1)),
             rng.uniform(.91, 1.13, n)*length, 1.12 if poppy else .25,
             "petal_scarlet" if poppy else "petal_cream", rng.uniform(.78, 1, n),
             rng, 8 if fine else 3, "round", curl=-.35 if poppy else .24, fold=.13)
    mat = "flower_eye" if poppy else "flower_disk"
    _fruit(b, tip+.002*up, .008, .005, mat, rng, 1)
    if fine:
        # Successive florets around the head, golden angle apart.
        i = np.arange(43)
        r = np.sqrt(i/43)
        _fruit(b, tip + _ray(2.4*i)*(.007*r[:, None]) + (.008-.003*r*r)[:, None]*up,
               .0011, .0014, mat, rng)


def _herb(b, rng, name, fine, bloom):
    nettle = name == "nettle"
    for j in range(6 if nettle else 4):
        t = np.linspace(0, 1, 13)
        a = rng.uniform(0, 6.28)
        h = (1 if nettle else .6) * rng.uniform(.72, 1.)
        path = (h*t[:, None]-.006)*UP + _ray(a)*(.035+.115*t**1.5)[:, None]
        path += _ray(a+1.57)*(.014*np.sin(5*t))[:, None]
        P.tube(b, path, .0028-.0016*t, "bark_green", 6 if fine else 3)
        if nettle:
            nodes = np.arange(2, 13)
            angle = a + nodes*np.pi/2
            at = np.repeat(path[nodes], 2, axis=0)
            d = _ray(np.repeat(angle, 2)+np.tile([0, np.pi], len(angle)))
            d[:, 2] = np.repeat(.1+.44*t[nodes], 2)
            _leaves(b, rng, at, d, np.repeat(.142-.105*t[nodes]**3, 2), .58, "leaf_nettle",
                    24 if fine else 7, .29, name, .81)
            if bloom:
                for k in (8, 9, 10):
                    q = np.linspace(0, 1, 10)[:, None]
                    strand = path[k]+q*.055*_ray(a+k*1.57)-q*q*.043*UP
                    P.tube(b, strand, np.full(10, .0008), "bark_green", 3)
                    _fruit(b, strand, .0028, .0022, "leaf_nettle", rng)
        else:
            _leaves(b, rng, path[1:9], _ray(a+np.arange(8)*2.4)+.48*UP,
                    np.linspace(.092, .029, 8), .24, "leaf_nettle", 6 if fine else 3)
            _flower(b, rng, path[-1], name == "poppy", bloom, fine)


def _fern(b, rng, fine):
    for j in range(9 if fine else 6):
        a = j*2.4 + rng.normal(0, .17)
        t = np.linspace(0, 1, 23)
        length = rng.uniform(.57, .83)
        lean = rng.uniform(.22, 1.)
        path = length*((t-.65*lean*t**2)[:, None]*UP + (lean*t**1.6)[:, None]*_ray(a))
        P.tube(b, path, .004-.0036*t, "bark_green", 5 if fine else 3)
        for side in (-1, 1):
            d = side*_ray(a+1.57)+.26*_ray(a)+.11*UP
            sizes = .146*np.sin(np.linspace(.64, 3., 18))**.78
            tips = path[5:]+sizes[:, None]*d
            C._stalks(b, path[5:], tips, .0008, "bark_green", np.ones(18))
            if fine:
                along = np.linspace(.06, .98, 9)
                centres = path[5:, None]+(sizes[:, None]*along)[..., None]*d
                at = np.repeat(centres.reshape(-1, 3), 2, axis=0)
                axes = np.tile([d*.49+_ray(a), d*.49-_ray(a)], (len(at)//2, 1))
                sizes = np.repeat((sizes[:, None]*(.24-.16*along)).ravel(), 2)
                _leaves(b, rng, at, axes, sizes, .55, "leaf_fern", 4, 0)
            else:
                _leaves(b, rng, path[5:], np.tile(d, (18, 1)), sizes, .28, "leaf_fern", 3, 0)


def _grass(b, rng, name, fine):
    reed, flat, cut = name == "reed", name == "trodden", name == "mown"
    h = {"reed": 1.9, "trodden": .043, "mown": .085, "meadow": .28,
         "straw_tuft": .65}.get(name, .49)
    n = (11 if reed else 156 if cut or flat else 107) if fine else (5 if reed else 42)
    a = rng.uniform(0, 6.28, n)
    foot = _ray(a)*(.19*np.sqrt(rng.random((n, 1))))-.006*UP
    length = h*rng.uniform(.78 if cut else .44, 1., (n, 1))
    s = np.linspace(0, 1, 9 if fine else 5)
    k = len(s)
    t = s[None, :, None]
    d = _ray(a + rng.normal(0, .48, n))
    scale = length[:, None]
    bend = rng.uniform(.05, .97, (n, 1, 1))
    if flat:
        line = foot[:, None] + t*.14*(_ray(.4)+.22*d[:, None])+UP*scale*(2*t-1.42*t*t)
    else:
        line = foot[:, None]+scale*(UP*(t-.46*bend*t*t)+d[:, None]*bend*t**1.55)
    if reed:
        for path, angle in zip(line, a):
            P.tube(b, path, .007-.004*s, "bark_green", 5)
            axes = _ray(angle+np.arange(k-2)*3.02)+.52*UP
            _leaves(b, rng, path[1:-1], axes, .42, .065, "grass_blade", 9 if fine else 3, 0, curl=.83)
    else:
        # A twisting taper. The mower leaves a blunt end on every blade.
        side = _ray(a[:, None]+1.57+s*rng.normal(0, .55, (n, 1)))
        width = rng.uniform(.0013, .0036, (n, 1, 1))*(1-(.24 if cut else .99)*t**1.7)
        v = np.stack((line-side*width, line+side*width), axis=2)
        q = np.arange(n)[:, None]*k*2 + np.arange(k-1)*2
        f = q[..., None]+[0, 1, 3, 2]
        u = rng.random(n)
        if name == "straw_tuft":
            u *= .14
        b.add(v, f.reshape(-1, 4), "grass_blade", np.repeat(u, k-1))
    if name not in ("meadow", "mown", "trodden"):
        for i in range(min(n, 6 if fine else 3)):
            stature = rng.uniform(.72, 1.17)
            bow = rng.uniform(.07, .42)
            path = line[i] if reed else foot[i] + h*(stature*s[:, None]*UP+bow*s[:, None]**2*d[i])
            if not reed:
                P.tube(b, path, .0016-.0008*s, "bark_green", 4)
            count = 34 if fine else 10
            q = np.linspace(0, 1, count)[:, None]
            ear = path[-1]+(.17 if reed else .078)*stature*(q*UP+q*q*bow*2*d[i])
            P.tube(b, ear, np.full(count, .0007), "bark_green", 3)
            w = (.0008+.0016*np.sin(q[:, 0]*3.1))*rng.uniform(.68, 1.2, count)
            mat = "seed_husk" if i == 0 or rng.random() < .75 or name == "straw_tuft" else "grass_blade"
            _fruit(b, ear+_ray(np.arange(count)*2.4)*w[:, None]*.74, w, w*2.7, mat, rng)


def _floor(b, rng, name, fine):
    if name == "litter":
        n = 75 if fine else 24
        a = rng.uniform(0, 6.28, n)
        p = _ray(a)*np.sqrt(rng.random((n, 1)))*.41
        p[:, 2] = rng.uniform(.001, .014, n)
        _leaves(b, rng, p, _ray(a*7)+.09*UP, .086, .62, "leaf_fallen", 11 if fine else 5, 0, curl=-.31)
        return
    if name == "fallen_limb":
        t = np.linspace(-1, 1, 17)
        line = np.stack((.76*t, .04*np.sin(5*t), .051+.018*np.cos(5*t)), axis=1)
        sides = 17 if fine else 7
        c = C.Close(depth=.009, cell=.018, long=6.)
        grain = np.random.default_rng(rng.integers(10**6))
        path, radii, along = C._resample(line, .06-.024*t, .009 if fine else .055)
        C.skin(b, path, radii, along, "bark", 48 if fine else 11, c, int(grain.integers(9999)), cap=False)
        # Exposed wood and a splintered end grain at both breaks.
        for point, sign, r in [(line[0], -1, .084), (line[-1], 1, .036)]:
            axis = np.array([sign, 0., 0.])
            P.tube(b, [point-.03*axis, point+.012*axis], [r*.94, r*.86], "wood_break", sides)
            for a in rng.uniform(0, 6.28, sides):
                q = point+r*.77*np.array([0, np.cos(a), np.sin(a)])
                P.tube(b, [q-.02*axis, q+rng.uniform(.016, .073)*axis], [.009, .001], "wood_break", 4)
        for i in (4, 9, 12):
            q = line[i]
            lateral = rng.choice([-1, 1])*rng.uniform(.07, .31)
            end = q+[rng.uniform(-.14, .23), lateral, rng.uniform(.04, .16)]
            joint = .5*(end+q)+[.021, -.02, .014]
            P.tube(b, [q, joint, end], [.034, .018, .008], "bark", 8)
            P.tube(b, [joint, joint+[.12, lateral*.2, .04]], [.013, .002], "bark", 5)
            for angle in (0., 2.1, 4.2):
                start = end+.003*_ray(angle)
                P.tube(b, [start, start+rng.uniform(.09, .25)*(end-joint)], [.0045, .001], "wood_break", 4)
        return
    n = 73 if fine else 24
    p = _ray(rng.uniform(0, 6.28, n))*np.sqrt(rng.random((n, 1)))*.24
    p[:, 2] = rng.uniform(.001, .014, n)
    _fruit(b, p, rng.uniform(.035, .076, n), rng.uniform(.013, .031, n), "moss_tip", rng, int(fine))
    if fine:
        bases = np.repeat(p, 12, axis=0)+rng.normal(0, .011, (12*n, 3))
        _leaves(b, rng, bases, _ray(np.arange(12*n))+2.6*UP, .058, .21, "moss_tip", 3, 0)


def _spray(b, rng, name, month, fine):
    """Side shoots born on the cane. Ivy trails and brambles arch back down."""
    h, radius, length, width, mat = {
        "bramble": (.92, .57, .086, .62, "leaf_bramble"),
        "holly": (2., .86, .085, .54, "leaf_holly"),
        "laurel": (2., .94, .148, .43, "leaf_laurel"),
        "ivy": (.7, .39, .084, .92, "leaf_ivy"),
        "box_hedge": (.78, .44, .039, .58, "leaf_box"),
        "heather": (.51, .49, .043, .14, "needles_heather"),
    }[name]
    at, angles, fruit = [], [], []
    count = {"holly": 24, "laurel": 19, "box_hedge": 24, "heather": 21}.get(name, 10)
    for j in range(count):
        a = j*2.4+rng.normal(0, .23)
        t = np.linspace(0, 1, 10)
        spread = rng.uniform(.18, .96)
        z = t*(1.12-.33*spread)
        if name == "bramble":
            z = 3.36*t*(1-.89*t)
        if name == "ivy":
            z = t*(1-.75*spread)
        start = .47 if name in ("box_hedge", "heather") else .05
        path = _ray(a)*radius*spread*(start+(1-start)*t[:, None]) + UP*(z[:, None]*h-.008)
        path += _ray(a+1.57)*(.045*np.sin(6*t))[:, None]
        bark = "bark_green" if name in ("ivy", "bramble") else "bark"
        P.tube(b, path, h*(.008-.007*t), bark, 6)
        for k in range(2, 10):
            phi = a+k*2.4
            axis = _ray(phi)+UP*rng.uniform(.28, 1.15)
            end = path[k]+axis*radius*rng.uniform(.21, .53)
            q = np.linspace(0, 1, 8 if fine else 6)
            bow = (UP*.13+_ray(phi+1.57)*.048)*radius
            twig = path[k]+q[:, None]*(end-path[k])-(q*(1-q))[:, None]*bow
            P.tube(b, twig, .0008+h*.003*(1-q)**1.4, bark, 4)
            for base, s in zip(twig[1:], q[1:]):
                angle = phi+s*19
                at.append(base)
                angles.append(angle)
                if name == "bramble" and fine:
                    # Three leaflets from one petiole.
                    at.extend([base, base])
                    angles.extend([angle-1., angle+1.])
            if rng.random() < (.84 if name == "heather" else .4):
                fruit.append(twig[-3] if name == "holly" else end)
    d = _ray(np.array(angles))
    d[:, 2] = rng.uniform(.05, .79, len(at))
    rows = (10 if name not in ("heather", "box_hedge") else 4) if fine else 3
    _leaves(b, rng, at, d, length, width, mat, rows, .3 if name == "ivy" else .13, name)
    for tip in fruit:
        if name == "bramble" and 7 <= month <= 10:
            _fruit(b, tip+rng.normal(0, .004, (18, 3)), .004, .004, "fruit_bramble", rng)
        if name == "holly" and month in (10, 11, 12, 1, 2):
            _fruit(b, tip+_ray(np.arange(4)*2.4)*.008, .007, .007, "fruit_holly", rng, 1)
        if name == "heather" and month in (7, 8, 9):
            q = np.arange(8)[:, None]
            shoot = tip+q*UP*.008
            P.tube(b, shoot, np.full(len(q), .001), "bark_green", 3)
            _fruit(b, shoot+_ray(q[:, 0]*2.4)*.003, .005, .0055, "flower_heather", rng)


def _tree(row):
    """Reuse the close-up forks and root flare. Keep cambium thin on young wood."""
    name = row["plant"]
    p = plant_sets.plants()[name]
    n = W.numbers(p.way, p.grow)
    c = replace(C.numbers(name), litter=0)
    if row["role"] in ("young", "saplings"):
        c = replace(c, bark="smooth", depth=.001, roots=.62, sticks=4)
    elif name in ("beech", "hornbeam"):
        c = replace(c, bark="smooth", depth=.003, twist=.04)
    elif name == "silver_birch":
        c = replace(c, bark="peel", rough_foot=.9, depth=.005)
    elif name in ("old_oak", "olive"):
        c = replace(c, bark="furrow", depth=.012, cell=.021, twist=.076)
    if p.way in ("stems", "umbrella"):
        n = replace(n, flare=1.65, limb=max(1.48, n.limb), spread=n.spread*.78)
    if p.way == "umbrella":
        n = replace(n, base=n.base*.78)
    seed = plant_sets._seed(name, row["variant"])
    return W.crown(n, seed, "DETAILED", close=C._tree(c, C.flat))


def shape(row):
    name, fine = row["plant"], row["lod"] == "DETAILED"
    rng = np.random.default_rng(plant_sets._seed(name, row["variant"]))
    b = C.CloseBuf()
    if name in ("oxeye", "poppy", "nettle"):
        _herb(b, rng, name, fine, row["flowers"])
    elif name == "fern":
        _fern(b, rng, fine)
    elif name in ("litter", "moss_mat", "fallen_limb"):
        _floor(b, rng, name, fine)
    elif name in ("mown", "trodden", "meadow", "straw_tuft", "hay_tuft", "reed", "feather_grass"):
        _grass(b, rng, name, fine)
    elif name in ("bramble", "holly", "laurel", "ivy", "box_hedge", "heather"):
        _spray(b, rng, name, row["month"], fine)
    elif fine and plant_sets.plants()[name].way in ("tree", "stems", "umbrella", "hanging"):
        return _tree(row)
    else:
        return _round_leaves(plant_sets.shape(name, row["variant"], row["lod"]), fine, rng)
    return b


def _light_leaves(buf, at, way, normal, length, width, material, shade):
    """Single folded ribbon through four stations with a narrow stalk.

    The light form is shared by the low canopy across a whole tile. Avoid
    carrying duplicate rib vertices and separate tubes at that scale.
    """
    side = np.cross(normal, way)
    v = []
    for t, w in ((-.08, .012), (0., .018), (.22, .39), (.48, .48), (.77, .31)):
        centre = at + length[:, None]*(t*way-.17*t*t*normal)
        rise = normal*(width*w*.24)[:, None]
        across = side*(width*w)[:, None]
        v.extend((centre+rise+across, centre+rise-across))
    v.append(at+length[:, None]*(way-.17*normal))
    base = np.arange(len(at))[:, None]*len(v)
    quads = (base[:, None]+np.arange(0, 8, 2)[None, :, None]+[0, 1, 3, 2]).reshape(-1, 4)
    start = buf.add(np.stack(v, axis=1), quads, material, np.repeat(shade, 4))
    buf.faces(base+[8, 9, 10], material, start, shade)


def _round_leaves(buf, fine, rng):
    """Expand the paired half blades of 0814 at their original twig positions."""
    verts = buf.verts()
    finish = C.CloseBuf()
    kept = []
    i = 0
    while i < len(buf._f):
        f, mat, shade = buf._f[i]
        i += 1
        if mat.startswith(("leaf_", "flower_")) and i < len(buf._f):
            other, m, _ = buf._f[i]
            if (mat == m and f.shape == other.shape and f.shape[1] in (3, 4)
                    and np.array_equal(f[:, 0], other[:, -1]) and np.array_equal(f[:, -1], other[:, 0])):
                i += 1
                at, end = verts[f[:, 0]], verts[f[:, -1]]
                way = P._unit(end-at)
                length = np.linalg.norm(end-at, axis=1)
                cross = verts[f[:, 1]]-verts[other[:, -2]]
                wide = np.linalg.norm(cross, axis=1)/np.maximum(length, .0001)
                normal = P._unit(np.cross(way, cross))
                if mat == "flower_white":
                    # Elder bears sprays of small florets on a broad head.
                    C._stalks(finish, at-way*(length*.12)[:, None], at, .001, "bark_green", shade)
                    for k in range(3):
                        _fruit(finish, at+length[:, None]*.103*_ray(k*2.1),
                               .012, .008, mat, rng)
                elif fine:
                    C.blades(finish, at, way, normal, length, wide, mat, shade, rng, 6)
                    C._stalks(finish, at-way*(length*.12)[:, None], at, .0011, "bark_green", shade)
                else:
                    _light_leaves(finish, at, way, normal, length, wide*length, mat, shade)
                continue
        kept.append((f, mat, shade))
    if finish.n:
        buf._f = kept
        offset = buf.n
        buf.v.extend(finish.v)
        buf.n += finish.n
        for f, m, u in finish._f:
            buf.faces(f, m, offset, u)
    return buf
