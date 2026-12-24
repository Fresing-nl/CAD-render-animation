# KINDS-API – nine kinds of vessel as numbers, and a hull read from a model

Task 0839c, 23 Dec 2026. For **0839b** (sailing vessels), **0839e** (the panel), **0843a** (driving), **0837c** (ships drawn
to these numbers), **0838c** (thruster wash) and **0840b** (roll stability of floating ships). No Blender, nothing stored in a project yet.

| File | What |
| --- | --- |
| `core/vessel_kinds.py` | `KINDS` / `BY_KEY`: RIB, CTV, TUG, MULTICAT, PSV, CLV, BARGE, JACKUP, YACHT; own kinds; `from_model` |
| `core/hull_read.py` | `Hull(points, triangles)` → `Water`: waterline, weight, draught, KB, BM, fullness, two hulls or one |
| `core/units.py` `FIXED` | kW, seconds, °/min, ship lengths: `show_fixed`, `read_fixed` |
| `core/locations.py` | the kind `vessels` ("Vessels" folders; part of a `.frsetup`) |

## In ten lines

```python
from fresing_render.core import vessel_kinds as vk, vessel_motion as vm
k = vk.BY_KEY["TUG"]                                    # metres, tonnes, KNOTS, seconds, kW, °/min, ship lengths
ship = vk.ship(k)                                       # vessel_track.Ship (SI)
resp = vm.response(k.length, k.beam, k.roll_setting)    # NOT k.roll_period, see below
g = vk.from_model(points, triangles, weight=7000.0)     # g.kind (key "OWN"), g.read, g.order (nearest first), g.z, g.notes
vk.problems(k)                                          # [] or plain sentences for the panel
low, high = vk.sizes(k); q = vk.scaled(k, 24.0)         # every length from low to high passes problems()
props = tuple(((1 + t.ahead) * k.lwl / 2, t.port * k.beam / 2, t.diameter)      # for wake.Hull(k.lwl, k.bwl / 2, props)
              for t in k.thrusters if t.kind != "TUNNEL")
path = vk.save(folder, kind); kind, notes = vk.load(path)
```

## What to know

- **`roll_period` or `roll_setting`.** `vessel_motion.natural_periods` shortens the panel's Roll period for a hull narrower
  than 28 m. `roll_setting` is the value to put into that setting so that she rolls at `roll_period`.
- **`draught` is the hull body's**; `below` = a keel, a skeg, thrusters or a jack-up's legs under it; `deepest` = both. Water
  resistance, the wake and "touches the ground" need different ones.
- **`Hull.at_draught`** (task 0866e) looks for every waterline this draught fits and takes the one that carries most: a
  jack-up's hull, not her legs alone. `Water.others` = (z, t) of each other one that carries at least a tenth of it; then
  `from_model`'s `notes` name both. What hangs below has at most a quarter of her plan. `Hull.deck`, `Hull.bottom` =
  the hull's own, without house, crane and legs.
- **`block` can pass 1:** legs, a skeg or pontoons count in her water but not in the box `lwl x bwl x draught`.
- **One list of limits** (task 0866e): `limits(kind)`, from `CONTROLS`' ranges, `CHOICES`, the texts and the thrusters.
  `problems` begins with it, `save` raises `KindError` with its sentences, and `read` takes exactly what it lets pass:
  what is fine comes back as it was saved. A hand-made file with a number outside gets the base kind's, with a note.
- **`scaled`** keeps speeds and ship lengths, except that a small boat's circle and stopping way grow, in her lengths, to
  what the water gives grip for (`HARDEST_TURN`, `HARDEST_STOP`, 15 % kept in hand).
- **Stability:** `gm` is stored, the roll period follows. The floating boxes of 0840b (`core/floaters.py`) do **not** take
  `gm`: a body there rights itself by its cells and its centre of gravity (`cg`, from the box's
  middle). For a kind's GM: `cg` z = KB + BM - GM - half the box's height, for a box KB = T/2, BM = B²/(12 T).
- **Under tow** (BARGE): `accel_s`, `stop_lengths`, `turn_lengths`, `spin`, `side` are 0 and `thrusters` is empty.
  `ship()` then gives `vessel_track`'s usual values; sail her with `drive_plan.towed` behind `towed_by`.
- **Thrusters:** `Thruster(kind, ahead, port, kw)`, places as shares of half the length / half the beam. Kinds AZIMUTH,
  TUNNEL, SHAFT as in `core/vessel_work.py`, **plus JET and OUTBOARD**, which that file does not have.
  **`Thruster.diameter` is a guess** (m, a usual propeller for the power; not in the file and not in the panel): no kind says
  her propeller's size, and `wake.Hull` asks for it. From the pairs below; a jet's has no source at all.
- **`ship().decel`** is half a crash stop's, so for a stop on her line she takes twice `stop_lengths`.
- **Own kinds** in Blender: `locations.items("vessels", (vk.EXT,))` lists them, `locations.save_folder("vessels")` is where
  `save` writes, then `locations.made(folder)` (as `blender/sea_settings.py` does). The buttons are 0839e's.
- **`CONTROLS`** = the panel's rows: label, Simple / More, unit, range, tooltip. `unit` is a kind of `core/units.KINDS`
  (with `stored`), one of `units.FIXED`, or "share". kW, °/min and ship lengths stay the same in Imperial.
- **`from_model`** takes the whole ship in one mesh, in metres, z up; it turns a ship that lies along y (`turned`). With no
  weight and no waterline her draught is only typical: `read` leaves it out and `notes` says so. Show `order` and let
  the user confirm. Speeds, thrusters, GM and depth are never read, always typical for the kind.
- **`hull_read`**: the triangles must face outwards as the importer gives them. 300 x 120 rays: 0.15 s for the public
  ship's 34,000 triangles.

## Where the numbers come from

Typical of the class, no vessel in particular. **Size, weight, speed and power** lie within the published ranges below.
Shipyards' own pages could not be opened from the test machine: their figures were read from search results, the
Wikipedia pages directly.

| Kind | Published vessels of the class |
| --- | --- |
| RIB | [8.44 x 2.85 m, 1.8 t, 0.53 m, 2 x 86 kW, 35 kn](https://en.wikipedia.org/wiki/Atlantic_85-class_lifeboat); [9.45 x 2.7 m](https://www.nauticexpo.com/prod/tornado-boats/product-34356-581669.html); [9.15 x 3.13 m](https://itboat.com/en/model/12531-sealegs-9-0m-hydrasol-rib-jk6sS/for-sale) |
| CTV | [25.75 x 10.4 m, 1.75 m, 23–26 kn](https://yachtway.com/vessels/damen-fcs-2610-twin-axe-100a1-ssc-wind-farm/); [25.2 m, 74.8 t empty](https://irp.cdn-website.com/809ee87c/files/uploaded/DM-Typhoon-Class-CTV-Data-Sheet-01.25.pdf); [26 m, 73 t empty, 1.33 m](https://irp.cdn-website.com/809ee87c/files/uploaded/DM+Brevity+Class+SL+CTV+Data+Sheet+09.26.pdf); [1.30 m, 30 t load, 26 kn](https://www.strategicmarine.com/?p=2238) |
| TUG | [32.7 x 12.82 m, 5.6 m, 5,050 kW, 14 kn](https://www.shipandoffshore.net/news/shipbuilding/detail/news/new-tug-design-presented.html); [82 t pull ahead, 77 t astern, 13.5 kn](https://www.damen.com/vessels/tugs/asd-tugs/asd-tug-3212); [28.4 x 12 x 3.7 m, 659 t, **GM 2.4 m**](https://www.scribd.com/document/536321128/j-oceaneng-2019-106461) |
| MULTICAT | [27.27 x 12.45 x 3.9 m, 3.05 m](https://www.damen.com/services/damen-trading/used-vessels/workboat/multi-cat-2712-07828); [220 t load, 32 t pull](https://www.damen.com/vessels/workboats/multicats/multi-cat-2712) |
| PSV | [87.4 x 17.6 x 7.8 m, 6.25 m, 4,100 t load, 14.5 kn](https://medialibrary.damen.com/m/63b751e9bb9807e/original/product-sheet-platform-supply-vessel-4000-cd.pdf) |
| CLV | [130.7 x 21 m, 7.0 m, depth 13 m, 10,200 kW, 14 kn](https://en.wikipedia.org/wiki/CS_Sovereign); [138 x 32 m, 7.3 m, 2 x 3,000 + 2 x 1,500 + 2,000 kW](https://www.scribd.com/document/708094518/Isaac-Newton-EN); [151.6 x 28 m](https://ulstein.com/vessel-design/lx109) |
| BARGE | [91.5 x 27.5 x 6.1 m, 9,600 t load at 4.87 m](https://www.dsboffshore.com/vessel/flattop-barge-with-internal-ballast-system-and-crane-for-sale-built-2008-91x27m/); [91.44 x 27.43 x 5.48 m, 1,304 t empty](https://dredgebrokers.com/dredging-equipment/300-feet-91-44-m-8000-tonne-dwt-deck-barge/); [a deck cargo barge's roll measured, about 6.2 s](https://stewart-usa.com/wp-content/uploads/2018/10/WAVE-INDUCED-MOTIONS-OF-MARINE-DECK-CARGO-BARGES-Stewart-Ewers-BOSS79-London-1979.pdf) |
| JACKUP | [132 x 39 m, 5.8 m, 12 kn, 3 x 3,800 kW](https://en.wikipedia.org/wiki/Sea_Installer); [10 kn, 4 x 2,600 kW](https://jandenul.com/sites/default/files/public/Vole%20au%20vent.pdf) |
| YACHT | [11.1 t, waterline 11.5 m, 1.99 m deep, 55 kW](https://www.hallberg-rassy.com/yachts/previous-models/hallberg-rassy-412); [12.02 x 3.88 m, 8.75 t](https://bgyachtdesign.com/wp-content/uploads/2022/05/EXPL39-PDF-ENG.pdf) |

**Own estimates – no yard publishes them:** turning circle, stopping way, time to get going, spin, side speed, roll
damping, and GM except the tug's. They are held to: her thrusters could do it (`able` in `tests/test_vessel_kinds.py`), a
turn of at most 5 and a stop of at most 15 lengths
([IMO MSC.137(76)](https://www.wartsila.com/encyclopedia/term/manoeuvring-criteria); a planing RIB turns in 8), a centre
of gravity that lies inside the ship, and DP vessels that hold against 1 m/s from the side.

**The hardest turn of a planing boat, 0.7 g** (task 0866e): [MAIB's trials of an 8 m RIB](https://assets.publishing.service.gov.uk/media/547c6f30e5274a4290000011/Milly.pdf)
(1.8.4, 1.8.5): in tight turns she banked 25 - 30°, at 35 - 40° her stern lost its grip and she spun (1.2 - 1.3 g for a
moment, at about 20 kn). tan 35° = 0.7. No page with measured turning circles of boats of 5 - 8 m could be opened from
the test machine, so the circle in metres is worked out from this limit; it is not a trial's.

**Propellers against power** (search results; the makers' pages could not be opened): azimuth 330 kW 1.05 m
([Rolls-Royce](https://www.scribd.com/document/408482982/propulsors-pdf)), 1,800 - 2,500 kW 2.3 - 2.8 m
([Kongsberg](https://www.kongsberg.com/contentassets/e65e71bfc91f4031bc2e86cb256fefe1/23.azimuth-2p-11.06.19.pdf)); tunnel 200 kW
0.9 m, 500 kW 1.3 m ([DEC](https://www.deccrane.com/en/thrusters/tunnel-thrusters-1)); shaft in a nozzle 2 x 1,920 kW 2.7 m
([Damen](https://media.damen.com/image/upload/services/dms/2022_09_20_dms_corporate_brochure.pdf)); outboard 200 hp and more
15 1/4 inch ([Yamaha](https://yamahaoutboards.com/en-us/home/propellers/all/propeller-families)). Jet: own estimate.
