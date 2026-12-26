# Car parks – hand-over note (task 0895c)

For 0895b (driving on and parking) and whoever brings real vehicles.

**The slots.** `maker_car_park.parks(scene)` = the specs; `maker_car_park.site(scene, id)` = a `core/park_slots.Site` in the world **as it is now**
(bays on a part are where the part is). Give it to `park_plan.load` as it is. Lanes: `way in`, `lane 1` … (one way or both), `cross …` short pieces at
crossings, in a multi-storey one set per floor and the ramps. Slot ids: `A1`, `B12`; in a multi-storey the floor first, `2D4`. Heights: the
building's floors are the slots' `at[2]`; clear height 2.1 m (`car_parks.CLEAR`), so a van is refused in words.

**Who stands there.** `maker_car_park.take(scene, id, ["A4", "B2"])` keeps bays free of standing vehicles: the ones a driven vehicle takes. The
standing ones never move and are not in the clash check. `car_parks.standing(plan)` → [(bay, random number 0 … 1, backwards)].

**Real vehicles.** `core/car_park_cars.py` holds stand-ins. A real design plugs in at two places: `car_park_cars.pick(use, r)` → (kind, colour), and
`maker_car_park._sources()` → the two collections (near, far) with one object per kind in the order `ORDER`. Raise `VERSION`.

**A spec** (`core/car_parks.DEFAULT`): `kind` yard / storeys / own, `use` car / van / truck / bus, `angle` 90 / 60 / 45 / 0, `length`, `width` or
`outline` + `gate` + `holes`, `accessible`, `charging`, `trees`, `lamps`, `barriers`, `arrows`, `surface`, `floors`, `ramp`, `modules`, `fill`,
`seed`, `x`, `y`, `turn`. Only the spec is saved; everything drawn is made from it.

**In `core/park_plan.py`** (0895a's file) one thing changed: leaving the painted lanes over open ground costs more, so that a route follows the
lanes of a large car park instead of cutting across the bays (`Router._route`, `far`).

**Not there:** a deck of several plates as one surface; vehicles on the web 3D page; bays hidden together with their part.
