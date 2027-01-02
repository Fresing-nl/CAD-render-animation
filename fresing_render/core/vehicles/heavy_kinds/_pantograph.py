"""Folding supply carrier beside the rope falls. Each link keeps its pin-to-pin length."""
import math

import numpy as np

from ..kit import Door
from ._diesel import line
from ._steel import BED, GREY, STEEL, tube

COUNT = 6
X, Y = -4.65, 1.13


def reach(lifts):
    # At zero hoist height the anchor spacing is lifts + .40. Avoid dead centre.
    return lifts + .56


def pins(lifts, top, drop):
    pitch = drop/COUNT
    dx = math.sqrt((reach(lifts)/COUNT)**2-pitch**2)
    return np.array([(X+(i % 2)*dx, Y, top-i*pitch) for i in range(COUNT+1)])


def supply(b, d):
    root = d.zt-.42
    path = pins(d.lifts, root, d.drop)
    b.block("SUPPLY ANCHOR", GREY, (.12, .14, .83), (X, Y, root+.415))
    line(b, "SUPPLY FEED", "black", [(X, 1.18, root+.91), (X, Y+.079, root+.81),
         (X, Y+.079, root+.06), (X, Y, root)], .017)
    for i, (start, end) in enumerate(zip(path, path[1:])):
        node = f"fold{i}"
        b.doors[node] = Door(tuple(start), "y", 90., "body")
        side = 1 if i % 2 else -1
        # The links pass one another in adjacent planes when folded.
        offset = np.array([0., .035*side, 0.])
        b.add(tube("SUPPLY LINK", BED, [start+offset, end+offset], .027, 12, node))
        b.add(tube("SUPPLY PIN", STEEL, [start-2*offset, start+2*offset], .021, 16, node))
        for t in (.23, .50, .77):
            at = start+(end-start)*t
            b.add(tube("PIPE CLIP", "galv", [at+offset, at+2.35*offset], .018, 10, node))
        # Flexible tail into the rotary fitting at each pin.
        b.add(tube("SPREADER SUPPLY", "black", [start+1.9*offset, start+.065*(end-start)+2.4*offset,
              end-.065*(end-start)+2.4*offset, end+1.9*offset], .013, 10, node))


def inlet(b):
    # Local to the spreader. Its upper pin is directly below the fixed feed.
    x = X+3.85
    b.block("SUPPLY OUTRIGGER", BED, (.128, 1.17, .124), (x, .59, .69))
    b.block("SUPPLY FORK", GREY, (.10, .072, .186), (x, Y, .802))
    b.add(tube("SUPPLY PIN", STEEL, [(x, Y-.07, .88), (x, Y+.07, .88)], .021, 16))
    line(b, "SPREADER INLET", "black", [(x, Y+.061, .88), (x+.112, Y+.055, .777),
         (x+.112, .31, .75), (x+.112, .242, .73)], .018)
