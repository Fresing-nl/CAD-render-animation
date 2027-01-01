"""One mooring bay. All offsets are from the still water line, in metres."""
import math

from .details import bollard


def wave(x, side):
    return (.54*math.sin(1.37*x+side)+.32*math.sin(2.71*x)+.14*math.cos(4.2*x-side))


def ring(m, x, y, z, radius, gauge, look='iron', n=18):
    """Forged loop in the vertical plane."""
    profiles = []
    for i in range(n+1):
        a = i*math.tau/n
        profile = []
        for j in range(6):
            b = j*math.tau/6
            r = radius+gauge*math.cos(b)
            profile.append((x+r*math.cos(a), y+gauge*math.sin(b), z+r*math.sin(a)))
        profiles.append(profile)
    m.loft(look, profiles)


def fittings(make, section, side, a, b, level, detail, blocked):
    # No hardware on an unworked ditch. A sloping shore gets a short piled stage.
    if detail == 'far' or section.style in ('rice', 'stream', 'river', 'polder'):
        return
    setup = section.setup
    pitch = (32, 24, 18)[setup-1]
    near = detail == 'near'
    w, run = section.width/2, section.run
    edge = w-(.26 if section.bank == 'sheet' else .14)
    for k in range(math.floor(a/pitch), math.ceil(b/pitch)):
        x = k*pitch+6
        if x-4.1 < a or x+4.1 > b or any(u-4.2 < x < v+4.2 for u, v in blocked):
            continue
        if section.style == 'venice' and abs((x-4+12) % 24-12) < 5.6:
            continue

        def part(name):
            return make(f'{"left" if side > 0 else "right"}/{k}/{name}')

        z = level(x)
        top = z+section.freeboard
        y = side*edge
        if run:
            stage = part('stage')
            depth = run+w-edge+.22
            for u in (-3.75, 0, 3.75):
                stage.turned('wood', x+u, y+side*.12, [(z-.46, .10), (top-.09, .09)], 8)
                stage.box('wood', x+u, y+side*depth/2, top-.22, .15, depth, .15)
            count = 42 if near else 1
            for i in range(count):
                stage.box('oak', x-4+(i+.5)*8/count, y+side*depth/2, top-.07, 8/count-.005, depth, .07)
        board = part('board')
        board.box('wood' if setup < 3 else 'steel', x, y, top-.18, 8, .14, .18, bevel=.024)
        bollard(part('bollard'), x-2.95, y+side*.31, top, near)
        if not near:
            continue
        for u in range(-3, 4):
            board.rod('zinc', (x+u, y, top-.087), (x+u, y-side*.087, top-.087), .026, 6)
        ladder = part('ladder')
        v = y-side*.24
        for u in (x-.225, x+.225):
            ladder.turned('zinc', u, v, [(z-.68, .026), (top+.42, .026)])
            prev = (u, v, top+.42)
            for i in range(1, 11):
                t = i*math.pi/10
                pt = (u, v+side*.26*(1-math.cos(t)), top+.42+.26*math.sin(t))
                ladder.rod('zinc', prev, pt, .027)
                prev = pt
            ladder.turned('zinc', u, prev[1], [(top, .068), (top+.04, .068), (top+.06, .026), (top+.42, .026)])
            ladder.rod('steel', (u, v, top-.12), (u, y, top-.12), .024)
        for i in range(math.ceil((top-z+.55)/.29)):
            h = top-.12-.29*i
            ladder.rod('zinc', (x-.225, v, h), (x+.225, v, h), .016, 8)
        m = part('ring')
        for i in range(setup):
            u = x+1+i*.36
            m.rod('iron', (u, y, top-.08), (u, y-side*.14, top-.08), .032)
            ring(m, u, y-side*.12, top-.18, .109, .018)
        m = part('fender')
        for u in (x-1.6, x+3.1):
            if setup == 2:
                ring(m, u, y-side*.14, top-.36, .257, .083, n=24)
                m.rod('iron', (u, y, top-.04), (u, y-side*.15, top-.18), .018)
            else:
                m.box('wood' if setup == 1 else 'iron', u, y-side*.062, z-.29,
                      .21*setup, .18, top-z+.29, bevel=.048)
                for h in (top-.1, z+.12):
                    m.rod('steel', (u, y-side*.16, h), (u, y, h), .039, 8)
        m = part('grate')
        v = side*(w+run+.74)
        m.box('iron', x+2.25, v, top, .54, .38, .009, bevel=.028)
        for j in range(10):
            m.box('steel', x+2.025+j*.05, v, top+.009, .021, .35, .013)
        for sign in (-1, 1):
            m.box('zinc', x+2.25, v+sign*.17, top+.009, .53, .021, .016)
