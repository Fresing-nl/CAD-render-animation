"""Standard 20 t Z-bar loader. Pin centres in metres, relative to the heel of the arm.
See tasks/1037/REF-loader.md for the two reference machines and the estimated dimensions.
"""
import math

import numpy as np

from .. import earth_kit as X
from ..machine_arm import Line, along
from ..earth_kit import BOTH
from ._kit import Put, Ram, Shape, rbox

LENGTH, CARRY, LOW, REST = 2.76, .52, -40.7, -33.7
OUT, DROP = .35, .246
TUBE, LIFT = (1.66935, .32425), (1.435, -.056)
EAR, LINK = (-.02725, .40547), 1.07155
LOWER, UPPER, OFFSET = .5028, .46654, -.06689
TILT_BASE = (.13533, -.13904)
LIFT_BASE = (0., -.525)
STEER_X, STEER_Y, STEER_Z = .56, .315, .493


def services(v, base, high, tip, puts):
    x, _, z = v.arm
    w = v.arm_wide / 2 - .195 * LENGTH / 2.45
    rams = []
    for q, name in ((1, "left"), (-1, "right")):
        rams.append(Ram("raise_" + name, "Lifting cylinder, " + name,
                        (base, (x + LIFT_BASE[0], q*w, z + LIFT_BASE[1])),
                        ("arms", (x + LIFT[0], q*w, z + LIFT[1])), .078, span=(1.138, 1.851)))
        rams.append(Ram("steer_" + name, "Steering cylinder, " + name,
                        ("body", (v.waist - STEER_X, q*STEER_Y, STEER_Z)),
                        (base, (v.waist + STEER_X, q*STEER_Y, STEER_Z)), .05, (0., 0., 1.), (.831, 1.273)))
    rams.append(Ram("tip", "Tipping cylinder", (base, (x + TILT_BASE[0], 0., z + TILT_BASE[1])),
                    ("rocker", high), .090, span=(1.385, 1.920)))
    for c in rams:
        c.barrel = "loader_barrel"
    return rams, circuit(v, rams, tip, puts)


def steering_forks(b, x, top):
    """Horizontal clevis plates below each frame. Vertical greased pin between them."""
    z = STEER_Z
    for q in BOTH:
        y = q * STEER_Y
        b.add(rbox("STEERING FOOT", "chassis", (.17, .16, top - z - .043), (x, y, (top+z+.043)/2), 0, 0))
        if not X.near():
            continue
        if not X.K.close():
            b.add(X.tube("STEERING PIN", "forged", [(x,y,z-.084),(x,y,z+.087)],.033,6))
            continue
        for sign in BOTH:
            b.add(rbox("STEERING FOOT", "chassis", (.16, .15, .024), (x, y, z + sign*.061), .009 if X.K.close() else 0, 1))
        b.add(X.tube("STEERING PIN", "forged", [(x,y,z-.084),(x,y,z+.087)], .033, X.pick(24,10,5)))
        if X.K.close():
            b.add(*X.screw((x,y,z-.084), (0,0,-1), .024), X.tube("GREASE NIPPLE", "brass", [(x,y,z-.094),(x,y,z-.11)], .005, 6))


def rear(b, v):
    steering_forks(b, v.waist - STEER_X, .70)
    if not X.K.close():
        return
    power_unit(b, v)
    z = v.rear_r * .985
    for q in BOTH:
        x = -v.wheelbase + q*.26
        b.add(X.tube("AXLE TRUNNION", "forged", [(x-.15,0,z), (x+.15,0,z)], .098, 32),
              X.tube("TRUNNION BUSH", "castiron", [(x-.055,0,z), (x+.055,0,z)], .133, 32),
              rbox("PIVOT CRADLE", "chassis", (.12,.92,.065), (x,0,z+.135), .008, 1))
        for y in (-.35,.35):
            b.add(*X.screw((x,y,z+.167), (0,0,1), .026))


def tower(b, v, y):
    steering_forks(b, v.waist + STEER_X, .70)
    if X.K.close():
        valve_bank(b)
    x, _, z = v.arm
    cx, cz = x + TILT_BASE[0], z + TILT_BASE[1]
    b.add(X.tube("CROSS TUBE", "body", [(x-.04,-y,z-.325),(x-.04,y,z-.325)], .069, X.pick(28,9,5)))
    for q in BOTH:
        outline = [(x-.18,z-.33),(cx+.07,z-.18),(cx+.085,cz+.08),(cx-.08,cz+.09),(x-.18,z-.19)]
        b.add(X.slab("CYLINDER FOOT", "body", X.rounded(outline,.05,X.pick(6,2,1)), X.SIDE,
                     *sorted((q*.10,q*.135)), X.pick(.005,0,0), seg=1))
        if X.near():
            b.add(*X.pin("LIFT PIN", (x,q*(y-.084), z+LIFT_BASE[1]), .13, .044, q, 80, (q,)))
            b.add(*X.pin("ARM PIN", (x,q*(y+.038),z), .114,.052,q,100,(q,)))
    if X.near():
        b.add(*X.pin("CYLINDER PIN", (cx,0,cz), .155,.044,1,90))


def sweep(a, b, normal, length, n=24):
    """Constant developed length between swivels. Solve the chord of n equal segments.
    The free plane is set by the guide at the fixed end, projected square to the chord.
    """
    d = np.asarray(b) - a
    chord = np.linalg.norm(d)
    if chord > length:
        raise ValueError(f"Loader hose {length:.3f} m cannot span {chord:.3f} m")
    u = d / chord
    w = normal - u * np.dot(normal, u)
    w /= np.linalg.norm(w)
    lo, hi = 0., math.pi
    for _ in range(32):
        h = (lo + hi) / 2
        if length * math.sin(h) > chord * n * math.sin(h / n):
            lo = h
        else:
            hi = h
    radius = length / (2 * n * math.sin(h / n))
    t = np.linspace(-h, h, n+1)[:, None]
    return a + d/2 + radius * (np.sin(t)*u + (np.cos(t)-math.cos(h))*w)


# Radius outside, minimum inside bend radius. 797TC -8, -10, -12, -16.
HOSES = {"lock": (.01055, .100), "steer": (.01195, .100),
         "raise": (.01395, .135), "tip": (.01785, .165), "main": (.01785, .165)}


def jumper(name, service, node, start, end, normal, length):
    def path(at, pose):
        return sweep(np.asarray(start), end(at), normal, length)

    return Line(name, name.replace("_", " ").capitalize(), node, path, "loader_hose",
                {"r": HOSES[service][0], "part": service, "long": length})


def barrel(c, at, end):
    """Rod service comes back along the barrel to the second swivel by the heel."""
    origin = np.asarray(c.a[1])
    direction = at(*c.b, c.a[0]) - origin
    R = along(direction, c.axis)
    sign = -1 if "right" in c.id else 1
    if c.id.startswith("steer"):
        outward = -sign * R[:, 2]
    elif c.id == "tip":
        outward = (1-2*end)*R[:, 1]
    else:
        outward = -sign * R[:, 1]
    # The return is brought to the heel beside the cap port.
    return origin + (.19 + .094*end)*R[:, 0] + (c.r + (.085 if c.id == "tip" else .041))*outward, R, outward


def connection(c, end, at):
    point, R, outward = barrel(c, at, end)
    offset = .091 if c.id == "tip" else .047
    if not end:
        return [point, point - offset*outward]
    port = point + (c.span[0] - 1.7*c.r - .094 - .284)*R[:, 0]
    return [point, port, port - offset*outward]


def circuit(v, rams, tip, puts):
    """Endpoints in the carrying frame. The four jumpers above the hitch go to the
    front valve bank. A and B run back to opposite ends of the steering pair.
    """
    lines = []
    x, _, z = v.arm
    h = v.waist
    bank = -1.02
    for y, name in ((-.105,"steer_a"), (-.035,"pressure"), (.035,"return"), (.105,"steer_b")):
        service = "steer" if "steer" in name else "main"
        port = (bank-.10, y, 1.235)
        lines.append(jumper("joint_"+name, service, "body", (h-.30,y,1.235),
                            lambda at, p=port: at("front", p), (0,0,1), bank-.10-h+.344))
    for c in rams:
        side = -1 if "right" in c.id else 1
        service = c.id.split("_")[0]
        for end, label in enumerate(("cap", "rod")):
            name = c.id + "_" + label
            if service == "raise":
                a = (bank+.10, side*(.276-.078*end), 1.435)
                # On the narrow frame the lift heels move inward, away from the bank outlets.
                short = max(0., 1.196 - v.arm_wide)
                normal, length = (0, -side, .3-end*.72), .445 + .106*end + .06*short
            elif service == "tip":
                a = (-.835, (.5-end)*.39, 1.85)
                normal, length = (0, 1-2*end, .2), .485 + .10*end
            else:
                a = (h-.76, side*(.461+.065*end), .594)
                normal, length = (0,side,.35-.99*end), .464 + .11*end
            lines.append(jumper(name, service, c.a[0], a,
                                lambda at, c=c, e=end: barrel(c, at, e)[0], normal, length))
            lines.append(Line(name+"_pipe", c.name + ", " + label + " port", c.a[0],
                              lambda at, pose, c=c, e=end: connection(c, e, at),
                              "loader_pipe", {"r": HOSES[service][0], "part": service}))
    if v.quick_lock:
        puts.append(Put("loader_lock", {}, "bucket", tip, "line"))
    for q, name in ((1,"lock"), (-1,"release")):
        y = q*(v.arm_wide/2 - .067)
        start = (x+.42, y, z+.144)
        finish = (x+2.36, y, z+.144)
        lines.append(jumper("aux_"+name, "lock", "front", (x-.09, q*.373, 1.915),
                            lambda at, p=start: at("arms", p, "front"), (1,-q*.20,.08), .647))
        puts.append(Put("loader_steel", {"side": q, "quick_lock": v.quick_lock}, "arms", start, "line"))
        if v.quick_lock:
            socket = (tip[0]-.035, q*.245, tip[2]+.050)
            lines.append(jumper("coupler_"+name, "lock", "arms", finish,
                                lambda at, p=socket: at("bucket", p, "arms"), (-.3,0,1), .605))
    return lines


def union(p, d, r):
    """Plated swivel nut, a short neck and a crimp sleeve with two raised bands."""
    d = d / np.linalg.norm(d)
    return [X.tube("UNION", mat, [p+d*r*a, p+d*r*b], r*k, n) for a,b,k,n,mat in (
        (-.6,.9,1.61,6,"zinc"), (.9,1.6,1.10,12,"forged"), (1.6,4.0,1.25,14,"zinc"),
        (1.8,2.0,1.30,14,"steel"), (3.4,3.6,1.30,14,"steel"))]


@X.drawn
def hose(v):
    if not v.close:
        return []
    p = np.asarray(v.points)
    return [X.tube("HYDRAULIC HOSE","hose",p,v.r,12), union(p[0],p[1]-p[0],v.r),
            union(p[-1],p[-2]-p[-1],v.r)]


@X.drawn
def pipe(v):
    if not v.close:
        return []
    p = np.asarray(v.points)
    out = [X.tube("CYLINDER PORT", "zinc", p[-2:], v.r*1.52, 6)]
    if len(p) > 2:
        out.append(X.tube("BARREL PIPE", "blackpaint", p[:2], v.r*.91, 12))
        out.append(X.tube("ELBOW", "zinc", [p[1], p[1]+(p[0]-p[1])*.05], v.r*1.55, 8))
        up = (p[-2] - p[-1])/np.linalg.norm(p[-2]-p[-1])
        axis = (p[1]-p[0])/np.linalg.norm(p[1]-p[0])
        for t in (.20,.79):
            at = p[0]+t*(p[1]-p[0])
            out.append(X.tube("CLAMP FOOT","forged",[at+p[-1]-p[-2],at-.015*up],.019,8))
            out.extend(X.clamp(at-v.r*1.25*up, up, axis, 1,.03,v.r))
    return out


@X.drawn
def steel(v):
    """One protected run on the inside of each cheek, with a clamped steel bridge."""
    if not v.close:
        return []
    q = v.side
    out = X.pipe([(0.,0.,0.), (1.94,0.,0.)],.0105,mat="greypaint",name="AUXILIARY PIPE")
    if not v.quick_lock:
        out.append(X.tube("BLANKING PLUG", "zinc", [(1.94,0,0), (1.967,0,0)], .017, 6))
    for x in (.065,.70,1.17,1.86):
        out.extend(X.clamp((x, q*.026, 0), (0,-q,0), (1,0,0), 1,.025,.013))
    return out


@X.drawn
def lock(v):
    if not v.close:
        return []
    # Rise behind the ears. Pass above the backing plate, then behind the upper bar.
    # Meet the rear quadrant of the lock cylinder where it stands proud of the lower bar.
    out = []
    for q in BOTH:
        y = q * .138
        out.extend(X.pipe([(-.035, q*.245, .050), (-.035, q*.245, .82), (OUT+.010, y, .82),
                           (OUT+.010, y, -DROP+.280), (OUT+.035, y, -DROP+.220)],
                          .010, .025, name="LOCK FEED"))
        out.append(rbox("LOCK PIPE SUPPORT", "blackpaint", (.136, .048, .032), (.279, y, .34), .003, 1))
        out.extend(X.clamp((OUT-.004, y, .34), (1,0,0), (0,0,1), 1, .025, .011))
    return out


def barrel_shape(v):
    from .shapes import ram_tube
    return ram_tube(v, port=False)


SHAPES = (Shape("loader_barrel", "Cylinder with side ports", barrel_shape, asks=("long", "r", "bore", "foot")),
          Shape("loader_lock", "Lock feeds", lock), Shape("loader_hose","Loader hose",hose,asks=("points","r","part","long")),
          Shape("loader_pipe","Cylinder connection",pipe,asks=("points","r","part")),
          Shape("loader_steel","Arm pipe",steel,asks=("side","quick_lock")))


def valve_bank(b):
    """Three bolted sections and the steering section on the back of the tower."""
    b.add(rbox("VALVE CARRIER", "chassis", (.19,.76,.045), (-1.02,0,1.14), .008, 1))
    for q in BOTH:
        b.add(*X.pipe([(-.92,q*.195,1.55),(-.835,q*.195,1.62),(-.835,q*.195,1.85)],.017))
        b.add(*X.pipe([(-.92,q*.34,1.55),(-.79,q*.373,1.55),(-.79,q*.373,1.915)],.0105))
    for k in range(4):
        z = 1.21 + k*.10
        b.add(rbox("VALVE BANK", "castiron", (.20,.72,.098), (-1.02,0,z), .009, 2))
        for q in BOTH:
            y = .36*q
            b.add(X.tube("SPOOL CAP","forged",[(-1.02,y,z),(-1.02,y+q*.067,z)],.037,20),
                  X.tube("SPOOL CAP","zinc",[(-1.02,y+q*.061,z),(-1.02,y+q*.082,z)],.025,6))
    for q in BOTH:
        for x in (-1.08,-.96):
            b.add(*X.screw((x,q*.31,1.56),(0,0,1),.018))
        b.add(rbox("VALVE BRACKET","chassis",(.18,.16,.045),(-1.02,q*.444,1.14), .004, 1))


def power_unit(b, v):
    """Rear case, suction and return filter, two pumping sections, hitch unions and steering tees."""
    h = v.waist
    b.add(rbox("PUMP DRIVE","castiron",(.29,.50,.07),(h-.79,0,1.16),.011,1),
          rbox("LINE BLOCK","forged",(.14,.34,.134),(h-.37,0,1.235),.008,1))
    # The pump and filter share the same mounting plate. Pressure leaves at y = -.035,
    # oil returns at +.035, and the two outside unions take steering A and B to the tees.
    b.add(X.tube("RETURN FILTER", "greypaint", [(h-.59,-.355,1.08),(h-.59,-.355,1.35)], .068, 20))
    b.add(*X.pipe([(h-.44,-.035,1.235), (h-.51,-.035,1.235), (h-.57,-.12,1.234), (h-.685,-.12,1.234)], .018, .04))
    b.add(*X.pipe([(h-.44,.035,1.235), (h-.49,.035,1.235), (h-.49,.035,1.12),
                   (h-.59,.035,1.12), (h-.59,-.30,1.12)], .018, .04))
    b.add(*X.pipe([(h-.59,-.41,1.12),(h-.59,-.50,1.12)],.021))
    b.add(*X.pipe([(h-.70,-.50,1.25),(h-.70,-.19,1.25)], .026))
    b.add(*X.pipe([(h-.81,-.12,1.30),(h-.81,-.12,1.37),(h-.81,.12,1.37),(h-.81,.12,1.30)],.020))
    b.add(*X.pipe([(h-.685,.12,1.234), (h-.59,.12,1.234), (h-.535,.12,1.325),
                   (h-.535,-.12,1.325), (h-.64,-.12,1.234)],.014,.033))
    for q in BOTH:
        y = q*.12
        b.add(X.tube("PUMP CASE","greypaint",[(h-.935,y,1.234),(h-.685,y,1.234)],.089,24),
              X.tube("PUMP FLANGE","forged",[(h-.728,y,1.234),(h-.702,y,1.234)],.099,24))
        b.add(*X.clamp((h-.584,y,1.211),(0,0,1),(1,0,0),1,.030,.018))
        b.add(rbox("STEERING TEE","forged",(.074,.158,.092),(h-.79,q*.493,.594),.008,1))
        for k in BOTH:                                     # A to left cap and right rod, B to their opposites
            x = h-.79+.019*k
            # The vertical hard lines run inboard of the oil tank, then turn out below it.
            port = q * (.493 - .032*q*k)
            inside = q * (.359 - .032*q*k)
            b.add(*X.pipe([(h-.37,.105*k,1.28),(h-.37,.105*k,1.39+.05*k),
                           (x,.105*k,1.39+.05*k),(x,inside,1.39+.05*k),
                           (x,inside,.659),(x,port,.659),(x,port,.625)],.011,.033))
            b.add(*X.clamp((x,inside+q*.015,1.04),(0,-q,0),(0,0,1),1,.03,.012))
