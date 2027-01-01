# What a truck is for: the table behind Random (task 0883l)

`fresing_render/core/vehicles/truck_uses.py`. For 0883i (its bodies), 0883m (the page), 0884l (trailers), 0887h (vans).

## Asking

| Call | Gives |
| --- | --- |
| `V.random_spec(seed, hold)` | one vehicle of this number |
| `truck_uses.several(n, seed, hold)` | a row: none is the same as one of the nine before it |
| `truck_uses.several(5, seed, hold, fleet=True)` | "five of ours": one paint, one type, each built differently |
| `truck_uses.uses(place)`, `PLACES` | what a page offers under "What is it for?" and "Where?" |
| `truck_uses.length(sp)` | metres over all, with the trailer |

**`hold`** takes any choice of a truck by its id – that is a page's lock – and:

| Hold | |
| --- | --- |
| `"use"`, `"place"` | one, or for uses also several or how often each |
| `"design": "truck_site"` | only type 4 |
| `"crane": "any"` | with a crane |
| `"axle_count": 3` or `(3, 4)` | at least, at most |
| `"long": 9.0` or `(7, 9)` | metres over all with the trailer |
| `"trailer"` | `"none"`, `"any"`, designs, or one whole trailer |
| `"colours"`, `"kit"`, `"scheme"`, `"paint"`, `"dirt"`, `"state"` | as before; `paint` = exactly this |
| `"version"` | the table as it was then |

What cannot be is a `ValueError` "No vehicle fits what is held". The vehicle keeps its use: `sp["use"]`.
**Whoever stores a number instead of the vehicles stores `truck_uses.VERSION` beside it.** Placed vehicles store their whole text and never change.

Version 5 uses the new drive and frame when choosing a truck. For example, the short 8×4 leaves room behind its wheels for a suction excavator. A number stored with versions 1 to 4 still uses the earlier frame. A driver who selects an engine explicitly gets the new drawing.

## Adding a use, or a body to one

One row `Use(id, label, {place: how often}, ways=(Way(…),))`. A `Way` = one way to build it: types, body, axles, trailers, other choices
(a table, a pair from – to for a number, or one value) and things with their chance; `"-spoiler": .9` = the usual spoiler stays away.
Only what the table names is ever drawn, with the table's weights – a module's own `weight` does not count here.

**Waiting for their body** (rows without `ways`, never drawn): `cars`. (The usual rear loader, body `refuse`, still waits for its OK: `refuse` draws the other four, 0894e.) Give the row its `ways` when the body is there and has the owner's OK (0883i's bodies: 0894).
**A body's own choices** go into `choose` as `body_…` (`"body_cargo": {"sand": 3}`): what is not named there stays at its first option. A truck that runs empty gets no cargo by itself.

**The rule of versions:** once a version is on `main` nothing in it changes. Something new gets the next number: `VERSION` + 1, and `since=` on the
new `Use` or `Way`, or `(weight, since)` instead of a weight in a table. Then `~/venv/bin/python tests/test_truck_uses.py --record`.
The test says when an older version draws other trucks than it did. (Paint is left out of that: `paint.py` has its own rules.)

**Buses** have a table of their own (0888g): `bus_uses.py`, same words, same rule of versions, `tests/test_bus_uses.py --record`; `tools/bus_line_up.py` shows them. A `Way` there names only types, choices, things and
what the sign says. **0888c, when the regional and the articulated bus go on offer:** `offered=True` in `buses/<type>.py`, `VERSION = NEXT` in `bus_uses.py` (their rows wait there), then `--record`.

**Vans:** `Way(…, kind="van")` is meant for them, once their designs have a `frame`. Not tried yet: today every way is a truck, and the count of axles
(`_throw`, `_within`) is asked from the trucks' shelf.

Look at them: `~/venv/bin/python tools/truck_line_up.py --out <folder> --uses sand,heavy --each 2`.
