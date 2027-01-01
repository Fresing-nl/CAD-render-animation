"""Mitre locks. Positive x is downstream. Both pairs point into the high pound."""
import math
from dataclasses import dataclass

from .waterway_things.details import bollard, house, weir

# Between gate axes, clear width in m. Reserve extra length for the upper leaves.
SIZES = {'narrow': (22., 2.3), 'barge': (40., 5.3), 'ship': (120., 12.), 'convoy': (200., 24.)}
MITRE = .32


@dataclass(frozen=True)
class State:
    high: float
    low: float
    level: float
    upper: float
    lower: float
    paddle: float


def cycle(high, low, slider):
    """0..100 downstream. Play backwards for upstream. No open gate under head."""
    if not all(map(math.isfinite, (high, low, slider))) or low >= high or not 0 <= slider <= 100:
        raise ValueError('Give a falling lock and a position from 0 to 100.')

    def ramp(a, b):
        t = min(1., max(0., (slider-a)/(b-a)))
        return t*t*(3-2*t)

    return State(high, low, high-(high-low)*ramp(30, 70), 1-ramp(0, 20), ramp(80, 100),
                 ramp(20, 30)-ramp(70, 80))


def _pair(m, x, half, base, top, opening, paddle, detail):
    # From heel pin to meeting post. Each end sweeps upstream into its own wall.
    length = half*math.hypot(1, MITRE)
    angle = math.atan(MITRE) + opening*math.atan(1/MITRE)
    dx, dy = -math.sin(angle), math.cos(angle)
    thick = min(.32, half*.12)
    for side in (-1, 1):
        turn = math.atan2(-side*dy, dx)

        def at(t):
            return (x+dx*length*t, side*(half-dy*length*t))

        def beam(look, t, z, l, w, h):
            m.box(look, *at(t), z, l, w, h, turn)

        skin = 'wood' if half < 3 else 'steel'
        beam(skin, .5, base, length, thick, top-base)
        m.turned('iron', x, side*half, [(base, thick*.75), (top+.22, thick*.75)])
        beam('iron', .5, top-.12, length, thick+.09, .18)
        if detail == 'far':
            continue
        for t in (.05, .95):
            beam('iron', t, base, .095, thick+.06, top-base)
        for z in (base+.2, top-.65, top-1.22):
            beam('iron', .5, z, length, thick+.08, .11)
        for sign in (-1, 1):
            ux = sign*(thick/2+.025)*math.sin(turn)
            uy = -sign*(thick/2+.025)*math.cos(turn)
            a, b = at(.05), at(.95)
            m.rod('iron', (a[0]+ux, a[1]+uy, top-1.22), (b[0]+ux, b[1]+uy, top-.65), .042, 4)
        if half < 3:
            arm = max(2.35, length*.92)
            beam('iron', (length-arm)/(2*length), top+.13, length+arm, .205, .23)
            if detail == 'near':
                for t in (-.22, .14, .82):
                    m.turned('zinc', *at(t), [(top+.36, .031), (top+.378, .031)], 6)
                # Straps fasten the oak boards to the gate rails.
                for t in (.16, .43, .71):
                    beam('iron', t, top-.67, .065, thick+.017, .56)
                beam('wet', .5, top-.59, length, thick+.003, .13)
            beam('white', (.31-arm)/length, top+.125, .62, .218, .24)
        else:
            for t in (.06, .48, .91):
                beam('zinc', t, top, .054, .05, 1.03)
            beam('zinc', .485, top+1, length*.9, .06, .055)
        # Paddle slides in a pair of steel guides. A rising rack shows the stroke above the gate.
        stroke = .45*paddle
        beam('iron', .65, base+.29+stroke, .42, thick+.14, .52)
        for offset in (-.24, .24):
            beam('steel', .65+offset/length, base+.24, .04, thick+.19, 1.1)
        m.turned('zinc', *at(.65), [(base+.8+stroke, .028), (top+.58+stroke, .028)])
        beam('iron', .65, top+.05, .2, .24, .3)
        beam('white', .65, top+.56+stroke, .2, .055, .05)


def draw(make, item, section, state, detail):
    """Includes approach splays and the whole water surface up to both handoffs."""
    x = item['s']
    half = item['width']/2
    a, b = x-item['length']/2, x+item['length']/2
    first, last = item['start'], item['end']
    top = state.high+section.freeboard
    base = state.low-section.depth
    fine = detail == 'near'
    bypass = item.get('weir', True)
    port = min(section.width*.18, 3.) if bypass else 0.
    bank = section.width/2
    # The splitter tapers to a nose at each end of the right-hand branch.
    mouth = bank-port
    wall = make('chamber')
    wall.box('concrete', x, 0, base-.34, b-a, 2*half, .34)
    for side in (-1, 1):
        y = side*(half+.64)
        wall.box('brick' if half < 3 else 'concrete', x, y, base, b-a, 1.28, top-base-.14)
        wall.box('coping', x, y, top-.14, b-a, 1.36, .14)
        wall.box('algae', x, side*half, state.low-.1, b-a, .016, .21)
        for u in (a+.24*(b-a), x, b-.18*(b-a)):
            bollard(wall, u, y, top, fine)
        light = make('signal'+str(side))
        u = a-1.6 if side == 1 else b+1.6
        t = 1.6/(a-first)
        y = side*(half+.64+((bank if side == 1 else mouth-.64)-half)*t)
        foot = top if side == 1 else top-t*(state.high-state.low)
        light.turned('iron', u, y, [(foot, .068), (top+1.93, .068)])
        light.box('iron', u, y, top+1.35, .29, .41, .83, bevel=.05)
        green = (state.upper if side == 1 else state.lower) == 1
        for j in (0, 1):
            colour = ('go' if green else 'iron') if j == 0 else ('iron' if green else 'stop')
            light.rod(colour, (u, y, top+1.56+j*.38), (u-side*.2, y, top+1.56+j*.38), .13, 12)
        y = side*(half+.64)
        if detail != 'far':
            ladder = make('ladder'+str(side))
            u, v = x+2.3, side*(half-.13)
            for i in (-.21, .21):
                ladder.turned('zinc', u+i, v, [(base, .027), (top+.63, .027)])
                ladder.rod('zinc', (u+i, v, top+.61), (u+i, y, top+.61), .027)
                ladder.turned('zinc', u+i, y, [(top, .027), (top+.61, .027)])
            for j in range(int((top-base)/.29)):
                z = top-.12-j*.29
                ladder.rod('zinc', (u-.21, v, z), (u+.21, v, z), .018)
        for u, v, h in ((a, first, state.high), (b, last, state.low)):
            split = side == -1 and bypass
            sections = ((u, half, 1.28, top), (v, mouth if split else bank, .06 if split else 1.28, h+section.freeboard))
            wall.loft('concrete', [[(i, side*w, base), (i, side*(w+d), base),
                                    (i, side*(w+d), z), (i, side*w, z)] for i, w, d, z in sections])
    _pair(make('upper'), a, half, base, top, state.upper, 0., detail)
    _pair(make('lower'), b, half, base, top, state.lower, state.paddle, detail)

    # Break each water face at the mitre, so high water cannot show through a closed leaf.
    for name, u, v, h, left, right in (
            ('inlet', first, a, state.high, section.width/2, half),
            ('pool', a, b, state.level, half, half),
            ('outlet', b, last, state.low, half, section.width/2)):
        pool = make(name)
        for side in (-1, 1):
            start = mouth if side < 0 and u == first else left
            end = mouth if side < 0 and v == last else right
            points = [(u if u == first else u-MITRE*half, 0, h),
                      (v if v == last else v-MITRE*half, 0, h), (v, side*end, h), (u, side*start, h)]
            pool.face('water', *points[::side])
    # Dry ground follows both splays. Leave a proper opening for the bypass.
    earth = make('bank')
    outer = max(section.width/2+section.path+section.run+2.06, half+8.)
    for sign in (-1, 1):
        spill = sign < 0 and item.get('weir', True)
        edge = half+1.28
        for inside, outside in ([(edge, half+2.32), (half+5.68, outer)] if spill else [(edge, outer)]):
            earth.face('grass', (a, sign*inside, top-.013), (b, sign*inside, top-.013),
                       (b, sign*outside, top-.013), (a, sign*outside, top-.013))
        for u, v, z in ((first, a, top), (last, b, state.low+section.freeboard)):
            shoulder, edge = bank+1.28, half+1.28
            if spill:
                earth.face('grass', (u, -mouth-.06, z-.013), (v, -edge, top-.013),
                           (v, -half-2.32, top-.013))
                shoulder, edge = bank+.06, half+5.68
            earth.face('grass', (u, sign*shoulder, z-.013), (v, sign*edge, top-.013),
                       (v, sign*outer, top-.013), (u, sign*outer, z-.013))
    house(make('keeper'), x, half+5., top, fine)
    if item.get('weir', True):
        m = make('weir')
        y = -half-4.
        weir(m, x, y, state.high, state.low, 3.)
        for u, v, h in ((first, a, state.high), (last, b, state.low)):
            m.face('water', (u, -bank, h), (v, y-1.5, h), (v, y+1.5, h), (u, -mouth-.06, h))
            for near, far, direction in ((-bank, y-1.5, -1), (-mouth-.06, y+1.5, 1)):
                m.loft('concrete', [[(i, q, base), (i, q+direction*d, base),
                                     (i, q+direction*d, cap), (i, q, cap)]
                                    for i, q, d, cap in ((u, near, .06, h+section.freeboard), (v, far, .18, top))])
        for u, v, h in ((a, x-2, state.high), (x+2, b, state.low)):
            m.face('water', (u, y-1.5, h), (v, y-1.5, h), (v, y+1.5, h), (u, y+1.5, h))
            for sign in (-1, 1):
                m.box('concrete', (u+v)/2, y+sign*1.68, base, v-u, .36, top-base)
