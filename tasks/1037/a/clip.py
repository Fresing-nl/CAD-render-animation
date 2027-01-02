"""1037a review film. PYTHONPATH=. ~/venv/bin/python tasks/1037/a/clip.py <work> [film]
CPU illustration from the actual core fields, 0597 and 0838 public hulls, orthographic camera.
"""
from functools import lru_cache
import math
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fresing_render.core import wake as W, wake_fast as F, wash, vessel_work as V

HERE = Path(__file__).resolve().parent
FPS = 15
BOAT = F.guess(4.5, 1.4, .45)
# heading, duration, time scale, still, reference, credit, cue
SHOTS = [
    ('Ease off over 10 seconds', 14, 1, 8, 'RHI5', 'Rhk111   /   CC BY-SA 4.0', 'The bow drops gently. The old\nridges keep spreading out.'),
    ('Shut the throttle', 10, 1, 6, 'RHI24', 'Rhk111   /   CC BY-SA 4.0', 'Follow the crest from the stern\nuntil it clears the bow.'),
    ('Full astern', 10, 1, 6, 'Man21', 'Privatemusings   /   CC BY 3.0', 'The screws throw water forward.\nWatch both sides of the hull.'),
    ('A three-minute stop', 10, 20, 72, '0327', 'Helsingborgs Stad / Stefan Siwersson\nCC BY 3.0', 'The bow wave dwindles. The ship\ncoasts for over half a kilometre.'),
    ('Power on in a bend', 12, 1, 7, 'Yam43', 'Untitled   /   Free use', 'She crosses her earlier waves.\nThe old foam stays in the bend.'),
]


@lru_cache(None)
def mesh(ship):
    from fresing_render.demo_model import geom
    from fresing_render.importer import step_reader as sr
    sys.path.extend([str(HERE.parents[1] / '0597/wake'), str(HERE.parents[1] / '0838')])
    import make_boat, make_ships
    root, sizes = make_ships.build('coaster') if ship else make_boat.build('rib')
    triangles, colours = [], []
    for part, _, mat, *_ in geom.walk(root)[1:]:
        pos, normal, tri, *_ = sr._mesh_shape(sr._occ(), part.shape, .01, .3)
        pos = pos @ mat[:3, :3].T + mat[:3, 3] * .001
        pos[:, 0] -= sizes['L']/2
        triangles.extend(pos[tri])
        colours.extend(np.clip((.7 + .35 * (normal[tri].mean(1) @ [-.3, -.55, .8]))[:, None] *
                               (np.array(part.color)*244 + 9), 0, 255).astype('uint8'))
    return np.array(triangles), np.array(colours)


@lru_cache(1)
def case(i):
    ship = i == 3
    h = W.Hull(90., 7.) if ship else W.Hull(9., 1.4)
    t = np.arange(0., 205. if ship else 16., .05)
    start, end = [(1., 11.), (2., 3.5), (2., 3.3), (10., 190.), (2., 4.)][i]
    kn = np.interp(t, [start, end], [12. if ship else 26., 0.])
    if i == 4:
        kn += np.interp(t, [5.4, 9.5], [0., 25.])
    u = kn * W.KNOT
    psi = .95 * W.smoothstep(.5, 4., t) if i == 4 else t * 0.
    x, y = [W._summed(u * fn(psi), t) for fn in (np.cos, np.sin)]
    tr = W.track(t, x, y, psi, u, 0*t)
    moves = None
    if i == 2:
        load = np.interp(t, [1.9, 2.2, 4.5, 5.], [0., 1., 1., 0.])
        moves = wash.moves(t, [V.Command(k, [a], [0.]) for k, a in zip(kn, load)], pose=(x, y, psi))
        moves.seen = 1.-W.narrow(u, h)
    return h, tr, W.passages(tr, h), moves


def water(i, t, w=432, h=266):
    hull, tr, p, moves = case(i)
    ship = i == 3
    cx, cy, angle = [np.interp(t, tr.t, a) for a in (tr.x, tr.y, tr.psi)]
    kn, b = p.knots_at(t), hull.hb
    # Fixed world direction through the bend.
    ca, sa = np.cos(.33), np.sin(.33)
    elev = .77
    step = (330 if ship else 45.) / w
    vv, uu = np.mgrid[:h, :w]
    u, v = (uu-.56*w)*step, (.51*h-vv)*step/elev
    x, y = cx+u*ca+v*sa, cy+v*ca-u*sa
    co, si = np.cos(angle), np.sin(angle)
    fore, side = (x-cx)*co+(y-cy)*si, (y-cy)*co-(x-cx)*si
    # Surface detail stays in the water frame as the camera travels.
    scale = b if not ship else 3.2
    a, d = x/scale, y/scale
    a, d = a+.16*np.sin(1.7*d+a), d+.12*np.sin(1.5*a-1.6*d)
    rng = np.random.default_rng(39)
    def noise(scale, size):
        total = np.zeros_like(x)
        for k in range(size):
            f = rng.uniform(.5, 1.5)*scale
            direction = rng.uniform(0, 6.28)
            total += np.sin(f*np.cos(direction)*a + f*np.sin(direction)*d + rng.random()*6)
        return total/np.sqrt(size*.5)
    grain, cloud = noise(26, 10), noise(6, 11)
    chop = noise(2, 6)
    f = W.fields(p, x, y, t, hull, wob=b*(.13*cloud+.05*grain))
    z = f['kelvin'] + f['bow']
    if not ship:
        # Keep the foam irregular where it meets clean water.
        f['outer'] *= np.clip(.92 + .28*chop + .14*cloud, 0., 1.4)
    white = np.maximum(.44*f['foam']-f['late'], .55*f['outer'])
    if ship:
        white = np.maximum(white, .52*f['threads']+.32*f['rows'])
        lift = trim = 0.
    else:
        pose = F.running(BOAT, kn)
        heave, pitch = W.release.ride(tr, p.groups, hull, t)
        lift, trim = F.rise_at(BOAT, pose, 0.)+heave, pose.trim+pitch
        aft = -fore-4.5
        dz, rooster, bare = F.shape(aft, side, F.hollow(BOAT, kn))
        z += dz
        white = np.maximum(rooster, np.maximum((.78 if i == 4 else .54)*f['outer'], (.4+.46*min(kn/26.,1.))*f['foam']*W.middle(side, aft, hull)*(1.-bare)))
    if moves:
        pts = [wash.points(moves, wash.Stream(0, -4.6, q*.55, .48, .27), [t])[0] for q in (-1, 1)]
        jets = wash.water(x, y, pts, wob=.4*cloud+.2*grain)
        white = np.maximum(jets['white'], white)
        f['bubbles'] = np.maximum(f['bubbles'], jets['milky']*np.clip(.85+.26*cloud+.16*grain, 0., 1.))
        z += b*.018*jets['white']*cloud
    z += scale*(.007*np.sin(2*a+3*d-1.6*t+chop)+.005*np.cos(.9*a-5*d-2.1*t+chop)+.003*cloud+.0015*grain)
    grad, cross = np.gradient(z, step)
    light = .82*np.tanh(2.9*grad-2.1*cross+.045*grain+.04*cloud)
    light += .035*chop
    glitter = np.maximum(light, 0.)**3
    base = np.array([35., 94., 111.]) + np.linspace(27., -18., h)[:, None, None]
    rgb = base + light[..., None]*[56, 75, 91] + glitter[..., None]*[123, 92, 75]
    rgb += f['bubbles'][..., None]*[17, 58, 55]
    white = np.clip(white*1.08 + (.18*grain+.17*cloud+.12*chop)*np.minimum(3*white, 1.), 0, 1)
    if ship:
        rim = np.exp(-((np.abs(side)-b*np.minimum(1., np.sqrt(np.maximum(0., (45.-fore)/20.))))/(.09*b))**2)
        white += .36*rim*W.smoothstep(18., 36., fore)*min(kn/8, 1.)*(fore<45.)
    rgb += white[..., None]*(np.array([230., 246., 243.])-rgb)
    shadow = np.exp(-((fore-1*b)/(.38*hull.length))**6-((side-.5*b)/b)**4)
    rgb *= (1.-.55*shadow[...,None])
    yy = np.clip(vv+np.rint(.64*z/step).astype(int), 0, h-1)
    im = Image.fromarray(np.uint8(np.clip(rgb[yy, uu], 0, 255))).resize((w*2, h*2), Image.Resampling.BICUBIC)
    dr = ImageDraw.Draw(im)
    tri, colour = mesh(ship)
    X, Y, Z = tri.transpose(2, 0, 1)
    zt = np.maximum(Z*np.cos(trim)+X*np.sin(trim)+lift, 0.)
    right = X*np.cos(trim)-Z*np.sin(trim)
    ux, vy = right*co-Y*si, Y*co+right*si
    along, away = ux*ca-vy*sa, vy*ca+ux*sa
    screen = np.stack([.56*w+along/step, .51*h-(away*elev+.64*zt)/step],2)*2
    for j in np.argsort((zt*elev-.64*away).mean(1)):
        if zt[j].max() > 0.:
            dr.polygon([tuple(pt) for pt in screen[j]], tuple(colour[j]))
    return im.resize((800, 492), Image.Resampling.LANCZOS)


def font(size, bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/open-sans/OpenSans-'+('Bold' if bold else 'Regular')+'.ttf', size)


def frame(i, t):
    title, duration, scale, at, still, credit, cue = SHOTS[i]
    im = Image.new('RGB', (1152, 648), '#102431')
    dr = ImageDraw.Draw(im)
    def line(x, y, text, n=18, col='#f3f5ef', bold=False):
        dr.multiline_text((x, y), text, font=font(n, bold), fill=col, spacing=7)
    mint = '#73dfcd'
    line(22, 14, f'0{i+1}   /   05      THE WAKE', 15, mint, True)
    line(20, 36, title, 30, bold=True)
    im.paste(water(i, t), (20, 92))
    line(841, 94, 'FILM STILL', 14, mint, True)
    ref = Image.open(HERE/(still+'.jpg'))
    ref.thumbnail((290, 190))
    im.paste(ref, (842, 127))
    line(842, 331, credit, 13)
    line(842, 403, 'WATCH THE WATER', 14, mint, True)
    line(842, 433, cue, 16)
    kn = case(i)[2].knots_at(t)
    line(842, 545, f'{kn:.1f} kn    /    {t:.1f} s', 23, mint, True)
    line(21, 603, ('90 m coaster     /     20× speed' if i == 3 else '9 m planing boat     /     Real time'), 16, bold=True)
    line(842, 605, 'Core simulation   /   CPU preview', 15)
    dr.rectangle((20, 583, 20+800*t/(duration*scale), 586), mint)
    return im


def render(job):
    i, j, path = job
    frame(i, j/FPS*SHOTS[i][2]).save(path, quality=94)


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True, parents=True)
    if 'film' in sys.argv:
        import multiprocessing as mp
        jobs = [(i, j) for i, shot in enumerate(SHOTS) for j in range(shot[1]*FPS)]
        with mp.get_context('spawn').Pool(3) as pool:
            pool.map(render, [(i, j, out/f'{k:04d}.jpg') for k, (i, j) in enumerate(jobs)], 15)
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', str(out/'%04d.jpg'),
                        '-pix_fmt', 'yuv420p', '-vcodec', 'libx264', '-crf', '22', '-movflags', '+faststart',
                        str(HERE/'slowing.mp4')], check=True)
    else:
        for i, shot in enumerate(SHOTS):
            frame(i, shot[3]).save(out/f'view{i}.jpg', quality=92)
