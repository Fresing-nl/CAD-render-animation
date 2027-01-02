"""Loose sheets, site work and applied details for wall_details. All dimensions in metres."""
import math

from .building_pieces import Op, CLOSE, awnings
from .wall_details import CAPS, DARK, STEEL, mix

BLUE = "cloth", "blue"
RED = "cloth", "red"
WHITE = "cloth", "white"
WOOD = "beam", "timber oak"


def sheet(m, point, nx, nz, look, freedom):
    rows = []
    for j in range(nz+1):
        v = j/nz
        row = []
        for i in range(nx+1):
            u = i/nx
            p = point(u, v)
            row.append(p)
            m.free[p] = freedom(u, v)
            if j and i:
                m.face([row[-2], p, rows[-1][i], rows[-1][i-1]], look, smooth=True)
        rows.append(row)
    return rows


def line(m, a, b, across, washing, rng):
    offset = -.28 if washing else -.07
    # Hooks on opposite walls point into the gap.
    far_offset = -offset if across < 2*offset else offset
    start, end = (a[0], offset, a[1]), (b[0], far_offset+across, b[1])
    length = math.dist(start, end)
    sag = min(.085*length, min(a[1], b[1])-(2.95 if washing else 2.25))
    if sag <= 0 or length < (.9 if washing else .3):
        raise ValueError("Leave room above the pavement and between the hooks")

    def at(t):
        # Same parabolic span as cab_move.hang, specified by vertical clearance.
        x, y, z = mix(start, end, t)
        return x, y, z-4*sag*t*(1-t)

    for (x, y, z), reach in ((start, offset), (end, far_offset)):
        m.tube([(x, y-reach, z), (x, y, z)], .016, STEEL, 10, CAPS)
        m.tube([(x, y-reach, z), (x, y-reach+math.copysign(.018, reach), z)], .044, DARK, 12, CAPS)
        m.tube([(x, y+.018, z), (x, y-.018, z)], .034, DARK, 12, CAPS)
    path = [at(i/32) for i in range(33)]
    first = len(m.V)
    m.tube(path, .005 if washing else .012, DARK, 8)
    if not washing:
        for p in m.V[first:]:
            t = min(range(33), key=lambda k: math.dist(p, path[k]))/32
            m.free[p] = .045*math.sin(math.pi*t)
        return
    n = min(32, max(1, int(length/.7)))
    for k in range(n):
        low, high = (k+.09)/n, (k+rng.uniform(.68, .94))/n
        h = rng.uniform(.38, .79)
        for t in (low, high):
            x, y, z = at(t)
            m.box(x-.011, x+.011, y-.014, y+.014, z-.044, z+.032, WOOD)

        def laundry(u, v):
            x, y, z = at(low+(high-low)*u)
            return (x+.034*v*v, y+.032*math.sin(19*u+2*v+k)*v-.07*v*v,
                    z-h*v-.024*math.sin(math.pi*u)+.014*v*math.cos(17*u))

        sheet(m, laundry, 20, 10, (WHITE, BLUE, WHITE, RED)[k % 4], lambda u, v: .115*v*v)


def cover(m, x, u, z, v, depth):
    """Cover the envelope of a load from the near side over the top, with a skirt on all four sides."""
    def side(a, b, out):
        length = math.dist(a, b)
        count = max(2, round(length/.57))

        def point(s, t):
            wave = math.sin(math.pi*s*count)**2
            fold = wave*(.027+.047*math.sin(11*s+3*t)**2)*t
            return (a[0]+s*(b[0]-a[0])+out[0]*fold, a[1]+s*(b[1]-a[1])+out[1]*fold,
                    v+(z-v)*t+.078*wave*t**3)

        rows = sheet(m, point, count*12, 14, BLUE, lambda s, t: .018*math.sin(count*math.pi*s)**2*t)
        m.tube(rows[-1], .009, DARK, 5)
        for i in range(1, count):
            p = point(i/count, 1)
            q = (p[0]+.021*out[0], p[1]+.021*out[1], z+.04)
            m.tube([(p[0], p[1], z+.04), q], .024, STEEL, 10, CAPS)
            m.tube([q, (p[0], p[1], z-.07)], .006, DARK, 6)
    corners = [(x, -.045), (u, -.045), (u, depth+.045), (x, depth+.045)]
    for a, b, normal in zip(corners, corners[1:]+corners[:1], ((0,-1), (1,0), (0,1), (-1,0))):
        side(a, b, normal)
    sheet(m, lambda s, t: (x+(u-x)*s, -.045+(depth+.09)*t,
                            v+.055*math.sin(math.pi*t)*math.sin(math.pi*s)*(1+.3*math.sin(36*s+5*t))),
          40, 20, BLUE, lambda s, t: 0.)


def fabric(m, kind, x, u, z, v):
    if kind == "awning":
        op = Op("shop", u-x, 1., CLOSE, {"shade": "folding", "extension": 1.}, room=(0., 0.))
        awnings.awning(op, ("cloth", "striped green"), d=min(1.45, u-x))
        m.add(op.shared, (x, 0, v-1.132))
        for p in m.V:
            if p[1] < -.25 and p[2] < v-.4:
                m.free[p] = .013*max(0., v-p[2]-.4)
        return
    for i in (x, u):
        m.tube([(i, 0, v), (i, -.14, v)], .017, STEEL, 10, CAPS)
    m.tube([(x, -.14, v), (u, -.14, v)], .019, DARK, 10, CAPS)

    def cloth(s, t):
        dip = math.sin(math.pi*s)
        return (x+(u-x)*s, -.14-t*(.04*math.sin(32*s+3*t)+.07*dip),
                v+(z-v)*t-.051*dip+.022*t*math.sin(17*s))

    sheet(m, cloth, 48, 16, RED, lambda s, t: .092*t)


def site(m, wall, kind, x, u, v):
    """Tube and fitting scaffold. Doorways keep a passage under the first deck."""
    width = u-x
    if width < .95 or v < 1.8:
        raise ValueError("This needs a wider or taller section of wall")
    doors = [(a-.12, b+.12, t) for a, b, s, t in wall.holes if s < .25 and b-a > .32 and x < b and u > a]
    if kind == "hoarding":
        for i in range(math.ceil(width/.15)):
            a = x+i*.15
            b = min(a+.146, u)
            if any(a < r and b > l for l, r, _ in doors):
                continue
            m.box(a, b, -.44, -.406, .035, min(v, 2.44), ("beam", "timber blue"))
            for h in (.28, 1.58):
                m.box(a, b, -.406, -.32, h, h+.085, WOOD)
                m.tube([((a+b)/2, -.447, h+.04), ((a+b)/2, -.43, h+.04)], .008, STEEL, 6, CAPS)
            if i % 6 == 0:
                m.box(a, a+.075, -.32, -.245, 0, min(v, 2.44), WOOD)
        return
    first = max([2.] + [h+.18 for _, _, h in doors])
    if first > 2.7 or first > v+.2:
        raise ValueError("Leave a clear first lift above the door")
    levels = [first+2*i for i in range(1+max(0, int((v-first+.1)/2)))]
    top = levels[-1]+1.08
    # Split the runs on both sides of each door before dividing into bays.
    marks = {x, u}
    for l, r, _ in doors:
        if l < x or r > u or r-l > 2.1:
            raise ValueError("Start and end on solid ground outside the doorway")
        marks.update((l, r))
    posts = [x]
    for b in sorted(marks)[1:]:
        a = posts[-1]
        n = math.ceil((b-a)/2.1)
        if b-a < .25:
            raise ValueError("Move the end post away from the door")
        posts += [a+(b-a)*i/n for i in range(1, n+1)]
    bays = list(zip(posts, posts[1:]))
    access = next(((a, b) for a, b in bays if b-a >= .91 and
                   not any(a < r and b > l for l, r, _ in doors)), None)
    if not access:
        raise ValueError("Leave a bay beside the door for the ladder")
    near, far = -.29, -1.22
    r = .02415
    for p in posts:
        for y in (near, far):
            m.box(p-.082, p+.082, y-.082, y+.082, 0, .024, DARK)
            m.tube([(p, y, .024), (p, y, top)], r, STEEL, 10, CAPS)
        for h in levels:
            m.tube([(p, near+.065, h-.075), (p, far-.065, h-.075)], r, STEEL)
            for y in (near, far):
                m.lathe([(.038, h-.114), (.038, h-.036)], DARK, (p, y), 10)
            for dz in (.38, -.2, .8):
                if wall.clear((p, h+dz), (p, h+dz), .038):
                    m.tube([(p, near, h+dz), (p, 0, h+dz)], r, STEEL)
                    m.box(p-.04, p+.04, -.019, 0, h+dz-.04, h+dz+.04, DARK)
                    break
    last = 0.
    for h in levels:
        for rail in (.5, 1.):
            m.tube([(x, far, h+rail), (u, far, h+rail)], r, STEEL, 10, CAPS)
            for p in (x, u):
                m.tube([(p, near, h+rail), (p, far, h+rail)], r, STEEL)
        for y in (near, far):
            m.tube([(x, y, h-.122), (u, y, h-.122)], r, STEEL)
        for a, b in bays:
            for j in range(4):
                y = far+.018+.226*j
                end = b-.74 if (a,b) == access and j in (1,2) else b
                m.box(a+.005, end-.005, y, y+.225, h-.05, h, WOOD)
            m.box(a, b, far+.026, far+.058, h, h+.155, ("beam", "timber red"))
            if (a,b) == access:
                n = math.ceil((h-last)/.28)
                for y in (-.57, -.94):
                    m.tube([(b-.78, y, last+.006), (b-.14, y, h+.75)], .019, STEEL, 8, CAPS)
                for j in range(1, n+1):
                    z = last+(h-last)*j/n
                    p = b-.78+.64*(z-last)/(h+.75-last)
                    m.tube([(p, -.57, z), (p, -.94, z)], .014, STEEL)
                m.tube([(a, far-.04, last+.09), (b, far-.04, h)], r, STEEL)
            if kind == "net" and (last or not any(a < r and b > l for l, r, _ in doors)):
                # Woven bands with an open square mesh between, clear of the toe board.
                end = top if h == levels[-1] else h
                count = math.ceil((b-a)/.043)
                rows = math.ceil((end-last)/.043)
                cloth = ("cloth", "green")
                for i in range(count+1):
                    p = a+(b-a)*i/count
                    m.slab([(p, last), (p+.009, last), (p+.009, end), (p, end)], -1.321, -1.32, cloth, sides=False)
                for i in range(rows):
                    z = last+(end-last)*i/rows
                    m.slab([(a, z), (b, z), (b, z+.009), (a, z+.009)], -1.322, -1.32, cloth, sides=False)
                m.box(a, b, -1.327, -1.319, end-.064, end, cloth)
        last = h


def stain(m, kind, x, z, bottom, rng):
    if kind == "rust":
        m.tube([(x, 0, z), (x, -.014, z)], .044, DARK, 16, CAPS)
        m.tube([(x, 0, z), (x, -.037, z)], .029, STEEL, 6, CAPS)
    # Nested streaks with broken sides. Strongest at the source, feather out into the wall.
    for i in range(13):
        offset = rng.uniform(-.046, .046)
        w = rng.uniform(.006, .027)
        h = (z-bottom)*rng.uniform(.24, 1)
        y = -.002-i*.00015
        prev = None
        for j in range(19):
            t = j/18
            u = x+offset+.003*math.sin(11*t+i)+rng.uniform(-.003, .003)
            r = w*(1-t*.98)*rng.uniform(.65, 1.15)
            pair = [(u+s*r, y, z-t*h) for s in (-1, 1)]
            if prev:
                m.face(pair+prev[::-1], ("run", "oxide" if kind == "rust" else "damp"),
                       [(0, t), (1, t), (1, t-1/18), (0, t-1/18)])
            prev = pair


def sign(m, kind, x, u, z, v):
    w, h = u-x, v-z
    if kind == "plate":
        m.box(x, u, -.018, 0, z, v, DARK)
        m.box(x+w*.07, u-w*.07, -.026, -.018, z+h*.18, v-h*.2, ("dark", ""))
        m.box(x+w*.09, u-w*.09, -.036, -.024, z+h*.33, v-h*.17, ("frame", "steel #c59950"))
        m.tube([(x, -.035, v-h*.18), (u, -.035, v-h*.18)], .008, STEEL, 10, CAPS)
    else:
        m.box(x, u, -.005, 0, z, v, ("frame", "plastic white"))
        def block(l, r, a, b, look):
            m.box(x+l*w, x+r*w, -.006, -.005, z+a*h, z+b*h, look)
        if kind == "poster":
            block(.05, .95, .25, .96, ("frame", "plastic #164650"))
            m.tube([(x+.5*w, -.006, z+.65*h), (x+.5*w, -.007, z+.65*h)],
                   min(w*.29, h*.23), ("frame", "plastic #e27938"), 48, CAPS)
            for i in range(4):
                t = z+h*(.28+i*.046)
                m.slab([(x+.05*w, t), (u-.05*w, t), (u-.05*w, t+.021*h), (x+.05*w, t+.02*h)],
                       -.008, -.007, WHITE, sides=False)
        else:
            block(.06, .94, .81, .94, RED)
            for j in range(12):
                block(.08, .68 if j%4 == 0 else .92, .29+j*.039, .298+j*.039, DARK)
        block(.08, .58, .14, .18, DARK)
        block(.08, .84, .08, .1, DARK)
    for s in (.035, .965):
        for t in (.055, .945):
            m.tube([(x+s*w, -.021, z+t*h), (x+s*w, 0, z+t*h)], .005, STEEL, 8, CAPS)


def fit(m, wall, kind, a, b, depth, across, rng):
    x, u = sorted((a[0], b[0]))
    z, v = sorted((a[1], b[1]))
    if kind in ("scaffold", "net", "hoarding"):
        site(m, wall, kind, x, u, v)
    elif kind in ("span", "washing"):
        if not across and not wall.clear((x, z-(1. if kind == "washing" else .085*(u-x))), (u, v), .05):
            raise ValueError("Hang the line above the openings")
        line(m, a, b, across, kind == "washing", rng)
    elif kind in ("rust", "sill", "leak"):
        if not wall.clear((a[0], z), (a[0], v), .085):
            raise ValueError("Start just below the fixing on a clear strip of wall")
        stain(m, kind, a[0], v, z, rng)
    elif kind == "tarp":
        if u-x < .16 or v-z < .15 or z < .08:
            raise ValueError("Pick opposite corners above ground on the side of the load")
        cover(m, x-.045, u+.045, z, v+.045, depth)
    elif kind == "awning":
        if v < 3.2 or u-x < 1.1 or not wall.clear((x, v-.22), (u, v+.09)):
            raise ValueError("Leave a metre for the arms and 2.2 m above the pavement")
        fabric(m, kind, x, u, z, v)
    elif u-x < .1 or v-z < .06 or not wall.clear(a, b, .015):
        raise ValueError("Pick opposite corners of a clear rectangle on the wall")
    elif kind == "banner":
        if z < 2.3:
            raise ValueError("Hang the banner above head height")
        fabric(m, kind, x, u, z, v)
    elif kind in ("poster", "notice", "plate"):
        sign(m, kind, x, u, z, v)
    else:
        raise ValueError("Choose a wall detail")
