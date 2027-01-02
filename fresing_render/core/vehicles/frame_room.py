"""Full truck installation. All stations in metres, relative to the rail tops.

Boxes are service envelopes (including access to the fixing), not meshes.
The channel behind each web is reserved for fixed lines. A bracket or a tie
uses the top of the channel. The bundle passes underneath on the lower lip.
"""
from math import ceil
from .chassis.rails import members
from .drivelines.shafts import spans

LOW, HIGH = -.246, -.123


def path(boxes, side, rear, front):
    """Merge overlapping exclusions, leaving room for two 30 mm bends
    before lifting the loom back up. Keep straight lands at both ends.
    """
    cuts = []
    for _, lo, hi in boxes:
        if lo[1] > side*.38+.03 or hi[1] < side*.38-.03 or lo[2] > HIGH+.02 or hi[2] < HIGH-.02:
            continue
        a, b = max(rear, lo[0]-.055), min(front, hi[0]+.055)
        if b > a:
            cuts.append((a, b))
    spans = []
    for a, b in sorted(cuts):
        if spans and a-spans[-1][1] < .43:
            spans[-1] = spans[-1][0], max(b, spans[-1][1])
        else:
            spans.append((a, b))
    # Start and finish at the two low connector blocks.
    route = [(rear, LOW)]
    x = rear
    for a, b in [*spans, (front, front)]:
        if a-x > .43:
            route.extend(((x+.055, LOW), (x+.18, HIGH), (a-.18, HIGH), (a-.055, LOW)))
        x = b
    return tuple(route + [(front, LOW)])


def at(run, x):
    for (a, h), (b, k) in zip(run, run[1:]):
        if a <= x <= b:
            return h+(k-h)*(x-a)/(b-a)
    return LOW


def clips(run):
    """Separate supports on each long straight, never on a bend."""
    for (a, h), (b, k) in zip(run, run[1:]):
        if k == h and b-a > .10:
            count = ceil((b-a)/.45)
            for i in range(count):
                yield a+(i+.5)*(b-a)/count, h


def installation(lay, pieces):
    boxes, taps, axles = [], [], []
    def add(name, a, b, y0, y1, low, high):
        boxes.append((name, (min(a,b), y0, low), (max(a,b), y1, high)))

    def bracket(name, x, side, half):
        a,b = sorted((side*.35, side*.43))
        add(name, x-half, x+half, a,b, -.217, 0.)

    rail = next(p.v for p in pieces if p.kind == "rails")
    for x, kind in members(rail):
        add(kind, x-.10, x+.10, -.417, .417, -.230, -.025)
    for p in pieces:
        x = p.at[0]
        if p.kind == "body":
            n = p.v._got.get("length") or lay.bed
            a, b = (x-.52, x+.52) if lay.tractor else (x-n, x)
            add(p.module.id, a,b, -1.25,1.25, 0., lay.size().height-lay.frame_z)
        elif p.kind == "axle":
            axles.append((x, p.v.steered, p.v.springs, p.v.final))
            add(p.prefix[:-1], x-.29,x+.29, -1.25,1.25, -lay.frame_z, -.28)
            for side in (-1, 1):
                bracket("modulator", x-.125, side, .06)
                bracket("sensor", x+.135, side, .055)
        elif p.kind == "shafts":
            for name,a,b,held,r,*_ in spans(p.v):
                add(name, a[0], b[0], min(a[1],b[1])-r, max(a[1],b[1])+r,
                    min(a[2],b[2])-r, max(a[2],b[2])+r)
                if held:
                    add("bearing", b[0]+.105,b[0]+.17, -.417,.417, -.19,-.153)
        elif p.kind == "crane":
            end = x-lay.crane.room(p.v)
            add(p.module.id, end,x, -1.25,1.25, 0.,lay.crane.high(p.v))
            for a,b in [(0.,end-x), *lay.crane.hangs(p.v)]:
                for s in (-1,1):
                    y0,y1 = sorted((s*.43,s*1.25))
                    add("leg", x+b,x+a, y0,y1, -.76,.25)
                    bracket("leg foot", x+(a+b)/2,s,abs(a-b)/2)
    for p in lay.puts:
        x, s, n, name = p.at[0],p.side,p.length,p.thing.id
        if p.field in ("left","right"):
            a,b = sorted((s*.425,s*1.25))
            add(name,x-n,x,a,b,-.74,0.)
            for station in (x-.085,x-n+.085):
                bracket(name+" foot", station,s,.045)
            taps.append((name, x, s, n))
        elif p.field == "rear":
            add(name,x,x+(.74 if name=="tail_lift" else .04),-1.22,1.22,-.65,-.04)
            taps.append((name,x,0,0.))
        elif p.field == "behind":
            add(name,x-n,x,-1.2,1.2,0.,1.5)
            taps.append((name,x,0,n))
    drive, motor = lay.drive, lay.drive.engine
    add(motor.id,drive.joint(),drive.joint()+motor.long,-motor.half,motor.half,-motor.deep,motor.top)
    add(drive.gearbox.id,drive.flange()[0],drive.joint(),-.29,.29,-.48,.10)
    if not lay.tractor:
        for a,b in lay.body.beside(dict(lay.own("body",lay.body), length=lay.bed)):
            add("body fitting",lay.body_front-b,lay.body_front-a,-1.25,1.25,-.21,0.)
    return dict(boxes=boxes, taps=taps, axles=axles, hand=lay.room.hand,
                engine=motor.id, joint=drive.joint(), height=drive.height(motor),
                runs=tuple(path(boxes,s,-rail.length+.16,.28) for s in (1,-1)))
