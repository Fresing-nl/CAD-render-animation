"""Study 0597 W: the sails the pictures show (tracks of the hull's middle in the water's frame, metres / seconds)."""
import wake2 as W

TURN_RADIUS = 300.0      # m: 2.5 ship lengths (a tight turn for a 120 m ship; chosen so the picture holds it)


def straight(hl: float, knots: float = 10.0, seconds: float = 600.0) -> W.Track:
    """Sailing straight along +x for ``seconds``; at the end the transom is at x = 0 (where the model was built)."""
    return W.sail([("straight", seconds, knots)], dt=0.5, x0=hl - knots * W.KNOT * seconds)


def turn(hl: float, knots: float = 10.0, lead: float = 90.0) -> W.Track:
    """``lead`` s straight (90), a 90° turn to port, 45 s straight, 45 s slowing down to a stop, then lying still
    2 min: 392 s with the lead of 90. The stern swings out in the turn (the pivot point lies a third of the length
    ahead of the middle). A longer lead starts further back: the turn stays where it is (the final pictures and the
    clip use 150 s, so the trail's beginning lies outside the picture)."""
    pieces = [("straight", lead, knots), ("turn", 90.0, TURN_RADIUS, knots), ("straight", 45.0, knots),
              ("speed", 45.0, 0.0), ("stop", 120.0)]
    return W.sail(pieces, dt=0.25, x0=-520.0 - (lead - 90.0) * knots * W.KNOT, y0=-250.0, half_length=hl, pivot=0.33)


def circle(hl: float, knots: float = 10.0) -> W.Track:
    """A track that crosses itself: straight, a full circle and a bit, straight on (the tests' and a diagram's)."""
    return W.sail([("straight", 60.0, knots), ("turn", 450.0, 200.0, knots), ("straight", 100.0, knots)], dt=0.25)
