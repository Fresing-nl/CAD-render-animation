"""Coolers include seals, air slots, recessed pulls and a power inlet."""
import numpy as np
from ..kit import Door, Model, rbox, tube
from .bunk_storage import tray
from ._locker import handle


def vent(out, x, y, z):
    for i in range(6):
        out.append(rbox("INTAKE SLOT", "black", (.003, .095, .005), (x, y, z+.01*i), .001, 1))
    out.append(rbox("POWER SOCKET", "black", (.007, .044, .031), (x, y+.093, z+.024), .003, 2))
    out.append(tube("POWER CAP", "grey", [(x+a, y+.093, z+.024) for a in (.003, .008)], .011, 12))


def box(v, portable):
    w, d, h = (.31, .42, .36) if portable else (.33, .51, .39)
    y, z, a = -.102*v.hand, v.tunnel_high+.012, .771
    x = a+d/2
    out = []
    tray(out, "ICE BOX", v.material, a, a+d, y, w, z, h-.04, .025)
    out.append(rbox("LID SEAL", "black", (d-.012, w-.012, .007), (x, y, z+h-.0365), .003, 1, "lid"))
    out.append(rbox("INSULATED LID", v.material, (d, w, .033), (x, y, z+h-.0165), .014, 3, "lid"))
    out.append(tube("LID PIN", "alu", [(a+.01, y+s*w*.45, z+h-.012) for s in (-1, 1)], .008, 12))
    handle(out, a+d, y, z+h-.063, "body")
    vent(out, a+d, y-.037, z+.04)
    for s in (-1, 1):
        out.append(rbox("ISOLATOR", "black", (d-.034, .032, .012), (x, y+s*.099, z-.006), .003, 1))
        if portable:
            t = x+s*.123
            for sign in (-1, 1):
                out.append(rbox("WEBBING", "cab_twill", (.033, .005, h+.014),
                                (t, y+sign*w/2, z+h/2-.005), .002, 2))
            out.append(rbox("STRAP", "cab_twill", (.033, w+.005, .005), (t, y, z+h+.002), .002, 1))
            out.append(rbox("CAM LOCK", "alu", (.043, .057, .014), (t, y, z+h+.009), .004, 2))
    if portable:
        # Tie-downs stay tight, so this lid cannot swing independently.
        for item in out:
            item.node = "body"
        return Model(out)
    return Model(out, doors={"lid": Door((a+.01, y, z+h-.012), "y", 52)})


def cabinet(v, w, d, h, count):
    y, a, out, doors = -.698*v.hand, .091, [], {}
    x = a+d
    out.append(rbox("COMPRESSOR CASE", "grey", (d-.038, w, .102), ((a+x-.038)/2, y, .063), .012, 2))
    out.append(rbox("COLD BACK", "rail_linen", (.038, w, h-.102), (a+.019, y, h/2+.063), .009, 2))
    for sign in (-1, 1):
        out.append(rbox("INSULATED SIDE", "rail_linen", (d-.076, .028, h-.102),
                        ((a+x)/2, y+sign*(w/2-.014), h/2+.063), .009, 2))
    for level in np.linspace(.125, h, count*2+1):
        out.append(rbox("COLD SHELF", "rail_linen", (d-.078, w-.056, .016), ((a+x)/2, y, level), .005, 2))
    out.append(rbox("VENT PLINTH", v.material, (.035, w, .103), (x-.02, y, .065), .008, 2))
    vent(out, x-.002, y-.033, .037)
    for i in range(count):
        size = (h-.112)/count
        z = .122+(i+.5)*size
        node = f"door_{i}"
        out.append(rbox("MAGNETIC SEAL", "black", (.009, w-.012, size-.013), (x-.034, y, z), .003, 2, node))
        out.append(rbox("FRIDGE DOOR", v.material, (.03, w, size-.006), (x-.015, y, z), .012, 3, node))
        handle(out, x+.001, y+.115*v.hand, z+size/2-.071, node)
        pivot = (x, y-v.hand*w/2, z)
        doors[node] = Door(pivot, "z", -86*v.hand)
        out.append(tube("HINGE", "alu", [(x, pivot[1], z+s*size*.43) for s in (-1, 1)], .008, 12))
    # Face the aisle. Swinging directly into the seat only allows a crack.
    # Lift the door sill clear of the service cover through the whole arc.
    turn = np.array(((0, -v.hand, 0), (v.hand, 0, 0), (0, 0, 1)))
    at = (.084+w/2, -v.hand*(.954-d/2), v.tunnel_high-.083)
    shift = at-turn @ np.array(((a+x)/2, y, 0))
    out = [q.moved(turn, shift) for q in out]
    for door in doors.values():
        door.pivot = tuple(turn @ door.pivot + shift)
    out.append(rbox("COOLER BASE", "grey", (w-.012, d-.012, at[2]),
                    (*at[:2], at[2]/2+.012), .009, 2))
    return Model(out, doors=doors)
