"""Equipment on the scuttle. The washer circuit, wiper drive and electrics stay on
the cab. The two hinge arms travel with the service flap, about its own pivot.
"""


from .. import kit
from ._front import Assembly, finish, groups


def fluids(a, x, y, z, hand, metal):
    for sign, name, cap in ((hand, "WASHER", "blue_cap"), (-hand, "COOLANT", "yellow_hose")):
        b = sign*y
        a.box(name+" CRADLE", metal, (x+.004, b, z), (.008, .22, .152))
        a.box(name+" BOTTLE", "milk", (x+.022, b, z), (.028, .174, .132), .013)
        a.box(name+" MOULD SEAM", "grey", (x+.022, b, z), (.002, .176, .134), .001)
        for i in range(3):
            a.box(name+" LEVEL MARK", "grey", (x+.037, b+.046*sign, z-.035+i*.021), (.002, .025, .003), .001)
        a.boss(name+" NECK", "plastic", (x+.036, b, z+.029), .032, .007)
        node = name.lower()+"_lid"
        a.doors[node] = kit.Door((x+.043, b, z+.062), "y", 108)
        a.boss(name+" FILL CAP", cap, (x+.043, b, z+.029), .032, .009, 24, node)
        a.box(name+" THUMB TAB", cap, (x+.048, b, z-.006), (.010, .025, .012), .002, node)
        a.box(name+" CAP HINGE", "steel", (x+.041, b, z+.062), (.007, .027, .008))
        for i in (-1, 1):
            a.bolt((x+.008, b+i*.098, z+.048))
            a.box(name+" RETAINER", "steel", (x+.021, b+i*.089, z-.034), (.028, .005, .045), .001)
            a.box(name+" RETAINER LIP", "steel", (x+.036, b+i*.083, z-.034), (.003, .016, .045), .001)
        for i in (-1, 0, 1):
            a.box(name+" GRIP", cap, (x+.053, b, z+.029+i*.008), (.002, .032, .003), .001, node)
    b = -hand*y
    a.boss("COOLANT RETURN UNION", "brass", (x+.036, b, z-.038), .012, .012)
    a.boss("HEADER BULKHEAD ELBOW", "rubber", (x, b-hand*.13, z+.02), .016, .043)
    a.line("COOLANT RETURN HOSE", "hose", [(x+.043, b, z-.038), (x+.046, b-hand*.065, z-.05),
                                         (x+.044, b-hand*.117, z-.037), (x+.038, b-hand*.13, z+.02)], .006)
    a.boss("PUMP GLAND", "rubber", (x, hand*(y-.13), z-.014), .011, .018)
    a.line("PUMP CABLE", "cable_blue", [(x+.043, hand*(y-.020), z-.038),
                                         (x+.043, hand*(y-.09), z-.047),
                                         (x+.034, hand*(y-.12), z-.042),
                                         (x+.016, hand*(y-.13), z-.014)], .0035)
    a.box("WASHER PUMP", "black", (x+.042, hand*y, z-.038), (.012, .05, .025), .005)


def wipers(a, x, y, z, pump, hand, metal):
    """The two cranks have equal throw. The link between them translates."""
    a.box("WIPER CHANNEL", metal, (x+.005, 0, z), (.010, 2*y+.085, .06))
    a.box("WIPER MOTOR CAN", "chassis", (x+.019, .070, z), (.018, .11, .049), .008)
    a.boss("REDUCTION GEAR", "alu", (x+.010, 0, z), .033, .018)
    throw = .022
    for i, b in enumerate((-y, 0, y)):
        node = ("right_spindle", "crank", "left_spindle")[i]
        a.doors[node] = kit.Door((x+.028, b, z), "x", 76)
        if b:
            a.boss("WIPER BUSH", "rubber", (x+.010, b, z), .023, .018)
        a.box("WIPER CRANK", "steel", (x+.030, b, z-throw/2), (.004, .011, throw+.009), .002, node)
        a.boss("WIPER SPINDLE", "zinc", (x+.028, b, z), .008, .008, 12, node)
        a.boss("LINK BALL PIN", "zinc", (x+.032, b, z-throw), .007, .013, 12, node)
    a.doors["link"] = kit.Door((x+.038, 0, z-throw), "x", -76, "crank")
    a.line("WIPER TIE ROD", "steel", [(x+.038, -y, z-throw), (x+.038, y, z-throw)], .0045, "link", 0)
    # From the motor plug back to the dry side of the wall.
    a.box("WIPER PLUG", "black", (x+.019, .137, z), (.016, .024, .023))
    a.boss("WIPER FEED GLAND", "rubber", (x+.010, .245, z), .012, .014)
    a.line("MOTOR CABLE", "hose", [(x+.020, .148, z), (x+.021, .190, z-.01), (x+.021, .245, z)], .004)
    b, bottom = pump
    jet_z = z+.039
    a.box("JET RAIL", metal, (x+.003, 0, jet_z), (.006, 2*y-.038, .020))
    a.box("TEE CLAMP", "zinc", (x+.007, 0, jet_z), (.006, .033, .018))
    tee = (x+.013, 0, jet_z)
    a.box("WASHER TEE", "plastic", tee, (.011, .026, .012))
    run = hand*(y+.057)
    a.line("WASHER FEED HOSE", "hose", [(x+.044, hand*b, bottom-.038), (x+.043, run, bottom-.04),
                                        (x+.030, run, bottom+.07), (x+.030, run, jet_z-.015),
                                        (x+.030, hand*y, jet_z+.008), (x+.030, hand*.55, jet_z+.008),
                                        (x+.030, hand*.19, jet_z+.008), (x+.025, hand*.04, jet_z+.006), tee], .003)
    for offset in (.16, .43):
        a.box("FEED SADDLE", "zinc", (x+.015, hand*offset, jet_z+.008), (.030, .009, .011))
    for sign in (-1, 1):
        end = (x+.013, sign*(y-.055), jet_z)
        a.box("WASHER JET", "black", end, (.019, .02, .014))
        a.boss("JET ORIFICE", "brass", (x+.022, end[1], jet_z), .003, .002, 10)
        a.line("JET HOSE", "hose", [tee, end], .003, smooth=0)
        for f in (.25, .65):
            a.box("HOSE CLIP", "steel", (x+.009, f*end[1], jet_z), (.018, .009, .011))


def service(a, x, y, z, hand, grade, metal):
    b = -hand*y
    a.box("POLLEN FILTER TRAY", "black", (x+.009, b, z), (.018, .248, .12), .006)
    a.box("FILTER GASKET", "orange_plate", (x+.019, b, z), (.004, .233, .106))
    for j in range(37):
        a.box("FILTER PLEAT", "paper", (x+.024, b+(j-18)*.006, z), (.006, .004, .092), .001)
    for j in range(grade+4):
        a.box("INTAKE LOUVRE", "chassis", (x+.031, b, z+(j-(grade+3)/2)*.014), (.008, .238, .005), .002)
    for s in (-1, 1):
        a.box("FILTER CLIP", metal, (x+.026, b+s*.118, z), (.018, .010, .104))
    b = hand*y
    a.box("FUSE BOARD", "black", (x+.009, b, z), (.018, .21, .111), .006)
    for row in range(2):
        for j in range(8+grade):
            mat = ("case_red", "case_blue", "case_yellow", "case_green")[(row+j) % 4]
            c = b+(j-4.5)*.017
            a.box("BLADE FUSE", mat, (x+.026, c, z+row*.026), (.016, .012, .018), .002)
            a.box("FUSE BRIDGE", "zinc", (x+.035, c, z+row*.026), (.002, .006, .003), .001)
    for j in range(4):
        a.box("RELAY", "grey", (x+.026, b+(j-1.5)*.042, z-.032), (.016, .032, .022))
    a.doors["fuses"] = kit.Door((x+.04, b, z+.055), "y", 96)
    a.box("FUSE COVER", "smoke", (x+.04, b, z), (.004, .21, .111), .002, "fuses")
    for s in (-1, 1):
        a.box("FUSE COVER HINGE", "zinc", (x+.029, b+s*.08, z+.054), (.023, .02, .007))
    a.box("FUSE CATCH", metal, (x+.038, b, z-.053), (.014, .032, .011), .003, "fuses")
    plug = b+hand*.119
    a.box("LOOM CONNECTOR", "plastic", (x+.017, plug, z), (.022, .028, .046))
    a.boss("WIRING GLAND", "rubber", (x, plug+hand*.048, z+.042), .015, .020)
    a.line("SUPPLY CABLE", "hose", [(x+.017, plug, z), (x+.024, plug+hand*.043, z-.011),
                                   (x+.021, plug+hand*.060, z+.011), (x+.017, plug+hand*.048, z+.042)], .006)


def make(v, grade):
    a = Assembly()
    x, metal, h = v.carrier, finish(v, grade), v.high
    # The short scuttle puts both service boxes between the bottles and the wipers.
    y = min(.615, v.wide/2 - .195)
    z = (.130 if h < .6 else .147) if v.outline else .405
    top = max(.373, min(v.sill_height-.082, h-.10)) if v.outline else h-.174
    for side in (-1, 1):
        a.box("SERVICE STILE", metal, (x+.003, side*(y+.151), (top+z)/2), (.006, .017, top-z+.10))
    fluids(a, x, y, z, v.hand, metal)
    service(a, x, y, z+.156, v.hand, grade, metal)
    wipers(a, x, y+(.11 if v.outline else .025), top, (y, z), v.hand, metal)
    for i in range(1 if grade == 0 else 2):
        b = (y if i == 0 else -y)*v.hand
        hz = z+.299 if top-z > .37 else z
        if hz == z:
            b = (.855 if i == 0 else -.855)*v.hand
            hz = z+.025
        a.box("HORN STRAP", "steel", (x+.004, b, hz), (.008, .021, .090))
        a.boss("HORN DISH", "black", (x+.008, b, hz), .042, .015, 24)
        a.boss("HORN DIAPHRAGM", metal, (x+.023, b, hz), .037, .004, 24)
        a.boss("HORN CENTRE", "zinc", (x+.027, b, hz), .013, .005)
        a.boss("HORN TERMINAL", "rubber", (x, b+.070, hz), .009, .016)
        a.line("HORN WIRE", "hose", [(x+.017, b+.034, hz-.02), (x+.016, b+.060, hz-.03), (x+.014, b+.070, hz)], .003)
    if v.outline:
        # The extruded sill has a rubber strip and a return at each end.
        if h > .8 and v.sill_height > .65:
            a.box("DRAIN SILL", metal, (x+.012, 0, .103), (.024, .946, .016))
            a.box("DRAIN LIP", "rubber", (x+.024, 0, .106), (.004, .946, .023), .002)
            for s in (-1, 1):
                a.box("DRAIN END", "rubber", (x+.012, s*.475, .103), (.024, .006, .021))
        # A folded rail and its end plates carry the wiring over the cooler.
        if top > .53:
            rail = top-.078
            a.box("LOOM TRAY", "chassis", (x+.008, 0, rail), (.016, 1.12, .046))
            a.box("TRAY LIP", metal, (x+.021, 0, rail-.02), (.010, 1.12, .006))
            for s in (-1, 1):
                a.box("HARNESS SOCKET", "rubber", (x+.024, s*.54, rail), (.029, .040, .026))
                a.boss("EARTH STUD", "brass", (x, s*.575, rail), .009, .021, 12)
            for i, mat in enumerate(("hose", "cable_red", "hose")):
                rise = rail+(i-1)*.009
                a.line("SERVICE LOOM WIRE", mat, [(x+.025, -.532, rise), (x+.026, -.412, rise+.002),
                                                 (x+.027, -.205, rise), (x+.027, 0, rise-.006),
                                                 (x+.027, .205, rise), (x+.026, .412, rise+.002),
                                                 (x+.025, .532, rise)], .0035)
            for b in (-.41, -.21, .21, .41):
                a.box("LOOM BAND", metal, (x+.026, b, rail), (.020, .014, .03))
                a.bolt((x+.036, b, rail))
        # The lever sweeps above the bumper even when the cab tips forward.
        cz = .083 if h < .6 else .067
        a.boss("RELEASE GROMMET", "rubber", (x, -.425, cz+.009), .012, .023)
        a.line("RELEASE CABLE", "hose", [(x+.021, -.425, cz+.009), (x+.018, -.399, cz+.001),
                                          (x+.018, -.268, cz-.002), (x+.018, -.091, cz-.002),
                                          (x+.016, -.030, cz)], .004)
        for b in (-.12, -.37):
            a.box("RELEASE CLIP", "steel", (x+.010, b, cz-.002), (.020, .011, .012))
        a.box("SILL CATCH PLATE", "chassis", (x+.005, 0, cz), (.010, .12, .032))
        a.doors["catch"] = kit.Door((x+.015, -.025, cz), "x", -32)
        a.box("SAFETY CATCH", "zinc", (x+.015, 0, cz), (.010, .068, .014), .003, "catch")
        a.boss("CATCH PIN", "steel", (x+.020, -.025, cz), .009, .006)
        a.box("CATCH HOOK", "steel", (x+.025, .03, cz+.009), (.018, .012, .023), .002, "catch")
        a.doors["flap"] = kit.Door((v.hinge[0], 0, v.hinge[1]), "y", v.swing)
        for side in (-1, 1):
            b = side*.37
            a.box("HINGE BRACKET", metal, (x+.009, b, h-.045), (.018, .042, .072))
            a.bolt((x+.018, b, h-.068))
            hx, hz = v.hinge
            a.line("FLAP PIN", "zinc", [(hx, b-.025, hz), (hx, b+.025, hz)], .006, smooth=0)
            for k in (-1, 1):
                a.line("FIXED CLEVIS", metal, [(x+.014, b+k*.016, h-.04), (hx, b+k*.016, hz)], .005, smooth=0)
            a.line("FLAP ARM", "steel", [(hx, b, hz), (hx, b, h-.036)], .006, "flap", 0)
        a.box("RAIN CHANNEL", "rubber", (x+.006, 0, h-.025), (.012, .69, .014))
    return a.model()


MODULES = groups("behind_hatch", make, ("hinge", "swing", "outline", "carrier", "hand", "sill_height"))
