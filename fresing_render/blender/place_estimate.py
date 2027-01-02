"""Estimate Make before it starts. Only two numbers, time and memory factors, stay on this PC."""
from __future__ import annotations

import json
import math
import os
import tempfile
import time
from functools import lru_cache

from ..core import clash_pool, place_outline


@lru_cache(maxsize=2)
def _area(text):
    try:
        shape = place_outline.read(text)
        return abs(shape.area_m2()) / 1e6 if shape else None
    except ValueError:
        return None  # Make itself will explain an invalid outline


def cost(mk, sq, pic, lighter=False):
    """Uncalibrated seconds and extra MiB. The terrain still spans the full fetch rectangle."""
    area = sq.km2
    cut = _area(getattr(mk, "place_shape", ""))
    share = min(1., cut / area) if cut else 1.
    counts = pic.counts if pic and pic.square == sq else dict(building=200*area, road=45*area, water=4*area)
    houses = counts.get("building", 0) * share
    streets = counts.get("road", 0) * share
    ponds = (counts.get("water", 0) + counts.get("river", 0)) * share
    gardens = houses if mk.place_gardens and not lighter else 0
    things = streets * (0 if lighter else {"MANY": 1., "USUAL": .65, "FEW": .3}.get(mk.place_street, 0.))
    land = area if mk.place_land else 0.
    far = mk.place_far
    seconds = (6 + 22*area + .06*houses + .28*streets + 1.4*ponds + .036*gardens + .16*things + 8*land + 18*far)
    mb = (240 + 560*area + .61*houses + 1.5*streets + 9*ponds + .34*gardens + 3*things + 110*land + 550*far)
    return seconds, mb


def _path():
    import bpy
    return os.path.join(bpy.utils.user_resource("CONFIG"), "fresing_make_cost.json")


@lru_cache(maxsize=1)
def _last(path):
    try:
        with open(path, encoding="utf-8") as file:
            a, b = json.loads(file.read(128))
            if all(type(x) in (float, int) and .05 <= x <= 20 for x in (a, b)):
                return a, b
    except (OSError, ValueError, TypeError, RecursionError):
        pass
    return None


def learn(base, seconds, extra_mb):
    a, b = base
    previous = _last(_path()) or (1., 1.)
    # If Blender has already reserved the space, the apparent increase may be zero.
    ratios = (seconds/a, extra_mb/b if extra_mb > .25*b else previous[1])
    path = _path()
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=os.path.dirname(path), delete=False) as file:
            tmp = file.name
            json.dump([max(.05, min(20., x)) for x in ratios], file)
        os.replace(tmp, path)
        _last.cache_clear()
    except OSError:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass


@lru_cache(maxsize=1)
def _free(period):
    return clash_pool.free_memory()


def _words(cost, factors):
    seconds, mb = (n*f for n, f in zip(cost, factors))
    duration = f"{max(1, round(seconds))} s" if seconds < 90 else f"{round(seconds/60)} min"
    return f"about {duration} and {math.ceil(mb/102.4)/10:.1f} GB free"


def hint(mk, sq, pic):
    last = _last(_path())
    factors = last or (1., 1.)
    base = cost(mk, sq, pic)
    text = ("From the last Make on this PC" if last else "First estimate for Make") + ", " + _words(base, factors) + "."
    if not pic or pic.square != sq:
        text += " The map will refine this."
    if mk.place_gardens or mk.place_street != "OFF":
        text += " Without street things and gardens, " + _words(cost(mk, sq, pic, True), factors) + "."
    free = _free(int(time.monotonic() / 3))
    warning = free is not None and free < base[1]*factors[1]*1024**2
    if warning:
        text = f"Memory may run out ({free/1024**3:.1f} GB free). Choose a smaller area or fewer details. " + text
    return text, warning
