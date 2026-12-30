"""Floor bins outside the tunnel and a drawer on two runners in the aisle.
The insulated chest opens from above with the berth raised, clear of the seat.
"""
from ..kit import Door, Model, rbox, tube
from .sleeper import finish, screw, sets


def tray(out, name, mat, back, front, y, w, z, h, t, node="body"):
    d = front-back
    out.append(rbox(name+" FLOOR", mat, (d, w, t), (back+d/2, y, z+t/2), .004, 1, node))
    for s in (-1, 1):
        out.append(rbox(name+" SIDE", mat, (d-2*t, t, h-t),
                        (back+d/2, y+s*(w-t)/2, z+(h+t)/2), .004, 1, node))
        out.append(rbox(name+" END", mat, (t, w, h-t),
                        (back+d/2+s*(d-t)/2, y, z+(h+t)/2), .004, 1, node))


def make(v, trim):
    cloth, shell, edge, pull = finish(v, trim)
    out, doors = [], {}
    front, back = v.deep-.08, .055
    inner, outer = v.tunnel_half+.012, min(v.wide/2-.065, 1.01)
    width = outer-inner
    for s in (-1, 1):
        y = s*(inner+outer)/2
        fridge = s == -v.hand
        height = v.high-.048
        tray(out, "FRIDGE" if fridge else "BIN", "rail_linen" if fridge else "interior",
             back, front, y, width, 0, height, .028 if fridge else .014)
        out.append(rbox("CHEST FASCIA", shell, (.016, width, height-.01), (front+.008, y, height/2), .007, 2))
        for side in (-1, 1):
            out.extend(screw(front+.016, y+side*(width/2-.028), .041))
            out.append(rbox("BERTH SUPPORT", "black", (front-back, .018, v.base-height),
                            ((front+back)/2, y+side*(width/2-.009), (height+v.base)/2), .003, 1))
        if fridge:
            doors["cooler"] = Door((back+.012, y, height+.025), "y", 32)
            out.append(tube("COOLER HINGE", "steel", [(back+.012, y+s*.18, height+.025) for s in (-1, 1)], .008, 8))
            out.append(rbox("FRIDGE SEAL", "vinyl", (front-back, width-.04, .008), ((front+back)/2, y, height+.004), .003, 1, "cooler"))
            out.append(rbox("FRIDGE LID", shell, (front-back, width-.04, .023), ((front+back)/2, y, height+.0195), .009, 2, "cooler"))
            out.append(rbox("COOLER LIP", pull, (.017, .114, .014), (front+.008, y, height+.018), .005, 1, "cooler"))
            for k in range(7):
                out.append(rbox("COMPRESSOR LOUVRE", "dark", (.006, .132, .006),
                                (front+.018, y, .06+.013*k), .002, 1))
        else:
            out.append(rbox("BIN INSERT", cloth, (.01, width-.09, height-.086), (front+.019, y, height/2), .004, 2))
    # Keep the heavy slides on the fixed bridge, with the smaller channels on the tray.
    z = v.tunnel_high+.005
    out.append(rbox("DRAWER BRIDGE", "grey", (front-back, 2*inner, .012), ((front+back)/2, 0, z+.006), .003, 1))
    h, length = v.high-z-.029, min(.46, front-back)
    travel = min(.35, length-.09)
    # Narrow cabs have a smaller aisle between the two seat backs.
    half = .192 if v.wide < 2 else .245
    doors["drawer"] = Door((front, 0, z), "slide", (travel, 0, 0))
    tray(out, "DRAWER", "grey", front-length, front, 0, 2*half, z+.017, h, .009, "drawer")
    for s in (-1, 1):
        out.append(rbox("DRAWER RUNNER", "steel", (length, .016, .031), (front-length/2, s*(half+.015), z+.0275), .003, 1))
        out.append(rbox("SLIDE CHANNEL", "black", (length, .007, .019), (front-length/2, s*(half+.0035), z+.03), .002, 1, "drawer"))
        out.append(rbox("BRIDGE END", shell, (.025, inner-half-.025, v.high-z-.012),
                        (front, s*(inner+half+.025)/2, (v.high+z+.012)/2), .005, 1))
    level = z+.017+h/2
    out.append(rbox("DRAWER FACE", edge, (.019, 2*half+.035, h+.01), (front+.0095, 0, level), .008, 2, "drawer"))
    out.append(rbox("DRAWER ESCUTCHEON", "dark", (.007, .163, .049), (front+.021, 0, level), .003, 2, "drawer"))
    out.append(tube("DRAWER PULL", pull, [(front+x, y, level) for x, y in
                ((.023, -.063), (.046, -.057), (.046, .057), (.023, .063))], .007, 10, "release", spline=4))
    doors["release"] = Door((front+.023, 0, level), "y", 22, "drawer")
    return Model(out, doors=doors)


MODULES = tuple(sets("in_under_bunk", make, ("hand", "tunnel_half", "tunnel_high", "base")))
