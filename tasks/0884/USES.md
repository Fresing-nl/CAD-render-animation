# What a trailer is for: the table behind Random (task 0884l)

`fresing_render/core/vehicles/trailer_uses.py`. For 0884e – k and n (their bodies and loads), 0884m (the page), 0885 (the rider), 0887 (a ball behind a van).
The sister of `truck_uses.py` (`tasks/0883/USES.md`): the same rows, places, numbers and versions.

## Asking

| Call | Gives |
| --- | --- |
| `V.random_spec(seed, {"group": "trailer"})`, or a trailer's `kind` or `design` | one trailer alone, legs down, lamps off |
| `trailer_uses.random_trailer(seed, hold)` | the same |
| `trailer_uses.random_combination(seed, hold)` | a truck with the trailer behind it (`sp["trailer"]`): the use is thrown first, then the trailer, then a truck that fits |
| `trailer_uses.truck_for(seed, trailer, hold)` | another truck; the trailer is locked (only its legs go up) |
| `trailer_uses.trailer_for(seed, truck, hold)` | another trailer; the truck is locked |
| `trailer_uses.several(n, seed, hold, fleet, behind)` | a parked row, or combinations: none is the same as one of the nine before it; `fleet` = one owner's |
| `trailer_uses.uses(place, behind)`, `PLACES` | what a page offers; two places more than trucks: marina, shipyard |
| `trailer_uses.escorts(sp)` | `{"front": 1, "rear": 1}`: escort cars for the picture. An estimate, no rule of any country |
| `trailer_uses.length(sp)` | metres over all, with everything behind it |

**`hold`** takes any choice of a trailer by its id (a page's lock) and `use`, `place`, `design`, `kind`, `axle_count`, `long`, `colours`, `kit`, `scheme`, `paint`, `dirt`, `state`, `version` as for a truck, and:

| Hold | |
| --- | --- |
| `"truck"` | designs, or what is held of the truck: `{"design": "truck_site", "crane": "any"}` |
| `"long_sets": True` | long combinations (up to 25.25 m) may come too; without it only `"use": "long_sets"` gives one |
| `"second"` | the trailer behind this one, as it is |

What cannot be is a `ValueError` "No trailer fits what is held" / "No truck with a trailer fits what is held". Only what is on offer is drawn, unless a `design` is held by its name.
**Whoever stores a number instead of the vehicles stores `trailer_uses.VERSION` beside it.**

## Adding a use, or a body to one

One row `Use(id, label, {place: how often}, ways=(Way(…),), trucks=(TU.Way(…),))`. A `Way` = its starts and any choices (a table, a pair from – to, one value), things with their chance
(`"-pallet_box": .6` = the usual one stays away), `second` = the trailer behind it, `pulled=False` = it is never drawn behind a truck, `trucks` = who pulls it; without: the use's, else those of the truck table's use of the same name.

**Waiting for their body** (rows without `ways`, never drawn): `timber`, `animals`, `walking_floor`, `cars`, `boats`, `glass`, `coils`, `side_loader`, `yard`. A task whose body has the owner's OK gives the row its `ways`.
**Waiting for something else:** `small` stands alone until a car or a van has a ball coupling; `long_goods` gets the flat trailer pulled out when a load can lie over both its beds (0884k).
**Loads** are crates and tubes until 0884k: a crate's `weight` is held where it stands for something light (bales).

**The rule of versions:** once a version is on `main` nothing in it changes; something new gets `VERSION` + 1 in `since=`. Then `~/venv/bin/python tests/test_trailer_uses.py --record`.

## What to know when a truck does not fit

- A tractor with three axles reaches about 2.1 m behind the king pin: it gets a short rear end (`overhang` .7), the trailer a neck of 3.2 m or more (heavy ones 3.8) and legs at 2.2 m.
- A truck with a drawbar trailer may be 18.75 m: with a 7.3 m trailer the truck's own body is 6.0 – 6.9 m.
- `~/venv/bin/python tests/test_trailer_uses.py --prove 10000` (about 75 s) throws so many, says what is wrong and how often each came.

Look at them: `~/venv/bin/python tools/trailer_line_up.py --out <folder> --uses heavy,bales --each 2`.
