"""The walking hull and the equipment that fits its three trunks (0890e4)."""

from dataclasses import replace

import numpy as np

from ...vehicles.modular import Fact
from .. import fit as F
from .. import plain as P
from .. import ship_kit as K
from .. import steel_house as S
from ..backhoe import Plan, Pontoon
from ..dredge_gear import beam
from ..hull import arrays
from ..model import Model, Move
from ..ship_frame import Field, Hull, Number, Option, Thing, form
from ..ship_goods import Cargo


def _hull(v):
    f = form(v)
    m = f.solid(())
    parts = []
    # The big-ship boot stripe alone is as high as this pontoon's freeboard.
    for solid, tone in zip(m.split_by_plane((0, 0, 1), 0.035), ("topside", "belly")):
        for part in f.skin(solid):
            part.T = part.T[np.any(np.abs(part.V[part.T, 2] - 0.035) > 1.0e-6, axis=1)]
            if len(part.T):
                part.mat = {"deck": "laydeck", "hull": tone}.get(part.mat, part.mat)
                parts.append(part)
    if v.near:
        z = f.deck(0)
        edge = f.outline()
        parts.append(P.tube("DECK EDGE BAR", "topside", [(*q, z - 0.12) for q in edge], 0.08, 10, closed=True))
        for s in (-1, 1):
            y = s * f.beam / 2
            parts.append(P.slab("BOOT BAND", "rubber", f.stern + 1.1 * f.plan.g, f.bow - 1.1 * f.plan.g, y - 0.014, y + 0.014, -0.19, 0.12, 0))
            if v.name:
                h = min(0.32, z * 0.36)
                parts.extend(
                    F.letters(
                        v.name[:15],
                        h,
                        lambda a, b, s=s: ((f.bow - 0.18 * f.length - f.plan.bow - a * s, s * (f.beam / 2 + 0.025), 0.44 * z + b), (0, s, 0)),
                        name="NAME",
                    )
                )
            for x in (f.stern + 1.5, f.bow - 1.5):
                for i in range(-int(5 * f.draught), int(5 * z)):
                    parts.append(
                        P.slab("DRAUGHT TICK", "white", x, x + (0.28 if i % 5 == 0 else 0.13), y - 0.023, y + 0.023, i * 0.2, i * 0.2 + 0.032, 0)
                    )
        for x in np.arange(f.stern + 2, f.bow - 1, 2):
            if all(not a - 0.08 < x - f.bow + f.plan.bow < b + 0.08 for a, b, _, _ in f.plan.wells):
                parts.append(P.slab("DECK SEAM", "steel", x, x + 0.014, -0.495 * f.beam, 0.495 * f.beam, z, z + 0.006, 0))
    return Model(S._joined(parts), arrays(m))


PARKED = ("dig", 12, 0, 0)


def _pose(lay):
    if not isinstance(lay.form, Pontoon):
        return PARKED
    p = lay.form.plan
    return p.mode, p.scoop, p.step, p.fill


FACTS = {"backhoe_pose": Fact("Work, scoop and step clocks and earlier barge fill", _pose, PARKED)}


def _plan(v):
    # A standalone module or a trial on a generic frame has no work clock.
    return Plan(v.length, v.beam, v.depth - v.draught, *getattr(v, "backhoe_pose", PARKED))


def _plant(v):
    from .. import backhoe_arm, backhoe_deck, backhoe_legs, backhoe_scow

    p = _plan(v)
    parts, many, lamps = [], [], []
    backhoe_arm.draw(p, v, parts, lamps)
    backhoe_legs.draw(p, v, parts, many, lamps)
    backhoe_deck.draw(p, v, parts, many, lamps)
    if not p.walking:
        backhoe_scow.draw(p, v, parts, many)
    offset = np.array([-p.bow, 0, 0])
    # Manual slewing is only safe at the two high transits. All other
    # joints are driven together by the elapsed-time fields on the hull.
    free = not p.walking and (12 <= p.scoop <= 18 or 23 <= p.scoop <= 28)
    yaw = p.angles[0]
    moves = {"backhoe_slew": Move(tuple(offset), lo=-yaw if free else 0, hi=90 - yaw if free else 0, title="Swing raised arm")}
    return P.trimmed(
        Model(
            S._joined([a.moved(np.eye(3), offset) for a in parts]),
            moves=moves,
            lamps=[replace(a, at=tuple(a.at + offset)) for a in lamps],
            many=K.gather(K.moved_many(many, offset)),
        )
    )


def _cargo(v):
    p = _plan(v)
    root = np.array([-p.bow, 0, 0])

    # Moving gear counts at the pins and centres, including the wet bite.
    def load(tonnes, pos):
        return Cargo(tonnes, tuple(root + pos))

    k = p.k
    a, b, c = (p.point(i) for i in ("heel", "elbow", "wrist"))
    loads = [
        load(130 * k**2.5, p.rotation @ np.array([-1.85, 0, 2.45]) * k),
        load(32 * k**2.5, (a + b) / 2),
        load(20 * k**2.5, (b + c) / 2),
        load(8 * k**2.5, (c + p.point("tooth")) / 2),
    ]
    if p.retained:
        loads.append(load(1.8 * p.retained, p.bite_centre))
    for x, y, z in p.legs:
        loads.append(load(1.35 * p.pole * p.g**2, np.array([x, y, z + p.pole / 2])))
    return tuple(loads)


def _rooms(v):
    p = _plan(v)
    y = p.beam / 2 + 1
    low = p.bed - 0.6
    top = max(p.pole + max(q[2] for q in p.legs) + 1, 15 * p.k)
    rooms = [(-p.length - 1, 20 * p.k, -y, max(y, 17 * p.k), low, top)]
    if not p.walking:
        rooms.append((-32 * p.g - p.bow, 32 * p.g, p.beam / 2, y + 14 * p.g, low, 8))
    return tuple(rooms)


def _far(v):
    p = _plan(v)
    parts = []
    for x, y, z in p.legs:
        parts.append(P.rbox("SPUD", "workpipe", (1.2 * p.g, 1.2 * p.g, p.pole), (x, y, z + p.pole / 2)))
    parts.append(P.rbox("BRIDGE", "house", (5, 0.52 * p.beam, 5), (-0.58 * p.length, 0, 2.5)))
    parts.append(P.rbox("UPPER", "workgear", np.array([8, 6, 4]) * p.k, (0, 0, 2 * p.k)))
    for a, b in (("heel", "elbow"), ("elbow", "wrist"), ("wrist", "tooth")):
        parts.append(beam("ARM", "workgear" if b != "tooth" else "worn", p.point(a), p.point(b), p.k, 1.35 * p.k, p.rotation[:, 1]))
    if not p.walking:
        for i in (0, 1, -1):
            parts.append(
                P.rbox(
                    "SCOW",
                    "worn" if not i else "green",
                    (56 * p.g, (12 if not i else 1) * p.g, 2 * p.g),
                    (0, p.beam / 2 + 1 + (6 + i * 5.5) * p.g, -2 * p.g if not i else 0),
                )
            )
    return [q.moved(np.eye(3), (-p.bow, 0, 0)) for q in parts]


MODULES = (
    Hull(
        "walking_pontoon",
        "Pontoon with three spud wells",
        _hull,
        family="barge",
        weight=0,
        gives=("walking_wells",),
        form=Pontoon,
        ships=(35.87, 72),
        size=lambda v: (v.length, v.beam, v.depth),
        limits=(30000, 6000, 550),
        fields=(
            Field(
                "mode",
                "Work",
                (Option("dig", "Load the barge"), Option("astern", "Step astern"), Option("ahead", "Step bow first")),
                True,
                "Hull",
            ),
            Number("scoop", "Scoop, turn and empty", 0, 34, 0.1, "s", True, "Hull"),
            Number("step", "Walk one step", 0, 360, 1, "s", True, "Hull"),
            Number("fill", "Barge before this scoop", 0, 100, 1, "%", True, "Hull"),
        ),
    ),
    Thing(
        "backhoe",
        "Backhoe, supports and receiving barge",
        _plant,
        where="bow",
        weight=0,
        ships=(35.87, 72),
        asks=("length", "beam", "depth", "draught", "backhoe_pose"),
        needs=(("walking_wells", "The three legs need a pontoon with walking wells"),),
        size=lambda v: (_plan(v).length, _plan(v).beam, _plan(v).pole),
        rooms=_rooms,
        distant=_far,
        moving={"backhoe_slew": "Swing raised arm"},
        cargo=_cargo,
        mass=lambda v: 85 * _plan(v).g ** 2,
        high=lambda v: 1.85,
        limits=(370000, 74000, 7450),
    ),
)
