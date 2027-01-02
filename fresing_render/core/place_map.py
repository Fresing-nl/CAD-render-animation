"""North-up interactive map. Keep navigation in Web Mercator, measurements in the project's WGS84 local plane."""
from __future__ import annotations

import math

import numpy as np

from . import geo
from .place_shape import Shape


def world(lat, lon):
    return (lon + 180) / 360, math.asinh(math.tan(math.radians(lat))) / (2 * math.pi) + .5


def degrees(x, y):
    return math.degrees(math.atan(math.sinh((max(0., min(1., y)) - .5) * 2 * math.pi))), (x % 1) * 360 - 180


def simplify(points, limit=60):
    """Split at the largest remaining deviation. Include the closing edge in that decision."""
    p = np.asarray(points, float)
    if len(p) <= limit:
        return list(points)
    p = np.vstack((p, p[0]))
    spans = []

    def consider(i, j):
        if j <= i + 1:
            return
        d, q = p[j]-p[i], p[i+1:j]-p[i]
        t = np.clip((q @ d) / (d @ d), 0, 1) if d @ d else np.zeros(len(q))
        error = np.linalg.norm(q - t[:, None] * d, axis=1)
        k = int(error.argmax())
        if error[k]:
            spans.append((error[k], i, i+1+k, j))

    keep = [0]
    consider(0, len(points))
    while spans and len(keep) < limit:
        best = max(spans)
        spans.remove(best)
        _, i, k, j = best
        keep.append(k)
        consider(i, k)
        consider(k, j)
    return [points[i] for i in sorted(keep)]


def size(shape):
    a, b, c, d = shape.box()
    return c-a, d-b


def resized(shape, width, depth):
    if shape.kind == "CIRCLE":
        return Shape("CIRCLE", (), width / 2)
    if shape.kind == "SQUARE":
        return Shape.square(width, depth)
    w, h = size(shape)
    return Shape("LINES", [(x * width / w, y * depth / h) for x, y in shape.points])


class Editor:
    """A draft never writes to the scene. ESC cancels a stroke, Ctrl+Z goes back one change."""
    def __init__(self, lat=55., lon=8., zoom=5):
        self.centre = world(lat, lon)
        self.zoom = zoom
        self.origin = (0, 0)
        self.tool = "MOVE"
        self.area = None
        self.pending = []
        self.history = []
        self.drag = None

    @property
    def scale(self):
        return 256 << self.zoom

    def pixel(self, p):
        return tuple(o + (v-c)*self.scale for o, v, c in zip(self.origin, p, self.centre))

    def point(self, xy):
        return tuple(c + (v-o)/self.scale for c, v, o in zip(self.centre, xy, self.origin))

    def closer(self, xy, step, centre=False):
        at = self.point(xy)
        self.zoom = min(19, max(2, self.zoom + step))
        self.centre = at if centre else tuple(c + a-b for c, a, b in zip(self.centre, at, self.point(xy)))

    def tiles(self, width, height):
        """Only pictures touching the visible region, nearest the middle first."""
        x, y = self.pixel((0, 1))
        n = 1 << self.zoom
        tiles = []
        for i in range(math.floor(-x/256), math.ceil((width-x)/256)):
            for j in range(max(0, math.floor((y-height)/256)), min(n, math.ceil(y/256))):
                a, b = round(x+256*i), round(y-256*(j+1))
                tiles.append(((self.zoom, i % n, j), (a, b)))
        return sorted(tiles, key=lambda t: math.dist((t[1][0]+128, t[1][1]+128), self.origin))

    def outline(self):
        if not self.area:
            return []
        at, s = self.area
        if s.kind == "CIRCLE":
            angle = np.arange(96) * math.pi / 48
            x, y = s.radius*np.cos(angle), s.radius*np.sin(angle)
        else:
            x, y = np.array(s.points).T
        lat, lon = geo.Local(*at).ll(x, y)
        return [self.pixel((a + round(self.centre[0]-a), b)) for a, b in map(world, lat, lon)]

    def _selection(self, points, kind):
        if kind == "CIRCLE":
            at, other = (degrees(*p) for p in points)
            return at, Shape(kind, (), math.hypot(*geo.Local(*at).xy(*other)))
        xs, ys = zip(*points)
        at = degrees((min(xs)+max(xs))/2, (min(ys)+max(ys))/2)
        loc = geo.Local(*at)
        ll = np.array([degrees(*p) for p in points])
        x, y = loc.xy(*ll.T)
        dx, dy = (x.max()+x.min())/2, (y.max()+y.min())/2
        at = tuple(map(float, loc.ll(dx, dy)))
        if kind == "SQUARE":
            return at, Shape.square(float(np.ptp(x)), float(np.ptp(y)))
        return at, Shape(kind, zip(x-dx, y-dy))

    def remember(self):
        self.history = self.history[-99:] + [(self.area, self.pending[:])]

    def undo(self):
        if self.drag:
            self.abort()
        elif self.history:
            self.area, self.pending = self.history.pop()
            self.tool = "LINES" if self.pending else "MOVE"

    def abort(self):
        if self.drag:
            self.area, self.centre = self.drag[2:4]
            self.drag = None
        else:
            self.pending = []
            self.tool = "MOVE"

    def close(self):
        if len(self.pending) >= 3:
            self.remember()
            self.area = self._selection(self.pending, "LINES")
            self.pending = []
            self.tool = "MOVE"

    def begin(self, xy, button="LEFTMOUSE"):
        p = self.point(xy)
        action = self.tool
        points = [p]
        index = 0
        if button == "MIDDLEMOUSE":
            action = "PAN"
        elif button == "RIGHTMOUSE" and action != "MOVE":
            self.abort()
            return
        elif action == "LINES":
            if len(self.pending) >= 3 and math.dist(self.pixel(self.pending[0]), xy) < 10:
                self.close()
            else:
                self.remember()
                self.pending.append(p)
            return
        elif action == "MOVE" and self.area:
            at, s = self.area
            ring = self.outline()
            index = min(range(len(ring)), key=lambda i: math.dist(ring[i], xy))
            if math.dist(xy, ring[index]) < 10:
                if s.kind == "CIRCLE":
                    action, points = "CIRCLE", [world(*at)]
                    points[0] = (points[0][0]+round(p[0]-points[0][0]), points[0][1])
                elif s.kind == "SQUARE":
                    action, points = "SQUARE", [self.point(ring[(index+2) % 4])]
                else:
                    action, points = "CORNER", list(map(self.point, ring))
                    if button == "RIGHTMOUSE":
                        if len(points) > 3:
                            self.remember()
                            points.pop(index)
                            self.area = self._selection(points, "LINES")
                        return
            elif s.kind == "LINES":
                for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
                    d, v = np.subtract(b, a), np.subtract(xy, a)
                    if d @ d and np.linalg.norm(v - d * np.clip(v @ d / (d @ d), 0, 1)) < 7:
                        action, index, points = "CORNER", i+1, list(map(self.point, ring))
                        points.insert(index, p)
                        break
            if action == "MOVE" and s.inside(*geo.Local(*at).xy(*degrees(*p))):
                action = "WHOLE"
        if button != "RIGHTMOUSE":
            self.drag = action, xy, self.area, self.centre, points, index

    def motion(self, xy, end=False):
        if not self.drag:
            return
        action, start, area, centre, points, index = self.drag
        delta = [(b-a)/self.scale for a, b in zip(start, xy)]
        p = self.point(xy)
        if action in ("MOVE", "PAN"):
            x, y = (a-b for a, b in zip(centre, delta))
            self.centre = x, min(1., max(0., y))
        elif action == "WHOLE":
            at, s = area
            self.area = degrees(*(a+b for a, b in zip(world(*at), delta))), s
        elif action == "HAND":
            if math.dist(self.pixel(points[-1]), xy) >= 3:
                points.append(p)
            if len(points) >= 3:
                self.area = self._selection(simplify(points), "LINES")
        elif action == "CORNER":
            points[index] = p
            self.area = self._selection(points, "LINES")
        elif math.dist(start, xy) > 2:
            if action == self.tool == "SQUARE":
                # A Web Mercator pixel is not the same distance north as east on the ellipsoid.
                # Start with equal sides in metres. The two size fields can then change independently.
                corner = geo.Local(*degrees(*points[0]))
                dx, dy = corner.xy(*degrees(*p))
                side = max(abs(float(dx)), abs(float(dy)))
                at = corner.ll(math.copysign(side/2, dx), math.copysign(side/2, dy))
                self.area = tuple(map(float, at)), Shape.square(side)
            else:
                self.area = self._selection([points[0], p], action)
        if end:
            self.drag = None
            if self.area != area:
                new, self.area = self.area, area
                self.remember()
                self.area, self.tool = new, "MOVE"

    def change(self, field, metres):
        if not self.area or not math.isfinite(metres) or not 0 < metres <= 100000:
            raise ValueError("Choose a positive size in metres.")
        at, s = self.area
        w, h = size(s)
        if not w or not h:
            raise ValueError("Draw the area again.")
        if field == "Radius":
            w = h = 2*metres
        elif field == "Width":
            w = metres
        else:
            h = metres
        self.remember()
        self.area = at, resized(s, w, h)
