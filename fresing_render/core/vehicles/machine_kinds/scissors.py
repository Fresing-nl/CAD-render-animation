"""Scissor lifts and mast lifts (task 0891d): for floors, an old one, for rough ground, and the small one with a mast. Sizes: ``tasks/0891/REF-scissors.md``.

A size class says where its scissor sits (``xf``, ``z0`` = the lowest pins; ``reach`` = from pin to pin; ``aw`` = over the outer arms) and how it is built
(``pitch`` from row to row when it is down, ``over`` = the floor over the top row, ``deep`` x ``thick`` = an arm's tube, ``pin``, ``roll``, ``ram``: radii)."""
from __future__ import annotations

from ..machine_frame import Klass, Machine, Mount, Plan


def e(lift, wheelbase, width, rear, nose, r, tw, z0, pitch, over, deep, xf, arm, aw, deck, deck_w, **more):
    return {"lift": lift, "wheelbase": wheelbase, "width": width, "top": round(z0 + .042, 3), "rear": rear, "nose": nose, "r1": r, "w1": tw, "r2": r, "w2": tw, "z0": z0, "pitch": pitch, "over": over, "deep": deep, "xf": xf, "reach": arm, "aw": aw,
            "deck": deck, "deck_w": deck_w, "slide": .91, "thick": .058, "pin": .0155, "roll": .030, "ram": .042, "cable": .0085, "clear_z": .10, "apron": .467, "rim": .611, "deep_z": .392, "yoke": .465, "ladder": 0.0, "guard": .080, **more}


WIDE = dict(pin=.019, roll=.038, ram=.052, apron=.480, rim=.632, deep_z=.405, yoke=.478, ladder=.150, ladder_z=1.06, clear_z=.095, guard=.076)
ELECTRIC = (Klass("6", "0.23 t, 5.6 m", .23, e(5.64, 1.55, .81, -1.722, .158, .155, .114, .5695, .0905, .050, .080, .112, 1.80, .660, 1.88, .78), 4),
            Klass("8", "0.45 t, 7.9 m", .45, e(7.92, 1.85, 1.17, -2.22, .190, .190, .130, .588, .1237, .077, .110, .135, 2.13, .960, 2.26, 1.15, **WIDE), 3),
            Klass("10", "0.32 t, 9.8 m", .32, e(9.75, 1.85, 1.17, -2.22, .190, .190, .130, .588, .1250, .077, .110, .135, 2.13, .960, 2.26, 1.15, **WIDE), 3),
            Klass("12", "0.35 t, 11.8 m", .35, e(11.75, 1.85, 1.19, -2.29, .190, .190, .130, .588, .1275, .077, .110, .135, 2.13, .980, 2.26, 1.16, **WIDE), 2))

OLD = (Klass("8", "0.45 t, 7.9 m, about 1990", .45, e(7.92, 1.73, 1.22, -2.155, .195, .165, .120, .487, .1150, .073, .100, .135, 2.02, .900, 2.21, 1.12, **{**WIDE, "pin": .0175, "apron": .413, "rim": .533, "deep_z": .325, "yoke": .410, "clear_z": .125, "ladder": .115, "ladder_z": .98, "roll": .034, "ram": .050})),)
del OLD[0].n["guard"]                                                  # no plates came down in those days


def slab(g) -> Plan:
    """The electric ones: the scissor over the whole length, all of the body under it."""
    more = g.wheelbase - g.usual[0]                                    # a longer one grows at the rear, its arms with it
    rear = round(g.rear - more, 4)
    flap = (round(-g.wheelbase + .3, 3), -.3, g.width / 2, g.clear_z, g.apron)
    return Plan(rear, g.nose, g.clear_z, g.apron, g.rim, (-g.wheelbase / 2, 0.0), (g.reach, g.width), (g.xf, 0.0, g.z0), round(g.aw + g.width - g.usual[1], 4), round(g.xf - g.reach - more, 4), flap=flap,
                mounts={"back": Mount((rear + g.ladder - .002, 0.0, g.apron), (-1, 0, 0), g.width * .3)}, look=g.look, solids=((rear, g.nose, g.width / 2, g.clear_z, g.rim, False),))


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
    Machine("scissor_old", "Scissor lift, old", None, sizes=OLD, plan=styled("scissor_old", OLD, slab), steers=("front",), tyres=("solid",), has={"body": ("scissor_old_tub",), "run": ("scissor_old_run",), "arm": ("scissor_old",)}, usual={"size": "8", "things": ()}, colour="RAL 1034",
            about="A scissor lift as they were about 1990: square boxes, square tube, chains and switches.", often=.6, starts={"scissor_old_8m": ("Scissor lift, about 1990, 8 m", {})}, **LIFT),)
