"""1017j. Count installed Full meshes in all 38 rooms. Run with the project's bpy Python."""
from pathlib import Path
import random
import sys

import bpy  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.core.vehicles import cab_kit, cab_room as room, kit


def measure():
    rng = random.Random(1017)
    counts = {}

    def row(stands):
        result = {}
        for st in stands:
            key = st.part.id, st.v.key()
            if key not in counts:
                counts[key] = kit.triangles(st.part.make(st.v.at("full", True)).parts)
            # A crew cab can have two rows of the same kind of door.
            result[st.place.slot, st.place.on] = counts[key] * (2 if st.place.pair else 1)
        return result

    rooms = [(c.id, s.id, hand) for c in cab_kit.cabs().values() for s in c.sizes for hand in ("left", "right")]
    for index, key in enumerate(rooms):
        r = room.room(*key)
        sets = {}
        for style, label in room.STYLES.items():
            stands, refused = room.filled(r, style=style)
            assert not refused and all(st.part.label == label for st in stands)
            sets[style] = row(stands)
        assert all(q.keys() == sets["work"].keys() for q in sets.values())
        largest = {slot: max(q[slot] for q in sets.values()) for slot in sets["work"]}
        rows = [*sets.values(), largest]
        for _ in range(index, 200, len(rooms)):
            choices = dict.fromkeys(st.place.slot for st in room.filled(r, style="work")[0])
            for slot in choices:
                choices[slot] = rng.choice([m.choice for m in room.SHELF.list("inner") if m.slot == slot])
            stands, refused = room.filled(r, choices)
            assert not refused
            rows.append(row(stands))
        totals = [(sum(n for (i, _), n in q.items() if i in room.INSIDE),
                   sum(n for (i, _), n in q.items() if i not in room.INSIDE)) for q in rows]
        print(*key, totals, flush=True)
        assert all(inside <= 350_000 and behind <= 250_000 for inside, behind in totals)


if __name__ == "__main__":
    measure()
