"""Yard movements (0905f). A Group lives between two operations, never in the saved project.

Its keys identify real vehicles, independently of the order of the consist or of which end goes first.
Every change is planned before replacing any groups. SI, except for km/h as in rail_drive.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import cached_property

import numpy as np

from . import rail_drive as D, rail_pose as P
from .rail_net import Place

WALK = 5.0


@dataclass(frozen=True)
class Group:
    ids: tuple
    spec: dict
    at: Place

    @cached_property
    def train(self):
        from .vehicles import consist
        return P.of_row(consist.Row(self.spec))

    def stand(self, w):
        return D.drive(w, D.Trip(at=self.at, sway=0), self.train)

    def back(self, w):
        q = self.stand(w).stretches[0]
        return q.line.place(float(P.Stood(self.train, q.line, q.a).rear[0]), False)

    def reverse(self, w):
        from .vehicles import consist
        end = self.back(w)
        return Group(self.ids[::-1], consist.reverse(self.spec), replace(end, way=-end.way))


@dataclass(frozen=True)
class Change:
    before: Group
    after: tuple
    ride: D.Ride | None = None
    joint: tuple = ()             # (car, its end, car, its end), in the order of the joined train


def occupied(ride):
    q = ride.stretches[-1]
    rear = float(P.Stood(ride.train, q.line, q.b).rear[0])
    return q.line.cut(rear, q.b)


def hit(ride, other):
    """The first occupied piece of a standing row. Leave the faces free to touch."""
    for track, a, b, d in occupied(other):
        inset = min(.15, abs(b - a) * .25)
        times = ride.over(track, a + inset * d, b - inset * d)
        if times:
            return track, times[0][0]
    return None


def joint(g, i):
    a, ea, b, eb = g.train.row.joints()[i - 1]
    return g.ids[i - 1], ea, g.ids[i], eb


class Yard:
    def __init__(self, worked, groups):
        self.w, self.groups = worked, list(groups)

    def of(self, car):
        for g in self.groups:
            if car in g.ids:
                return g
        raise ValueError("Pick a vehicle that still stands on these tracks")

    def _replace(self, drop, change):
        self.groups = [g for g in self.groups if all(g is not old for old in drop)] + list(change.after)
        return change

    def split(self, car):
        from .vehicles import consist
        g = self.of(car)
        i = g.ids.index(car)
        a, b = consist.split(g.spec, i)
        first = Group(g.ids[:i], a, g.at)
        # A chord on a bend is shorter than its arc. Use the actual rear, never a sum of car lengths.
        second = Group(g.ids[i:], b, first.back(self.w))
        for half in (first, second):
            if any(v.ends[e][0] != "own" for v, e in ((half.train.vehicles[0], "front"), (half.train.vehicles[-1], "rear"))):
                raise ValueError("These cars share a support and must stay together")
        return self._replace([g], Change(g, (first, second), joint=joint(g, i)))

    def _free(self, g, ride):
        for parked in self.groups:
            if parked is g:
                continue
            trouble = hit(ride, parked.stand(self.w))
            if trouble:
                track, t = trouble
                raise ValueError(f"A wagon is in the way on {self.w.name(track)} at {t:.1f} s")

    def move(self, car, track, metre, speed=15, avoid=(), check=True):
        g = self.of(car)
        goal = D.Goal(track, metre, avoid=tuple(avoid))
        r = D.drive(self.w, D.Trip(at=g.at, goals=(goal,), speed=speed, sway=0), g.train)
        if check:
            self._free(g, r)
        return self._replace([g], Change(g, (replace(g, at=r.place(r.seconds)),), r))

    def couple(self, car, other, speed=WALK):
        from .vehicles import consist
        a, b = self.of(car), self.of(other)
        if a is b:
            raise ValueError("Those vehicles are already in one train")
        choices, why = [], []
        for end, way in ((b.at, -b.at.way), (b.back(self.w), None)):
            approach = way or end.way
            try:
                # A cut which has not moved yet is already at its goal.
                same = lambda p, d: p.track == end.track and abs(p.m - end.m) < .002 and p.way == d
                front, back = same(a.at, approach), same(a.back(self.w), -approach)
                if front or back:
                    ride = a.stand(self.w)
                else:
                    target = D.Goal(end.track, end.m, approach)
                    ride = D.drive(self.w, D.Trip(at=a.at, goals=(target,), speed=min(speed or WALK, WALK), sway=0), a.train)
                    front = ride.forward([ride.seconds])[0] > 0
                    self._free(a, ride)
                moving = replace(a, at=ride.place(ride.seconds))
                # Keep the engine's sense of front. Only the standing row may need renumbering.
                parked = b.reverse(self.w) if front == (way is not None) else b
                left, right = (parked, moving) if front else (moving, parked)
                group = Group(left.ids + right.ids, consist.join(left.spec, right.spec), left.at)
                i = len(left.ids)
                ca, ea, cb, eb = group.train.row.joints()[i - 1]
                problem = consist.couples(ca.lay, ea, cb.lay, eb)
                if problem:
                    raise ValueError(problem)
                # Refuse a route that would re-lay the consist down a different branch of a point.
                together = group.stand(self.w).on([0])
                for old, f in ((a, ride.on([ride.seconds])), (b, b.stand(self.w).on([0]))):
                    for k, key in enumerate(old.ids):
                        p, axes = together.body(group.ids.index(key))
                        p0, axes0 = f.body(k)
                        if np.linalg.norm(p - p0) > .005 or np.linalg.norm(axes - axes0) > .002:
                            raise ValueError("Move clear of the turnout before coupling here")
                choices.append(Change(a, (group,), ride, joint(group, i)))
            except ValueError as exc:
                why.append(str(exc))
        if not choices:
            raise ValueError("Cannot couple here. " + " / ".join(dict.fromkeys(why)))
        return self._replace([a, b], min(choices, key=lambda x: x.ride.seconds))

    def shunt(self, engine, car, track, metre):
        """Return editable operations, without changing the caller's yard. Leave the cut and draw clear."""
        y = Yard(self.w, self.groups)
        moves = []
        def take(op, key, **options):
            moves.append((op, key, options))
            return getattr(y, op.lower())(key, **options)

        g = y.of(car)
        if g is not y.of(engine):
            take("COUPLE", engine, other=car)
        g = y.of(car)
        i, j = g.ids.index(car), g.ids.index(engine)
        if i == j:
            raise ValueError("Pick the wagon to leave on the siding")
        # Cars beyond the selected wagon stay behind.
        if i > j and i + 1 < len(g.ids):
            take("SPLIT", g.ids[i + 1])
        elif i < j and i:
            take("SPLIT", car)
        g = y.of(engine)
        if track not in self.w.tracks:
            raise ValueError("Choose a siding on the tracks that are here now")
        if self.w.tracks[track].length < g.train.length + 1:
            raise ValueError(f"The siding is too short. The train needs {g.train.length + 1:.1f} m")
        trip = take("MOVE", engine, track=track, metre=metre)
        if (trip.ride.forward([trip.ride.seconds])[0] > 0) != (i < j):
            raise ValueError("The locomotive would be trapped. Approach from the other end of the wagon")
        cut = g.ids[g.ids.index(car) + 1] if i < j else car
        take("SPLIT", cut)
        loco = y.of(engine)
        lead = loco.back(self.w) if i < j else loco.at
        clear, left, _ = self.w.move(lead, -4.0 if i < j else 4.0)
        if abs(left) > .01:
            raise ValueError("The siding is too short for the locomotive to draw clear")
        take("MOVE", engine, track=clear.track, metre=clear.m, speed=WALK)
        return moves


def discharge(v, tipping):
    """0898a in wagon coordinates. Return samples of the stroke, the share still aboard and the actual World.

    Treat each tub as a side-dumping bed, each side of the hopper saddle as a bin ending over its chute.
    Times are illustrative. The animation step scales the whole pour, including the last fall and settling.
    """
    import math
    from . import carried
    count = int(v.tubs) if tipping else 2
    length = (v.length - .5) / count
    width = v.wide / 2 - .04
    if tipping:
        inside = carried.bed(1.6*width, length-.3, v.high-v.floor-.1, cell=.18)
    else:
        inside = carried.hopper((v.length-.8, width-.15), (v.length-1.6, .76),
                                (v.high-v.floor)*.57, box=(v.high-v.floor)*.4, cell=.18)
    kind = "Gravel" if tipping or v.goods != "grain" else "Grain"
    bins = [carried.Container(inside, kind, v.fill) for _ in range(count)]
    world = carried.World(bins, floor=-.36, cell=.20)
    for i in range(321):
        u = min(i / (34 if tipping else 12), 1.)
        angle = u*math.pi/4
        c, s = math.cos(angle), math.sin(angle)
        matrices = []
        for j in range(count):
            if tipping:
                x = length * (j+.5-count/2)
                matrices.append(np.array([[0, -1, 0, x], [c, 0, -s, -.8*width],
                                          [s, 0, c, v.floor+.04], [0, 0, 0, 1.]]))
            else:
                M = np.eye(4)
                M[:3,3] = 0, (1 if j else -1)*(width+.31), v.floor-.26
                matrices.append(M)
        world.step(carried.Frame(matrices, [[u]]*count), .05 if i else 0.)
        parts = world.parts()
        left = parts["containers"] / max(1e-8, world.given)
        if i % 2 == 0:
            yield u, left, world
            if u == 1 and parts["air"] < .0001 * world.given and left < .03:
                return
