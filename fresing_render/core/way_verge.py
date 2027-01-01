"""Cross sections through worn ground. The tread, shoulder and bank share vertices."""
from bisect import bisect_right
from math import ceil, cos, hypot, pi, sin

import numpy as np

from .way_steps import Path, stations


class Rounded(Path):
    """Round a survey corner on its original stations, preserving event distances."""
    def at(self, s, t=0., z=0., level=None):
        j = bisect_right(self.s, s)
        if 0 < j < len(self.s):
            i = j if self.s[j]-s < s-self.s[j-1] else j-1
            if 0 < i < len(self.s)-1:
                u = self.s[i]
                r = min(2., .48*(u-self.s[i-1]), .48*(self.s[i+1]-u))
                if abs(s-u) < r:
                    a, b = super().at(u-r), super().at(u+r)
                    c = self.line[i]
                    f = .5+.5*(s-u)/r
                    dx, dy = ((1-f)*(v-w)+f*(q-v) for w,v,q in zip(a[:2], c, b))
                    d = hypot(dx, dy)
                    if d > .5*r:
                        x, y, h = ((1-f)**2*w+2*f*(1-f)*v+f*f*q for w,v,q in zip(a,c,b))
                        return x-t*dy/d, y+t*dx/d, z+(h if level is None else level)
        return super().at(s,t,z,level)


def _tuft(m, s, t, z, rng):
    x, y, h = m.path.at(s, t, z-.012)
    for i in range(6):
        a, length = rng.random()*2*pi, rng.uniform(.048, .17)
        u, v = cos(a), sin(a)
        w, k = rng.uniform(.003, .009), length*rng.uniform(.25, .85)
        base = rng.uniform(0., .045)
        def tip(r, side, height):
            return x+u*(base+r)-side*v, y+v*(base+r)+side*u, h+height
        ids = m.ring((tip(0,-w,0), tip(0,w,0), tip(.36*k,.58*w,.68*length),
                      tip(.36*k,-.58*w,.68*length), tip(k,0,length)))
        mat = rng.choice(("blade", "straw", "moss", "blade"))
        m.face(ids[:4], mat)
        m.face(ids[2:], mat)


def earth(m, p, rng, ground, worn):
    """Return a local height sampler for stones and event fittings."""
    path, w = m.path, p["width"]/2
    near = m.detail == "near"
    twin = p["kind"] == "farm"
    events = p["events"]
    ss = set(path.s)
    if near:
        ss.update(stations(path.length, .14))
    else:
        # The map fitter already subdivides to two metres. Only refine
        # intervals still too long, avoiding two nearly coincident rows.
        for a,b in zip(path.s,path.s[1:]):
            if b-a > 2.01:
                ss.update(a+u for u in stations(b-a,2.)[1:-1])
    for e in events:
        ss.update((e["a"], e["at"], e["b"]))
        if e["kind"] == "puddle":
            left,right = max(e["a"],e["at"]-.8), min(e["b"],e["at"]+.8)
            ss.update(left+u for u in stations(right-left, .055))
    ss = sorted(ss)
    phase = rng.random()*2*pi
    # Shortcuts wear a fan on the inside of a pronounced footpath bend.
    # Work in original station distances so a mapped crossing stays put.
    shortcuts = np.zeros(len(ss))
    if worn and not twin:
        for j in range(1,len(path.s)-1):
            a,b,c = path.line[j-1:j+2]
            length = (path.s[j]-path.s[j-1])*(path.s[j+1]-path.s[j])
            sine = ((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]))/length
            if abs(sine) > .18:
                s = path.s[j]
                start = bisect_right(ss,s-1.6)
                stop = bisect_right(ss,s+1.6)
                for k in range(start,stop):
                    fan = sine*(1+cos(pi*(ss[k]-s)/1.6))*.5
                    if abs(fan) > abs(shortcuts[k]):
                        shortcuts[k] = fan
    # With a fitted map sample both banks in one batch, never once per stone.
    apron = min(.92, .42+w*.44)
    toes = np.asarray([[path.at(s, sign*(w+apron)) for sign in (-1,1)] for s in ss])
    if ground is not None:
        toes[:,:,2] = ground(toes[:,:,0], toes[:,:,1])
        if not np.isfinite(toes[:,:,2]).all():
            raise ValueError("Missing height at the path bank")
    else:
        toes[:,:,2] -= .04
    fade_at = [path.s[i] for i in p.get("flat", ())]
    pools = [e for e in events if e["kind"] == "puddle"]
    rows = []
    margins = []
    damp = []
    def height(s, t):
        j = min(len(ss)-2, max(0, bisect_right(ss, s)-1))
        f = (s-ss[j])/(ss[j+1]-ss[j])
        def h(i):
            ts, zs = rows[i]
            k = min(len(ts)-2, max(0, bisect_right(ts, t)-1))
            return zs[k]+(zs[k+1]-zs[k])*(t-ts[k])/(ts[k+1]-ts[k])
        return (1-f)*h(j)+f*h(j+1)

    last = None
    for i,s in enumerate(ss):
        fade = min(1., s, path.length-s, *(abs(s-a) for a in fade_at))
        wet = 0.
        for e in events:
            if e["kind"] in ("door","drive","square","stop","crossing"):
                fade = min(fade, max(0., e["a"]-s, s-e["b"]))
            if e["kind"] in ("wet","puddle"):
                wet = max(wet, max(0., 1-abs(s-e["at"])/max(.01, e["b"]-e["a"])))
        fall = p["cross_fall"]*min([1.]+[abs(s-a) for a in fade_at])
        for end,v in p.get("end_slopes", {}).items():
            fall += v*max(0., 1-abs(s-path.s[end]))
        if i in (0,len(ss)-1):
            p.setdefault("ends_fall", []).append(fall)
        ts, zs, mask = [0.], [0.], [0.]
        centre = path.at(s)[2]
        for side,sign in enumerate((-1,1)):
            wave = sin(1.37*s+phase+side*2)+.32*sin(s*3.1+sign*phase)
            # Width moves continuously, also at the wet/dry boundary.
            edge = w+fade*min(.13,w*.19)*(.56*wave+.66*wet) if worn else w
            edge += fade*min(.17,w*.24)*max(0.,sign*shortcuts[i])
            track = .54+.068*sin(s*.81+phase+side)+.035*sin(s*2.7)
            profile = ([track-.22,track,track+.19, .9,1.] if twin else [.32,.66,.9,1.]) if worn else [1.]
            for q in profile+[1.32, 2.]:
                u = q*edge if q <= 1 else edge+(q-1)*(w+apron-edge)
                t = sign*u
                h = t*fall
                if worn:
                    # The given height is the walked line. Build up the banks
                    # around it, keeping a crown between wheel paths.
                    if twin:
                        h += fade*(.049*min(1.,abs(q-track)/.19)-.009)
                    else:
                        h += fade*(.051+.012*wave)*min(q,1.)**2
                    h += fade*.005*sin(s*4+q*7+phase)*min(1.,q)
                if q > 1:
                    mix = (q-1)**2*(5-2*q)
                    h += (.054+.022*wave)*fade*(2-q)
                    h += mix*(toes[i,side,2]-centre-.018-h)
                k = 0 if sign < 0 else len(ts)
                ts.insert(k,t)
                zs.insert(k,h)
                mask.insert(k,min(1.,max(0.,(q-.68)*1.75)))
        if twin:
            zs[len(ts)//2] = .045*fade
        for e in events:
            if e["kind"] == "root":
                zs = [h+.025*max(0.,1-abs(s-e["at"])/.32) for h in zs]
            if e["kind"] == "ford":
                zs = [h-.055*max(0.,min(1.,(s-e["a"])*3,(e["b"]-s)*3)) for h in zs]
        for e in pools:
            u = (s-e["at"])/min(.72, (e["b"]-e["a"])*.46)
            for k,t in enumerate(ts):
                r = u*u+((t/w+.14+.052*sin(6*u))/(.64+.09*cos(8*u)))**2
                if r < 1:
                    zs[k] -= .032*(1-r)**2
        rows.append((ts,zs))
        gap = i and any(e["kind"] in ("stones","plank") and e["a"] <= ss[i-1] and s <= e["b"] for e in events)
        ids = m.ring(path.at(s,t,h) for t,h in zip(ts,zs))
        mid = len(ts)//2
        if worn and not twin and p["surface"] == "grass":
            for j in range(mid-2,mid+3):
                mask[j] = .42+.21*abs(j-mid)+.18*sin(s*2.7+j)+.08*cos(4*s)
        if twin:
            for j in range(mid-1,mid+2):
                mask[j] = .66+.21*sin(s*2.7+j)+.10*cos(s*5.7-j)
        margins.extend(mask)
        if wet:
            for t,h in zip(ts,zs):
                # Dampness spreads from hollows and fades towards the high side.
                damp.append(min(1.,wet*max(0.,.9-9*h+.17*sin(s*4+t*8)-.25*abs(t/w))))
        else:
            damp.extend([0.]*len(ts))
        if last and not gap:
            for j in range(len(ts)-1):
                band = int(abs(j+.5-mid))
                if not worn and band == 0:
                    continue
                mat = p["surface"] if worn else "earth"
                if worn and not twin and p["surface"] == "grass" and band < 2:
                    mat = "earth"
                if band == mid-1:
                    mat = "grass"
                elif twin:
                    if band == 0:
                        mat = "grass"
                    elif band < 3 and mat == "forest":
                        mat = "earth"
                if wet > .78 and band == 0 and mat != "grass" and p["surface"] != "clay":
                    mat = "mud"
                m.face((last[j],ids[j],ids[j+1],last[j+1]),mat)
        last = ids
    p["_margin"] = margins
    if any(damp):
        p["_wet"] = damp
    if near:
        for i in range(ceil(path.length*21)):
            s = rng.uniform(0,path.length)
            if any(e["a"] <= s <= e["b"] and e["kind"] in ("plank","stones","ford") for e in events):
                continue
            t = rng.choice((-1,1))*rng.uniform(.86*w if worn else w+.04, w+apron*.78)
            if twin and (i%3 == 0 or i%5 == 0):
                t = rng.uniform(-.32,.32)*w
            if sin(2.2*s+phase+t)+rng.random() > -.25:
                _tuft(m,s,t,height(s,t),rng)
    return height


def puddle(m, e, z, w):
    """A horizontal sheet whose perimeter runs into the rising sides of the hollow."""
    s = e["at"]
    level = m.path.at(s, 0, z(s,0))[2]+.016
    radius = min(.72, (e["b"]-e["a"])*.46,s,m.path.length-s)
    if radius < .001:
        return
    outline = []
    for i in range(32):
        a = 2*pi*i/32
        r = .92+.05*sin(5*a)+.026*cos(11*a)
        x, y = s+radius*r*cos(a), w*(.57*r*sin(a)-.11)
        outline.append(m.path.at(x,y,level=level))
    m.face(m.ring(outline), "water")
