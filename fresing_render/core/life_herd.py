"""Section drawings in metres, nose towards +X. Poses shared by the four field animals."""
from functools import lru_cache
from math import cos, sin, tau

import numpy as np

from .life_birds import Buf, _grid

# The drawing is cow-sized. Smaller animals have their own proportions before scaling.
SIZE = dict(cow=1., sheep=.58, horse=1.11, dog=.40)
INK, IVORY = (.013, .011, .012), (.75, .72, .62)
BAY, WOOL = (.20, .061, .022), (.61, .545, .395)
HORN, ROSE = (.065, .049, .038), (.52, .23, .17)
GRAZE, REST, RISE, LOOK, BROWSE = 0, 48, 72, 144, 176
# Walk codes contain both the phase and the period in film frames.
WALK = 1000
STRIDE, STANCE = 1.6, .65


def ease(t):
    x = min(1., max(0., t))
    return x*x*(3-2*x)


def foot(phase):
    """Offset from the shoulder or hip. During stance it cancels travel exactly."""
    u = phase % 1
    swing = (u-STANCE)/(1-STANCE)
    return STRIDE*(.5*STANCE-u+ease(swing)), .145*sin(np.pi*max(0., swing))**2


@lru_cache(None)
def rings(n, m):
    a = np.arange(m)*tau/m
    return np.cos(a), np.sin(a), [tuple(reversed(range(m))), *_grid(n, m, True),
                                tuple(range((n-1)*m, n*m))]


class Skin(Buf):
    def __init__(self, far):
        super().__init__()
        self.far = far

    def section(self, rows, colour, *, upright=False, angle=0., origin=(0, 0, 0), sides=10, wool=False):
        """Join sections (x,y,z,half breadth,half depth). Upright sections run from top to bottom."""
        m = max(5, sides//2) if self.far else sides
        c, s, faces = rings(len(rows), m)
        x, y, z, width, depth = np.array(rows)[:, :, None].transpose(1, 0, 2)
        u, v = width*c, depth*s
        if wool:
            ripple = 1+.029*np.sin(56*x + 19*c + 14*s)
            u, v = u*ripple, v*ripple
        if upright and len(rows) > 3:
            # Follow the centre line around bent knees instead of flattening a horizontal shin.
            dx, dz = np.gradient(x, axis=0), np.gradient(z, axis=0)
            norm = np.maximum(1e-6, np.hypot(dx, dz))
            x, y, z = x-v*dz/norm, y+u, z+v*dx/norm
        elif upright:
            x, y, z = x+v, y+u, z+0*u
        else:
            x, y, z = x+0*u, y+u, z+v
        p = np.stack((x*cos(angle)-z*sin(angle), y, z*cos(angle)+x*sin(angle)), -1).reshape(-1, 3)
        self.add(p+origin, faces, colour(p) if callable(colour) else colour)

    def oval(self, centre, radii, colour, angle=0.):
        a, b, d = radii
        self.section([(a*sin(t), 0, 0, b*cos(t), d*cos(t)) for t in np.linspace(-1.5, 1.5, 4 if self.far else 7)],
                     colour, angle=angle, origin=centre, sides=8)


def hide(species, variant):
    if species == "sheep":
        return WOOL
    if species == "horse":
        return BAY

    def patches(p):
        x, y, z = p.T
        edge = np.sin(12*x+6*z+3*y) + .36*np.sin(24*z-17*y+18*x)
        white = (np.sin(6*x + 3*z + 1.8*variant + 2*y) + .54*edge < -.27) | (z < .74)
        if species == "dog":
            white = (x > .38) | (z < .72)
        return np.where(white[:, None], IVORY, INK)
    return patches


def head(b, species, anchor, graze, beat, lift):
    horse, sheep, dog = species == "horse", species == "sheep", species == "dog"
    colour = BAY if horse else WOOL if sheep else INK
    root = np.array(anchor)
    # The poll extends forward, then drops. Leave the padded muzzle just over the turf.
    length = .67 if horse else .408 if sheep else .34 if dog else .462
    muzzle = .081 if sheep or dog else .114
    tilt = -(.96 if horse else .44 if dog else .76) - (.54 if dog else .53)*graze + .05*beat
    high = root[2]+(.67 if horse else .39)+.036*beat-.19*lift
    low = muzzle+.025-length*sin(tilt)+.018*beat
    end = np.array([root[0]+(.50 if horse else .40)+.18*graze, .04*beat, high*(1-graze)+low*graze])
    delta = end-root
    neck = [(0., .20, .29), (.23, .208, .285), (.55, .166, .228), (.85, .138, .175), (1., .09, .11)]
    b.section([(*(root+delta*t), w*(1.38 if sheep else 1), d) for t,w,d in neck],
              IVORY if dog else colour, wool=sheep, sides=14)
    if horse:
        b.section([(*(root+delta*t+(0, -.046, d*.91)), .066, .065) for t,w,d in neck], INK)
    def local(x, y, z):
        return end+(x*cos(tilt)-z*sin(tilt), y, z*cos(tilt)+x*sin(tilt))

    def face(p):
        x, y, z = p.T
        blaze = (z > 0) & (abs(y) < .043+.018*np.cos(x*13))
        return np.where(blaze[:, None], IVORY, HORN if sheep else colour)

    width = .108 if sheep or dog else .154
    first = len(b.p)
    b.section([(u*length, 0, z, width*w, h) for u, z, w, h in (
        (-.21, 0, .45, .076), (-.09, 0, .91, .139), (.14, -.013, 1., .156),
        (.35, -.019, .95, .144), (.63, -.016, .78, .121), (.87, -.018, .75, muzzle),
        (1., -.01, .69, muzzle*.8))], face, angle=tilt, origin=end, sides=18)
    b.oval(local(length, 0, -.004), (muzzle, width*.86, muzzle*.91), ROSE if species=="cow" else HORN, tilt)
    for side in (-1, 1):
        up = horse or dog
        ear = local(.002, side*width, .065)
        b.section([(0, 0, .012, .012, .012), (.10, side*(.05 if up else .105), .006, .047, .042),
                   (.19, side*(.069 if up else .165), 0, .008, .005)], HORN if sheep else INK,
                  angle=1.65 if up else 2.92+.19*beat, origin=ear, sides=8)
        if not b.far:
            b.oval(local(length*.21, side*width*.963, .021), (.031, .016, .023), (.004, .003, .002), tilt)
            b.oval(local(length+.052, side*width*.52, .046), (.021, .02, .014), INK, tilt)

    yaw = (.39-.22*graze)*beat
    turn = np.array([[cos(yaw),sin(yaw),0],[-sin(yaw),cos(yaw),0],[0,0,1]])
    for p in b.p[first:]:
        p[:] = (p-end)@turn+end


def leg(b, species, front, side, top, bend, step, stagger, variant):
    """Elbow/stifle, carpus/hock and pastern. Bend back onto the front knees to lie down."""
    horse, dog = species == "horse", species == "dog"
    y = side*(.159 if front else .183)
    x, z = top
    dx, up = step
    ankle = x+dx+(.014 if front else -.052)+side*(.14 if front else -.05)*stagger
    knee = x+dx*.53 + (.024+up*.96 if front else -.133-up*.31)
    elbow = x+dx*.25 + (-.057+up*.42 if front else .086+up*.54)
    # A resting forefoot lies behind the carpus. A hind foot folds forwards.
    toe = ankle+.024
    dark = horse or species == "sheep"
    coat = BAY if horse else WOOL if species == "sheep" else INK
    rows = [
        (x, z+.205, x, z+.205, .059, .082),
        (x, z-.04, x, z-.04, .116, .172 if front else .237),
        (elbow, .715+up*.44, x+(-.066 if front else .19), .173, .095, .108 if front else .145),
        (knee, .425+up*.69, x+(.18 if front else -.107), .075, .055, .074),
        (knee+.005, .373+up*.63, x+(.115 if front else -.061), .064, .052, .059),
        (ankle-.018, .162+up, x+(-.13 if front else .21), .062, .037, .042),
        (ankle, .116+up, x+(-.17 if front else .25), .065, .048, .052),
        (toe, .07+up, x+(-.208 if front else .28), .065, .039, .048)]
    swing = .13*sin(np.pi*bend)
    pts = [(a+(c-a)*bend, y+side*bend*.046, h+(d-h)*bend+swing*(i>=5), w, r)
           for i,(a,h,c,d,w,r) in enumerate(rows)]
    if dog:
        pts = [(a,l,h,w*1.22,r) for a,l,h,w,r in pts]
    colours = np.repeat([coat]*3 + [HORN if dark else IVORY]*5, 5 if b.far else 10, axis=0)
    if species in ("cow", "dog"):
        n = len(colours)//8
        c, s, _ = rings(8, n)
        rest = np.concatenate([np.column_stack((x+r*s, y+w*c, h+0*c))
                               for h, (_, _, _, _, w, r) in zip((1.223, .978), rows)])
        colours[:n*2] = hide(species, variant)(rest)
    b.section(pts, lambda _: colours, upright=True)
    a, l, h = pts[-1][:3]
    b.section([(a, l, h+.017, .045, .052), (a+.015, l, h-.027, .055, .071),
               (a+.028, l, up*(1-bend)+swing, .056, .078)], HORN if not dog else IVORY, upright=True, sides=8)


def shape(code, far, species):
    b = Skin(far)
    variant = 0
    phase = None
    stagger = False
    fore = hind = graze = thrust = 0.
    if code >= WALK:
        period, frame = divmod(code, WALK)
        phase = frame/period
        beat = sin(phase*tau)
    else:
        variant, code = divmod(code, 500)
        if code < REST:
            beat = sin(code*tau/48)
            stagger = True
            graze = .975+.025*cos(code*tau/24)
        elif code < RISE:
            fore = hind = 1.
            beat = sin((code-REST)*tau/24)
        elif code < LOOK:
            t = (code-RISE)/71
            hind = 1-ease((t-.12)/.40)
            fore = 1-ease((t-.45)/.48)
            thrust = sin(t*np.pi)**2
            beat = -sin(t*tau)
        elif code < BROWSE:
            beat = sin((code-LOOK)*tau/32)
        else:
            # One quiet look up. Keep the same stance through the whole reach.
            stagger = True
            u = (code-BROWSE)/40
            graze = 1-ease(u)
            beat = sin(u*2.7)*.81

    horse, sheep, dog = species == "horse", species == "sheep", species == "dog"
    hip = -.554
    shoulder = .506
    bob = .018*cos(phase*2*tau) if phase is not None else .003*beat
    def back(x):
        u = np.clip((x-hip)/(shoulder-hip), -.1, 1.1)
        return bob-.614*(hind*(1-u)+fore*u)

    body = [(-.873, 1.12, .07, .135), (-.807, 1.09, .232, .30),
            (-.68, 1.075, .308, .373), (-.51, 1.055, .325, .389),
            (-.27, 1.029, .355, .407), (.05, 1.015, .35, .409),
            (.25, 1.028, .318, .403), (.445, 1.045, .29, .408),
            (.58, 1.04, .253, .389), (.71, 1.02, .202, .294), (.795, 1.029, .083, .148)]
    if not far:
        body = [tuple((1-u)*a+u*c for a,c in zip(p,q)) for p,q in zip(body, body[1:])
                for u in (0, .33, .67)]+body[-1:]
    b.section([(x, 0, z, w*(1.24 if sheep else .85 if dog else 1),
                d*(1.15 if sheep else .80 if dog else 1)) for x,z,w,d in body],
              hide(species, variant), sides=24, wool=sheep)
    # Attach the markings to rest vertices before lifting the rump.
    b.p[0][:, 2] += back(b.p[0][:, 0])
    if species == "cow":
        b.oval((-.402, 0, .689+back(-.402)*.78), (.207, .171, .143), ROSE)
        if not far:
            for side in (-1, 1):
                b.oval((-.429, side*.081, .552+back(-.402)*.78), (.02,.022,.042), ROSE)
    head(b, species, (.536, 0, 1.109+back(.536)), graze, beat, thrust)
    for i, (front, side) in enumerate(((False, 1), (True, 1), (False, -1), (True, -1))):
        x = shoulder if front else hip
        bend = fore if front else hind
        if front and RISE <= code < LOOK:
            bend = 1-ease((t-.45+side*.055)/.48)
        leg(b, species, front, side, (x, 1.018+back(x)), bend,
            (0., 0.) if phase is None else foot(phase-i*.25), stagger, variant)

    reach = (.24 if sheep else 1.145 if horse else .94)*(1-.59*hind)
    width = .098 if horse or dog else .023
    b.section([(-.797-.163*sin(u*1.95)-(.57*u if dog else 0), .112*u*beat,
                1.356+back(hip)-reach*u, w, w) for u, w in (
                    (0., .057), (.17, width), (.54, width), (.81, width+.026), (1., .016))],
              WOOL if sheep else INK, upright=True, sides=8)
    p, f, c = b.out()
    if dog:
        p[:, 0] *= .83
        p[:, 1] *= 1.15
    p[:, 2] = np.maximum(0., p[:, 2])
    return p*SIZE[species], f, c
