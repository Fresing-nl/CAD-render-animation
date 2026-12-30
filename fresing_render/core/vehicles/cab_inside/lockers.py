"""Header and rear lockers. The same carcass faces aft over the windscreen."""
from dataclasses import replace

import numpy as np

from ..kit import Door, Model, rbox, tube
from .sleeper import finish, screw, sets


def make(v, trim):
    front = v._module.slot == "in_lockers_front"
    cloth, shell, edge, pull = finish(v, trim)
    w, h = v.wide - .17, min(v.high-.014, .31 if front else .264)
    # Work in the rear unit's frame, then turn the complete header about z.
    if front:
        y, x = zip(*v.front)
        depth = min(.38, v.deep-.04, float(np.interp(w/2, y, x))-.045)
        rear = .0
    else:
        rear, depth = .018, .284
    nose = rear + depth
    mid = rear + depth/2
    out, doors = [], {}
    for z in (.009, h-.009):
        out.append(rbox("LOCKER SHELF", shell, (depth, w, .018), (mid, 0, z), .005, 2))
    out.append(rbox("LOCKER BACK", "interior", (.012, w, h-.036), (rear+.006, 0, h/2), .002, 1))
    out.append(rbox("LOCKER LIP", edge, (.012, w, .03), (nose+.006, 0, .016), .004, 1))
    if not front:
        for y in (-.58, .58):
            out.append(rbox("LOCKER FOOT", "grey", (.005, .07, h-.04), (.0155, y, h/2), .001, 1))
    # Two equal end cupboards around a fixed open bay, or a full bank of doors.
    spans = [w/3]*3 if trim == "work" else [(w-.46)/2, .46, (w-.46)/2]
    a = -w/2+.008
    for i, b in enumerate((-.5*spans[1], .5*spans[1], w/2-.008)):
        for y in ([a, b] if i == 0 else [b]):
            out.append(rbox("LOCKER DIVIDER", shell, (depth-.012, .016, h-.036), (mid+.006, y, h/2), .003, 1))
            out.extend(screw(nose, y, h/2))
        centre, width = (a+b)/2, b-a-.017
        a = b
        out.append(rbox("SHELF LINER", "vinyl", (depth-.022, width, .004), (mid+.008, centre, .020), .001, 1))
        if i == 1 and trim != "show":
            out.append(rbox("SHELF RETAINER", edge, (.009, width, .032), (nose-.005, centre, .037), .003, 1))
            continue
        node = f"lid_{i}"
        top = h-.014
        # The axis lies just outside the front edge so the lid clears the top board.
        doors[node] = Door((nose+.012, centre, top), "y", 90)
        z = (top+.035)/2
        out.append(rbox("LOCKER LID", shell, (.018, width, top-.035), (nose+.012, centre, z), .008, 2, node))
        out.append(rbox("LOCKER FACING", cloth, (.008, width-.034, top-.052), (nose+.023, centre, z), .004, 2, node))
        if trim != "work":
            out.append(rbox("LOCKER INLAY", edge, (.005, width-.042, .011), (nose+.028, centre, top-.022), .002, 1, node))
        for s in (-1, 1):
            y = centre + s*(width/2-.046)
            out.append(tube("LOCKER PIN", "steel", [(nose+.012, y+t, top) for t in (-.03, .03)], .006, 8))
            out.append(rbox("LOCKER HINGE", "grey", (.013, .04, .015), (nose+.006, y, top+.003), .003, 1))
        out.append(rbox("CATCH RECESS", "dark", (.006, .112, .039), (nose+.029, centre, .068), .003, 2, node))
        catch = f"catch_{i}"
        doors[catch] = Door((nose+.034, centre, .078), "y", 28, node)
        out.append(rbox("LOCKER CATCH", pull, (.009, .083, .019), (nose+.035, centre, .068), .004, 2, catch))
    if front:
        # Ribs from the windscreen header to the back of the carcass.
        for y in (-.6, -.25, .25, .6):
            end = float(np.interp(y, *zip(*v.front)))
            length = min(v.deep, end)-depth-.042
            if length > .001:
                out.append(rbox("HEADER BRACKET", "black", (length, .032, .075),
                                (-length/2, y, .056), .003, 1))
        turn, at = np.diag([-1, -1, 1]), (depth+.042, 0, .006)
        out = [p.moved(turn, at) for p in out]
        doors = {n: replace(d, pivot=tuple(turn @ d.pivot + at), far=-d.far) for n, d in doors.items()}
    return Model(out, doors=doors)


MODULES = (*sets("in_lockers_front", make, ("front",)), *sets("in_lockers_rear", make))
