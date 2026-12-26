"""The guided test: what the owner is asked, what every way saw of it, and the text file. No Blender (task 0846f)."""
from __future__ import annotations

import time

STEPS = [
    ("hands off", "Take your hands and feet off everything.", "Wait about 3 seconds."),
    ("wheel left", "Turn the wheel all the way to the LEFT, until it stops.", "Then turn it back to about the middle."),
    ("wheel right", "Turn the wheel all the way to the RIGHT, until it stops.", "Then turn it back to about the middle."),
    ("wheel straight", "Put the wheel straight, as for driving straight on.", "Let it go."),
    ("quarter turn", "Turn the wheel a QUARTER turn to the right and HOLD it there.",
     "The top of the wheel now points to the right. Keep holding while you press the space bar, then let go."),
    ("gas", "GAS pedal (the right one): push it slowly all the way down, let it come up.", "Once is enough."),
    ("brake", "BRAKE pedal (the middle one): push it hard, let it come up.", "It has a rubber block inside: push as hard as you would like to brake."),
    ("clutch", "CLUTCH pedal (the left one): push it slowly all the way down, let it come up.", "Once is enough."),
    ("right paddle", "Pull the RIGHT paddle behind the wheel once.", ""),
    ("left paddle", "Pull the LEFT paddle behind the wheel once.", ""),
    ("buttons", "Press these buttons one by one, in this order:",
     "A, B, X, Y, LB, RB, LSB, RSB, the two small ones (left, then right). Not the Xbox button."),
    ("cross", "Press the cross: UP, then RIGHT, then DOWN, then LEFT.", ""),
    ("gear lever", "Only if you have the gear lever: 1, 2, 3, 4, 5, 6, reverse.", "No gear lever? Just press the space bar."),
    ("pull", "The light pull: the motor pulls the wheel SOFTLY to the middle, 10 seconds.",
     "Keep your fingers out of the spokes. Press P to start it (or the space bar to leave this out)."),
    ("cable", "Pull the wheel's USB cable out of the PC, count to 5, and plug it in again.",
     "Wait until the wheel has turned itself and stands still. Then press the space bar."),
]
AXIS_STEPS = {"wheel left", "wheel right", "gas", "brake", "clutch", "quarter turn"}
RESCAN_S = 2.0


def is_switch(part: str) -> bool:
    return any(w in part for w in ("button", "cross", "gear", "bit "))


def moved(part: str, a, b) -> bool:
    """Is this more than a tremble? 1 % of the way an axis has."""
    if is_switch(part):
        return a != b
    if isinstance(a, float) or isinstance(b, float):
        return abs(a - b) > 0.01
    return abs(a - b) > (3 if part.endswith(("/ lt", "/ rt")) else 655)


class Seen:
    """One part during one step."""

    def __init__(self, value):
        self.first = self.last = self.lo = self.hi = value
        self.values, self.changes = {value}, 0

    def add(self, v):
        if v != self.last:
            self.changes += 1
            if len(self.values) < 20000:
                self.values.add(v)
        self.last, self.lo, self.hi = v, min(v, self.lo), max(v, self.hi)

    def words(self, seconds: float) -> str:
        vs = sorted(self.values)
        step = min((b - a for a, b in zip(vs, vs[1:])), default=0)
        return (f"{self.first} -> lowest {self.lo}, highest {self.hi} -> {self.last}   ({len(vs)} different values, smallest step "
                f"{step:.5g}, {self.changes / max(seconds, 0.001):.0f} changes a second)")


class Run:
    """``tick()`` often, ``key(name)`` for SPACE, BACK, P, Y, N, ESC. ``write`` gets every line of the text file at once."""

    def __init__(self, ways, write, clock=time.perf_counter):
        self.ways, self.write, self.clock = ways, write, clock
        self.i, self.done, self.pull, self.ask = 0, False, None, False
        self.cost = {w.key: [0, 0.0, 0.0] for w in ways}          # looks, seconds, the slowest
        self.there = {w.key: list(w.names) for w in ways}
        self.most = {w.key: max(1, len(w.names)) for w in ways}   # so many devices were there once
        self.scanned = clock()
        self.dead: set = set()
        for w in ways:
            self.write(f"{w.title}: " + ("found" if w.names else "nothing found yet"))
            for line in w.about:
                self.write(line)
        self.begin()

    # one step

    @property
    def step(self):
        return STEPS[self.i]

    def begin(self):
        self.seen, self.events, self.t0, self.ticks = {}, [], self.clock(), 0

    def tick(self):
        if self.done:
            return
        now, step = self.clock(), self.step[0]
        self.ticks += 1
        for w in self.ways:
            if w.key in self.dead:
                continue
            t = self.clock()
            try:
                got = w.read()
            except Exception as e:                                # one way that fails must not stop the others
                self.events.append(f"{w.title}: stopped, {type(e).__name__}: {e}")
                self.dead.add(w.key)
                continue
            s = self.clock() - t
            c = self.cost[w.key]
            c[0], c[1], c[2] = c[0] + 1, c[1] + s, max(c[2], s)
            self.most[w.key] = max(self.most[w.key], len(w.names))
            if w.names != self.there[w.key]:
                self.events.append(f"{now - self.t0:.1f} s  {w.title}: now there: {', '.join(w.names) or 'nothing'}")
                self.there[w.key] = list(w.names)
            for part, v in got.items():
                k = (w.key, part)
                if k not in self.seen:
                    self.seen[k] = Seen(v)
                    continue
                p = self.seen[k]
                if is_switch(part) and v != p.last and len(self.events) < 400:
                    self.events.append(f"{now - self.t0:.1f} s  {w.title}: {part} = {v}")
                p.add(v)
        if now - self.scanned > RESCAN_S and self.pull is None:
            self.scanned = now
            for w in self.ways:
                if len(w.names) < self.most[w.key] and w.key not in self.dead:
                    self.guard(w, w.scan)
        if self.pull is not None and now - self.pull_t > 10.5:
            self.end_pull()

    def guard(self, w, fn):
        try:
            return fn()
        except Exception as e:
            self.events.append(f"{w.title}: {type(e).__name__}: {e}")

    def moved(self) -> list:
        return [(k, p) for k, p in self.seen.items() if moved(k[1], p.lo, p.hi)]

    def report(self):
        name, seconds = self.step[0], self.clock() - self.t0
        self.write("")
        self.write(f"--- {self.i + 1}. {name} ({seconds:.1f} s, {self.ticks / max(seconds, 0.001):.0f} looks a second)")
        for w in self.ways:
            rows = [(part, p) for (key, part), p in self.seen.items() if key == w.key
                    and (moved(part, p.lo, p.hi) or (name in ("hands off", "wheel straight", "quarter turn") and not is_switch(part)))]
            for part, p in rows:
                if not (is_switch(part) and name != "hands off"):  # switches stand in the events below, in their order
                    self.write(f"{w.title}: {part}: {p.words(seconds)}")
            if not any(key == w.key for key, _ in self.seen):
                self.write(f"{w.title}: no device")
            elif not rows and name != "hands off":
                self.write(f"{w.title}: nothing moved")
        for e in self.events:
            self.write("  " + e)

    # keys

    def key(self, name: str):
        if self.done:
            return
        step = self.step[0]
        if name == "ESC":
            self.stop_pull()
            self.report()
            self.write("STOPPED with Esc")
            self.finish()
        elif self.ask and name in ("Y", "N"):
            self.events.append("felt the light pull: " + ("YES" if name == "Y" else "NO"))
            self.ask = False
            self.next()
        elif step == "pull" and name == "P" and self.pull is None and not self.ask:
            self.start_pull()
        elif name == "SPACE" and self.pull is not None:
            self.end_pull()
        elif name == "SPACE" and not self.ask:
            self.next()
        elif name == "BACK" and self.i and self.pull is None and not self.ask:
            self.report()
            self.write("(back: the step before is done again)")
            self.i -= 1
            self.begin()

    def next(self):
        self.report()
        self.i += 1
        if self.i == len(STEPS):
            self.i -= 1
            self.finish()
        else:
            self.begin()

    def finish(self):
        self.write("")
        self.write("--- What one look costs")
        for w in self.ways:
            n, total, slow = self.cost[w.key]
            self.write(f"{w.title}: {1000 * total / max(n, 1):.3f} ms on average, slowest {1000 * slow:.1f} ms, {n} looks")
        for w in self.ways:
            self.guard(w, w.close)
        self.write("END")
        self.done = True

    # the light pull

    def start_pull(self):
        w = next((w for w in self.ways if w.key == "dinput"), None)
        try:
            if w is None:
                raise RuntimeError("DirectInput did not open on this PC")
            self.pull, self.pull_t = w.pull(), self.clock()
            self.events += self.pull.said
        except Exception as e:
            self.pull = None
            self.events.append(f"the light pull could not be made: {e}")
            self.failed = True

    failed = False

    def stop_pull(self):
        if self.pull is not None:
            self.events.append(f"pull stopped after {self.clock() - self.pull_t:.1f} s")
            try:
                self.pull.stop()
            except Exception as e:
                self.events.append(f"stopping the pull: {type(e).__name__}: {e}")
            self.pull = None

    def end_pull(self):
        self.stop_pull()
        self.ask = True

    # the screen: (size, colour, text)

    def lines(self) -> list:
        if self.done:
            return [(34, "head", "Done. Thank you!"), (20, "text", "This window closes by itself. The text file opens."),
                    (20, "text", "Send that file, \"Wheel result.txt\", to the chat.")]
        name, big, small = self.step
        out = [(18, "dim", f"Step {self.i + 1} of {len(STEPS)}"), (32, "head", big), (22, "text", small), (12, "dim", "")]
        if not any(w.names for w in self.ways):
            out += [(22, "warn", "No wheel found yet. Is its USB cable in, its power supply in the socket, and G HUB started?"),
                    (18, "dim", "This keeps looking. Nothing after a minute? Press Esc: the text file says what Windows shows.")]
        if self.pull is not None:
            out.append((26, "go", f"PULLING, {max(0.0, 10 - (self.clock() - self.pull_t)):.0f} s. Turn the wheel a little and let go: does it go back?"))
            foot = "Space bar = stop the pull now"
        elif self.ask:
            out.append((28, "warn", "Did you feel it pull softly to the middle?    Y = yes    N = no"))
            foot = ""
        else:
            foot = "SPACE BAR = done, next step      Backspace = the step before again      Esc = stop"
            if name == "pull" and self.failed:
                out.append((22, "warn", "This wheel's motor could not be started that way. That is an answer too: press the space bar."))
        hits = self.moved()
        out.append((20, "go" if hits else "dim", "I see this moving:" if hits else "Nothing moves yet"))
        for (key, part), p in hits[:11]:
            title = next(w.title for w in self.ways if w.key == key)
            out.append((16, "text", f"{title}:  {part}  =  {p.last}"))
        if len(hits) > 11:
            out.append((16, "dim", f"and {len(hits) - 11} more"))
        if name == "cable":
            out += [(16, "text", e) for e in self.events if "now there" in e][-6:]
        return out + [(12, "dim", ""), (20, "head", foot)]
