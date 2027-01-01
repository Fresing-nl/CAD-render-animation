"""Equipment on the scuttle of a fixed cab. The six and its auxiliaries are on the rails."""
from .. import kit


def bonnet(a, v, metal, plug):
    hx, hz = v.hinge
    a.doors["flap"] = kit.Door((hx, 0, hz), "y", v.swing)
    x = v.carrier
    for side in (-1, 1):
        y = side*.34
        a.box("BONNET HINGE BASE", metal, (hx+.009, y, hz-.052), (.024, .075, .096))
        a.line("BONNET HINGE PIN", "zinc", [(hx, y-.044, hz), (hx, y+.044, hz)], .005, smooth=0)
        a.box("BONNET HINGE LEAF", "body", (hx+.048, y, hz-.009), (.112, .05, .012), .002, "flap")
        a.line("HOOD BRACE", metal, [(hx, y, hz), (hx+.15, y, hz-.044), (hx+.28, y, hz-.037)], .012, "flap", 0)
        a.line("WING DRAIN", "rubber", [(x+.085, side*.54, hz-.16), (x+.063, side*.62, hz-.225),
               (x+.073, side*.63, .42)], .009, smooth=0)
        a.box("LID PAD", "rubber", (x+.232, side*.616, .79), (.026, .028, .022))
        a.box("HOOK PLATE", metal, (x+.232, side*.616, .808), (.05, .022, .015), .002, "flap")
        a.line("HOOK", "steel", [(x+.23, side*.616, .806), (x+.23, side*.635, .772),
               (x+.24, side*.631, .762)], .005, "flap", 0)
    # A scuttle toolbox and pair of heater feeds beside the air flap.
    a.box("HEATER MATRIX", "black", (x+.043, .23, .544), (.108, .262, .174), .017)
    for i in (-1, 1):
        y = .23+i*.089
        a.boss("HEATER UNION", "brass", (x+.088, y, .57), .013, .051)
        a.run("HEATER HOSE", "rubber", [(x+.13, y, .57), (x+.184, y, .574),
              (x+.229, .28+i*.026, .488), (x+.31, .212+i*.026, .393)], .009)
        a.boss("WATER RAIL UNION", "castiron", (x+.29, .212+i*.026, .393), .014, .055)
    a.box("BULKHEAD TERMINALS", "black", (x+.03, .484, .485), (.062, .121, .043))
    a.run("IGNITION CABLE", "black", [plug, (x+.041, .404, .501), (x+.041, .453, .486)], .005)


def cleaner(a, inlet, metal):
    """Horizontal dry element carried on two saddles over the intake side."""
    x, y, z = inlet
    b, h = y-.079, z+.182
    a.boss("CLEANER CAN", "chassis", (x-.263, b, h), .102, .254, 32)
    a.boss("ELEMENT LID", metal, (x-.274, b, h), .105, .014, 32)
    a.boss("CLEANER OUTLET", "black", (x-.009, b, h), .054, .035)
    for dx in (-.208, -.061):
        a.boss("CLEANER BAND", "zinc", (x+dx, b, h), .105, .015, 32)
        a.box("CLEANER SADDLE", "steel", (x+dx, b+.096, h-.075), (.04, .146, .014))
        a.box("CLEANER FOOT", "steel", (x+dx, b+.202, h-.11), (.04, .084, .085))
        a.bolt((x+dx+.02, b+.202, h-.114))
    a.run("CLEAN AIR ELBOW", "rubber", [(x+.022, b, h), (x+.105, b, h-.061),
          (x+.086, y, z+.041), inlet], .044)
    a.boss("RESTRICTION INDICATOR", "brass", (x+.012, b, h+.048), .014, .029)
    a.line("INLET SNORKEL", "black", [(x-.188, b, h+.068), (x-.137, b, h+.129),
           (x+.012, b, h+.129)], .036, smooth=3)
    a.boss("INLET LIP", "rubber", (x+.006, b, h+.129), .041, .012)
