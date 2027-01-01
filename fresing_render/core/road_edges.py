"""1035b · Road ribbons and mountain furniture. Coordinates in local metres.

A piece is a batch of quads, ready to combine by finish after applying edits.
Profiles are swept along actual section normals, never laid on a flat XY plane.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np



UP = np.array([0., 0., 1.])


@dataclass
class Piece:
    name: str
    kind: str
    vertices: np.ndarray
    faces: np.ndarray
    material: str
    group: str


def _loft(columns, closed=False):
    """Join successive rows of a swept profile. First index along the way."""
    v = np.stack(columns, 1)
    n, m = v.shape[:2]
    a = np.arange(n*m).reshape(n, m)[:-1]
    b = np.roll(a, -1, 1)
    if not closed:
        a, b = a[:, :-1], b[:, :-1]
    return v.reshape(-1, 3), np.stack((a, a+m, b+m, b), -1).reshape(-1, 4)


def _capped(columns):
    v, f = _loft(columns, True)
    # Four-sided beam, including the two exposed ends.
    return v, np.vstack([f, [3,2,1,0], np.arange(len(v)-4,len(v))])


def _members(a, b, wide, deep, axis=None):
    """Solid members between pairs of points. Axis sets the width direction."""
    a, b = np.broadcast_arrays(np.atleast_2d(a), np.atleast_2d(b))
    length = b-a
    if axis is None:
        axis = np.cross(length, UP)
        axis[np.linalg.norm(axis, axis=1) < 1e-8] = (1, 0, 0)
    d = np.cross(length, axis)
    w = np.cross(d, length)
    d *= np.broadcast_to(deep, len(a))[:, None]/(2*np.linalg.norm(d, axis=1, keepdims=True))
    w *= np.broadcast_to(wide, len(a))[:, None]/(2*np.linalg.norm(w, axis=1, keepdims=True))
    v = np.stack([q+u*w+v*d for q in (a, b) for u, v in ((-1,-1), (1,-1), (1,1), (-1,1))], 1)
    f = np.array([[3,2,1,0], [4,5,6,7], [0,1,5,4], [1,2,6,5], [2,3,7,6], [3,0,4,7]])
    return v.reshape(-1, 3), (8*np.arange(len(a))[:, None, None]+f).reshape(-1, 4)


def _xyz(xy, z):
    return np.column_stack((xy, z))


def _unit3(xy):
    return np.column_stack((xy, np.zeros(len(xy))))


def _at(xy, normal, offset, z):
    return _xyz(xy+normal*np.asarray(offset)[..., None], z)


def _posts(s, pitch):
    return np.unique(np.searchsorted(s, np.arange(s[0], s[-1], pitch)).clip(max=len(s)-2))


def _paving(p, idx, detail):
    xy, n, z = p.xy[idx], p.normal[idx], p.z[idx]
    half = p.width[idx]/2
    loose = p.kind in ("gravel", "farm", "forest")
    def surface(u, lift=0):
        return _at(xy, n, u, z+u*p.bank[idx]-abs(u)*p.crown[idx]+lift)

    if loose and detail != "far":
        # Ruts are in the section itself. Neither grass nor wheel paths float.
        sections = {}
        for sign in (-1, 1):
            side = p.sides[sign]
            margin = .39+.084*np.sin(p.s[idx]*1.18+sign)+.035*np.cos(p.s[idx]*2.7)
            cols = [surface(sign*u, h) for u, h in ((0., 0.), (margin, 0.), (.61, -.015),
                                                     (.8, -.045), (1., -.022), (1.18, 0.))]
            cols.append(surface(sign*side.edge[idx]))
            sections[sign] = cols
            if detail == "near":
                # Clumps rooted between the ruts, interrupted where the
                # track is scraped bare. Leave the diagonal drains clear.
                cuts = (np.abs((p.s[idx]+19)%38-19) > .52)
                for k in range(5):
                    w = .14+.114*np.sin(1.71*p.s[idx]+sign+k*8)
                    a = surface(sign*w,-.003)
                    height = .084+.048*np.cos(p.s[idx]*1.33+k*5)
                    a = a[cuts]+(k-2)*.033*_unit3(p.tangent[idx])[cuts]
                    v = _unit3(n)[cuts]
                    tip = a+height[cuts,None]*UP+.034*v
                    vertices = np.stack((a-.009*v,a+.009*v,tip+.001*v,tip-.001*v),1)
                    yield "tuft"+str(sign)+"-"+str(k), "blade", (
                        vertices.reshape(-1,3), np.arange(len(a)*4).reshape(-1,4))
            for name, material, row in [("middle", "grass", cols[:2]), ("rut", "dirt", cols[1:6]),
                                        ("bed", "grass" if p.kind=="farm" else "gravel", cols[5:])]:
                yield name+str(sign), material, _loft(row[::sign])
        # Lay each diagonal across the actual section, including the two
        # depressions. The 6 mm lip sits on the same ruled surface as the bed.
        rows = sections[-1][:0:-1]+sections[1]
        for station in np.arange(38., p.s[-1], 38.):
            if station-.4 < p.s[idx[0]] or station+.4 > p.s[idx[-1]]:
                continue
            def bar(u):
                positions = np.linspace(station-.3,station+.3,len(rows))+u
                return np.array([[np.interp(at,p.s[idx],x) for x in col.T]
                                 for col,at in zip(rows,positions)])
            a, b = bar(-.08), bar(.08)
            yield "water-bar-"+str(int(station)), "timber", _capped(
                [a-.04*UP, a+.006*UP, b+.006*UP, b-.04*UP])
    else:
        yield "bed", p.surface, _loft([surface(-p.sides[-1].edge[idx]), surface(0.), surface(p.sides[1].edge[idx])])
    if not loose and detail != "far":
        if p.surface == "asphalt":
            s = p.s[idx]
            # Jagged edges of milled and refilled patches follow the actual camber.
            offset = sum((i+1)*ord(c) for i,c in enumerate(p.name+p.region["country"])) % 28
            k = (s+offset+2*np.sin(s*.11)) % 31
            eligible = (k[:-1] > 6) & (k[:-1] < 9.5)
            if eligible.any():
                left = .55+.12*np.sin(s*.7+offset)+.062*np.sin(s*9+offset)
                right = np.minimum(half-.28,left+.82+.29*np.cos(s*1.6))
                v, f = _loft([surface(u,.002) for u in (left,right)])
                yield "patch", "repair", (v, f[eligible])
        for sign in (-1, 1):
            yield "stripe"+str(sign), "white", _loft([surface(sign*(half-.19)+u, .004) for u in (-.06, .06)])
        if p.kind in ("main", "local"):
            v, f = _loft([surface(u, .004) for u in (-.06, .06)])
            colour = p.region["markings"]["centre"]
            yield "centre", colour, (v, f[(p.s[idx[:-1]] % 8) < 4])


def _rail(p, sign, idx, kind, detail):
    side = p.sides[sign]
    out, s = sign*p.normal[idx], p.s[idx]
    along = _unit3(p.tangent[idx])
    def at(offset, height):
        return _at(p.xy[idx], out, side.edge[idx]+offset, side.level[idx]+height)

    if kind == "parapet":
        yield "parapet", "stone", _capped([at(.26, -.04), at(.33, .72), at(.83, .72), at(.9, -.04)])
        yield "cap", "cap", _capped([at(x, h) for x, h in ((.28,.70), (.28,.81), (.88,.81), (.88,.70))])
        if detail != "far":
            j = _posts(s, 1.1)
            yield "seams", "shadow", _members(at(.28,.811)[j], at(.88,.811)[j], .015,.008)
        if detail == "near":
            for k in range(3):
                distances = np.arange(s[0]+.34*(k%2), s[-1], .68)
                if len(distances) < 2:
                    continue
                q = at(.278+.023*k, .12+.235*k)
                blocks = np.column_stack([np.interp(distances,s,v) for v in q.T])
                yield "facing"+str(k), "ashlar0", _members(
                    blocks[:-1], .975*blocks[1:]+.025*blocks[:-1], .222, .086, UP)
        return
    if kind == "blocks":
        j = _posts(s, 2.8)
        if detail == "far":
            yield "blocks", "stone", _members(at(.53, -.06)[j], at(.53, .68)[j], .63, .45, along[j])
            return
        # Rough granite markers taper on four sides, with the cap arris knocked off.
        h = .68+.037*np.sin(s[j]*2.3)
        u, v = along[j], _unit3(out[j])
        rings = [np.stack([at(.53,z)[j]+x*u+y*v for x,y in (
            (-w+d,-r),(w-d,-r),(w,-r+d),(w,r-d),(w-d,r),(-w+d,r),(-w,r-d),(-w,-r+d))],1)
                 for z,w,r,d in ((-.09,.34,.23,.031),(np.interp(s,s[j],h)-.045,.29,.19,.04),
                                  (np.interp(s,s[j],h),.25,.15,.046))]
        points = np.stack(rings,1).reshape(-1,3)
        side = [[a+k,a+(k+1)%8,a+(k+1)%8+8,a+k+8] for a in (0,8) for k in range(8)]
        caps = [[16,17,18,19],[16,19,20,23],[20,21,22,23],[3,2,1,0],[7,4,3,0],[7,6,5,4]]
        faces = (np.arange(len(j))[:,None,None]*24+np.array(side+caps)).reshape(-1,4)
        yield "blocks", "granite", (points,faces)
        return
    rail = kind in ("steel", "wood")
    if rail:
        if detail == "far":
            yield "rail", "steel", _loft([at(.44,.45), at(.44,.8)])
            return
        profile = [(.54,.44), (.43,.48), (.43,.53), (.49,.61), (.43,.69), (.43,.74), (.54,.79)]
        if kind == "wood":
            yield "facing", "timber", _loft([at(.4+.105*np.cos(t), .61+.105*np.sin(t))
                                              for t in np.arange(10)*np.pi/5], True)
            profile = [(.59,.48), (.505,.51), (.505,.71), (.59,.74)]
        if detail == "near":
            profile += [(x+.004, h) for x, h in reversed(profile)]
        yield "beam", "steel", _loft([at(*q) for q in profile], detail == "near")
    if detail == "far":
        return
    j = _posts(s, 3. if rail else 25.)
    height = .79 if rail else 1.05
    yield "posts", "steel" if rail else "white", _members(at(.62,-.06)[j], at(.62,height)[j], .12,.16,along[j])
    if not rail:
        yield "band", "rubber", _members(at(.62,.75)[j], at(.62,.95)[j], .124,.164,along[j])
    if rail and detail == "near":
        yield "fasteners", "zinc", _members(at(.34 if kind == "wood" else .45,.61)[j],
                                              at(.62,.61)[j], .046, .046)
    j = j[::3 if rail else 1]
    yield "reflectors", "amber", _members(at(.47 if rail else .62,height-.22)[j],
                                          at(.47 if rail else .62,height-.11)[j], .14,.055,along[j])
    if p.snow:
        for k, (bottom, top) in enumerate(((0.,1.7), (1.7,2.1), (2.1,2.5))):
            yield "wand"+str(k), "white" if k == 1 else "red", _members(at(.27,bottom)[j], at(.27,top)[j], .054,.054)


def _retaining(p, sign, idx, kind, detail):
    side = p.sides[sign]
    out = sign*p.normal[idx]
    front = _at(p.xy[idx], out, side.verge[idx], side.level[idx])
    back = side.toe[idx]
    if kind == "grass":
        rows = [front, back]
        if detail != "far":
            rows = []
            for t in (0., .22, .52, .81, 1.):
                q = front+t*(back-front)
                f = t*t*(3-2*t)
                q[:,2] = front[:,2]+f*(back[:,2]-front[:,2])+t*(1-t)*.22*np.sin(p.s[idx]*1.3+4*t)
                rows.append(q)
        yield "bank", "grass", _loft(rows[::sign])
        return
    # Slope the face back into the retained material. At a cut the cap is
    # uphill, at a fill it carries the shoulder. Both share the same toe.
    dz = back[:, 2]-front[:, 2]
    base = np.where((dz > 0)[:, None], front, back)
    crest = np.where((dz > 0)[:, None], back, front)
    toward = _unit3(out)*np.where(dz[:, None] > 0, 1., -1.)
    lip = crest-toward*.42
    material = {"mortared": "stone", "dry": "stone", "anchored": "concrete"}.get(kind, kind)
    if kind == "rock" and detail != "far":
        # Broken ribs, pinched back into the wire at the foot and crown.
        strata = []
        for t in np.linspace(0,1,10):
            q = base+(lip-base)*t
            relief = np.sin(t*np.pi)*(.072+.063*np.sin(p.s[idx]*2.1+t*9)+.034*np.cos(p.s[idx]*5-t*18))
            strata.append(q+relief[:,None]*toward)
        yield "face", material, _loft([*strata, crest][::sign])
    else:
        yield "face", material, _loft([front, lip, back][::sign])
    if detail == "far":
        return
    s = p.s[idx]
    if kind != "rock":
        yield "coping", "cap", _loft([lip-.04*toward, lip-.04*toward+.11*UP,
                                        crest+.11*UP, crest])
    def face(t):
        return base+(lip-base)*np.asarray(t)[..., None]
    if kind in ("rock", "anchored"):
        j = _posts(s, 2.)
        for k, t in enumerate((.24, .52, .8)):
            q = face(t)[j]
            yield "anchor"+str(k), "zinc", _members(q+.035*toward[j], q-.085*toward[j], .24,.24)
    if kind == "rock":
        j = _posts(s, 3.)
        fence = base-.22*toward
        yield "catch", "steel", _members(fence[j], fence[j]+2*UP, .085, .085)
        for k in range(1, 6):
            yield "cable"+str(k), "steel", _loft([fence+(.4*k+h)*UP for h in (-.012, .012)])
        if detail == "near":
            j = _posts(s, 1.)
            yield "drilling", "shadow", _members(face(.12)[j], face(.96)[j], .047, .047)
    if p.snow and kind in ("rock","anchored") and np.mean(dz) > 1 and len(s) > 5:
        j = _posts(s, 2.4)
        pitch = crest-.18*toward
        yield "snow-posts", "steel", _members(pitch[j]-.14*UP,pitch[j]+1.48*UP,.1,.1)
        for k in range(6):
            row = pitch-.065*toward+(.24+.20*k)*UP
            yield ("slats" if k == 0 else "slats"+str(k)), "timber", _loft([row,row+.114*UP])
    if detail != "near":
        return
    if kind == "gabion":
        # Wire cages tied together at the vertical basket joints. Scatter
        # one visible layer of broken stone inside the wire, in one batch.
        j = _posts(s,2.)
        yield "ties", "zinc", _members(base[j]-.052*toward[j],lip[j]-.052*toward[j],.035,.035)
        steps = min(40,max(1,int(np.median(abs(dz))/.18)))
        u = np.arange(s[0]+.1,s[-1],.21)
        if len(u):
            x = np.tile(u,steps)
            v = np.repeat((np.arange(steps)+.5)/steps,len(u))
            x += .04*np.sin(x*17+v*78)
            def sample(a):
                return np.column_stack([np.interp(x,s,w) for w in a.T])
            normal = sample(toward)
            start = sample(base)
            q = start+v[:,None]*(sample(lip)-start)-.004*normal
            along = sample(_unit3(p.tangent[idx]))
            # A clipped corner on each end prevents a brickwork pattern.
            width = (.091+.015*np.sin(23*x))[:,None]*along
            thick = (.078+.018*np.cos(x*13))[:,None]*UP
            rock = np.stack([q+u*width+h*thick+z*normal
                             for z,scale in ((.068,1.12),(-.035,.76))
                             for u,h in ((-scale,-.64),(.65,-scale),(scale,.7),(-.61,scale))],1)
            faces = np.array([[0,1,2,3],[7,6,5,4],[0,4,5,1],[1,5,6,2],[2,6,7,3],[3,7,4,0]])
            yield "infill", "granite", (rock.reshape(-1,3),(8*np.arange(len(x))[:,None,None]+faces).reshape(-1,4))
    if kind in ("rock", "gabion", "anchored"):
        # Two directions of wire held just off the face by the plates.
        pitch = .13 if kind == "gabion" else .28
        n = min(120,max(2, int(abs(dz).max()/pitch)))
        for k in range(n):
            line = face(k/n)-.04*toward
            yield "wire"+str(k), "steel", _loft([line, line+.012*UP])
        u = np.arange(s[0], s[-1], pitch)
        def row(t):
            return np.column_stack([np.interp(u, s, q) for q in (face(t)-.04*toward).T])
        yield "net", "steel", _members(row(0), row(1), .012, .012)
    elif kind in ("dry", "mortared"):
        # Broken bond. Interpolate the actual battered face at each joint.
        n = max(1, round(float(np.median(abs(dz)))/.32))
        for k in range(n):
            joints = np.arange(s[0]+.30*(k % 2), s[-1], .61)
            joints[1:] += .115*np.sin(joints[1:]*6.1+3*k)
            if len(joints) < 2:
                continue
            reveal = .045+.019*np.sin(joints*5+13*k)
            d = np.column_stack([np.interp(joints, s, x) for x in toward.T])
            # Follow the local bed and stop a course where there is no
            # stone left to support it. Do not stretch it over the crest.
            heights = np.interp(joints,s,abs(dz))
            pitch = max(.22,float(np.median(abs(dz)))/n)
            fraction = np.minimum(.995,(k+.5)*pitch/np.maximum(.01,heights))
            origin = np.column_stack([np.interp(joints,s,x) for x in base.T])
            top = np.column_stack([np.interp(joints,s,x) for x in lip.T])
            q = origin+(top-origin)*fraction[:,None]-d*reveal[:,None]
            h = np.minimum(pitch,np.minimum(heights[:-1],heights[1:])-k*pitch)
            ok = h > .12
            gap = .018 if kind == "dry" else .03
            yield "course"+str(k), ("ashlar0","stone","granite")[k%3], _members(
                q[:-1][ok], (.94*q[1:]+.06*q[:-1])[ok], h[ok]-gap, .13, UP)
    else:
        j = _posts(s, 4.)
        yield "joints", "shadow", _members(base[j], lip[j], .024,.024)


def _gallery(p, idx, detail):
    side = p.sides
    high = 1 if np.mean(side[1].toe[idx, 2]-side[-1].toe[idx, 2]) >= 0 else -1
    n = high*p.normal[idx]
    def at(offset, h):
        return _at(p.xy[idx], n, offset, p.z[idx]+h)
    rear = side[high].edge[idx]+.57
    front = -side[-high].edge[idx]-.59
    yield "back", "concrete", _capped([at(rear+x,h) for x,h in ((0,-.55), (0,5.55), (.55,5.55), (.55,-.55))])
    yield "lintel", "concrete", _capped([at(front+x,h) for x,h in ((-.37,5.), (.37,5.), (.37,5.56), (-.37,5.56))])
    yield "slab", "concrete", _capped([at(front-.8,5.55), at(rear+.68,5.55), at(rear+.68,6.42), at(front-.8,6.14)])
    # Carry soil over the roof from the higher of the bank and the back wall.
    toe = side[high].toe[idx]
    soil = at(rear+.68, np.maximum(6.7, toe[:, 2]-p.z[idx]))
    yield "roof", "grass", _loft([at(front-.68,6.16), soil, toe])
    j = np.unique(np.r_[_posts(p.s[idx], 5.), len(idx)-1])
    if len(j) > 1 and p.s[idx[j[-1]]]-p.s[idx[j[-2]]] < 1:
        j = np.delete(j, -2)
    foot = at(front, -.45)[j]
    yield "sill", "concrete", _capped([at(front+x,h) for x,h in
                                           ((-.32,-.22),(.32,-.22),(.32,.54),(-.32,.54))])
    yield "columns", "concrete", _members(foot, at(front,5.)[j], .57,.58, _unit3(p.tangent[idx[j]]))
    if detail != "far":
        yield "heads", "cap", _members(at(front,4.76)[j], at(front,5.)[j], .95,.74, _unit3(p.tangent[idx[j]]))
        yield "gutter", "zinc", _loft([at(front+x,h) for x,h in ((-.79,6.1), (-.8,5.9), (-1.,5.9), (-1.,6.15))])
        down = j[::3]
        yield "downpipes", "zinc", _members(at(front-.38,-.16)[down], at(front-.38,5.55)[down], .14,.14)
        yield "elbows", "zinc", _members(at(front-.38,5.50)[down], at(front-.88,5.94)[down], .14,.14)
        for k in (1, 3, 5):
            yield "clamp"+str(k), "steel", _members(at(front-.49,k)[down], at(front-.24,k)[down], .2,.049)


def _culvert(p, i):
    # The lower mouth extends through the bank. Include the bore and annular rims.
    high = 1 if p.sides[1].toe[i,2] > p.sides[-1].toe[i,2] else -1
    direction = high*np.r_[p.normal[i], 0.]
    along = np.r_[p.tangent[i], 0.]
    a, b = [p.sides[k].toe[i].copy() for k in (high, -high)]
    a += .35*direction
    b -= .35*direction
    a[2] = min(p.z[i]-1., a[2]-.35)
    b[2] = min(a[2]-.28, b[2]+.35)
    ring = [np.cos(t)*along+np.sin(t)*UP for t in np.arange(16)*np.pi/8]
    yield "pipe", "concrete", _loft([[a+.49*v,b+.49*v,b+.4*v,a+.4*v] for v in ring], True)

    # Thick square head with an open bore and splayed wings at each mouth.
    for name, pos, out in (("head",b,-direction),("inlet",a,direction)):
        def corner(v):
            return pos+.72*v/np.max(np.abs([v@along,v@UP]))
        yield name, "concrete", _loft([[pos+.49*v,corner(v),corner(v)-.24*out,
                                        pos+.49*v-.24*out] for v in ring], True)
        for sign in (-1,1):
            seat = pos+sign*.62*along-.16*UP
            yield name+str(sign), "stone", _members(seat, seat+.83*out+sign*.4*along-.24*UP, .98,.2,UP)


_DIGITS = ("abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd", "afgecd", "abc", "abcdefg", "abfgcd")


def _sign(p, i, side, number):
    n = np.r_[p.normal[i], 0.]
    t = np.r_[p.tangent[i], 0.]
    q = p.sides[side]
    base = np.r_[p.xy[i], q.level[i]]+side*(q.edge[i]+.93)*n
    yield "mast", "steel", _members(base-.08*UP, base+2*UP, .075,.075)
    centre = base+1.79*UP-.067*t
    yield "frame", "rubber", _members(centre-.32*UP, centre+.32*UP, .82,.055,n)
    centre -= .034*t
    yield "enamel", "white", _members(centre-.287*UP, centre+.287*UP, .75,.016,n)
    if number is None:
        yield "lookout", "blue", _members(centre-.2*UP-.02*t, centre+.2*UP-.02*t, .54,.012,n)
        return
    x = [.1,-.1,-.1,-.1,.1,.1,.1]
    y = [.2,.2,0.,-.2,-.2,0.,.2]
    for k, digit in enumerate(str(number)):
        c = centre-.018*t+(.5*(len(str(number))-1)-k)*.31*n
        pts = [c+u*n+v*UP for u,v in zip(x,y)]
        edges = [(pts[j], pts[j+1]) for j in range(6)]+[(pts[5],pts[2])]
        selected = [edges[ord(label)-97] for label in _DIGITS[int(digit)]]
        if digit == "1":
            selected = [(c+.075*n+.125*UP, c+.2*UP), (c+.2*UP,c-.2*UP),
                        (c+.1*n-.2*UP, c-.1*n-.2*UP)]
        a, b = zip(*selected)
        yield "digit"+str(k), "rubber", _members(a,b,.012,.043,t)


def _shoulder(p, sign, idx):
    side = p.sides[sign]
    edge = side.edge[idx]
    z = p.z[idx]+edge*(sign*p.bank[idx]-p.crown[idx])
    def at(x, h):
        return _at(p.xy[idx], sign*p.normal[idx], edge+x, h)
    # Keep one continuous invert through changes of cut, fill and barrier.
    channel = side.level[idx]
    if p.kind in ("farm","forest","gravel"):
        margin = .14+.062*np.sin(p.s[idx]*1.35+sign)
        yield "shoulder", "gravel", _loft([at(0,z), at(margin,channel+.03)][::sign])
        yield "swale", "grass", _loft([at(margin,channel+.03),at(.91,channel-.09),at(1.15,channel)][::sign])
        return
    u = .18+.055*np.sin(p.s[idx]*2.61+sign)
    yield "shoulder", "gravel", _loft([at(0,z),at(u,z-.016), at(.69,channel)][::sign])
    if len(idx) > 3:
        # Drain covers sit across the channel, clear of the wheel path.
        j = idx[(idx % 48 == 6) & (idx < len(p.s)-2)]
        if len(j):
            centres = _at(p.xy[j], sign*p.normal[j],side.edge[j]+.92,side.level[j]-.012)
            bars = (centres[:,None]+_unit3(p.tangent[j])[:,None]*np.linspace(-.27,.27,10)[None,:,None]).reshape(-1,3)
            radius = .225*sign*np.repeat(_unit3(p.normal[j]),10,axis=0)
            yield "grate", "iron", _members(bars-radius,bars+radius,.031,.034,UP)
    yield "drain", "concrete", _loft([at(.69,channel), at(.86,channel-.13),
                                        at(1.,channel-.13), at(1.15,channel)][::sign])


def _sections(p, idx, detail, start):
    yield from _paving(p, idx, detail)
    for sign in (-1, 1):
        side = p.sides[sign]
        for name, mat, mesh in _shoulder(p, sign, idx):
            yield str(sign)+"/"+name, mat, mesh
        for items, build in ((side.systems, _retaining), (side.barriers, _rail)):
            values = items[idx[:-1]].copy()
            if build is _rail:
                for lo, hi in p.galleries:
                    values[(p.s[idx[:-1]] >= lo) & (p.s[idx[:-1]] < hi)] = "none"
            boundaries = np.r_[0, np.flatnonzero(values[1:] != values[:-1])+1, len(values)]
            for a, b in zip(boundaries, boundaries[1:]):
                kind = str(values[a])
                if kind != "none":
                    # Key a clipped run by its full-road start. Moving a
                    # near-detail window must not bring a deleted beam back.
                    first = idx[a]
                    if not a and start < first:
                        prior = items[start:first].copy()
                        if build is _rail:
                            for lo, hi in p.galleries:
                                prior[(p.s[start:first] >= lo) & (p.s[start:first] < hi)] = "none"
                        different = np.flatnonzero(prior != kind)
                        first = start+(different[-1]+1 if len(different) else 0)
                    for name, mat, mesh in build(p, sign, idx[a:b+1], kind, detail):
                        yield f"{sign}/{kind}/{first}/{name}", mat, mesh


def _groups(p, detail, window):
    lo, hi = window or (0, p.s[-1])
    start, stop = np.searchsorted(p.s, [lo, hi]).clip(max=len(p.s)-1)
    prev = 0
    for j, (a, b) in enumerate([*p.turns, (len(p.s)-1, len(p.s)-1)]):
        for left, right, key in [(prev,a,"reach"), (a,b,"turn")]:
            idx = np.arange(max(left,start), min(right,stop,len(p.s)-1)+1)
            if len(idx) < 2:
                continue
            if detail == "far":
                # Never skip a change in retaining system or barrier.
                boundaries = [np.flatnonzero(row[idx[1:]] != row[idx[:-1]])+1
                              for side in p.sides.values() for row in (side.barriers, side.systems)]
                idx = np.unique(np.r_[idx[::3], idx[-1], idx[np.concatenate(boundaries)]])
            group = f"{key}/{j+1}"
            yield group, _sections(p, idx, detail, left)
            if key == "turn" and detail != "far" and left >= start:
                yield group, _sign(p, left, -1 if p.region["driving_side"] == "right" else 1, j+1)
        prev = b
    for j, (a, b) in enumerate(p.galleries):
        if b > lo and a <= hi:
            first, last = np.searchsorted(p.s, [a,b])
            idx = np.arange(first, last+1)
            yield f"gallery/{j+1}", _gallery(p, idx, detail)
    for j, v in enumerate(p.gullies):
        if lo <= v <= hi:
            yield f"culvert/{j+1}", _culvert(p, np.searchsorted(p.s,v))
    for j, (v, use, side) in enumerate(p.bays):
        if lo <= v <= hi and use != "passing" and detail != "far":
            yield f"{use}/{j+1}", _sign(p, np.searchsorted(p.s,v), side, None)


def pieces(plan, detail="normal", edits=None, window=None):
    """Yield named parts. A whole turn (including the road) moves as a unit."""
    if detail not in ("near", "normal", "far"):
        raise ValueError("Choose near, normal or far")
    edits = edits or {}
    root = edits.get(plan.name, {})
    if root.get("delete"):
        return
    for key, parts in _groups(plan, detail, window):
        group = plan.name+"/"+key
        parent = {**root, **edits.get(group, {})}
        if parent.get("delete"):
            continue
        for label, material, (v, f) in parts:
            name = group+"/"+label
            change = {**parent, **edits.get(name, {})}
            if len(f) and not change.get("delete"):
                if "move" in change:
                    v = v+np.asarray(change["move"], float)
                yield Piece(name, label.rsplit("/", 1)[-1], v, f, change.get("material", material), group)
