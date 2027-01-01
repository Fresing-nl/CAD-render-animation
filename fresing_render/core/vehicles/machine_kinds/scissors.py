"""Scissor lifts and mast lifts (task 0891d): for floors, an old one, for rough ground, and the small one with a mast. Sizes: ``tasks/0891/REF-scissors.md``.

A size class says where its scissor sits (``xf``, ``z0`` = the lowest pins; ``reach`` = from pin to pin; ``aw`` = over the outer arms) and how it is built
(``pitch`` from row to row when it is down, ``over`` = the floor over the top row, ``deep`` x ``thick`` = an arm's tube, ``pin``, ``roll``, ``ram``: radii)."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


def e(lift, wheelbase, width, rear, nose, r, tw, z0, pitch, over, deep, xf, arm, aw, deck, deck_w, **more):
    return {"lift": lift, "wheelbase": wheelbase, "width": width, "top": round(z0 + .042, 3), "rear": rear, "nose": nose, "r1": r, "w1": tw, "r2": r, "w2": tw, "z0": z0, "pitch": pitch, "over": over, "deep": deep, "xf": xf, "reach": arm, "aw": aw,
            "deck": deck, "deck_w": deck_w, "slide": .91, "thick": .058, "pin": .0155, "roll": .030, "ram": .042, "cable": .0085, "clear_z": .10, "apron": .467, "rim": .611, "deep_z": .392, "yoke": .465, "ladder": 0.0, "guard": .080, **more}


WIDE = dict(pin=.019, roll=.038, ram=.052, apron=.480, rim=.632, deep_z=.405, yoke=.478, ladder=.150, ladder_z=1.06, clear_z=.095, guard=.076)
ELECTRIC = (Klass("6", "0.23 t, 5.6 m", .23, e(5.64, 1.55, .81, -1.722, .158, .155, .114, .5695, .0905, .050, .080, .112, 1.80, .660, 1.88, .78, roll=.026), 4),
            Klass("8", "0.45 t, 7.9 m", .45, e(7.92, 1.85, 1.17, -2.22, .190, .190, .130, .588, .1237, .077, .110, .135, 2.13, .960, 2.26, 1.15, **WIDE), 3),
            Klass("10", "0.32 t, 9.8 m", .32, e(9.75, 1.85, 1.17, -2.22, .190, .190, .130, .588, .1250, .077, .110, .135, 2.13, .960, 2.26, 1.15, **WIDE), 3),
            Klass("12", "0.35 t, 11.8 m", .35, e(11.75, 1.85, 1.19, -2.29, .190, .190, .130, .588, .1275, .077, .110, .135, 2.13, .980, 2.26, 1.16, **WIDE), 2))

OLD = (Klass("8", "0.45 t, 7.9 m, about 1990", .45, e(7.92, 1.73, 1.22, -2.155, .195, .165, .120, .487, .1150, .073, .100, .135, 2.02, .900, 2.21, 1.12, **{**WIDE, "pin": .0175, "apron": .413, "rim": .533, "deep_z": .325, "yoke": .4295, "clear_z": .125, "ladder": .115, "ladder_z": .98, "roll": .034, "ram": .050})),)
del OLD[0].n["guard"]                                                  # no plates came down in those days



def ro(lift, pitch, **more):
    return e(lift, 2.84, 2.36, -3.30, .490, .42, .30, .792, pitch, .112, .200, .387, 3.545, 1.150, 3.80, 1.83, slide=1.52, slide_rear=1.22, thick=.090, pin=.032, roll=.055, ram=.068, cable=.011, clear_z=.40, apron=.520, rim=.865, deep_z=.520, **more)


ROUGH = (Klass("10", "0.68 t, 10 m", .68, ro(10.06, .2155), 3), Klass("13", "0.57 t, 13 m", .57, ro(13.11, .2240), 3), Klass("16", "0.45 t, 16 m", .45, ro(16.15, .2232, drive_up=9.14), 2))



def ma(lift, high, width):
    """A mast lift: ``mast`` = how high it is when it is down; the scissor's numbers do not count for it."""
    return e(lift, 1.082, width, -1.208, .130, .125, .078, .410, .0625, 0.0, 0.0, -.83, .3, .30, .89, width - .05, slide=.51, mast=high, rim=.352, apron=.292, clear_z=.066, yoke=.352, guard=.043)


MAST = (Klass("4", "0.23 t, 4.5 m", .227, ma(4.47, 1.78, .75), 3), Klass("6", "0.16 t, 6 m", .159, ma(6.02, 1.98, .80), 3))


def slab(g) -> Plan:
    """The electric ones: the scissor over the whole length, all of the body under it."""
    more = g.wheelbase - g.usual[0]                                    # a longer one grows at the rear, its arms with it
    rear = round(g.rear - more, 4)
    flap = (round(-g.wheelbase + .3, 3), -.3, g.width / 2, g.clear_z, g.apron)
    return Plan(rear, g.nose, g.clear_z, g.apron, g.rim, (-g.wheelbase / 2, 0.0), (g.reach, g.width), (g.xf, 0.0, g.z0), round(g.aw + g.width - g.usual[1], 4), round(g.xf - g.reach - more, 4), flap=flap,
                mounts={"back": Mount((rear + g.ladder - .002, 0.0, g.apron), (-1, 0, 0), g.width * .3)}, look=g.look, solids=((rear, g.nose, g.width / 2, g.clear_z, g.rim, False),))


def rough(g) -> Plan:
    """The ones for rough ground: a frame over the axles, legs before and behind it."""
    more = g.wheelbase - g.usual[0]
    rear = round(g.rear - more, 4)
    a, b = g.nose + .070, rear
    less = min(0.0, g.width - g.usual[1])                              # a narrower one has its arms closer together: the wheels need their room beside the frame
    return Plan(rear, g.nose, g.clear_z, g.apron, g.rim, (-g.wheelbase / 2, 0.0), (g.reach, g.width), (g.xf, 0.0, g.z0), round(g.aw + less, 4), round(g.xf - g.reach - more, 4), flap=(round(-g.wheelbase + .9, 3), -.6, g.width / 2 - .195, g.clear_z, 1.31),
                legs=((a + .02, a + .36), (b - .36, b - .02)), leg_z=.455, mounts={"back": Mount((rear - .032, 0.0, 1.0), (-1, 0, 0), .3)}, look=g.look,
                solids=((rear, g.nose, .65 + less / 2, g.clear_z, g.rim, False), (-g.wheelbase / 2 - .47, -g.wheelbase / 2 + .85, g.width / 2 - .19, g.clear_z, 1.31, False)))


def mast(g) -> Plan:
    """The one with a mast: a base between four small wheels, the mast and the batteries' cover on its rear end."""
    rear = round(g.rear - g.wheelbase + g.usual[0], 4)
    half = g.width / 2 - .030
    return Plan(rear, g.nose, g.clear_z, g.apron, g.rim, (-g.wheelbase / 2 + .3, 0.0), (.8, g.width), (rear + .378, 0.0, .356), .30, g.nose, flap=(rear + .04, rear + .30, half, .6, 1.0), mounts={"back": Mount((rear - .012, 0.0, .75), (-1, 0, 0), .12)}, look=g.look,
                solids=((rear, g.nose, half, .11, g.rim, False), (rear, rear + .33, half, g.rim, 1.22, False)))


def styled(look, sizes, plan):
    """The plan of one look; ``g.usual`` = the wheelbase and width of its size class, ``g.look`` = which modules draw it."""
    usual = {k.id: (k.n["wheelbase"], k.n["width"]) for k in sizes}

    def fn(g):
        g.look, g.usual = look, usual[g.id]
        return plan(g)
    return fn


LIFT = dict(kind=("scissor", "Scissor lift"), gives=())
MODULES = (
    Machine("scissor", "Scissor lift", None, sizes=ELECTRIC, plan=styled("scissor_slab", ELECTRIC, slab), steers=("front",), tyres=("solid",), version=2, has={"body": ("scissor_tub",), "run": ("scissor_run",), "arm": ("scissor",)}, usual={"size": "6", "things": ()}, colour="RAL 5015",
            about="A platform that goes straight up, for floors: electric, on tyres that leave no marks.", often=2.0, starts={"scissor_6m": ("Scissor lift, 5.6 m, narrow", {}), "scissor_10m": ("Scissor lift, 9.8 m", dict(size="10", paint={"scheme": "one", "c1": "RAL 2004"}))}, **LIFT),
    Machine("scissor_old", "Scissor lift, old", None, sizes=OLD, plan=styled("scissor_old", OLD, slab), steers=("front",), tyres=("solid",), has={"body": ("scissor_old_tub",), "run": ("scissor_old_run",), "arm": ("scissor_old",)}, usual={"size": "8", "things": ()}, colour="RAL 1003",
            about="A scissor lift as they were about 1990: square boxes, square tube, chains and switches.", often=.6, starts={"scissor_old_8m": ("Scissor lift, about 1990, 8 m", {})}, **LIFT),
    Machine("scissor_rough", "Scissor lift, rough ground", None, sizes=ROUGH, plan=styled("scissor_rough", ROUGH, rough), steers=("front",), tyres=("foam",), has={"body": ("scissor_rough_frame",), "run": ("scissor_rough_run",), "arm": ("scissor_rough",), "legs": ("scissor_legs", "")}, usual={"size": "13", "things": ()}, colour="RAL 1028",
            about="A wide scissor lift with a diesel and four legs, for building sites.", often=1.2, starts={"scissor_rough_13m": ("Scissor lift, rough ground, 13 m", {}), "scissor_rough_16m": ("Scissor lift, rough ground, 16 m", dict(size="16", paint={"scheme": "one", "c1": "RAL 5015"}))}, **LIFT),
    Machine("mast_lift", "Mast lift", None, sizes=MAST, plan=styled("mast_lift", MAST, mast), steers=("front",), tyres=("solid",), has={"body": ("mast_lift_base",), "run": ("mast_lift_run",), "arm": ("mast_lift",)}, usual={"size": "6", "things": ()}, colour="RAL 3020", kind=("scissor", "Scissor lift"), gives=(),
            about="A small platform on a mast that comes out of itself, for one person in a shop or a store.", often=1.2, starts={"mast_6m": ("Mast lift, 6 m", {})}))
