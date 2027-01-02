"""Frame-mounted air inlet, protection and remote service points.

The engine module owns the fan, belt, shroud, three cores, header and big pipes.
Take the fixed ends from that module in the assembled truck, including its ride height.
"""
from dataclasses import replace
import numpy as np

from .. import kit
from ..chassis import _steel
from ..modular import Values
from ._bay import Bay, layout, neck, surround
from ._front import finish, groups


def installed(pieces):
    """Match the two independent Full modules without changing the saved choices."""
    core = next((p for p in pieces if p.kind == "cooling"), None)
    screen = next((p for p in pieces if p.prefix == "behind_grille."), None)
    if core is None or screen is None:
        return pieces
    u, _, h = np.subtract(core.at, screen.at)
    ports = {k: (x+u, y, z+h) for k, x, y, z in core.v.ports}
    xr = max(ports["fan"][0]+.185, u+core.v.cooler_x)
    # A shallow shroud and a two-core pack fit between the pulley fan
    # and the grille of a short bonnet. The long nose also takes a condenser.
    compact = screen.v.bay[2] and screen.v.mouth[0] - xr < .24
    if compact:
        xr = ports["fan"][0] + .120
        core_v = Values(core.module, dict(core.v._got, compact=True, cooler_x=xr-u))
    else:
        core_v = core.v
    bottom, top = np.add(core.v.cooler_z, h)
    pack = (xr, bottom, top, ports["water_in"], ports["water_out"], u, h, ports.get("air"))
    screen_v = Values(screen.module, dict(screen.v._got, pack=pack))
    # Replace the solid core proxies. Keep the end tanks, working hoses,
    # through tubes, rubber feet and fan from the same drive.
    def open_cores(v):
        from .. import modular, truck_frame
        # Apply the drive's normal mesh budget before removing the three
        # solid panels. Pipe detail must be independent of grille choice.
        model = modular.model_of(replace(core, v=core_v), "full", v.split, truck_frame.BUDGET)
        parts = []
        electric = "charge_in" not in ports
        for p in model.parts:
            if p.name in ("RADIATOR", "CHARGE AIR COOLER", "CONDENSER"):
                continue
            if electric and p.name.startswith("CHARGE AIR COOLER"):
                p = replace(p, name=p.name.replace("CHARGE AIR COOLER", "BATTERY RADIATOR"))
            parts.append(p)
        return replace(model, parts=parts)
    module = replace(core.module, id=core.module.id+"-through", make=open_cores)
    return [replace(p, v=screen_v) if p is screen else
            replace(p, module=module, v=Values(module, core_v._got)) if p is core else p for p in pieces]


def duct(a, v, metal, grade):
    electric, site, old, _, _ = v.bay
    nose, low, high = v.mouth
    # Short noses use the clearance ahead of the tank for the lift-out screen.
    x = nose-(.095 if old else .17 if site else .147)
    compact = old and (nose - v.carrier < 1.45)
    if compact:
        x = nose-.035
    w = .552 if old else .628
    h = min(.58, high-low-.038)
    z = (low+high)/2
    if compact:
        # The opening narrows at its arched head. Seat the screen just above
        # the lower lip so its square upper corners clear the chrome return.
        z = low + .017 + h/2
    surround(a, "STONE SCREEN RIM", metal, (x, 0, z), (.016, w, h), .011, "screen")
    a.doors["screen"] = kit.Door((x, 0, z), "slide", (0., 0., h+.02))
    for b in np.arange(-w/2+.015, w/2-.012, (.014, .012, .010)[grade]):
        a.box("STONE SCREEN UPRIGHT", "black", (x, b, z), (.002, .002, h-.016), 0, "screen")
    for d in np.arange(-h/2+.016, h/2-.012, .011):
        a.box("STONE SCREEN WIRE", "steel", (x+.001, 0, z+d), (.001, w-.016, .0015), 0, "screen")
    for s in (-1, 1):
        for r in (-1, 1):
            at = (x+.006, s*(w/2-.007), z+r*(h/2-.016))
            a.box("GRILLE TAB", metal, at, (.014, .025, .024))
            a.bolt((at[0]+.007, *at[1:]))
        if site:
            a.box("STONE GUARD", metal, (x+.014, s*.145, z), (.016, .01, h))
    if electric:
        a.box("SENSOR DIVIDER", "black", (x+.009, 0, z), (.024, .115, .084))
    if not v.pack:
        return
    xr, bottom, top = v.pack[:3]
    exit_x = xr+(.076 if compact else .139 if electric else .154)
    for b in np.arange(-.278, .279, .009):
        a.box("RADIATOR FIN", "alu", (xr, b, (top+bottom)/2), (.038 if compact else .052, .0008, top-bottom-.096), 0)
    if x > exit_x+.01:
        # A thin open transition. In particular the low-entry opening does
        # not move down as far as the cab. The duct rises towards the core.
        rings = []
        for u, b, d, mid in ((x, w, h, z), (exit_x, .593, top-bottom-.055, (top+bottom)/2)):
            rings.append((u, _steel.ring(b/2, d/2, 10, 32, 0, mid)))
        from ..cab_kit import two_sided
        a.parts.append(two_sided(_steel.loft("AIR GUIDE", "rubber", rings, "x", 40, caps=False), .003))
        surround(a, "DUCT SEAL", "seal", (exit_x, 0, (top+bottom)/2), (.013, .605, top-bottom-.04), .012)
    for s in (-1, 1):
        a.box("RADIATOR SADDLE", metal, (xr, s*.308, bottom-.021), (.096, .206, .014))
        # Tie the 680 mm pack's side frame to the upright above the saddle.
        a.box("COOLER TAB", metal, (xr, s*.367, bottom+.096), (.041, .052, .007))
        a.box("FRAME STAY", "chassis", (xr, s*.396, bottom+.045), (.073, .021, .146))


def make(v, grade):
    a = Bay()
    metal = finish(v, grade)
    electric, site, old, _, _ = v.bay
    x = v.carrier
    _, (y, z), oil, _, _ = layout(v.bay, v.hand)
    duct(a, v, metal, grade)
    if old:
        x += .80
    # A neck and sight chamber connected to the existing high water tank.
    a.box("HEADER SUPPORT", metal, (x-.054, y, z-.076), (.134, .184, .012))
    if v.pack:
        xr, bottom, top = v.pack[:3]
        # An angle down from the tray, with a folded foot on the radiator stay.
        b = y - np.sign(y)*.057
        foot = (xr, np.sign(y)*.396, bottom+.115)
        leg = x-.093 if old else x+.027 if not electric and not site and v.bay[3] <= .8 else x-.006
        a.line("HEADER BRACE", metal, [(leg, b, z-.080), (leg, b, bottom+.16),
               (xr, b, bottom+.115), foot], .012, smooth=0)
        a.box("HEADER FOOT", metal, foot, (.07, .042, .014))
        a.bolt((xr+.034, foot[1], foot[2]))
    a.box("HEADER CHAMBER", "milk", (x-.047, y, z-.007), (.116, .166, .126), .018)
    a.box("HEADER SEAM", "grey", (x-.041, y, z-.028), (.108, .17, .004), .001)
    a.box("LEVEL WINDOW", "smoke", (x+.012, y-.055, z), (.003, .019, .082))
    for d in (-.023, .024):
        a.box("LEVEL MARK", "plate_white", (x+.015, y-.055, z+d), (.003, .032, .004), 0)
    a.boss("RELIEF VALVE", "brass", (x+.009, y+.053, z+.019), .015, .022)
    a.line("OVERFLOW", "hose", [(x+.025, y+.06, z+.02), (x+.026, y+.095, z-.006),
           (x+.022, y+.102, z-.071), (x+.019, y+.10, z-(.11 if electric else .147))], .004, smooth=0)
    neck(a, "COOLANT", (x+.011, y, z), .031, "yellow_hose")
    for s in (-1, 1):
        word = "COOLER INLET" if s > 0 else "COOLER OUTLET"
        b = y+s*.052
        level = z+s*.035
        a.boss(word, "brass", (x-.141, b, level), .013, .044)
        a.boss(word+" UNION", "zinc", (x-.145, b, level), .015, .016, 12)
        end = (x-.175, b-s*.04, level-.012)
        a.line(word+" ELBOW", "rubber", [(x-.135, b, level), (x-.167, b, level), end], .009)
        if v.pack:
            xr, bottom, top, inlet, outlet, u, h, air = v.pack
            # Bend in over the radiator before crossing a floor or suspension leg.
            if s > 0:
                # Rise before crossing the front floor tie.
                # On the high front, enter the tunnel before rising
                # through the height of the insulated floor.
                bend = .29 if not old and v.bay[3] > .8 else .46
                path = [end, (x-.145, b*bend, level+.076), (xr-.014, -.10, top+.128)]
            else:
                # A shallow site cab carries the fan ahead of the filler.
                # Pass outboard of the blades before turning into the tank.
                outer = site and xr > -.10
                path = [end, (x-.19, -.46 if outer else b*.46, level-.018),
                        (xr-.024, -.423 if outer else -.297, top-.036),
                        (xr-.02, -.381, inlet[2]+.066), (inlet[0]+.087, -.378, inlet[2]), inlet]
            a.run("HEADER BLEED HOSE" if s>0 else "BALANCE HOSE", "hose", path, .005 if s>0 else .013)
    if electric:
        a.boss("THERMAL PUMP", "cast_alu", (x-.148, .715, .115), .0425, .14)
        a.boss("SERVICE PORT", "brass", (x-.008, .715, .115), .016, .045)
        a.boss("PORT CAP", "case_blue", (x+.036, .715, .115), .018, .012)
        a.box("PORT SHIELD", metal, (x-.05, .715, .167), (.174, .132, .007))
        a.box("PUMP CRADLE", "rubber", (x-.084, .715, .068), (.108, .106, .017))
        # Run level from the header to the pump. Bring the return down
        # through the central opening, clear of the passenger footwell.
        # On the low entry the floor rail is up beside the pump. Dip
        # under it as the hoses cross the rail, above the bumper opening.
        low = v.mouth[1] > -.40
        feed = [(x-.12, .428, .052), (x-.13, .59, .052)] if low else [(x-.104, .495, .132)]
        a.run("THERMAL HOSE", "hose", [(x-.08, y, z-.061), *feed, (x-.11, .675, .111)], .013)
        if v.pack:
            route = ([(x-.165, .62, .046), (x-.165, .366, .046)] if low
                     else [(x-.183, .62, .13), (x-.183, .297, .13)])
            a.run("CHILLER HOSE", "hose", [(x-.139, .715, .115), *route,
                  (xr+.029, .22, top+.023), (xr-.018, -.165, top+.041), (xr-.174, -.321, top-.018),
                  (outlet[0]-.042, -.343, outlet[2]+.066), outlet], .012)
            a.box("PUMP CONTROLLER", "black", (x-.094, .782, .116), (.098, .046, .069))
            a.run("PUMP CABLE", "hose", [(x-.114, .716, .134), (x-.135, .762, .148), (x-.103, .781, .124)], .005)
    else:
        b, d = oil
        if old:
            x -= .27
        a.box("OIL FILL BRACKET", metal, (x-.012, b, d), (.028, .12, .08))
        neck(a, "OIL", (x, b, d), .0325, "black")
        a.boss("OIL SYMBOL", "yellow_hose", (x+.043, b, d), .008, .002, 8, "oil_lid")
        stick = b-.116*np.sign(b)
        a.boss("DIPSTICK SEAL", "rubber", (x-.026, stick, d+.01), .012, .055)
        a.doors["stick"] = kit.Door((x, stick, d+.01), "slide", (.18, 0, 0))
        a.parts.append(kit.revolve("DIPSTICK LOOP", "yellow_hose",
                       [(.014, 0), (.022, 0), (.022, .008), (.014, .008)], 24, "x", node="stick", closed=True
                       ).moved(t=(x+.025, stick, d+.03)))
        a.box("DIPSTICK BLADE", "steel", (x-.058, stick, d+.01), (.175, .006, .002), 0, "stick")
        if v.pack:
            # The oil extension falls to the timing case. Keep the stick
            # alongside the engine down to the wet sump, out of the fan disc.
            side = np.sign(b)
            front = outlet[0]-.125
            path = [(x, b, d), (x-.08, b, d-.03), (x-.161, side*.396, d-.063),
                    (front+.08, side*.396, h+.225), (front, side*.266, h+.136), (front, side*.15, h+.12)]
            low_floor = site or (not old and v.bay[3] <= .8)
            if low_floor:
                # The site and town cabs have their intakes at floor height. Drop down
                # outside the end tie before turning in under the foot pan.
                path[1:3] = [(x-.008, b, d-.125), (x-.161, side*.396, d-.143)]
            if old:
                path = [(x, b, d), (x+.078, b, h+.316), (front-.067, side*.293, h+.218),
                        (front, side*.16, h+.126)]
            a.run("OIL FILL PIPE", "rubber", path, .024)
            a.run("DIPSTICK GUIDE", "steel", [(x-.021, stick, d+.01), *([(x-.026, stick, d-.105)] if low_floor else []),
                  (x-.125, side*.369, d-(.121 if low_floor else .056)),
                  (front-.055, side*.357, h+.152), (front-.125, side*.245, h-.074),
                  (front-.24, side*.14, h-.215)], .006)
    if old and v.pack and air:
        from ._period import cleaner
        cleaner(a, air, metal)
    return a.model()


MODULES = tuple(replace(m, version=3) for m in groups("behind_grille", make, ("carrier", "bay", "hand", "mouth", "pack")))
