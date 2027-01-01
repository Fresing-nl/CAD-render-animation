"""One order for the modifiers on the sea (1026d). Checked by the builders that install the effects.

A harbour window changes the outside water before a deck replaces the inside. Deciding which hull owns
each cut is separate (1026a). Contact reads that finished surface, even where a window added points.
"""

_ORDER = ("Horizon", "Waves", "Shore", "Wake waves", "Fast boat", "Moves", "Flood", "Water's edge", "FR view cut")


def _rank(name):
    effect, _, number = name.partition(" ")
    if effect == "Flood" and number.isdecimal():
        return _ORDER.index(effect), int(number)
    if name in _ORDER:
        return _ORDER.index(name), 0
    return None


def ensure(modifiers) -> bool:
    """Put only our effects in order, preserving sockets, drivers and the slots of unrelated modifiers."""
    names = list(modifiers.keys())
    ours = {name: rank for name in names if (rank := _rank(name)) is not None}
    ordered = iter(sorted(ours, key=ours.get))
    wanted = [next(ordered) if name in ours else name for name in names]
    if names == wanted:
        return False
    for i, name in enumerate(wanted):
        if names[i] != name:
            j = names.index(name)
            modifiers.move(j, i)
            names.insert(i, names.pop(j))
    return True
