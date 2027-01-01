"""Cowl transmission and spring-assisted lid. Positive x faces the viewer."""
from dataclasses import dataclass, replace
import numpy as np

from .. import kit


@dataclass
class Follower(kit.Door):
    """The motor, rack and both spindles have one control within this module."""
    driver: str = "crank"


def axes(feet):
    (u, right, z), (v, left, _) = feet
    x, centre = min(u, v)-.060, right+.206
    return {"right_spindle": Follower((x, right, z), "x", -76),
            "left_spindle": Follower((x, left, z), "x", -76),
            "crank": kit.Door((x, centre, z), "x", -76),
            "link": Follower((x, centre, z-.022), "x", 76, "crank")}


def attach(model, place, body):
    """The arms are drawn with the glass. Drive them from the two through-shafts.
    The core needs the same axes even when baked separately from the service rack.
    """
    feet = place.says["feet"]
    axes_here = axes(feet)
    names = ("left_spindle", "right_spindle")
    doors = dict(model.doors)
    for name, point in zip(names, reversed(feet)):
        # The rack is planar. The outer arms pivot at the ball seats, normal
        # to the local glass, not parallel to the transmission behind the cowl.
        foot = tuple(np.add(point, place.at))
        x, y, z = foot
        rise = min(.60, body.top-z-.12)
        across = y-.34
        lean = (x - float(body.front_at(y, z+rise)))/rise
        curve = (float(body.front_at(across, z)) - x)/.34
        doors["behind_hatch."+name+"_arm"] = Follower(foot, (1., curve, lean), -76, "cab")
    pieces = []
    for p in model.parts:
        if p.name == "WIPER FOOT":
            node = min(names, key=lambda n: abs(axes_here[n].pivot[1]-p.V[:, 1].mean()))
        if p.name in ("WIPER FOOT", "WIPER", "WIPER BLADE"):
            p = replace(p, node="behind_hatch."+node+"_arm")
        if p.name == "BADGE" and place.says["outline"] and p.V[:, 2].mean() < place.at[2]+place.high:
            p = replace(p, node="hatch")
        pieces.append(p)
    return replace(model, parts=pieces, doors=doors)


def wipers(a, v, metal, pump, feed):
    a.doors.update(axes(v.feet))
    x, motor, z = a.doors["crank"].pivot
    (_, right, _), (_, left, _) = v.feet
    a.box("WIPER CHANNEL", metal, (x-.028, (left+right)/2, z), (.012, left-right+.092, .058))
    a.boss("REDUCTION GEAR", "alu", (x-.07, motor, z), .044, .068)
    a.line("WIPER MOTOR CAN", "chassis", [(x-.046, motor+.025, z), (x-.046, motor+.17, z)], .031, smooth=0)
    plug = (x-.046, motor+.175, z)
    a.box("WIPER PLUG", "black", plug, (.032, .024, .038))
    a.run("MOTOR CABLE", "hose", [plug, (x-.07, motor+.193, z-.072),
                                  (x-.071, motor+.050, z-.117), feed], .004)
    for dy, dz in ((-.045, .027), (-.045, -.027), (.052, .02)):
        a.boss("MOTOR ISOLATOR", "rubber", (x-.024, motor+dy, z+dz), .012, .012)
        a.bolt((x-.012, motor+dy, z+dz))
    for node, (end, y, _) in zip(("right_spindle", "crank", "left_spindle"),
                                 (v.feet[0], (x+.006, motor, z), v.feet[1])):
        a.boss("WIPER BUSH", "rubber", (x-.025, y, z), .017, .021)
        a.boss("WIPER SPINDLE", "zinc", (x-.020, y, z), .007, end-x+.020, 12, node)
        if node != "crank":
            a.boss("SHAFT GLAND", "rubber", (end-.023, y, z), .014, .016)
            a.boss("ARM NUT", "zinc", (end-.009, y, z), .011, .006, 6, node)
        a.box("WIPER CRANK", "steel", (x, y, z-.011), (.006, .012, .034), .002, node)
        a.line("LINK BALL PIN", "zinc", [(x+.003, y, z-.022), (x+.021, y, z-.022)], .006, node, 0)
        a.boss("LINK SOCKET", "black", (x+.006, y, z-.022), .010, .013, 12, "link")
    for first, last, name in ((right, motor, "MOTOR PUSHROD"), (motor, left, "WIPER TIE ROD")):
        a.line(name, "steel", [(x+.012, first, z-.022), (x+.012, last, z-.022)], .0045, "link", 0)
    tee = (x-.047, .10, z+.028)
    a.box("WASHER TEE", "plastic", tee, (.016, .031, .013))
    riser = x-.056 if v.bay[2] else pump[0]
    a.run("WASHER FEED HOSE", "hose", [pump, (pump[0]-.022, pump[1], pump[2]+.062),
          (riser, pump[1], z-.115), (x-.056, pump[1]*.83, z+.028), tee], .003)
    for end, y, _ in v.feet:
        jet = (end-.025, y-.045, z+.021)
        a.run("JET HOSE", "hose", [tee, (x-.047, y-.045, z+.044), jet], .0025)
        a.box("WASHER JET", "black", jet, (.014, .019, .012))
        a.line("JET ORIFICE", "brass", [jet, (end-.022, y-.045, z+.03)], .002, smooth=0)


def lid(a, v, metal):
    """A pair of constant-radius quadrant stays. Each slides in a fixed shoe.
    This avoids the false stroke of a linear cylinder driven by an angular fraction.
    """
    hx, hz = v.hinge
    x, h = v.carrier, v.high
    a.doors["flap"] = kit.Door((hx, 0, hz), "y", v.swing)
    a.box("HATCH HAT SECTION", metal, (x+.058, 0, h-.065), (.018, .86, .036), .004, "flap")
    a.box("HATCH RIB FLANGE", "body", (x+.068, 0, h-.065), (.005, .89, .059), .002, "flap")
    for side in (-1, 1):
        y = side*.37
        a.box("HINGE BRACKET", metal, (x+.007, y, h-.047), (.014, .062, .088))
        for d in (-1, 1):
            b = y+d*.016
            a.bolt((x+.014, b, h-.069))
            a.line("FIXED CLEVIS", metal, [(x+.012, b, h-.04), (hx, b, hz)], .005, smooth=0)
            a.line("FLAP PIN", "black", [(hx, b-.005, hz), (hx, b+.005, hz)], .009, smooth=0)
        a.line("FLAP PIN", "zinc", [(hx, y-.025, hz), (hx, y+.025, hz)], .006, smooth=0)
        a.line("FLAP ARM", "steel", [(hx, y, hz), (x+.059, y, h-.065)], .006, "flap", 0)
        a.box("HINGE DOUBLER", metal, (x+.052, y, h-.066), (.008, .075, .051), .003, "flap")
        # A coiled hinge spring holds the raised panel against the open stop.
        t = np.linspace(0, 10*np.pi, 61)
        a.line("HINGE SPRING", "steel", list(zip(hx+.008*np.sin(t), y+np.linspace(-.010, .010, 61),
                                                hz+.008*np.cos(t))), .0014, smooth=0)
        b = side*.322
        # The shoe is fixed. The sector moves with the flap.
        centre = (hx, b, hz)
        radius = min(.046, hx-x-.008)
        def point(angle):
            angle = np.deg2rad(angle)
            return (centre[0]+radius*np.sin(angle), b, centre[2]-radius*np.cos(angle))
        # Moving sector trails the lid back under the hinge.
        arc = [point(t) for t in np.linspace(-v.swing, 0., 20)]
        a.line("QUADRANT STAY", "steel", arc, .004, "flap", 0)
        a.line("STAY FOOT", metal, [arc[-1], (x+.059, b, h-.065)], .006, "flap", 0)
        a.boss("TRAVEL STOP", "zinc", arc[0], .006, .006, 10, "flap")
        a.line("STAY SHOE", "chassis", [(x, b, hz-radius), arc[-1]], .009, smooth=0)
        a.box("LID BUFFER", "rubber", (x+.031, side*.84, .102), (.062, .028, .026))
        a.box("JAMB SEAL", "seal", (x+.026, side*.86, h/2), (.019, .016, h-.105))
        a.line("SCREEN GUTTER", metal, [(x+.012, 0, h-.038), (x+.012, side*.85, h-.053),
               (x+.012, side*.882, h-.08), (x+.012, side*.886, .052)], .008, smooth=0)
        a.line("GUTTER DRAIN", "rubber", [(x+.012, side*.886, .052), (x+.010, side*.904, .023)], .007, smooth=0)
    cz = .083 if h < .6 else .067
    a.box("SILL SEAL", "seal", (x+.025, 0, .048), (.017, 1.72, .013))
    a.box("SILL CATCH PLATE", "chassis", (x+.006, 0, cz), (.012, .11, .053))
    a.doors["catch"] = kit.Door((x+.015, -.025, cz), "x", -32)
    a.box("SAFETY CATCH", "zinc", (x+.017, 0, cz), (.010, .068, .014), .003, "catch")
    a.boss("CATCH PIN", "steel", (x+.012, -.025, cz), .009, .013)
    a.box("CATCH HOOK", "steel", (x+.026, .03, cz+.009), (.018, .012, .023), .002, "catch")
    a.line("RETURN SPRING", "steel", [(x+.02, -.023, cz), (x+.02, -.05, cz+.013)], .004, smooth=0)
    a.box("STRIKER PLATE", metal, (x+.061, .018, cz+.016), (.009, .095, .044), .002, "flap")
    a.line("LID STRIKER", "zinc", [(x+.06, -.006, cz+.015)] +
           [(x+.027, -.006, cz+.015), (x+.027, .045, cz+.015), (x+.06, .045, cz+.015)], .004, "flap", 0)
    a.line("PULL LOOP", "rubber", [(x+.062, -.14, cz+.03), (x+.041, -.137, cz+.073),
           (x+.041, -.08, cz+.073), (x+.062, -.077, cz+.03)], .006, "flap", 0)
    a.boss("RELEASE GROMMET", "rubber", (x, -.425, cz+.01), .012, .024)
    a.box("SHEATH STOP", metal, (x+.010, -.065, cz), (.021, .009, .023))
    a.run("RELEASE CABLE", "hose", [(x+.018, -.425, cz+.01), (x+.016, -.28, cz-.007),
          (x+.016, -.065, cz), (x+.017, -.03, cz)], .0035)
