"""Several trains on the same tracks: what their trips together ask of the turnouts, turntables and traversers (task 0904d; note
``tasks/0904/POINTS-API.md``). No Blender.

One trip alone (``rail_drive.Ride.blades``) knows nothing of the train before it: its blades would go over 5 s before it comes, also when
that is under the other train. So the trips are looked at together, on the film's own time.

A train that drives onto a turntable and off it forwards turns with it by up to half a turn. The bridge turns by just that angle: it may
end with its other end before the track, as a real one does.
"""

from __future__ import annotations

import math

from . import rail_drive as D

SOFT, HOLD, LINE = "soft", "hold", "line"                  # from this key to the next: starts and stops gently, stays, a straight line


def _half(a: float) -> float:
    """The smallest turn that brings a bridge before a track, with either end."""
    return a - math.pi * round(a / math.pi)


def _turned(ride) -> list:
    """[(from second, to second, turntable or traverser, 0, position)] in which the train is on the bridge."""
    w, out = ride.worked, []
    for q, lo, hi in ride._swept():
        if q.move is None:
            for a, b, node, *what in D.zones(w, q.line, lo, hi):
                if w.nodes[node].shape in D.TABLES:
                    out += [(t0, t1, node, *what) for t0, t1 in ride._covers(q, a, b)]
    return out


def together(worked, trips, where: dict) -> tuple:
    """({(turnout, drive): [(frame, how it stands, ``SOFT`` | ``HOLD`` | ``LINE``)]}, [what the user should know]) for all trains of a film.

    ``trips`` = [(``rail_drive.Ride``, second of the trip -> frame)]; ``where`` = {turntable or traverser: its places, rad or m}."""
    trips = list(trips)
    if not trips:
        return {}, []
    first = min(float(at(0.0)) for _r, at in trips)
    rates = sorted((float(at(r.seconds)) - float(at(0.0))) / r.seconds for r, at in trips if r.seconds > 0.0)
    rate = max(rates[len(rates) // 2] if rates else 1.0, 1e-6)                       # frames a second of a trip

    def t(at, s):
        return (float(at(s)) - first) / rate

    def frame(s):
        return first + s * rate

    blades, bridges, moves, angle, start, words = {}, {}, [], {}, {}, []
    for n, (r, at) in enumerate(trips):
        for into, rows in ((blades, r.passes), (bridges, _turned(r))):
            for a, b, node, drive, pos in rows:
                into.setdefault((node, drive), []).append((t(at, a), t(at, b), pos, n))
        for q in r.stretches:
            if q.move is not None:
                m = D.Move(t(at, q.move.t0), t(at, q.move.t1), q.move.id, q.move.sets, q.move.at, q.move.angle, q.move.shift)
                moves.append(m)
                angle[m.t0, m.t1, m.id] = m.angle
    for key, rows in blades.items():                       # as the first train there found them
        start[key] = trips[min(rows)[3]][0].blades[key][0][1]
    for key, rows in bridges.items():
        r = trips[min(rows)[3]][0]
        start[key] = min([(q[0], q[3]) for q in r.bridges if q[2] == key[0]] + [(q[0], q[4]) for q in _turned(r) if q[2] == key[0]])[1]

    for what, table in ((blades, False), (bridges, True)):
        for (node, _drive), rows in what.items():
            rows = sorted(rows)
            for i, (a, b, pos, n) in enumerate(rows):
                late = next((q for q in rows[i + 1:] if q[0] < b - 1e-6 and q[3] != n and (table or q[2] != pos)), None)
                if late is not None:
                    words.append(f"Two trains are on {worked.name(node)} at the same time, at frame {frame(late[0]):.0f}")
                    break

    def flat(what):
        return [(a, b, node, drive, pos) for (node, drive), rows in what.items() for a, b, pos, _n in rows]

    out = {k: [(frame(s), v, LINE) for s, v in rows] for k, rows in D.blades(worked, flat(blades), start).items()}
    done = D.bridges(worked, flat(bridges), moves, start)
    for (node, drive), rows in bridges.items():
        if node not in where:
            continue
        mine, at = [q for q in done if q[2] == node], where[node]
        stood = min(rows)[2] if not mine or min(rows)[0] < mine[0][0] else mine[0][3]
        now, keys = float(at[stood]), [(first, float(at[stood]), HOLD)]
        for t0, t1, _node, _was, pos in mine:
            if worked.nodes[node].shape == "table":
                now = D.wrap(now)                          # (a whole turn back while it lies still: nobody sees it, and it never winds up)
                new = now + angle.get((t0, t1, node), _half(at[pos] - now))
            else:
                new = float(at[pos])
            keys += [(frame(t0), now, SOFT), (frame(t1), new, HOLD)]
            now = new
        out[node, drive] = keys
    return out, list(dict.fromkeys(words))
