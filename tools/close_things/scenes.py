"""1034a - two places to see the things in: a terrace behind a house, and the dash of a truck's cab. Only a stage: plain shapes with good
surfaces, made to a truth of size, never part of a thing. Metres here, mm inside the pieces, as everywhere in this folder."""
import math

import bpy
import numpy as np

import kit as K
import looks as L
import stage as S


def room(floor="wood_floor", size=1.6, sky="brown_photostudio_02", turn=20, light=.9):
    """A plain floor or table top with window light from one side: for the pictures from a photo's own camera."""
    S.sky(sky, light, turn)
    if floor == "white":
        S.flat(L.plastic("pale board", (.72, .70, .68), .55, grain=.8, depth=.01, dust=.15), 6, 6, (0, 0, 0), name="floor")
    else:
        S.flat(S.ground_look(floor, size, bump=.6), 6, 6, (0, 0, 0), name="floor")
    S.lamp((-1.6, 1.2, 2.2), (0, 0, 0), 60, .9, (1, .95, .88), "AREA")


def terrace(sun=2.6, fence=True, sky="residential_garden", turn=40, seed=3):
    """Paving of concrete stones, a board fence 1.8 m high behind it, a strip of gravel between, an afternoon sun."""
    S.sky(sky, .85, turn)
    S.flat(S.ground_look("concrete_pavers_02", 2., bump=.45), 14, 9, (0, -2.6, 0), name="paving")
    S.flat(S.ground_look("gravel_floor_02", 1.4, bump=1., tint=(.62, .59, .54)), 14, 1.2, (0, 2.25, .004), name="gravel strip")
    S.lamp((-3.6, -3.4, 4.6), (0, 0, 0), sun, .55, (1, .93, .82), "SUN")
    if not fence:
        return
    K.begin("fence")
    rng = np.random.default_rng(seed)
    wood = L.wood("fence wood", (.25, .215, .175), (.13, .105, .082), ring=4.5, oil=.03, grey=.75, pore=1., soil=.15)
    dark = L.wood("fence post", (.24, .175, .11), (.12, .08, .05), ring=7, oil=.05, grey=.4, soil=.6)
    steel = L.zinc("fence nails")
    boards, nails = [], []
    for bay in range(-3, 3):
        x0 = bay * 1800. + 300
        K.add("post", K.block(68, 68, 1960, 3).move(x0, 2020, 960).shift((bay + 4) * 97), dark, smooth=30)
        for i in range(12):
            z = 70 + i * 148 + rng.normal(0, 1.5)
            b = K.block(1796, 17, 141, 2.5).turn("Y", rng.normal(0, .12)).move(x0 + 900, 1978 + rng.normal(0, 1.5), z + 70).shift((bay + 4) * 613 + i * 61)
            boards.append(b)
            for x in (x0 + 26, x0 + 1774):
                for dz in (32, 108):
                    nails.append(K.lathe([(0, 1.2), (3.4, .7), (4, 0)], 10).at(K.look((0, -1, 0), (x + rng.normal(0, 2), 1968, z + dz))))
    K.add("fence boards", K.join(boards), wood, smooth=30)
    K.add("fence nails", K.join(nails), steel)


DASH_TOP, DASH_LIP = 0., 172.          # the shelf the radio stands on is at 0; its front face is this high


def dash(sky="suburban_parking_area", turn=100, light=1., sun=5.):
    """A truck's dash: a grained shelf, a padded edge, the face below it, the windscreen's foot, one pillar, the roof."""
    S.sky(sky, light, turn)
    if sun:                     # the sun through the side window, low
        S.lamp((-2.6, -1.1, 1.15), (.3, 0, .05), sun, .55, (1, .92, .80), "SUN")
        S.lamp((.2, -1.7, .85), (.2, 0, 0), 9, 1.1, (1, .97, .93))
    K.begin("dash")
    grain = L.plastic("dash skin", (.030, .031, .033), .56, grain=.95, depth=.07, shine=.05, dust=.16)
    lower = L.plastic("dash lower", (.075, .073, .070), .55, grain=.9, depth=.06, shine=.25, dust=.4)
    black = L.rubber("screen rubber", dust=.5)
    # the skin as one line from the seat side to the screen: (y, z)
    line = K.fillet([(-90, -430), (-150, -176), (-262, -150), (-262, -10), (-236, 4), (-200, 0), (630, 0), (770, 30)], [0, 26, 14, 16, 20, 60, 90, 0], 5)
    e = K.even(line, 190)
    xs = np.linspace(-1100, 1150, 60)
    v = np.stack((np.broadcast_to(xs[:, None], (60, 190)), np.broadcast_to(e[:, 0], (60, 190)), np.broadcast_to(e[:, 1], (60, 190))), -1).reshape(-1, 3)
    v[:, 1] += 45 * (v[:, 0] / 1100) ** 2 * np.clip(1 - (v[:, 1] + 200) / 600, 0, 1)
    f = [(i * 190 + j, (i + 1) * 190 + j, (i + 1) * 190 + j + 1, i * 190 + j + 1) for i in range(59) for j in range(189)]
    g = K.Geo(v, f)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]
    g.r = np.c_[v[:, 0], np.tile(s, 60), np.zeros(len(v))]
    K.add("dash", g, grain, smooth=50)
    # the seam of the padded edge, a glove box, two air vents in the face
    y = lambda x, a: a + 45 * (x / 1100) ** 2
    for z0 in (-40,):
        p = np.array([(x, y(x, -263.2), z0) for x in np.arange(-1000, 1100, 6.)])
        K.add("dash thread", K.stitches(p, np.tile((0, -1., 0), (len(p), 1)), 5.5, 4.2, .45, .1, 4), L.thread("dash thread", (.16, .155, .15)), smooth=60)
    for x in (-330., 560.):
        K.add("vent frame", K.plate([K.loop([(-88, -31), (88, -31), (88, 31), (-88, 31)], 9), K.loop([(-79, -23), (79, -23), (79, 23), (-79, 23)], 5)[::-1]], 9, 1.6).turn("X", 90).move(x, y(x, -264), -98), black, smooth=40)
        for i in range(6):
            K.add("vent blade", K.block(158, 15, 1.8, .7).turn("X", 24).move(x, y(x, -262), -78 - i * 8.2), black)
    # the foot of the windscreen: slots that blow at the glass
    for i in range(34):
        x = -1000 + i * 62
        K.add("defrost slot", K.block(46, 7, 1.4, .6).turn("X", 9).move(x, 672, 7.5), black)
    K.add("screen foot", K.sweep(np.array([(x, 770, 34) for x in (-1150, 0, 1150)]), K.rect(26, 18, 5), up=(0, 0, 1)), black, smooth=50)
    K.add("pillar", K.sweep(np.array([(1090, 720, -40), (1040, 630, 420), (960, 480, 980)]), K.rect(74, 118, 24), up=(0, 1, 0)), lower, smooth=50)
    # the roof and the back of the cab keep the sky's light to the windows
    for g in (K.block(2300, 1700, 20).move(0, -760, 960), K.block(2300, 20, 1500).move(0, -1900, 300)):
        K.add("cab lining", g, L.plastic("lining", (.36, .35, .33), .8, depth=0, dust=.2), smooth=30)
    K.add("dash foot", K.block(2300, 40, 900).move(0, -40, -880), lower)
