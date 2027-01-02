"""Harbour seal. Tucked fore flippers, paired hind flippers drive the sideways stroke."""
import numpy as np

from .life_birds import Buf, _grid
from .life_fish import DARK, MarineKind, TAU, oval, ribbon, swim, tube
from .life_marine import ease, focus, in_water


def shape(pose, far):
    b = Buf()
    g = np.random.default_rng(413)
    # x, height of spine, half width, half height. Continuous neck into the forehead.
    rings = np.array([
        [-.53, 0, .051, .045], [-.46, 0, .088, .069], [-.32, 0, .127, .116],
        [-.15, 0, .154, .143], [.05, 0, .168, .154], [.23, 0, .142, .135],
        [.33, .02, .108, .11], [.41, .042, .097, .099], [.48, .061, .104, .108],
        [.545, .058, .097, .095], [.592, .043, .081, .074], [.626, .028, .068, .054],
        [.663, .03, .048, .038], [.68, .029, .009, .014]])
    n = 10 if far else 36
    a = TAU*np.arange(n)/n
    x = rings[:, 0] if far else np.linspace(-.53, .68, 66)
    z, w, h = [np.interp(x, rings[:, 0], rings[:, i])[:, None] for i in (1, 2, 3)]
    y = w*np.cos(a)
    shade = .39-.16*np.sin(a)
    rgb = shade[None, :, None]*np.array([.88, .85, .79])
    rgb = rgb*g.uniform(.75, 1.15, (*y.shape, 1))
    rgb[g.random(y.shape) < .24] *= .31
    b.add(np.stack(np.broadcast_arrays(x[:, None], y, z+h*np.sin(a)), -1).reshape(-1, 3),
          _grid(len(x), n, True), rgb.reshape(-1, 3))
    grey = (.18, .16, .139)
    for side in (-1, 1):
        u = np.linspace(0, 1, 9 if far else 21)
        # Webbing between the toes, longer outer lobes and rounded tips.
        rim = .061*np.cos(u*np.pi)
        tip = -.635-.048*abs(np.cos(u*np.pi))-.013*abs(np.sin(5*u*np.pi))
        ribbon(b, np.c_[u*0-.465, side*(.019+.019*u), rim*.32],
               np.c_[tip, side*(.091+.029*np.cos(u*np.pi)), rim-side*.071], grey)
        v = np.sin(u*np.pi)**.64
        ribbon(b, np.c_[.175-.231*u, side*(.122+.12*u+.057*v), -.05-.067*u],
               np.c_[.11-.166*u, side*(.126+.116*u-.038*v), -.095-.022*u-.051*v], grey)
        if far:
            continue
        eye = np.array([.582, .077*side, .076])
        oval(b, eye, (.021, .016, .021), DARK)
        oval(b, eye+[.009, .013*side, .009], (.004,)*3, (.8, .83, .8))
        oval(b, [.63, .031*side, .026], (.052, .044, .042), (.56, .514, .418))
        oval(b, [.673, .013*side, .054], (.013, .009, .012), DARK)
        for k in range(7):
            root = np.array([.643-k*.003, .064*side, .018+k*.004])
            tube(b, [root, root+[.03, .036*side, -.003], root+[.034, .084*side, -.021+k*.005]],
                 [.0013, .0009, .0002], (.76, .68, .55), 4)
    p, f, c = b.out()
    phase = TAU*pose/24 if pose < 24 else 0.
    p[:, 1] += .148*ease((.04-p[:, 0])/.8)*np.sin(phase+4*p[:, 0])
    if pose >= 24:
        # Turn the head towards the subject before leaving.
        turn = .75*ease((p[:, 0]-.21)/.4)*np.sin((pose-24)*np.pi/12)
        x, y = p[:, 0]-.39, p[:, 1].copy()
        p[:, 0] = .39+x*np.cos(turn)-y*np.sin(turn)
        p[:, 1] = x*np.sin(turn)+y*np.cos(turn)
    return p, f, c


def paths(w, amount, rng):
    centre, span, a = focus(w)
    t = w.t
    look = rng.uniform(1.6, 3.8)
    u = t-look
    along = .21*u+.93*np.maximum(0, u-1.)**1.25
    away = span+2.35+.27*np.sin(t)+.32*np.maximum(0, u)
    x, y = centre[:2]
    z = centre[2]+.16*np.sin(1.37*t)
    p = np.c_[x+away*np.cos(a)-along*np.sin(a), y+away*np.sin(a)+along*np.cos(a), z]
    if in_water(w, p, .81):
        track = swim(p, w.fps, 1.4, 0., .18*np.sin(t))
        beats = .17*np.minimum(0., u+1.) + .97*np.maximum(0., u-1.)**1.25
        track.pose = np.where(abs(u) < 1., 24+np.rint(6*(u+1)), (24*beats).astype(int) % 24).astype(int)
        yield track


KIND = MarineKind("seal", "Harbour seal", lambda w: w.sea and "mackerel" in w.extra,
                  paths, shape, .81, 11., 1.5)
