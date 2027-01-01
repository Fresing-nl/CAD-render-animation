"""Parts in the slots of cabs and vans, tried by somebody who did not write them (task 0903a): random sets, light, shapes, texts, the scene.

``FRESING_SLOT_SEEDS=5000`` runs the whole lot of random sets (about 7 minutes); without it 160."""
import functools
import json
import os
import random
import re
import tempfile
from dataclasses import replace

import bpy
import numpy as np
import pytest
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import fresing_render
from plain_cab_parts import plain_parts  # noqa: F401
from fresing_render.blender import vehicle_pieces as P, vehicles as B
from fresing_render.core import lamps as L, vehicles as V
from fresing_render.core.vehicles import assembly, modular, slots as SL, truck_frame as TF, van_frame as VF
from fresing_render.core.vehicles.chassis._kit import Bench
from fresing_render.core.vehicles.kit import rbox
from plain_van_parts import plain_vans                              # noqa: F401

pytestmark = pytest.mark.usefixtures("plain_vans")
SEEDS = int(os.environ.get("FRESING_SLOT_SEEDS", 160))
TYPES = ("truck_long_square", "truck_town", "truck_electric", "truck_old_bonnet", "van_large", "van_city", "truck_long_round", "truck_site")
FRAMES = {"truck": TF, "van": VF}
SEEN = {}


@pytest.fixture(scope="module", autouse=True)
def a_test_cab():
    """A truck cab with a slot for wheel arches and a bumper that may bring its own lamp openings, whatever the types of the day have."""
    t = TF.module("cab", "long_square")
    slots = tuple(replace(s, tags=(*s.tags, "lamps_in_bumper")) if s.id == "bumper" else s for s in t.slots)
    TF.add(replace(t, id="test_cab", slots=(*slots, SL.Slot("arches", (0, 1.24, .50), SL.arch(.55, .61, -.08), look="side", pair=True, open=False, room=(.03, .08), tags=("truck",)))))
    V.spec.register_design(next(d for d in TF.designs() if d.id == "truck_test_cab"))
    yield
    V.spec._DESIGNS.pop("truck_test_cab", None)
    TF.drop("cab", "test_cab")


def kind(design):
    return design.partition("_")[0]


def frame(sp):
    return FRAMES[sp["kind"]]


def new(design, **ch):
    return V.change(V.new(kind(design), design=design), **ch)


def lay(sp):
    return frame(sp).FRAME.layout(sp)


def parts_of(p, F, level="near", split=False):
    """[(name, material, V, T)] of a piece, in its own coordinates."""
    key = (p.kind, p.key, level, split)
    if key not in SEEN:
        SEEN[key] = modular.model_of(p, level, split, F.BUDGET)
    return SEEN[key]


def tree(sp):
    """Everything drawn as one tree, and whose each triangle is: (kind of piece, module, part, material)."""
    pts, tri, who, n = [], [], [], 0
    for p in lay(sp).pieces():
        for q in parts_of(p, frame(sp)).parts:
            pts.append(q.V * [*p.turn, 1] + p.at)
            tri.append(q.T + n)
            who += [(p.kind, p.module.id, q.name, q.mat)] * len(q.T)
            n += len(q.V)
    return BVHTree.FromPolygons(np.concatenate(pts).tolist(), np.concatenate(tri).tolist()), who


def met(t, who, at, aim, far, skip=("clear", "glass")):
    """The first thing a ray meets that light does not pass through: (whose, metres), or None."""
    at, aim, gone = Vector(at), Vector(aim).normalized(), 0.0
    for _ in range(12):
        hit, _n, i, d = t.ray_cast(at, aim, far - gone)
        if hit is None:
            return None
        gone += d
        if who[i][3] not in skip and not who[i][3].startswith(("lens", "reflex")):
            return who[i], gone
        at, gone = hit + aim * .001, gone + .001
    return None


FOLDER = tempfile.TemporaryDirectory()                  # the shapes this file makes, each once


def lamps_of(sp):
    a = lay(sp)
    return assembly.put_together(a.pieces(), a.axle_list(), a.size(), *V.design_of(sp).frame.limits, FOLDER.name).lamps["body"]


@functools.lru_cache(None)
def looked_at(n):
    """(lamps, tree, whose) of one of ``SETS``."""
    sp = new(SETS[n][0], **SETS[n][1])
    return lamps_of(sp), *tree(sp)


def cube(i, slot, size=.1, **kw):
    """A plain part of my own."""
    def make(v):
        b = Bench(v)
        b.add(rbox(i.upper(), "steel", (size, size, size), (0, 0, 0), 0))
        return b.done()
    return SL.Part(i, i.capitalize(), make, slot=slot, weight=0, **kw)


@pytest.fixture
def shelf():
    """Parts for one test: ``shelf(TF, part)``."""
    mine = []

    def put(F, p):
        F.add(p)
        mine.append((F, p.id))
        return p
    yield put
    for F, i in mine:
        F.drop("part", i)


# ------------------------------------------------------------------------------------------------ random sets
def sentence(t) -> bool:
    return isinstance(t, str) and len(t) > 7 and bool(re.match(r"\"?[A-Z0-9]", t)) and not t.endswith(".") and not re.search(r"[A-Za-z]_[A-Za-z]|\bplain_|[{}\[\]]|\bNone\b", t)


def drawn(rnd, f):
    if f.sort == "one":
        return rnd.choice(f.ids())
    if f.sort == "number":
        return f.on_step(rnd.uniform(f.lo, f.hi))
    got = []
    for o in rnd.sample(f.options, min(len(f.options), rnd.randint(0, 3))):
        own = {g.id: drawn(rnd, g) for g in o.fields if rnd.random() < .5}
        got.append([o.id, own] if own else o.id)
    return got


def random_vehicle(seed):
    """One vehicle changed a few times: parts, together with other choices. Every step is judged."""
    rnd = random.Random(seed)
    design = rnd.choice(TYPES)
    if rnd.random() < .3:                                             # one that was drawn with parts held
        f = rnd.choice([f for f in V.fields(new(design)) if f.id in SL.SLOTS])
        i = rnd.choice(f.ids())
        try:
            sp = V.random_spec(seed, {"design": design, f.id: i})
        except ValueError as e:
            assert sentence(str(e)), e
            sp = new(design)
        else:                                                         # (a chassis cab has no rear bumper: then the field is not there)
            assert sp.get(f.id, i) == i, (design, f.id, i)
    else:
        sp = new(design)
    for _ in range(rnd.choice((1, 2, 4))):
        fs = V.fields(sp)
        slots, rest = [f for f in fs if f.id in SL.SLOTS], [f for f in fs if f.id not in SL.SLOTS]
        n = rnd.choice((0, 1, 2, 4, len(slots)))
        want = {f.id: drawn(rnd, f) for f in (*rnd.sample(slots, min(n, len(slots))), *rnd.sample(rest, rnd.choice((0, 1, 2))))}
        for f in rnd.sample([f for f in fs if f.sort != "number" and f.options], 2):
            why = V.why_not(sp, f.id, rnd.choice(f.options).id)
            assert not why or sentence(why), why
        before = json.dumps(sp, sort_keys=True)
        try:
            out, said = V.change_said(sp, **want)
        except ValueError as e:
            gone = re.search(r"has no choice '(\w+)'", str(e))         # (a length for a body that was changed for another at the same time: older than the slots)
            assert sentence(str(e)) or gone and gone[1] not in SL.SLOTS, (seed, want, str(e))
            continue
        finally:
            assert json.dumps(sp, sort_keys=True) == before
        assert V.problems(out) == [] and all(sentence(t) for t in said), (seed, want, said)
        for i in SL.SLOTS:                                            # what was chosen stays, or goes with a word
            assert out.get(i) == want.get(i, sp.get(i)) or said or sp.get(i) in (None, "standard"), (seed, i, want)
        sp = out
    return sp


@pytest.mark.parametrize("part", range(4))
def test_random_sets_of_parts(part):
    for seed in range(part, SEEDS, 4):
        sp = random_vehicle(seed)
        text = V.write(sp)
        back = V.read(text)
        assert V.write(back) == text and '"standard"' not in text, seed
        a, b = lay(sp), lay(back)
        assert [(p.key, p.at) for p in a.pieces()] == [(p.key, p.at) for p in b.pieces()], seed
        ids = [(p.key, tuple(p.at), tuple(p.turn)) for p in a.pieces() if p.kind == "part"]
        assert len(ids) == len(set(ids)), (seed, "one part twice in one place")
        there = {p.module.id for p in a.pieces()}
        for i, f in a.parts.fits.items():                             # nothing of the type's own stands under a chosen part
            own = next(s for s in a.cab.slots if s.id == i)
            assert not (own.drawn and not f.own) or f"{a.cab.id}-core" in there and f"{a.cab.id}-{i}" not in there, (seed, i)


# ------------------------------------------------------------------------------------------------ lamps
# (a bumper that brings its own lamp openings: no cab offers a place for one since 0883b / 0883c drew them anew; a cab that does adds its line here)
SETS = [("truck_long_square", {"headlamps": "lamp_blocks"}), ("truck_long_square", {"foglamps": "plain_fog"}), ("truck_test_cab", {"arches": "plain_arches"}),
        ("truck_town", {}), ("truck_town", {"bumper": "plain_steel"}), ("truck_long_square", {"headlamps": "twin_rounds", "mirrors": "plain_camera", "markers": "plain_marker"}),
        ("truck_electric", {}), ("truck_electric", {"headlamps": "nose_eye"}), ("truck_electric", {"intake": "plain_intake"}), ("truck_electric", {"arches": "plain_arches"}),
        ("truck_electric", {"bumper": "plain_steel_round"}), ("truck_electric", {"headlamps": "nose_small", "mirrors": "plain_camera", "markers": "plain_marker"}),
        ("van_large", {"headlamps": "plain_lamps"}), ("van_large", {"taillamps": "plain_tail", "rearbumper": "plain_rear_step", "plateholder": "plain_holder"}),
        ("van_city", {}), ("van_city", {"headlamps": "plain_lamps", "foglamps": "plain_fog"})]
NAMES = [f"{d}-{'-'.join(ch) or 'standard'}" for d, ch in SETS]
MUST = ("dipped", "main", "front_position", "indicator", "tail", "stop", "rear_fog", "reflector_red", "reversing")


@pytest.mark.parametrize("n", range(len(SETS)), ids=NAMES)
def test_every_lamp_is_there_once_and_can_be_seen(n):
    lamps, t, who = looked_at(n)
    names = [q.name for q in lamps]
    assert len(names) == len(set(names))
    for k in MUST:
        at = [q.at[1] for q in lamps if q.kind == k]
        assert at and (k == "rear_fog" or max(at) > .3 and min(at) < -.3), k
    hidden = {q.name: h[0][:3] for q in lamps if q.kind not in ("plate", "beacon") and (h := met(t, who, np.add(q.at, np.multiply(q.aim, .004)), q.aim, .05))}
    assert hidden == {}


@pytest.mark.parametrize("n", range(len(SETS)), ids=NAMES)
def test_the_light_on_the_road_stands_clear_of_the_bodywork(n):
    """At "Normal" two headlamps shine as one light between them: it must stand before the nose, or the road stays dark at night."""
    lamps, t, who = looked_at(n)
    dark = {}
    for r in L.real_lights(lamps, "NORMAL"):
        q = lamps[r.lamps[0]]
        if q.kind in ("dipped", "main", "front_fog"):
            ahead = max(.04 + .25 * q.radius, *(lamps[i].ahead for i in r.lamps))          # (as ``blender/lamps.py`` puts it there)
            h = met(t, who, np.add(r.at, np.multiply(r.aim, ahead)), r.aim, 1.0)
            if h:
                dark[q.kind] = h[0][:3]
    assert dark == {}


@pytest.mark.parametrize("why", ("taken", "closed", "fill gone"))
def test_no_vehicle_without_the_lamps_the_law_asks_for(shelf, why):
    """The note: headlamps and rear lamps can never be closed. Refused or said, but never a truck without headlamps and not a word."""
    kw = {"taken": {"takes": ("headlamps",)}, "closed": {"openings": {"headlamps": None}}, "fill gone": {"openings": {"headlamps": SL.Opening((0, .9, 0), SL.corners(-.1, -.1, .1, .1), "no_such_part")}}}[why]
    shelf(TF, cube("tester_one", "bumper", **kw))
    try:
        sp, said = V.change_said(V.new("truck", design="truck_town"), bumper="tester_one")
    except ValueError:
        return
    kinds = {q.kind for q in lamps_of(sp)}
    assert said or V.problems(sp) or {"dipped", "main", "front_position"} <= kinds, sorted(kinds)


# ------------------------------------------------------------------------------------------------ shapes
@pytest.mark.parametrize("design", TYPES)
def test_nothing_of_the_type_shows_through_a_part(design):
    """Seen from outside, a part that covers an opening is what is there: not the lining of the bodywork behind it."""
    out = {}
    for f in V.fields(new(design)):
        for i in f.ids() if f.id in SL.SLOTS else ():
            try:
                sp = new(design, **{f.id: i})
            except ValueError:
                continue
            a = lay(sp)
            fit = a.parts.fits[f.id]
            if i in ("standard", "none") or not fit.slot.open:
                continue
            s, up = fit.slot, next(p for p in a.pieces() if p.kind == "cab").at[2]
            (a0, a1), (b0, b1) = SL.box(s)
            A, B_ = (q.ravel() for q in np.meshgrid(np.linspace(a0, a1, 25)[1:-1], np.linspace(b0, b1, 13)[1:-1]))
            ok = SL._beyond(s.outline, np.stack([A, B_], 1)) < -.01
            way = {"front": (-1, 0, 0), "rear": (1, 0, 0), "side": (0, -1, 0)}[s.look]
            t, who = tree(sp)
            hits = [met(t, who, p - np.multiply(way, 1.0), way, 2.0, ()) for p in SL.on_surface(s, s.look, A[ok], B_[ok]) + s.at + [0, 0, up]]
            through = sum(h is not None and h[0][2] == "INNER SHELL" for h in hits) / len(hits)
            if through > .02:
                out[f.id, i] = f"{through:.0%}"
    assert out == {}


@pytest.mark.parametrize("design,ch", (("van_city", {"rearbumper": "plain_rear_step", "at_rear": ["towbar"]}), ("van_large", {"rearbumper": "plain_rear_step", "at_rear": ["towbar"]}),
                                       ("truck_town", {"bumper": "plain_steel", "front": ["bull_bar"]}), ("truck_long_square", {"visor": "plain_visor", "roof": ["light_bar"]}),
                                       ("truck_test_cab", {"arches": "plain_arches"})), ids=("tow bar", "tow bar, large", "bull bar", "light bar", "arches"))
def test_a_part_and_what_stands_beside_it_are_not_in_one_place(design, ch):
    from manifold3d import Error, Manifold, Mesh

    def solid(p, q):
        P0, inv = np.unique(np.round(q.V, 5), axis=0, return_inverse=True)
        T = inv.reshape(-1)[q.T]
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
        one, other = np.sort(e[:, 0] * len(P0) + e[:, 1]), np.sort(e[:, 1] * len(P0) + e[:, 0])
        if len(np.unique(one)) < len(one) or not np.array_equal(one, other):
            return None                                               # (a sheet: it has no inside)
        m = Manifold(Mesh(np.ascontiguousarray(P0, "f4"), np.ascontiguousarray(T, "u4")))
        turn = np.array([[p.turn[0], 0, 0, p.at[0]], [0, p.turn[1], 0, p.at[1]], [0, 0, 1, p.at[2]]], float)
        return m.transform(turn) if m.status() == Error.NoError else None
    try:
        sp = new(design, **ch)
    except ValueError as e:                                           # or it is refused
        assert "that place is taken" in str(e)
        return
    got = [(p.kind, p.module.id, q.name, m) for p in lay(sp).pieces() if p.kind in ("part", "thing") or p.module.id.endswith("-markers") for q in parts_of(p, frame(sp)).parts if (m := solid(p, q)) is not None]
    bad = {(a[1], a[2], b[1], b[2]): round(v * 1e6) for i, a in enumerate(got) for b in got[i + 1:] if a[1] != b[1] and "part" in (a[0], b[0]) and (v := (a[3] ^ b[3]).volume()) > 2e-5}
    assert bad == {}, "cm3 in one place"


def test_a_part_for_cabs_and_one_for_vans_may_have_one_name(shelf):
    """The shelves are two (``plain_lamps`` is on both), the shapes in a project and on the disk are one lot: their keys must say which."""
    shelf(TF, cube("tester_two", "arches", .1))
    shelf(VF, cube("tester_two", "arches", .3))
    keys = [{p.key for p in lay(new(d, arches="tester_two")).pieces() if p.kind == "part"} for d in ("truck_test_cab", "van_large")]
    assert not keys[0] & keys[1]


@pytest.mark.parametrize("ch", ({}, {"form": "chassis", "body": "none"}, {"form": "chassis"}), ids=("van", "bare chassis", "chassis"))
def test_a_front_bumper_leaves_the_rear_where_it_is(ch):
    a, b = (lay(new("van_large", **ch, bumper=i)).size() for i in ("standard", "plain_steel"))
    assert (round(b.front - a.front, 3), round(b.rear - a.rear, 3)) == (.04, 0)


def test_core_and_slices_in_any_order():
    """Whatever was drawn before, and at which level: core, slices and what went are the type."""
    rnd, jobs = random.Random(5), []
    for d in ("truck_town", "van_city"):
        jobs += [(new(d, bumper="plain_steel", mirrors="plain_camera"), level, split) for level, split in (("light", False), ("light", True))]
    rnd.shuffle(jobs)

    def sig(m):
        return [(q.name, q.mat, q.node, q.lamp, np.round(q.V, 4).tobytes(), q.T.tobytes()) for q in m.parts]
    got = [sorted(s for p in lay(sp).pieces() if p.kind == "cab" for s in sig(modular.model_of(p, level, split, frame(sp).BUDGET))) for sp, level, split in jobs]
    for (sp, level, split), have in zip(jobs, got):
        SL._WHOLE.clear()
        a = lay(sp)
        t, p = a.cab, next(p for p in a.pieces() if p.kind == "cab")
        m = SL._whole(t, modular.Values(t, p.v._got, level, split), level)
        m.parts = [q for q in m.parts if SL.owner(t.slots, q) not in ("bumper", "mirrors")]
        assert sorted(sig(m)) == have
    SL._WHOLE.clear()


@pytest.mark.parametrize("design", TYPES[:2])
def test_a_camera_opens_with_its_door(design):
    def at(split, doors):
        return {p.module.id: np.mean([(q.V * [*p.turn, 1] + p.at).mean(0) for q in modular.model_of(p, "near", split, TF.BUDGET).parts], 0)
                for p in lay(new(design, mirrors="plain_camera", doors=doors)).pieces() if p.kind == "part"}
    shut, open_ = at(False, "closed"), at(False, "driver")
    left, right = "plain_camera-door_fl", "plain_camera-door_fr"
    assert np.linalg.norm(open_[left] - shut[left]) > .1 and np.allclose(open_[right], shut[right])
    for doors in ("closed", "driver"):                                # in parts the door's own hinge turns it
        assert all(np.allclose(q, shut[i]) for i, q in at(True, doors).items())


# ------------------------------------------------------------------------------------------------ texts
@pytest.mark.parametrize("design", TYPES)
def test_a_text_with_nonsense_in_a_slot(design):
    base = json.loads(V.write(new(design)))
    assert not set(base) & set(SL.SLOTS)                              # a text from before there were slots says nothing about them
    plain = [(p.key, p.at) for p in lay(V.read(json.dumps(base))).pieces()]
    for i in SL.SLOTS:
        for v in (5, 1.5, True, None, [], ["plain_steel"], {}, {"a": 1}, "", "gone_part", "STANDARD"):
            sp = V.read(json.dumps({**base, i: v}))
            text = V.write(sp)
            assert V.write(V.read(text)) == text
            assert [(p.key, p.at) for p in lay(sp).pieces()] == plain, (i, v)
            assert all(t[:1].isupper() and not t.endswith(".") for t in V.problems(sp))
            assert V.problems(V.change(sp, doors="closed")) == []     # any click puts it right


def test_a_part_that_is_gone_comes_back(shelf):
    colour = TF.Field("colour", "Colour", (TF.Option("steel", "Steel"), TF.Option("black", "Black")))
    p = shelf(TF, cube("tester_three", "bumper", fields=(colour,)))
    text = V.write(new("truck_town", bumper=p.id, bumper_colour="black"))
    TF.drop("part", p.id)
    sp = V.read(text)
    assert V.write(sp) == text and len(V.problems(sp)) == 1
    assert "part" not in {q.kind for q in lay(sp).pieces()}
    TF.add(p)
    assert V.problems(V.read(text)) == [] and "part" in {q.kind for q in lay(V.read(text)).pieces()}


def test_another_type_another_build():
    sp = new("truck_test_cab", bumper="plain_steel_round", visor="none", arches="plain_arches")
    for d in ("truck_long_square", "truck_town", "truck_old_bonnet"):
        out, said = V.change_said(sp, design=d)
        lost = [k for k in ("bumper", "visor", "arches") if out.get(k) != sp[k]]
        assert V.problems(out) == [] and len(said) == len(lost) and all(sentence(t) for t in said)
    van = new("van_large", bumper="plain_steel", strips="plain_strips", railcover="plain_rail", rearbumper="plain_rear_step")
    chassis, said = V.change_said(van, form="chassis")
    assert said and chassis["bumper"] == "plain_steel" and "rearbumper" not in chassis
    back = V.change(chassis, form="closed")
    assert back["bumper"] == "plain_steel" and back["rearbumper"] == "standard" and V.problems(back) == []


# ------------------------------------------------------------------------------------------------ the scene
def test_parts_in_the_scene_are_shared_and_leave_nothing(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path)
    try:
        scene = bpy.context.scene

        def shapes():
            return sorted((o[P.PIECE], o["fr_vehicle_part_level"]) for o in bpy.data.objects if P.PIECE in o)
        B.add(scene, new("van_city"), (0, 0, 0))
        before = shapes()
        a = B.add(scene, new("van_city", bumper="plain_steel", grille="plain_grille"), (0, 5, 0))
        one = shapes()
        b = B.add(scene, new("van_city", bumper="plain_steel", handles="plain_handles", load=.3), (0, 10, 0))
        assert sum("Plain steel bumper" in o.name and o["fr_vehicle_part_level"] == "near" for o in bpy.data.objects if P.PIECE in o) == 1
        assert len({k for k, _ in shapes()} - {k for k, _ in one}) <= 2        # its handles, and the slice of the grille: no other core
        B.change(scene, a, bumper="plain_blind", rearbumper="plain_rear_step")
        assert B.spec(a)["bumper"] == "plain_blind" and len(set(shapes())) == len(shapes())
        B.change(scene, a, bumper="standard", grille="standard", rearbumper="standard")
        B.remove(scene, b)
        B.tidy()
        assert shapes() == before
        assert not [c for c in bpy.data.collections if c.name.startswith("FR shapes ") and not c.users]
    finally:
        B.FOLDER[0] = None
        fresing_render.unregister()
