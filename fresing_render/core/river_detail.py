"""Small-scale river relief, local metres. The section grid is shared with river_shape."""
import numpy as np

from . import falls

def channel(tags, grade, width, drops):
    if tags.get("braided") == "yes" or tags.get("waterway") == "braided":
        return "braided"
    if tags.get("gorge") == "yes" or any(d.height > width for d in drops):
        return "gorge"
    if grade > .036 and width < 9:
        return "step pool"
    return "mountain" if grade > .015 else "lowland"


def wakes(r, pos, z, foam, avoid, fwd):
    """Sample only a stone's neighbourhood. A bow wave, lee hollow and
    diverging standing waves, masked out at falls and fixed end sections.
    """
    for item in r.pieces:
        if item["kind"] not in ("slab", "boulder"):
            continue
        i = item["row"]
        radius = item["radius"]
        px, py, pz = item["at"]
        top = pz + radius*(.33 if item["kind"] == "slab" else .62)
        if top < r.levels[i]-.16 or pz > r.levels[i]+.14 or avoid[i]:
            continue
        speed = r.speeds[i]
        run = r.s[i] + (np.array([px, py])-r.xy[i]) @ fwd[i]
        a, b = np.searchsorted(r.s, run+np.array([-2.3, 5.2])*radius)
        sl = slice(max(a, 1), min(b, len(z)-1))
        if sl.start >= sl.stop:
            continue
        dx, dy = fwd[i]
        x, y = ((pos[sl]-(px, py))/radius).transpose(2, 0, 1)
        u, v = x*dx+y*dy, abs(y*dx-x*dy)
        bow = np.exp(-3.2*((u+.64)**2+v*v*.56))
        lee = np.exp(-((u-.92)**2+v*v*2))
        fold = np.exp(-9*(v-.5-.32*u)**2-.48*(u-1.25)**2)
        force = np.clip((top-r.levels[i]+.16)/.23, 0, 1)*(~avoid[sl, None])
        z[sl] += force*min(.17*radius, .044*speed**2)*(.95*bow+.85*fold-.63*lee)
        foam[sl] = np.maximum(foam[sl], force*min(1., max(0., speed-.78))*(fold+.45*lee))


def walls(r, d, fwd, normal, wind, seed, edits, reserved, dry):
    """Stack broken, bedded rock into the two abutments and the back of
    the plunge. The top course projects over a darker, recessed foot.
    """
    i, j = np.searchsorted(r.s, [d.along, d.toe])
    height = r.levels[i]-r.levels[j]
    if height <= .1:
        return
    width = r.widths[i]
    size = min(width*.31, max(.3, height*.2), 4.)
    rng = np.random.default_rng(seed)
    theta = np.arctan2(fwd[i, 1], fwd[i, 0])
    if d.style == "fork":
        key = d.id + "/divider"
        edit = edits.get(key, {})
        scale = edit.get("scale", 1.)
        radius = min(width*.122, height*.35)*scale
        foot = r.xy[i]+fwd[i]*min(.56*radius, (d.toe-d.along)*.41)
        foot += normal[i]*width*.082
        at = np.r_[foot, r.levels[j]-.25] + edit.get("offset", (0, 0, 0))
        if (not edit.get("deleted") and np.isfinite([*at, radius]).all()
                and radius > 0 and not (reserved and reserved(*at[:2], radius))):
            r.pieces.append(dict(id=key, kind="strata", at=tuple(at), radius=radius,
                                 height=(height+.25)*scale+.44*radius, angle=theta, variant=52,
                                 wet=0. if dry else .86, source="user" if edit else "guess"))
    for side in (-1, 1):
        blown = np.clip(side*(wind @ normal[i])/5., -1, 1)
        for k in range(6+3*int(min(5., height/(size*4)))):
            key = f"{d.id}/abutment/{side}/{k}"
            edit = edits.get(key, {})
            span = size*rng.uniform(.68, 1.35)
            u = (k % 3)*.95-.64
            v = .5*width + size*(.43+1.25*(k//3)+rng.uniform(-.17, .18))
            # Leave the fall open. A tall front course can otherwise
            # obscure both jets from the opposite bank.
            if k < 6:
                v = max(v, .5*width + .86*span)
            if k >= 6:
                u += 1.6*np.sin(.85*k)
                span *= 1.5
            xy = r.xy[i]+fwd[i]*size*u+normal[i]*side*v
            high = height*(.96+.16*rng.random()-.26*(k % 3))
            radius = span*edit.get("scale", 1.)
            at = np.r_[xy, r.levels[j]-.25] + edit.get("offset", (0, 0, 0))
            angle = theta+rng.uniform(-.51, .51)
            if (edit.get("deleted") or not np.isfinite([*at, radius]).all()
                    or radius <= 0 or (reserved and reserved(*at[:2], radius))):
                continue
            r.pieces.append(dict(id=key, kind="strata", at=tuple(at), radius=radius,
                                 height=(high+.25)*radius/span, angle=angle, variant=k+(side+1)*11,
                                 wet=0. if dry else np.clip(.71+.35*blown-.14*(k//3), .21, 1.),
                                 source="user" if edit else "guess"))


def strata(item, detail):
    """Offset courses with chipped arrises and horizontal fissures."""
    rng = np.random.default_rng(42+item["variant"])
    height = item["height"]/item["radius"]
    count = int(np.clip(height*1.35, 4, 22))
    cuts = np.r_[0., rng.uniform(.45, 1.5, count).cumsum()]
    cuts /= cuts[-1]
    n = 32 if detail == "near" else 16
    angle = np.arange(n)*2*np.pi/n
    ring = np.stack([np.cos(angle), np.sin(angle)], axis=1)
    ring /= (abs(ring)**3).sum(axis=1, keepdims=True)**(1/3)
    rings = []
    for a, b in zip(cuts, cuts[1:]):
        centre = rng.uniform(-.17, .17, 2)
        centre[0] += .35*b**4-.28
        broken = ring*rng.uniform(.63, 1.12, (n, 1))
        tilt = .4*np.sin(2*angle+item["variant"])+.22*np.cos(5*angle)
        for t, f in ((0., .83), (.11, .97), (.84, 1.), (.99, .87)):
            xy = centre+broken*f+rng.normal(0., .023, (n, 2))
            z = (a+(b-a)*t)*height+.165*xy[:, 0]-.103*xy[:, 1]+.28*tilt
            rings.append(np.column_stack([xy, z]))
    rings.append(rings[-1]*[.32, .32, 1])
    v = np.vstack(rings)
    x, y, z = v.T
    noise = falls.fbm(x*2., y*2., z*3., seed=item["variant"])
    v[:, :2] *= (1+.28*noise[:, None])
    v[:, 2] += .11*noise
    q = np.arange(len(rings)*n).reshape(-1, n)
    q1 = np.roll(q, -1, axis=1)
    faces = np.stack([q[:-1], q1[:-1], q1[1:], q[1:]], -1).reshape(-1, 4)
    top = q[-1]
    cap = np.column_stack([np.full(n//2-1, top[0]), top[1:-1:2], top[2::2], top[3::2]])
    return v, np.vstack([faces, cap])


def sedge(variant, detail):
    """Blades curled outwards and down over an undercut peat bank."""
    rng = np.random.default_rng(variant)
    n = 92 if detail == "near" else 20
    t = np.linspace(0, 1, 6 if detail == "near" else 4)[:, None]
    lean = rng.uniform(-1.3, 1.3, n)
    arc = rng.uniform(.32, 1.35, n)
    x = rng.uniform(-1.22, 1.22, n)+np.sin(lean)*t*.62
    y = rng.uniform(-.56, .28, n)+np.cos(lean)*t*arc
    z = t*rng.uniform(.84, 1.6, n)-t*t*arc*1.55
    v = np.stack([x, y, z], axis=2)
    edge = (.026*(1-t)+.001)[:, :, None]*np.stack([np.cos(lean), -np.sin(lean), lean*.2], axis=1)
    q = np.arange(t.size*n).reshape(t.size, n)*2
    return (np.stack([v-edge, v+edge], axis=2).reshape(-1, 3),
            np.stack([q[:-1], q[:-1]+1, q[1:]+1, q[1:]], -1).reshape(-1, 4))


def splash_zone(reaches, sites, wind):
    """Does the swept mist from any impact reach each tree foot?"""
    soaked = np.zeros(len(sites), bool)
    for r in reaches:
        for d in r.drops:
            if "mist" not in r.points.get(d.id, {}):
                continue
            j = np.searchsorted(r.s, d.toe)
            p = np.asarray(sites)[:, :2]-r.xy[j]
            drift = np.asarray(wind)*1.25
            along = np.clip(p @ drift/max(.001, drift @ drift), 0, 1)
            dist = np.linalg.norm(p-along[:, None]*drift, axis=1)
            soaked |= dist < r.widths[j]*.55+min(9., 1.8*np.sqrt(d.height))
    return soaked
