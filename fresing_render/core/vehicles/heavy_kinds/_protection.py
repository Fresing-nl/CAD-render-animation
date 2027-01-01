"""Full carrier guards. The roof lip and viewing screen belong to the steelworks cab only."""
import math

import numpy as np

from ._diesel import line
from ._steel import BED, GREY, SIDE, STEEL, bolts, rbox, slab, tube


def hot_cab(b, x, w, h):
    # The roof pan runs over the windshield and the entry. Keep the inboard edge
    # tight against the post so the engine lid has its full 90 degrees of travel.
    b.block("SPLASH CANOPY", BED, (2*x+.224, 2*w+.144, .045), (-.022, .044, h+.0225), .018, 3)
    for u in (-x-.124, x+.058):
        b.block("CANOPY RIM", BED, (.018, 2*w+.128, .04), (u, .044, h+.065), .004)
    for y in (-w-.019, w+.107):
        b.block("CANOPY RIM", BED, (2*x+.184, .018, .04), (-.033, y, h+.065), .004)
    b.block("HEAT LINER", GREY, (2*x+.135, 2*w+.102, .023), (-.025, .04, h+.047), .006)
    # Inclined blades across the fixed rear light. The entrance beside it stays clear.
    for y in (-.635, -.215):
        b.block("GUARD STILE", BED, (.079, .032, h-.12), (-x-.039, y, h/2), .006)
    for z in np.linspace(.22, h-.19, 10):
        b.add(rbox("HEAT LAMELLA", GREY, (.068, .413, .012), r=.003).moved(
            [[.866, 0, -.5], [0, 1, 0], [.5, 0, .866]], (-x-.039, -.425, z)))
    # Reverse pickup joystick and paired guarded rockers, facing the pot.
    b.block("REVERSE CONSOLE", "interior", (.19, .233, .64), (-.677, -.494, .431), .025)
    b.block("REVERSE PANEL", GREY, (.201, .248, .039), (-.677, -.494, .762), .012)
    for i in range(3):
        b.block("ROCKER", "black", (.034, .047, .019), (-.741+i*.057, -.555, .788), .004)
    for j in range(5):
        b.add(tube("JOYSTICK BOOT", "rubber", [(-.66, -.448, .78+j*.012+t) for t in (0, .011)],
                   .045-.004*j, 18))
    b.add(tube("REVERSE STICK", "black", [(-.66, -.448, .83), (-.645, -.442, .953)], .015, 14))
    b.block("HAND GRIP", "interior", (.048, .052, .093), (-.64, -.44, .975), .019, 3)
    b.block("THUMB SWITCH", "red_hose", (.021, .015, .017), (-.636, -.416, 1.003), .005)
    # Opaque kick plates and the side view mirror on a returned steel bracket.
    b.block("LOWER WINDSCREEN GUARD", BED, (.038, 2*w-.04, .32), (x, 0, .216), .013)
    for s in (-1, 1):
        b.block("SIDE APRON", BED, (2*x-.02, .036, .32), (0, s*w, .216), .012)
    b.add(tube("MIRROR BRACKET", GREY, [(x-.05, w, h-.16), (x-.05, w+.19, h-.16),
          (x-.05, w+.19, h-.62), (x-.05, w, h-.62)], .016, 12))
    b.block("MIRROR BODY", "black", (.058, .202, .337), (x-.05, w+.246, h-.39), .023, 3)
    b.block("MIRROR GLASS", "chrome", (.008, .182, .315), (x-.081, w+.246, h-.39), .003)


def rear_guard(b, d, s):
    """Fixed inboard shields between the hot pot and tyre. The axle stays accessible."""
    x, y, r = d.axle, s*(d.wheel_y-d.wheel_w/2-.049), d.r
    arc = np.linspace(math.radians(20), math.radians(160), 25)
    edge = [(x+(r+.128)*math.cos(a), r+(r+.128)*math.sin(a)) for a in arc]
    outline = [*edge, (x-.89*r, .54*r), (x-.68*r, .38*r), (x+.68*r, .38*r), (x+.89*r, .54*r)]
    hole = [(x+.38*math.cos(a), r+.38*math.sin(a)) for a in np.arange(32)*math.pi/16]
    b.add(slab("TYRE HEAT SHIELD", GREY, outline, SIDE, y-.009, y+.009, .004, (hole,), 2))
    b.add(tube("SHIELD TRIM", STEEL, [(xx, y, zz) for xx, zz in outline], .015, 8, closed=True))
    for sign in (-1, 1):
        b.block("SHIELD MOUNT", BED, (.106, .20, .098), (x+sign*.78*r, y-s*.096, d.z))
    for offset in (-.70, -.46, .46, .70):
        b.block("SHIELD STIFFENER", "galv", (.042, .022, 1.27*r), (x+offset*r, y-s*.018, 1.16*r))
    b.add(bolts("SHIELD STUDS", [(x+.427*math.cos(a), y-s*.012, r+.427*math.sin(a))
                 for a in np.arange(12)*math.pi/6], "-y" if s > 0 else "y", .013, .013))
    # Paired brake lines leave the swivel manifold and turn down to the wet brake.
    for f in (-1, 1):
        yy = s*(d.y+.04*f)
        v = d.z + .5*d.deep + .036
        line(b, "BRAKE PIPE", STEEL, [(-1.43, s*(d.y+.26), v-.147), (-1.68, yy, v),
             (x+.63, yy, v), (x+.43, yy, v-.17), (x+.41, yy, r+.21), (x+.18, yy, r+.09)], .014)
