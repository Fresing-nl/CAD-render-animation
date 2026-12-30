# Who lives here · 1015e

[Forty gardens and three working yards, drawn from the plans](life.svg)

Call once per plot. All lengths are metres in the place's east/north frame. A ring is a sequence of (x, y) pairs in either winding. Supply a simple outer ring and pass exclusions such as trees, neighbouring buildings, holes or drains as individual rings in `blocked`. The placement pass has no network, scene or saved state.

## Garden

```python
from fresing_render.core import garden_life as life

outline = [(0, 0), (12, 0), (12, 18), (0, 17)]
plan = life.garden(outline, door=(4, 0), gate=(12, 15), frontage=outline[:2],
                   street="Linden Lane", home="semi", country="NL", number=41,
                   tidy="Usual", amount=1, height=lambda x, y: -.01*x)
```

- `door` is the back door and `gate` the exit, both points. With neither supplied the house is along the first edge, the gate on a free edge away from the door. Give the house ring in `house` if it reaches into the plot. `frontage` is a pair of boundary points open to the street. Without it there is no guessed garage or drive. Supply existing `paths` as (polyline, full width) pairs. Include side entrances and their landings there. `fences` is a list of supported lines, empty for an open garden, omitted for a fenced perimeter. Supply a `tap` or `downpipe` point on the service wall for a reel or butt.
- Pass the same `tidy` (Tidy, Usual, Messy), `amount` (0–1.5, 1 usual) and `day` (0–6, optional) across the place. Zero leaves real buildings and edits. `collection=True` puts a due bin by the gate if it fits. `height(x,y)` gives ground height in metres. Without it assume level ground.
- Give the same stable `street` key to neighbours. Supply `previous` as the last two primary way names in stable street order to discourage a third repeat. Use the same order across changes of view. A plot's `number` is a persistent seed. The outline, house, country and home type also influence its household. `home` accepts row, semi, detached, rural, flat and map aliases. `holiday=True` means a holiday park. `way` can pin any primary key in [the rules](../../fresing_render/core/garden_life_rules.json). The patterns, shares and picture dimensions come from [1015p](https://github.com/Fresing-nl/CAD-render-animation/blob/main/tasks/1015/REF-things.md) and illustrative estimates. They describe invented scenes only.
- `life.from_piece(piece, house, **options)` takes a 1015a Garden and its matching real_houses.House. It derives the back from the front door and keeps the existing path, house and shed roof clear. Explicit back door and gate override those estimates. When replacing 1015a's guess, pass a copy with `shed=()` and omit that old shed from the drawing too.

### Known outbuildings

Pass projected real_houses.House objects or records in `buildings`, for example
`[dict(id="r7", kind="garage", outline=[(1,6),(4,6),(4,12),(1,12)], source="register", year=2025, height=2.7)]`.
Give each structure a stable ID unique within this plot. Supply only data already cleared for use. Select current records and convert coordinates and ground-relative heights before calling. The planner skips parts and statuses demolished, proposed and withdrawn. It matches by ID or at least 60% intersection over union, preferring BAG/register geometry and keeping explicit map use and available height. A garages block stays one footprint. Only shed, garage, carport and greenhouse have specific uses here. An unclassified footprint keeps the space clear. Supply `covered` as a list of uses already covered by a register, or `["unknown"]` to suppress both guesses. Pass `confidence="guess"` for a proposal.

A mapped outline is authoritative. Use its actual ring, including any irregular corners. The oriented box describes size, not a second building to draw over it. Where another layer already draws that building, use the record only to account for its space. Conflicting footprints, absent drives and failed routes appear in `notes`. Do not shift a real building to make it fit.

## Yard or quay

```python
from fresing_render.core import yard_life
plan = yard_life.yard([(0, 0), (90, 0), (90, 60), (0, 60)], work="steel",
                      rails=[([(0, 7), (90, 7)], 2)], swept=[([(14, 0), (14, 60)], 6)])
```

Use a `work` key from `yard_life.WORK`. The longest edge sets the row direction. For a quay, give the coping as the first longest edge with land on its left. Supply `gate` as a point or use the centre of the near side. `rails` and `swept` take (polyline, full width) pairs including all required clearances and overhangs. The default aisle test looks for a continuous route for a 3 m load. These are visual estimates only. Supply actual swept areas and turning heads as exclusions. Berth hardware stays with the quay maker. The other options are `number`, `amount`, `blocked`, `edits` and `available`.

## Handover and rebuilding

- Both functions return a JSON-compatible dictionary. Each item in `things` gives a plot-local `id`, `requested` and resolved `kind`, centre `place` (x,y), `turn` in degrees counterclockwise, `size` (width, depth, height), `wear` (0–1), `number`, `why`, `confidence` (sure or guess) and occupied `outline`. Local front points to −y. Bikes use the lean pose. Apply only the heading when drawing one. A ball records `start` and seam angle. Stack `tiers` repeat vertically over the same position. Height confidence for known buildings is separate.
- `zones` contain `kind` and `rings` with even-odd fill including holes. Draw surfaces first, then marks such as worn grass, then objects. Door, gate, apron, clearance, play clearance, aisle, swept and rail zones describe free space. `household` on gardens includes the primary `way`, optional `mix`, tidiness, finish budget, age in years and street choices.
- With `available` omitted the planner uses catalogue IDs, `choices` and estimated envelopes for offline plans. Pass the object module as `available` to use [THINGS-API](https://github.com/Fresing-nl/CAD-render-animation/blob/main/tasks/1015/THINGS-API.md). It selects family variants such as sport and old bikes, tries named substitutes for missing stock and then resolves missing names through `nearest`, returns the `ask` dictionary, rotates the actual outline and reserves the free side from `info`. Alternatively pass a nonempty set of drawable IDs for a name-only preview using the planned envelopes. An empty set draws nothing. Missing requests go in `wanted`. Check `notes` for conflicts.
- Store edits per plot. Use `edits={item["id"]: None}` to delete or `edits={item["id"]: dict(item, place=(9, 8), turn=24)}` to move. Keep the complete item including the old outline. Pass that same edit map on every rebuild. Moves that no longer fit are reported and stay suppressed. The caller owns persistence.

### A whole street (1015g)

```python
plan = life.street([dict(outline=outline, number=41), dict(outline=[(x+20, y) for x, y in outline], number=42)],
                   [dict(outline=[(0,30), (80,30), (80,90), (0,90)], work="steel")],
                   country="NL", street="Linden Lane", map_origin=(42100, 380100))
```

- Give gardens in neighbour order. Set the same `address` for front and back to share a household and its ordered bin streams. Pass projected metres at scene (0, 0) as `map_origin`. When the same local points
  move 100 m east, subtract 100 from the origin's easting. Only seed coordinates round to 0.01 mm. For an isolated
  `garden` without a projection, supply a persistent plot number. It uses offsets from the first corner.
- `windows` and `doors` are lists of pairs of ground points at the jambs in the same frame as the outline. They keep
  guesses back 1.5 m plus 20 cm for eaves. Without windows the planner protects the whole wall. A mapped shed keeps
  its surveyed ring, so it has no rectangular ask. Its finish is in `choices`.
- `fences` accepts lines (hedge), 1015f Barrier objects or dictionaries with points and a style or place.
  Give matching lines for a shared edge, either direction. The first owner fixes its direction and recipe.
  Each garden gets the free side on its own record. Draw the top-level `fences` only once, using
  `extra_pieces.shape(terrain, life.barrier(record), plan["fence_level"])`. The detail names near, far and close
  map to NORMAL, FAR and CLOSE. The declared width determines the two support faces. Leaves, uneven boards
  and projecting piers can extend past them. Gates use distances along the line in metres, as in [1015f](BARRIER-API.md).
- `gardens` uses garden_things and `yards` uses yard_things. Keep asks with their own module. The yard's old
  `ask("hose_reel")` spelling returns the new `quay_hose_reel` ID. Household bin streams and lid colours are
  scene estimates. GB and UK use the same palette. Check `notes` for fallback palettes.
- [Street pictures and repeat command](../1015_page/g/README.md).

## Repeat the checks

From the repository root in the project environment, run

```sh
python -m pytest -q tests/test_garden_life.py tests/test_yard_life.py tests/test_life_break.py
PYTHONPATH=tests python -c 'from test_garden_life import benchmark; benchmark()'
python tasks/1015/life_sheet.py
```
