"""Trucks put together from parts (task 0883a): every module in every size it offers, whole trucks, what does not fit, what gives way, and –
measured on the drawn shapes, not asked from the layout – that no two things stand in one place."""
from __future__ import annotations

import itertools
import json
import random
import re
from dataclasses import replace
from functools import lru_cache

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import lamps as L, vehicles as V                                  # noqa: E402
import crane_through                                                                      # noqa: E402
from fresing_render.core.vehicles import assembly, bake, drivelines_alone, far, looks, modular, slots, spec as S, truck_drive, truck_frame as F, truck_space   # noqa: E402

CABS = ["truck_" + c.id for c in F.modules("cab")]


def truck(cab="long_round", **choices):
    sp = V.new("truck", design="truck_" + cab)
    return V.change(sp, **choices) if choices else sp


def layout(sp):
    return F.FRAME.layout(sp)


@lru_cache(None)
def _box(key, level):
    m = modular.model_of(_PIECE[key], level, False, F.BUDGET)
    P = [q for p in m.parts for q in (_slices(p) if _PIECE[key].kind == "body" else [p.V])]
    return np.array([(q.min(0), q.max(0)) for q in P]) if P else None                 # a box round each part


def _slices(p) -> list:
    """The points of a part of a body, in short pieces along the truck (0.25 m) or across it (0.10 m) when it may stand slanted (a tipper that is
    up, a ladder over the cab, a pipe that goes down beside the frame): one box round all of it would fill the air under it."""
    size = np.ptp(p.V, axis=0)
    way, step = (0, .25) if size[0] >= .5 else (1, .10)
    if size[way] < .5 or size[2] < (.2 if way == 1 and size[1] >= .6 else .3):
        return [p.V]
    A = p.V[p.T]
    E = np.concatenate([A[:, [0, 1]], A[:, [1, 2]], A[:, [2, 0]]])
    t = np.linspace(0, 1, 1 + int(np.linalg.norm(E[:, 1] - E[:, 0], axis=1).max() / (step / 5)))[:, None, None]
    Q = (E[:, 0] * (1 - t) + E[:, 1] * t).reshape(-1, 3)
    i = np.floor(Q[:, way] / step).astype(int)
    return [Q[i == k] for k in np.unique(i)]


_PIECE: dict = {}


def boxes(p, level="light"):
    """[(lowest corner, highest corner)] of a piece's parts where it stands on the truck; None = it draws nothing at this level."""
    _PIECE.setdefault(p.key, p)
    got = _box(p.key, level)
    if got is None:
        return None
    a = got * [*p.turn, 1] + p.at
    return np.stack([a.min(1), a.max(1)], 1)


def in_the_wheel(lay, wheel, body) -> bool:
    """Does the body's drawn surface go into this wheel? For a bed that lies at a slope the box round it says nothing."""
    b, r = boxes(wheel), lay.tyre[0]
    y0, y1 = b[:, 0, 1].min(), b[:, 1, 1].max()
    rnd = np.random.default_rng(1)
    for p in modular.model_of(body, "light", False, F.BUDGET).parts:
        A = (p.V * [*body.turn, 1] + body.at)[p.T]
        n = 1 + int(np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1).max() * 200)        # a point per 50 cm2 of its largest triangle
        u = rnd.random((n, len(A), 2))
        u = np.where(u.sum(2, keepdims=True) > 1, 1 - u, u)
        S = (A[:, 0] + u[..., :1] * (A[:, 1] - A[:, 0]) + u[..., 1:] * (A[:, 2] - A[:, 0])).reshape(-1, 3)
        S = np.concatenate([S, A.reshape(-1, 3)])
        if ((np.hypot(S[:, 0] - wheel.at[0], S[:, 2] - wheel.at[2]) < r - .04) & (S[:, 1] > y0 + .04) & (S[:, 1] < y1 - .04)).any():
            return True
    return False


def into(a, b) -> np.ndarray:
    """How deep the two pieces' parts stand into each other, metres each way, where that is most."""
    deep = np.minimum(a[:, None, 1], b[None, :, 1]) - np.maximum(a[:, None, 0], b[None, :, 0])
    d = deep.reshape(-1, 3)
    return d[d.min(1).argmax()]


def random_choice(rnd, f):
    if f.sort == "one":
        return rnd.choice(f.ids())
    if f.sort == "number":
        return f.on_step(rnd.uniform(f.lo, f.hi))
    out = []
    for o in rnd.sample(f.options, min(len(f.options), rnd.randint(0, 3))):
        own = {g.id: random_choice(rnd, g) for g in o.fields if rnd.random() < .5}
        out.append([o.id, own] if own else o.id)
    return out


class OriginalParts:
    """The test's random edits index the shelf as it was before 0903b."""
    @staticmethod
    def list(role):
        from fresing_render.core.vehicles.cab_parts import _plain, bonnet_front, bumpers, closed_nose, grilles, lamps_shaped, mirrors_visors
        parts = [p for m in (bonnet_front, bumpers, closed_nose, grilles, lamps_shaped, mirrors_visors) for p in m.MODULES]
        return sorted([*parts, *_plain.CABS], key=lambda p: (-p.weight, p.id))


def original_fields(sp):
    """Keep the original ordered population for reproducing numbered failures."""
    cab = F.cab_of(sp)
    head, *_ = F._fixed(cab.id)
    out = [f for f in head if f.id != "drive"]
    if cab.id not in ("long_round", "site"):
        out.extend(slots.fields(OriginalParts, cab, sp))
    fields = V.fields(sp)
    for f in fields[next(i for i, f in enumerate(fields) if f.id == "axles"):]:
        if f.id in ("springs_front", "final_drive", "locks", "front_drive", "engine", "gearbox", "take_off", "engine_colour", "engine_seen", "engine_state"):
            continue
        if f.id == "axles":
            f = replace(f, options=tuple(o for o in f.options if o.id not in ("8x4_pusher", "8x6", "8x8", "10x8")))
        if f.id == "springs":
            f = replace(f, options=tuple(o for o in f.options if o.id in ("air", "steel")))
        out.append(f)
    return out


def wild(seed, steps=5, *, current=False):
    """A truck changed at random as a user would: what is refused leaves it as it was."""
    rnd = random.Random(seed)
    sp, no = V.new("truck", design=rnd.choice(CABS)), []
    for _ in range(steps):
        fs = V.fields(sp) if current else original_fields(sp)
        ch = {f.id: random_choice(rnd, f) for f in rnd.sample(fs, rnd.choice((1, 1, 2, 3)))}
        # Draw from the earlier list, but leave retired slots and plain test parts alone.
        if not current:
            available = {f.id for f in V.fields(sp)}
            ch = {k: v for k, v in ch.items() if k in available and not (k in slots.SLOTS and v.startswith("plain_"))}
        try:
            sp = V.change(sp, **ch)
        except ValueError as e:
            no.append(str(e))
    return sp, no


# --------------------------------------------------------------------------------------------- the modules
def sizes_of(m):
    """A module's choices: the usual ones, then each choice at every option or at its ends and middle."""
    base = {f.id: f.lo if f.id == getattr(m, "grow", "") else modular.first(f) for f in m.fields}       # (the truck gives that one a size)
    yield base
    for f in m.fields:
        for x in f.ids() if f.sort == "one" else (f.lo, f.on_step((f.lo + f.hi) / 2), f.hi) if f.sort == "number" else ():
            if x != base[f.id]:
                yield {**base, f.id: x}


PORTS = tuple(q for q in truck_drive.ports(F.module("engine", "six_13")) if q[0][:3] not in ("foo", "eye"))
FACT = {"frame_z": 1.06, "axle_z": .52, "tyre_r": .506, "tyre_w": .315, "rim_r": .2858, "rim": "steel", "tread": "road", "cab_back": -.58, "cab_roof": 3.4, "cab_width": 2.5, "cab_size": "day",
        "bonnet": "", "doors": "closed", "length": 1.0, "gap": .6, "free": .5, "front": 1.2, "axles_x": (0.0, -3.8), "driven": True, "steered": False, "twin": True, "springs": "air", "track": 1.08,
        "to_front": 2.1, "to_rear": -7.6, "to_wheel": .9, "wheels_at": (.7, -3.2), "to_board": -1.1, "bed_floor": 0.0,
        "wide": 2.55, "bed": 6.2, "load": 0.0, "side": 1, "half": .95, "deep": .34,
        "lead": False, "first": False, "partner": 0.0, "lifts": False, "pusher": False, "guards": "three", "hubs": "plain",
        "tilt": 3.0, "run": (-.53, -.56, -.235, -1.02, -.50, -.176), "rail": .417, "under": True, "open": False, "lever": False, "condition": "oily", "colour": "blue", "pump": True, "transfer": True, "shafts_from": (-1.5, -.30), "shafts_to": ((-3.8, -.52), (-5.17, -.52)),
        "shaft_front": ((-1.4, -.27, -.51), ((0., -.515),)), "ports": PORTS, "low_elbow": False, "fan_r": .36, "cooler_w": .68, "cooler_z": (-.08, .8), "cooler_x": 1.5, "posts": ((.1, .36, .5), (.1, -.36, .5), (1.1, .36, .5), (1.1, -.36, .5)),
        "lift_eyes": ((.2, 0.0, 1.3), (1.0, 0.0, 1.3)), "eyes": True, "reach": (0.0, 1.5, .6)}
FACT.update({n: f.example for n, f in F.SHELF.said.items()})                      # (those said in files: ``modular.Fact``)
ROLES = ("body", "crane", "thing", "shape", "engine", "gearbox")
OTHERS = [(r, m.id) for r in ROLES for m in F.modules(r)]
BUDGET = {**F.BUDGET, **{k: b for k, b in drivelines_alone.BUDGET.items() if k not in F.BUDGET}}


def test_there_are_modules_of_every_sort():
    assert {r for r, _i in OTHERS} == set(ROLES) and len(F.modules("axles")) >= 11 and len(CABS) >= 6
    assert set(FACT) == set(F.FACTS) - set(slots.FACTS)


@pytest.mark.parametrize("role,i", OTHERS, ids=lambda x: x)
def test_a_module_keeps_its_limits_in_every_size(role, i):
    m = F.module(role, i)
    kind = role if role != "shape" else i
    for own in sizes_of(m):
        facts = {**FACT, "length": own.get("length") or (m.length[3] if role == "body" and m.length else 1.0)}
        got = {}
        for level in ("close", "near", "light"):
            v = modular.values(m, own, facts)
            if role == "body":
                v = modular.Values(m, {**v._got, "length": facts["length"]})
            got[level] = q = modular.model_of(modular.Piece(m, v, (0.0, 0.0, 0.0), kind=kind), level, False, BUDGET)
            most = BUDGET[kind][("close", "near", "light").index(level)] * (1 if level != "light" else 3) + 60 * len(q.lamps)       # (a lamp's own shape is not thinned)
            assert sum(len(p.T) for p in q.parts) <= most, (i, own, level)
            assert {p.mat for p in q.parts} <= set(looks.KEYS) and all(np.isfinite(p.V).all() for p in q.parts)
            assert L.check(q.lamps) == []
            assert [p.name for p in q.parts if not len(p.T)] == [], (i, own, level)                        # (the tool box's panel once drew nothing: rounded by more than half its thickness)
        if role == "thing" and m.where in ("side", "under", "behind") and not m.fills:             # it stays in the room it asked for
            P = np.concatenate([p.V for p in got["near"].parts])
            if m.room(v) == 0:                                                                     # beside the cab's back, where a body would stand
                assert "gap" in m.asks, i                                                       # … it goes by the room there is
                continue
            assert P[:, 0].max() <= .06 and -P[:, 0].min() <= max(m.room(v), .01) + .03, (i, own)


@pytest.mark.parametrize("cab", CABS)
def test_a_cab_with_every_choice(cab):
    """Every size, bonnet and choice of a cab goes on an axle set and gives a body."""
    d = V.design(cab)
    assert d.version >= 1 and d.frame is F.FRAME
    sp = V.new("truck", design=cab)
    assert V.problems(sp) == [] and V.read(V.write(sp)) == sp
    for f in V.fields(sp):
        if f.group == "Cab":
            for x in f.ids():
                assert V.problems(V.change(sp, **{f.id: x})) == []


# --------------------------------------------------------------------------------------------- whole trucks
WHOLE = [("long_round", {}), ("long_square", {"axles": "6x2", "body": "box"}), ("town", {}), ("site", {"axles": "8x4", "body": "flat", "crane": "loader"}), ("electric", {}), ("old_bonnet", {"body": "tipper"})]


@pytest.mark.parametrize("cab,choices", WHOLE, ids=lambda x: x if isinstance(x, str) else "")
def test_a_whole_truck_keeps_the_rules(cab, choices, tmp_path):
    sp = truck(cab, **choices)
    lay, size = layout(sp), V.design_of(sp).size(sp)
    w = assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), F.BUDGET, F.FAR, str(tmp_path))
    more = max(0, len(lay.axle_list()) - 3)                           # (a truck with four or five axles has the wheels of a small one more: 0883e; a real crane its own: 0883j)
    for level, most in (("near", 60000 + 4000 * more + F.BUDGET["crane"][1] * (lay.crane is not None)), ("light", 15000)):
        assert sum(len(w.shapes[r.shape].data[level]["T"]) for r in w.rows["body"] if level in w.shapes[r.shape].data) <= most
    assert len(w.far["V"]) // 3 + len(w.far["lamp_T"]) <= far.LIMIT and np.isfinite(w.far["V"]).all()
    lamps = w.lamps["body"]
    assert L.check(lamps) == [] and len({p.name for p in lamps}) == len(lamps)
    own = ("stop_high",)
    assert L.places([p for p in lamps if p.name not in own], size.width / 2) == []
    assert {"front_position", "indicator", "tail", "stop", "reversing", "rear_fog", "plate", "dipped", "main"} <= {p.kind for p in lamps}
    lo, hi = np.full(3, 9.0), np.full(3, -9.0)
    for r in w.rows["body"]:
        a = w.shapes[r.shape].data["near"]
        paint = np.unique(a["T"][np.isin(a["mat"], [looks.KEYS.index("body")])]) if len(a["T"]) else []
        P = a["V"] * [*r.turn, 1] + r.at
        lo, hi = np.minimum(lo, P.min(0)), np.maximum(hi, P.max(0))
        if len(paint):
            Q = P[paint]
            assert abs(Q[:, 1][abs(Q[:, 1]) < 1.29]).max() * 2 <= size.width + .01, r.shape            # (beyond: mirrors)
    assert abs(lo[0] - size.rear) < .06 and hi[0] < size.front + .2 and hi[2] < size.height + .12 and lo[2] > -.02
    F_, N = w.far["V"], w.far["V"].reshape(-1, 3, 3)
    assert F_[:, 0].min() > size.rear - .05 and F_[:, 0].max() < size.front + .05 and len(N)


def test_a_truck_in_parts_is_the_same_truck(tmp_path):
    lay = layout(truck("site", axles="8x4", body="tipper"))
    args = (lay.pieces(), lay.axle_list(), lay.size(), F.BUDGET, F.FAR, str(tmp_path))
    whole, parts = assembly.put_together(*args), assembly.put_together(*args, split=True)
    assert set(parts.rows) >= {"body", "door_fl", "door_fr", "steer", *(w for a in lay.axle_list() for w in a.wheels.values())}
    assert set(parts.rows) == set(parts.meta["pivots"])
    for level in ("near", "light"):
        n = sum(len(whole.shapes[r.shape].data[level]["T"]) for r in whole.rows["body"] if level in whole.shapes[r.shape].data)
        k = 0
        for rows in parts.rows.values():
            for r in rows:
                a = parts.shapes[r.shape].data.get(f"{level}:{r.part}" if r.part else level)
                k += len(a["T"]) if a else 0
        assert k <= (64000 if level == "near" else 15000)
        assert abs(k - n) < .06 * n                                   # (thinned by themselves)
    names = [p.name for q in parts.lamps.values() for p in q]
    assert sorted(names) == sorted(p.name for p in whole.lamps["body"])


def test_shapes_are_shared():
    """Two trucks with one cab share its shape; so do all the wheels of a sort."""
    a, b = layout(truck("site", axles="8x4", body="tipper")), layout(truck("site", axles="6x4", body="flat"))
    keys = lambda lay, kind: {p.key for p in lay.pieces() if p.kind == kind}                     # noqa: E731
    assert keys(a, "cab") == keys(b, "cab") and keys(a, "wheel") == keys(b, "wheel") and len(keys(a, "wheel")) <= 3


# --------------------------------------------------------------------------------------------- nothing in one place twice
def really(p, q) -> bool:
    """A crane's cylinder stands at an angle: its box says little, so a hit is looked at triangle by triangle."""
    A, B = ([k.moved(np.diag([*x.turn, 1.0]), x.at) for k in modular.model_of(x, "light", False, F.BUDGET).parts] for x in (p, q))
    return bool(crane_through.tree(A).overlap(crane_through.tree(B)))


def in_one_place(sp) -> list:
    """Pairs of things whose drawn parts stand more than 4 cm into each other: on the frame's sides, behind the cab, on the frame, at the
    wheels, in the cab (as a box from its back wall forward, up to its roof)."""
    lay, out = layout(sp), []
    fills = {t.id for t in F.modules("thing") if t.fills}
    ps = [(p, boxes(p)) for p in lay.pieces() if p.kind in ("wheel", "body", "crane") or p.kind == "thing" and p.module.where in ("side", "under", "behind") and p.module.id not in fills]
    ps = [(p, b) for p, b in ps if b is not None and not (p.kind == "body" and lay.tractor)]
    for (p, a), (q, b) in itertools.combinations(ps, 2):
        deep = into(a, b)
        if deep.min() > .04 and not (p.kind == q.kind == "wheel" and p.node == q.node) and ("crane" not in (p.kind, q.kind) or really(p, q)):
            if {p.kind, q.kind} == {"wheel", "body"} and not in_the_wheel(lay, *((p, q) if p.kind == "wheel" else (q, p))):
                continue
            out.append((p.module.id, q.module.id, deep.round(2).tolist()))
    s = lay.seam
    cab = np.array([[[s.back, -s.width / 2, lay.frame_z + s.under + .1], [s.front, s.width / 2, s.roof + lay.drop - .1]]])
    for p, b in ps:
        deep = into(cab, b)
        if p.kind != "wheel" and deep.min() > .04:
            out.append(("cab", p.module.id, deep.round(2).tolist()))
    return out


def test_a_slanting_part_is_seen_where_it_is():
    """The ladder clears the cab. The same ladder lowered by 30 cm hits it (0894d)."""
    sp = truck("long_square", body="fire_ladder", axles="4x2")
    assert in_one_place(sp) == []
    lay = layout(sp)
    s, body = lay.seam, next(p for p in lay.pieces() if p.kind == "body")
    cab = np.array([[[s.back, -s.width / 2, lay.frame_z + s.under + .1], [s.front, s.width / 2, s.roof + lay.drop - .1]]])
    parts = modular.model_of(body, "light", False, F.BUDGET).parts
    rails = np.array([[q.min(0), q.max(0)] for p in parts if p.name == "LADDER RAIL" for q in _slices(p)]) + body.at
    assert into(rails, cab).min() <= .04 < into(rails - [0, 0, .30], cab).min()


def test_a_pipe_slanting_across_the_truck():
    """Keep 0894d's transverse test with the old bent spray bar. The new tanker has a straight one."""
    from fresing_render.core.vehicles.bodies._special import bent, tube
    pipe = tube("SPRAY BAR", "galv", bent([(.27, .15, .34), (.27, .60, .34), (.16, .80, -.16), (.16, 1.18, -.16)], .12, 1), .035, 4)
    tank = np.array([[[.10, .20, -.20], [.40, .52, .20]]])
    pieces = np.array([[q.min(0), q.max(0)] for q in _slices(pipe)])
    assert into(pieces, tank).min() <= .04 < into(pieces - [0, 0, .25], tank).min()


@pytest.mark.parametrize("spray", ["fans", "bar"])
def test_water_tanker_leaves_room_for_the_battery(spray):
    sp = V.change(truck("long_square"), body="tank_water", body_spray=spray, axles="6x4",
                  cab="sleeper", right=["tank", "air_tanks", "battery"])
    assert sp["body"] == "tank_water" and sp["body_spray"] == spray
    assert any(p.module and p.module.id == "battery" and p.turn[1] == -1 for p in layout(sp).pieces())
    assert in_one_place(sp) == []


@pytest.mark.parametrize("current", [False, True])
def test_no_two_things_stand_in_one_place(current):
    bad, seen, refused = [], 0, []
    for seed in range(500):
        sp, no = wild(seed, current=current)
        seen += 1
        refused += no
        assert V.problems(sp) == [], seed
        got = in_one_place(sp)
        if got:
            bad.append((seed, got))
    assert not bad, f"{len(bad)} of {seen}: {bad[:6]}"
    for text in refused:                                              # a refusal is a sentence for the user
        assert 12 < len(text) < 260 and "\n" not in text and "Traceback" not in text and text[0].isupper() | text[0].isdigit(), text
        assert not re.search(r"\b(None|dict|_[a-z]+_)\b", text), text


# --------------------------------------------------------------------------------------------- what gives way, what is said
def test_the_newest_choice_stays_and_what_goes_is_said():
    sp = truck("site", body="flat")
    sp, said = V.change_said(sp, axles="8x4", body="tipper", crane="loader")
    assert sp["axles"] == "8x4" and sp["body"] == "tipper" and sp["crane"] == "loader" and V.problems(sp) == []
    after, said = V.change_said(sp, body="tractor")
    assert after["body"] == "tractor" and V.problems(after) == [] and all(isinstance(t, str) and t[0].isupper() for t in said)
    assert V.why_not(truck("town"), "tyre", "385/65R22.5")                                       # not offered, and why
    with pytest.raises(ValueError, match=r"[A-Z0-9].{12,}"):
        V.change(truck("long_round"), tyre="245/70R17.5")


def test_a_text_comes_back_and_an_older_app_s_text_reads_as_before():
    for seed in range(120):
        sp, _no = wild(seed, 3, current=True)
        t = V.write(sp)
        assert V.write(V.read(t)) == t and V.title(V.read(t)) == V.title(sp)
    d = json.loads(V.write(truck("site", body="flat")))
    d["from_later"], d["left"] = 3, ["thing_of_tomorrow", "tank"]
    got = V.read(json.dumps(d))
    assert got["from_later"] == 3 and json.loads(V.write(got))["left"] == d["left"]              # nothing of a newer app is thrown away
    layout(got).pieces()
    old = json.dumps({"kind": "truck", "design": "truck_draft", "body": "box", "cab": "day", "made": 1})
    assert V.read(old)["body"] == "box" and S.shape_key(V.read(old))


def test_nonsense_never_crashes():
    rnd = random.Random(1)
    junk = [None, 0, -1, 1e99, float("nan"), "", "x", [], {}, [[]], [["tank"]], [["tank", 3]], [None], {"a": 1}, True, ["tank"] * 30, "tank", [["tank", {"size": "huge"}]]]
    for seed in range(400):
        sp = V.new("truck", design=rnd.choice(CABS))
        d = json.loads(V.write(sp))
        for f in rnd.sample(V.fields(sp), 3):
            d[f.id] = rnd.choice(junk)
        got = V.read(json.dumps(d))
        assert all(isinstance(p, str) for p in V.problems(got))
        layout(got).pieces()
        V.title(got), V.design_of(got).size(got)


def test_random_trucks_fit_and_are_the_same_for_a_number():
    for i in range(80):
        a = V.random_spec(i, {"design": CABS})
        assert a == V.random_spec(i, {"design": CABS}) and V.problems(a) == []


def test_the_weights_are_the_law_s():
    assert truck_space.ALLOWED == {2: 18.0, 3: 26.0, 4: 32.0} and truck_space.FIVE == 50 and truck_space.THREE == {True: 27.0, False: 24.0}
    most = lambda cab="site", **kw: layout(truck(cab, body="flat", **kw)).most                    # noqa: E731
    assert most(axles="4x2") == 18 and most(axles="6x4") == 26 and most(axles="8x4") <= 32
    assert most(axles="10x4") == 43 and most("long_round", axles="6x2", springs="steel") == 25
    assert most(axles="6x4", twins="wide", springs="steel", tyre="385/65R22.5") == 25 and most(axles="6x4", springs="steel") == 26
    for a in F.modules("axles"):
        assert layout(truck("site", axles=a.id)).most <= a.rated if not V.why_not(truck("site"), "axles", a.id) else True


@pytest.mark.parametrize("d", [d for d in V.designs_of(offered=False) if V.get(d.kind).group == "trailer" and d.kind.startswith("semi")], ids=lambda d: d.id)
def test_every_semi_trailer_goes_behind_a_tractor(d):
    assert V.problems(V.change(truck("long_round"), trailer=V.new(d.kind, design=d.id))) == []


# ---- what the independent tester found
@pytest.mark.parametrize("text", ['"design":"truck_site","rim":{}', '"design":"truck_town","right":1.5', '"design":"truck_town","right":[null]', '"design":"truck_town","right":[["tank",{"litres":[1]}]]',
                                  '"design":"truck_town","left":{"id":"tank"}', '"design":"truck_town","left":["tank",["new_thing",{"a":[1]}]]'])
def test_a_change_mends_a_broken_text(text):
    sp = V.read('{"kind":"truck",' + text + "}")
    assert V.problems(sp)
    t, said = V.change_said(sp, doors="driver")
    assert V.problems(t) == [] and t["doors"] == "driver" and any("is not known" in q for q in said)
    if "new_thing" in text:
        assert t["left"] == ["tank"] and "'new_thing'" in V.problems(sp)[0]


def test_reading_never_crashes_and_a_text_without_a_design_is_the_old_draft():
    assert V.read('{"kind":"truck","design":[]}')["design"] == [] and V.read('{"kind":"truck","dirt":1' + "0" * 400 + "}")["dirt"] == 1
    old = V.read('{"kind":"truck","cab":"high"}')
    assert old["design"] == "truck_draft" and old["cab"] == "high" and V.problems(old) == []


@pytest.mark.parametrize("cab, choices", [
    ("town", {"roof": ["spoiler"]}), ("site", {"behind": ["rack", "deflectors"]}), ("site", {"body": "box"}), ("site", {"body": "flat", "crane": "loader"}), ("site", {"body": "flat", "behind": ["spare_up"]}),
    ("long_square", {"body": "flat", "behind": ["stack"], "right": ["battery", "tank"]}), ("electric", {"body": "box", "behind": ["rack", "deflectors"]}), ("long_round", {"body": "box", "behind": ["rack"]}),
    ("long_round", {"body": "box", "wheelbase": 3.6, "rear": ["tail_lift"]}), ("town", {"body": "box", "rear": ["drawbar", "lamps", "tail_lift"]})], ids=str)
def test_these_stood_in_each_other(cab, choices):
    assert in_one_place(truck(cab, **choices)) == []


def test_the_food_trucks_legs_miss_the_traction_batteries():
    sp = truck("electric", body="food_truck", body_open="all", body_legs="yes")
    assert any(p.module.id == "traction" for p in layout(sp).pieces())
    assert not in_one_place(sp)


def test_the_tall_front_wall_catches_the_telescopic_cranes_cylinder():
    sp = truck("electric", axles="6x2", body="flat", body_head="low", crane="stiff", crane_at="behind_cab", crane_pose="bed", crane_size="s10")
    assert not V.problems(sp)
    assert any("front wall" in why for why in V.problems(dict(sp, body_head="mesh")))


def test_a_boom_can_lie_over_the_empty_carrier_but_not_through_a_container():
    sp = truck("site", axles="6x2", body="container", body_kind="none", crane="stiff", crane_pose="bed")
    assert not V.problems(sp)
    assert any("container" in why for why in V.problems(dict(sp, body_kind="c20")))


def test_what_takes_the_same_place_is_refused():
    for cab, name, things in (("town", "roof", ["spoiler", "beacons"]), ("long_round", "behind", ["deflectors", "deflectors"]), ("long_round", "behind", ["rack", "rack"])):
        with pytest.raises(ValueError, match="one is enough|that place is taken"):
            truck(cab, **{name: things})
    assert "under this cab" in V.why_not(truck("old_bonnet", body="flat"), "axles", "8x4") and V.why_not(truck("site"), "axles", "8x4") == ""


def test_what_fits_is_not_refused():
    """The usual tank fills the whole side; it gives room to the next thing. A deflector is as high as the law leaves it."""
    sp = truck("old_bonnet")
    assert V.value(sp, "left")[0][1]["litres"] > 400 and "litres" not in json.dumps(V.listed(sp, "left")) and V.why_not(sp, "left", "adblue") == ""
    t, said = V.change_said(sp, left=[*V.listed(sp, "left"), "adblue"])
    assert said == [] and {V.entry(e)[0] for e in V.value(t, "left")} >= {"tank", "adblue"}
    for cab in ("electric", "long_round", "old_bonnet"):
        assert V.why_not(truck(cab), "roof", "light_bar") == V.why_not(truck(cab), "roof", "beacons") == ""
    high = V.change(truck("long_round", body="box"), roof=["spoiler"])
    assert V.problems(high) == [] and 3.9 < V.design_of(high).size(high).height <= 4.0


def test_a_choice_that_goes_with_a_body_or_a_cab_is_said():
    sp = truck("town", body_height=2.9)
    assert V.change_said(sp, body="flat")[1] == ["Height: 2.9 m went with the box"] and "2.9 m" in V.change_said(sp, design="truck_electric")[1][0]
    sp = truck("town", body="flat", crane="loader", crane_size="s")
    assert "went with the loader crane" in V.change_said(sp, crane="none")[1][0] and V.change_said(sp, rim="cover")[1] == []


def test_sentences_read_well():
    why = V.problems({**truck("long_square", body="flat"), "body_length": 4.2, "wheelbase": 6.0})
    assert "0.67 m before the last axle" in why[0] and "-" not in why[0]
    assert modular.small("AdBlue tank") == "AdBlue tank" and modular.small("LED lamps") == "LED lamps" and modular.small("Fuel tank") == "fuel tank"


def test_no_mudguard_stands_out():
    for choices in ({"axles": "6x2"}, {"twins": "single"}):
        for p in layout(truck("town", **choices)).pieces():
            if p.kind == "axle":
                for q in modular.model_of(p, "light", False, F.BUDGET).parts:
                    assert np.abs(np.asarray(q.V)[:, 1]).max() <= 1.275, q.name


def test_side_gear_and_tank_clearance():
    gas = truck("site", axles="6x2_steered", body="tank_gas", body_style="propane")
    sweep = truck("site", axles="6x4", body="sweeper", behind=["hydrogen"], right=[["sweep_gear", {"pose": "down"}]])
    for sp in (gas, sweep):
        assert in_one_place(sp) == []


@pytest.mark.parametrize("cab,body,load", [("long_round", "container", "c20"), ("electric", "swap", "box")])
def test_bed_must_be_empty_for_loader(cab, body, load):
    empty = truck(cab, body=body, body_kind="none", crane="loader", crane_at="behind_cab", crane_size="xs", crane_pose="bed")
    with pytest.raises(ValueError, match="Fold the loader"):
        V.change(empty, body_kind=load, crane_pose="bed")
    loaded = V.change(empty, body_kind=load)
    assert V.value(loaded, "body_kind") == load and in_one_place(loaded) == []
