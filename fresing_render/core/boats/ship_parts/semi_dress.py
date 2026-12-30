"""Where the gear of ``platform_units`` stands on a half-sunk platform (task 0890c, round 2): a lane along both edges of her deck with pipes, lamps, hoses and signs; inboard of it what the crew works
with, in rows, by chance but the same every time; people; on the gallery along her side the hoses and boards. Nothing where something else stands (``busy`` = its rooms), so a load
takes the place it needs. The middle of the deck stays free.
"""
import math

import numpy as np

from .. import ship_kit as K

E = np.array
HALF = math.pi / 2
RACK, POST, WALL = 2.9, 1.95, .55                                       # m from the deck's edge: the pipes along her deck, the lamp posts, what stands at the rail
#        unit, its choices, length along the ship, breadth, how often
STOCK = (("deck_winch", {"tone": "red"}, 2.6, 2.6, 3), ("deck_winch", {"tone": "yellow"}, 2.6, 2.6, 1), ("power_pack", {"tone": "red"}, 4.2, 1.7, 2), ("power_pack", {"tone": "box"}, 4.2, 1.7, 1), ("basket", {"tone": "yellow"}, 4.0, 1.9, 3),
         ("basket", {"tone": "orange"}, 4.0, 1.9, 1), ("hose_reel", {"tone": "yellow", "size": 2.2}, 4.2, 1.9, 2), ("hose_reel", {"tone": "gear", "size": 1.6}, 3.2, 1.9, 1), ("bottle_rack", {}, 2.1, 1.1, 2), ("steel_pile", {}, 6.4, 2.6, 2),
         ("rope_coil", {"tone": "rope"}, 3.0, 2.0, 2), ("rope_coil", {"tone": "box"}, 3.0, 2.0, 1), ("drums", {"tone": "box"}, 1.7, 1.7, 1), ("drums", {"tone": "red"}, 1.7, 1.7, 1), ("small_store", {"tone": "white"}, 2.8, 2.8, 2), ("small_store", {"tone": "orange"}, 2.8, 2.8, 1),
         ("container", {"long": 6.06, "tone": "red"}, 6.4, 2.7, 2), ("container", {"long": 6.06, "tone": "white"}, 6.4, 2.7, 2), ("container", {"long": 6.06, "tone": "box"}, 6.4, 2.7, 1), ("scaffold", {}, 1.9, 3.0, 1))
POSES = ("STANDING", "POINTING", "WALKING", "PANEL")


class Room:
    """What is taken on deck, from above."""

    def __init__(self, busy, z):
        self.boxes = [b[:4] for b in busy if b[4] < z + 1.1 and b[5] > z + .3]
        self.high = [b for b in busy if b[4] >= z + 1.1]

    def free(self, x0, x1, y0, y1, by=.35, top=None) -> bool:
        if any(b[0] < x1 + by and b[1] > x0 - by and b[2] < y1 + by and b[3] > y0 - by for b in self.boxes):
            return False
        return top is None or not any(b[0] < x1 and b[1] > x0 and b[2] < y1 and b[3] > y0 and b[4] < top for b in self.high)

    def take(self, x0, x1, y0, y1):
        self.boxes.append((x0, x1, y0, y1))


def _somebody(rng, x, y, z, turn, many, pose=None):
    many.append(("worker", {"pose": pose or POSES[int(rng.integers(4))], "wears": "OFFSHORE" if rng.random() < .72 else "WORKSHOP", "look": int(rng.integers(4))}, [(x, y, z, turn)]))


def somebody(seed, x, y, z, turn, many, pose="STANDING"):
    """One of the crew at a place, always the same one there."""
    _somebody(np.random.default_rng(seed), x, y, z, turn, many, pose)


def deck(a, v, many, taken=(), much=1.0):
    """On the main deck ``a``. ``taken`` = [(x, y, half size)] of what the hull itself has put there."""
    if K.light() or much <= 0:
        return
    z, w, rng = a.z, a.half, np.random.default_rng(17)
    room = Room(v.busy, z)
    for x, y, r in taken:
        room.take(x - r, x + r, y - r, y + r)
    if v.house_to > v.house_from:                                      # before the doors of the house it stays free
        room.take(v.house_from - 3.2, v.house_to + 1.0, -w + 4, w - 4)
    kinds = [k for k in STOCK for _ in range(k[4])]
    for s in (-1, 1):
        inn = -s * HALF                                                # looks inboard
        for x in np.arange(a.x0 + 9.0, a.x1 - 4, 23.0):                 # lamp posts: over the lane, never under a boom or a boat
            y = s * (w - POST)
            for x_ in (x, x + 2.5, x - 2.5, x + 5):
                if room.free(x_ - .3, x_ + .3, y - .8, y + .8, .1, z + 8.6):
                    many.append(("deck_lamp", {"high": 8.0}, [(x_, y, z, inn)]))
                    room.take(x_ - .4, x_ + .4, y - .4, y + .4)
                    break
        for i, t in enumerate((.16, .47, .52, .80)):                   # the great reels with hoses for fuel and water, that supply ships are coupled to
            x, y = a.x0 + t * a.length, s * (w - 1.75)
            x = next((q for q in (x, x + 4, x - 4, x + 8) if room.free(q - 2.0, q + 2.0, y - 1.0, y + 1.0, .1)), None)
            if x is not None and (a.length > 60 or i in (0, 3)):
                many.append(("hose_reel", {"tone": "yellow" if i % 2 else "red", "size": 3.0}, [(x, y, z, 0.0 if i % 2 else math.pi)]))
                room.take(x - 1.7, x + 1.7, y - 1.0, y + 1.0)
        step = 3.0                                                     # pipes and cables, in runs; between two runs one walks through
        X = np.arange(a.x0 + 6.0, a.x1 - 6.0, step)
        y = s * (w - RACK)
        ok = [i % 9 != 8 and room.free(x, x + step, y - .65, y + .65, .1) for i, x in enumerate(X)]
        for i, x in enumerate(X):
            first, last = not (i and ok[i - 1]), not (i + 1 < len(X) and ok[i + 1])
            if not ok[i] or first and last:
                continue
            many.append(("edge_pipes", {}, [(x + step / 2, y, z, s * HALF)]))
            many += [("edge_pipes_end", {"way": "on" if e * s < 0 else "back"}, [(x + (step if e > 0 else 0), y, z, s * HALF)]) for e, there in ((-1, first), (1, last)) if there]
            room.take(x, x + step, y - .65, y + .65)
        y = s * (w - WALL)
        for name, x0, every, half in (("hydrant", 5.0, 26.0, .9), ("tank_vents", 12.0, 15.0, 1.0), ("sign_boards", 8.5, 31.0, .8), ("hung", 18.0, 29.0, .5)):
            for x in np.arange(a.x0 + x0, a.x1 - 3, every):
                if not room.free(x - half, x + half, y - .45, y + .45, .05):
                    continue
                if name == "hung":
                    many += [("hung_hose", {"tone": "red" if (x // every) % 2 else "yellow"}, [(x + d, s * (w - .30), z + 1.02, inn) for d in ((0.0, .7) if (x // 7) % 2 else (0.0,))])]
                elif name == "sign_boards":
                    many.append((name, {}, [(x, s * (w - .32), z + .42, inn)]))
                else:
                    many.append((name, {}, [(x, s * (w - WALL - (.35 if name == "tank_vents" else 0)), z, inn)]))
                room.take(x - half, x + half, y - .5, y + .5)
        # what they work with, in rows along the lane
        for row, (out, share) in enumerate(((6.4, .95), (10.8, .80), (15.4, .55), (20.2, .30))):
            if w - out < 9:
                continue
            x = a.x0 + 7.0 + 3 * row
            last = None
            while x < a.x1 - 6:
                name, own, l, b, _n = kinds[int(rng.integers(len(kinds)))]
                y = s * (w - out) + s * rng.uniform(-.25, .25)
                if name == last:
                    continue
                if x + l > a.x1 - 4 or not room.free(x, x + l, y - b / 2, y + b / 2, .4, z + 5.6 if name == "scaffold" else None) or rng.random() > share * much:
                    x += 1.3
                    continue
                turn = (0.0 if rng.random() < .5 else math.pi) + rng.uniform(-.035, .035)
                many.append((name, own, [(x + l / 2, y, z, turn)]))
                if name == "container" and rng.random() < .4:
                    many.append((name, {**own, "tone": ("white", "orange", "red")[int(rng.integers(3))]}, [(x + l / 2, y, z + 2.60, turn)]))
                room.take(x, x + l, y - b / 2, y + b / 2)
                last = name
                if rng.random() < .42:                                 # somebody is at work on it, on the side of the lane or before it
                    e = 1 if rng.random() < .6 else -1
                    px, py = x + l * rng.uniform(.2, .8), y + e * s * (b / 2 + .55)
                    if room.free(px - .2, px + .2, py - .2, py + .2, 0):
                        _somebody(rng, px, py, z, -e * s * HALF + rng.uniform(-.5, .5), many)
                x += l + (.7 + 2.2 * rng.random() if rng.random() < .75 else 5 + 6 * rng.random())
    # between the two rows, where a load would stand: a few heaps of what is needed next; none when something is carried (its rooms are taken)
    n = round(a.length * (2 * w - 46) / 900 * much)
    for _ in range(max(0, n)):
        cx, cy = rng.uniform(a.x0 + 10, a.x1 - 12), rng.uniform(-(w - 25), w - 25)
        if not room.free(cx - 7, cx + 7, cy - 5, cy + 5, 1.0):
            continue
        for dx, dy in ((-3.4, -1.6), (3.4, -1.4), (-3.2, 1.9), (3.6, 2.0)):
            name, own, l, b, _n = kinds[int(rng.integers(len(kinds)))]
            if name == "scaffold" or rng.random() < .25:
                continue
            many.append((name, own, [(cx + dx, cy + dy * (1.0 if b < 2.7 else 1.2), z, rng.uniform(-.06, .06))]))
        room.take(cx - 7, cx + 7, cy - 4, cy + 4)
        for k in range(int(rng.integers(1, 4))):
            _somebody(rng, cx - 1.2 + 1.1 * k, cy + 4.0 + rng.uniform(-.2, .4), z, -HALF + rng.uniform(-.7, .7), many)
    for s in (-1, 1):
        for x in (a.x0 + .31 * a.length, a.x0 + .58 * a.length):       # by twos and threes at the rail, looking out
            for i in range(3 if s > 0 else 2):
                px, py = x + .85 * i + rng.uniform(-.1, .1), s * (w - .75)
                if room.free(px - .2, px + .2, py - .2, py + .2, 0):
                    _somebody(rng, px, py, z, s * HALF + rng.uniform(-.6, .6), many, "STANDING")


def roof(x0, x1, y0, y1, z, many, seed, shut=(), house=False):
    """On the flat roof of a plant house: what is kept there, its lamp, somebody. ``shut`` = [(x0, x1, y0, y1)] of what stands there already. ``house``: over cabins, nothing that works on deck."""
    if K.light() or min(x1 - x0, y1 - y0) < 3.4:
        return
    rng, taken = np.random.default_rng(seed), [*shut]
    small = [k for k in STOCK if (k[0] in ("small_store", "bottle_rack", "drums", "rope_coil") if house else k[0] not in ("scaffold", "steel_pile", "container"))]
    for _ in range(120):
        name, own, l, b, _n = small[int(rng.integers(len(small)))]
        if len(taken) - len(shut) >= max(2, (x1 - x0) * (y1 - y0) / (60 if house else 26)) or x1 - x0 < l + 1.65 or y1 - y0 < b + 1.65:
            continue
        x, y = rng.uniform(x0 + .8 + l / 2, x1 - .8 - l / 2), rng.uniform(y0 + .8 + b / 2, y1 - .8 - b / 2)
        q = (x - l / 2, x + l / 2, y - b / 2, y + b / 2)
        if any(t[0] < q[1] + .5 and t[1] > q[0] - .5 and t[2] < q[3] + .5 and t[3] > q[2] - .5 for t in taken):
            continue
        taken.append(q)
        many.append((name, own, [(x, y, z, 0.0 if rng.random() < .5 else math.pi)]))
    for _ in range(12):
        x, y = rng.uniform(x0 + .6, x1 - .6), rng.uniform(y0 + .6, y1 - .6)
        if not any(t[0] < x + .35 and t[1] > x - .35 and t[2] < y + .35 and t[3] > y - .35 for t in taken):
            _somebody(rng, x, y, z, rng.uniform(-3, 3), many)
            break


def gallery(X, y, s, z, many, shut=()):
    """On a wall along the ship, over a walk at height ``z``: hoses on their hooks, boards with signs, somebody who walks there."""
    if K.light():
        return
    out, rng = s * HALF, np.random.default_rng(5)
    for i, x in enumerate(X):
        if any(a < x < b for a, b in shut):
            continue
        if i % 3 == 0:
            many.append(("hung_hose", {"tone": ("yellow", "rubber", "red")[(i // 3) % 3]}, [(x, y, z + 1.55, out)]))
        elif i % 3 == 1:
            many.append(("sign_boards", {}, [(x, y, z + 1.25, out)]))
        elif i % 6 == 2:
            _somebody(rng, x, y + s * .62, z, 0.0 if i % 12 == 2 else math.pi, many, "WALKING")
