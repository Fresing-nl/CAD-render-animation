# 1018g2 – Southern streets, requests for 1018t and drawing

Sizes are drawing targets from [1018p2](p2.md), in metres unless marked. The three styles use the available pieces. These gaps remain.

| Where | Needed | Current drawing |
| --- | --- | --- |
| Porto, between granite jambs | Anchor a 130 or 140 mm square stencil repeat to one sill across the front. Allow 3 mm joints, a one-tile border and a different foot course. Clip at openings, keep the glaze when the repeat fades. | The wall tile look takes the field colour and renders staggered plain tiles. There is no independent finish for the plain return or 0.40 m party wall behind a 0.60 m front. |
| Porto, first upper floor | A 0.50 m deep balcony across two or three files with a single rail, end returns and 14 mm rods at 110 mm centres. Three 28 mm inner shutter leaves behind each 0.20 m window zone. | The middle door has its own rail. Clear masonry between windows allows the three files. |
| Porto roof | Tie one 1.60 × 1.20 hipped dormer to the centre front bay. Choose interlocking tiles on renewed gables and barrel tiles on hips. | Dormer position and tile colour follow separate draws. |
| Andalusia, first upper floor | One glazed enclosure with a 1.60 × 0.35 slab, thin returns and 35 mm mullions above the guard. Use 120 mm plain slab edges, check 0.40 m to a party wall and offer 0.50 m projection only above 9 m street width. | Occasional square bay. Open balconies use the narrow depth and the shared slab, 160 mm thick. |
| Tuscany and Andalusia, ground windows | 16 mm grille bars at 110 mm centres with three ties 25 × 8 mm, recessed 60 mm. At shutters hinge the bottom 650 mm out 180 mm. | Glazing bars at high lights and stock shutters. Keep a 150 mm pipe clear of open leaves. |
| Tuscany, ground and roof | Recess plaster 35 mm inside a filled arch with a 180 mm ring. Keep a shared hooded chimney at the party end with no duplicate faces. | Open arches or ordinary doors. Stacks moved inward to the ridge after seeing overlaps at party walls. |
| Tuscany and Andalusia, lane | Shared arch, 2.20 m clear span, spring 2.20 m high, rise 0.50 m and ring 0.24 m thick. | Independent lots only. |

## Shared checks for the lead

- In the row sample below the rear extension can receive two roof windows at the same place. Light rails can show the backs of bars. A dormer can meet a stack after growth. These cross the shared drawing and growth files outside g2. Reproduce from the repository root with the test environment and Blender module installed.

```python
# PYTHONPATH=.:tests
from test_building_g2 import IT, ES, PT, sample, check_grown_drawings
from test_building_draw_break import judge
from fresing_render.core import building as B

for style in (IT, ES, PT):
    check_grown_drawings(style, 500)
    for i, b in enumerate(sample(style, 500)):
        level = ("block", "light", "full")[i % 3]
        faults = judge(b, level, seed=B.number_of(b), rays=150)
        if faults:
            print(style, i, level, faults)
```

- A hand edit can return as a door in mid-air. Make Italian shop 10. Set `main/0/3/0` to `D` and change style to `es_andalucia`. The edit waits, then returns on Again when the floor exists. Recheck access on replay and keep the edit pending if there is no landing. A generated fourth floor is possible over Andalusian shops. Ordinary Andalusian rows now draw two or three floors.

## Two British examples newly selected by the 1018c test

Adding the Spanish id changes the alphabetical positions used as seeds in `test_building_draw_break.sample`. Both faults below also reproduce on the unchanged prerequisite tree `b36b9ed75` with the same arguments. No British data, shared drawing or shared test changes in g2.

| Call to the same judge as above | Result |
| --- | --- |
| `judge(G.make("flats", 3001, "gb_thirties"), "light", seed=3001, rays=150)` | Back of a rail in main/0/1/4 at (14.92, −0.84, 3.21). Check the missing sides of light bars in balconies. |
| `judge(G.make("shop", 7001, "gb_thirties"), "light", seed=7001, rays=150)` | 0.054 m² of timber and a blank shop board coincide in main/0 at (2.32, −0.02, 3.84). Allow for timber projection when placing a board. |

The Italian school plinth at 14002 and Spanish shop eaves at 7000 have their own regression checks in g2. Both now pass.
