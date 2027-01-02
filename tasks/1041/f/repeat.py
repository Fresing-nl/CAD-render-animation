"""Round 3 check. From the repository root run python tasks/1041/f/repeat.py with the Blender venv."""
import json
import sys
from collections import Counter
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "1035/z"))
import views
import fresing_render
from fresing_render.blender import make_place, maker_site, maker_workshop, maker_world_parts, place_changes, place_far
from fresing_render.blender import review_proposals, review_things, world_handoff, workspaces
from fresing_render.core import place_far as far, place_store, world_edits

PLACES = {"canal": (36, 0), "bridge": (-95, 0), "park": (0, -56), "chapel": (-56, -20)}


def repeat(scene, name):
    def make(**kwargs):
        square = place_store.Square.of(views.sample.LAT, views.sample.LON, 240)
        make_place.make_now(scene, lambda: views.square(name, 240), square, **kwargs)

    def book():
        return world_edits.Book.from_text(make_place.made(scene)["world"]["book"])

    def inventory():
        details = maker_world_parts.collection(scene)
        return (Counter(o.get(maker_world_parts.KEY) for o in details.objects),
                Counter(o.get(maker_workshop.TAG) for o in maker_workshop.collection(scene).objects),
                Counter(p.name for p in book()), Counter(b.id for b in maker_site.buildings(scene)),
                Counter(c.get(maker_world_parts.TAG) for c in place_changes.collections(scene)), len(scene.objects))

    workspaces.use_all(scene)
    review_things._WHO.update(id="w-1021abcd", name="Test")
    make(far=(far.Invented(), False) if name == "canal" else None)
    if name == "canal":
        distant = place_far.collection(scene)
        assert distant and place_far.remove(scene)
        assert place_far.EMPTY in distant and distant not in list(place_changes.collections(scene))
        assert not make_place.changes(scene)

    before = inventory()
    x, y = PLACES[name]
    homes = {b.id for b in maker_site.buildings(scene) if b.area <= 350}
    houses = [p for p in book() if p.kind == "building" and p.walls and p.refs["rooms"][0] in homes]
    houses.sort(key=lambda p: (p.at[0] - x)**2 + (p.at[1] - y)**2)
    rows = [dict(piece=p.name, field="walls", to=colour if p.values["walls"] != colour else "brick brown")
            for p, colour in zip(houses, ["brick red", "brick yellow", "brick red"])]
    answer = json.loads(world_edits.file_text(book(), []))
    answer["rows"] = rows
    ids, aside = world_handoff.paste(scene, json.dumps(answer))
    assert len(ids) == 3 and not aside
    for card in ids:
        review_proposals.accept(scene, card)

    def check():
        world = make_place.made(scene)["world"]
        assert len(world_edits.Layer.from_data(world["layer"])) == 3 and not world["waits"] and not world["aside"]
        ws = maker_workshop.get(scene)
        for row in rows:
            p = book().piece(row["piece"])
            assert p.values["walls"] == row["to"]
            nodes = set(ws.room(p.refs["rooms"][0]).nodes)
            assert {w.material for w in ws.walls if w.a in nodes and w.b in nodes} == {row["to"]}
        return world["layer"]

    layer = check()
    make()
    assert check() == layer and not make_place.changes(scene)
    assert before == inventory() and not make_place.made(scene)["detail_objects"]["edits"]
    print(name, len(before[3]), "buildings,", sum(before[0].values()), "details,", before[-1], "objects", rows, flush=True)


if __name__ == "__main__":
    for place in sys.argv[1:] or PLACES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        fresing_render.register()
        try:
            repeat(bpy.context.scene, place)
        finally:
            fresing_render.unregister()
