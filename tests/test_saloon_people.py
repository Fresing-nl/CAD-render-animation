"""0905h – Build the crowded metro separately so that the trams fit in their test job."""

SECS = 309      # until a run has recorded it (task 1022)
import numpy as np
from test_saloon import body

SPLIT_FROM = "test_saloon"


def check_passengers(design):
    """The low trams' seats beside the aisle, and the feet of who sits there, stood 345 mm over the floor; the metro's camera "At the door" stood in a passenger."""
    from fresing_render.core.vehicles.trains._city import placed
    from fresing_render.core.vehicles.trains.saloon.eyes import places
    m, P, _p = body(design, body_people="many")
    skin = [p.V for p in m.parts if p.name.startswith("PERSON")] or [np.zeros((0, 3))]
    for e in places(P):
        near = np.linalg.norm(np.concatenate(skin) - np.array(e.at), axis=1)
        assert not len(near) or near.min() > .12, (e.id, near.min())
    ground = [p.V[p.T] for p in m.parts if p.name in ("ROOM FLOOR", "ROOM WHEEL BOX")]
    ground = np.concatenate(ground)
    for x, y, z, _w in placed(P, P.v).legs:
        lo, hi = ground[:, :, :2].min(1), ground[:, :, :2].max(1)
        under = ((lo <= [x, y]) & (hi >= [x, y])).all(1) & (np.abs(ground[:, :, 2].max(1) - z) < .012)
        assert under.any(), (x, y, z)


def test_nobody_sits_in_the_air_or_where_a_camera_stands():
    check_passengers("rail_metro_mid")
