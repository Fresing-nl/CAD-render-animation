"""Cab-side equipment. The header, oil fill and dipstick stay on the frame."""
from dataclasses import replace
import numpy as np

from .. import kit
from . import _linkage
from ._bay import Bay, layout, neck, surround
from ._front import finish, groups


def washer(a, x, at, old, metal):
    y, z = at
    # Deep moulding behind the pressing. The period tank sits on an inner wing.
    d, w, h = (.125, .20, .235) if old else (.238, .408, .178)
    u, b = (x+.28, y) if old else (x+.012, np.sign(y)*(.67 if y > 0 else min(abs(y), .65)))
    top = z-.012 if old else .206
    mid = top-h/2
    a.box("WASHER BOTTLE", "milk", (u-d/2, b, mid), (d, w, h), .021)
    a.box("WASHER MOULD SEAM", "grey", (u-d/2, b, mid), (d+.004, w+.004, .004), .001)
    a.box("WASHER CRADLE", metal, (u-d/2, b, mid-h/2-.006), (d+.008, w+.018, .012))
    for sign in (-1, 1):
        cy = b+sign*w*.35
        a.box("RUBBER PAD", "rubber", (u-d/2, cy, mid-h/2), (d, .036, .006))
        a.box("BOTTLE STRAP", "steel", (u+.001, cy, mid), (.005, .022, h+.01))
        a.box("STRAP RETURN", "steel", (u-d/2, cy, top+.003), (d, .022, .005))
        a.bolt((u+.003, cy, mid-h/2+.011))
    cap = (u+.013, y, z)
    a.run("WASHER FILL TUBE", "milk", [(u-.063, y, top-.026), (u-.055, y, z), (u-.030, y, z)], .021)
    throat = kit.revolve("FILL THROAT", "rubber", [(.017, -.043), (.022, -.043), (.023, 0), (.017, 0)],
                         24, "x", closed=True)
    a.parts.append(throat.moved(t=cap))
    a.run("TANK VENT", "hose", [(u-.084, y+.051, top-.004), (u-.045, y+.044, z+.016),
                                 (u+.016, y+.021, z+.009)], .0035)
    neck(a, "WASHER", cap, .032, "blue_cap", True)
    p = b-np.sign(b)*w*.36
    a.boss("PUMP GLAND", "rubber", (u-.005, p, mid-.037), .021, .016)
    a.box("WASHER PUMP", "black", (u+.018, p, mid-.019), (.030, .030, .070), .009)
    pump = (u+.022, p, mid+.014)
    plug = (u+.018, p+.019, mid-.029)
    a.box("PUMP PLUG", "plastic", plug, (.018, .020, .023))
    return pump, plug


def intake(a, x, at, metal):
    y, z, w, h = at
    surround(a, "FRESH AIR PLENUM", "black", (x-.012, y, z), (.068, w, h), .009)
    surround(a, "FILTER GASKET", "rubber", (x+.023, y, z), (.006, w, h), .008)
    for b in np.arange(y-w/2+.014, y+w/2-.01, .009):
        a.box("FILTER PLEAT", "paper", (x+.006, b, z), (.020, .005, h-.018), 0)
    a.doors["filter"] = kit.Door((x+.026, y, z), "slide", (.17, 0, 0))
    surround(a, "FILTER COVER", "black", (x+.033, y, z), (.016, w, h), .011, "filter")
    for dz in np.arange(-h/2+.020, h/2-.009, .017):
        blade = kit.rbox("INTAKE LOUVRE", "chassis", (.021, w-.022, .006), r=.001, seg=1, node="filter")
        a.parts.append(blade.moved([[.8, 0, .6], [0, 1, 0], [-.6, 0, .8]], (x+.036, y, z+dz)))
    a.box("RAIN HOOD", "black", (x+.034, y, z+h/2), (.045, w+.012, .009), .002, "filter")
    for sign in (-1, 1):
        a.box("FILTER CLIP", metal, (x+.026, y+sign*w/2, z), (.044, .012, .043))
    a.box("WATER TRAP", "rubber", (x+.017, y, z-h/2), (.026, w, .014))
    if y == 0:
        a.line("PLENUM DRAIN", "hose", [(x+.018, -.13, z-h/2), (x+.012, -.29, z-h/2-.022),
               (x+.014, -.32, .48), (x+.016, -.38, .29)], .007, smooth=0)
        return
    a.line("PLENUM DRAIN", "hose", [(x+.018, y-w/2+.01, z-h/2), (x+.014, -.83, z-h/2-.02),
            (x+.017, -.838, .099), (x+.016, -.856, .028)], .007, smooth=0)


def electrics(a, x, at, metal, old):
    y, z = at
    w, h = (.156, .11) if old else (.176, .121)
    a.box("FUSE BOARD", "black", (x+.005, y, z), (.010, w, h))
    surround(a, "FUSE TUB", "black", (x+.022, y, z), (.031, w, h), .005)
    surround(a, "LID GASKET", "seal", (x+.039, y, z), (.003, w, h), .004)
    for i, mat in enumerate(("case_red", "case_blue", "case_blue", "case_yellow", "case_green",
                             "case_red", "case_red", "grey")):
        b = y+(i-3.5)*.016
        if old:
            a.line("CERAMIC FUSE", "milk", [(x+.018, b, z), (x+.018, b, z+.034)], .005, smooth=0)
        else:
            a.box("BLADE FUSE" if i < 7 else "BLANK", mat, (x+.019, b, z+.022), (.018, .012, .021))
            a.box("FUSE BRIDGE", "zinc", (x+.029, b, z+.022), (.002, .006, .003), 0)
    for i in range(3):
        a.box("RELAY", "grey" if i == 1 else "chassis", (x+.021, y+(i-1)*.037, z-.024), (.023, .033, .031))
    a.box("FUSE PULLER", "plate_white", (x+.018, y+.062, z-.021), (.008, .009, .038))
    a.doors["fuses"] = kit.Door((x+.043, y, z+h/2), "y", 102)
    a.box("FUSE COVER", "chassis", (x+.043, y, z), (.006, w+.003, h+.002), .002, "fuses")
    a.box("CIRCUIT CARD", "paper", (x+.039, y, z), (.002, .118, .074), 0, "fuses")
    for i in range(6):
        a.box("CIRCUIT KEY", "black", (x+.037, y+(i-2.5)*.017, z), (.001, .010, .042), 0, "fuses")
    for s in (-1, 1):
        a.box("FUSE COVER HINGE", "zinc", (x+.029, y+s*.054, z+h/2), (.029, .018, .009))
    a.box("FUSE CATCH", metal, (x+.043, y, z-h/2), (.016, .031, .011), .002, "fuses")
    plug = (x+.016, y-w/2-.012, z-.02)
    a.box("LOOM CONNECTOR", "plastic", plug, (.026, .028, .047))
    a.box("SECONDARY LOCK", "case_red", (x+.030, plug[1], plug[2]), (.004, .014, .025))
    a.boss("WIRING GLAND", "rubber", (x-.034, plug[1]-.041, z+.024), .017, .046)
    a.run("SUPPLY CABLE", "hose", [plug, (x+.021, plug[1]-.041, z-.021), (x+.011, plug[1]-.041, z+.024)], .006)
    return plug


def make(v, grade):
    a = Bay()
    x, metal = v.carrier, finish(v, grade)
    electric, site, old, h, cowl = v.bay
    fill, _, _, air, box = layout(v.bay, v.hand)
    pump, motor = washer(a, x, fill, old, metal)
    plug = electrics(a, x, box, metal, old)
    intake(a, x, air, metal)
    rail = min(cowl-.026, h-.107) if not old else .765
    junction = (x+.021, -.11, rail)
    a.box("LOOM JUNCTION", "black", junction, (.035, .054, .032))
    a.run("SERVICE LOOM WIRE", "hose", [plug, (x+.022, plug[1]-.043, rail-.021),
          (x+.024, .21, rail-.014), junction], .008)
    # The loom lies in a folded tray. Branches leave below the retaining tabs.
    right, left = (-.19, .67) if old else (-.34, min(.37, plug[1]+.026))
    a.box("HARNESS TRAY", "chassis", (x+.007, (left+right)/2, rail-.013), (.013, left-right, .054))
    a.box("HARNESS LIP", metal, (x+.019, (left+right)/2, rail-.039), (.031, left-right, .006))
    for j in range(3):
        dz = rail-.029+.009*j
        a.line("LOOM", ("hose", "cable_red", "black")[j], [(x+.022, right, dz),
               (x+.026, right+.12, dz+.004), (x+.025, -.04, dz-.002), (x+.021, left, dz)], .0038, smooth=0)
    for b in np.arange(right+.015, left, .128):
        a.box("LOOM SADDLE", "zinc", (x+.033, b, rail-.014), (.005, .014, .049))
        a.bolt((x+.036, b, rail+.004))
    for b in (right, left):
        a.box("CONNECTOR BOOT", "rubber", (x+.023, b, rail-.017), (.036, .029, .045))
    if not old:
        # Ribbed centre air box. The solid electric upper fascia takes a splash cover.
        depth = max(.058, rail-.328)
        mid = rail-.072-depth/2
        a.box("AIR DEFLECTOR" if not electric else "SPLASH COVER", "chassis",
              (x+.009, .012, mid), (.018, .502, depth), .008)
        for side in (-1, 1):
            b = .012+side*.252
            a.box("DUCT ANGLE", "black", (x+.018, b, mid), (.035, .016, depth+.019))
            for dz in (-1, 1):
                a.bolt((x+.035, b, mid+dz*depth*.40))
        for dz in np.arange(-depth/2+.018, depth/2, .032):
            a.box("MOULDED RIB", "black", (x+.022, .012, mid+dz), (.012, .455, .008))
        for b in (-.385, .565 if electric else .35):
            a.box("SERVICE STILE", "chassis", (x+.006, b, rail/2), (.012, .035, rail-.07))
            for dz in (.069, rail-.094):
                a.bolt((x+.012, b, dz))
        for b in (-.862 if site else -.775, .795):
            a.box("FOLDED RETURN", metal, (x+.009, b, rail/2+.015), (.018, .019, rail-.09))
            for dz in np.arange(.104, rail-.053, .14):
                a.bolt((x+.018, b, dz))
    a.boss("EARTH STUD", "brass", (x, -.18, rail), .009, .026)
    a.run("EARTH BRAID", "steel", [junction, (x+.025, -.143, rail-.012), (x+.021, -.18, rail)], .004)
    # Lead up the inboard edge of the bottle, then across inside the loom tray.
    stile = -.19 if old else .35 if site else -.385
    lead = [(motor[0], stile, motor[2]+.022), (x+.024, stile, motor[2]+.056),
            (x+.024, stile, (rail+motor[2])*.5), (x+.024, stile, rail-.021)]
    if site:
        lead = [lead[0], lead[1], (x+.038, stile, .26), (x+.039, stile, .37)]
        end = [plug]
    else:
        end = [(x+.024, -.12, rail-.021), junction]
    a.run("PUMP CABLE", "cable_blue", [motor, *lead, *end], .0035)
    for _, b, d in lead[1:]:
        a.box("LOOM CLIP", "rubber", (x+.017, b, d), (.022, .014, .011))
    _linkage.wipers(a, v, metal, pump, junction)
    for i in range(1 if grade == 0 else 2):
        b, hz = ((-.21, .17), (.21, .22))[i] if not old else ((.52, .38), (.53, .26))[i]
        a.box("HORN STRAP", "steel", (x+.005, b, hz+.034), (.010, .025, .096))
        a.bolt((x+.010, b, hz+.069))
        a.boss("HORN DISH", "black", (x+.010, b, hz), .0455, .019, 24)
        a.boss("HORN DIAPHRAGM", metal, (x+.029, b, hz), .038, .004, 24)
        a.boss("HORN CENTRE", "zinc", (x+.033, b, hz), .012, .008, 6)
        for d in (-.007, .007):
            a.boss("HORN TERMINAL", "rubber", (x+.010, b+.044, hz+d), .005, .015)
        boot = (x+.023, b+.052, hz)
        a.box("HORN PLUG", "black", boot, (.013, .024, .027))
        # A boot over both pins. Break out locally at the closest tray clip.
        branch = (x+.033, b+.076, rail-.025)
        a.box("HORN RELAY", "black", branch, (.023, .038, .03))
        a.run("HORN WIRE", "hose", [boot, (x+.031, b+.081, hz+.029),
              (x+.033, b+.081, (hz+rail)/2), branch], .003)
        a.bolt((x+.017, b+.054, rail-.025))
    if site:
        y = .725 if v.hand>0 else -.817
        a.box("CLUTCH RESERVOIR", "milk", (x+.013, y, .405), (.065, .095, .092), .012)
        a.boss("CLUTCH CAP", "black", (x+.041, y, .432), .022, .011)
        a.box("CLUTCH BRACKET", metal, (x+.005, y, .354), (.044, .118, .012))
        a.boss("MASTER CYLINDER", "castiron", (x-.082, y, .292), .02, .093)
        a.run("CLUTCH FEED HOSE", "hose", [(x+.014, y, .365), (x+.022, y, .322), (x+.006, y, .292)], .005)
        a.boss("AIR SERVICE UNION", "brass", (x, .70, .125), .015, .045)
        a.boss("DUST CAP", "rubber", (x+.042, .70, .125), .017, .012)
        a.run("AIR SERVICE PIPE", "hose", [(x+.01, .70, .125), (x+.014, .772, .104), (x, .782, .068)], .006)
        a.boss("AIR MANIFOLD", "steel", (x-.03, .782, .068), .014, .042)
    if old:
        from ._period import bonnet
        bonnet(a, v, metal, plug)
    else:
        _linkage.lid(a, v, metal)
        if electric:
            hx, hz = v.hinge
            a.run("LIGHT FEED CABLE", "hose", [plug, (x+.02, .47, .36), (x+.013, .41, h-.034),
                  (hx-.015, .372, hz-.025), (hx, .37, hz)], .003)
            a.run("FASCIA CABLE", "hose", [(hx, .37, hz), (x+.06, .37, h-.065), (x+.058, .37, .28)], .003, "flap")
            a.box("LIGHT SOCKET", "plastic", (x+.061, .37, .28), (.026, .028, .018), .002, "flap")
    if v._got.get("installed"):
        # The truck already owns the hinge. Retain the local node so its
        # fittings follow the same command even when baked separately.
        a.doors["flap"] = replace(a.doors["flap"], on="hatch", far=0.)
    return a.model()


MODULES = tuple(replace(m, version=2) for m in groups("behind_hatch", make,
                ("hinge", "swing", "outline", "carrier", "hand", "sill_height", "feet", "bay")))
