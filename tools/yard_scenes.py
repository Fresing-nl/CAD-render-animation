"""A quay, an offshore base and an industrial yard put together by hand from the yard's things (task 1015d; ``yard_pictures.py`` renders them)."""

from __future__ import annotations

import math
import random

import bmesh
import bpy

from fresing_render.blender import yard_things as T
from fresing_render.core import yard_things as Y
from yard_pictures import camera, ground

COUNT = [0]
GREY = [False]                           # a grey picture leaves out the marks: they are only a look


def person(s, x, y, turn, look=0, pose="STANDING", height=1.78) -> None:
    from fresing_render.blender import props_scale
    from fresing_render.core import props_detail
    st = {**props_detail.PERSON_DEFAULTS, "look": look, "pose": pose, "height": height}
    me = props_scale.make_mesh("PERSON", "Person", st)
    bm = bmesh.new()
    bm.from_mesh(me)
    lod = bm.faces.layers.int["fr_lod"]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[lod] == 2], context="FACES")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Person", me)
    ob.location, ob.rotation_euler = (x, y, 0), (0, 0, math.radians(turn))
    s.collection.objects.link(ob)


class Place:
    """Asks for things one by one and puts them all down in one go (``add_many``), as a program that places thousands would."""

    def __init__(self, s, wear: float):
        self.s, self.wear, self.rows, self.rnd = s, wear, [], random.Random(5)

    def __call__(self, id_, x, y, turn=0.0, z=0.0, wear=None, **kw):
        n = kw.pop("number", len(self.rows) + 1)
        w = self.wear * self.rnd.uniform(.6, 1.4) if wear is None else wear
        a = Y.ask(id_, wear=round(min(w, 1), 2), number=n, **kw)
        self.rows.append((a, (x, y, z), turn))

    def done(self) -> None:
        COUNT[0] = len(self.rows)
        if GREY[0]:
            self.rows = [r for r in self.rows if not Y.things()[r[0]["thing"]].flat]
        ob = T.add_many(self.s, self.rows, "Yard")
        near = sum(Y.draw(a, "near").triangles for a, _, _ in self.rows)
        print(f"{len(self.rows)} things in one object, {near} triangles if all were near")
        del ob


def slab(s, look, x0, x1, y0, y1, z0, z1, name) -> None:
    """A block of ground with its sides: the quay's edge."""
    ob = ground(s, look, 1.0, 0, name=name)
    me = ob.data
    mat = me.materials[0]
    me.clear_geometry()
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    me.from_pydata(v, [], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    me.uv_layers.new(name="UVMap")
    if not me.materials:
        me.materials.append(mat)


def quay(s) -> None:
    ground(s, "water", 1400, -2.4, name="Water")
    slab(s, "concrete", -90, 160, -140, -.6, -4, 0, "Quay")
    slab(s, "concrete", -90, 160, -.6, 0, -4, .02, "Coping")
    p = Place(s, .5)
    for i in range(-2, 9):                                             # the edge
        p("bollard", i * 9 + 2, -1.0, 90 if i % 2 else 0, kind="kidney", colour="yellow", number=1)
        if i % 2 == 0:
            p("quay_ladder", i * 9 + 6.5, -.15, colour="yellow", number=0)
        if i % 3 == 0:
            p("lifebuoy_post", i * 9 + 7.8, -1.5, 180)
    p("mooring_rope", 3.4, -1.55, 20, colour="orange", number=1)
    p("mooring_rope", 5.6, -2.2, -30, laid="loops", colour="green")
    p("fishing_net", 3.6, -5.0, 40)
    p("crab_pots", 6.0, -6.6, 70, count=10)
    p("crab_pots", 7.6, -5.4, 60, count=6, kind="round")
    p("fish_boxes", 1.0, -2.75, 14, count=10)
    p("fish_boxes", 1.95, -2.9, 5, count=6)
    p("fish_boxes", 9.0, -4.9, -40, count=3)
    p("quay_fender", 11.4, -1.9, 0, kind="tyres")
    p("quay_fender", 13.6, -2.1, 6, kind="cylinder")
    p("quay_fender", 22.0, -2.6, 0, kind="air", size=(3.6, 1.8))
    p("shore_power", 10.2, -5.7, 180, colour="blue")
    p("supply_post", 13.2, -6.2, 170, kind="water")
    p("supply_post", 16.0, -6.4, 170, kind="fuel")
    p("hose_reel", 14.6, -6.3, 160, colour="red")
    p("capstan", 17.2, -1.9, 90, colour="green")
    p("chain_heap", 19.0, -5.2, 0, size=(1.8, 1.6, .5))
    p("anchor", 21.4, -6.0, 30, kind="stockless")
    p("anchor", 24.2, -5.4, -50, kind="stock")
    p("buoy", 27.0, -7.0, 20, kind="can")
    p("buoy", 29.8, -7.4, -20, kind="cone")
    p("quay_gangway", 32.0, -2.8, 0)
    p("office_box", 9.0, -11.6, 0, colour="white", number=1)
    p("sign", 5.8, -10.4, 0, kind="danger")
    p("picnic_table", 5.0, -12.4, 30)
    p("lamp_mast", 14.0, -11.5, 90)
    p("lamp_mast", 44.0, -11.5, 90)
    p("lamp_mast", 74.0, -11.5, 90)
    for k, x in enumerate((17.5, 24.0, 30.5, 37.0, 43.5)):
        for z in range(1 + (k * 7 + 1) % 3):
            p("container", x, -15.5, 0 if (k + z) % 3 else 180, z=2.591 * z, number=k * 5 + z * 2)
    p("hopper", 56, -8, 0, colour="blue")
    p("conveyor", 66, -10, 180, size=(18, 3, 7), load="running", colour="yellow")
    p("bulk_heap", 82, -13, 0, size=(20, 14, 5.5), what="gravel")
    p("grab", 50, -4.5, 10, colour="orange")
    p("barrier_arm", -6, -9, 90)
    p("jersey_barrier", 18.5, -9.6, 0, count=2)
    p("cone", 12.4, -3.8, 30, count=3)
    for x, y, w in ((.6, -4.6, 1.2), (5.2, -4.0, .8), (12.0, -4.6, 1.3), (18, -3.6, .6), (26, -4.2, 1.6)):
        p("oil_stain", x, y, x * 40, size=(w, w * .7))
    p("puddle", 1.6, -7.6, 14, size=(4.2, 1.7))
    p("puddle", 14.0, -7.4, -10, size=(5.8, 2.4))
    p("tyre_marks", 9, -8.6, 3, size=(20, 2.2))
    p("tyre_marks", 28, -9.0, -4, size=(16, 6), way="bend")
    for x in (1, 4, 8.5, 14, 19, 25, 31):
        p("weeds", x, -.62, 0, size=(1.8, .2, .14))
    p("weeds", 2.5, -7.5, 90, size=(3, .25, .15))
    p("strap", 6.2, -3.9, 30)
    p("cloth", 8.2, -2.0, 50, colour="blue")
    p("litter", 3.0, -3.7, 0)
    p("pallet_stack", 11.8, -8.7, 6, count=8)
    p("gas_rack", 11.4, -11.2, 0)
    p.done()
    person(s, 9.6, -3.0, 200, 1)
    person(s, 10.5, -3.4, 60, 2)
    person(s, 20.0, -8.0, 130, 0, "STANDING")
    camera(s, (-3.4, -6.2, 1.8), (11, -4.0, 1.2), 26)


def base(s) -> None:
    ground(s, "concrete", 400)
    p = Place(s, .45)
    p("reel", 1.8, 6.2, 90, size=(3.2, 2.4, 3.2), what="cable", load="full", colour="yellow", number=1)
    p("reel", 1.8, 10.6, 90, size=(3.2, 2.4, 3.2), what="wire", load="half", colour="white")
    p("reel", 2.0, 15.4, 90, size=(4.2, 2.6, 4.2), what="hose", load="full", colour="blue")
    p("cable_drum", -3.6, 3.3, 24, number=2)
    p("cable_drum", -5.0, 4.6, 80, number=1, size=(1.0, .7))
    p("pipe_rack", 14.5, 8.2, 8, size=(12, 2.4, 2.0), pipe=.27, colour="blue")
    p("pipe_rack", 15.2, 12.4, 8, size=(12, 2.4, 2.4), load="half", colour="blue", number=2)
    p("pipe_bundle", 8.6, 3.6, -6, size=(6, 1.3, .9), what="coated")
    p("lifting_basket", -9.6, 7.6, 12, colour="yellow", number=1)
    p("lifting_basket", -9.2, 10.4, 6, kind="skip", colour="orange")
    p("gas_quad", -5.6, 8.2, -10, colour="red")
    p("gas_quad", -4.1, 8.5, 6, colour="yellow")
    p("tank_container", -11, 15.5, 4, colour="blue")
    p("tank_container", -4, 16.4, 2, colour="grey")
    p("half_height", 9.8, 17.8, 3, load="goods", colour="green")
    p("sea_fastening", 3.6, 1.0, 14)
    p("grillage", 12.6, -.6, -10, colour="yellow")
    p("spreader_beam", 0.2, 2.6, -14, size=(6, 1.1), colour="orange")
    p("chain_stopper", -7.6, 1.2, 32, colour="yellow")
    p("dunnage", -10.4, 3.8, 70, laid="heap")
    p("dunnage", 6.3, 6.6, 20)
    p("big_bags", 19.6, 2.4, 15, count=4)
    p("chain_heap", -5.4, -.6, 0, size=(1.6, 1.3, .45))
    for i, x in enumerate((-22, -14.5, -7, .5, 8, 15.5, 23)):
        for z in range(1 + (i * 5 + 1) % 3):
            p("container", x, 26 + (i % 2) * .3, 0, z=2.591 * z, number=i * 3 + z)
    p("site_hut", 23, 14, -60, floors=2, colour="white", number=2)
    p("lamp_mast", -14, 21.5, 0, size=(1, 1, 18))
    p("lamp_mast", 18, 21.5, 0, size=(1, 1, 18))
    p("generator", 19.4, 6.0, -30, colour="green", size=(3.2, 1.3, 1.8))
    p("safety_barrier", 1.4, -.9, 6, colour="yellow")
    p("safety_barrier", 3.7, -.8, -3, colour="yellow")
    p("cone", -1.8, .1, 12, count=3)
    p("pallet_stack", -12.6, .8, 30, count=8)
    p("drums", -12.2, 6.2, 12, count=4)
    for x, y, w in ((-6.4, -2.6, 1.0), (-1.6, -1.6, 1.6), (4.0, -2.8, .8), (6.0, 1.6, 1.4), (-7.6, 4.4, 1.1), (10.5, 2.2, .7)):
        p("oil_stain", x, y, x * 30, size=(w, w * .7))
    p("puddle", -2.4, 4.9, 20, size=(3.4, 1.6))
    p("puddle", 1.6, -1.9, 24, size=(4.4, 1.7))
    p("tyre_marks", -2.0, -1.4, 16, size=(17, 6), way="bend")
    p("tyre_marks", 5.4, 10.0, 96, size=(20, 2.2))
    p("strap", -1.2, 1.6, 20, colour="orange")
    p("strap", 4.9, 2.3, 120, colour="blue")
    p("litter", -4.0, 1.3, 0)
    p("cloth", 6.6, -.1, 0, colour="green", size=(1.2, .9))
    p("weeds", -5.0, 2.5, 90, size=(4.0, .3, .16))
    p("weeds", 2.5, 2.5, 0, size=(4.0, .3, .16))
    p("weeds", 7.5, 5.0, 90, size=(3.0, .3, .16))
    p.done()
    person(s, -1.9, 7.4, 30, 1)
    person(s, -1.0, 8.0, 210, 3)
    person(s, 11.0, 5.4, 120, 0)
    camera(s, (-7.6, -6.6, 1.8), (1.6, 6.0, 1.5), 25)


def yard(s) -> None:
    ground(s, "asphalt", 400)
    p = Place(s, .55)
    p("beam_rack", -8.4, 8.4, 24, size=(6.2, 1.3, 3.0), colour="blue", number=1)
    p("beam_rack", -13.8, 6.2, 24, size=(6.2, 1.3, 3.0), colour="blue", number=2)
    p("plate_rack", -3.0, 9.8, 8, colour="yellow", number=1)
    p("steel_coil", 1.4, 10.6, 0, count=3, what="black")
    p("scaffold", -7.6, 3.2, 18, what="frames", colour="red")
    p("scaffold", -9.8, 1.6, 22, what="tubes", colour="red", size=(3.0, 1.0, 1.0))
    p("scaffold", -6.6, 1.2, 100, what="decks", colour="red", size=(2.5, 1.0, 1.1))
    p("concrete_pipes", 6.4, 9.2, -10, pipe=1.2, count=3)
    p("concrete_pipes", 9.8, 8.0, -14, pipe=.5, count=6)
    p("concrete_blocks", 12.6, 4.4, 84, count=6)
    p("formwork", 3.8, 4.4, -8, colour="yellow")
    p("formwork", 7.0, 3.6, -12, colour="yellow", number=2)
    p("ibc", -1.2, 5.0, 14, count=4)
    p("drums", 1.0, 4.0, -12, count=6, colour="blue")
    p("gas_cage", 13.2, 9.6, -30)
    p("silo", 9.6, 17.0, 0, size=(2.8, 2.8, 11), colour="cream")
    p("silo", 13.0, 17.4, 0, size=(2.8, 2.8, 11), colour="white")
    p("tank", 3.2, 17.4, 0, size=(6, 2.8, 2.9), colour="green", number=0)
    p("tank", -16, 23, 10, kind="upright", size=(12, 6.4, 7.5), colour="white", number=1)
    p("generator", 9.6, .9, -30, on="wheels", colour="yellow", kind="compressor")
    p("transformer_box", -10.0, 14.6, 20, colour="green")
    p("site_hut", -2.6, 19.4, 0, floors=2, colour="blue", number=0)
    p("site_hut", -9.4, 19.8, 0, floors=1, colour="white", number=1)
    p("waste_skip", 4.4, .8, 12, kind="skip", waste="wood", colour="yellow")
    p("waste_skip", 17.4, 5.6, -60, kind="rolloff", waste="metal", size=(6, 2.4, 2.2), colour="orange")
    p("pallet_stack", -4.2, 2.0, 8, count=12)
    p("pallet_stack", -2.6, 1.5, -6, state="broken", count=8)
    p("shelter", 17.8, 13.8, -40, kind="bikes", colour="green", size=(4.4, 2.0, 2.3))
    p("shelter", 4.6, 21.6, 0, colour="dark_grey")
    p("picnic_table", 2.6, 13.2, 20)
    p("loading_ramp", 21, 1.0, 60, colour="yellow")
    p("barrier_arm", -17, 1.2, 60, arm="up", colour="yellow")
    p("height_gate", -21, 12, 40)
    p("jersey_barrier", -13.2, -.8, 30, count=4)
    p("jersey_barrier", 14.0, .2, -50, count=2, kind="plastic")
    p("cone", 1.6, .4, 10, count=3)
    p("cone", -5.2, -.6, 0, count=5, laid="stack")
    p("bulk_heap", 21, 21, -25, size=(9, 8, 2.8), walls="bay", what="gravel")
    p("bulk_heap", 29, 17, -25, size=(9, 8, 2.8), walls="bay", what="sand")
    p("container", 25, 9.5, -65, number=2)
    p("sign", -14.6, 1.6, 20)
    p("lamp_mast", 6.4, 13.4, 0)
    p("weighbridge", 0, 28, 0, size=(18, 3.2))
    for x, y, w in ((-3.2, -1.6, 1.5), (1.4, 2.4, 1.3), (-.4, 3.0, .7), (8.0, .0, 1.0), (-5.4, 5.2, 1.6), (6.2, 6.2, .8)):
        p("oil_stain", x, y, x * 30, size=(w, w * .7))
    p("puddle", -.8, -1.4, 20, size=(4.0, 1.6))
    p("puddle", 4.8, 7.0, -10, size=(4.4, 1.8))
    p("tyre_marks", 3.5, 6.8, 40, size=(18, 7), way="bend")
    p("tyre_marks", 1.0, -1.2, 24, size=(18, 7), way="bend")
    p("tyre_marks", -2.0, 7.0, 100, size=(14, 2.2))
    p("litter", -1.2, 2.6, 0)
    p("litter", 6.4, 1.6, 0)
    p("strap", -4.8, .5, 40)
    p("cloth", 2.2, 5.6, 0, size=(1.4, 1.1), colour="grey")
    for x, y, t in ((-8.5, 6.8, 24), (12.0, 6.8, 84), (-2.4, 17.9, 0), (3.2, 15.8, 0), (-3.0, 8.8, 8)):
        p("weeds", x, y, t, size=(4, .4, .25))
    p.done()
    person(s, 1.8, 6.9, 150, 0)
    person(s, 2.6, 7.4, 250, 2)
    person(s, -5.6, 11.8, 20, 1)
    camera(s, (-2.6, -6.6, 1.85), (1.2, 7.0, 1.7), 25)


SCENES = {"quay": quay, "base": base, "yard": yard}
