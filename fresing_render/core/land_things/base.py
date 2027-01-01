"""Details shared by several land families. Dimensions in metres."""

from ..garden_things.base import Thing, oblong

WOOD = "wood#a57b50"
DARK = "wood#755136"
HAY = "straw#ccaa58"
BOTH = (-1, 1)


def access(depth, back=False):
    return lambda a: [oblong(a.w, depth, 0, s * (a.d + depth) / 2) for s in (BOTH if back else (-1,))]


def land(name, draw, size, styles, colours=("green", "blue", "dark_red"), **kw):
    choices = {"style": tuple(styles.split()), **kw.pop("choices", {})}
    return Thing(name, name.replace("_", " ").capitalize(), draw, size, choices=choices, colours=colours, **kw)


def flange(d, x, y, width=0.24):
    d.stand("zinc", (width, width, 0.025), (x, y, 0))
    for s in BOTH:
        for t in BOTH:
            d.bolt("steel", (x + s * width * 0.38, y + t * width * 0.38, 0.024), 0.012)


def slats(d, look, w, depth, z, count, y=0, thickness=0.04):
    n = 1 if d.far else count
    for i in range(n):
        pos = y + ((i + 0.5) / n - 0.5) * depth
        d.box(look, (w, depth / n - 0.007, thickness), (0, pos, z))
        for s in BOTH:
            d.bolt("zinc", (s * (w / 2 - 0.18), pos, z + thickness / 2 - 0.001))
