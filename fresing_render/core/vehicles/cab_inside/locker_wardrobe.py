"""Full detail · Tall wardrobe."""
from ..kit import Door, Model, rbox, tube
from ._locker import case, handle
from ._furniture import fitting


def make(v):
    y = -.72*v.hand
    out = case(v, .084, y, .012, .47, .38, 1.20)
    out.append(tube("HANGER BAR", "alu", [(.302, y+s*.18, 1.097) for s in (-1, 1)], .011, 16))
    out.append(rbox("WARDROBE SLIDER", v.material, (.019, .377, 1.19), (.565, y, .612), .007, 2, "slide"))
    handle(out, .576, y-v.hand*.102, .73, "slide")
    for s in (-1, 1):
        out.append(rbox("TRACK", "alu", (.026, .74, .012), (.564, y+.18*v.hand, .612+s*.601), .003, 1))
        out.append(rbox("TRACK STAY", "alu", (.468, .024, .012),
                        (.318, y+.536*v.hand, .612+s*.601), .003, 1))
    # Raise the sliding door and its track clear of the tunnel on a plinth.
    out = [q.moved(t=(0, 0, .33)) for q in out]
    out.append(rbox("WARDROBE PLINTH", "grey", (.452, .375, .33), (.314, y, .177), .009, 1))
    return Model(out, doors={"slide": Door((.564, y, .942), "slide", (0, v.hand*.348, 0))})


MODULE = fitting("locker_wardrobe", "Tall wardrobe", "in_lockers_rear", make, "cab_walnut")
