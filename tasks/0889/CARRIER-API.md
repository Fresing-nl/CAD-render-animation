# The other carriers: how to use them (task 0889b)

For 0889c, f and 0900. Metres and tonnes; x forward, y left, z up; x = 0 its front line of wheels, z = 0 the ground. One short text of choices, as with a truck or a transporter (`SPMT-API.md`).

```python
from fresing_render.core import vehicles as V
sp = V.new("yard_transporter", tonnes=400, load="section")
lay = V.design_of(sp).frame.layout(sp)
lay.top, lay.load_at            # height of what carries, where the load's lowest middle point stands
tonnes, words = lay.per_pair(400)
```

| Kind | What the user chooses first | Load | Moves (`lay.ways()`) |
| --- | --- | --- | --- |
| `yard_transporter` | `tonnes` 50 – 1,000 · `lines` 3 – 9 · `long` `width` · `cabs` | `section` | every wheel pair, table `height` |
| `steel_table` | `tonnes` 40 – 400 · `lines` 2 – 12 · `cab` high / low | `slabs` `coils` on a pallet | the same |
| `beam_carrier` | `tonnes` 100 – 900 · `apart` 6 – 40 (two carriers, one drawing) | `i` `box` | the same |
| `reel_carrier` | `tonnes` 50 – 400 · `flange` 3 – 11.4 | `full` `empty` | the same |
| `tube_carrier` | `tonnes` 30 – 400 · `holds` saddles / bunks · `across` `tube` | `tube` `pipes` | the same |
| `factory_platform` | `tonnes` 5 – 100 · `long` `wide` · `driver` radio / cab | `press` `transformer` | wheel sets, `lift` 0.20 |
| `factory_robot` | `tonnes` 5 – 150 · `long` `wide` | `press` `coils` | wheel sets, `lift` 0.10 |
| `air_platform` | `tonnes` 20 – 400 (seven real sizes) · `hose` | `transformer` `press` | – (floats 0 – 12 m/min) |
| `pot_carrier` | `tonnes` 60 – 170 (six real sizes) | `pot` | `rear` (bend ± 40°), `arms`, `pot` (tips) |
| `slab_carrier` | `tonnes` 60 – 200 | `slabs` | `rear`, `tongs` 0.55 |
| `cassette_platform` | `tonnes` 40 / 62 / 90 | `empty` `containers` `coils` | `rear` (behind the tug); `lift` only as a choice |
| `roll_trailer` | `feet` 20 / 40 / 62 · `tonnes` | `containers` `transformer` | `rear` (behind the tug) |

All have `look` = `ribbed` / `smooth`. Those on wheel pairs have `wheels` (straight, left, right, crab, cross, spot; + `radius`, `crab`). `load="none"` = the user's own load: put it at `load_at`.
None is **offered** in the app yet: page, random by use, tour, PC check, lesson and guide are 0889f's.

- In parts every machine stands at rest and `pose` says how far each part is moved. The pot's angle counts against the arms: when a joint raises the arms by a, the pot turns back by a to hang level.
- Cylinders do not stretch in parts yet; steering and rolling on a path are 0889c's.
- Load numbers: `per_pair` ends with "An estimate that looks right; it is no transport plan".
