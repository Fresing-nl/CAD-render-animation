"""Where a camera stands inside a car (task 0905h): on a seat, in the doorway's room, at the end looking along it. In the vehicle's own metres, so that it rides along."""
from __future__ import annotations

from typing import NamedTuple


class Eye(NamedTuple):
    id: str
    label: str
    says: str
    at: tuple
    to: tuple
    lens: float


def plan_of(sp):
    """(The car's plan, its body's piece) of a metro car or a tram, or None."""
    from ... import spec as SP
    from ...train_frame import FRAME
    from .. import _city, body_metro, body_tram
    if not SP.can_be_full(sp):
        return None
    piece = next((p for p in FRAME.layout(sp).pieces() if p.kind == "body"), None)
    if piece is None:
        return None
    v = piece.v
    make = body_metro.Metro if piece.module.id == "metro_car" else body_tram.Tram
    return make(_city.Say(v, toilet="no", decks="one", panes="band" if v.panes == "band" else "single")), piece


def places(P) -> list:
    """The places in the saloon, in the car body's own metres: on a seat, beside a door, at the end."""
    from .._city import placed
    f, L, out = P.bed, P.L, []
    seats = placed(P, P.v)
    row = [(x, y, z, 0) for x, y, z, _w in seats.benches[1]] + [(x, y, z, w) for x, y, z, w in seats.seats if y > 0]
    if row and P.v.inside != "empty":
        x, y, z, way = min(row, key=lambda q: abs(q[0] + L * .42))
        out.append(Eye("seat", "From a seat", "Sits on a seat and looks across the car", (x + .10 * way, y - (.16 if way == 0 else 0), z + 1.18), (x + 2.6 * (way or 1), -.55, z + 1.02), 17.0))
    if P.doors:
        x, h = min(P.doors, key=lambda q: abs(q[0]))
        far = -L + .6 if x + L > L - x else L - .6
        s = 1 if far > x else -1
        out.append(Eye("door", "At the door", "Stands beside a door and looks along the car", (max(-L + .45, min(L - .45, x - s * .42)), .34, f + 1.62), (far, -.45, f + 1.15), 18.0))
    out.append(Eye("end", "Along the whole car", "Stands at one end, in the middle, and looks to the other end", (-L + .42, .22, f + 1.66), (L, -.10, f + 1.02), 18.0))
    return out


def eyes(sp) -> list:
    """The places a camera may take in this car, the best one first."""
    got = plan_of(sp)
    if got is None:
        return []
    P, piece = got
    put = lambda p: tuple(a + b for a, b in zip(p, piece.at))                             # noqa: E731
    f = P.bed + piece.at[2]
    out = [e._replace(at=put(e.at), to=put(e.to)) for e in places(P)]
    seat = {"cab_metro": .37, "cab_tube": .17, "cab_tram": .30, "cab_round": .17}                       # where the driver sits before the cab's back wall
    for p in spec_pieces(sp):
        if p.kind == "head" and p.module.id in seat:
            (tx, ty), xs, up = p.turn, seat[p.module.id], f + (.10 if p.module.id == "cab_tram" else .06)
            there = lambda x, y, z, p=p, tx=tx, ty=ty, up=up: (p.at[0] + tx * x, p.at[1] + ty * y, p.at[2] + up + z)            # noqa: E731
            out.append(Eye("cab", "Behind the driver", "Stands in the driver's cab and looks over the desk at the way ahead", there(.09, .24, 1.66), there(xs + .85, -.10, .74), 15.0))
            break
    return out


def spec_pieces(sp) -> list:
    from ...train_frame import FRAME
    return FRAME.layout(sp).pieces()


__all__ = ["Eye", "eyes", "places"]
