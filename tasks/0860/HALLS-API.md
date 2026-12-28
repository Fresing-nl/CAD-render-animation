# Several generated workshops in one project – hand-over note (task 0860b)

For 0860d (the things as objects), 0860f (saved workshops) and h (yards). Code: `core/workshop_halls.py` (plain Python) and
`blender/ops_maker_generate.py`. Tests: `tests/test_workshop_halls.py`, `tests/test_maker_generate.py`.

A project has ONE workshop. Outdoors it may hold several buildings; each generated one keeps its own record, so each can be
made again alone. `core/workshop_gen.py` (0860a) knows one hall; this module cuts one out and puts it back.

## In the settings

- The first hall is as 0860a wrote it: `ws.more["generated"]` = its record (kind, size, seed, looks, things, rules, fixed), its own
  ids. Each further one is a row in `ws.more["halls"]`: `{"generated": the record, "ids": {the generator's id: the id here}}` (two
  halls cannot both have a wall "wAB"). Read them with `H.halls(ws)`, never by hand.
- `ws.more["things"]` stays ONE list for the whole workshop; `H.pull(ws, hall)[0].more["things"]` = one hall's own.
  **0860d:** draw from the one list; after `again(scene, "things")` only one hall's rows changed.

## Calls

```python
from ..core import workshop_halls as H
H.halls(ws, buildings=None)        # [Hall]: .id (its building's id), .rec (the record), .building, .ids, .row
H.hall_of(ws, building_id)
sub, rest = H.pull(ws, hall)       # the hall as a workshop of its own (G.again / G.changed work on it) + everything else
ws2, hall2 = H.put(rest, made.ws, hall.ids)   # put back; the ids it had are kept, so nothing else is made again
H.remove(ws, building)             # a building with its row, doors, crane, things; the others stay to the letter
H.changed(sub)                     # ({"shape", "looks", "things"}, ["moved a door", "added a room"])
H.in_the_way(rest, new)            # the name of the building it would stand on, "" = free
H.places(…), H.round_machine(…)    # where a further hall goes / the free floor under the machine
```

In Blender (one undo step each when a button calls them): `ops_maker_generate.generate(scene, number)`,
`again(scene, "everything" | "looks" | "things")`, `back(scene)`, `would_lose(scene, what)` → (title, words) of the question,
`target(scene)` = the building the page works on, `hall(scene)` = its generated hall or None, `set_up_test(scene)` /
`check_test(scene)`.

- **Back** remembers this session only (nothing new is saved in the project). After a restart it goes to the number below.
- **0860f:** a saved workshop keeps `more["generated"]` and `more["halls"]`; ids change when it is added beside another one – go through `H.put`.
- The tiles: `tools/make_generator_tiles.py` (again when a kind or its looks change).
