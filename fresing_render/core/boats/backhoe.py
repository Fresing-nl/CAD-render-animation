"""Backhoe motion (0890e4). Lengths in metres, angles absolute, positive up.
Local origin at the ring on deck. Only the hull moves relative to the bed.
The controls are elapsed times, not independent joint angles.
"""

import itertools
import math
from dataclasses import dataclass
from functools import cached_property, lru_cache

import manifold3d as m3
import numpy as np

from .ship_form import Area
from .ship_pontoon import Barge

# At work. Relieving the feet adds 250 mm to the immersion.
SIZES = ((35.87, 9.8, 2.5, 1.15), (48, 16.8, 2.9, 1.35), (72, 20.4, 5.5, 3.14))
SCOOP = (
    (0, 0, -6, -61, -73),
    (3, 0, -3, -78, -111),
    (6, 0, 0, -98, -159),
    (12, 0, 52, -55, -122),
    (18, 90, 52, -55, -122),
    (21, 90, 52, -55, -65),
    (23, 90, 52, -55, -122),
    (28, 0, 52, -55, -122),
    (34, 0, -6, -61, -73),
)
# Section of loose soil in bucket coordinates, including the small mound at the lip.
BITE = np.array([(0.04, 0.55), (0.41, 1.46), (1, 1.44), (1.87, 0.08), (1.2, -0.32), (0.3, -0.17)])
_next = np.roll(BITE, -1, axis=0)
_cross = BITE[:, 0] * _next[:, 1] - BITE[:, 1] * _next[:, 0]
BITE_AREA = abs(_cross.sum()) / 2
BITE_CENTRE = _cross @ (BITE + _next) / (3 * _cross.sum())

STEP = (0, 60, 120, 210, 250, 270, 310, 330, 360)


def ease(t, a, b):
    f = min(1.0, max(0.0, (t - a) / (b - a)))
    return f * f * (3 - 2 * f)


def vector(angle, along, normal=0, side=0):
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    return np.array([along * c - normal * s, side, along * s + normal * c])


@dataclass(frozen=True)
class Plan:
    length: float
    beam: float
    working: float  # deck above water on the feet
    mode: str
    scoop: float
    step: float
    fill: float  # earlier loads in percent of useful capacity

    def size(self, a, b, c):
        return float(np.interp(self.length, [s[0] for s in SIZES], (a, b, c)))

    @property
    def walking(self):
        return self.mode in ("ahead", "astern")

    @property
    def k(self):
        return self.size(2 / 3, 1, 1.6)

    @property
    def g(self):
        return self.size(2 / 3, 1, 1.25)

    @property
    def travel(self):
        return 3 * self.g

    @property
    def ease_down(self):
        return 0.25 * (ease(self.step, 0, 48) - ease(self.step, 336, 360)) if self.walking else 0.0

    @property
    def water(self):
        return -self.working + self.ease_down

    @property
    def bed(self):
        return -9 * self.k + self.ease_down

    @property
    def advance(self):
        return (1 if self.mode == "ahead" else -1) * self.travel * ease(self.step, 120, 210) if self.walking else 0.0

    @property
    def bow(self):
        return 3.5 * self.k

    @property
    def stern(self):
        return self.bow - self.length

    @property
    def front(self):
        return -9 * self.k, self.beam / 2 - 2 * self.g

    @property
    def rail(self):
        return self.stern + 4.5 * self.g

    @property
    def carrier(self):
        start = self.rail + (self.travel if self.mode != "astern" else 0.0)
        return start - self.advance * (1 - ease(self.step, 270, 310))

    @property
    def legs(self):
        x, y = self.front
        a = b = self.bed - 0.5
        if self.walking:
            a += self.jack(False)[0]
            b += self.jack(True)[0]
        return ((x, -y, a), (x, y, a), (self.carrier, 0, b))

    def jack(self, rear):
        """Vertical travel, lower collar height, upper lock engaged.
        Two indexed pulls with the fixed dog holding during each reset.
        The collars never move under a fixed grip on the same pole.
        """
        if not self.walking:
            return 0.0, 1.5, True
        t = self.step
        if t < 48 or t >= 336:
            return 0.0, 1.5 + self.ease_down, t in (0, 360)
        a, b, c, d = (250, 270, 310, 330) if rear else (60, 120, 210, 250)
        if t < a:
            return 0.0, 1.75 - ease(t, 48, a), True
        if t >= d:
            return 0.0, 0.75 + ease(t, d, 336), True
        if b <= t < c:
            return 1.25, 1.25, True
        # The downstroke plays the lifting sequence backwards.
        u = (t - a) / (b - a) if t < b else (d - t) / (d - c)
        lift = 0.75 * ease(u, 0, 0.4) + 0.5 * ease(u, 0.6, 1)
        return lift, 0.75 + lift - 0.75 * ease(u, 0.4, 0.6), 0.4 <= u <= 0.6 or u == 0

    @property
    def pole(self):
        return self.size(16, 24, 40)

    @property
    def wells(self):
        x, y = self.front
        w = 0.8 * self.g
        return [(x - w, x + w, t - w, t + w) for t in (-y, y)] + [(self.rail - self.g, self.rail + self.travel + self.g, -w, w)]

    @cached_property
    def angles(self):
        if not self.walking:
            for a, b in itertools.pairwise(SCOOP):
                if self.scoop <= b[0]:
                    u = ease(self.scoop, a[0], b[0])
                    return tuple(x + (y - x) * u for x, y in zip(a[1:], b[1:]))
        # Inverse two-link solution. Anchor the tooth BEFORE transferring support.
        r = 16 * self.k - (self.travel if self.mode == "astern" else 0.0) - self.advance
        z = self.bed + 1.5 * self.k * ease(self.step, 250, 270)
        x, _, h = np.array([r, 0, z]) / self.k - vector(-100, 2.4) - [1, 0, 2.8]
        bend = math.acos((x * x + h * h - 12**2 - 9**2) / (2 * 12 * 9))
        boom = math.atan2(h, x) + math.atan2(9 * math.sin(bend), 12 + 9 * math.cos(bend))
        return 0, math.degrees(boom), math.degrees(boom - bend), -100

    @cached_property
    def pins(self):
        # Unscaled, in the turning plane. The curl linkage is a parallelogram.
        _yaw, a, s, c = self.angles
        heel = np.array([1.0, 0, 2.8])
        elbow = heel + vector(a, 12)
        wrist = elbow + vector(s, 9)
        rocker = wrist - vector(s, 1.5)
        lug = vector(c + 115, 1.25)
        return {
            "heel": heel,
            "elbow": elbow,
            "wrist": wrist,
            "rocker": rocker,
            "knee": rocker + lug,
            "lug": wrist + lug,
            "tooth": wrist + vector(c, 2.4),
            "lift": heel + vector(a, 5.5, 0.4),
            "saddle": heel + vector(a, 7, 1.4),
            "tail": elbow - vector(s, 2.25),
            "curl": elbow + vector(s, 0.8, 0.85),
        }

    @property
    def rotation(self):
        y = math.radians(self.angles[0])
        return np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]])

    def point(self, at):
        return self.rotation @ self.pins[at] * self.k

    @property
    def bite(self):
        return min(5 * self.k**3, 19.0)

    @property
    def bite_centre(self):
        return self.rotation @ (self.pins["wrist"] + vector(self.angles[3], *BITE_CENTRE)) * self.k

    @property
    def retained(self):
        return 0 if self.walking else self.bite * (ease(self.scoop, 0, 6) - ease(self.scoop, 18.5, 20.4))

    @property
    def landed(self):
        return 0 if self.walking else self.bite * ease(self.scoop, 19.3, 21.2)


class Pontoon(Barge):
    """Three open trunks. The load transferred to the bed is lost displacement."""

    def __init__(self, v):
        self.length, self.beam, self.depth = v.length, v.beam, v.depth
        self.cuts = (v.length, v.beam, v.depth - v.draught, v.mode, v.scoop, v.step, v.fill)
        p = self.plan = Plan(*self.cuts)
        self.draught = v.draught + p.ease_down
        self.stern, self.bow = -v.length / 2 + p.advance, v.length / 2 + p.advance
        self.water = lru_cache(8)(self._water)
        self.why = ()
        if self.beam < 9.6 * p.g or self.beam / 2 + 1.9 > 10.9 * p.k:
            self.why = (("This width leaves too little room for the legs or puts the barge beyond the bucket", ("beam", "length")),)

    def edge(self, x):
        return self.beam / 2 if self.stern <= x <= self.bow else 0.0

    def areas(self):
        return (Area("main", self.stern, self.bow, self.deck(0), self.beam / 2),)

    def outline(self):
        a, b, y, d = self.stern, self.bow, self.beam / 2, 0.9 * self.plan.g
        return [(a, -y + d), (a + d, -y), (b - d, -y), (b, -y + d), (b, y - d), (b - d, y), (a + d, y), (a, y - d)]

    def solid(self, fine):
        section = m3.CrossSection([self.outline()])
        for a, b, c, d in self.plan.wells:
            section -= m3.CrossSection.square((b - a, d - c)).translate((self.bow - self.plan.bow + a, c))
        return section.extrude(self.depth).translate((0, 0, -self.draught))

    @property
    def support(self):
        return self.water(self.draught + 0.25 - self.plan.ease_down).weight - self.water().weight

    def body(self):
        return 0.21 * self.solid(()).volume()
