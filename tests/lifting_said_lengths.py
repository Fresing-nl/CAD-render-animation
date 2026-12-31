"""Task 0926: random lifts with slings round a part and lift points in one set, hung off level; the length the app offers is
read back OUT OF ITS WORDS, in every unit a user can choose, and hung again. Used by ``test_lifting_mixed_0926*.py``."""

import contextlib
import copy
import random
import re

import numpy as np

from fresing_render.core import lifting_mixed as X
from fresing_render.core import units as U
from test_lifting_mixed import _end, _point
from units_feet import FEET

HOOK, COG, MASS = [0.0, 0.0, 8.0], np.array([0.0, 0.0, 0.15]), 2100.0
SETS = 200


def _metric(decimals=None, unit="m", sign="."):
    return U.Choice(U.Preset("Mine", "mine", dict(U.METRIC_UNITS, distance=unit),
                             {} if decimals is None else {"distance": decimals}), decimal=sign)


# the choices of Settings > Units a length can be written in: name -> the choice
CHOICES = {"metric": U.METRIC_CHOICE, "m, 0 decimals": _metric(0), "m, 1 decimal": _metric(1), "m, 2 decimals": _metric(2),
           "m, 3 decimals": _metric(3), "comma": _metric(1, sign=","), "mm": _metric(unit="mm"), "km": _metric(unit="km"),
           "km, 0 decimals": _metric(0, "km"), "inches": _metric(unit="in"),
           "feet": FEET, "feet + inches": U.IMPERIAL_CHOICE,
           "feet + half inches": U.Choice(U.IMPERIAL.copy(fraction=2), decimal=".")}


def lift(seed: int):
    """(ends, lift points) of set ``seed``: one or two slings round the beam, one or two straps or chains on points."""
    r = random.Random(926000 + seed)
    ends = [_end("A", -r.uniform(0.5, 1.3), r.uniform(2.6, 6.0), hitch=r.choice(("choke", "choke", "basket")))]
    pts = []
    for i in range(r.choice((1, 1, 2))):
        L = r.uniform(1.5, 6.5)
        pts.append(_point(str(i + 1), r.uniform(0.7, 1.7), (0.12, -0.12)[i] if r.random() < 0.8 else 0.0, L=L,
                          pitch=r.choice((0.0, 0.0, 0.03)), wll=5000.0, shackle=4.75))
    return ends, pts


def hang(ends, pts, say=True):
    return X.solve(ends, pts, MASS, COG, HOOK, level=False, say_level=say)


def lengths_in(text: str, choice) -> dict:
    """{point: m} read out of the words as a user types them into Leg."""
    return {nm: U.read(said, "distance", choice=choice)
            for said, nm in re.findall(r"a (?:sling|chain) of (.+?) on point (\w+)", text)}


def off_after(ends, pts, said: dict) -> float:
    """Degrees off level with the lengths typed in."""
    new = []
    for p in pts:
        p = copy.copy(p)
        p.length = said.get(p.name, p.length)
        new.append(p)
    return hang(ends, new, say=False).tilt


@contextlib.contextmanager
def _kept_hangs():
    """The hangs ``_levels`` tries are the same whatever the unit: each worked out once per lift (its lengths tell which),
    so that all the choices of units can be tried. The check itself (``off_after``) is always hung anew."""
    kept, run = {}, X._run

    def once(job, pls, level):
        key = (level, *((p.name, p.length) for p in pls))
        if key not in kept:
            got = run(job, pls, level)
            kept[key] = got, [dict(p.__dict__) for p in pls]
        got, after = kept[key]
        for p, was in zip(pls, after):
            p.__dict__.update(was)
        return got
    X._run = once
    try:
        yield
    finally:
        X._run = run


def sweep(seeds, choices) -> dict:
    """Check both the lengths offered and the refusals, including whole-link chains."""
    got = {"off": 0, "offered": 0, "none": 0, "links": 0, "bad": []}
    for seed in seeds:
        ends, pts = lift(seed)
        done, said_in = {}, {}
        with _kept_hangs():
            for name in choices:
                with U.using(CHOICES[name]):
                    mx = hang(ends, pts)
                    if mx.tilt <= X.TILT_SAID or mx.problems:
                        break
                    words = X.tilt_words(mx)
                    assert ("would level it" in words) == bool(mx.levels), (seed, name, words)
                    if not mx.levels:
                        reason = "whole links" if mx.links else "no length"
                        assert reason in words and not mx.said and not lengths_in(words, U.current()), (seed, name, words)
                        got["links" if mx.links else "none"] += 1
                    said_in[name] = words
        # Whole kilometres try every metric step down to 1 mm. A working metric
        # length must never turn into advice to move a sling in that setting.
        if "km, 0 decimals" in said_in and "would level it" not in said_in["km, 0 decimals"]:
            for name, words in said_in.items():
                if CHOICES[name].unit("distance").key in ("mm", "m", "km"):
                    assert "would level it" not in words, (seed, name, words, said_in["km, 0 decimals"])
        for name, words in said_in.items():
            got["off"] += name == choices[0]
            if "would level it" not in words:
                continue
            got["offered"] += 1
            said = lengths_in(words, CHOICES[name])
            assert said, words
            key = tuple(sorted(said.items()))
            if key not in done:
                done[key] = off_after(ends, pts, said)
            if done[key] > X.TILT_SAID:
                got["bad"].append((seed, name, words, round(done[key], 2)))
    return got
