"""Task 0594 prototype (branch only, the candidate ``core/cell.py``): ONE cell clock for several machines.

Every machine is a small program – a Python generator here, a list of rows in the app – that yields four kinds of
steps:

* ``Do(seconds, what, ...)``   – an activity of known length: a robot routine (its planner's estimate), a G-code
                                  program (the app's own timing), a door, a vise (a lead motion's seconds);
* ``Until(t, what)``           – an activity that ends at a known time (a conveyor bringing a part up);
* ``Wait(signal)``             – stop until another machine says ``signal`` (its next time for this machine);
* ``Say(signal)``              – tell the others, now.

``solve`` runs them on one clock, always the machine that is furthest behind first, and gives the timetable: every
activity with its start and end, every signal with its time, and every take / give of a workpiece. A machine that
waits for something nobody will ever say is reported in words (a deadlock), never a hang.

Signals count: the n-th ``Wait("taken")`` of a machine is answered by the n-th ``Say("taken")`` (each waiter keeps its
own count). That is the handshake of a PLC's step chain, without a PLC.
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass, field


@dataclass
class Do:
    seconds: float
    what: str
    kind: str = ""                     # "robot" / "gcode" / "joint" / "lane" … – what the bake does with it
    data: dict = field(default_factory=dict)
    effects: list = field(default_factory=list)   # [(seconds into it, "take" | "give", part, holder)]


@dataclass
class Until:
    t: float
    what: str
    kind: str = ""
    data: dict = field(default_factory=dict)


@dataclass
class Wait:
    signal: str


@dataclass
class Say:
    signal: str


@dataclass
class Row:
    machine: str
    what: str
    t0: float
    t1: float
    kind: str = ""
    data: dict = field(default_factory=dict)


class Deadlock(RuntimeError):
    pass


@dataclass
class Timetable:
    rows: list                 # [Row] – activities, in start order
    waits: list                # [Row] – the time each machine stood waiting (what = the signal)
    signals: list              # [(t, signal, machine)]
    hands: list                # [(t, "take" | "give", part, holder, machine)]
    end: float

    def of(self, machine):
        return [r for r in self.rows if r.machine == machine]

    def busy(self, machine) -> float:
        return sum(r.t1 - r.t0 for r in self.of(machine))

    def waited(self, machine) -> float:
        return sum(r.t1 - r.t0 for r in self.waits if r.machine == machine)


def solve(machines: dict, limit: float = 1e6) -> Timetable:
    """``machines``: {name: generator}. Runs them all on one clock; raises ``Deadlock`` in words."""
    said: dict = {}                    # signal -> [times]
    used: dict = {}                    # (machine, signal) -> how many it has had
    rows, waits, signals, hands = [], [], [], []
    clock = {m: 0.0 for m in machines}
    blocked: dict = {}                 # machine -> (signal, since)
    gens = dict(machines)
    reply = {m: None for m in machines}
    heap = [(0.0, i, m) for i, m in enumerate(machines)]
    heapq.heapify(heap)
    order = {m: i for i, m in enumerate(machines)}

    def wake(signal):
        for m, (sig, since) in list(blocked.items()):
            if sig == signal:
                k = used.get((m, sig), 0)
                if k < len(said.get(sig, ())):
                    del blocked[m]
                    heapq.heappush(heap, (clock[m], order[m], m))

    while heap:
        t, _o, m = heapq.heappop(heap)
        if m not in gens or m in blocked:
            continue
        g = gens[m]
        while True:
            try:
                step = g.send(reply[m])
            except StopIteration:
                del gens[m]
                break
            reply[m] = None
            now = clock[m]
            if isinstance(step, Do):
                t1 = now + float(step.seconds)
                rows.append(Row(m, step.what, now, t1, step.kind, dict(step.data)))
                for dt, how, part, holder in step.effects:
                    hands.append((now + dt, how, part, holder, m))
                clock[m] = t1
            elif isinstance(step, Until):
                t1 = max(now, float(step.t))
                if t1 > now + 1e-9:
                    rows.append(Row(m, step.what, now, t1, step.kind, dict(step.data)))
                clock[m] = t1
            elif isinstance(step, Say):
                said.setdefault(step.signal, []).append(now)
                signals.append((now, step.signal, m))
                wake(step.signal)
            elif isinstance(step, Wait):
                k = used.get((m, step.signal), 0)
                times = said.get(step.signal, [])
                if k < len(times):
                    used[(m, step.signal)] = k + 1
                    t1 = max(now, times[k])
                    if t1 > now + 1e-9:
                        waits.append(Row(m, step.signal, now, t1, "wait"))
                    clock[m] = t1
                    reply[m] = t1
                else:                                          # not said yet: park, try again when it is
                    blocked[m] = (step.signal, now)
                    g_hold = step
                    gens[m] = _resume(g, g_hold)
                    break
            else:
                raise TypeError(f"{m}: unknown step {step!r}")
            if clock[m] > limit:
                raise Deadlock(f"{m} runs past {limit:g} s")
            if heap and heap[0][0] < clock[m]:                 # someone else is further behind: let them go first
                heapq.heappush(heap, (clock[m], order[m], m))
                break
    if blocked:
        said_txt = "; ".join(f"{m} waits for '{s}' since {t:.1f} s" for m, (s, t) in blocked.items())
        raise Deadlock(f"The cell stops: {said_txt} – nobody says it any more")
    rows.sort(key=lambda r: (r.t0, order[r.machine]))
    signals.sort()
    hands.sort(key=lambda h: h[0])
    end = max([r.t1 for r in rows] + [0.0])
    return Timetable(rows, waits, signals, hands, end)


def _resume(g, step):
    """A generator that first asks ``step`` again, then goes on with ``g`` (a parked Wait)."""
    reply = yield step
    while True:
        try:
            nxt = g.send(reply)
        except StopIteration:
            return
        reply = yield nxt
