"""Study 0635 prototype: the generator's own random numbers (would be part of ``core/workshop_gen.py``).

Why not Python's ``random``: "a seed gives the same workshop back" has to hold on every PC, in every later version of
the app and of Python, and (for a 3D page that regenerates) in JavaScript. ``random.Random`` promises that only for
``random()`` itself, not for ``choice`` / ``randint`` / ``shuffle`` / ``gauss`` and not for a text seed. So: SplitMix64
(20 lines, public domain algorithm), seeded from the text "<seed>/<stream>" by FNV-1a – whole-number arithmetic only.

**One stream per rule group** (``Rng(seed, "doors")``, ``Rng(seed, "lamps")`` …): a later rules version that draws one
more number for the lamps does not move the doors of the same seed.
"""

from __future__ import annotations

M64 = (1 << 64) - 1


def fnv1a(text: str) -> int:
    h = 0xCBF29CE484222325
    for b in text.encode("utf-8"):
        h = ((h ^ b) * 0x100000001B3) & M64
    return h


class Rng:
    def __init__(self, seed, stream: str = ""):
        self.s = fnv1a(f"{seed}/{stream}")

    def bits(self) -> int:
        self.s = (self.s + 0x9E3779B97F4A7C15) & M64
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
        return z ^ (z >> 31)

    def u(self) -> float:
        """0 <= u < 1, 53 bits – the same float everywhere."""
        return (self.bits() >> 11) / float(1 << 53)

    def between(self, a: float, b: float) -> float:
        return a + (b - a) * self.u()

    def stepped(self, a: float, b: float, step: float) -> float:
        """A value from a … b on a module (a wall length on 0.5 m, a door on 0.25 m)."""
        n = int(round((b - a) / step))
        return round(a + step * self.below(n + 1), 6)

    def below(self, n: int) -> int:
        return min(n - 1, int(self.u() * n)) if n > 0 else 0

    def pick(self, items):
        items = list(items)
        return items[self.below(len(items))]

    def weighted(self, pairs):
        """pairs = [(item, weight), …]"""
        pairs = list(pairs)
        t = self.u() * sum(w for _i, w in pairs)
        for item, w in pairs:
            t -= w
            if t < 0:
                return item
        return pairs[-1][0]

    def chance(self, p: float) -> bool:
        return self.u() < p
