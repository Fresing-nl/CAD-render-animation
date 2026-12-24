"""Task 0834e: a moved building takes the loose walls at its corners along, with their doors (finding B14 of 0829b,
``tasks/0829/b/workshop/s8_fuzz_rebuild.py`` and ``s14_loose.py``): ``changes`` names every part that differs from a fresh
build."""

import random

import numpy as np
import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_marks as MK
from fresing_render.core import workshop_mezz as MZ
from fresing_render.core import workshop_presets as P
from fresing_render.core import workshop_site as S


def sig(part):
    a = part.arrays()
    return tuple(np.asarray(a[k]).round(4).tobytes() if np.asarray(a[k]).dtype.kind == "f" else str(a[k])
                 for k in sorted(a))


def remade(have, ws, was, names_before, **kw):
    """The parts as the app keeps them: only what ``changes`` names is made again."""
    names = set(W.changes(ws, was=was, **kw))
    now = set(W.part_names(ws))
    names = (names & now) | (now - names_before) | (now - set(have))
    out = {k: v for k, v in have.items() if k in now}
    out.update({k: sig(v) for k, v in W.parts(ws, only=names).items()})
    return out


def test_the_loose_walls_door_goes_along_with_the_building():
    ws = W.example()
    ws.remove_wall("wDE")                                # the hall's walls stand loose now, at the shop's corners
    have = {k: sig(v) for k, v in W.parts(ws).items()}
    was, names = W.topology(ws), set(W.part_names(ws))
    b = S.buildings(ws)[0]
    S.move_building(ws, b, 0.0, 30.0, 0.0)
    got = remade(have, ws, was, names, level=b.rooms[0])
    fresh = {k: sig(v) for k, v in W.parts(ws).items()}
    assert [k for k in fresh if got.get(k) != fresh[k]] == [] and set(got) == set(fresh)
    assert any(k.startswith("opening") for k in fresh)


def edit(R, ws):
    """One random edit of the workshop: what ``changes`` is asked with, or None (nothing done)."""
    k = R.choice(["corner", "room", "mezz", "setmezz", "rmmezz", "mark", "level", "move", "move", "rmwall", "opening",
                  "steel"])
    r = R.choice(ws.rooms)
    if k == "corner":
        i = R.choice(sorted(ws.nodes))
        x, y = ws.nodes[i]
        ws.move_node(i, x + R.uniform(-1.5, 1.5), y + R.uniform(-1.5, 1.5))
        return {"node": i}
    if k == "room":
        a, v = R.choice([("roof", R.choice(W.ROOFS)), ("eaves", R.uniform(5, 10)), ("pitch", R.uniform(10, 25)),
                         ("teeth", R.randrange(4)), ("columns", "grid"), ("lamps", "highbay")])
        setattr(r, a, v)
        return {"room": r.id}
    if k == "steel":
        r.steel = R.choice(W.STEELS)
        return {"room": r.id}
    if k == "mezz":
        m = MZ.new_id(ws)
        ws.mezzanines.append(MZ.along_wall(ws, r.id, R.choice(("back", "front")), 4.0, mid=m))
        return {"mezzanine": m}
    if k in ("setmezz", "rmmezz"):
        if not ws.mezzanines:
            return None
        m = R.choice(ws.mezzanines)
        if k == "rmmezz":
            ws.mezzanines.remove(m)
        else:
            m["deck"] = R.uniform(2.5, 6.0)
            m["x"] += R.uniform(-30, 30)
        return {"mezzanine": m["id"]}
    if k == "mark":
        m = MK.new_id(ws)
        x, y = R.choice(list(ws.nodes.values()))
        ws.markings.append({"id": m, "kind": R.choice(MK.KINDS), "points": [[x, y], [x + 5, y + 1], [x + 3, y + 6]]})
        return {"marking": m}
    if k in ("level", "move"):
        b = R.choice(S.buildings(ws))
        if k == "level":
            S.set_level(ws, b, R.choice((0, 1, -0.5)))
        else:
            S.move_building(ws, b, R.uniform(-3, 3), R.uniform(30, 40), R.uniform(-30, 30))
        return {"level": b.rooms[0]}
    if k == "rmwall":
        w = R.choice(ws.walls)
        ends = (w.a, w.b)
        ws.remove_wall(w.id)
        left = [q for q in ends if q in ws.nodes]
        return {"node": left[0]} if left else {}
    w = R.choice(ws.walls)
    return {"opening": ws.add_opening(w.id, ws.length(w.id) * R.uniform(0.3, 0.7), R.choice(("door", "roller"))).id}


@pytest.mark.parametrize("part", range(4))
def test_after_random_edits_the_kept_parts_are_a_fresh_build(part):
    done, moved, seed = 0, 0, part * 1000
    while done < 400:                                    # 1,600 edits over the four parts
        R = random.Random(seed)
        ws = P._copy(W.example() if seed % 2 else P.builtin("ASSEMBLY", size=(24, 16, 8)))
        S.add_building(ws, "store", (80, 10), R.choice((0, 30)), R.choice((0, 1.5)))
        have, log = {k: sig(v) for k, v in W.parts(ws).items()}, []
        for _step in range(8):
            if not ws.rooms or not S.buildings(ws):
                break
            was, names, back = W.topology(ws), set(W.part_names(ws)), P._copy(ws)
            try:
                kw = edit(R, ws)
            except W.WorkshopError:                      # refused: as it was
                ws = back
                continue
            if kw is None:
                continue
            log.append(kw)
            have = remade(have, ws, was, names, **kw)
            fresh = {k: sig(v) for k, v in W.parts(ws).items()}
            stale = [k for k in fresh if have.get(k) != fresh[k]]
            assert not stale and set(have) == set(fresh), (seed, log, stale)
            done += 1
            moved += "level" in kw
        seed += 1
    assert moved > 40
