"""What a tool carries (task 0891h), drawn out of ``goods.py``."""
from ._kit import Shape, apart, goods                                # noqa: F401


def draw(v):
    # On a forklift the repeated bricks and bags share the machine budget.
    return apart(goods.make(v.part, v, compact=True))


def slings(v):
    """Four chains from a hook down to a load's upper corners, or two round it. 0 = the hook's bowl; ``sizes`` = between them along and across, down."""
    from ._kit import Bench, tube
    b = Bench(v)
    a, w, h = v.sizes
    for p in {(x, y) for x in (a / 2, -a / 2) for y in (w / 2, -w / 2)}:
        b.add(tube("SLING", "steel" if a else "orange_plate", [(0, 0, 0), (*p, -h)], .008 if a else .014, v.pick(8, 5, 3)))
    b.add(tube("SLING RING", "steel", [(0, .035, .0), (0, .05, -.06), (0, 0, -.10), (0, -.05, -.06), (0, -.035, 0)], .011, v.pick(8, 6, 3)))
    return b.done()


MODULES = (Shape("load", "Load", draw, asks=("part",)), Shape("slings", "Slings", slings, asks=("sizes",)))
